from django.contrib import admin

from .models import MarketState, Price, Product


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "unit", "api_code", "is_active", "sort_order")
    list_editable = ("is_active", "sort_order")


@admin.register(Price)
class PriceAdmin(admin.ModelAdmin):
    """تاریخچه‌ی قیمت فقط خواندنی است؛ برای تغییر قیمت از «پنل مدیریت» استفاده کنید
    (تا سفارش‌های شرطی هم بررسی شوند)."""

    list_display = ("product", "price", "source", "changed_by", "created_at")
    list_filter = ("product", "source")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(MarketState)
class MarketStateAdmin(admin.ModelAdmin):
    list_display = ("is_open", "updated_at", "updated_by")
