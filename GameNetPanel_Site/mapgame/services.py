from django.db.models import Prefetch, Q
from .models import GameNetFeature, GameNetMapProfile, GameNetMedia


# فیلتر و مرتب‌سازی گیم‌نت‌های قابل نمایش در نقشه
def get_public_profiles(params):
    qs = (GameNetMapProfile.objects
          .filter(is_published=True, gamenet__user__is_active=True)
          .select_related("gamenet", "gamenet__user", "gamenet__shop_status")
          .prefetch_related("features", Prefetch("media_items", queryset=GameNetMedia.objects.order_by("-is_cover", "sort_order", "id"))))
    query = (params.get("q") or "").strip()
    if query:
        qs = qs.filter(Q(gamenet__name__icontains=query) | Q(gamenet__address__icontains=query) |
                       Q(city__icontains=query) | Q(province__icontains=query))
    city = (params.get("city") or "").strip()
    if city and city != "all":
        qs = qs.filter(city=city)
    feature_slugs = [x.strip() for x in (params.get("features") or "").split(",") if x.strip()]
    for slug in feature_slugs:
        qs = qs.filter(features__slug=slug)
    if params.get("open_only") in ("1", "true", "yes"):
        qs = qs.filter(gamenet__shop_status__is_open=True)
    sort = params.get("sort", "nearest")
    if sort == "rating":
        qs = qs.order_by("-rating", "-rating_count", "id")
    elif sort == "price":
        qs = qs.order_by("hourly_price", "-rating", "id")
    else:
        qs = qs.order_by("id")
    return qs


# گزینه‌های موجود برای فیلترهای نقشه
def get_filter_metadata():
    return {
        "cities": list(GameNetMapProfile.objects.filter(is_published=True).order_by("city").values_list("city", flat=True).distinct()),
        "feature_catalog": list(GameNetFeature.objects.filter(is_active=True).order_by("sort_order", "label").values("slug", "label", "emoji")),
    }
