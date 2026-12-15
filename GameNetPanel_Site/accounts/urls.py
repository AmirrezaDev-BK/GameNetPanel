from django.urls import path
from . import views

app_name = "accounts"

urlpatterns = [
    path("register/", views.register_view, name="register"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("forgot-password/", views.request_password_reset, name="forgot_password"),
    path("verify-reset-code/", views.verify_reset_code, name="verify_reset_code"),
    path("set-new-password/", views.set_new_password, name="set_new_password"),
]
