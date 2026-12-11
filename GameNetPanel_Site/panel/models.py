# ============================================================
# وارد کردن کتابخانه‌های مورد نیاز
# ============================================================
from django.db import models  # ابزار مدل‌سازی جنگو
from django.utils import timezone  # برای گرفتن زمان فعلی

from gamenet_info.models import Gamenet  # مدل گیم‌نت از اپ دیگر


# ============================================================
# مدل دسته‌بندی دستگاه‌ها (مثل VIP، PS5، PC)
# ============================================================
class DeviceCategory(models.Model):
    gamenet = models.ForeignKey(  # اتصال به گیم‌نت
        Gamenet,  # مدل مقصد
        on_delete=models.CASCADE,  # با حذف گیم‌نت، دسته هم حذف شود
        related_name='categories',  # دسترسی: gamenet.categories
        verbose_name="گیم‌نت"  # نام نمایشی
    )
    name = models.CharField(  # نام دسته‌بندی
        max_length=50,  # حداکثر ۵۰ کاراکتر
        verbose_name="نام دسته‌بندی"  # نام نمایشی
    )
    created_at = models.DateTimeField(  # تاریخ ایجاد
        auto_now_add=True  # خودکار هنگام ساخت
    )

    class Meta:  # تنظیمات مدل
        verbose_name = "دسته‌بندی دستگاه"  # نام مفرد
        verbose_name_plural = "دسته‌بندی دستگاه‌ها"  # نام جمع
        unique_together = ('gamenet', 'name')  # نام یکتا در هر گیم‌نت

    def __str__(self):  # نمایش رشته‌ای
        return f"{self.gamenet.name} - {self.name}"  # نام گیم‌نت + دسته


# ============================================================
# مدل دستگاه (کامپیوتر، کنسول و ...)
# ============================================================
class Device(models.Model):
    gamenet = models.ForeignKey(  # اتصال به گیم‌نت
        Gamenet,  # مدل مقصد
        on_delete=models.CASCADE,  # با حذف گیم‌نت، دستگاه حذف شود
        related_name='devices',  # دسترسی: gamenet.devices
        verbose_name="گیم‌نت"  # نام نمایشی
    )
    category = models.ForeignKey(  # اتصال به دسته‌بندی
        DeviceCategory,  # مدل مقصد
        on_delete=models.SET_NULL,  # با حذف دسته، دستگاه بماند
        null=True,  # می‌تواند خالی باشد
        blank=True,  # در فرم هم اختیاری
        related_name='devices',  # دسترسی: category.devices
        verbose_name="دسته‌بندی"  # نام نمایشی
    )
    name = models.CharField(  # نام دستگاه
        max_length=50,  # حداکثر ۵۰ کاراکتر
        verbose_name="نام دستگاه"  # نام نمایشی
    )

    # ----- قیمت‌گذاری -----
    hourly_price = models.PositiveIntegerField(  # قیمت کل برای مدت پایه
        default=0,  # پیش‌فرض صفر
        verbose_name="قیمت (تومان)"  # نام نمایشی
    )
    price_base_hours = models.PositiveSmallIntegerField(  # ساعت پایه
        default=1,  # پیش‌فرض ۱ ساعت
        verbose_name="ساعت پایه"  # نام نمایشی
    )
    price_base_minutes = models.PositiveSmallIntegerField(  # دقیقه پایه
        default=0,  # پیش‌فرض ۰ دقیقه
        verbose_name="دقیقه پایه"  # نام نمایشی
    )

    # ----- ظرفیت و وضعیت -----
    seat_count = models.PositiveSmallIntegerField(  # تعداد نفرات قابل بازی
        default=1,  # پیش‌فرض ۱ نفر
        verbose_name="ظرفیت نفرات"  # نام نمایشی
    )
    is_active = models.BooleanField(  # فعال یا غیرفعال
        default=True,  # پیش‌فرض فعال
        verbose_name="فعال"  # نام نمایشی
    )

    class Meta:  # تنظیمات مدل
        verbose_name = "دستگاه"  # نام مفرد
        verbose_name_plural = "دستگاه‌ها"  # نام جمع
        unique_together = ('gamenet', 'name')  # نام یکتا در هر گیم‌نت

    def __str__(self):  # نمایش رشته‌ای
        return f"{self.gamenet.name} - {self.name}"  # نام گیم‌نت + دستگاه

    # ----- متدهای قیمت‌گذاری -----
    def base_minutes(self):  # مدت پایه به دقیقه
        total = self.price_base_hours * 60 + self.price_base_minutes  # تبدیل به دقیقه
        return total if total > 0 else 60  # اگر صفر بود، ۶۰ دقیقه

    def price_per_minute(self):  # قیمت هر دقیقه
        return self.hourly_price / self.base_minutes()  # تقسیم قیمت بر دقیقه

    def base_label(self):  # متن نمایشی مدت پایه
        if self.price_base_minutes == 0:  # اگر دقیقه صفر بود
            return f"{self.price_base_hours} ساعت"  # فقط ساعت
        if self.price_base_hours == 0:  # اگر ساعت صفر بود
            return f"{self.price_base_minutes} دقیقه"  # فقط دقیقه
        return f"{self.price_base_hours} ساعت و {self.price_base_minutes} دقیقه"  # هر دو

    # ----- متدهای وضعیت دستگاه -----
    def active_players(self):  # تعداد بازیکنان فعال
        return self.sessions.filter(ended_at__isnull=True).aggregate(  # نشست‌های فعال
            total=models.Sum('player_count')  # جمع تعداد بازیکنان
        )['total'] or 0  # اگر خالی بود، صفر

    def available_seats(self):  # ظرفیت خالی
        return max(0, self.seat_count - self.active_players())  # حداقل صفر

    def is_busy(self):  # آیا پر است؟
        return self.available_seats() <= 0  # اگر ظرفیت خالی صفر بود، پر است


