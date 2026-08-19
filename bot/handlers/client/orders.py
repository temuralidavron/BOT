from aiogram import Bot, F, Router
from aiogram.filters import Command, StateFilter
from aiogram.types import CallbackQuery, Message

from bot import texts
from bot.callbacks import OrderCB
from bot.keyboards import inline as ikb
from bot.keyboards import reply as rkb
from bot.services import orders as order_service
from bot.services import users as user_service
from bot.utils.events import on_client_received, on_order_canceled
from bot.utils.notify import safe_send
from bot.utils.render import client_card
from bot.utils.ui import edit
from core.models import TgUser

router = Router(name="client-orders")


async def render_list(target: Message | CallbackQuery, user: TgUser) -> None:
    items = await order_service.user_orders(user.telegram_id, limit=10)
    if not items:
        text, markup = texts.MY_ORDERS_EMPTY, None
    else:
        text, markup = texts.MY_ORDERS, ikb.my_orders(items)
    if isinstance(target, CallbackQuery):
        await edit(target, text, markup)
    else:
        await target.answer(text, reply_markup=markup)


@router.message(Command("orders"), StateFilter(None))
@router.message(F.text == rkb.BTN_ORDERS, StateFilter(None))
async def my_orders(message: Message, user: TgUser) -> None:
    await render_list(message, user)


@router.callback_query(OrderCB.filter(F.action == "list"))
async def my_orders_cb(call: CallbackQuery, user: TgUser) -> None:
    await render_list(call, user)
    await call.answer()


@router.callback_query(OrderCB.filter(F.action == "view"))
async def view_order(call: CallbackQuery, callback_data: OrderCB, user: TgUser) -> None:
    order = await order_service.get(callback_data.order_id)
    if not order or order["client_id"] != user.telegram_id:
        await call.answer(texts.NOT_ALLOWED, show_alert=True)
        return
    await edit(call, client_card(order), ikb.order_actions(order))
    await call.answer()


@router.callback_query(OrderCB.filter(F.action == "received"))
async def confirm_receipt(call: CallbackQuery, callback_data: OrderCB, user: TgUser, bot: Bot) -> None:
    order = await order_service.client_confirm_receipt(callback_data.order_id, user.telegram_id)
    if not order:
        await call.answer(texts.ORDER_NOT_CONFIRMABLE, show_alert=True)
        return
    await edit(call, texts.ORDER_RECEIVED_THANKS.format(id=order["id"]), None)
    await call.answer("🎉 Rahmat!")
    await on_client_received(bot, order)


@router.callback_query(OrderCB.filter(F.action == "cancel"))
async def cancel_order(call: CallbackQuery, callback_data: OrderCB, user: TgUser, bot: Bot) -> None:
    order = await order_service.client_cancel(callback_data.order_id, user.telegram_id)
    if not order:
        await call.answer(texts.ORDER_NOT_CANCELABLE, show_alert=True)
        return
    await edit(call, texts.ORDER_CANCELED_BY_USER.format(id=order["id"]), None)
    await call.answer()
    for admin_id in await user_service.admin_ids():
        await safe_send(bot, admin_id, texts.CLIENT_CANCELED_ADMIN.format(id=order["id"]))


@router.callback_query(OrderCB.filter(F.action == "problem"))
async def report_problem(call: CallbackQuery, callback_data: OrderCB, user: TgUser, bot: Bot) -> None:
    order = await order_service.get(callback_data.order_id)
    if not order or order["client_id"] != user.telegram_id:
        await call.answer(texts.NOT_ALLOWED, show_alert=True)
        return
    await call.answer(texts.CLIENT_PROBLEM_SENT, show_alert=True)
    for admin_id in await user_service.admin_ids():
        await safe_send(
            bot,
            admin_id,
            texts.PROBLEM_REPORT.format(
                id=order["id"],
                name=order["client_name"],
                phone=order["phone"],
                status=order["status_display"],
            ),
        )
