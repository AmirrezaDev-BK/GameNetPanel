from django.urls import path

from . import views

urlpatterns = [
    # ============================================================
    # صفحه اصلی پنل
    # ============================================================
    # این مسیر تمپلیت panel.html رو رندر می‌کنه و همه داده‌های لازم
    # (دستگاه‌ها، دسته‌بندی‌ها، محصولات، نشست‌ها، درآمد و ...) رو
    # بهش پاس می‌ده. بقیه مسیرها API هستن و با fetch از JS صدا زده می‌شن.
    path('', views.panel, name='panel_dashboard'),

    # ============================================================
    # API: درآمد
    # ============================================================
    # برگرداندن مجموع درآمد امروز (برای آپدیت هر ۳۰ ثانیه در JS)
    path('api/today-income/', views.api_today_income, name='api_today_income'),

    # برگرداندن لیست تاریخچه درآمد (برای تب «تاریخچه درآمد»)
    path('api/income/history/', views.api_income_history, name='api_income_history'),

    # صفر کردن درآمد امروز (دکمه «صفر کردن درآمد امروز»)
    path('api/income/reset/', views.api_reset_income, name='api_reset_income'),

    # ============================================================
    # API: مغازه
    # ============================================================
    # باز/بسته کردن مغازه (دکمه وضعیت در نوار بالای پنل)
    path('api/shop/toggle/', views.api_toggle_shop, name='api_toggle_shop'),

    # ============================================================
    # API: دسته‌بندی
    # ============================================================
    # افزودن دسته‌بندی جدید (فرم تب «دسته‌بندی»)
    path('api/category/add/', views.api_add_category, name='api_add_category'),

    # حذف دسته‌بندی با شناسه مشخص (دکمه حذف در جدول دسته‌ها)
    path('api/category/<int:pk>/delete/', views.api_delete_category, name='api_delete_category'),

    # ============================================================
    # API: دستگاه
    # ============================================================
    # افزودن دستگاه جدید (فرم تب «دستگاه‌ها»)
    path('api/device/add/', views.api_add_device, name='api_add_device'),

    # حذف دستگاه با شناسه مشخص (دکمه حذف در جدول دستگاه‌ها)
    path('api/device/<int:pk>/delete/', views.api_delete_device, name='api_delete_device'),

    # ============================================================
    # API: محصول بوفه
    # ============================================================
    # افزودن محصول جدید به بوفه (فرم تب «بوفه»)
    path('api/product/add/', views.api_add_product, name='api_add_product'),

    # حذف محصول با شناسه مشخص (دکمه حذف در جدول محصولات)
    path('api/product/<int:pk>/delete/', views.api_delete_product, name='api_delete_product'),

    # تغییر موجودی محصول (دکمه‌های +1 / -1 در جدول محصولات)
    # پارامتر delta در بدنه درخواست ارسال می‌شه (مثبت یا منفی)
    path('api/product/<int:pk>/stock/', views.api_update_stock, name='api_update_stock'),

    # ============================================================
    # API: نشست‌ها
    # ============================================================
    # شروع نشست جدید روی یک دستگاه آزاد (فرم تب «نشست‌ها»)
    path('api/session/start/', views.api_session_start, name='api_session_start'),

    # پایان دادن به نشست (دکمه «پایان نشست» در مودال جزئیات)
    path('api/session/<int:pk>/end/', views.api_session_end, name='api_session_end'),

    # افزودن محصول بوفه به یک نشست (داخل مودال جزئیات نشست)
    path('api/session/<int:pk>/add-item/', views.api_add_item, name='api_add_item'),

    # تسویه نشست و ثبت درآمد (دکمه «تسویه» در مودال جزئیات)
    path('api/session/<int:pk>/pay/', views.api_pay, name='api_pay'),

    # حذف یک آیتم بوفه از نشست (فعلاً در تمپلیت دکمه‌ای براش نیست
    # ولی احتمالاً برای آینده یا نسخه‌های بعدی نگه داشته شده)
    path('api/item/<int:pk>/delete/', views.api_delete_item, name='api_delete_item'),
]
