from django.core.validators import RegexValidator
from django.db import models


class LoreEntry(models.Model):
    slug = models.SlugField(
        max_length=160,
        unique=True,
        validators=[RegexValidator(r"^[a-z0-9-]+$", "Use lowercase letters, numbers, and hyphens.")],
    )
    title = models.CharField(max_length=200)
    category = models.CharField(max_length=100)
    summary = models.CharField(max_length=500)
    content = models.TextField()
    restricted_information = models.TextField(blank=True)
    is_restricted = models.BooleanField(default=False)
    is_published = models.BooleanField(default=False)
    published_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["category", "title"]

    def __str__(self):
        return self.title
