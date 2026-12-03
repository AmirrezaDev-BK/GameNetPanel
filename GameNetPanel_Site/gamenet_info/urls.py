from django.urls import path

from . import views

urlpatterns = [
    # ===== صفحه اصلی =====
    path("", views.home, name="home"),

    # ===== ثبت‌نام / ورود / خروج =====
    path("register/", views.register_gamenet, name="register_gamenet"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("logout/confirm/", views.logout_confirm, name="logout_confirm"),
]
