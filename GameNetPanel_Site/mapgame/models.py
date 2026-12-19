from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


# فهرست امکانات قابل انتخاب برای گیم‌نت
class GameNetFeature(models.Model):
    slug = models.SlugField(max_length=30, unique=True, verbose_name="شناسه")
    label = models.CharField(max_length=60, verbose_name="عنوان")
    emoji = models.CharField(max_length=12, default="🎮", verbose_name="آیکن")
    is_active = models.BooleanField(default=True, verbose_name="فعال")
    sort_order = models.PositiveSmallIntegerField(default=0, verbose_name="ترتیب")

    class Meta:
        ordering = ("sort_order", "label")
        verbose_name = "امکان گیم‌نت"
        verbose_name_plural = "امکانات گیم‌نت"

    def __str__(self):
        return self.label


# اطلاعات مخصوص نمایش گیم‌نت روی نقشه
class GameNetMapProfile(models.Model):
    gamenet = models.OneToOneField("gamenet_info.Gamenet", on_delete=models.CASCADE,
                                   related_name="mapgame_profile", verbose_name="گیم‌نت")
    province = models.CharField(max_length=80, blank=True, verbose_name="استان")
    city = models.CharField(max_length=80, db_index=True, verbose_name="شهر")
    latitude = models.DecimalField(max_digits=9, decimal_places=6,
                                   validators=[MinValueValidator(-90), MaxValueValidator(90)], verbose_name="عرض جغرافیایی")
    longitude = models.DecimalField(max_digits=9, decimal_places=6,
                                    validators=[MinValueValidator(-180), MaxValueValidator(180)], verbose_name="طول جغرافیایی")
    hourly_price = models.PositiveIntegerField(default=0, verbose_name="قیمت هر ساعت (تومان)")
    rating = models.DecimalField(max_digits=2, decimal_places=1, default=0,
                                 validators=[MinValueValidator(0), MaxValueValidator(5)], verbose_name="امتیاز")
    rating_count = models.PositiveIntegerField(default=0, verbose_name="تعداد امتیازها")
    emoji = models.CharField(max_length=12, default="🎮", verbose_name="نماد")
    features = models.ManyToManyField(GameNetFeature, blank=True, related_name="gamenet_profiles", verbose_name="امکانات")
    is_published = models.BooleanField(default=True, db_index=True, verbose_name="نمایش در نقشه")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-updated_at",)
        verbose_name = "اطلاعات نقشه گیم‌نت"
        verbose_name_plural = "اطلاعات نقشه گیم‌نت‌ها"

    def __str__(self):
        return f"{self.gamenet.name} - {self.city}"


# تصویر یا ویدیوی معرفی گیم‌نت
class GameNetMedia(models.Model):
    class MediaType(models.TextChoices):
        IMAGE = "image", "تصویر"
        VIDEO = "video", "ویدیو"

    profile = models.ForeignKey(GameNetMapProfile, on_delete=models.CASCADE,
                                related_name="media_items", verbose_name="گیم‌نت")
    media_type = models.CharField(max_length=10, choices=MediaType.choices, default=MediaType.IMAGE)
    title = models.CharField(max_length=120, blank=True, verbose_name="عنوان")
    url = models.URLField(max_length=1000, verbose_name="آدرس فایل")
    is_cover = models.BooleanField(default=False, verbose_name="تصویر اصلی")
    sort_order = models.PositiveSmallIntegerField(default=0, verbose_name="ترتیب")

    class Meta:
        ordering = ("-is_cover", "sort_order", "id")
        verbose_name = "رسانه گیم‌نت"
        verbose_name_plural = "رسانه‌های گیم‌نت"

    def __str__(self):
        return self.title or f"{self.profile} - {self.get_media_type_display()}"
