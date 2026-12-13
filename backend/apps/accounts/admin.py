from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import PasswordResetOTP, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ("username", "email", "full_name", "role", "status", "created_at")
    list_filter = ("role", "status")
    search_fields = ("username", "email", "full_name")
    fieldsets = BaseUserAdmin.fieldsets + (
        ("EGS Profile", {"fields": ("full_name", "role", "contact_number", "status", "onboarding_completed")}),
    )


@admin.register(PasswordResetOTP)
class PasswordResetOTPAdmin(admin.ModelAdmin):
    list_display = ("user", "otp_code", "is_used", "expires_at", "created_at")
    list_filter = ("is_used",)
