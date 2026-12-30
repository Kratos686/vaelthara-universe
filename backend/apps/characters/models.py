from django.core.validators import RegexValidator
from django.core.exceptions import ValidationError
from django.db import models

from apps.core.storage import public_asset_storage
from apps.core.validators import character_portrait_path, validate_public_image


slug_validator = RegexValidator(r"^[a-z0-9-]+$", "Use lowercase letters, numbers, and hyphens.")


class Character(models.Model):
    class Category(models.TextChoices):
        ANCIENT_ENTITIES = "Ancient Entities", "Ancient Entities"
        WARRIORS = "Warriors", "Warriors"
        INVADING_FORCES = "Invading Forces", "Invading Forces"

    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140, unique=True, validators=[slug_validator])
    title = models.CharField(max_length=180)
    category = models.CharField(max_length=32, choices=Category.choices)
    display_order = models.PositiveSmallIntegerField(default=0)
    classification = models.CharField(max_length=120, blank=True)
    proposed = models.BooleanField(default=True)
    portrait = models.ImageField(
        upload_to=character_portrait_path,
        storage=public_asset_storage,
        validators=[validate_public_image],
        blank=True,
    )
    species = models.CharField(max_length=160, blank=True)
    origin = models.CharField(max_length=240, blank=True)
    faction = models.CharField(max_length=160, blank=True)
    abilities = models.JSONField(default=list, blank=True)
    personality = models.TextField(blank=True)
    background_story = models.TextField(blank=True)
    relationships = models.JSONField(default=list, blank=True)
    historical_appearances = models.JSONField(default=list, blank=True)
    current_status = models.CharField(max_length=180, blank=True)
    restricted_information = models.JSONField(default=list, blank=True)
    is_published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["display_order", "name"]

    def clean(self):
        errors = {}
        for field in ("abilities", "relationships", "historical_appearances", "restricted_information"):
            value = getattr(self, field)
            if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
                errors[field] = "Enter a JSON array containing only strings."
        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return f"{self.name} — {self.title}"
