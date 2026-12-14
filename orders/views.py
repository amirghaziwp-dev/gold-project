from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from core.decorators import role_required
from core.formats import fmt_money, fmt_qty
from market.models import MarketState, Product

from .forms import ConditionalForm, OrderForm
from .models import ConditionalOrder, Order
from .services import OrderError, cancel_order, place_buy, place_sell


@role_required("dealer", "supplier")
@require_POST
def place(request):
    """ثبت خرید/فروش از جدول بازار (یا فرم موجودی تأمین‌کننده)"""
    back = "orders:list" if request.POST.get("next") == "orders" else "market:table"
    form = OrderForm(request.POST)
    if not form.is_valid():
        for errors in form.errors.values():
            for error in errors:
                messages.error(request, error)
        return redirect(back)

    product = form.cleaned_data["product"]
    qty = form.cleaned_data["quantity"]
    side = request.POST.get("side")
    unit = product.get_unit_display()
    try:
        if side == Order.BUY:
            order, trades = place_buy(request.user, product, qty)
            sellers = "، ".join(sorted({t.seller.display_name for t in trades}))
            messages.success(
                request,
                f"خرید {fmt_qty(qty)} {unit} {product.name} با قیمت {fmt_money(order.price)} انجام شد "
                f"(فروشنده: {sellers}). تسویه را در بخش «تسویه‌ها» انجام دهید.",
            )
        elif side == Order.SELL:
            order = place_sell(request.user, product, qty)
            messages.success(
                request,
                f"پیشنهاد فروش {fmt_qty(qty)} {unit} {product.name} ثبت شد و با اولین خریدار "
                f"با قیمت جدول معامله می‌شود.",
            )
        else:
            messages.error(request, "نوع سفارش نامعتبر است.")
    except OrderError as exc:
        messages.error(request, str(exc))
    return redirect(back)


@role_required("dealer", "supplier")
def order_list(request):
    orders = Order.objects.filter(user=request.user).select_related("product")[:200]
    return render(request, "orders/list.html", {
        "orders": orders,
        "products": Product.objects.filter(is_active=True),
        "market_open": MarketState.get().is_open,
    })


@role_required("dealer", "supplier")
@require_POST
def cancel(request, pk):
    order = get_object_or_404(Order, pk=pk, user=request.user)
    try:
        cancel_order(request.user, order)
        messages.success(request, "پیشنهاد فروش لغو شد.")
    except OrderError as exc:
        messages.error(request, str(exc))
    return redirect("orders:list")


@role_required("dealer")
def conditional(request):
    form = ConditionalForm()
    if request.method == "POST":
        form = ConditionalForm(request.POST)
        if form.is_valid():
            ConditionalOrder.objects.create(user=request.user, **form.cleaned_data)
            messages.success(request, "سفارش شرطی ثبت شد و با تغییر قیمت بررسی می‌شود.")
            return redirect("orders:conditional")
    items = ConditionalOrder.objects.filter(user=request.user).select_related("product")[:100]
    prices = [{"product": p, "price": p.current_price()} for p in Product.objects.filter(is_active=True)]
    return render(request, "orders/conditional.html", {"form": form, "items": items, "prices": prices})


@role_required("dealer")
@require_POST
def cancel_conditional(request, pk):
    cond = get_object_or_404(ConditionalOrder, pk=pk, user=request.user)
    if cond.status == ConditionalOrder.ACTIVE:
        cond.status = ConditionalOrder.CANCELLED
        cond.save(update_fields=["status"])
        messages.success(request, "سفارش شرطی لغو شد.")
    return redirect("orders:conditional")
