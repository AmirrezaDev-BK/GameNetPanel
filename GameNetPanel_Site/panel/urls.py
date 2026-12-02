from django.urls import path

from . import views

# ============================================================
# مسیرهای پنل مدیریت گیم‌نت
# تمام درخواست‌های این فایل در urls.py اصلی پروژه زیر مسیر
# /panel/ قرار می‌گیرند.
# ============================================================

urlpatterns = [

    # --------------------------------------------------------
    # صفحه اصلی پنل
    # --------------------------------------------------------
    # نمایش داشبورد، دستگاه‌ها، نشست‌ها، محصولات و گزارش درآمد
    path(
        '',
        views.panel,
        name='panel_dashboard'
    ),

    # --------------------------------------------------------
    # API: مدیریت درآمد
    # --------------------------------------------------------
    # دریافت مجموع درآمد امروز
    path(
        'api/today-income/',
        views.api_today_income,
        name='api_today_income'
    ),

    # دریافت تاریخچه درآمد
    path(
        'api/income/history/',
        views.api_income_history,
        name='api_income_history'
    ),

    # صفر کردن درآمد از زمان فعلی به بعد
    path(
        'api/income/reset/',
        views.api_reset_income,
        name='api_reset_income'
    ),

    # --------------------------------------------------------
    # API: وضعیت مجموعه
    # --------------------------------------------------------
    # باز یا بسته کردن وضعیت مغازه
    path(
        'api/shop/toggle/',
        views.api_toggle_shop,
        name='api_toggle_shop'
    ),

    # --------------------------------------------------------
    # API: دسته‌بندی دستگاه‌ها
    # --------------------------------------------------------
    # ایجاد دسته‌بندی جدید
    path(
        'api/category/add/',
        views.api_add_category,
        name='api_add_category'
    ),

    # ویرایش دسته‌بندی با شناسه مشخص
    path(
        'api/category/<int:pk>/edit/',
        views.api_edit_category,
        name='api_edit_category'
    ),

    # حذف دسته‌بندی با شناسه مشخص
    path(
        'api/category/<int:pk>/delete/',
        views.api_delete_category,
        name='api_delete_category'
    ),

    # --------------------------------------------------------
    # API: مدیریت دستگاه‌ها و کنسول‌ها
    # --------------------------------------------------------
    # ایجاد دستگاه جدید
    # اطلاعاتی مانند نام، قیمت ساعتی، دسته‌بندی و ظرفیت
    # از طریق POST به ویو ارسال می‌شوند.
    path(
        'api/device/add/',
        views.api_add_device,
        name='api_add_device'
    ),

    # ویرایش دستگاه با شناسه مشخص
    # فیلدهای قابل ویرایش: نام، قیمت، دسته، ظرفیت، فعال
    path(
        'api/device/<int:pk>/edit/',
        views.api_edit_device,
        name='api_edit_device'
    ),

    # حذف دستگاه
    path(
        'api/device/<int:pk>/delete/',
        views.api_delete_device,
        name='api_delete_device'
    ),

    # --------------------------------------------------------
    # API: مدیریت محصولات کافه و فروشگاه
    # --------------------------------------------------------
    # افزودن محصول
    # نوع محصول می‌تواند cafe یا grocery باشد.
    path(
        'api/product/add/',
        views.api_add_product,
        name='api_add_product'
    ),

    # ویرایش محصول با شناسه مشخص
    # فیلدهای قابل ویرایش: نام، قیمت، موجودی، نوع، فعال
    path(
        'api/product/<int:pk>/edit/',
        views.api_edit_product,
        name='api_edit_product'
    ),

    # حذف محصول
    path(
        'api/product/<int:pk>/delete/',
        views.api_delete_product,
        name='api_delete_product'
    ),

    # تغییر موجودی محصول
    # مقدار delta در درخواست POST ارسال می‌شود.
    path(
        'api/product/<int:pk>/stock/',
        views.api_update_stock,
        name='api_update_stock'
    ),

    # --------------------------------------------------------
    # API: مدیریت نشست‌های بازی
    # --------------------------------------------------------
    # شروع نشست روی دستگاه
    # اطلاعات قابل ارسال:
    # device_id، hourly_price، player_count و planned_hours
    path(
        'api/session/start/',
        views.api_session_start,
        name='api_session_start'
    ),

    # پایان نشست
    path(
        'api/session/<int:pk>/end/',
        views.api_session_end,
        name='api_session_end'
    ),

    # --------------------------------------------------------
    # API: سفارش محصولات برای نشست
    # --------------------------------------------------------
    # افزودن محصول کافه یا فروشگاه به صورت‌حساب نشست
    path(
        'api/session/<int:pk>/add-item/',
        views.api_add_item,
        name='api_add_item'
    ),

    # حذف محصول از صورت‌حساب نشست
    path(
        'api/item/<int:pk>/delete/',
        views.api_delete_item,
        name='api_delete_item'
    ),

    # --------------------------------------------------------
    # API: تسویه حساب
    # --------------------------------------------------------
    # ثبت پرداخت، محاسبه مبلغ نهایی و ثبت درآمد
    path(
        'api/session/<int:pk>/pay/',
        views.api_pay,
        name='api_pay'
    ),

    # --------------------------------------------------------
    # سرویس آفلاین (Service Worker)
    # --------------------------------------------------------
    # این مسیر فایل sw.js را با Scope اصلی سایت ارائه می‌کند.
    path(
        'service-worker.js',
        views.service_worker,
        name='service_worker'
    ),
]
