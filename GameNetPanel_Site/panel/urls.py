from django.urls import path

from . import views

urlpatterns = [
    # ===== صفحه اصلی پنل =====
    path('', views.panel, name='panel_dashboard'),

    # ===== API: درآمد =====
    path('api/today-income/', views.api_today_income, name='api_today_income'),
    path('api/income/history/', views.api_income_history, name='api_income_history'),
    path('api/income/reset/', views.api_reset_income, name='api_reset_income'),

    # ===== API: مغازه =====
    path('api/shop/toggle/', views.api_toggle_shop, name='api_toggle_shop'),

    # ===== API: دسته‌بندی =====
    path('api/category/add/', views.api_add_category, name='api_add_category'),
    path('api/category/<int:pk>/delete/', views.api_delete_category, name='api_delete_category'),

    # ===== API: دستگاه =====
    path('api/device/add/', views.api_add_device, name='api_add_device'),
    path('api/device/<int:pk>/delete/', views.api_delete_device, name='api_delete_device'),

    # ===== API: محصول بوفه =====
    path('api/product/add/', views.api_add_product, name='api_add_product'),
    path('api/product/<int:pk>/delete/', views.api_delete_product, name='api_delete_product'),
    path('api/product/<int:pk>/stock/', views.api_update_stock, name='api_update_stock'),

    # ===== API: نشست‌ها =====
    path('api/session/start/', views.api_session_start, name='api_session_start'),
    path('api/session/<int:pk>/end/', views.api_session_end, name='api_session_end'),
    path('api/session/<int:pk>/add-item/', views.api_add_item, name='api_add_item'),
    path('api/session/<int:pk>/pay/', views.api_pay, name='api_pay'),
    path('api/item/<int:pk>/delete/', views.api_delete_item, name='api_delete_item'),
]
