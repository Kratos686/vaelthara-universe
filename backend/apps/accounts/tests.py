import json
from urllib.parse import urlparse

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.cache import cache
from django.test import Client, TestCase

from .models import ReaderProfile


class ReaderAccountTests(TestCase):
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

    def test_registration_requires_email_verification_and_public_response_hides_email(self):
        email = "private-reader@example.test"
        response = self.post_json(
            "/api/auth/register/",
            {
                "username": "quiet-reader",
                "email": email,
                "password": "Misty-Gateway!572941",
            },
        )

        self.assertEqual(response.status_code, 202)
        self.assertNotContains(response, email, status_code=202)
        self.assertEqual(len(mail.outbox), 1)
        user = get_user_model().objects.get(username="quiet-reader")
        self.assertFalse(user.is_active)
        profile = ReaderProfile.objects.get(user=user)
        self.assertEqual(profile.email_address, email)
        inactive_login = self.post_json(
            "/api/auth/login/",
            {"username": "quiet-reader", "password": "Misty-Gateway!572941"},
        )
        self.assertEqual(inactive_login.status_code, 401)

        verify_url = next(line for line in mail.outbox[0].body.splitlines() if "/api/auth/verify/" in line)
        verify_path = urlparse(verify_url).path
        confirmation = self.client.get(verify_path)
        user.refresh_from_db()
        self.assertEqual(confirmation.status_code, 200)
        self.assertFalse(user.is_active)

        csrf = self.client.get("/api/auth/csrf/").json()["csrf_token"]
        activated = self.client.post(verify_path, {}, HTTP_X_CSRFTOKEN=csrf)
        user.refresh_from_db()
        self.assertEqual(activated.status_code, 200)
        self.assertTrue(user.is_active)
        self.assertIsNotNone(user.reader_profile.email_verified_at)

        login = self.post_json(
            "/api/auth/login/",
            {"username": "quiet-reader", "password": "Misty-Gateway!572941"},
        )
        self.assertEqual(login.status_code, 200)
        current = self.client.get("/api/auth/me/")
        self.assertTrue(current.json()["authenticated"])
        self.assertNotContains(current, email)
        profile_update = self.post_json(
            "/api/auth/profile/",
            {
                "display_name": "A Quiet Reader",
                "biography": "Listening to the old stories.",
                "is_public": True,
            },
        )
        self.assertEqual(profile_update.status_code, 200)
        directory = self.client.get("/api/community/profiles/")
        self.assertEqual(directory.json()[0]["display_name"], "A Quiet Reader")
        self.assertNotContains(directory, email)

    def test_invalid_csrf_token_rejects_registration(self):
        response = self.client.post(
            "/api/auth/register/",
            data='{"username":"quiet-reader"}',
            content_type="application/json",
            HTTP_X_CSRFTOKEN="invalid",
        )

        self.assertEqual(response.status_code, 403)

    def test_duplicate_signup_response_does_not_disclose_existing_email(self):
        user = get_user_model().objects.create_user(username="quiet-reader", is_active=False)
        ReaderProfile.objects.create(
            user=user,
            email_address="private-reader@example.test",
            display_name="quiet-reader",
        )

        response = self.post_json(
            "/api/auth/register/",
            {
                "username": "another-name",
                "email": "private-reader@example.test",
                "password": "Misty-Gateway!572941",
            },
        )

        self.assertEqual(response.status_code, 202)
        self.assertNotContains(response, "private-reader@example.test", status_code=202)
        self.assertEqual(len(mail.outbox), 0)
