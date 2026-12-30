import hashlib
import hmac
import secrets
from datetime import timedelta

from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.core.validators import validate_email
from django.db import IntegrityError, transaction
from django.db.models import Count, Prefetch, Q
from django.http import HttpResponse
from django.urls import reverse
from django.utils.html import format_html
from django.utils import timezone
from django.views.decorators.csrf import csrf_protect
from django.middleware.csrf import get_token
from django.views.decorators.http import require_http_methods
from django.views.decorators.http import require_GET, require_POST
from django_ratelimit.decorators import ratelimit

from apps.accounts.models import ReaderProfile
from apps.characters.models import Character
from apps.core.http import authenticated_json_view, json_response, parse_json_body

from .models import (
    CharacterVote,
    CommunityComment,
    CommunityPoll,
    CommunityPost,
    ModerationStatus,
    NewsletterSubscription,
    PollOption,
    PollVote,
)


def _author_name(user):
    if user is None:
        return "Reader"
    try:
        profile = user.reader_profile
    except ReaderProfile.DoesNotExist:
        profile = None
    if profile is not None and profile.is_public:
        return profile.display_name
    return "Reader"


def _token_digest(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _send_newsletter_confirmation(request, subscription, confirm_token, unsubscribe_token):
    confirm_url = request.build_absolute_uri(
        reverse(
            "newsletter-confirm",
            kwargs={"subscription_id": subscription.pk, "token": confirm_token},
        )
    )
    unsubscribe_url = request.build_absolute_uri(
        reverse(
            "newsletter-unsubscribe",
            kwargs={"subscription_id": subscription.pk, "token": unsubscribe_token},
        )
    )
    sent = send_mail(
        "Confirm VÆLTHARA email updates",
        "Confirm your request for VÆLTHARA news and release notifications:\n\n"
        f"{confirm_url}\n\n"
        "To opt out, use this private unsubscribe link:\n\n"
        f"{unsubscribe_url}\n\n"
        "If you did not request these updates, ignore this message.",
        None,
        [subscription.email_address],
        fail_silently=False,
    )
    if sent != 1:
        raise RuntimeError("The newsletter confirmation email was not accepted by the email backend.")


@require_GET
def public_profiles(_request):
    profiles = ReaderProfile.objects.filter(is_public=True, user__is_active=True).only(
        "public_id", "display_name", "biography", "created_at"
    )[:50]
    return json_response(
        [
            {
                "id": str(profile.public_id),
                "display_name": profile.display_name,
                "biography": profile.biography,
                "joined_at": profile.created_at.isoformat(),
            }
            for profile in profiles
        ]
    )


@require_GET
def community_feed(_request):
    posts = (
        CommunityPost.objects.filter(moderation_status=ModerationStatus.APPROVED)
        .select_related("author__reader_profile")
        .annotate(
            public_comment_count=Count(
                "comments",
                filter=Q(comments__moderation_status=ModerationStatus.APPROVED),
            )
        )[:30]
    )
    return json_response(
        [
            {
                "id": str(post.pk),
                "kind": post.kind,
                "title": post.title,
                "body": post.body,
                "author": _author_name(post.author),
                "comment_count": post.public_comment_count,
                "published_at": (post.moderated_at or post.created_at).isoformat(),
            }
            for post in posts
        ]
    )


@require_GET
def post_comments(_request, post_id):
    if not CommunityPost.objects.filter(
        pk=post_id,
        moderation_status=ModerationStatus.APPROVED,
    ).exists():
        return json_response({"detail": "This discussion is not available."}, status=404)
    comments = (
        CommunityComment.objects.filter(
            post_id=post_id,
            moderation_status=ModerationStatus.APPROVED,
        )
        .select_related("author__reader_profile")
        .order_by("created_at")[:50]
    )
    return json_response(
        [
            {
                "id": str(comment.pk),
                "body": comment.body,
                "author": _author_name(comment.author),
                "created_at": comment.created_at.isoformat(),
            }
            for comment in comments
        ]
    )


@ratelimit(key="user", rate="5/h", method="POST", block=True)
@require_POST
@csrf_protect
@authenticated_json_view
def create_post(request):
    data = parse_json_body(request)
    if data is None:
        return json_response({"detail": "Send a JSON object."}, status=400)
    kind = data.get("kind")
    title = data.get("title")
    body = data.get("body")
    if (
        kind not in CommunityPost.Kind.values
        or not isinstance(title, str)
        or not 5 <= len(title.strip()) <= 140
        or not isinstance(body, str)
        or not 20 <= len(body.strip()) <= 4000
    ):
        return json_response({"detail": "Check the post type, title, and body length."}, status=400)
    post = CommunityPost.objects.create(
        author=request.user,
        kind=kind,
        title=title.strip(),
        body=body.strip(),
    )
    return json_response(
        {"id": str(post.pk), "moderation_status": post.moderation_status},
        status=201,
    )


@ratelimit(key="user", rate="20/h", method="POST", block=True)
@require_POST
@csrf_protect
@authenticated_json_view
def create_comment(request, post_id):
    data = parse_json_body(request)
    body = data.get("body") if data else None
    if not isinstance(body, str) or not 1 <= len(body.strip()) <= 2000:
        return json_response({"detail": "Comment text must be 1-2000 characters."}, status=400)
    post = CommunityPost.objects.filter(
        pk=post_id,
        moderation_status=ModerationStatus.APPROVED,
    ).first()
    if post is None:
        return json_response({"detail": "This discussion is not available."}, status=404)
    comment = CommunityComment.objects.create(
        post=post,
        author=request.user,
        body=body.strip(),
    )
    return json_response(
        {"id": str(comment.pk), "moderation_status": comment.moderation_status},
        status=201,
    )


@require_GET
def character_vote_results(request):
    characters = Character.objects.filter(is_published=True).annotate(
        vote_count=Count("community_votes")
    )
    my_vote = None
    if request.user.is_authenticated:
        vote = CharacterVote.objects.filter(user=request.user).select_related("character").first()
        my_vote = vote.character.slug if vote and vote.character.is_published else None
    return json_response(
        {
            "my_vote": my_vote,
            "characters": [
                {
                    "id": character.slug,
                    "name": character.name,
                    "title": character.title,
                    "votes": character.vote_count,
                }
                for character in characters
            ],
        }
    )


@ratelimit(key="user", rate="30/h", method="POST", block=True)
@require_POST
@csrf_protect
@authenticated_json_view
def cast_character_vote(request):
    data = parse_json_body(request)
    character_id = data.get("character_id") if data else None
    if not isinstance(character_id, str):
        return json_response({"detail": "Choose a proposed character."}, status=400)
    character = Character.objects.filter(slug=character_id, is_published=True).first()
    if character is None:
        return json_response({"detail": "This character is not available for voting."}, status=404)
    vote, _ = CharacterVote.objects.update_or_create(
        user=request.user,
        defaults={"character": character},
    )
    return json_response({"my_vote": vote.character.slug})


@require_GET
def poll_list(request):
    options = PollOption.objects.annotate(vote_count=Count("votes")).order_by("display_order", "id")
    polls = CommunityPoll.objects.filter(is_published=True).prefetch_related(
        Prefetch("options", queryset=options)
    )[:50]
    now = timezone.now()
    results = []
    for poll in polls:
        poll_options = list(poll.options.all())
        if len(poll_options) < 2:
            continue
        selected_option = None
        if request.user.is_authenticated:
            selected_option = PollVote.objects.filter(poll=poll, user=request.user).values_list(
                "option_id", flat=True
            ).first()
        results.append(
            {
                "id": str(poll.pk),
                "title": poll.title,
                "question": poll.question,
                "description": poll.description,
                "opens_at": poll.opens_at.isoformat(),
                "closes_at": poll.closes_at.isoformat(),
                "is_open": poll.opens_at <= now < poll.closes_at,
                "my_vote": selected_option,
                "options": [
                    {
                        "id": option.pk,
                        "label": option.label,
                        "votes": option.vote_count,
                    }
                    for option in poll_options
                ],
            }
        )
    return json_response(results)


@ratelimit(key="user", rate="20/h", method="POST", block=True)
@require_POST
@csrf_protect
@authenticated_json_view
def cast_poll_vote(request, poll_id):
    data = parse_json_body(request)
    option_id = data.get("option_id") if data else None
    if not isinstance(option_id, int) or isinstance(option_id, bool):
        return json_response({"detail": "Choose one poll option."}, status=400)
    poll = CommunityPoll.objects.filter(pk=poll_id, is_published=True).first()
    if poll is None or poll.options.count() < 2:
        return json_response({"detail": "This poll is not available."}, status=404)
    now = timezone.now()
    if not poll.opens_at <= now < poll.closes_at:
        return json_response({"detail": "This poll is not currently open."}, status=409)
    option = PollOption.objects.filter(pk=option_id, poll=poll).first()
    if option is None:
        return json_response({"detail": "That option does not belong to this poll."}, status=400)
    try:
        with transaction.atomic():
            PollVote.objects.create(poll=poll, option=option, user=request.user)
    except IntegrityError:
        return json_response({"detail": "You have already voted in this poll."}, status=409)
    return json_response({"poll_id": str(poll.pk), "my_vote": option.pk}, status=201)


@ratelimit(key="ip", rate="5/h", method="POST", block=True)
@require_POST
@csrf_protect
def subscribe(request):
    data = parse_json_body(request)
    email_address = data.get("email") if data else None
    receive_newsletter = data.get("receive_newsletter") if data else None
    release_notifications = data.get("release_notifications") if data else None
    if (
        not isinstance(email_address, str)
        or len(email_address) > 254
        or not isinstance(receive_newsletter, bool)
        or not isinstance(release_notifications, bool)
        or not (receive_newsletter or release_notifications)
    ):
        return json_response({"detail": "Enter an email address and choose at least one update type."}, status=400)
    email_address = email_address.strip().lower()
    try:
        validate_email(email_address)
    except ValidationError:
        return json_response({"detail": "Enter a valid email address."}, status=400)

    pending_confirmation = False
    confirm_token = ""
    unsubscribe_token = ""
    with transaction.atomic():
        subscription, _ = NewsletterSubscription.objects.get_or_create(
            email_address=email_address,
            defaults={
                "receive_newsletter": receive_newsletter,
                "release_notifications": release_notifications,
            },
        )
        subscription.receive_newsletter = receive_newsletter
        subscription.release_notifications = release_notifications
        subscription.consented_at = timezone.now()
        if subscription.confirmed_at is None:
            confirm_token = secrets.token_urlsafe(32)
            unsubscribe_token = secrets.token_urlsafe(32)
            subscription.confirmation_token_digest = _token_digest(confirm_token)
            subscription.unsubscribe_token_digest = _token_digest(unsubscribe_token)
            subscription.token_created_at = timezone.now()
            subscription.save()
            pending_confirmation = True
        else:
            subscription.save(
                update_fields=[
                    "receive_newsletter",
                    "release_notifications",
                    "consented_at",
                    "updated_at",
                ]
            )
    if pending_confirmation:
        _send_newsletter_confirmation(request, subscription, confirm_token, unsubscribe_token)
    return json_response(
        {"detail": "If the address can be used, a confirmation email will be sent."},
        status=202,
    )


@require_http_methods(["GET", "POST"])
@csrf_protect
def confirm_subscription(request, subscription_id, token):
    subscription = NewsletterSubscription.objects.filter(pk=subscription_id).first()
    if subscription is None or not subscription.token_created_at:
        return HttpResponse("This confirmation link is invalid or expired.", status=400, content_type="text/plain")
    token_expired = subscription.token_created_at < timezone.now() - timedelta(days=2)
    token_matches = hmac.compare_digest(
        subscription.confirmation_token_digest,
        _token_digest(token),
    )
    if token_expired or not subscription.confirmation_token_digest or not token_matches:
        return HttpResponse("This confirmation link is invalid or expired.", status=400, content_type="text/plain")
    if request.method == "GET":
        confirmation_form = format_html(
            '<!doctype html><html lang="en"><meta charset="utf-8"><title>Confirm email updates</title>'
            '<body><main><h1>Confirm Vælthara email updates</h1>'
            '<form method="post"><input type="hidden" name="csrfmiddlewaretoken" value="{}">'
            '<button type="submit">Confirm subscription</button></form></main></body></html>',
            get_token(request),
        )
        return HttpResponse(confirmation_form, content_type="text/html; charset=utf-8")
    subscription.confirmed_at = timezone.now()
    subscription.confirmation_token_digest = ""
    subscription.token_created_at = None
    subscription.save(
        update_fields=[
            "confirmed_at",
            "confirmation_token_digest",
            "token_created_at",
            "updated_at",
        ]
    )
    return HttpResponse("Your email updates are confirmed.", content_type="text/plain")


@require_http_methods(["GET", "POST"])
@csrf_protect
def unsubscribe(request, subscription_id, token):
    subscription = NewsletterSubscription.objects.filter(pk=subscription_id).first()
    if subscription is None or not subscription.unsubscribe_token_digest:
        return HttpResponse("This unsubscribe link is invalid.", status=400, content_type="text/plain")
    if not hmac.compare_digest(subscription.unsubscribe_token_digest, _token_digest(token)):
        return HttpResponse("This unsubscribe link is invalid.", status=400, content_type="text/plain")
    if request.method == "GET":
        confirmation_form = format_html(
            '<!doctype html><html lang="en"><meta charset="utf-8"><title>Email preferences</title>'
            '<body><main><h1>Email preferences</h1><p>Confirm that you want to stop Vælthara email updates.</p>'
            '<form method="post"><input type="hidden" name="csrfmiddlewaretoken" value="{}">'
            '<button type="submit">Unsubscribe</button></form></main></body></html>',
            get_token(request),
        )
        return HttpResponse(confirmation_form, content_type="text/html; charset=utf-8")
    subscription.receive_newsletter = False
    subscription.release_notifications = False
    subscription.confirmed_at = None
    subscription.confirmation_token_digest = ""
    subscription.unsubscribe_token_digest = ""
    subscription.token_created_at = None
    subscription.save(
        update_fields=[
            "receive_newsletter",
            "release_notifications",
            "confirmed_at",
            "confirmation_token_digest",
            "unsubscribe_token_digest",
            "token_created_at",
            "updated_at",
        ]
    )
    return HttpResponse("You have been unsubscribed from VÆLTHARA email updates.", content_type="text/plain")
