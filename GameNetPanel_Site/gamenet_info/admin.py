from django.contrib import admin
from django.utils.html import format_html

from .models import Gamenet, ShopStatus


# ============================================================
# Inline: وضعیت مغازه داخل صفحه گیم‌نت
# ============================================================
class ShopStatusInline(admin.StackedInline):
    model = ShopStatus
    can_delete = False
    verbose_name = "وضعیت مغازه"
    verbose_name_plural = "وضعیت مغازه"
    fk_name = "gamenet"


# ============================================================
# ادمین گیم‌نت
# ============================================================
@admin.register(Gamenet)
class GamenetAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "user",
        "phone",
        "week_day_range",
        "time_range",
        "cafe_badge",
        "shop_badge",
        "created_at",
    )
    list_filter = ("cafe", "shop", "week_day_from", "week_day_to", "created_at")
    search_fields = ("name", "phone", "address", "user__username")
    readonly_fields = ("created_at",)
    ordering = ("-created_at",)
    list_per_page = 25

    inlines = [ShopStatusInline]

    fieldsets = (
        ("اطلاعات ورود", {
            "fields": ("user",)
        }),
        ("مشخصات اصلی", {
            "fields": ("name", "address", "phone", "instagram")
        }),
        ("ساعت کاری", {
            "fields": ("week_day_from", "week_day_to", "time_open", "time_close")
        }),
        ("امکانات", {
            "fields": ("cafe", "shop")
        }),
        ("توضیحات", {
            "fields": ("bio", "extra_info")
        }),
        ("تاریخ", {
            "fields": ("created_at",),
            "classes": ("collapse",)
        }),
    )

    # ----- ستون‌های سفارشی -----

    @admin.display(description="بازه روزها")
    def week_day_range(self, obj):
        return f"{obj.get_week_day_from_display()} تا {obj.get_week_day_to_display()}"

    @admin.display(description="ساعت کاری")
    def time_range(self, obj):
        return f"{obj.time_open.strftime('%H:%M')} - {obj.time_close.strftime('%H:%M')}"

    @admin.display(description="کافه", boolean=True)
    def cafe_badge(self, obj):
        return obj.cafe

    @admin.display(description="فروشگاه", boolean=True)
    def shop_badge(self, obj):
        return obj.shop


# ============================================================
# ادمین وضعیت مغازه ...
# ============================================================
@admin.register(ShopStatus)
class ShopStatusAdmin(admin.ModelAdmin):
    list_display = (
        "gamenet",
        "status_badge",
        "opened_at",
        "income_reset_at",
    )
    list_filter = ("is_open", "opened_at")
    search_fields = ("gamenet__name",)
    readonly_fields = ("opened_at", "income_reset_at")
    ordering = ("-opened_at",)
    list_per_page = 25

    @admin.display(description="وضعیت")
    def status_badge(self, obj):
        if obj.is_open:
            return format_html(
                '<span style="color:#2ea043; font-weight:700;">🟢 باز</span>'
            )
        return format_html(
            '<span style="color:#dc3545; font-weight:700;">🔴 بسته</span>'
        )
