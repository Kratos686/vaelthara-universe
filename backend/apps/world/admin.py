from django.contrib import admin

from .models import Location


@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    list_display = ("name", "proposed", "is_published", "map_x", "map_y", "updated_at")
    list_filter = ("proposed", "is_published")
    search_fields = ("name", "description", "territory_description")
    prepopulated_fields = {"slug": ("name",)}
    ordering = ("display_order", "name")
    readonly_fields = ("created_at", "updated_at")
    fieldsets = (
        ("Location", {"fields": ("name", "slug", "description", "display_order", "is_published", "proposed")}),
        ("Illustrative map position", {"fields": ("map_x", "map_y")}),
        ("Approved details", {"fields": ("territory_description", "important_locations", "historical_events", "faction_territories")}),
        ("Audit timestamps", {"fields": ("created_at", "updated_at")}),
    )
