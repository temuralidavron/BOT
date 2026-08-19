from aiogram import Bot, F, Router
from aiogram.filters import Command, StateFilter
from aiogram.types import CallbackQuery, Message

from bot import texts
from bot.callbacks import CourierCB
from bot.filters import IsCourier
from bot.keyboards import inline as ikb
from bot.keyboards import reply as rkb
from bot.services import orders as order_service
from bot.services import stats as stats_service
from bot.services import users as user_service
from bot.utils.events import on_courier_delivered, on_courier_took
from bot.utils.notify import safe_location
from bot.utils.render import courier_card
from bot.utils.ui import edit
from core.models import TgUser

router = Router(name="courier")
router.message.filter(IsCourier())
router.callback_query.filter(IsCourier())

BTN_FREE = "📋 Bo'sh buyurtmalar"
BTN_MINE = "🛵 Mening buyurtmalarim"
BTN_SHIFT_ON = "🟢 Smenani boshlash"
BTN_SHIFT_OFF = "🔴 Smenani tugatish"
BTN_STATS = "📊 Statistikam"


@router.message(Command("courier"), StateFilter(None))
@router.message(F.text == rkb.BTN_COURIER, StateFilter(None))
async def panel(message: Message, user: TgUser) -> None:
    await message.answer(
        texts.COURIER_PANEL.format(shift="🟢 ochiq" if user.is_on_shift else "🔴 yopiq"),
        reply_markup=rkb.courier_menu(user.is_on_shift),
    )


@router.message(F.text.in_({BTN_SHIFT_ON, BTN_SHIFT_OFF}), StateFilter(None))
async def toggle_shift(message: Message, user: TgUser) -> None:
    on_shift = await user_service.toggle_shift(user.telegram_id)
    await message.answer(
        texts.COURIER_SHIFT_ON if on_shift else texts.COURIER_SHIFT_OFF,
        reply_markup=rkb.courier_menu(on_shift),
    )


@router.message(F.text == BTN_FREE, StateFilter(None))
async def free_orders(message: Message) -> None:
    items = await order_service.free_orders()
    if not items:
        await message.answer(texts.COURIER_NO_FREE)
        return
    await message.answer(
        texts.COURIER_FREE_LIST.format(count=len(items)),
        reply_markup=ikb.courier_free_list(items),
    )


@router.callback_query(CourierCB.filter(F.action == "free"))
async def free_orders_cb(call: CallbackQuery) -> None:
    items = await order_service.free_orders()
    if not items:
        await edit(call, texts.COURIER_NO_FREE, None)
    else:
        await edit(call, texts.COURIER_FREE_LIST.format(count=len(items)), ikb.courier_free_list(items))
    await call.answer()


@router.message(F.text == BTN_MINE, StateFilter(None))
async def my_deliveries(message: Message, user: TgUser, bot: Bot) -> None:
    items = await order_service.courier_orders(user.telegram_id, active_only=True)
    if not items:
        await message.answer(texts.COURIER_MY_EMPTY)
        return
    await message.answer(texts.COURIER_MY)
    for order in items:
        await message.answer(courier_card(order), reply_markup=ikb.courier_order_actions(order))
        if order.get("latitude") is not None:
            await safe_location(bot, message.chat.id, order["latitude"], order["longitude"])


@router.message(F.text == BTN_STATS, StateFilter(None))
async def courier_stats(message: Message, user: TgUser) -> None:
    data = await stats_service.courier_dashboard(user.telegram_id)
    await message.answer(texts.COURIER_STATS.format(**data))


@router.callback_query(CourierCB.filter(F.action == "view"))
async def view_order(call: CallbackQuery, callback_data: CourierCB) -> None:
    order = await order_service.get(callback_data.order_id)
    if not order:
        await call.answer(texts.OLD_MESSAGE, show_alert=True)
        return
    await edit(call, courier_card(order), ikb.courier_view_actions(order))
    await call.answer()


@router.callback_query(CourierCB.filter(F.action == "take"))
async def take_order(call: CallbackQuery, callback_data: CourierCB, user: TgUser, bot: Bot) -> None:
    order, status = await order_service.courier_take(callback_data.order_id, user.telegram_id)
    if status == "taken":
        await call.answer(texts.COURIER_ALREADY_TAKEN.format(id=callback_data.order_id), show_alert=True)
        await edit(call, texts.COURIER_ORDER_BUSY.format(id=callback_data.order_id), None)
        return
    if not order:
        await call.answer(texts.SOMETHING_WRONG, show_alert=True)
        return
    await edit(call, courier_card(order), ikb.courier_order_actions(order))
    await call.answer(texts.COURIER_TOOK.format(id=order["id"]), show_alert=True)
    if order.get("latitude") is not None:
        await safe_location(bot, call.from_user.id, order["latitude"], order["longitude"])
    await on_courier_took(bot, order)


@router.callback_query(CourierCB.filter(F.action == "delivered"))
async def mark_delivered(call: CallbackQuery, callback_data: CourierCB, user: TgUser, bot: Bot) -> None:
    order = await order_service.courier_delivered(callback_data.order_id, user.telegram_id)
    if not order:
        await call.answer(texts.COURIER_CANNOT_CLOSE, show_alert=True)
        return
    await edit(call, courier_card(order), None)
    await call.answer(texts.COURIER_DELIVERED.format(id=order["id"]), show_alert=True)
    await on_courier_delivered(bot, order)


@router.callback_query(CourierCB.filter(F.action == "location"))
async def send_location(call: CallbackQuery, callback_data: CourierCB, bot: Bot) -> None:
    order = await order_service.get(callback_data.order_id)
    if not order or order.get("latitude") is None:
        await call.answer(texts.NO_LOCATION, show_alert=True)
        return
    await safe_location(bot, call.from_user.id, order["latitude"], order["longitude"])
    await call.answer()
