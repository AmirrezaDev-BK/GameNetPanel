# ============================================================
# ایمپورت‌ها
# ============================================================
from django.contrib.auth.models import User
from django.core.validators import RegexValidator, MaxLengthValidator
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver


# ============================================================
# مدل گیم‌نت
# ============================================================
class Gamenet(models.Model):
    """
    اطلاعات اصلی یک گیم‌نت که توسط صاحب آن ثبت می‌شود.
    هر گیم‌نت به یک کاربر (User) متصل است (رابطه یک‌به‌یک).
    """

    # ----- اتصال به کاربر -----
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,  # اگه کاربر حذف شد، گیم‌نت هم حذف بشه
        related_name='gamenet',  # دسترسی از سمت کاربر: user.gamenet
        verbose_name="کاربر"
    )

    # ----- نام گیم‌نت (یکتا) -----
    name = models.CharField(
        max_length=70,
        unique=True,
        verbose_name="نام گیم‌نت",
        error_messages={
            'unique': 'این نام گیم‌نت قبلاً ثبت شده است.'
        }
    )

    # ----- آدرس -----
    address = models.TextField(
        help_text='آدرس خود را وارد کنید ...',
        verbose_name="آدرس",
        validators=[
            MaxLengthValidator(400, message="حداکثر 400 کاراکتر.")
        ]
    )

    # ----- روزهای هفته (برای انتخاب بازه کاری) -----
    class WeekDay(models.TextChoices):
        SATURDAY = 'SAT', 'شنبه'
        SUNDAY = 'SUN', 'یکشنبه'
        MONDAY = 'MON', 'دوشنبه'
        TUESDAY = 'TUE', 'سه‌شنبه'
        WEDNESDAY = 'WED', 'چهارشنبه'
        THURSDAY = 'THU', 'پنجشنبه'
        FRIDAY = 'FRI', 'جمعه'

    # ----- بازه روزهای کاری -----
    week_day_from = models.CharField(
        max_length=3,
        choices=WeekDay.choices,
        default=WeekDay.SATURDAY,
        verbose_name="باز از روز"
    )
    week_day_to = models.CharField(
        max_length=3,
        choices=WeekDay.choices,
        default=WeekDay.FRIDAY,
        verbose_name="تا روز"
    )

    # ----- ساعت کاری -----
    time_open = models.TimeField(verbose_name="ساعت باز شدن")
    time_close = models.TimeField(verbose_name="ساعت بسته شدن")

    # ----- اطلاعات تکمیلی (اختیاری) -----
    extra_info = models.TextField(
        blank=True,
        null=True,
        verbose_name="اطلاعات تکمیلی",
        validators=[
            MaxLengthValidator(600, message="حداکثر 600 کاراکتر.")
        ]
    )

    # ----- شماره تلفن با اعتبارسنجی -----
    phone_regex = RegexValidator(
        regex=r'^09\d{9}$',
        message="شماره تلفن باید با 09 شروع شود و دقیقاً 11 رقم باشد."
    )
    phone = models.CharField(
        max_length=11,
        validators=[phone_regex],
        help_text="مثلاً 09123456789",
        verbose_name="شماره تلفن"
    )

    # ----- درباره ما (اختیاری) -----
    bio = models.TextField(
        blank=True,
        verbose_name="درباره ما",
        validators=[
            MaxLengthValidator(400, message="حداکثر 400 کاراکتر.")
        ]
    )

    # ----- امکانات -----
    cafe = models.BooleanField(default=False, verbose_name="کافه دارد")
    shop = models.BooleanField(default=False, verbose_name="فروشگاه دارد")

    # ----- اینستاگرام (اختیاری) -----
    instagram = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name="آیدی اینستاگرام"
    )

    # ----- تاریخ ثبت (خودکار) -----
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاریخ ثبت"
    )

    # ----- تنظیمات مدل -----
    class Meta:
        verbose_name = "گیم‌نت"
        verbose_name_plural = "گیم‌نت‌ها"
        ordering = ['-created_at']  # جدیدترین‌ها اول

    # ----- نمایش رشته‌ای -----
    def __str__(self):
        return self.name


# ============================================================
# مدل وضعیت مغازه (باز/بسته + ریست درآمد)
# ============================================================
class ShopStatus(models.Model):
    """
    وضعیت لحظه‌ای مغازه: باز یا بسته.
    هر گیم‌نت دقیقاً یک ShopStatus دارد (یک‌به‌یک).
    """

    gamenet = models.OneToOneField(
        Gamenet,
        on_delete=models.CASCADE,
        related_name='shop_status',  # دسترسی: gamenet.shop_status
        verbose_name="گیم‌نت"
    )

    # ----- آیا مغازه باز است؟ -----
    is_open = models.BooleanField(
        default=False,
        verbose_name="مغازه باز است"
    )

    # ----- زمان باز شدن (برای محاسبه مدت باز بودن) -----
    opened_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="زمان باز شدن"
    )

    # ----- آخرین زمان ریست درآمد (برای محاسبه درآمد امروز) -----
    income_reset_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="آخرین ریست درآمد"
    )

    # ----- تنظیمات مدل -----
    class Meta:
        verbose_name = "وضعیت مغازه"
        verbose_name_plural = "وضعیت مغازه‌ها"

    # ----- نمایش رشته‌ای -----
    def __str__(self):
        status = 'باز' if self.is_open else 'بسته'
        return f"{self.gamenet.name} — {status}"


# ============================================================
# سیگنال: ساخت خودکار ShopStatus هنگام ساخت Gamenet
# ============================================================
@receiver(post_save, sender=Gamenet)
def create_shop_status_for_new_gamenet(sender, instance, created, **kwargs):
    """
    هر بار یک Gamenet جدید ساخته شد، به‌طور خودکار
    یک ShopStatus هم براش ساخته می‌شه تا تو پنل ارور نخوریم.
    """
    if created:
        ShopStatus.objects.get_or_create(gamenet=instance)
