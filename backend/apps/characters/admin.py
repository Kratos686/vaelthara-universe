from django.contrib import admin

from .models import Character


@admin.register(Character)
class CharacterAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "proposed", "is_published", "updated_at")
    list_filter = ("category", "proposed", "is_published")
    search_fields = ("name", "title", "origin", "faction")
    prepopulated_fields = {"slug": ("name",)}
    ordering = ("display_order", "name")
    readonly_fields = ("created_at", "updated_at")
    fieldsets = (
        ("Public identity", {"fields": ("name", "slug", "title", "category", "display_order", "classification", "proposed", "portrait", "is_published")}),
        ("Approved profile", {"fields": ("species", "origin", "faction", "abilities", "personality", "background_story", "relationships", "historical_appearances", "current_status")}),
        ("Restricted editorial notes", {"fields": ("restricted_information",)}),
        ("Audit timestamps", {"fields": ("created_at", "updated_at")}),
    )
