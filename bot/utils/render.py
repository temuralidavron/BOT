"""Order → text rendering shared by client, courier and admin screens."""
from bot import texts
from bot.utils.format import dt, items_lines, money


def order_lines(order: dict) -> str:
    return items_lines([(i["name"], i["qty"], i["price"]) for i in order["items"]])


def address_of(order: dict) -> str:
    parts = []
    if order.get("address"):
        parts.append(order["address"])
    if order.get("latitude") is not None and order.get("longitude") is not None:
        parts.append(
            f'<a href="https://maps.google.com/?q={order["latitude"]},{order["longitude"]}">📍 Xarita</a>'
        )
    return " • ".join(parts) if parts else "—"


def client_card(order: dict) -> str:
    courier = ""
    if order.get("courier_name"):
        courier = f"🛵 Kuryer: <b>{order['courier_name']}</b>"
        if order.get("courier_phone"):
            courier += f" ({order['courier_phone']})"
    return texts.ORDER_CARD.format(
        id=order["id"],
        created=dt(order["created_at"]),
        status=order["status_display"],
        lines=order_lines(order),
        items_total=money(order["items_total"]),
        delivery=money(order["delivery_fee"]),
        total=money(order["total"]),
        phone=order["phone"],
        address=address_of(order),
        payment=order["payment_display"],
        courier=courier,
    )


def admin_card(order: dict) -> str:
    username = f" (@{order['client_username']})" if order.get("client_username") else ""
    return texts.ADMIN_NEW_ORDER.format(
        id=order["id"],
        lines=order_lines(order),
        total=money(order["total"]),
        payment=order["payment_display"],
        client=f"{order['client_name']}{username}",
        phone=order["phone"],
        address=address_of(order),
        comment=order.get("comment") or "—",
    )


def courier_card(order: dict) -> str:
    username = f" (@{order['client_username']})" if order.get("client_username") else ""
    return texts.COURIER_ORDER_CARD.format(
        id=order["id"],
        status=order["status_display"],
        lines=order_lines(order),
        total=money(order["total"]),
        payment=order["payment_display"],
        client=f"{order['client_name']}{username}",
        phone=order["phone"],
        address=address_of(order),
        comment=order.get("comment") or "—",
    )


def cart_text(snap: dict) -> str:
    lines = items_lines([(i["name"], i["qty"], i["price"]) for i in snap["items"]])
    body = texts.CART_HEADER.format(
        lines=lines,
        items_total=money(snap["items_total"]),
        delivery=money(snap["delivery_fee"]),
        total=money(snap["total"]),
    )
    cfg = snap["settings"]
    if snap["delivery_fee"] == 0 and snap["items_total"] > 0:
        body += "\n\n" + texts.FREE_DELIVERY_APPLIED
    elif snap["items_total"] > 0:
        need = cfg.free_delivery_from - snap["items_total"]
        if need > 0:
            body += "\n\n" + texts.FREE_DELIVERY_HINT.format(need=money(need))
    return body
