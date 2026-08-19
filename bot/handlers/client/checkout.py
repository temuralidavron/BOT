from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot import texts
from bot.callbacks import CartCB, CheckoutCB
from bot.keyboards import inline as ikb
from bot.keyboards import reply as rkb
from bot.services import cart as cart_service
from bot.services import catalog as catalog_service
from bot.services import orders as order_service
from bot.states import Checkout
from bot.utils.events import on_order_created
from bot.utils.format import items_lines, money, normalize_phone
from bot.utils.ui import edit
from core.models import PaymentMethod, TgUser

router = Router(name="client-checkout")


@router.callback_query(CartCB.filter(F.action == "checkout"))
async def start_checkout(call: CallbackQuery, state: FSMContext, user: TgUser) -> None:
    is_open, closed_message = await catalog_service.shop_is_open()
    if not is_open:
        await call.answer(closed_message, show_alert=True)
        return

    snap = await cart_service.snapshot(user.telegram_id)
    if not snap["items"]:
        await call.answer(texts.CART_EMPTY, show_alert=True)
        return

    cfg = snap["settings"]
    if snap["items_total"] < cfg.min_order_amount:
        need = cfg.min_order_amount - snap["items_total"]
        await call.message.answer(
            texts.CART_MIN_ORDER.format(
                min_amount=money(cfg.min_order_amount),
                current=money(snap["items_total"]),
                need=money(need),
            )
        )
        await call.answer()
        return

    await state.set_state(Checkout.phone)
    await state.update_data(phone=user.phone)
    await edit(call, texts.CHECKOUT_PHONE.format(phone=user.phone or "—"), ikb.confirm_phone(user.phone or "—"))
    await call.answer()


@router.callback_query(CheckoutCB.filter(F.action == "abort"))
async def abort(call: CallbackQuery, state: FSMContext, user: TgUser) -> None:
    await state.clear()
    await edit(call, texts.CHECKOUT_ABORTED, None)
    count = await cart_service.badge_count(user.telegram_id)
    await call.message.answer(texts.MAIN_MENU, reply_markup=rkb.main_menu(user.role, count))
    await call.answer()


@router.callback_query(Checkout.phone, CheckoutCB.filter(F.action == "phone_new"))
async def ask_new_phone(call: CallbackQuery, state: FSMContext) -> None:
    await edit(call, texts.CHECKOUT_PHONE.format(phone="—"), None)
    await call.message.answer(texts.ASK_PHONE, reply_markup=rkb.request_phone())
    await call.answer()


@router.callback_query(Checkout.phone, CheckoutCB.filter(F.action == "phone_ok"))
async def phone_ok(call: CallbackQuery, state: FSMContext) -> None:
    data = await state.get_data()
    if not data.get("phone"):
        await call.answer(texts.CHECKOUT_PHONE_REQUIRED, show_alert=True)
        return
    await _ask_location(call.message, state)
    await call.answer()


@router.message(Checkout.phone, F.contact)
async def phone_contact(message: Message, state: FSMContext) -> None:
    await _accept_phone(message, state, message.contact.phone_number)


@router.message(Checkout.phone, F.text)
async def phone_text(message: Message, state: FSMContext) -> None:
    await _accept_phone(message, state, message.text or "")


async def _accept_phone(message: Message, state: FSMContext, raw: str) -> None:
    phone = normalize_phone(raw)
    if not phone:
        await message.answer(texts.ASK_PHONE_INVALID)
        return
    await state.update_data(phone=phone)
    await _ask_location(message, state)


async def _ask_location(message: Message, state: FSMContext) -> None:
    await state.set_state(Checkout.location)
    await message.answer(texts.CHECKOUT_LOCATION, reply_markup=rkb.request_location())


@router.message(Checkout.location, F.location)
async def location_pin(message: Message, state: FSMContext) -> None:
    await state.update_data(
        latitude=message.location.latitude,
        longitude=message.location.longitude,
        address="",
    )
    await _ask_comment(message, state)


@router.message(Checkout.location, F.venue)
async def location_venue(message: Message, state: FSMContext) -> None:
    venue = message.venue
    await state.update_data(
        latitude=venue.location.latitude,
        longitude=venue.location.longitude,
        address=(venue.address or venue.title or "")[:255],
    )
    await _ask_comment(message, state)


