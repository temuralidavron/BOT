from decimal import Decimal

from asgiref.sync import sync_to_async
from django.db import transaction
from django.utils import timezone

from core.models import (
    Cart,
    CartItem,
    Order,
    OrderItem,
    OrderStatus,
    OrderStatusLog,
    ShopSettings,
    TgUser,
)

STAMP_FIELD = {
    OrderStatus.CONFIRMED: "confirmed_at",
    OrderStatus.DELIVERING: "delivering_at",
    OrderStatus.COMPLETED: "completed_at",
}


def serialize(order: Order) -> dict:
    """Flatten an Order into a plain dict so async handlers never touch lazy FKs."""
    return {
        "id": order.pk,
        "status": order.status,
        "status_display": order.get_status_display(),
        "payment": order.payment_method,
        "payment_display": order.get_payment_method_display(),
        "phone": order.phone,
        "address": order.address,
        "latitude": order.latitude,
        "longitude": order.longitude,
        "comment": order.comment,
        "items_total": order.items_total,
        "delivery_fee": order.delivery_fee,
        "total": order.total,
        "created_at": order.created_at,
        "completed_at": order.completed_at,
        "cancel_reason": order.cancel_reason,
        "client_id": order.user.telegram_id,
        "client_name": order.user.full_name,
        "client_username": order.user.username,
        "courier_id": order.courier.telegram_id if order.courier else None,
        "courier_name": order.courier.full_name if order.courier else None,
        "courier_phone": order.courier.phone if order.courier else None,
        "items": [
            {"name": i.product_name, "qty": i.quantity, "price": i.unit_price, "subtotal": i.subtotal}
            for i in order.items.all()
        ],
    }


def _load(order_id: int) -> Order | None:
    return (
        Order.objects.select_related("user", "courier")
        .prefetch_related("items")
        .filter(pk=order_id)
        .first()
    )


@sync_to_async
def create_from_cart(
    telegram_id: int,
    phone: str,
    address: str = "",
    latitude: float | None = None,
    longitude: float | None = None,
    comment: str = "",
    payment_method: str = "cash",
) -> dict | None:
    user = TgUser.objects.filter(telegram_id=telegram_id).first()
    if not user:
        return None
    cart, _ = Cart.objects.get_or_create(user=user)
    rows = list(CartItem.objects.filter(cart=cart).select_related("product"))
    if not rows:
        return None

    cfg = ShopSettings.load()
    items_total = sum((r.product.price * r.quantity for r in rows), Decimal("0"))
    if items_total < cfg.min_order_amount:
        return None
    delivery = Decimal("0") if items_total >= cfg.free_delivery_from else cfg.delivery_fee

    with transaction.atomic():
        order = Order.objects.create(
            user=user,
            phone=phone,
            address=address,
            latitude=latitude,
            longitude=longitude,
            comment=comment,
            payment_method=payment_method,
            items_total=items_total,
            delivery_fee=delivery,
            total=items_total + delivery,
        )
        OrderItem.objects.bulk_create(
            OrderItem(
                order=order,
                product=r.product,
                product_name=r.product.name,
                unit_price=r.product.price,
                quantity=r.quantity,
            )
            for r in rows
        )
        OrderStatusLog.objects.create(order=order, status=OrderStatus.NEW, actor=user, note="Bot orqali yaratildi")
        CartItem.objects.filter(cart=cart).delete()
    return serialize(_load(order.pk))


@sync_to_async
def get(order_id: int) -> dict | None:
    order = _load(order_id)
    return serialize(order) if order else None


@sync_to_async
def set_status(order_id: int, status: str, actor_tg_id: int | None = None, note: str = "") -> dict | None:
    order = _load(order_id)
    if not order:
        return None
    actor = TgUser.objects.filter(telegram_id=actor_tg_id).first() if actor_tg_id else None
    fields = ["status", "updated_at"]
    order.status = status
    stamp = STAMP_FIELD.get(status)
    if stamp and not getattr(order, stamp):
        setattr(order, stamp, timezone.now())
        fields.append(stamp)
    if status == OrderStatus.CANCELED and note:
        order.cancel_reason = note[:255]
        fields.append("cancel_reason")
    order.save(update_fields=fields)
    OrderStatusLog.objects.create(order=order, status=status, actor=actor, note=note[:255])
    return serialize(_load(order_id))


