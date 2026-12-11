# ============================================================
# وارد کردن کتابخانه‌های مورد نیاز
# ============================================================
from django import forms  # ابزار فرم‌سازی جنگو

from .models import (  # مدل‌های همین اپ
    DeviceCategory,  # مدل دسته‌بندی دستگاه
    Device,  # مدل دستگاه
    CafeProduct,  # مدل محصول کافه/فروشگاه
)


# ============================================================
# فرم دسته‌بندی دستگاه
# ============================================================
class DeviceCategoryForm(forms.ModelForm):  # فرم مبتنی بر مدل
    class Meta:  # تنظیمات فرم
        model = DeviceCategory  # مدل پایه
        fields = ['name']  # فقط فیلد نام
        widgets = {  # تنظیم ویجت‌ها
            'name': forms.TextInput(attrs={  # ورودی متنی
                'placeholder': 'مثلاً VIP، معمولی',  # متن راهنما
                'class': 'form-input',  # کلاس CSS
            }),
        }


# ============================================================
# فرم دستگاه (با ساعت و دقیقه پایه)
# ============================================================
class DeviceForm(forms.ModelForm):  # فرم مبتنی بر مدل
    class Meta:  # تنظیمات فرم
        model = Device  # مدل پایه
        fields = [  # فیلدهای فرم
            'name',  # نام دستگاه
            'category',  # دسته‌بندی
            'hourly_price',  # قیمت کل
            'price_base_hours',  # ساعت پایه
            'price_base_minutes',  # دقیقه پایه
            'is_active',  # فعال/غیرفعال
        ]
        widgets = {  # تنظیم ویجت‌ها
            'name': forms.TextInput(attrs={  # ورودی متنی نام
                'placeholder': 'مثلاً PC-01',  # متن راهنما
                'class': 'form-input',  # کلاس CSS
            }),
            'hourly_price': forms.NumberInput(attrs={  # ورودی عددی قیمت
                'placeholder': 'قیمت (تومان)',  # متن راهنما
                'min': 0,  # حداقل صفر
                'class': 'form-input',  # کلاس CSS
            }),
            'price_base_hours': forms.NumberInput(attrs={  # ورودی عددی ساعت پایه
                'min': 0,  # حداقل صفر
                'value': 1,  # پیش‌فرض ۱
                'class': 'form-input',  # کلاس CSS
            }),
            'price_base_minutes': forms.NumberInput(attrs={  # ورودی عددی دقیقه پایه
                'min': 0,  # حداقل صفر
                'max': 59,  # حداکثر ۵۹
                'value': 0,  # پیش‌فرض ۰
                'class': 'form-input',  # کلاس CSS
            }),
            'category': forms.Select(attrs={  # منوی کشویی دسته‌بندی
                'class': 'form-input',  # کلاس CSS
            }),
            'is_active': forms.CheckboxInput(attrs={  # چک‌باکس فعال
                'class': 'form-checkbox',  # کلاس CSS
            }),
        }

    # ===== اعتبارسنجی سفارشی =====
    def clean(self):  # بازنویسی پاک‌سازی
        cleaned = super().clean()  # پاک‌سازی پیش‌فرض

        hours = cleaned.get('price_base_hours', 0)  # ساعت پایه
        minutes = cleaned.get('price_base_minutes', 0)  # دقیقه پایه

        # مدت پایه نباید صفر باشد (وگرنه تقسیم بر صفر می‌شود)
        if (hours or 0) * 60 + (minutes or 0) <= 0:  # اگر مجموع صفر بود
            raise forms.ValidationError(  # خطا بده
                "مدت پایه (ساعت + دقیقه) باید بیشتر از صفر باشد."
            )

        return cleaned  # بازگشت داده‌های پاک


# ============================================================
# فرم محصول کافه و فروشگاه
# ============================================================
class CafeProductForm(forms.ModelForm):  # فرم مبتنی بر مدل
    class Meta:  # تنظیمات فرم
        model = CafeProduct  # مدل پایه
        fields = ['name', 'price', 'stock']  # فیلدهای فرم
        widgets = {  # تنظیم ویجت‌ها
            'name': forms.TextInput(attrs={  # ورودی متنی نام
                'placeholder': 'مثلاً نوشابه',  # متن راهنما
                'class': 'form-input',  # کلاس CSS
            }),
            'price': forms.NumberInput(attrs={  # ورودی عددی قیمت
                'placeholder': 'قیمت (تومان)',  # متن راهنما
                'min': 0,  # حداقل صفر
                'class': 'form-input',  # کلاس CSS
            }),
            'stock': forms.NumberInput(attrs={  # ورودی عددی موجودی
                'placeholder': 'موجودی',  # متن راهنما
                'min': 0,  # حداقل صفر
                'class': 'form-input',  # کلاس CSS
            }),
        }
