from django.contrib.auth.models import User
from django.core.validators import RegexValidator, MaxLengthValidator
from django.db import models


class Gamenet(models.Model):
    user = models.OneToOneField(
        User, on_delete=models.CASCADE,
        related_name='gamenet', verbose_name="کاربر"
    )
    name = models.CharField(
        max_length=70, unique=True, verbose_name="نام گیم‌نت",
        error_messages={'unique': 'این نام گیم‌نت قبلاً ثبت شده است.'}
    )
    address = models.TextField(
        help_text='آدرس خود را وارد کنید ...', verbose_name="آدرس",
        validators=[MaxLengthValidator(400, message="حداکثر 400 کاراکتر.")]
    )

    class WeekDay(models.TextChoices):
        SATURDAY = 'SAT', 'شنبه'
        SUNDAY = 'SUN', 'یکشنبه'
        MONDAY = 'MON', 'دوشنبه'
        TUESDAY = 'TUE', 'سه‌شنبه'
        WEDNESDAY = 'WED', 'چهارشنبه'
        THURSDAY = 'THU', 'پنجشنبه'
        FRIDAY = 'FRI', 'جمعه'

    week_day_from = models.CharField(
        max_length=3, choices=WeekDay.choices,
        default=WeekDay.SATURDAY, verbose_name="باز از روز"
    )
    week_day_to = models.CharField(
        max_length=3, choices=WeekDay.choices,
        default=WeekDay.FRIDAY, verbose_name="تا روز"
    )
    time_open = models.TimeField(verbose_name="ساعت باز شدن")
    time_close = models.TimeField(verbose_name="ساعت بسته شدن")

    extra_info = models.TextField(
        blank=True, null=True, verbose_name="اطلاعات تکمیلی",
        validators=[MaxLengthValidator(600, message="حداکثر 600 کاراکتر.")]
    )
    phone_regex = RegexValidator(
        regex=r'^09\d{9}$',
        message="شماره تلفن باید با 09 شروع شود و دقیقاً 11 رقم باشد."
    )
    phone = models.CharField(
        max_length=11, validators=[phone_regex],
        help_text="مثلاً 09123456789", verbose_name="شماره تلفن"
    )
    bio = models.TextField(
        blank=True, verbose_name="درباره ما",
        validators=[MaxLengthValidator(400, message="حداکثر 400 کاراکتر.")]
    )
    cafe = models.BooleanField(default=False, verbose_name="کافه دارد")
    shop = models.BooleanField(default=False, verbose_name="فروشگاه دارد")
    instagram = models.CharField(
        max_length=100, blank=True, null=True, verbose_name="آیدی اینستاگرام"
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="تاریخ ثبت")

    class Meta:
        verbose_name = "گیم‌نت"
        verbose_name_plural = "گیم‌نت‌ها"
        ordering = ['-created_at']

    def __str__(self):
        return self.name


# ============================================================
# وضعیت مغازه (باز/بسته + ریست درآمد)
# ============================================================
class ShopStatus(models.Model):
    gamenet = models.OneToOneField(
        Gamenet, on_delete=models.CASCADE,
        related_name='shop_status', verbose_name="گیم‌نت"
    )
    is_open = models.BooleanField(default=False, verbose_name="مغازه باز است")
    opened_at = models.DateTimeField(null=True, blank=True, verbose_name="زمان باز شدن")
    income_reset_at = models.DateTimeField(
        null=True, blank=True, verbose_name="آخرین ریست درآمد"
    )

    class Meta:
        verbose_name = "وضعیت مغازه"
        verbose_name_plural = "وضعیت مغازه‌ها"

    def __str__(self):
        return f"{self.gamenet.name} — {'باز' if self.is_open else 'بسته'}"
