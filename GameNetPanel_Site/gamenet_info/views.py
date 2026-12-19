# ============================================================
# وارد کردن کتابخانه‌ها و ابزارهای مورد نیاز جنگو
# ============================================================

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.db import transaction
from django.shortcuts import render, redirect

from .forms import GamenetRegisterForm
from .models import Gamenet

# ============================================================
# صفحه اصلی سایت (Home)
# ============================================================
def home(request):
    """
    نمایش صفحه اصلی سایت.

    این صفحه برای همه قابل دسترسه (حتی بدون لاگین).
    شامل معرفی ویژگی‌ها و دکمه‌های ورود و ثبت‌نام.
    """
    return render(request, 'home.html')


# ============================================================
# ثبت‌نام گیم‌نت
# ============================================================
def register_gamenet(request):
    """
    ثبت‌نام گیم‌نت جدید.

    مراحل:
        ۱. اگه کاربر لاگینه و گیم‌نت داره → مستقیم می‌ره پنل
        ۲. اگه فرم ارسال شده (POST) → بررسی و ساخت
        ۳. اگه GET → نمایش فرم خالی
    """

    # --------------------------------------------------------
    # چک: اگه کاربر لاگینه و گیم‌نت داره، مستقیم بره پنل
    # --------------------------------------------------------
    if request.user.is_authenticated and request.user.gamenet.exists():
        return redirect('panel_dashboard')

    # --------------------------------------------------------
    # چک: اگه کاربر لاگینه ولی گیم‌نت نداره، فرم نمایش داده بشه
    # (تا بتونه گیم‌نتش رو بسازه)
    # --------------------------------------------------------

    if request.method == 'POST':
        form = GamenetRegisterForm(request.POST)

        if form.is_valid():
            data = form.cleaned_data
            try:
                # ساخت کاربر + گیم‌نت داخل یک تراکنش اتمیک
                # اگه خطا بده، هیچ‌کدوم ساخته نمی‌شن
                with transaction.atomic():

                    # ۱. ساخت کاربر
                    user = User.objects.create_user(
                        username=data['username'],
                        password=data['password1'],
                    )

                    # ۲. ساخت گیم‌نت متصل به کاربر
                    Gamenet.objects.create(
                        user=user,
                        name=data['name'],
                        address=data['address'],
                        week_day_from=data['week_day_from'],
                        week_day_to=data['week_day_to'],
                        time_open=data['time_open'],
                        time_close=data['time_close'],
                        phone=data['phone'],
                        instagram=data.get('instagram') or None,
                        bio=data.get('bio') or '',
                        extra_info=data.get('extra_info') or None,
                        cafe=data.get('cafe', False),
                        shop=data.get('shop', False),
                    )

                    # ۳. ShopStatus به‌طور خودکار توسط سیگنال ساخته می‌شه
                    # (تو models.py یه receiver داریم)

                # ۴. لاگین خودکار بعد از ثبت‌نام
                login(request, user)

                # ۵. برو پنل
                return redirect('panel_dashboard')

            except Exception as e:
                messages.error(request, f'خطا در ثبت: {e}')
    else:
        # GET: فرم خالی
        form = GamenetRegisterForm()

    return render(request, 'register.html', {'form': form})


# ============================================================
# ورود
# ============================================================
def login_view(request):
    """
    ورود کاربر با نام کاربری و رمز عبور.

    قوانین هدایت:
        - اگر کاربر لاگین است و گیم‌نت دارد  → مستقیم پنل
        - اگر کاربر لاگین است ولی گیم‌نت ندارد (مثلاً سوپریوزر ادمین)
          → فرم لاگین نمایش داده می‌شود تا بتواند با اکانت دیگری وارد شود.
          (این کار از تداخل session ادمین و سایت جلوگیری می‌کند)
        - اگر کاربر لاگین نیست → فرم لاگین
    """

    # فقط اگر کاربر لاگین است AND گیم‌نت دارد → پنل
    # (کاربر ادمین که گیم‌نت ندارد، باید بتواند با اکانت دیگری لاگین کند)
    if request.user.is_authenticated and request.user.gamenet.exists():
        return redirect('panel_dashboard')

    error = None

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')

        # بررسی اعتبار نام کاربری و رمز
        user = authenticate(request, username=username, password=password)

        if user is not None:
            # لاگین موفق
            # (login خودش session قبلی را جایگزین می‌کند؛
            #  پس اگر قبلاً ادمین لاگین بود، الان با کاربر جدید جایگزین می‌شود)
            login(request, user)

            # کاربر دارای گیم‌نت وارد پنل شود؛ در غیر این صورت ثبت‌نام گیم‌نت را انجام دهد.
            if user.gamenet.exists():
                return redirect('panel_dashboard')
            return redirect('register_gamenet')
        else:
            # لاگین ناموفق
            error = 'نام کاربری یا رمز عبور اشتباه است.'

    return render(request, 'login.html', {'error': error})


# ============================================================
# خروج — صفحه تأیید
# ============================================================
def logout_view(request):
    """
    نمایش صفحه تأیید خروج.

    کاربر می‌تونه «انصراف» بزنه (بره پنل) یا «بله، خروج» بزنه.
    """
    return render(request, 'logout.html')


# ============================================================
# خروج — واقعی
# ============================================================
def logout_confirm(request):
    """
    خروج واقعی کاربر و بازگشت به صفحه ورود.
    """
    logout(request)
    return redirect('login')
