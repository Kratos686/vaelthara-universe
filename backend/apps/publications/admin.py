from django import forms
from django.contrib import admin
from django.db import models

from .models import PreviewPage, PrivateEdition, Publication, TrailerAsset


class PreviewPageInline(admin.TabularInline):
    model = PreviewPage
    extra = 0
    fields = ("page_number", "image", "alt_text", "is_published")


@admin.register(Publication)
class PublicationAdmin(admin.ModelAdmin):
    list_display = ("title", "publication_status", "is_published", "release_date", "updated_at")
    list_filter = ("publication_status", "is_published")
    search_fields = ("title", "description")
    prepopulated_fields = {"slug": ("title",)}
    readonly_fields = ("created_at", "updated_at")
    inlines = (PreviewPageInline,)
    fieldsets = (
        ("Catalogue", {"fields": ("title", "slug", "description", "edition", "edition_number", "cover", "is_published")}),
        ("Release planning", {"fields": ("publication_status", "release_date", "planned_price_inr")}),
        ("Audit timestamps", {"fields": ("created_at", "updated_at")}),
    )


@admin.register(PrivateEdition)
class PrivateEditionAdmin(admin.ModelAdmin):
    list_display = ("publication", "version_label", "is_current", "uploaded_at")
    list_filter = ("is_current",)
    search_fields = ("publication__title", "version_label")
    readonly_fields = ("uploaded_at",)
    formfield_overrides = {models.FileField: {"widget": forms.FileInput}}
    fields = ("publication", "version_label", "file", "is_current", "uploaded_at")

    def save_model(self, request, obj, form, change):
        if obj.is_current:
            PrivateEdition.objects.filter(
                publication=obj.publication, is_current=True
            ).exclude(pk=obj.pk).update(is_current=False)
        super().save_model(request, obj, form, change)


@admin.register(TrailerAsset)
class TrailerAssetAdmin(admin.ModelAdmin):
    list_display = ("title", "is_published", "is_active", "updated_at")
    list_filter = ("is_published", "is_active")
    readonly_fields = ("updated_at",)
    formfield_overrides = {models.FileField: {"widget": forms.FileInput}}

    def save_model(self, request, obj, form, change):
        if obj.is_active:
            TrailerAsset.objects.exclude(pk=obj.pk).filter(is_active=True).update(is_active=False)
        super().save_model(request, obj, form, change)
