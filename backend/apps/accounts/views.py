import re

from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.core.validators import validate_email
from django.db import IntegrityError, transaction
from django.http import HttpResponse
from django.middleware.csrf import get_token
from django.urls import reverse
from django.utils import timezone
from django.utils.encoding import force_bytes, force_str
from django.utils.html import format_html
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_GET, require_http_methods, require_POST
from django_ratelimit.decorators import ratelimit

from apps.core.http import authenticated_json_view, json_response, parse_json_body

from .models import ReaderProfile


def _public_profile(profile):
    if profile is None:
        return None
    return {
        "id": str(profile.public_id),
        "display_name": profile.display_name,
        "biography": profile.biography,
        "is_public": profile.is_public,
    }


def _send_activation_email(request, user, email_address):
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    verify_url = request.build_absolute_uri(
        reverse("account-verify", kwargs={"uidb64": uid, "token": token})
    )
    sent = send_mail(
        "Verify your VÆLTHARA reader account",
        f"Verify your reader account using this link:\n\n{verify_url}\n\n"
        "If you did not request this account, you can ignore this message.",
        None,
        [email_address],
        fail_silently=False,
    )
    if sent != 1:
        raise RuntimeError("The account verification email was not accepted by the email backend.")


@require_GET
def csrf_token(request):
    return json_response({"csrf_token": get_token(request)})


@ratelimit(key="ip", rate="5/h", method="POST", block=True)
@require_POST
@csrf_protect
def register(request):
    data = parse_json_body(request)
    if data is None:
        return json_response({"detail": "Send a JSON object."}, status=400)

    username = data.get("username")
    email_address = data.get("email")
    password = data.get("password")
    if not all(isinstance(value, str) for value in (username, email_address, password)):
        return json_response({"detail": "Username, email, and password are required."}, status=400)

    username = username.strip().lower()
    email_address = email_address.strip().lower()
    if len(email_address) > 254 or not 12 <= len(password) <= 128:
        return json_response({"detail": "Check the email address and password length."}, status=400)
    if not re.fullmatch(r"[a-z0-9._-]{3,30}", username):
        return json_response(
            {"detail": "Username must be 3-30 characters using letters, numbers, dots, underscores, or hyphens."},
            status=400,
        )
    try:
        validate_email(email_address)
    except ValidationError:
        return json_response({"detail": "Enter a valid email address."}, status=400)

    User = get_user_model()
    try:
        validate_password(password, user=User(username=username))
    except ValidationError as error:
        return json_response({"detail": error.messages}, status=400)

    generic_response = {
        "detail": "If those details can be used, a verification email will be sent."
    }
    if (
        User.objects.filter(username__iexact=username).exists()
        or User.objects.filter(email__iexact=email_address).exists()
        or ReaderProfile.objects.filter(email_address__iexact=email_address).exists()
    ):
        return json_response(generic_response, status=202)

    try:
        with transaction.atomic():
            user = User.objects.create_user(username=username, password=password, is_active=False)
            ReaderProfile.objects.create(
                user=user,
                email_address=email_address,
                display_name=username,
            )
    except IntegrityError:
        if (
            User.objects.filter(username__iexact=username).exists()
            or ReaderProfile.objects.filter(email_address__iexact=email_address).exists()
        ):
            return json_response(generic_response, status=202)
        raise

    _send_activation_email(request, user, email_address)
    return json_response(generic_response, status=202)


@ratelimit(key="ip", rate="5/h", method="POST", block=True)
@require_POST
@csrf_protect
def resend_verification(request):
    data = parse_json_body(request)
    email_address = data.get("email") if data else None
    generic_response = {"detail": "If that account needs verification, a message will be sent."}
    if not isinstance(email_address, str) or len(email_address) > 254:
        return json_response(generic_response, status=202)
    profile = ReaderProfile.objects.select_related("user").filter(email_address__iexact=email_address.strip()).first()
    if profile is not None and not profile.user.is_active:
        _send_activation_email(request, profile.user, profile.email_address)
    return json_response(generic_response, status=202)


