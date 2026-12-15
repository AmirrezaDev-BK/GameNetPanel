import re
from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from .models import UserProfile

User = get_user_model()

class RegisterForm(forms.Form):
    first_name = forms.CharField(max_length=150, label="نام")
    last_name = forms.CharField(max_length=150, label="نام خانوادگی")
    email = forms.EmailField(label="ایمیل")
    phone = forms.CharField(max_length=11, label="شماره موبایل")
    password1 = forms.CharField(label="رمز عبور", widget=forms.PasswordInput)
    password2 = forms.CharField(label="تکرار رمز عبور", widget=forms.PasswordInput)

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists() or User.objects.filter(username__iexact=email).exists():
            raise ValidationError("این ایمیل قبلاً ثبت شده است.")
        return email

    def clean_phone(self):
        phone = self.cleaned_data["phone"].strip()
        if not re.fullmatch(r"09\d{9}", phone):
            raise ValidationError("شماره موبایل باید با 09 شروع شود و ۱۱ رقم باشد.")
        if UserProfile.objects.filter(phone=phone).exists():
            raise ValidationError("این شماره موبایل قبلاً ثبت شده است.")
        return phone

    def clean(self):
        data = super().clean()
        p1, p2 = data.get("password1"), data.get("password2")
        if p1 and p2 and p1 != p2:
            self.add_error("password2", "تکرار رمز عبور با رمز اصلی یکسان نیست.")
        if p1:
            try:
                validate_password(p1)
            except ValidationError as exc:
                self.add_error("password1", exc)
        return data


class LoginForm(forms.Form):
    identifier = forms.CharField(label="ایمیل یا شماره موبایل")
    password = forms.CharField(label="رمز عبور", widget=forms.PasswordInput)


class PhoneForm(forms.Form):
    phone = forms.CharField(max_length=11, label="شماره موبایل")

    def clean_phone(self):
        phone = self.cleaned_data["phone"].strip()
        if not re.fullmatch(r"09\d{9}", phone):
            raise ValidationError("شماره موبایل معتبر نیست.")
        return phone


class OTPForm(forms.Form):
    code = forms.RegexField(regex=r"^\d{6}$", label="کد پیامک‌شده",
                            error_messages={"invalid": "کد باید ۶ رقم باشد."})


class SetPasswordForm(forms.Form):
    password1 = forms.CharField(label="رمز عبور جدید", widget=forms.PasswordInput)
    password2 = forms.CharField(label="تکرار رمز عبور جدید", widget=forms.PasswordInput)

    def clean(self):
        data = super().clean()
        p1, p2 = data.get("password1"), data.get("password2")
        if p1 and p2 and p1 != p2:
            self.add_error("password2", "دو رمز عبور یکسان نیستند.")
        if p1:
            try:
                validate_password(p1)
            except ValidationError as exc:
                self.add_error("password1", exc)
        return data
