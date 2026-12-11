# ============================================================
# وارد کردن ابزار مسیر‌سازی جنگو
# ============================================================
from django.urls import path  # تابع ساخت مسیر

from . import views  # ویوهای همین اپ

# ============================================================
# مسیرهای پنل مدیریت گیم‌نت
# تمام درخواست‌های این فایل در urls.py اصلی پروژه
# زیر مسیر /panel/ قرار می‌گیرند.
# ============================================================
urlpatterns = [

    # --------------------------------------------------------
    # صفحه اصلی پنل
    # --------------------------------------------------------
    path(
        '',  # مسیر خالی
        views.panel,  # ویو پنل
        name='panel_dashboard'  # نام مسیر
    ),

    # --------------------------------------------------------
    # API: مدیریت درآمد
    # --------------------------------------------------------
    path(  # مجموع درآمد امروز
        'api/today-income/',
        views.api_today_income,
        name='api_today_income'
    ),
    path(  # تاریخچه درآمد
        'api/income/history/',
        views.api_income_history,
        name='api_income_history'
    ),
    path(  # صفر کردن درآمد
        'api/income/reset/',
        views.api_reset_income,
        name='api_reset_income'
    ),

    # --------------------------------------------------------
    # API: وضعیت مجموعه
    # --------------------------------------------------------
    path(  # باز/بسته کردن مغازه
        'api/shop/toggle/',
        views.api_toggle_shop,
        name='api_toggle_shop'
    ),

    # --------------------------------------------------------
    # API: دسته‌بندی دستگاه‌ها
    # --------------------------------------------------------
    path(  # ایجاد دسته‌بندی
        'api/category/add/',
        views.api_add_category,
        name='api_add_category'
    ),
    path(  # ویرایش دسته‌بندی
        'api/category/<int:pk>/edit/',
        views.api_edit_category,
        name='api_edit_category'
    ),
    path(  # حذف دسته‌بندی
        'api/category/<int:pk>/delete/',
        views.api_delete_category,
        name='api_delete_category'
    ),

    # --------------------------------------------------------
    # API: مدیریت دستگاه‌ها
    # --------------------------------------------------------
    path(  # ایجاد دستگاه
        'api/device/add/',
        views.api_add_device,
        name='api_add_device'
    ),
    path(  # ویرایش دستگاه
        'api/device/<int:pk>/edit/',
        views.api_edit_device,
        name='api_edit_device'
    ),
    path(  # حذف دستگاه
        'api/device/<int:pk>/delete/',
        views.api_delete_device,
        name='api_delete_device'
    ),

    # --------------------------------------------------------
    # API: مدیریت محصولات
    # --------------------------------------------------------
    path(  # افزودن محصول
        'api/product/add/',
        views.api_add_product,
        name='api_add_product'
    ),
    path(  # ویرایش محصول
        'api/product/<int:pk>/edit/',
        views.api_edit_product,
        name='api_edit_product'
    ),
    path(  # حذف محصول
        'api/product/<int:pk>/delete/',
        views.api_delete_product,
        name='api_delete_product'
    ),
    path(  # تغییر موجودی محصول
        'api/product/<int:pk>/stock/',
        views.api_update_stock,
        name='api_update_stock'
    ),

    # --------------------------------------------------------
    # API: مدیریت نشست‌ها
    # --------------------------------------------------------
    path(  # شروع نشست
        'api/session/start/',
        views.api_session_start,
        name='api_session_start'
    ),
    path(  # پایان نشست
        'api/session/<int:pk>/end/',
        views.api_session_end,
        name='api_session_end'
    ),

    # --------------------------------------------------------
    # API: جزئیات کامل نشست (برای مودال)  ← جدید
    # --------------------------------------------------------
    path(
        'api/session/<int:pk>/detail/',  # مسیر جزئیات
        views.api_session_detail,  # ویو جدید
        name='api_session_detail'  # نام مسیر
    ),

    # --------------------------------------------------------
    # API: سفارش محصولات برای نشست
    # --------------------------------------------------------
    path(  # افزودن محصول
        'api/session/<int:pk>/add-item/',
        views.api_add_item,
        name='api_add_item'
    ),
    path(  # حذف محصول
        'api/item/<int:pk>/delete/',
        views.api_delete_item,
        name='api_delete_item'
    ),

    # --------------------------------------------------------
    # API: ویرایش تعداد سفارش  ← جدید
    # --------------------------------------------------------
    path(
        'api/item/<int:pk>/quantity/',  # مسیر ویرایش تعداد
        views.api_update_item_quantity,  # ویو جدید
        name='api_update_item_quantity'  # نام مسیر
    ),

    # --------------------------------------------------------
    # API: تسویه حساب
    # --------------------------------------------------------
    path(  # تسویه (با تخفیف)
        'api/session/<int:pk>/pay/',
        views.api_pay,
        name='api_pay'
    ),

    # --------------------------------------------------------
    # سرویس آفلاین (Service Worker)
    # --------------------------------------------------------
    path(  # سرو فایل sw.js
        'service-worker.js',
        views.service_worker,
        name='service_worker'
    ),
]