@require_http_methods(["GET", "POST"])
@csrf_protect
def verify_account(request, uidb64, token):
    User = get_user_model()
    try:
        user_id = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=user_id)
    except (User.DoesNotExist, ValueError, TypeError, OverflowError, UnicodeDecodeError):
        return HttpResponse("This verification link is invalid or expired.", status=400, content_type="text/plain")

    if user.is_active:
        return HttpResponse("This reader account is already verified.", content_type="text/plain")
    if not default_token_generator.check_token(user, token):
        return HttpResponse("This verification link is invalid or expired.", status=400, content_type="text/plain")

    profile = ReaderProfile.objects.filter(user=user).first()
    if profile is None:
        return HttpResponse("This reader account could not be verified.", status=400, content_type="text/plain")

    if request.method == "GET":
        confirmation_form = format_html(
            '<!doctype html><html lang="en"><meta charset="utf-8"><title>Verify Vælthara account</title>'
            '<body><main><h1>Verify your reader account</h1>'
            '<form method="post"><input type="hidden" name="csrfmiddlewaretoken" value="{}">'
            '<button type="submit">Confirm email and activate account</button></form></main></body></html>',
            get_token(request),
        )
        return HttpResponse(confirmation_form, content_type="text/html; charset=utf-8")

    with transaction.atomic():
        user.is_active = True
        user.save(update_fields=["is_active"])
        profile.email_verified_at = timezone.now()
        profile.save(update_fields=["email_verified_at", "updated_at"])
    return HttpResponse("Your reader account is verified. You can now sign in.", content_type="text/plain")


@ratelimit(key="ip", rate="10/m", method="POST", block=True)
@require_POST
@csrf_protect
def sign_in(request):
    data = parse_json_body(request)
    if data is None or not isinstance(data.get("username"), str) or not isinstance(data.get("password"), str):
        return json_response({"detail": "Username and password are required."}, status=400)
    if not 1 <= len(data["password"]) <= 128:
        return json_response({"detail": "The username or password is incorrect."}, status=401)

    user = authenticate(
        request,
        username=data["username"].strip().lower(),
        password=data["password"],
    )
    if user is None:
        return json_response({"detail": "The username or password is incorrect."}, status=401)

    login(request, user)
    profile = ReaderProfile.objects.filter(user=user).first()
    return json_response({"authenticated": True, "profile": _public_profile(profile)})


@require_GET
def current_user(request):
    if not request.user.is_authenticated:
        return json_response({"authenticated": False, "profile": None})
    profile = ReaderProfile.objects.filter(user=request.user).first()
    return json_response({"authenticated": True, "profile": _public_profile(profile)})


@require_POST
@csrf_protect
def sign_out(request):
    logout(request)
    return json_response({"authenticated": False})


@require_POST
@csrf_protect
@authenticated_json_view
def update_profile(request):
    data = parse_json_body(request)
    if data is None:
        return json_response({"detail": "Send a JSON object."}, status=400)
    display_name = data.get("display_name")
    biography = data.get("biography", "")
    is_public = data.get("is_public")
    if (
        not isinstance(display_name, str)
        or not 1 <= len(display_name.strip()) <= 60
        or not isinstance(biography, str)
        or len(biography) > 400
        or not isinstance(is_public, bool)
    ):
        return json_response({"detail": "Check the display name, biography, and public-profile setting."}, status=400)

    profile = ReaderProfile.objects.filter(user=request.user).first()
    if profile is None:
        return json_response({"detail": "This reader profile is not available."}, status=404)
    profile.display_name = display_name.strip()
    profile.biography = biography.strip()
    profile.is_public = is_public
    profile.save(update_fields=["display_name", "biography", "is_public", "updated_at"])
    return json_response({"profile": _public_profile(profile)})
