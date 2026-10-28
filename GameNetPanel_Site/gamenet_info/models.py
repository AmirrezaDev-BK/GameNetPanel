from django.core.validators import RegexValidator, MaxLengthValidator
from django.db import models


class Gamenet(models.Model):
    name = models.CharField(
        max_length=70,
        verbose_name="نام گیم‌نت"
    )

    province = models.CharField(
        max_length=100,
        verbose_name="استان"
    )

    city = models.CharField(
        max_length=100,
        verbose_name="شهر"
    )

    address = models.TextField(
        help_text='آدرس خود را وارد کنید ...',
        blank=False,
        verbose_name="آدرس",
        validators=[MaxLengthValidator(400, message="آدرس نمی‌تواند بیشتر از 400 کاراکتر باشد.")]
    )

    class WeekDay(models.TextChoices):
        SATURDAY = 'SAT', 'شنبه'
        SUNDAY = 'SUN', 'یکشنبه'
        MONDAY = 'MON', 'دوشنبه'
        TUESDAY = 'TUE', 'سه‌شنبه'
        WEDNESDAY = 'WED', 'چهارشنبه'
        THURSDAY = 'THU', 'پنجشنبه'
        FRIDAY = 'FRI', 'جمعه'

    week_day_open = models.CharField(
        max_length=3,
        choices=WeekDay.choices,
        default=WeekDay.SATURDAY,
        help_text="روز هفته را انتخاب کنید ...",
        verbose_name="روز های باز"
    )

    time_open = models.TimeField(
        help_text="ساعت باز شدن ...",
        verbose_name="ساعت باز شدن"
    )

    time_close = models.TimeField(
        help_text="ساعت بسته شدن ...",
        verbose_name="ساعت بسته شدن"
    )

    extra_info = models.TextField(
        blank=True,
        null=True,
        verbose_name="اطلاعات تکمیلی",
        help_text="اطلاعات اضافی مثل شماره تلفن دوم، واتساپ... (حداکثر 600 کاراکتر)",
        validators=[MaxLengthValidator(600, message="اطلاعات تکمیلی نمی‌تواند بیشتر از 600 کاراکتر باشد.")]
    )

    phone_regex = RegexValidator(
        regex=r'^09\d{9}$',
        message="شماره تلفن باید فقط شامل عدد باشد، با 09 شروع شود و دقیقاً 11 رقم باشد."
    )

    phone = models.CharField(
        max_length=11,
        validators=[phone_regex],
        help_text="مثلاً 09123456789",
        verbose_name="شماره تلفن"
    )

    bio = models.TextField(
        help_text="چیزی درباره گیم نت خود بنویسید ... (حداکثر 400 کاراکتر)",
        blank=True,
        verbose_name="درباره ما",
        validators=[MaxLengthValidator(400, message="درباره ما نمی‌تواند بیشتر از 400 کاراکتر باشد.")]
    )

    cafe = models.BooleanField(
        default=False,
        verbose_name="کافه دارد"
    )

    shop = models.BooleanField(
        default=False,
        verbose_name="فروشگاه دارد"
    )

    instagram = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name="آیدی اینستاگرام",
        help_text="مثلاً: @my_gamenet"
    )

    class Meta:
        verbose_name = "گیم‌نت"
        verbose_name_plural = "گیم‌نت‌ها"
