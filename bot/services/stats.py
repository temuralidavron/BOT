from decimal import Decimal

from asgiref.sync import sync_to_async
from django.db.models import Count, Sum
from django.utils import timezone

from core.models import BroadcastLog, Order, OrderItem, OrderStatus, Role, TgUser


def _today_start():
    now = timezone.localtime()
    return now.replace(hour=0, minute=0, second=0, microsecond=0)


def _month_start():
    return _today_start().replace(day=1)


@sync_to_async
def dashboard() -> dict:
    today, month = _today_start(), _month_start()
    orders = Order.objects.all()
    done = orders.filter(status=OrderStatus.COMPLETED)
    top = (
        OrderItem.objects.filter(order__status=OrderStatus.COMPLETED)
        .values("product_name")
        .annotate(n=Sum("quantity"))
        .order_by("-n")[:5]
    )
    return {
        "orders_today": orders.filter(created_at__gte=today).count(),
        "orders_month": orders.filter(created_at__gte=month).count(),
        "orders_total": orders.count(),
        "orders_active": orders.filter(status__in=Order.ACTIVE_STATUSES).count(),
        "revenue_today": done.filter(completed_at__gte=today).aggregate(s=Sum("total"))["s"] or Decimal("0"),
        "revenue_month": done.filter(completed_at__gte=month).aggregate(s=Sum("total"))["s"] or Decimal("0"),
        "revenue_total": done.aggregate(s=Sum("total"))["s"] or Decimal("0"),
        "clients": TgUser.objects.filter(role=Role.CLIENT).count(),
        "couriers": TgUser.objects.filter(role=Role.COURIER).count(),
        "blocked": TgUser.objects.filter(is_blocked=True).count(),
        "top_products": [(r["product_name"], r["n"]) for r in top],
    }


@sync_to_async
def courier_dashboard(telegram_id: int) -> dict:
    today, month = _today_start(), _month_start()
    qs = Order.objects.filter(courier__telegram_id=telegram_id)
    done = qs.filter(status=OrderStatus.COMPLETED)
    return {
        "today": done.filter(completed_at__gte=today).count(),
        "month": done.filter(completed_at__gte=month).count(),
        "total": done.count(),
        "active": qs.filter(status__in=[OrderStatus.DELIVERING, OrderStatus.AWAITING_CONFIRM]).count(),
    }


@sync_to_async
def status_counts() -> dict:
    rows = Order.objects.values("status").annotate(n=Count("id"))
    return {r["status"]: r["n"] for r in rows}


@sync_to_async
def log_broadcast(text: str, sent: int, failed: int, author_tg_id: int | None = None) -> None:
    author = TgUser.objects.filter(telegram_id=author_tg_id).first() if author_tg_id else None
    BroadcastLog.objects.create(text=text, sent=sent, failed=failed, author=author)
