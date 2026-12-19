from pathlib import Path
from django.conf import settings
from django.http import FileResponse, JsonResponse
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from gamenet_info.models import Gamenet
from .forms import GamenetForm, MapProfileForm, MediaForm
from .models import GameNetMapProfile, GameNetMedia
from .services import get_filter_metadata, get_public_profiles


@login_required
# داشبورد فقط گیم‌نت‌های مالک را نشان می‌دهد
def dashboard(request):
    gamenets = Gamenet.objects.filter(user=request.user).select_related("shop_status", "mapgame_profile")
    return render(request, "mapgame/dashboard.html", {"gamenets": gamenets, "count": gamenets.count()})


@login_required
def gamenet_create(request):
    gamenet_form = GamenetForm(request.POST or None)
    profile_form = MapProfileForm(request.POST or None)
    if request.method == "POST" and gamenet_form.is_valid() and profile_form.is_valid():
        with transaction.atomic():
            gamenet = gamenet_form.save(commit=False)
            gamenet.user = request.user
            gamenet.save()
            profile = profile_form.save(commit=False)
            profile.gamenet = gamenet
            profile.save()
            profile_form.save_m2m()
        messages.success(request, "گیم‌نت با موفقیت ثبت شد.")
        return redirect("mapgame:dashboard")
    return render(request, "mapgame/gamenet_form.html", {"gamenet_form": gamenet_form, "profile_form": profile_form, "page_title": "افزودن گیم‌نت"})


@login_required
def gamenet_update(request, pk):
    gamenet = get_object_or_404(Gamenet, pk=pk, user=request.user)
    profile, _ = GameNetMapProfile.objects.get_or_create(gamenet=gamenet, defaults={"city": "", "latitude": 0, "longitude": 0})
    gamenet_form = GamenetForm(request.POST or None, instance=gamenet)
    profile_form = MapProfileForm(request.POST or None, instance=profile)
    if request.method == "POST" and gamenet_form.is_valid() and profile_form.is_valid():
        with transaction.atomic():
            gamenet_form.save()
            profile_form.save()
        messages.success(request, "اطلاعات گیم‌نت به‌روزرسانی شد.")
        return redirect("mapgame:dashboard")
    return render(request, "mapgame/gamenet_form.html", {"gamenet_form": gamenet_form, "profile_form": profile_form, "page_title": "ویرایش گیم‌نت", "gamenet": gamenet})


@login_required
@require_POST
def gamenet_delete(request, pk):
    gamenet = get_object_or_404(Gamenet, pk=pk, user=request.user)
    gamenet.delete()
    messages.success(request, "گیم‌نت حذف شد.")
    return redirect("mapgame:dashboard")


@login_required
def media_list(request, pk):
    gamenet = get_object_or_404(Gamenet, pk=pk, user=request.user)
    profile = get_object_or_404(GameNetMapProfile, gamenet=gamenet)
    form = MediaForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        item = form.save(commit=False)
        item.profile = profile
        item.save()
        messages.success(request, "رسانه اضافه شد.")
        return redirect("mapgame:media", pk=gamenet.pk)
    return render(request, "mapgame/media.html", {"gamenet": gamenet, "items": profile.media_items.all(), "form": form})


@login_required
@require_POST
def media_delete(request, pk, media_pk):
    gamenet = get_object_or_404(Gamenet, pk=pk, user=request.user)
    item = get_object_or_404(GameNetMedia, pk=media_pk, profile__gamenet=gamenet)
    item.delete()
    messages.success(request, "رسانه حذف شد.")
    return redirect("mapgame:media", pk=gamenet.pk)


# صفحه عمومی نقشه؛ مسیر اصلی /map/
def home(request):
    return render(request, "mapgame/home.html")


# API عمومی اطلاعات گیم‌نت‌های منتشرشده
def api_gamenets(request):
    queryset = get_public_profiles(request.GET)
    try:
        limit = int(request.GET.get("limit", 1000))
    except (TypeError, ValueError):
        limit = 1000
    limit = max(1, min(limit, 1000))
    total = queryset.count()
    results = []
    for profile in queryset[:limit]:
        net = profile.gamenet
        try:
            is_open = bool(net.shop_status.is_open)
        except Exception:
            is_open = False
        features = list(profile.features.filter(is_active=True).values_list("slug", flat=True))
        media = [{"type": item.media_type, "title": item.title or item.get_media_type_display(), "src": item.url}
                 for item in profile.media_items.all()]
        results.append({
            "id": net.pk, "name": net.name, "city": profile.city, "province": profile.province,
            "address": net.address, "lat": float(profile.latitude), "lng": float(profile.longitude),
            "rating": float(profile.rating), "rating_count": profile.rating_count,
            "price": profile.hourly_price, "open": is_open,
            "hours": f"{net.time_open.strftime('%H:%M')} - {net.time_close.strftime('%H:%M')}",
            "features": features, "emoji": profile.emoji, "media": media,
        })
    payload = {"count": total, "limit": limit, "truncated": total > limit, "results": results, **get_filter_metadata()}
    response = JsonResponse(payload, json_dumps_params={"ensure_ascii": False})
    response["Cache-Control"] = "public, max-age=30"
    response["Vary"] = "Accept"
    return response


# فایل service worker نقشه
def service_worker(request):
    worker_path = Path(settings.BASE_DIR) / "mapgame" / "static" / "mapgame" / "sw.js"
    response = FileResponse(open(worker_path, "rb"), content_type="application/javascript")
    response["Service-Worker-Allowed"] = "/map/"
    response["Cache-Control"] = "no-cache"
    return response
