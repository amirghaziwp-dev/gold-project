from django.contrib import admin

from .models import PaymentProof, Settlement


class ProofInline(admin.TabularInline):
    model = PaymentProof
    extra = 0


@admin.register(Settlement)
class SettlementAdmin(admin.ModelAdmin):
    list_display = ("id", "buyer", "seller", "trade_date", "amount", "due_at", "status")
    list_filter = ("status", "trade_date")
    search_fields = ("buyer__username", "seller__username", "buyer__shop_name", "seller__shop_name")
    inlines = [ProofInline]
