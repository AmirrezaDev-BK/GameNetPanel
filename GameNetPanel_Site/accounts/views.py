import secrets
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import render, redirect
from django.utils import timezone
from django.contrib.auth.hashers import make_password, check_password
from .forms import RegisterForm, LoginForm, PhoneForm, OTPForm, SetPasswordForm
from .models import UserProfile, VerificationCode
from .sms import send_sms

User = get_user_model()

def _after_login_url():
    return getattr(settings, "ACCOUNTS_LOGIN_REDIRECT_URL",
                   getattr(settings, "LOGIN_REDIRECT_URL", "panel_dashboard"))

def register_view(request):
    if request.user.is_authenticated:
        return redirect(_after_login_url())
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        try:
            with transaction.atomic():
                user = User.objects.create_user(
                    username=data["email"], email=data["email"],
                    first_name=data["first_name"].strip(),
                    last_name=data["last_name"].strip(),
                    password=data["password1"],
                )
                UserProfile.objects.create(user=user, phone=data["phone"])
            login(request, user, backend="django.contrib.auth.backends.ModelBackend")
            return redirect(_after_login_url())
        except Exception:
            form.add_error(None, "ثبت‌نام انجام نشد. ممکن است ایمیل یا شماره موبایل تکراری باشد.")
    return render(request, "accounts/register.html", {"form": form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect(_after_login_url())
    form = LoginForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        identifier = form.cleaned_data["identifier"].strip()
        password = form.cleaned_data["password"]
        user_obj = None
        if "@" in identifier:
            user_obj = User.objects.filter(email__iexact=identifier).first()
        else:
            profile = UserProfile.objects.select_related("user").filter(phone=identifier).first()
            user_obj = profile.user if profile else None
        user = authenticate(request, username=user_obj.username, password=password) if user_obj else None
        if user:
            login(request, user)
            return redirect(_after_login_url())
        form.add_error(None, "ایمیل/شماره موبایل یا رمز عبور اشتباه است.")
    return render(request, "accounts/login.html", {"form": form})


def request_password_reset(request):
    form = PhoneForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        profile = UserProfile.objects.select_related("user").filter(
            phone=form.cleaned_data["phone"]
        ).first()
        if not profile:
            form.add_error("phone", "حسابی با این شماره موبایل پیدا نشد.")
        else:
            code = f"{secrets.randbelow(1_000_000):06d}"
            VerificationCode.objects.filter(
                profile=profile, purpose=VerificationCode.Purpose.RESET_PASSWORD,
                is_used=False
            ).update(is_used=True)
            VerificationCode.objects.create(
                profile=profile, purpose=VerificationCode.Purpose.RESET_PASSWORD,
                code_hash=make_password(code),
                expires_at=VerificationCode.expiry_time()
            )
            try:
                send_sms(profile.phone, f"کد بازیابی رمز عبور شما: {code}")
            except Exception:
                VerificationCode.objects.filter(
                    profile=profile, purpose=VerificationCode.Purpose.RESET_PASSWORD,
                    is_used=False
                ).update(is_used=True)
                form.add_error(None, "ارسال پیامک انجام نشد؛ تنظیمات درگاه پیامک را بررسی کنید.")
            else:
                request.session["password_reset_profile_id"] = profile.pk
                return redirect("accounts:verify_reset_code")
    return render(request, "accounts/forgot_password.html", {"form": form})


def verify_reset_code(request):
    profile_id = request.session.get("password_reset_profile_id")
    if not profile_id:
        return redirect("accounts:forgot_password")
    form = OTPForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        record = VerificationCode.objects.filter(
            profile_id=profile_id, purpose=VerificationCode.Purpose.RESET_PASSWORD,
            is_used=False
        ).first()
        if not record or not record.is_valid:
            form.add_error("code", "کد منقضی شده است. دوباره درخواست کد بدهید.")
        else:
            record.attempts += 1
            if check_password(form.cleaned_data["code"], record.code_hash):
                record.is_used = True
                record.save(update_fields=["attempts", "is_used"])
                request.session["password_reset_verified"] = True
                return redirect("accounts:set_new_password")
            record.save(update_fields=["attempts"])
            form.add_error("code", "کد واردشده صحیح نیست.")
    return render(request, "accounts/verify_code.html", {"form": form})


def set_new_password(request):
    profile_id = request.session.get("password_reset_profile_id")
    if not profile_id or not request.session.get("password_reset_verified"):
        return redirect("accounts:forgot_password")
    form = SetPasswordForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        profile = UserProfile.objects.select_related("user").get(pk=profile_id)
        profile.user.set_password(form.cleaned_data["password1"])
        profile.user.save(update_fields=["password"])
        request.session.pop("password_reset_profile_id", None)
        request.session.pop("password_reset_verified", None)
        messages.success(request, "رمز عبور با موفقیت تغییر کرد. اکنون وارد شوید.")
        return redirect("accounts:login")
    return render(request, "accounts/set_password.html", {"form": form})


@login_required
def logout_view(request):
    if request.method == "POST":
        logout(request)
        return redirect("accounts:login")
    return render(request, "accounts/logout.html")
