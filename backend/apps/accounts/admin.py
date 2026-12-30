from django.contrib import admin

from .models import ReaderProfile


@admin.register(ReaderProfile)
class ReaderProfileAdmin(admin.ModelAdmin):
    list_display = ("display_name", "user", "is_public", "email_verified_at", "updated_at")
    list_filter = ("is_public", "email_verified_at")
    search_fields = ("display_name", "user__username", "email_address")
    readonly_fields = ("public_id", "email_verified_at", "created_at", "updated_at")
    fields = (
        "public_id",
        "user",
        "email_address",
        "display_name",
        "biography",
        "is_public",
        "email_verified_at",
        "created_at",
        "updated_at",
    )
