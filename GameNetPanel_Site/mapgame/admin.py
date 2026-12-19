from django.contrib import admin
from .models import GameNetFeature, GameNetMapProfile, GameNetMedia


@admin.register(GameNetFeature)
class GameNetFeatureAdmin(admin.ModelAdmin):
    list_display = ("label", "slug", "emoji", "is_active", "sort_order")
    list_editable = ("is_active", "sort_order")
    search_fields = ("label", "slug")


class GameNetMediaInline(admin.TabularInline):
    model = GameNetMedia
    extra = 0


@admin.register(GameNetMapProfile)
class GameNetMapProfileAdmin(admin.ModelAdmin):
    list_display = ("gamenet", "city", "province", "hourly_price", "rating", "is_published")
    list_filter = ("city", "province", "is_published", "features")
    search_fields = ("gamenet__name", "gamenet__address", "city")
    filter_horizontal = ("features",)
    inlines = (GameNetMediaInline,)
