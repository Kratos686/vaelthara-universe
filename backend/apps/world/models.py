from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.core.exceptions import ValidationError
from django.db import models


class Location(models.Model):
    name = models.CharField(max_length=160)
    slug = models.SlugField(
        max_length=160,
        unique=True,
        validators=[RegexValidator(r"^[a-z0-9-]+$", "Use lowercase letters, numbers, and hyphens.")],
    )
    description = models.CharField(max_length=300)
    display_order = models.PositiveSmallIntegerField(default=0)
    map_x = models.PositiveSmallIntegerField(validators=[MinValueValidator(0), MaxValueValidator(100)])
    map_y = models.PositiveSmallIntegerField(validators=[MinValueValidator(0), MaxValueValidator(100)])
    territory_description = models.TextField(blank=True)
    important_locations = models.JSONField(default=list, blank=True)
    historical_events = models.JSONField(default=list, blank=True)
    faction_territories = models.JSONField(default=list, blank=True)
    proposed = models.BooleanField(default=True)
    is_published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["display_order", "name"]

    def clean(self):
        errors = {}
        for field in ("important_locations", "historical_events", "faction_territories"):
            value = getattr(self, field)
            if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
                errors[field] = "Enter a JSON array containing only strings."
        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return self.name
