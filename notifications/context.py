from django.utils import timezone


def banner(request):
    """اطلاعاتی که در همه‌ی صفحات (نوار بالا و بنر یادآور) لازم است."""
    user = request.user
    if not user.is_authenticated:
        return {}

    from settlements.models import Settlement

    from .models import Notification

    ctx = {"unread_count": Notification.objects.filter(user=user, is_read=False).count()}

    if user.role == "dealer":
        unpaid = Settlement.objects.filter(
            buyer=user, status__in=[Settlement.PENDING, Settlement.DISPUTED]
        ).order_by("due_at")
        ctx["banner_pending"] = unpaid.count()
        first = unpaid.first()
        ctx["banner_due"] = first.due_at if first else None
        ctx["banner_overdue"] = unpaid.filter(
            status=Settlement.PENDING, due_at__lt=timezone.now()
        ).exists()

    if user.role in ("dealer", "supplier"):
        ctx["banner_to_confirm"] = Settlement.objects.filter(
            seller=user, status=Settlement.PAID
        ).count()

    return ctx
