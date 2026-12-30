from django.urls import path

from . import views


urlpatterns = [
    path("community/profiles/", views.public_profiles, name="community-public-profiles"),
    path("community/feed/", views.community_feed, name="community-feed"),
    path("community/posts/", views.create_post, name="community-create-post"),
    path("community/posts/<uuid:post_id>/comments/", views.post_comments, name="community-post-comments"),
    path("community/posts/<uuid:post_id>/comments/new/", views.create_comment, name="community-create-comment"),
    path("community/character-votes/", views.character_vote_results, name="community-character-votes"),
    path("community/character-votes/new/", views.cast_character_vote, name="community-cast-character-vote"),
    path("community/polls/", views.poll_list, name="community-polls"),
    path("community/polls/<uuid:poll_id>/votes/", views.cast_poll_vote, name="community-cast-poll-vote"),
    path("newsletter/subscribe/", views.subscribe, name="newsletter-subscribe"),
    path(
        "newsletter/confirm/<uuid:subscription_id>/<str:token>/",
        views.confirm_subscription,
        name="newsletter-confirm",
    ),
    path(
        "newsletter/unsubscribe/<uuid:subscription_id>/<str:token>/",
        views.unsubscribe,
        name="newsletter-unsubscribe",
    ),
]
