from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User

EXTRA = (("اطلاعات پلتفرم", {"fields": ("role", "shop_name", "phone")}),)


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ("username", "shop_name", "role", "phone", "is_active")
    list_filter = ("role", "is_active")
    search_fields = ("username", "shop_name", "phone")
    fieldsets = UserAdmin.fieldsets + EXTRA
    add_fieldsets = UserAdmin.add_fieldsets + EXTRA
