from django.urls import path

from .views import trailer


urlpatterns = [
    path("trailer/", trailer, name="public-trailer"),
]
