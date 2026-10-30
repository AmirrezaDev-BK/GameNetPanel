import re

from django import forms
from django.contrib.auth.models import User

from .models import Gamenet


class GamenetRegisterForm(forms.Form):
    # ===== اطلاعات ورود =====
    username = forms.CharField(
        max_length=30,
        label="نام کاربری",
        widget=forms.TextInput(attrs={
            'placeholder': 'نام کاربری (انگلیسی، حداقل ۴ کاراکتر)',
            'id': 'id_username',
        })
    )

    password1 = forms.CharField(
        label="رمز عبور",
        widget=forms.PasswordInput(attrs={
            'placeholder': 'رمز عبور (حداقل ۴ کاراکتر)',
            'id': 'id_password1',
        })
    )
    password2 = forms.CharField(
        label="تکرار رمز عبور",
        widget=forms.PasswordInput(attrs={
            'placeholder': 'تکرار رمز عبور',
            'id': 'id_password2',
        })
    )

    # ===== اطلاعات گیم‌نت =====
    name = forms.CharField(
        max_length=70,
        label="نام گیم‌نت",
        widget=forms.TextInput(attrs={
            'placeholder': 'نام گیم‌نت',
            'id': 'id_name',
        })
    )

    address = forms.CharField(
        label="آدرس",
        widget=forms.Textarea(attrs={
            'placeholder': 'آدرس خود را وارد کنید ...',
            'rows': 3,
        })
    )

    # --- بازه روزها: از ... تا ... ---
    week_day_from = forms.ChoiceField(
        choices=Gamenet.WeekDay.choices,
        label="باز از روز",
        widget=forms.Select(attrs={'id': 'id_week_day_from'})
    )
    week_day_to = forms.ChoiceField(
        choices=Gamenet.WeekDay.choices,
        label="تا روز",
        widget=forms.Select(attrs={'id': 'id_week_day_to'})
    )

    # --- ساعت‌ها: 00:00 تا 23:59 ---
    time_open = forms.TimeField(
        label="ساعت باز شدن",
        widget=forms.TimeInput(attrs={
            'type': 'time',
            'id': 'id_time_open',
            'min': '00:00',
            'max': '23:59',
        })
    )
    time_close = forms.TimeField(
        label="ساعت بسته شدن",
        widget=forms.TimeInput(attrs={
            'type': 'time',
            'id': 'id_time_close',
            'min': '00:00',
            'max': '23:59',
        })
    )

    phone = forms.CharField(
        max_length=11,
        label="شماره تلفن گیم‌نت",
        widget=forms.TextInput(attrs={
            'placeholder': '09123456789',
            'id': 'id_phone',
        })
    )

    instagram = forms.CharField(
        max_length=100,
        required=False,
        label="آیدی اینستاگرام",
        widget=forms.TextInput(attrs={'placeholder': '@my_gamenet'})
    )

    bio = forms.CharField(
        required=False,
        label="درباره ما",
        widget=forms.Textarea(attrs={
            'placeholder': 'چیزی درباره گیم‌نت خود بنویسید ...',
            'rows': 3,
        })
    )

    extra_info = forms.CharField(
        required=False,
        label="اطلاعات تکمیلی",
        widget=forms.Textarea(attrs={
            'placeholder': 'شماره تلفن دوم، واتساپ...',
            'rows': 3,
        })
    )

    cafe = forms.BooleanField(required=False, label="کافه دارد")
    shop = forms.BooleanField(required=False, label="فروشگاه دارد")

    # ===== اعتبارسنجی‌ها =====

    def clean_username(self):
        username = self.cleaned_data['username'].strip()

        if not re.match(r'^[a-zA-Z0-9_]+$', username):
            raise forms.ValidationError(
                "نام کاربری فقط می‌تواند شامل حروف انگلیسی، عدد و آندرلاین باشد."
            )

        if len(username) < 4:
            raise forms.ValidationError("نام کاربری باید حداقل ۴ کاراکتر باشد.")

        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError("این نام کاربری قبلاً گرفته شده است.")

        return username

    def clean_password1(self):
        password = self.cleaned_data['password1']
        if len(password) < 4:
            raise forms.ValidationError("رمز عبور باید حداقل ۴ کاراکتر باشد.")
        return password

    def clean_name(self):
        name = self.cleaned_data['name'].strip()
        if Gamenet.objects.filter(name__iexact=name).exists():
            raise forms.ValidationError(
                "این نام گیم‌نت قبلاً ثبت شده است. نام دیگری انتخاب کنید."
            )
        return name

    def clean_phone(self):
        phone = self.cleaned_data['phone'].strip()
        if not re.match(r'^09\d{9}$', phone):
            raise forms.ValidationError(
                "شماره تلفن باید با 09 شروع شود و دقیقاً 11 رقم باشد."
            )
        return phone

    def clean(self):
        cleaned = super().clean()

        # پسورد و تکرار
        p1 = cleaned.get('password1')
        p2 = cleaned.get('password2')
        if p1 and p2 and p1 != p2:
            raise forms.ValidationError("رمز عبور و تکرار آن یکسان نیستند.")

        return cleaned
