import re
from decimal import Decimal

from django.utils import timezone

PHONE_RE = re.compile(r"^\+?998\d{9}$")


def money(value) -> str:
    return f"{Decimal(value):,.0f}".replace(",", " ") + " so'm"


def normalize_phone(raw: str) -> str | None:
    digits = re.sub(r"\D", "", raw or "")
    if len(digits) == 9:
        digits = "998" + digits
    if len(digits) == 12 and digits.startswith("998"):
        return "+" + digits
    return None


def dt(value) -> str:
    if not value:
        return "—"
    return timezone.localtime(value).strftime("%d.%m.%Y %H:%M")


def items_lines(items) -> str:
    """items: iterable of (name, qty, unit_price)."""
    rows = []
    for idx, (name, qty, price) in enumerate(items, 1):
        rows.append(f"{idx}. {name}\n    {qty} x {money(price)} = <b>{money(price * qty)}</b>")
    return "\n".join(rows) if rows else "—"


def address_text(order_like) -> str:
    parts = []
    if getattr(order_like, "address", ""):
        parts.append(order_like.address)
    lat = getattr(order_like, "latitude", None)
    lon = getattr(order_like, "longitude", None)
    if lat is not None and lon is not None:
        parts.append(f'<a href="https://maps.google.com/?q={lat},{lon}">📍 Xaritada ochish</a>')
    return " • ".join(parts) if parts else "—"


def progress_bar(status: str) -> str:
    order = ["new", "confirmed", "preparing", "delivering", "awaiting_confirm", "completed"]
    if status == "canceled":
        return "❌ Bekor qilingan"
    if status not in order:
        return ""
    idx = order.index(status)
    return "".join("🟢" if i <= idx else "⚪️" for i in range(len(order)))