# ============================================================
# مدل محصولات کافه و فروشگاه
# ============================================================
class CafeProduct(models.Model):
    class ProductType(models.TextChoices):  # انواع محصول
        CAFE = 'cafe', 'محصول کافه'  # نوع کافه
        GROCERY = 'grocery', 'محصول فروشگاه'  # نوع فروشگاه

    gamenet = models.ForeignKey(  # اتصال به گیم‌نت
        Gamenet,  # مدل مقصد
        on_delete=models.CASCADE,  # با حذف گیم‌نت، محصول حذف شود
        related_name='products',  # دسترسی: gamenet.products
        verbose_name="گیم‌نت"  # نام نمایشی
    )
    name = models.CharField(  # نام محصول
        max_length=80,  # حداکثر ۸۰ کاراکتر
        verbose_name="نام محصول"  # نام نمایشی
    )
    price = models.PositiveIntegerField(  # قیمت فروش
        default=0,  # پیش‌فرض صفر
        verbose_name="قیمت (تومان)"  # نام نمایشی
    )
    stock = models.PositiveIntegerField(  # موجودی انبار
        default=0,  # پیش‌فرض صفر
        verbose_name="موجودی"  # نام نمایشی
    )
    product_type = models.CharField(  # نوع محصول
        max_length=20,  # حداکثر ۲۰ کاراکتر
        choices=ProductType.choices,  # گزینه‌های بالا
        default=ProductType.CAFE,  # پیش‌فرض کافه
        verbose_name="نوع محصول"  # نام نمایشی
    )
    is_active = models.BooleanField(  # فعال یا غیرفعال
        default=True,  # پیش‌فرض فعال
        verbose_name="فعال"  # نام نمایشی
    )

    class Meta:  # تنظیمات مدل
        verbose_name = "محصول"  # نام مفرد
        verbose_name_plural = "محصولات"  # نام جمع
        unique_together = ('gamenet', 'name')  # نام یکتا در هر گیم‌نت

    def __str__(self):  # نمایش رشته‌ای
        return f"{self.name} ({self.price} تومان)"  # نام + قیمت

    def is_available(self):  # آیا قابل فروش است؟
        return self.is_active and self.stock > 0  # فعال و موجود


