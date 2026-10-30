from django.db import models
from django.utils import timezone

from gamenet_info.models import Gamenet


class DeviceCategory(models.Model):
    gamenet = models.ForeignKey(
        Gamenet, on_delete=models.CASCADE,
        related_name='categories', verbose_name="گیم‌نت"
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
        Gamenet, on_delete=models.CASCADE,
        related_name='devices', verbose_name="گیم‌نت"
    )
    category = models.ForeignKey(
        DeviceCategory, on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='devices', verbose_name="دسته‌بندی"
    )
    name = models.CharField(max_length=50, verbose_name="نام دستگاه")
    hourly_price = models.PositiveIntegerField(
        default=0, verbose_name="قیمت هر ساعت (تومان)"
    )
    is_active = models.BooleanField(default=True, verbose_name="فعال")

    class Meta:
        verbose_name = "دستگاه"
        verbose_name_plural = "دستگاه‌ها"
        unique_together = ('gamenet', 'name')

    def __str__(self):
        return f"{self.gamenet.name} - {self.name}"


class CafeProduct(models.Model):
    gamenet = models.ForeignKey(
        Gamenet, on_delete=models.CASCADE,
        related_name='products', verbose_name="گیم‌نت"
    )
    name = models.CharField(max_length=80, verbose_name="نام محصول")
    price = models.PositiveIntegerField(default=0, verbose_name="قیمت (تومان)")
    stock = models.PositiveIntegerField(default=0, verbose_name="موجودی")

    class Meta:
        verbose_name = "محصول بوفه"
        verbose_name_plural = "محصولات بوفه"
        unique_together = ('gamenet', 'name')

    def __str__(self):
        return f"{self.name} ({self.price} تومان)"


class Session(models.Model):
    gamenet = models.ForeignKey(
        Gamenet, on_delete=models.CASCADE,
        related_name='sessions', verbose_name="گیم‌نت"
    )
    device = models.ForeignKey(
        Device, on_delete=models.CASCADE,
        related_name='sessions', verbose_name="دستگاه"
    )
    started_at = models.DateTimeField(default=timezone.now, verbose_name="شروع")
    ended_at = models.DateTimeField(null=True, blank=True, verbose_name="پایان")
    is_paid = models.BooleanField(default=False, verbose_name="پرداخت شده")

    class Meta:
        verbose_name = "نشست بازی"
        verbose_name_plural = "نشست‌های بازی"
        ordering = ['-started_at']

    def duration_hours(self):
        end = self.ended_at or timezone.now()
        seconds = (end - self.started_at).total_seconds()
        return round(seconds / 3600, 2)

    def device_cost(self):
        return int(self.device.hourly_price * self.duration_hours())

    def cafe_cost(self):
        return sum(item.total_price() for item in self.order_items.all())

    def total_cost(self):
        return self.device_cost() + self.cafe_cost()

    def __str__(self):
        return f"{self.device.name} - {self.started_at:%Y-%m-%d %H:%M}"


class OrderItem(models.Model):
    session = models.ForeignKey(
        Session, on_delete=models.CASCADE,
        related_name='order_items', verbose_name="نشست"
    )
    product = models.ForeignKey(
        CafeProduct, on_delete=models.SET_NULL,
        null=True, related_name='order_items', verbose_name="محصول"
    )
    quantity = models.PositiveIntegerField(default=1, verbose_name="تعداد")
    unit_price = models.PositiveIntegerField(default=0, verbose_name="قیمت واحد")

    def total_price(self):
        return self.quantity * self.unit_price

    def __str__(self):
        return f"{self.product} × {self.quantity}"


# ============================================================
# تاریخچه درآمد — هر تسویه یک رکورد
# ============================================================
class IncomeRecord(models.Model):
    gamenet = models.ForeignKey(
        Gamenet, on_delete=models.CASCADE,
        related_name='income_records', verbose_name="گیم‌نت"
    )
    session = models.OneToOneField(
        Session, on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='income_record', verbose_name="نشست"
    )
    amount = models.PositiveIntegerField(default=0, verbose_name="مبلغ (تومان)")
    device_cost = models.PositiveIntegerField(default=0, verbose_name="هزینه دستگاه")
    cafe_cost = models.PositiveIntegerField(default=0, verbose_name="هزینه بوفه")
    paid_at = models.DateTimeField(default=timezone.now, verbose_name="زمان پرداخت")
    description = models.CharField(max_length=200, blank=True, verbose_name="توضیح")

    class Meta:
        verbose_name = "تاریخچه درآمد"
        verbose_name_plural = "تاریخچه درآمدها"
        ordering = ['-paid_at']

    def __str__(self):
        return f"{self.gamenet.name} — {self.amount} تومان — {self.paid_at:%Y/%m/%d}"
