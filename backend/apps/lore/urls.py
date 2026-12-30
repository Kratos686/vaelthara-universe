from django.urls import path

from .views import lore_list


urlpatterns = [path("lore/", lore_list, name="public-lore")]
