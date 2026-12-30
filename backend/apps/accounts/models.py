import uuid

from django.conf import settings
from django.core.validators import MaxLengthValidator
from django.db import models


class ReaderProfile(models.Model):
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reader_profile",
    )
    email_address = models.EmailField(unique=True)
    display_name = models.CharField(max_length=60)
    biography = models.TextField(
        blank=True,
        validators=[MaxLengthValidator(400)],
    )
    is_public = models.BooleanField(default=False)
    email_verified_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["display_name"]

    def clean(self):
        self.email_address = self.email_address.strip().lower()
        self.display_name = self.display_name.strip()

    def save(self, *args, **kwargs):
        self.email_address = self.email_address.strip().lower()
        self.display_name = self.display_name.strip()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.display_name
