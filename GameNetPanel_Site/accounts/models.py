from datetime import timedelta
from django.conf import settings
from django.db import models
from django.utils import timezone


# پروفایل قدیمی برای حفظ سازگاری و داده‌های قبلی
class UserProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                related_name="profile", verbose_name="کاربر")
    phone = models.CharField(max_length=11, unique=True, verbose_name="شماره موبایل")
    phone_verified = models.BooleanField(default=False, verbose_name="موبایل تأیید شده")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.phone}"


# کدهای قبلی OTP برای توسعه احراز هویت آینده نگه داشته شده‌اند
class VerificationCode(models.Model):
    class Purpose(models.TextChoices):
        LOGIN = "login", "ورود پیامکی"
        RESET_PASSWORD = "reset_password", "بازیابی رمز عبور"

    profile = models.ForeignKey(UserProfile, on_delete=models.CASCADE,
                                related_name="verification_codes")
    code_hash = models.CharField(max_length=128)
    purpose = models.CharField(max_length=20, choices=Purpose.choices)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
    is_used = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["profile", "purpose", "is_used"])]

    @property
    def is_valid(self):
        return not self.is_used and self.attempts < 5 and timezone.now() < self.expires_at

    @classmethod
    def expiry_time(cls):
        return timezone.now() + timedelta(minutes=3)
