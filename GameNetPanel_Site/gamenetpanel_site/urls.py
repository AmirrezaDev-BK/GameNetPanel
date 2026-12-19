"""
URL configuration for gamenetpanel_site project.

این فایل مسیرهای اصلی پروژه را تعریف می‌کند.
هر مسیر (path) یک درخواست HTTP را به یک ویو (view) یا فایل urls دیگر متصل می‌کند.
"""

# ============================================================
# ایمپورت‌ها
# ============================================================

# settings: برای دسترسی به تنظیمات پروژه (مثل MEDIA_URL و MEDIA_ROOT)
from django.conf import settings
# static: برای سرو کردن فایل‌های رسانه (تصاویر آپلودی) در حالت DEBUG
from django.conf.urls.static import static
# admin: برای دسترسی به پنل ادمین Django
from django.contrib import admin
# path: برای تعریف مسیرها
# include: برای الحاق فایل urls یک اپ دیگر به مسیرهای اصلی
from django.urls import path, include

# service_worker: ویوی سفارشی برای برگرداندن فایل sw.js با هدر مناسب
from panel.views import service_worker

# ============================================================
# تعریف مسیرهای اصلی پروژه
# ============================================================

urlpatterns = [

    # ============================================================
    # ۱. پنل ادمین Django
    # ============================================================
    # مسیر /admin/ → پنل مدیریت Django
    path('admin/', admin.site.urls),

    # ============================================================
    # ۲. Service Worker
    # ============================================================
    # مسیر /sw.js → ویوی service_worker
    # این ویو فایل sw.js را با هدر Service-Worker-Allowed: / برمی‌گرداند
    # تا Service Worker بتواند کل سایت را کنترل کند.
    path('sw.js', service_worker, name='service_worker'),

    path('accounts/', include('accounts.urls')),
    # ============================================================
    # ۳. صفحه اصلی سایت + احراز هویت
    # ============================================================
    # الحاق urls اپ gamenet_info به ریشه سایت
    # این include باعث می‌شود:
    #   /                → home
    #   /login/          → login
    #   /register/       → register
    #   /logout/         → logout
    #   /logout/confirm/ → logout_confirm
    path('', include('gamenet_info.urls')),

    # ============================================================
    # ۴. پنل مدیریت
    # ============================================================
    # الحاق urls اپ panel به مسیر /panel/
    # این include باعث می‌شود:
    #   /panel/          → panel dashboard
    #   /panel/api/...   → APIها
    path('panel/', include('panel.urls')),

    # ============================================================
    # ۵. جستجوی گیم‌نت‌ها
    # ============================================================
    # الحاق urls اپ search به مسیر /search/
    path('search/', include('search.urls')),

    # ============================================================
    # ۶. وبلاگ (اپ gamenetpanel_blog)
    # ============================================================
    # الحاق urls اپ gamenetpanel_blog به ریشه سایت
    # چون در urls.py خود اپ، مسیرها با پیشوند 'blog/' تعریف شده‌اند،
    # مسیرهای نهایی می‌شوند:
    #   /blog/           → blog_list
    #   /blog/<pk>/      → post_detail
    path('', include('gamenetpanel_blog.urls')),

    path('game-center/', include('page.urls')),

    path('map/', include('mapgame.urls')),
]

# ============================================================
# سرو کردن فایل‌های رسانه (تصاویر آپلودی) در حالت توسعه
# ============================================================
# در حالت DEBUG=True، Django به‌طور خودکار فایل‌های MEDIA را سرو نمی‌کند.
# این بخش باعث می‌شود درخواست‌های /media/... به MEDIA_ROOT نگاشت شوند.
# در محیط production (DEBUG=False) این کار باید توسط وب‌سرور (مثل Nginx) انجام شود.
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
