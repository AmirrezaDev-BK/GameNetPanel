"""
URL configuration for gamenetpanel_site project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include

from panel.views import service_worker

urlpatterns = [

    # ============================================================
    # ادمین
    # ============================================================
    path('admin/', admin.site.urls),

    # ============================================================
    # Service Worker (برای scope=/)
    # ============================================================
    # این مسیر فایل sw.js رو با هدر Service-Worker-Allowed: /
    # برمی‌گردونه تا Service Worker بتونه کل سایت رو کنترل کنه.
    path('sw.js', service_worker, name='service_worker'),

    # ============================================================
    # صفحه اصلی سایت + احراز هویت (home, login, register, logout)
    # ============================================================
    # این include باعث می‌شه:
    #   /                → home
    #   /login/          → login
    #   /register/       → register
    #   /logout/         → logout
    #   /logout/confirm/ → logout_confirm
    path('', include('gamenet_info.urls')),

    # ============================================================
    # پنل مدیریت
    # ============================================================
    # این include باعث می‌شه:
    #   /panel/          → panel dashboard
    #   /panel/api/...   → APIها
    path('panel/', include('panel.urls')),

    # ============================================================
    # جستجوی گیم‌نت‌ها (اپ search)
    # ============================================================
    path('search/', include('search.urls')),
    path('blog/', include('gamenetpanel_blog.urls')),
]
