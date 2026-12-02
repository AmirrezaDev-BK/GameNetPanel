from django.db import models
from django.utils import timezone

from gamenet_info.models import Gamenet


class DeviceCategory(models.Model):
    gamenet = models.ForeignKey(
        Gamenet,
        on_delete=models.CASCADE,
        related_name='categories',
        verbose_name="گیم‌نت"
    )
    name = models.CharField(max_length=50, verbose_name="نام دسته‌بندی")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "دسته‌بندی دستگاه"
        verbose_name_plural = "دسته‌بندی دستگاه‌ها"
        unique_together = ('gamenet', 'name')

    def __str__(self):
        return f"{self.gamenet.name} - {self.name}"


class Device(models.Model):
    gamenet = models.ForeignKey(
        Gamenet,
        on_delete=models.CASCADE,
        related_name='devices',
        verbose_name="گیم‌نت"
    )
    category = models.ForeignKey(
        DeviceCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='devices',
        verbose_name="دسته‌بندی"
    )
    name = models.CharField(max_length=50, verbose_name="نام دستگاه")
    hourly_price = models.PositiveIntegerField(
        default=0,
        verbose_name="قیمت هر ساعت (تومان)"
    )
    seat_count = models.PositiveSmallIntegerField(
        default=1,
        verbose_name="ظرفیت نفرات"
    )
    is_active = models.BooleanField(default=True, verbose_name="فعال")

    class Meta:
        verbose_name = "دستگاه"
        verbose_name_plural = "دستگاه‌ها"
        unique_together = ('gamenet', 'name')

    def __str__(self):
        return f"{self.gamenet.name} - {self.name}"

    def active_players(self):
        return self.sessions.filter(ended_at__isnull=True).aggregate(
            total=models.Sum('player_count')
        )['total'] or 0

    def available_seats(self):
        return max(0, self.seat_count - self.active_players())

    def is_busy(self):
        return self.available_seats() <= 0


class CafeProduct(models.Model):
    class ProductType(models.TextChoices):
        CAFE = 'cafe', 'محصول کافه'
        GROCERY = 'grocery', 'محصول فروشگاه'

    gamenet = models.ForeignKey(
        Gamenet,
        on_delete=models.CASCADE,
        related_name='products',
        verbose_name="گیم‌نت"
    )
    name = models.CharField(max_length=80, verbose_name="نام محصول")
    price = models.PositiveIntegerField(
        default=0,
        verbose_name="قیمت (تومان)"
    )
    stock = models.PositiveIntegerField(default=0, verbose_name="موجودی")
    product_type = models.CharField(
        max_length=20,
        choices=ProductType.choices,
        default=ProductType.CAFE,
        verbose_name="نوع محصول"
    )
    is_active = models.BooleanField(default=True, verbose_name="فعال")

    class Meta:
        verbose_name = "محصول"
        verbose_name_plural = "محصولات"
        unique_together = ('gamenet', 'name')

    def __str__(self):
        return f"{self.name} ({self.price} تومان)"

    def is_available(self):
        return self.is_active and self.stock > 0


class Session(models.Model):
    gamenet = models.ForeignKey(
        Gamenet,
        on_delete=models.CASCADE,
        related_name='sessions',
        verbose_name="گیم‌نت"
    )
    device = models.ForeignKey(
        Device,
        on_delete=models.CASCADE,
        related_name='sessions',
        verbose_name="دستگاه"
    )
    started_at = models.DateTimeField(
        default=timezone.now,
        verbose_name="شروع"
    )
    ended_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="پایان"
    )
    is_paid = models.BooleanField(default=False, verbose_name="پرداخت شده")

    hourly_price = models.PositiveIntegerField(
        default=0,
        verbose_name="قیمت ساعتی نشست (تومان)"
    )
    player_count = models.PositiveSmallIntegerField(
        default=1,
        verbose_name="تعداد بازیکنان"
    )
    planned_hours = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name="مدت رزرو (ساعت)"
    )

    class Meta:
        verbose_name = "نشست بازی"
        verbose_name_plural = "نشست‌های بازی"
        ordering = ['-started_at']
        indexes = [
            models.Index(fields=['gamenet', 'ended_at']),
            models.Index(fields=['device', 'ended_at']),
        ]

    def effective_hourly_price(self):
        return self.hourly_price or self.device.hourly_price

    def duration_hours(self):
        end = self.ended_at or timezone.now()
        seconds = (end - self.started_at).total_seconds()
        return round(max(0, seconds / 3600), 2)

    def remaining_hours(self):
        if self.planned_hours is None:
            return None

        remaining = float(self.planned_hours) - self.duration_hours()
        return max(0, round(remaining, 2))

    def device_cost(self):
        return int(self.effective_hourly_price() * self.duration_hours())

    def cafe_cost(self):
        return sum(
            item.total_price()
            for item in self.order_items.all()
        )

    def total_cost(self):
        return self.device_cost() + self.cafe_cost()

    def __str__(self):
        return f"{self.device.name} - {self.started_at:%Y-%m-%d %H:%M}"


class OrderItem(models.Model):
    session = models.ForeignKey(
        Session,
        on_delete=models.CASCADE,
        related_name='order_items',
        verbose_name="نشست"
    )
    product = models.ForeignKey(
        CafeProduct,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='order_items',
        verbose_name="محصول"
    )
    product_name = models.CharField(
        max_length=80,
        blank=True,
        verbose_name="نام محصول"
    )
    quantity = models.PositiveIntegerField(
        default=1,
        verbose_name="تعداد"
    )
    unit_price = models.PositiveIntegerField(
        default=0,
        verbose_name="قیمت واحد"
    )
    created_at = models.DateTimeField(
        default=timezone.now,
        verbose_name="زمان ثبت سفارش"
    )

    def save(self, *args, **kwargs):
        if self.product and not self.product_name:
            self.product_name = self.product.name
        super().save(*args, **kwargs)

    def total_price(self):
        return self.quantity * self.unit_price

    def __str__(self):
        name = self.product_name or (
            self.product.name if self.product else "محصول حذف‌شده"
        )
        return f"{name} × {self.quantity}"


# ============================================================
# تاریخچه درآمد — هر تسویه یک رکورد
# ============================================================

class IncomeRecord(models.Model):
    gamenet = models.ForeignKey(
        Gamenet,
        on_delete=models.CASCADE,
        related_name='income_records',
        verbose_name="گیم‌نت"
    )
    session = models.OneToOneField(
        Session,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='income_record',
        verbose_name="نشست"
    )
    amount = models.PositiveIntegerField(
        default=0,
        verbose_name="مبلغ (تومان)"
    )
    device_cost = models.PositiveIntegerField(
        default=0,
        verbose_name="هزینه دستگاه"
    )
    cafe_cost = models.PositiveIntegerField(
        default=0,
        verbose_name="هزینه بوفه"
    )
    paid_at = models.DateTimeField(
        default=timezone.now,
        verbose_name="زمان پرداخت"
    )
    description = models.CharField(
        max_length=200,
        blank=True,
        verbose_name="توضیح"
    )

    class Meta:
        verbose_name = "تاریخچه درآمد"
        verbose_name_plural = "تاریخچه درآمدها"
        ordering = ['-paid_at']
        indexes = [
            models.Index(fields=['gamenet', 'paid_at']),
        ]

    def __str__(self):
        return (
            f"{self.gamenet.name} — "
            f"{self.amount} تومان — "
            f"{self.paid_at:%Y/%m/%d}"
        )