@sync_to_async
def user_orders(telegram_id: int, limit: int = 10) -> list[dict]:
    qs = (
        Order.objects.select_related("user", "courier")
        .prefetch_related("items")
        .filter(user__telegram_id=telegram_id)[:limit]
    )
    return [serialize(o) for o in qs]


@sync_to_async
def count_user_orders(telegram_id: int) -> int:
    return Order.objects.filter(user__telegram_id=telegram_id).count()


@sync_to_async
def client_confirm_receipt(order_id: int, telegram_id: int) -> dict | None:
    order = _load(order_id)
    if not order or order.user.telegram_id != telegram_id:
        return None
    if order.status not in (OrderStatus.AWAITING_CONFIRM, OrderStatus.DELIVERING):
        return None
    order.status = OrderStatus.COMPLETED
    order.completed_at = timezone.now()
    order.save(update_fields=["status", "completed_at", "updated_at"])
    OrderStatusLog.objects.create(
        order=order, status=OrderStatus.COMPLETED, actor=order.user, note="Mijoz qabul qildi"
    )
    return serialize(_load(order_id))


@sync_to_async
def client_cancel(order_id: int, telegram_id: int) -> dict | None:
    order = _load(order_id)
    if not order or order.user.telegram_id != telegram_id:
        return None
    if order.status not in (OrderStatus.NEW, OrderStatus.CONFIRMED):
        return None
    order.status = OrderStatus.CANCELED
    order.cancel_reason = "Mijoz bekor qildi"
    order.save(update_fields=["status", "cancel_reason", "updated_at"])
    OrderStatusLog.objects.create(order=order, status=OrderStatus.CANCELED, actor=order.user, note="Mijoz bekor qildi")
    return serialize(_load(order_id))


@sync_to_async
def free_orders(limit: int = 20) -> list[dict]:
    qs = (
        Order.objects.select_related("user", "courier")
        .prefetch_related("items")
        .filter(status__in=[OrderStatus.CONFIRMED, OrderStatus.PREPARING], courier__isnull=True)
        .order_by("created_at")[:limit]
    )
    return [serialize(o) for o in qs]


@sync_to_async
def courier_take(order_id: int, courier_tg_id: int) -> tuple[dict | None, str]:
    courier = TgUser.objects.filter(telegram_id=courier_tg_id).first()
    if not courier:
        return None, "no_courier"
    with transaction.atomic():
        taken = Order.objects.filter(
            pk=order_id,
            courier__isnull=True,
            status__in=[OrderStatus.CONFIRMED, OrderStatus.PREPARING],
        ).update(courier=courier, status=OrderStatus.DELIVERING, delivering_at=timezone.now())
        if not taken:
            return None, "taken"
        OrderStatusLog.objects.create(
            order_id=order_id, status=OrderStatus.DELIVERING, actor=courier, note="Kuryer oldi"
        )
    return serialize(_load(order_id)), "ok"


@sync_to_async
def courier_orders(courier_tg_id: int, active_only: bool = True) -> list[dict]:
    qs = (
        Order.objects.select_related("user", "courier")
        .prefetch_related("items")
        .filter(courier__telegram_id=courier_tg_id)
    )
    if active_only:
        qs = qs.filter(status__in=[OrderStatus.DELIVERING, OrderStatus.AWAITING_CONFIRM])
    return [serialize(o) for o in qs[:20]]


@sync_to_async
def courier_delivered(order_id: int, courier_tg_id: int) -> dict | None:
    order = _load(order_id)
    if not order or not order.courier or order.courier.telegram_id != courier_tg_id:
        return None
    if order.status != OrderStatus.DELIVERING:
        return None
    order.status = OrderStatus.AWAITING_CONFIRM
    order.save(update_fields=["status", "updated_at"])
    OrderStatusLog.objects.create(
        order=order, status=OrderStatus.AWAITING_CONFIRM, actor=order.courier, note="Kuryer yetkazdi"
    )
    return serialize(_load(order_id))


@sync_to_async
def orders_by_status(status: str, limit: int = 15) -> list[dict]:
    qs = (
        Order.objects.select_related("user", "courier")
        .prefetch_related("items")
        .filter(status=status)[:limit]
    )
    return [serialize(o) for o in qs]


@sync_to_async
def active_orders(limit: int = 20) -> list[dict]:
    qs = (
        Order.objects.select_related("user", "courier")
        .prefetch_related("items")
        .filter(status__in=Order.ACTIVE_STATUSES)[:limit]
    )
    return [serialize(o) for o in qs]
