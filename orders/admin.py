from django.contrib import admin

from .models import ConditionalOrder, Order, Trade


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "product", "side", "quantity", "remaining", "price", "status", "source", "created_at")
    list_filter = ("side", "status", "source", "product")


@admin.register(Trade)
class TradeAdmin(admin.ModelAdmin):
    list_display = ("id", "buyer", "seller", "product", "quantity", "price", "total", "settlement", "created_at")
    list_filter = ("product",)


@admin.register(ConditionalOrder)
class ConditionalOrderAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "product", "side", "operator", "target_price", "quantity", "status")
    list_filter = ("status", "side")
