# admin.py
from django.contrib import admin
from .models import GameNet, WorkingHours, UserPreference


class WorkingHoursInline(admin.TabularInline):
    model = WorkingHours
    extra = 7
    max_num = 7


@admin.register(GameNet)
class GameNetAdmin(admin.ModelAdmin):
    list_display = ('name', 'city', 'province', 'publish', 'owner', 'updated_at')
    list_filter  = ('publish', 'province', 'closed_on_public_holidays')
    search_fields = ('name', 'phone', 'address')
    inlines = [WorkingHoursInline]


@admin.register(UserPreference)
class UserPreferenceAdmin(admin.ModelAdmin):
    list_display = ('user', 'theme')