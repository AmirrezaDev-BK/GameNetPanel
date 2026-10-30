from django.contrib import admin

from .models import DeviceCategory, Device, CafeProduct, Session, OrderItem


@admin.register(DeviceCategory)
class DeviceCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'gamenet')


@admin.register(Device)
class DeviceAdmin(admin.ModelAdmin):
    list_display = ('name', 'gamenet', 'category', 'hourly_price', 'is_active')


@admin.register(CafeProduct)
class CafeProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'gamenet', 'price', 'stock')


@admin.register(Session)
class SessionAdmin(admin.ModelAdmin):
    list_display = ('device', 'started_at', 'ended_at', 'is_paid', 'total_cost')
    list_filter = ('is_paid', 'gamenet')


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ('session', 'product', 'quantity', 'unit_price')
