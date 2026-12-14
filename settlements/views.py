from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from core.decorators import role_required
from notifications.utils import notify, notify_admins

from .forms import ProofForm
from .models import PaymentProof, Settlement


def _get_for_user(user, pk):
    settlement = get_object_or_404(Settlement.objects.select_related("buyer", "seller"), pk=pk)
    if not (user.is_admin_role or settlement.buyer_id == user.id or settlement.seller_id == user.id):
        raise PermissionDenied
    return settlement


@login_required
def settlement_list(request):
    user = request.user
    ctx = {}
    if user.is_admin_role:
        qs = Settlement.objects.select_related("buyer", "seller")
        status = request.GET.get("status", "")
        if status in dict(Settlement.STATUS_CHOICES):
            qs = qs.filter(status=status)
        ctx.update({"all_items": qs[:200], "status": status,
                    "status_choices": Settlement.STATUS_CHOICES})
    else:
        ctx["as_buyer"] = Settlement.objects.filter(buyer=user).select_related("seller")[:100]
        ctx["as_seller"] = Settlement.objects.filter(seller=user).select_related("buyer")[:100]
    return render(request, "settlements/list.html", ctx)


@login_required
def settlement_detail(request, pk):
    settlement = _get_for_user(request.user, pk)
    user = request.user
    return render(request, "settlements/detail.html", {
        "s": settlement,
        "trades": settlement.trades.select_related("product"),
        "proofs": settlement.proofs.select_related("uploaded_by"),
        "form": ProofForm(),
        "can_pay": settlement.buyer_id == user.id
                   and settlement.status in (Settlement.PENDING, Settlement.DISPUTED),
        "can_confirm": settlement.seller_id == user.id and settlement.status == Settlement.PAID,
    })


@role_required("dealer")
@require_POST
def upload_proof(request, pk):
    settlement = _get_for_user(request.user, pk)
    if settlement.buyer_id != request.user.id or settlement.status not in (
        Settlement.PENDING, Settlement.DISPUTED
    ):
        raise PermissionDenied
    form = ProofForm(request.POST, request.FILES)
    if not form.is_valid():
        for errors in form.errors.values():
            for error in errors:
                messages.error(request, error)
        return redirect("settlements:detail", pk=pk)

    PaymentProof.objects.create(
        settlement=settlement, uploaded_by=request.user,
        tracking_code=form.cleaned_data["tracking_code"],
        image=form.cleaned_data["image"] or "",
    )
    settlement.status = Settlement.PAID
    settlement.save(update_fields=["status", "updated_at"])
    notify(settlement.seller,
           f"{settlement.buyer.display_name} رسید پرداخت تسویه #{settlement.pk} را ثبت کرد. لطفاً تأیید کنید.",
           reverse("settlements:detail", args=[pk]))
    messages.success(request, "رسید ثبت شد و برای فروشنده نمایش داده می‌شود.")
    return redirect("settlements:detail", pk=pk)


@role_required("dealer", "supplier")
@require_POST
def confirm(request, pk):
    settlement = _get_for_user(request.user, pk)
    if settlement.seller_id != request.user.id or settlement.status != Settlement.PAID:
        raise PermissionDenied
    settlement.status = Settlement.SETTLED
    settlement.save(update_fields=["status", "updated_at"])
    notify(settlement.buyer, f"فروشنده دریافت وجه تسویه #{pk} را تأیید کرد. تسویه کامل شد.",
           reverse("settlements:detail", args=[pk]))
    messages.success(request, "دریافت وجه تأیید شد.")
    return redirect("settlements:detail", pk=pk)


@role_required("dealer", "supplier")
@require_POST
def deny(request, pk):
    settlement = _get_for_user(request.user, pk)
    if settlement.seller_id != request.user.id or settlement.status != Settlement.PAID:
        raise PermissionDenied
    settlement.status = Settlement.DISPUTED
    note = request.POST.get("note", "").strip()[:500]
    if note:
        settlement.note = f"[فروشنده] {note}"
    settlement.save(update_fields=["status", "note", "updated_at"])
    url = reverse("settlements:detail", args=[pk])
    notify(settlement.buyer, f"فروشنده دریافت وجه تسویه #{pk} را تأیید نکرد.", url)
    notify_admins(f"اختلاف در تسویه #{pk} ثبت شد.", url)
    messages.warning(request, "اختلاف ثبت شد و ادمین بررسی می‌کند.")
    return redirect("settlements:detail", pk=pk)


@role_required("admin")
@require_POST
def resolve(request, pk):
    settlement = get_object_or_404(Settlement, pk=pk)
    action = request.POST.get("action")
    note = request.POST.get("note", "").strip()[:500]
    if action == "settle":
        settlement.status = Settlement.SETTLED
        text = f"ادمین تسویه #{pk} را «تسویه‌شده» اعلام کرد."
    elif action == "reject":
        settlement.status = Settlement.PENDING
        text = f"ادمین پرداخت تسویه #{pk} را نپذیرفت؛ لطفاً دوباره پرداخت کنید."
    else:
        raise PermissionDenied
    if note:
        settlement.note = f"[ادمین] {note}"
    settlement.save(update_fields=["status", "note", "updated_at"])
    url = reverse("settlements:detail", args=[pk])
    notify(settlement.buyer, text, url)
    notify(settlement.seller, text, url)
    messages.success(request, "وضعیت تسویه به‌روز شد.")
    return redirect("settlements:detail", pk=pk)


@login_required
def proof_file(request, pk):
    """رسید فقط برای خریدار، فروشنده‌ی همان تسویه و ادمین قابل مشاهده است."""
    proof = get_object_or_404(PaymentProof.objects.select_related("settlement"), pk=pk)
    _get_for_user(request.user, proof.settlement_id)
    if not proof.image:
        raise Http404
    return FileResponse(proof.image.open("rb"))