# ============================================================
# مدل نشست بازی
# ============================================================
class Session(models.Model):
    gamenet = models.ForeignKey(  # اتصال به گیم‌نت
        Gamenet,  # مدل مقصد
        on_delete=models.CASCADE,  # با حذف گیم‌نت، نشست حذف شود
        related_name='sessions',  # دسترسی: gamenet.sessions
        verbose_name="گیم‌نت"  # نام نمایشی
    )
    device = models.ForeignKey(  # اتصال به دستگاه
        Device,  # مدل مقصد
        on_delete=models.CASCADE,  # با حذف دستگاه، نشست حذف شود
        related_name='sessions',  # دسترسی: device.sessions
        verbose_name="دستگاه"  # نام نمایشی
    )
    started_at = models.DateTimeField(  # زمان شروع
        default=timezone.now,  # پیش‌فرض همین لحظه
        verbose_name="شروع"  # نام نمایشی
    )
    ended_at = models.DateTimeField(  # زمان پایان
        null=True,  # می‌تواند خالی باشد (نشست فعال)
        blank=True,  # در فرم هم اختیاری
        verbose_name="پایان"  # نام نمایشی
    )
    is_paid = models.BooleanField(  # آیا تسویه شده؟
        default=False,  # پیش‌فرض خیر
        verbose_name="پرداخت شده"  # نام نمایشی
    )

    # ----- قیمت و بازیکنان -----
    hourly_price = models.PositiveIntegerField(  # قیمت ساعتی ثبت‌شده هنگام شروع
        default=0,  # پیش‌فرض صفر (یعنی از دستگاه)
        verbose_name="قیمت ساعتی نشست (تومان)"  # نام نمایشی
    )
    player_count = models.PositiveSmallIntegerField(  # تعداد بازیکنان
        default=1,  # پیش‌فرض ۱ نفر
        verbose_name="تعداد بازیکنان"  # نام نمایشی
    )
    planned_hours = models.DecimalField(  # مدت رزرو
        max_digits=6,  # حداکثر ۶ رقم
        decimal_places=2,  # ۲ رقم اعشار
        null=True,  # می‌تواند خالی باشد
        blank=True,  # در فرم هم اختیاری
        verbose_name="مدت رزرو (ساعت)"  # نام نمایشی
    )

    class Meta:  # تنظیمات مدل
        verbose_name = "نشست بازی"  # نام مفرد
        verbose_name_plural = "نشست‌های بازی"  # نام جمع
        ordering = ['-started_at']  # جدیدترین‌ها اول
        indexes = [  # ایندکس برای جستجوی سریع
            models.Index(fields=['gamenet', 'ended_at']),  # ایندکس گیم‌نت + وضعیت
            models.Index(fields=['device', 'ended_at']),  # ایندکس دستگاه + وضعیت
        ]

    # ----- متدهای زمان -----
    def effective_hourly_price(self):  # قیمت ساعتی مؤثر
        return self.hourly_price or self.device.hourly_price  # اگر صفر بود، از دستگاه

    def duration_hours(self):  # مدت به ساعت
        end = self.ended_at or timezone.now()  # پایان یا همین لحظه
        seconds = (end - self.started_at).total_seconds()  # اختلاف ثانیه
        return round(max(0, seconds / 3600), 2)  # تبدیل به ساعت

    def duration_minutes(self):  # مدت به دقیقه
        end = self.ended_at or timezone.now()  # پایان یا همین لحظه
        seconds = (end - self.started_at).total_seconds()  # اختلاف ثانیه
        return max(0, seconds / 60)  # تبدیل به دقیقه

    def remaining_hours(self):  # مدت باقی‌مانده رزرو
        if self.planned_hours is None:  # اگر رزرو تعیین نشده
            return None  # هیچ
        remaining = float(self.planned_hours) - self.duration_hours()  # اختلاف
        return max(0, round(remaining, 2))  # حداقل صفر

    # ----- متدهای قیمت -----
    def price_per_minute(self):  # قیمت هر دقیقه
        device = self.device  # دستگاه نشست
        base_minutes = device.price_base_hours * 60 + device.price_base_minutes  # مدت پایه
        if base_minutes <= 0:  # اگر نامعتبر بود
            base_minutes = 60  # ۶۰ دقیقه فرض کن
        return self.effective_hourly_price() / base_minutes  # تقسیم قیمت بر دقیقه

    def device_cost(self):  # هزینه دستگاه
        return int(self.price_per_minute() * self.duration_minutes())  # قیمت × دقیقه

    def cafe_cost(self):  # هزینه کافه
        return sum(  # جمع
            item.total_price()  # قیمت کل هر سفارش
            for item in self.order_items.all()  # همه سفارش‌ها
        )

    def total_cost(self):  # مجموع هزینه
        return self.device_cost() + self.cafe_cost()  # دستگاه + کافه

    def __str__(self):  # نمایش رشته‌ای
        return f"{self.device.name} - {self.started_at:%Y-%m-%d %H:%M}"  # نام + زمان


