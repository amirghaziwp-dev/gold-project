import csv

from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q, Sum
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone

from core.formats import fmt_qty
from core.jalali import format_jalali, parse_jalali
from market.models import Product
from orders.models import Trade


def _filtered(request):
    user = request.user
    qs = Trade.objects.select_related("buyer", "seller", "product", "settlement")
    if not user.is_admin_role:
        qs = qs.filter(Q(buyer=user) | Q(seller=user))

    raw_from = request.GET.get("from", "").strip()
    raw_to = request.GET.get("to", "").strip()
    d_from, d_to = parse_jalali(raw_from), parse_jalali(raw_to)
    if d_from:
        qs = qs.filter(created_at__date__gte=d_from)
    if d_to:
        qs = qs.filter(created_at__date__lte=d_to)

    product_id = request.GET.get("product", "")
    if product_id.isdigit():
        qs = qs.filter(product_id=int(product_id))

    side = request.GET.get("side", "")
    if not user.is_admin_role:
        if side == "buy":
            qs = qs.filter(buyer=user)
        elif side == "sell":
            qs = qs.filter(seller=user)

    filters = {"from": raw_from, "to": raw_to, "product": product_id, "side": side}
    return qs.order_by("-created_at", "-id"), filters


@login_required
def history(request):
    qs, filters = _filtered(request)
    totals = qs.aggregate(count=Count("id"), volume=Sum("total"))
    by_product = None
    if request.user.is_admin_role:
        by_product = (qs.order_by().values("product__name")
                      .annotate(n=Count("id"), qty=Sum("quantity"), volume=Sum("total"))
                      .order_by("-volume"))
    return render(request, "reports/history.html", {
        "trades": qs[:300],
        "filters": filters,
        "totals": totals,
        "by_product": by_product,
        "products": Product.objects.all(),
    })


@login_required
def export_csv(request):
    qs, _ = _filtered(request)
    user = request.user
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="trades.csv"'
    response.write("\ufeff")  # برای اینکه اکسل فارسی را درست نشان دهد
    writer = csv.writer(response)
    writer.writerow(["تاریخ", "محصول", "خریدار", "فروشنده", "مقدار", "قیمت واحد", "مبلغ کل", "وضعیت تسویه"])
    for t in qs[:5000]:
        writer.writerow([
            format_jalali(timezone.localtime(t.created_at).date()),
            t.product.name, t.buyer.display_name, t.seller.display_name,
            fmt_qty(t.quantity), t.price, t.total,
            t.settlement.get_status_display() if t.settlement else "",
        ])
    return response
