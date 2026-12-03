from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.db import transaction
from django.shortcuts import render, redirect

from .forms import GamenetRegisterForm
from .models import Gamenet


# ============================================================
# صفحه اصلی (Home)
# ============================================================
def home(request):
    """صفحه اصلی سایت"""
    return render(request, 'home.html')


# ============================================================
# ثبت‌نام
# ============================================================
def register_gamenet(request):
    # اگه کاربر لاگینه و گیم‌نت داره → برو پنل
    if request.user.is_authenticated and hasattr(request.user, 'gamenet'):
        return redirect('panel_dashboard')

    if request.method == 'POST':
        form = GamenetRegisterForm(request.POST)

        if form.is_valid():
            data = form.cleaned_data
            try:
                with transaction.atomic():
                    user = User.objects.create_user(
                        username=data['username'],
                        password=data['password1'],
                    )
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

                login(request, user)
                return redirect('panel_dashboard')

            except Exception as e:
                messages.error(request, f'خطا در ثبت: {e}')
    else:
        form = GamenetRegisterForm()

    return render(request, 'register.html', {'form': form})


# ============================================================
# ورود
# ============================================================
def login_view(request):
    if request.user.is_authenticated:
        return redirect('panel_dashboard')

    error = None
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')

        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('panel_dashboard')
        else:
            error = 'نام کاربری یا رمز عبور اشتباه است.'

    return render(request, 'login.html', {'error': error})


# ============================================================
# خروج — صفحه تأیید
# ============================================================
def logout_view(request):
    """صفحه تأیید خروج"""
    return render(request, 'logout.html')


# ============================================================
# خروج — واقعی
# ============================================================
def logout_confirm(request):
    """خروج واقعی و برگشت به صفحه ورود"""
    logout(request)
    return redirect('login')