# ============================================================
# مدل سفارش محصولات (هر آیتم در صورت‌حساب نشست)
# ============================================================
class OrderItem(models.Model):
    session = models.ForeignKey(  # اتصال به نشست
        Session,  # مدل مقصد
        on_delete=models.CASCADE,  # با حذف نشست، سفارش حذف شود
        related_name='order_items',  # دسترسی: session.order_items
        verbose_name="نشست"  # نام نمایشی
    )
    product = models.ForeignKey(  # اتصال به محصول
        CafeProduct,  # مدل مقصد
        on_delete=models.SET_NULL,  # با حذف محصول، سفارش بماند
        null=True,  # می‌تواند خالی باشد
        blank=True,  # در فرم هم اختیاری
        related_name='order_items',  # دسترسی: product.order_items
        verbose_name="محصول"  # نام نمایشی
    )
    product_name = models.CharField(  # نام محصول (ذخیره‌شده)
        max_length=80,  # حداکثر ۸۰ کاراکتر
        blank=True,  # می‌تواند خالی باشد
        verbose_name="نام محصول"  # نام نمایشی
    )
    quantity = models.PositiveIntegerField(  # تعداد سفارش
        default=1,  # پیش‌فرض ۱
        verbose_name="تعداد"  # نام نمایشی
    )
    unit_price = models.PositiveIntegerField(  # قیمت هر واحد
        default=0,  # پیش‌فرض صفر
        verbose_name="قیمت واحد"  # نام نمایشی
    )
    created_at = models.DateTimeField(  # زمان ثبت سفارش
        default=timezone.now,  # پیش‌فرض همین لحظه
        verbose_name="زمان ثبت سفارش"  # نام نمایشی
    )

    def save(self, *args, **kwargs):  # بازنویسی ذخیره
        if self.product and not self.product_name:  # اگر محصول دارد ولی نامش خالی
            self.product_name = self.product.name  # نام محصول را کپی کن
        super().save(*args, **kwargs)  # ذخیره عادی

    def total_price(self):  # قیمت کل سفارش
        return self.quantity * self.unit_price  # تعداد × قیمت واحد

    def __str__(self):  # نمایش رشته‌ای
        name = self.product_name or (  # نام محصول
            self.product.name if self.product else "محصول حذف‌شده"  # یا متن جایگزین
        )
        return f"{name} × {self.quantity}"  # نام × تعداد


# ============================================================
# مدل تاریخچه درآمد (هر تسویه یک رکورد)
# ============================================================
class IncomeRecord(models.Model):
    gamenet = models.ForeignKey(  # اتصال به گیم‌نت
        Gamenet,  # مدل مقصد
        on_delete=models.CASCADE,  # با حذف گیم‌نت، رکورد حذف شود
        related_name='income_records',  # دسترسی: gamenet.income_records
        verbose_name="گیم‌نت"  # نام نمایشی
    )
    session = models.OneToOneField(  # اتصال یک‌به‌یک به نشست
        Session,  # مدل مقصد
        on_delete=models.SET_NULL,  # با حذف نشست، رکورد بماند
        null=True,  # می‌تواند خالی باشد
        blank=True,  # در فرم هم اختیاری
        related_name='income_record',  # دسترسی: session.income_record
        verbose_name="نشست"  # نام نمایشی
    )
    amount = models.PositiveIntegerField(  # مبلغ کل
        default=0,  # پیش‌فرض صفر
        verbose_name="مبلغ (تومان)"  # نام نمایشی
    )
    device_cost = models.PositiveIntegerField(  # هزینه دستگاه
        default=0,  # پیش‌فرض صفر
        verbose_name="هزینه دستگاه"  # نام نمایشی
    )
    cafe_cost = models.PositiveIntegerField(  # هزینه کافه
        default=0,  # پیش‌فرض صفر
        verbose_name="هزینه بوفه"  # نام نمایشی
    )
    paid_at = models.DateTimeField(  # زمان پرداخت
        default=timezone.now,  # پیش‌فرض همین لحظه
        verbose_name="زمان پرداخت"  # نام نمایشی
    )
    description = models.CharField(  # توضیحات
        max_length=200,  # حداکثر ۲۰۰ کاراکتر
        blank=True,  # می‌تواند خالی باشد
        verbose_name="توضیح"  # نام نمایشی
    )

    class Meta:  # تنظیمات مدل
        verbose_name = "تاریخچه درآمد"  # نام مفرد
        verbose_name_plural = "تاریخچه درآمدها"  # نام جمع
        ordering = ['-paid_at']  # جدیدترین‌ها اول
        indexes = [  # ایندکس جستجو
            models.Index(fields=['gamenet', 'paid_at']),  # گیم‌نت + زمان
        ]

    def __str__(self):  # نمایش رشته‌ای
        return (  # ترکیب
            f"{self.gamenet.name} — "  # نام گیم‌نت
            f"{self.amount} تومان — "  # مبلغ
            f"{self.paid_at:%Y/%m/%d}"  # تاریخ
        )