@router.message(Checkout.location, F.text)
async def location_text(message: Message, state: FSMContext) -> None:
    address = (message.text or "").strip()

    if address == rkb.BTN_SHARE_LOCATION:
        # Desktop Telegram tugmani matn qilib yuboradi — manzil deb qabul qilmaymiz.
        await message.answer(texts.CHECKOUT_LOCATION_BUTTON_FAILED)
        return
    if rkb.is_button_label(address) or address.startswith("/"):
        await message.answer(texts.CHECKOUT_LOCATION_INVALID)
        return
    if len(address) < 5:
        await message.answer(texts.CHECKOUT_LOCATION_INVALID)
        return

    await state.update_data(address=address[:255], latitude=None, longitude=None)
    await _ask_comment(message, state)


@router.message(Checkout.location)
async def location_invalid(message: Message) -> None:
    await message.answer(texts.CHECKOUT_LOCATION_INVALID)


async def _ask_comment(message: Message, state: FSMContext) -> None:
    await state.set_state(Checkout.comment)
    await message.answer(texts.CHECKOUT_COMMENT, reply_markup=rkb.skip_or_cancel())


@router.message(Checkout.comment, F.text)
async def comment_step(message: Message, state: FSMContext) -> None:
    text = (message.text or "").strip()
    comment = "" if text == rkb.BTN_SKIP else text[:500]
    await state.update_data(comment=comment)
    await state.set_state(Checkout.payment)
    await message.answer("✍️ Qabul qilindi.", reply_markup=rkb.remove)
    await message.answer(texts.CHECKOUT_PAYMENT, reply_markup=ikb.payment_methods())


@router.callback_query(Checkout.payment, CheckoutCB.filter(F.action == "payment"))
async def payment_step(call: CallbackQuery, callback_data: CheckoutCB, state: FSMContext, user: TgUser) -> None:
    method = callback_data.value if callback_data.value in PaymentMethod.values else PaymentMethod.CASH
    await state.update_data(payment_method=method)
    await state.set_state(Checkout.confirm)

    snap = await cart_service.snapshot(user.telegram_id)
    if not snap["items"]:
        await state.clear()
        await edit(call, texts.CART_EMPTY, None)
        await call.answer()
        return

    data = await state.get_data()
    lines = items_lines([(i["name"], i["qty"], i["price"]) for i in snap["items"]])
    address = data.get("address") or ""
    if data.get("latitude") is not None:
        pin = f'<a href="https://maps.google.com/?q={data["latitude"]},{data["longitude"]}">📍 Xarita</a>'
        address = f"{address} • {pin}" if address else pin

    await edit(
        call,
        texts.CHECKOUT_CONFIRM.format(
            lines=lines,
            items_total=money(snap["items_total"]),
            delivery=money(snap["delivery_fee"]),
            total=money(snap["total"]),
            phone=data.get("phone", "—"),
            address=address or "—",
            payment=PaymentMethod(method).label,
            comment=data.get("comment") or "—",
        ),
        ikb.confirm_order(),
    )
    await call.answer()


@router.callback_query(Checkout.confirm, CheckoutCB.filter(F.action == "submit"))
async def submit(call: CallbackQuery, state: FSMContext, user: TgUser, bot: Bot) -> None:
    data = await state.get_data()
    order = await order_service.create_from_cart(
        telegram_id=user.telegram_id,
        phone=data.get("phone") or user.phone,
        address=data.get("address") or "",
        latitude=data.get("latitude"),
        longitude=data.get("longitude"),
        comment=data.get("comment") or "",
        payment_method=data.get("payment_method") or PaymentMethod.CASH,
    )
    await state.clear()

    if not order:
        await edit(call, texts.SOMETHING_WRONG, None)
        await call.answer()
        return

    await edit(call, texts.ORDER_CREATED.format(id=order["id"]), None)
    await call.message.answer(texts.MAIN_MENU, reply_markup=rkb.main_menu(user.role, 0))
    await call.answer("✅")
    await on_order_created(bot, order)
