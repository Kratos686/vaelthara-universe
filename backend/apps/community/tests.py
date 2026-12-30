import json
import re
from datetime import timedelta
from urllib.parse import urlparse

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.cache import cache
from django.test import Client, TestCase, override_settings
from django.utils import timezone

from apps.accounts.models import ReaderProfile
from apps.characters.models import Character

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


class CommunityApiTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user = get_user_model().objects.create_user(username="reader-one", is_active=True)
        ReaderProfile.objects.create(
            user=self.user,
            email_address="private@example.test",
            display_name="Hidden by choice",
        )
        self.character = Character.objects.create(
            name="AETHRYON",
            slug="aethryon",
            title="The Primordial Guardian",
            category=Character.Category.ANCIENT_ENTITIES,
        )
        self.second_character = Character.objects.create(
            name="KAELDRIC",
            slug="kaeldric",
            title="The Fearless Commander",
            category=Character.Category.WARRIORS,
        )
        self.client = Client(enforce_csrf_checks=True)
        self.client.force_login(self.user)

    def post_json(self, path, payload):
        csrf = self.client.get("/api/auth/csrf/").json()["csrf_token"]
        return self.client.post(
            path,
            data=json.dumps(payload),
            content_type="application/json",
            HTTP_X_CSRFTOKEN=csrf,
        )

    def test_reader_posts_and_comments_are_private_until_moderated(self):
        response = self.post_json(
            "/api/community/posts/",
            {
                "kind": "FAN_THEORY",
                "title": "A theory about the old stones",
                "body": "The marks might connect to a place that has not been named yet.",
            },
        )
        self.assertEqual(response.status_code, 201)
        post = CommunityPost.objects.get(pk=response.json()["id"])
        self.assertEqual(post.moderation_status, ModerationStatus.PENDING)
        self.assertEqual(self.client.get("/api/community/feed/").json(), [])

        post.moderation_status = ModerationStatus.APPROVED
        post.save(update_fields=["moderation_status", "updated_at"])
        comment_response = self.post_json(
            f"/api/community/posts/{post.pk}/comments/new/",
            {"body": "A thoughtful follow-up."},
        )
        self.assertEqual(comment_response.status_code, 201)
        comment = CommunityComment.objects.get(pk=comment_response.json()["id"])
        self.assertEqual(self.client.get("/api/community/feed/").json()[0]["author"], "Reader")
        self.assertEqual(self.client.get(f"/api/community/posts/{post.pk}/comments/").json(), [])

        comment.moderation_status = ModerationStatus.APPROVED
        comment.save(update_fields=["moderation_status"])
        public_post = self.client.get("/api/community/feed/").json()[0]
        public_comment = self.client.get(f"/api/community/posts/{post.pk}/comments/").json()[0]
        self.assertEqual(public_post["comment_count"], 1)
        self.assertEqual(public_comment["author"], "Reader")
        self.assertNotContains(self.client.get("/api/community/profiles/"), "private@example.test")

    def test_votes_are_account_limited_and_polls_are_single_vote(self):
        vote_response = self.post_json(
            "/api/community/character-votes/new/",
            {"character_id": self.second_character.slug},
        )
        self.assertEqual(vote_response.status_code, 200)
        self.post_json(
            "/api/community/character-votes/new/",
            {"character_id": self.character.slug},
        )
        self.assertEqual(CharacterVote.objects.filter(user=self.user).count(), 1)
        self.assertEqual(
            self.client.get("/api/community/character-votes/").json()["my_vote"],
            self.character.slug,
        )

        poll = CommunityPoll.objects.create(
            title="First reader poll",
            question="Which name should we revisit?",
            opens_at=timezone.now() - timedelta(minutes=1),
            closes_at=timezone.now() + timedelta(hours=1),
            is_published=True,
        )
        option_one = PollOption.objects.create(poll=poll, label="AETHRYON")
        option_two = PollOption.objects.create(poll=poll, label="KAELDRIC")
        poll_vote = self.post_json(
            f"/api/community/polls/{poll.pk}/votes/",
            {"option_id": option_one.pk},
        )
        duplicate_vote = self.post_json(
            f"/api/community/polls/{poll.pk}/votes/",
            {"option_id": option_two.pk},
        )
        self.assertEqual(poll_vote.status_code, 201)
        self.assertEqual(duplicate_vote.status_code, 409)
        self.assertEqual(PollVote.objects.filter(poll=poll, user=self.user).count(), 1)
        self.assertEqual(
            self.client.get("/api/community/polls/").json()[0]["my_vote"],
            option_one.pk,
        )

    @override_settings(AUTH_CORS_ALLOWED_ORIGINS=["https://readers.example"])
    def test_authenticated_cors_allows_exact_origin_with_credentials(self):
        allowed = self.client.options("/api/auth/csrf/", HTTP_ORIGIN="https://readers.example")
        denied = self.client.options("/api/auth/csrf/", HTTP_ORIGIN="https://other.example")

        self.assertEqual(allowed.status_code, 204)
        self.assertEqual(allowed["Access-Control-Allow-Origin"], "https://readers.example")
        self.assertEqual(allowed["Access-Control-Allow-Credentials"], "true")
        self.assertIn("X-CSRFToken", allowed["Access-Control-Allow-Headers"])
        self.assertNotIn("Access-Control-Allow-Origin", denied)


class NewsletterApiTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = Client(enforce_csrf_checks=True)

    def post_json(self, path, payload):
        csrf = self.client.get("/api/auth/csrf/").json()["csrf_token"]
        return self.client.post(
            path,
            data=json.dumps(payload),
            content_type="application/json",
            HTTP_X_CSRFTOKEN=csrf,
        )

    def test_newsletter_double_opt_in_and_unsubscribe_require_explicit_post(self):
        email_address = "private-subscriber@example.test"
        response = self.post_json(
            "/api/newsletter/subscribe/",
            {
                "email": email_address,
                "receive_newsletter": True,
                "release_notifications": True,
            },
        )
        self.assertEqual(response.status_code, 202)
        self.assertNotContains(response, email_address, status_code=202)
        self.assertEqual(len(mail.outbox), 1)
        subscription = NewsletterSubscription.objects.get(email_address=email_address)
        self.assertIsNone(subscription.confirmed_at)

        urls = re.findall(r"http://testserver/api/newsletter/(?:confirm|unsubscribe)/[^\s]+", mail.outbox[0].body)
        confirm_path = urlparse(next(url for url in urls if "/confirm/" in url)).path
        unsubscribe_path = urlparse(next(url for url in urls if "/unsubscribe/" in url)).path
        confirmation_page = self.client.get(confirm_path)
        subscription.refresh_from_db()
        self.assertEqual(confirmation_page.status_code, 200)
        self.assertIsNone(subscription.confirmed_at)

        csrf = self.client.get("/api/auth/csrf/").json()["csrf_token"]
        self.assertEqual(self.client.post(confirm_path, {}, HTTP_X_CSRFTOKEN=csrf).status_code, 200)
        subscription.refresh_from_db()
        self.assertIsNotNone(subscription.confirmed_at)

        unsubscribe_page = self.client.get(unsubscribe_path)
        subscription.refresh_from_db()
        self.assertEqual(unsubscribe_page.status_code, 200)
        self.assertIsNotNone(subscription.confirmed_at)
        csrf = self.client.get("/api/auth/csrf/").json()["csrf_token"]
        self.assertEqual(self.client.post(unsubscribe_path, {}, HTTP_X_CSRFTOKEN=csrf).status_code, 200)
        subscription.refresh_from_db()
        self.assertIsNone(subscription.confirmed_at)
        self.assertFalse(subscription.receive_newsletter)
        self.assertFalse(subscription.release_notifications)
