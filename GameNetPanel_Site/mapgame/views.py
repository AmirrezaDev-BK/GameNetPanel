from pathlib import Path
from django.conf import settings
from django.http import FileResponse, JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET
from .services import get_filter_metadata, get_public_profiles

def home(request):
    return render(request, "mapgame/home.html")

@require_GET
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
        media = [{"type": item.media_type, "title": item.title or item.get_media_type_display(),
                  "src": item.url} for item in profile.media_items.all()]
        results.append({
            "id": net.pk, "name": net.name, "city": profile.city,
            "province": profile.province, "address": net.address,
            "lat": float(profile.latitude), "lng": float(profile.longitude),
            "rating": float(profile.rating), "rating_count": profile.rating_count,
            "price": profile.hourly_price, "open": is_open,
            "hours": f"{net.time_open.strftime('%H:%M')} - {net.time_close.strftime('%H:%M')}",
            "features": features, "emoji": profile.emoji, "media": media,
        })
    payload = {"count": total, "limit": limit, "truncated": total > limit,
               "results": results, **get_filter_metadata()}
    response = JsonResponse(payload, json_dumps_params={"ensure_ascii": False})
    response["Cache-Control"] = "public, max-age=30"
    response["Vary"] = "Accept"
    return response

@require_GET
def service_worker(request):
    worker_path = Path(settings.BASE_DIR) / "mapgame" / "static" / "mapgame" / "sw.js"
    response = FileResponse(open(worker_path, "rb"), content_type="application/javascript")
    response["Service-Worker-Allowed"] = "/map/"
    response["Cache-Control"] = "no-cache"
    return response
