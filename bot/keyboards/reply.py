from aiogram.types import KeyboardButton, ReplyKeyboardMarkup, ReplyKeyboardRemove
from aiogram.utils.keyboard import ReplyKeyboardBuilder

from bot import texts
from core.models import Role

BTN_MENU = "🍽 Menyu"
BTN_CART = "🧺 Savat"
BTN_ORDERS = "📦 Buyurtmalarim"
BTN_PROFILE = "👤 Profil"
BTN_HELP = "ℹ️ Yordam"
BTN_COURIER = "🛵 Kuryer paneli"
BTN_ADMIN = "⚙️ Admin panel"
BTN_CANCEL = "❌ Bekor qilish"
BTN_SKIP = "⏭ O'tkazib yuborish"
BTN_SHARE_PHONE = "📱 Raqamni yuborish"
BTN_SHARE_LOCATION = "📍 Lokatsiya yuborish"

remove = ReplyKeyboardRemove()

# Foydalanuvchi tugma yorlig'ini matn sifatida yuborib qo'yishi mumkin —
# uni manzil yoki ism deb qabul qilmaslik uchun shu ro'yxat kerak.
BUTTON_LABELS = frozenset({
    BTN_MENU, BTN_CART, BTN_ORDERS, BTN_PROFILE, BTN_HELP,
    BTN_COURIER, BTN_ADMIN, BTN_CANCEL, BTN_SKIP,
    BTN_SHARE_PHONE, BTN_SHARE_LOCATION,
    "📋 Bo'sh buyurtmalar", "🛵 Mening buyurtmalarim",
    "🟢 Smenani boshlash", "🔴 Smenani tugatish",
    "📊 Statistikam", "🔙 Asosiy menyu",
})


def is_button_label(text: str | None) -> bool:
    value = (text or "").strip()
    return value in BUTTON_LABELS or value.startswith(BTN_CART)


def main_menu(role: str = Role.CLIENT, cart_count: int = 0) -> ReplyKeyboardMarkup:
    kb = ReplyKeyboardBuilder()
    cart_label = f"{BTN_CART} ({cart_count})" if cart_count else BTN_CART
    kb.row(KeyboardButton(text=BTN_MENU), KeyboardButton(text=cart_label))
    kb.row(KeyboardButton(text=BTN_ORDERS), KeyboardButton(text=BTN_PROFILE))
    if role == Role.COURIER:
        kb.row(KeyboardButton(text=BTN_COURIER))
    if role == Role.ADMIN:
        kb.row(KeyboardButton(text=BTN_ADMIN), KeyboardButton(text=BTN_COURIER))
    kb.row(KeyboardButton(text=BTN_HELP))
    return kb.as_markup(resize_keyboard=True, input_field_placeholder=texts.PLACEHOLDER_MAIN)


def request_phone() -> ReplyKeyboardMarkup:
    kb = ReplyKeyboardBuilder()
    kb.row(KeyboardButton(text=BTN_SHARE_PHONE, request_contact=True))
    kb.row(KeyboardButton(text=BTN_CANCEL))
    return kb.as_markup(resize_keyboard=True, one_time_keyboard=True)


def request_location() -> ReplyKeyboardMarkup:
    kb = ReplyKeyboardBuilder()
    kb.row(KeyboardButton(text=BTN_SHARE_LOCATION, request_location=True))
    kb.row(KeyboardButton(text=BTN_CANCEL))
    return kb.as_markup(resize_keyboard=True, input_field_placeholder=texts.PLACEHOLDER_LOCATION)


def cancel_only() -> ReplyKeyboardMarkup:
    kb = ReplyKeyboardBuilder()
    kb.row(KeyboardButton(text=BTN_CANCEL))
    return kb.as_markup(resize_keyboard=True)


def skip_or_cancel() -> ReplyKeyboardMarkup:
    kb = ReplyKeyboardBuilder()
    kb.row(KeyboardButton(text=BTN_SKIP))
    kb.row(KeyboardButton(text=BTN_CANCEL))
    return kb.as_markup(resize_keyboard=True)


def courier_menu(on_shift: bool) -> ReplyKeyboardMarkup:
    kb = ReplyKeyboardBuilder()
    kb.row(KeyboardButton(text="📋 Bo'sh buyurtmalar"), KeyboardButton(text="🛵 Mening buyurtmalarim"))
    kb.row(KeyboardButton(text="🔴 Smenani tugatish" if on_shift else "🟢 Smenani boshlash"))
    kb.row(KeyboardButton(text="📊 Statistikam"), KeyboardButton(text="🔙 Asosiy menyu"))
    return kb.as_markup(resize_keyboard=True)


BTN_EDIT_NAME = "✏️ Ismni o'zgartirish"
BTN_EDIT_PHONE = "📱 Raqamni o'zgartirish"
BTN_BACK_MAIN = "🔙 Asosiy menyu"


def profile_menu() -> ReplyKeyboardMarkup:
    kb = ReplyKeyboardBuilder()
    kb.row(KeyboardButton(text=BTN_EDIT_NAME), KeyboardButton(text=BTN_EDIT_PHONE))
    kb.row(KeyboardButton(text=BTN_BACK_MAIN))
    return kb.as_markup(resize_keyboard=True)
