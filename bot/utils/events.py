"""Cross-role notifications triggered by order lifecycle changes."""
import logging

from aiogram import Bot
from django.conf import settings

from bot import texts
from bot.keyboards import inline as ikb
from bot.services import users as user_service
from bot.utils.format import money
from bot.utils.notify import fan_out, safe_location, safe_send
from bot.utils.render import admin_card, courier_card, order_lines

logger = logging.getLogger(__name__)


async def on_order_created(bot: Bot, order: dict) -> None:
    admins = await user_service.admin_ids()
    text = admin_card(order)
    for admin_id in admins:
        await safe_send(bot, admin_id, text, ikb.admin_order_actions(order))
        if order.get("latitude") is not None:
            await safe_location(bot, admin_id, order["latitude"], order["longitude"])
    if settings.ORDER_CHANNEL_ID:
        await safe_send(bot, int(settings.ORDER_CHANNEL_ID), text)


async def on_order_confirmed(bot: Bot, order: dict) -> None:
    await safe_send(bot, order["client_id"], texts.CLIENT_CONFIRMED.format(id=order["id"]))
    couriers = await user_service.courier_ids(only_on_shift=True)
    if not couriers:
        couriers = await user_service.courier_ids(only_on_shift=False)
    text = texts.COURIER_NEW_ORDER.format(
        id=order["id"],
        lines=order_lines(order),
        total=money(order["total"]),
        payment=order["payment_display"],
        address=order.get("address") or "📍 lokatsiya",
    )
    await fan_out(bot, couriers, text, ikb.courier_take(order["id"]))


async def on_order_canceled(bot: Bot, order: dict, reason: str = "") -> None:
    tail = texts.CANCEL_REASON_SUFFIX.format(reason=reason) if reason else ""
    await safe_send(bot, order["client_id"], texts.CLIENT_CANCELED.format(id=order["id"]) + tail)
    if order.get("courier_id"):
        await safe_send(bot, order["courier_id"], texts.COURIER_ORDER_CANCELED.format(id=order["id"]))


async def on_status_changed(bot: Bot, order: dict) -> None:
    text = texts.CLIENT_STATUS.get(order["status"])
    if text:
        await safe_send(bot, order["client_id"], text.format(id=order["id"]))


async def on_courier_took(bot: Bot, order: dict) -> None:
    await safe_send(
        bot,
        order["client_id"],
        texts.CLIENT_COURIER_ASSIGNED.format(
            id=order["id"],
            courier=order["courier_name"] or "Kuryer",
            phone=order["courier_phone"] or "—",
        ),
    )
    for admin_id in await user_service.admin_ids():
        await safe_send(bot, admin_id, texts.ADMIN_ORDER_TAKEN.format(
            id=order["id"], courier=order["courier_name"]))


async def on_courier_delivered(bot: Bot, order: dict) -> None:
    await safe_send(
        bot,
        order["client_id"],
        texts.CLIENT_AWAITING_CONFIRM.format(id=order["id"]),
        ikb.receipt_prompt(order["id"]),
    )


async def on_client_received(bot: Bot, order: dict) -> None:
    if order.get("courier_id"):
        await safe_send(bot, order["courier_id"],
                        texts.COURIER_ORDER_CONFIRMED_BY_CLIENT.format(id=order["id"]))
    for admin_id in await user_service.admin_ids():
        await safe_send(bot, admin_id, texts.ADMIN_ORDER_DONE.format(
            id=order["id"], total=money(order["total"])))


async def notify_courier_card(bot: Bot, chat_id: int, order: dict) -> None:
    await safe_send(bot, chat_id, courier_card(order), ikb.courier_order_actions(order))
    if order.get("latitude") is not None:
        await safe_location(bot, chat_id, order["latitude"], order["longitude"])
