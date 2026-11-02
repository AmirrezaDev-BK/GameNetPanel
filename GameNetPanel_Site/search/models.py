# models.py
from django.db import models
from django.contrib.auth.models import User


class GameNet(models.Model):
    """اطلاعات کسب‌وکار گیم‌نت (به‌ازای هر مالک یک رکورد)."""

    # ─── 1) اطلاعات کسب‌وکار ────────────────────────────────
    name = models.CharField('نام گیم‌نت', max_length=60)
    description = models.TextField('توضیحات کوتاه', blank=True, default='')
    phone = models.CharField('شماره تماس', max_length=30, blank=True, default='')
    address = models.TextField('آدرس کامل', blank=True, default='')
    closed_on_public_holidays = models.BooleanField(
        'در روزهای تعطیل تقویم بسته است', default=False
    )

    # ─── 2) موقعیت مکانی ────────────────────────────────────
    province = models.CharField('استان', max_length=50, blank=True, default='')
    city = models.CharField('شهر', max_length=50, blank=True, default='')
    neighborhood = models.CharField('محله', max_length=50, blank=True, default='')

    # ─── 3) امکانات ─────────────────────────────────────────
    # لیستی از کلیدها: ps5, ps4, pc-gaming, fast-internet, vip-room,
    #                  buffet, group-play, ventilation, reservation
    amenities = models.JSONField('امکانات', default=list, blank=True)

    # ─── 4) دستگاه‌ها ────────────────────────────────────────
    computer_count = models.PositiveIntegerField('تعداد کامپیوتر', default=0)
    console_count = models.PositiveIntegerField('تعداد کنسول', default=0)

    # ─── 5) قیمت‌ها (تومان / ساعتی) ──────────────────────────
    price_pc = models.PositiveIntegerField('قیمت کامپیوتر', default=0)
    price_ps5 = models.PositiveIntegerField('قیمت PS5', default=0)
    price_ps4 = models.PositiveIntegerField('قیمت PS4', default=0)
    price_vip = models.PositiveIntegerField('قیمت اتاق VIP', default=0)

    # ─── 7) انتشار ──────────────────────────────────────────
    publish = models.BooleanField('وضعیت انتشار', default=True)

    # ─── 8) تصاویر ──────────────────────────────────────────
    # لیست دیکشنری‌ها مثل: [{"url": "/media/...", "icon": "🖼️"}, ...]
    photos = models.JSONField('تصاویر', default=list, blank=True)

    # ─── متادیتا ────────────────────────────────────────────
    owner = models.ForeignKey(
        User, on_delete=models.CASCADE, null=True, blank=True,
        related_name='gamenets', verbose_name='مالک'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'گیم‌نت'
        verbose_name_plural = 'گیم‌نت‌ها'
        ordering = ['-created_at']

    def __str__(self):
        return self.name or f'GameNet #{self.pk}'


class WorkingHours(models.Model):
    """ساعت کاری هر روز هفته (۷ ردیف به‌ازای هر گیم‌نت)."""

    DAYS = ['شنبه', 'یکشنبه', 'دوشنبه', 'سه‌شنبه', 'چهارشنبه', 'پنجشنبه', 'جمعه']
    DAY_CHOICES = [(i, name) for i, name in enumerate(DAYS)]

    gamenet = models.ForeignKey(
        GameNet, on_delete=models.CASCADE,
        related_name='working_hours', verbose_name='گیم‌نت'
    )
    day_index = models.PositiveSmallIntegerField('روز هفته', choices=DAY_CHOICES)

    is_closed = models.BooleanField('تعطیل است', default=False)
    is_24h = models.BooleanField('۲۴ ساعته', default=False)
    # [{"open": "09:00", "close": "13:00"}, {"open": "16:00", "close": "23:00"}]
    shifts = models.JSONField('شیفت‌ها', default=list, blank=True)
    note = models.CharField('توضیح اختیاری', max_length=200, blank=True, default='')

    class Meta:
        verbose_name = 'ساعت کاری'
        verbose_name_plural = 'ساعات کاری'
        ordering = ['day_index']
        unique_together = [['gamenet', 'day_index']]

    @property
    def day(self):
        """نام فارسی روز هفته."""
        return self.DAYS[self.day_index] if 0 <= self.day_index < 7 else ''

    def __str__(self):
        return f'{self.gamenet.name} — {self.day}'


class UserPreference(models.Model):
    """تنظیمات ظاهری کاربر (مثلاً theme)."""

    THEME_CHOICES = [('dark', 'Dark'), ('light', 'Light')]

    user = models.OneToOneField(
        User, on_delete=models.CASCADE, null=True, blank=True,
        related_name='preference'
    )
    theme = models.CharField('تم', max_length=10, choices=THEME_CHOICES, default='dark')

    class Meta:
        verbose_name = 'تنظیم کاربر'
        verbose_name_plural = 'تنظیمات کاربران'

    def __str__(self):
        return f'{self.user or "?"} — {self.theme}'