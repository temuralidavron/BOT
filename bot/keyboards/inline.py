from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from bot.callbacks import (
    AdminCB,
    CartCB,
    CategoryCB,
    CheckoutCB,
    CourierCB,
    MenuCB,
    OrderCB,
    ProductCB,
)
from bot.utils.format import money
from core.models import OrderStatus

PAGE_SIZE = 6


def categories(items) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for cat in items:
        kb.button(text=f"{cat.emoji} {cat.name}".strip(), callback_data=CategoryCB(action="open", category_id=cat.pk))
    kb.adjust(2)
    kb.row()
    kb.button(text="🧺 Savat", callback_data=MenuCB(action="cart"))
    return kb.as_markup()


def products(items, category_id: int, page: int = 0) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    start = page * PAGE_SIZE
    chunk = items[start:start + PAGE_SIZE]
    for product in chunk:
        kb.button(
            text=f"{product.name} — {money(product.price)}",
            callback_data=ProductCB(action="open", product_id=product.pk, category_id=category_id, page=page),
        )
    kb.adjust(1)

    total_pages = max(1, (len(items) + PAGE_SIZE - 1) // PAGE_SIZE)
    if total_pages > 1:
        nav = InlineKeyboardBuilder()
        if page > 0:
            nav.button(text="◀️", callback_data=CategoryCB(action="open", category_id=category_id, page=page - 1))
        nav.button(text=f"{page + 1}/{total_pages}", callback_data=MenuCB(action="noop"))
        if page < total_pages - 1:
            nav.button(text="▶️", callback_data=CategoryCB(action="open", category_id=category_id, page=page + 1))
        nav.adjust(3)
        kb.attach(nav)

    tail = InlineKeyboardBuilder()
    tail.button(text="🔙 Kategoriyalar", callback_data=MenuCB(action="categories"))
    tail.button(text="🧺 Savat", callback_data=MenuCB(action="cart"))
    tail.adjust(2)
    kb.attach(tail)
    return kb.as_markup()


def product_card(product_id: int, category_id: int, qty: int, page: int = 0) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="➖", callback_data=ProductCB(action="dec", product_id=product_id, category_id=category_id, qty=qty, page=page))
    kb.button(text=f"{qty} ta", callback_data=MenuCB(action="noop"))
    kb.button(text="➕", callback_data=ProductCB(action="inc", product_id=product_id, category_id=category_id, qty=qty, page=page))
    kb.adjust(3)
    row = InlineKeyboardBuilder()
    row.button(text=f"🛒 Savatga qo'shish ({qty})", callback_data=ProductCB(action="add", product_id=product_id, category_id=category_id, qty=qty, page=page))
    row.adjust(1)
    kb.attach(row)
    tail = InlineKeyboardBuilder()
    tail.button(text="🔙 Orqaga", callback_data=CategoryCB(action="open", category_id=category_id, page=page))
    tail.button(text="🧺 Savat", callback_data=MenuCB(action="cart"))
    tail.adjust(2)
    kb.attach(tail)
    return kb.as_markup()


def cart(items) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for item in items:
        kb.button(text=f"➖ {item['name'][:18]}", callback_data=CartCB(action="dec", item_id=item["id"]))
        kb.button(text=f"{item['qty']} ta", callback_data=MenuCB(action="noop"))
        kb.button(text="➕", callback_data=CartCB(action="inc", item_id=item["id"]))
        kb.button(text="🗑", callback_data=CartCB(action="del", item_id=item["id"]))
    kb.adjust(4)
    tail = InlineKeyboardBuilder()
    tail.button(text="✅ Buyurtma berish", callback_data=CartCB(action="checkout"))
    tail.button(text="🍽 Menyu", callback_data=MenuCB(action="categories"))
    tail.button(text="🗑 Savatni tozalash", callback_data=CartCB(action="clear"))
    tail.adjust(1, 2)
    kb.attach(tail)
    return kb.as_markup()


def confirm_phone(phone: str) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text=f"✅ {phone}", callback_data=CheckoutCB(action="phone_ok"))
    kb.button(text="✏️ Boshqa raqam", callback_data=CheckoutCB(action="phone_new"))
    kb.button(text="❌ Bekor qilish", callback_data=CheckoutCB(action="abort"))
    kb.adjust(1)
    return kb.as_markup()


def payment_methods() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="💵 Naqd pul", callback_data=CheckoutCB(action="payment", value="cash"))
    kb.button(text="💳 Karta orqali", callback_data=CheckoutCB(action="payment", value="card"))
    kb.button(text="❌ Bekor qilish", callback_data=CheckoutCB(action="abort"))
    kb.adjust(2, 1)
    return kb.as_markup()


def confirm_order() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="✅ Tasdiqlash", callback_data=CheckoutCB(action="submit"))
    kb.button(text="❌ Bekor qilish", callback_data=CheckoutCB(action="abort"))
    kb.adjust(1)
    return kb.as_markup()


def my_orders(orders) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    icons = {
        OrderStatus.NEW: "🕐", OrderStatus.CONFIRMED: "✅", OrderStatus.PREPARING: "👨‍🍳",
        OrderStatus.DELIVERING: "🛵", OrderStatus.AWAITING_CONFIRM: "📦",
        OrderStatus.COMPLETED: "🎉", OrderStatus.CANCELED: "❌",
    }
    for order in orders:
        kb.button(
            text=f"{icons.get(order['status'], '•')} #{order['id']} — {money(order['total'])}",
            callback_data=OrderCB(action="view", order_id=order["id"]),
        )
    kb.adjust(1)
    return kb.as_markup()


