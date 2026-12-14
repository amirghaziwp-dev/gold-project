from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from core.decorators import role_required
from core.formats import fmt_money, fmt_qty, to_fa
from orders.services import available_supply, run_all_conditionals
from settlements.models import Settlement

from .models import MarketState, Price, Product
from .services import PriceError, set_price, update_prices_from_api


def _arrow(direction):
    return {"up": "▲", "down": "▼"}.get(direction, "—")


def build_rows(user):
    """ردیف‌های جدول نرخ. موجودی قابل خرید، بدون پیشنهادهای خود کاربر حساب می‌شود."""
    rows = []
    for product in Product.objects.filter(is_active=True):
        info = product.price_info()
        supply = available_supply(product, exclude_user=user)
        rows.append({
            "product": product,
            "info": info,
            "supply": supply,
            "price_text": fmt_money(info["price"]),
            "diff_text": f"{_arrow(info['direction'])} {fmt_money(info['diff'])}" if info["diff"] else "—",
            "supply_text": to_fa(fmt_qty(supply)),
        })
    return rows


@login_required
def table(request):
    state = MarketState.get()
    return render(request, "market/table.html", {
        "rows": build_rows(request.user),
        "market_open": state.is_open,
        "state": state,
    })


@login_required
def prices_json(request):
    """endpoint سبک که جدول هر چند ثانیه یک‌بار از آن می‌خواند."""
    state = MarketState.get()
    rows = build_rows(request.user)
    from core.templatetags.fa import jdatetime

    return JsonResponse({
        "is_open": state.is_open,
        "time": jdatetime(timezone.now()),
        "rows": [{
            "id": r["product"].id,
            "price_text": r["price_text"],
            "diff_text": r["diff_text"],
            "direction": r["info"]["direction"],
            "supply_text": r["supply_text"],
        } for r in rows],
    })


# ---------------- پنل ادمین ----------------

@role_required("admin")
def panel(request):
    from django.contrib.auth import get_user_model
    from orders.models import Trade

    User = get_user_model()
    state = MarketState.get()
    overdue = Settlement.objects.filter(
        status=Settlement.PENDING, due_at__lt=timezone.now()
    ).select_related("buyer", "seller")
    products = [{"product": p, "info": p.price_info()} for p in Product.objects.all()]
    today = timezone.localdate()
    return render(request, "market/panel.html", {
        "state": state,
        "products": products,
        "overdue": overdue[:20],
        "overdue_count": overdue.count(),
        "recent_prices": Price.objects.select_related("product", "changed_by")[:15],
        "dealer_count": User.objects.filter(role="dealer").count(),
        "supplier_count": User.objects.filter(role="supplier").count(),
        "open_settlements": Settlement.objects.exclude(status=Settlement.SETTLED).count(),
        "today_trades": Trade.objects.filter(created_at__date=today).count(),
        "api_ready": bool(settings.PRICE_API_URL),
    })


@role_required("admin")
@require_POST
def set_price_view(request):
    product = get_object_or_404(Product, pk=request.POST.get("product"))
    try:
        set_price(product, request.POST.get("price", "").replace(",", "").strip(),
                  changed_by=request.user, source=Price.MANUAL)
        messages.success(request, f"قیمت «{product.name}» ثبت شد.")
    except PriceError as exc:
        messages.error(request, str(exc))
    return redirect("market:panel")


@role_required("admin")
@require_POST
def toggle_market(request):
    state = MarketState.get()
    action = request.POST.get("action")
    if action in ("open", "force_open"):
        overdue = Settlement.objects.filter(
            status=Settlement.PENDING, due_at__lt=timezone.now()
        ).count()
        if overdue and action != "force_open":
            messages.error(
                request,
                f"{overdue} تسویه‌ی معوق وجود دارد. اگر می‌خواهید بازار باز شود، «باز کردن اجباری» را بزنید.",
            )
        else:
            state.is_open = True
            state.updated_by = request.user
            state.save()
            run_all_conditionals()
            messages.success(request, "بازار باز شد.")
    elif action == "close":
        state.is_open = False
        state.updated_by = request.user
        state.save()
        messages.success(request, "بازار بسته شد.")
    return redirect("market:panel")


@role_required("admin")
@require_POST
def fetch_api(request):
    try:
        updated = update_prices_from_api(changed_by=request.user)
        if updated:
            messages.success(request, "قیمت‌ها از API به‌روز شد: " + "، ".join(updated))
        else:
            messages.info(request, "قیمتی تغییر نکرد.")
    except PriceError as exc:
        messages.error(request, str(exc))
    return redirect("market:panel")
