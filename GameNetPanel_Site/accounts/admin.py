from django.contrib import admin
from .models import UserProfile, VerificationCode


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "phone", "phone_verified", "created_at")
    search_fields = ("user__email", "phone")


@admin.register(VerificationCode)
class VerificationCodeAdmin(admin.ModelAdmin):
    list_display = ("profile", "purpose", "created_at", "expires_at", "attempts", "is_used")
    readonly_fields = ("code_hash",)