def order_actions(order: dict) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    if order["status"] in (OrderStatus.DELIVERING, OrderStatus.AWAITING_CONFIRM):
        kb.button(text="✅ Qabul qildim", callback_data=OrderCB(action="received", order_id=order["id"]))
    if order["status"] in (OrderStatus.NEW, OrderStatus.CONFIRMED):
        kb.button(text="❌ Bekor qilish", callback_data=OrderCB(action="cancel", order_id=order["id"]))
    kb.button(text="🔙 Buyurtmalarim", callback_data=OrderCB(action="list"))
    kb.adjust(1)
    return kb.as_markup()


def receipt_prompt(order_id: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="✅ Qabul qildim", callback_data=OrderCB(action="received", order_id=order_id))
    kb.button(text="⚠️ Muammo bor", callback_data=OrderCB(action="problem", order_id=order_id))
    kb.adjust(1)
    return kb.as_markup()


def admin_panel() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="🆕 Yangi buyurtmalar", callback_data=AdminCB(action="orders", value=OrderStatus.NEW))
    kb.button(text="🔥 Faol buyurtmalar", callback_data=AdminCB(action="orders", value="active"))
    kb.button(text="📊 Statistika", callback_data=AdminCB(action="stats"))
    kb.button(text="🏪 Do'kon sozlamalari", callback_data=AdminCB(action="shop"))
    kb.button(text="📣 Reklama yuborish", callback_data=AdminCB(action="broadcast"))
    kb.adjust(1)
    return kb.as_markup()


def admin_order_actions(order: dict) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    status = order["status"]
    if status == OrderStatus.NEW:
        kb.button(text="✅ Tasdiqlash", callback_data=AdminCB(action="confirm", order_id=order["id"]))
        kb.button(text="❌ Bekor qilish", callback_data=AdminCB(action="cancel", order_id=order["id"]))
    elif status == OrderStatus.CONFIRMED:
        kb.button(text="👨‍🍳 Tayyorlanmoqda", callback_data=AdminCB(action="preparing", order_id=order["id"]))
        kb.button(text="❌ Bekor qilish", callback_data=AdminCB(action="cancel", order_id=order["id"]))
    elif status in (OrderStatus.PREPARING, OrderStatus.DELIVERING):
        kb.button(text="❌ Bekor qilish", callback_data=AdminCB(action="cancel", order_id=order["id"]))
    if order.get("latitude") is not None:
        kb.button(text="📍 Xaritada", callback_data=AdminCB(action="location", order_id=order["id"]))
    kb.button(text="🔄 Yangilash", callback_data=AdminCB(action="refresh", order_id=order["id"]))
    kb.adjust(2)
    return kb.as_markup()


def admin_orders_list(orders) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for order in orders:
        kb.button(
            text=f"#{order['id']} • {order['status_display']} • {money(order['total'])}",
            callback_data=AdminCB(action="view", order_id=order["id"]),
        )
    kb.button(text="🔙 Admin panel", callback_data=AdminCB(action="panel"))
    kb.adjust(1)
    return kb.as_markup()


def admin_shop(is_open: bool) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(
        text="🔴 Do'konni yopish" if is_open else "🟢 Do'konni ochish",
        callback_data=AdminCB(action="toggle_shop"),
    )
    kb.button(text="🔙 Admin panel", callback_data=AdminCB(action="panel"))
    kb.adjust(1)
    return kb.as_markup()


def broadcast_confirm() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="📣 Yuborish", callback_data=AdminCB(action="broadcast_send"))
    kb.button(text="❌ Bekor qilish", callback_data=AdminCB(action="panel"))
    kb.adjust(1)
    return kb.as_markup()


def courier_take(order_id: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="🛵 Men olaman", callback_data=CourierCB(action="take", order_id=order_id))
    kb.adjust(1)
    return kb.as_markup()


def courier_order_actions(order: dict) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    if order["status"] == OrderStatus.DELIVERING:
        kb.button(text="📦 Yetkazdim", callback_data=CourierCB(action="delivered", order_id=order["id"]))
    if order.get("latitude") is not None:
        kb.button(text="📍 Lokatsiya", callback_data=CourierCB(action="location", order_id=order["id"]))
    kb.button(text="📞 Mijozga qo'ng'iroq", url=f"tel:{order['phone']}")
    kb.adjust(1)
    return kb.as_markup()


def courier_free_list(orders) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for order in orders:
        kb.button(
            text=f"#{order['id']} • {money(order['total'])} • {order['address'][:20] or '📍'}",
            callback_data=CourierCB(action="view", order_id=order["id"]),
        )
    kb.adjust(1)
    return kb.as_markup()


def courier_view_actions(order: dict) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    if order["courier_id"] is None:
        kb.button(text="🛵 Men olaman", callback_data=CourierCB(action="take", order_id=order["id"]))
    elif order["status"] == OrderStatus.DELIVERING:
        kb.button(text="📦 Yetkazdim", callback_data=CourierCB(action="delivered", order_id=order["id"]))
    if order.get("latitude") is not None:
        kb.button(text="📍 Lokatsiya", callback_data=CourierCB(action="location", order_id=order["id"]))
    kb.button(text="🔙 Ro'yxat", callback_data=CourierCB(action="free"))
    kb.adjust(1)
    return kb.as_markup()
