from django.contrib import admin

from .models import LoreEntry


@admin.register(LoreEntry)
class LoreEntryAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "is_restricted", "is_published", "updated_at")
    list_filter = ("category", "is_restricted", "is_published")
    search_fields = ("title", "summary", "content")
    prepopulated_fields = {"slug": ("title",)}
    readonly_fields = ("created_at", "updated_at")
    fieldsets = (
        ("Public record", {"fields": ("slug", "title", "category", "summary", "content", "is_published", "published_at")}),
        ("Editorial access", {"fields": ("is_restricted", "restricted_information")}),
        ("Audit timestamps", {"fields": ("created_at", "updated_at")}),
    )
