from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models

from apps.core.storage import private_asset_storage, public_asset_storage
from apps.core.validators import (
    mp4_upload_path,
    pdf_upload_path,
    preview_page_path,
    publication_cover_path,
    validate_mp4_upload,
    validate_pdf_upload,
    validate_public_image,
)


slug_validator = RegexValidator(r"^[a-z0-9-]+$", "Use lowercase letters, numbers, and hyphens.")


class Publication(models.Model):
    class Status(models.TextChoices):
        IN_DEVELOPMENT = "IN DEVELOPMENT", "In development"
        UPCOMING = "UPCOMING", "Upcoming"
        RELEASED = "RELEASED", "Released"

    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=160, unique=True, validators=[slug_validator])
    description = models.TextField()
    edition = models.CharField(max_length=120, blank=True)
    edition_number = models.PositiveSmallIntegerField(null=True, blank=True)
    publication_status = models.CharField(max_length=32, choices=Status.choices, default=Status.IN_DEVELOPMENT)
    release_date = models.DateField(null=True, blank=True)
    planned_price_inr = models.DecimalField(
        max_digits=7, decimal_places=2, default=79, validators=[MinValueValidator(0), MaxValueValidator(100000)]
    )
    cover = models.ImageField(
        upload_to=publication_cover_path,
        storage=public_asset_storage,
        validators=[validate_public_image],
        blank=True,
    )
    is_published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["edition_number", "title"]

    def __str__(self):
        return self.title


class PreviewPage(models.Model):
    publication = models.ForeignKey(Publication, on_delete=models.CASCADE, related_name="preview_pages")
    page_number = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])
    image = models.ImageField(
        upload_to=preview_page_path,
        storage=public_asset_storage,
        validators=[validate_public_image],
    )
    alt_text = models.CharField(max_length=240, blank=True)
    is_published = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["page_number"]
        constraints = [
            models.UniqueConstraint(fields=["publication", "page_number"], name="unique_publication_preview_page")
        ]

    def __str__(self):
        return f"{self.publication} · preview page {self.page_number}"


class PrivateEdition(models.Model):
    publication = models.ForeignKey(Publication, on_delete=models.CASCADE, related_name="private_editions")
    version_label = models.CharField(max_length=100)
    file = models.FileField(
        upload_to=pdf_upload_path,
        storage=private_asset_storage,
        validators=[validate_pdf_upload],
    )
    is_current = models.BooleanField(default=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-uploaded_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["publication"],
                condition=models.Q(is_current=True),
                name="one_current_private_edition_per_publication",
            )
        ]

    def __str__(self):
        return f"{self.publication} · {self.version_label}"


class TrailerAsset(models.Model):
    title = models.CharField(max_length=180)
    video_file = models.FileField(
        upload_to=mp4_upload_path,
        storage=public_asset_storage,
        validators=[validate_mp4_upload],
    )
    is_published = models.BooleanField(default=False)
    is_active = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["is_active"],
                condition=models.Q(is_active=True),
                name="one_active_trailer_asset",
            )
        ]

    def clean(self):
        from django.core.exceptions import ValidationError

        if self.is_active and not self.is_published:
            raise ValidationError({"is_active": "A trailer must be published before it can be active."})

    def __str__(self):
        return self.title
