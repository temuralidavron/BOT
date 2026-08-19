from decimal import Decimal

from asgiref.sync import sync_to_async
from django.db import transaction
from django.db.models import F

from core.models import Cart, CartItem, Product, ShopSettings, TgUser


def _cart_of(telegram_id: int) -> Cart | None:
    user = TgUser.objects.filter(telegram_id=telegram_id).first()
    if not user:
        return None
    cart, _ = Cart.objects.get_or_create(user=user)
    return cart


@sync_to_async
def add(telegram_id: int, product_id: int, qty: int = 1) -> int:
    """Add qty of product, return new quantity in cart (0 if failed)."""
    cart = _cart_of(telegram_id)
    if not cart or qty < 1:
        return 0
    if not Product.objects.filter(pk=product_id, is_active=True).exists():
        return 0
    with transaction.atomic():
        item, created = CartItem.objects.get_or_create(
            cart=cart, product_id=product_id, defaults={"quantity": qty}
        )
        if not created:
            CartItem.objects.filter(pk=item.pk).update(quantity=F("quantity") + qty)
            item.refresh_from_db(fields=["quantity"])
    return item.quantity


@sync_to_async
def set_quantity(telegram_id: int, item_id: int, delta: int) -> int:
    """Shift an item quantity by delta. Returns resulting quantity, 0 = removed."""
    cart = _cart_of(telegram_id)
    if not cart:
        return 0
    item = CartItem.objects.filter(pk=item_id, cart=cart).first()
    if not item:
        return 0
    new_qty = item.quantity + delta
    if new_qty < 1:
        item.delete()
        return 0
    item.quantity = new_qty
    item.save(update_fields=["quantity"])
    return new_qty


@sync_to_async
def remove(telegram_id: int, item_id: int) -> bool:
    cart = _cart_of(telegram_id)
    if not cart:
        return False
    return bool(CartItem.objects.filter(pk=item_id, cart=cart).delete()[0])


@sync_to_async
def clear(telegram_id: int) -> int:
    cart = _cart_of(telegram_id)
    if not cart:
        return 0
    return CartItem.objects.filter(cart=cart).delete()[0]


@sync_to_async
def snapshot(telegram_id: int) -> dict:
    """Everything the cart screen needs, in one hop."""
    cart = _cart_of(telegram_id)
    cfg = ShopSettings.load()
    if not cart:
        return {"items": [], "items_total": Decimal("0"), "delivery_fee": Decimal("0"),
                "total": Decimal("0"), "count": 0, "settings": cfg}
    rows = list(
        CartItem.objects.filter(cart=cart)
        .select_related("product")
        .order_by("product__position", "product__name")
    )
    items = [
        {
            "id": r.pk,
            "product_id": r.product_id,
            "name": r.product.name,
            "price": r.product.price,
            "qty": r.quantity,
            "subtotal": r.product.price * r.quantity,
        }
        for r in rows
    ]
    items_total = sum((i["subtotal"] for i in items), Decimal("0"))
    delivery = Decimal("0") if items_total >= cfg.free_delivery_from else cfg.delivery_fee
    if not items:
        delivery = Decimal("0")
    return {
        "items": items,
        "items_total": items_total,
        "delivery_fee": delivery,
        "total": items_total + delivery,
        "count": sum(i["qty"] for i in items),
        "settings": cfg,
    }


@sync_to_async
def quantity_of(telegram_id: int, product_id: int) -> int:
    cart = _cart_of(telegram_id)
    if not cart:
        return 0
    return CartItem.objects.filter(cart=cart, product_id=product_id).values_list("quantity", flat=True).first() or 0


@sync_to_async
def badge_count(telegram_id: int) -> int:
    cart = _cart_of(telegram_id)
    if not cart:
        return 0
    return cart.items_count
