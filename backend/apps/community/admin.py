from django.contrib import admin
from django.utils import timezone

from .models import (
    CharacterVote,
    CommunityComment,
    CommunityPoll,
    CommunityPost,
    ModerationStatus,
    NewsletterSubscription,
    PollOption,
    PollVote,
)


@admin.action(description="Approve selected posts")
def approve_posts(modeladmin, request, queryset):
    now = timezone.now()
    queryset.update(
        moderation_status=ModerationStatus.APPROVED,
        moderator=request.user,
        moderated_at=now,
        updated_at=now,
    )


@admin.action(description="Reject selected posts")
def reject_posts(modeladmin, request, queryset):
    now = timezone.now()
    queryset.update(
        moderation_status=ModerationStatus.REJECTED,
        moderator=request.user,
        moderated_at=now,
        updated_at=now,
    )


@admin.action(description="Approve selected comments")
def approve_comments(modeladmin, request, queryset):
    now = timezone.now()
    queryset.update(
        moderation_status=ModerationStatus.APPROVED,
        moderator=request.user,
        moderated_at=now,
    )


@admin.action(description="Reject selected comments")
def reject_comments(modeladmin, request, queryset):
    now = timezone.now()
    queryset.update(
        moderation_status=ModerationStatus.REJECTED,
        moderator=request.user,
        moderated_at=now,
    )


class CommunityCommentInline(admin.TabularInline):
    model = CommunityComment
    extra = 0
    fields = ("author", "body", "moderation_status", "moderator", "moderated_at", "created_at")
    readonly_fields = fields
    can_delete = False


@admin.register(CommunityPost)
class CommunityPostAdmin(admin.ModelAdmin):
    list_display = ("title", "kind", "author", "moderation_status", "moderated_at", "created_at")
    list_filter = ("kind", "moderation_status", "created_at")
    search_fields = ("title", "body", "author__username")
    readonly_fields = ("id", "moderator", "moderated_at", "created_at", "updated_at")
    actions = (approve_posts, reject_posts)
    inlines = (CommunityCommentInline,)
    fieldsets = (
        ("Reader submission", {"fields": ("id", "author", "kind", "title", "body", "created_at", "updated_at")}),
        ("Moderation", {"fields": ("moderation_status", "moderator", "moderated_at")}),
    )

    def save_model(self, request, obj, form, change):
        if "moderation_status" in form.changed_data:
            obj.moderator = request.user
            obj.moderated_at = timezone.now()
        super().save_model(request, obj, form, change)


@admin.register(CommunityComment)
class CommunityCommentAdmin(admin.ModelAdmin):
    list_display = ("post", "author", "moderation_status", "moderated_at", "created_at")
    list_filter = ("moderation_status", "created_at")
    search_fields = ("body", "author__username", "post__title")
    readonly_fields = ("id", "moderator", "moderated_at", "created_at")
    actions = (approve_comments, reject_comments)
    fields = ("id", "post", "author", "body", "moderation_status", "moderator", "moderated_at", "created_at")

    def save_model(self, request, obj, form, change):
        if "moderation_status" in form.changed_data:
            obj.moderator = request.user
            obj.moderated_at = timezone.now()
        super().save_model(request, obj, form, change)


class PollOptionInline(admin.TabularInline):
    model = PollOption
    extra = 2
    fields = ("label", "display_order")


@admin.register(CommunityPoll)
class CommunityPollAdmin(admin.ModelAdmin):
    list_display = ("title", "is_published", "opens_at", "closes_at")
    list_filter = ("is_published", "opens_at", "closes_at")
    search_fields = ("title", "question", "description")
    readonly_fields = ("id", "created_at", "updated_at")
    inlines = (PollOptionInline,)


@admin.register(PollOption)
class PollOptionAdmin(admin.ModelAdmin):
    list_display = ("label", "poll", "display_order")
    list_filter = ("poll",)
    search_fields = ("label", "poll__title")


@admin.register(PollVote)
class PollVoteAdmin(admin.ModelAdmin):
    list_display = ("poll", "option", "user", "created_at")
    list_filter = ("poll", "created_at")
    search_fields = ("poll__title", "user__username", "option__label")
    readonly_fields = ("poll", "option", "user", "created_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(CharacterVote)
class CharacterVoteAdmin(admin.ModelAdmin):
    list_display = ("user", "character", "updated_at")
    list_filter = ("character", "updated_at")
    search_fields = ("user__username", "character__name")
    readonly_fields = ("user", "character", "updated_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(NewsletterSubscription)
class NewsletterSubscriptionAdmin(admin.ModelAdmin):
    list_display = ("email_address", "receive_newsletter", "release_notifications", "confirmed_at")
    list_filter = ("receive_newsletter", "release_notifications", "confirmed_at")
    search_fields = ("email_address",)
    readonly_fields = (
        "id",
        "consented_at",
        "confirmed_at",
        "confirmation_token_digest",
        "unsubscribe_token_digest",
        "token_created_at",
        "created_at",
        "updated_at",
    )
