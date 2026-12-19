from django.contrib import messages
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.shortcuts import render, redirect
from django.views.decorators.http import require_POST
from .forms import RegisterForm, LoginForm

User = get_user_model()


def register_view(request):
    if request.user.is_authenticated:
        return redirect("mapgame:dashboard")
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        user = User.objects.create_user(
            username=data["email"], email=data["email"],
            first_name=data["first_name"].strip(),
            last_name=data["last_name"].strip(),
            password=data["password1"],
        )
        login(request, user, backend="django.contrib.auth.backends.ModelBackend")
        messages.success(request, "حساب کاربری ساخته شد.")
        return redirect("mapgame:dashboard")
    return render(request, "accounts/register.html", {"form": form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect("mapgame:dashboard")
    form = LoginForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        email = form.cleaned_data["email"].strip().lower()
        user_obj = User.objects.filter(email__iexact=email).first()
        user = authenticate(request, username=user_obj.username, password=form.cleaned_data["password"]) if user_obj else None
        if user is not None:
            login(request, user)
            return redirect(request.GET.get("next") or "mapgame:dashboard")
        form.add_error(None, "ایمیل یا رمز عبور اشتباه است.")
    return render(request, "accounts/login.html", {"form": form})


@require_POST
def logout_view(request):
    logout(request)
    return redirect("accounts:login")
