# ایمپورت ماژول models از جنگو برای ساخت مدلهای دیتابیس
from django.db import models


# تعریف کلاس Post که یک جدول در دیتابیس میسازد
class Post(models.Model):
    """مدل پست بلاگ"""

    # فیلد عنوان پست - متن کوتاه با حداکثر ۲۰۰ کاراکتر
    title = models.CharField(max_length=200)

    # فیلد تصویر پست - از نوع ImageField
    # upload_to='image/' → فایل در پوشه image داخل MEDIA_ROOT ذخیره میشود
    # blank=True → در فرم ادمین وارد کردن تصویر اختیاری است
    # null=True → در دیتابیس میتواند خالی (NULL) باشد
    # verbose_name='تصویر' → نام نمایشی فیلد در فرم ادمین
    blog_image = models.ImageField(
        upload_to=r'E:\GameNetPanel\GameNetPanel_Site\static\blog_image',
        blank=True,
        null=True,
        verbose_name='تصویر',
    )

    # فیلد محتوای پست - متن بلند و نامحدود
    content = models.TextField()

    # فیلد تاریخ ایجاد پست
    # auto_now_add=True → هنگام ساخت پست، تاریخ بهصورت خودکار ثبت میشود
    # و دیگر قابل تغییر نیست
    created_at = models.DateTimeField(auto_now_add=True)

    # متد __str__ برای تعیین نمایش متنی آبجکت در پنل ادمین
    # بهجای نمایش "Post object (1)"، عنوان پست نمایش داده میشود
    def __str__(self):
        # برگرداندن عنوان پست بهعنوان نمایش متنی
        return self.title
