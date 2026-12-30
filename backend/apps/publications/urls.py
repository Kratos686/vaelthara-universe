from django.urls import path

from .views import publication_list


urlpatterns = [path("publications/", publication_list, name="public-publications")]
