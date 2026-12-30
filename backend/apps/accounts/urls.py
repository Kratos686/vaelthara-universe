from django.urls import path

from . import views


urlpatterns = [
    path("auth/csrf/", views.csrf_token, name="account-csrf"),
    path("auth/register/", views.register, name="account-register"),
    path("auth/resend-verification/", views.resend_verification, name="account-resend-verification"),
    path("auth/verify/<str:uidb64>/<str:token>/", views.verify_account, name="account-verify"),
    path("auth/login/", views.sign_in, name="account-login"),
    path("auth/me/", views.current_user, name="account-current-user"),
    path("auth/logout/", views.sign_out, name="account-logout"),
    path("auth/profile/", views.update_profile, name="account-profile-update"),
]
