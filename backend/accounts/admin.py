from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin


@admin.register(get_user_model())
class FinSirenUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ("FinSiren 프로필", {"fields": ("nickname", "age_group", "easy_mode")}),
    )
