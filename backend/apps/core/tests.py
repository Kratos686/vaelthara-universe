from io import BytesIO

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from PIL import Image

from apps.characters.models import Character
from apps.core.storage import private_asset_storage
from apps.core.validators import validate_mp4_upload, validate_pdf_upload, validate_public_image
from apps.lore.models import LoreEntry
from apps.publications.models import PreviewPage, PrivateEdition, Publication, TrailerAsset
from apps.world.models import Location


class PublicContentApiTests(TestCase):
    def setUp(self):
        Character.objects.create(
            name="AETHRYON",
            slug="aethryon",
            title="The Primordial Guardian",
            category=Character.Category.ANCIENT_ENTITIES,
            restricted_information=["NOT PUBLIC"],
        )
        Character.objects.create(
            name="HIDDEN",
            slug="hidden",
            title="Unpublished",
            category=Character.Category.WARRIORS,
            is_published=False,
        )
        LoreEntry.objects.create(
            slug="released",
            title="Released record",
            category="History",
            summary="Approved summary.",
            content="Approved public content.",
            is_published=True,
        )
        LoreEntry.objects.create(
            slug="restricted",
            title="Restricted record",
            category="History",
            summary="Private summary.",
            content="PRIVATE LORE",
            restricted_information="PRIVATE EDITORIAL NOTE",
            is_restricted=True,
            is_published=True,
        )
        LoreEntry.objects.create(
            slug="draft",
            title="Draft record",
            category="History",
            summary="Draft summary.",
            content="UNPUBLISHED LORE",
            is_published=False,
        )
        Location.objects.create(
            name="AETHORIA",
            slug="aethoria",
            description="The Ancient Peaceful Realm",
            map_x=18,
            map_y=40,
        )
        publication = Publication.objects.create(
            title="THE AWAKENING OF VÆLTHARA",
            slug="awakening",
            description="In development.",
        )
        PreviewPage.objects.create(
            publication=publication,
            page_number=1,
            image="publications/previews/public.png",
            is_published=True,
        )
        PreviewPage.objects.create(
            publication=publication,
            page_number=2,
            image="publications/previews/hidden.png",
            is_published=False,
        )
        PrivateEdition.objects.create(
            publication=publication,
            version_label="editorial copy",
            file="editions/private.pdf",
        )

    def test_character_endpoint_omits_unpublished_and_restricted_fields(self):
        response = self.client.get("/api/characters/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual([record["id"] for record in response.json()], ["aethryon"])
        self.assertNotIn("restricted_information", response.json()[0])
        self.assertNotContains(response, "NOT PUBLIC")
        self.assertEqual(response["Cache-Control"], "no-store")

    def test_lore_endpoint_only_returns_published_unrestricted_records(self):
        response = self.client.get("/api/lore/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual([record["id"] for record in response.json()], ["released"])
        self.assertNotContains(response, "PRIVATE LORE")
        self.assertNotContains(response, "UNPUBLISHED LORE")
        self.assertNotContains(response, "PRIVATE EDITORIAL NOTE")

    def test_public_content_endpoints_reject_writes(self):
        self.assertEqual(self.client.post("/api/characters/").status_code, 405)

    def test_publication_endpoint_excludes_unreleased_pages_and_private_edition(self):
        response = self.client.get("/api/publications/")

        self.assertEqual(response.status_code, 200)
        publication = response.json()[0]
        self.assertEqual([page["alt"] for page in publication["preview_pages"]], [""])
        self.assertEqual(publication["planned_price_inr"], 79)
        self.assertFalse(publication["purchase_available"])
        self.assertNotIn("digital_edition", publication)
        self.assertNotContains(response, "private.pdf")

    def test_trailer_endpoint_does_not_invent_a_published_replacement(self):
        response = self.client.get("/api/trailer/")

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response["Cache-Control"], "no-store")

    def test_published_replacement_trailer_is_returned(self):
        TrailerAsset.objects.create(
            title="New teaser",
            video_file="trailers/replacement.mp4",
            is_published=True,
            is_active=True,
        )

        response = self.client.get("/api/trailer/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["title"], "New teaser")
        self.assertEqual(response.json()["video_url"], "http://testserver/media/trailers/replacement.mp4")

    @override_settings(CONTENT_CORS_ALLOWED_ORIGINS=["https://vaelthara.example"])
    def test_public_api_cors_is_exact_and_does_not_allow_credentials(self):
        allowed = self.client.get("/api/lore/", HTTP_ORIGIN="https://vaelthara.example")
        rejected = self.client.get("/api/lore/", HTTP_ORIGIN="https://attacker.example")
        preflight = self.client.options("/api/lore/", HTTP_ORIGIN="https://vaelthara.example")

        self.assertEqual(allowed["Access-Control-Allow-Origin"], "https://vaelthara.example")
        self.assertNotIn("Access-Control-Allow-Credentials", allowed)
        self.assertNotIn("Access-Control-Allow-Origin", rejected)
        self.assertEqual(preflight.status_code, 204)
        self.assertEqual(preflight["Access-Control-Allow-Methods"], "GET, OPTIONS")


class AdminRoleTests(TestCase):
    def test_staff_group_can_view_only_the_models_granted_to_its_role(self):
        user = get_user_model().objects.create_user(username="lore-editor", password="not-used-here")
        user.is_staff = True
        user.save(update_fields=["is_staff"])
        group = Group.objects.create(name="Lore reviewers")
        group.permissions.add(Permission.objects.get(codename="view_loreentry"))
        user.groups.add(group)
        self.client.force_login(user)

        self.assertEqual(self.client.get("/admin/lore/loreentry/").status_code, 200)
        self.assertEqual(self.client.get("/admin/lore/loreentry/add/").status_code, 403)
        self.assertEqual(self.client.get("/admin/characters/character/").status_code, 403)


class UploadValidationTests(TestCase):
    def test_image_validator_checks_decodable_image_bytes(self):
        buffer = BytesIO()
        Image.new("RGB", (4, 4), color="black").save(buffer, format="PNG")
        upload = SimpleUploadedFile("portrait.png", buffer.getvalue(), content_type="image/png")

        validate_public_image(upload)
        self.assertEqual(upload.tell(), 0)

        invalid = SimpleUploadedFile("portrait.png", b"not an image", content_type="image/png")
        with self.assertRaises(ValidationError):
            validate_public_image(invalid)

    def test_video_and_edition_uploads_require_container_signatures(self):
        validate_mp4_upload(
            SimpleUploadedFile("trailer.mp4", b"\x00\x00\x00\x18ftypisom" + bytes(64), content_type="video/mp4")
        )
        validate_pdf_upload(
            SimpleUploadedFile("edition.pdf", b"%PDF-1.7\n", content_type="application/pdf")
        )

        with self.assertRaises(ValidationError):
            validate_mp4_upload(SimpleUploadedFile("trailer.mp4", b"not mp4", content_type="video/mp4"))
        with self.assertRaises(ValidationError):
            validate_pdf_upload(SimpleUploadedFile("edition.pdf", b"not pdf", content_type="application/pdf"))

    def test_private_edition_storage_has_no_public_url(self):
        with self.assertRaises(ValueError):
            private_asset_storage.url("editions/edition.pdf")
        self.assertFalse(settings.PRIVATE_MEDIA_ROOT.is_relative_to(settings.PUBLIC_MEDIA_ROOT))
        self.assertFalse(settings.PRIVATE_MEDIA_ROOT.is_relative_to(settings.PROJECT_ROOT / "frontend"))
        self.assertEqual(self.client.get("/media/editions/private.pdf").status_code, 404)


class PrototypeImportTests(TestCase):
    def test_import_command_loads_only_seed_data_and_does_not_overwrite_edits(self):
        call_command("import_prototype_content", verbosity=0)

        self.assertEqual(Character.objects.count(), 17)
        self.assertEqual(Location.objects.count(), 5)
        self.assertEqual(LoreEntry.objects.count(), 1)
        publication = Publication.objects.get(slug="awakening")
        self.assertEqual(publication.publication_status, "IN DEVELOPMENT")
        self.assertEqual(publication.planned_price_inr, 79)

        character = Character.objects.get(slug="vaelthara")
        character.title = "An administrator-approved edit"
        character.save(update_fields=["title"])
        call_command("import_prototype_content", verbosity=0)
        character.refresh_from_db()
        self.assertEqual(character.title, "An administrator-approved edit")
