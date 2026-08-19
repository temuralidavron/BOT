from aiogram import Bot, F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot import texts
from bot.callbacks import AdminCB
from bot.filters import IsAdmin
from bot.keyboards import inline as ikb
from bot.keyboards import reply as rkb
from bot.services import catalog as catalog_service
from bot.services import orders as order_service
from bot.services import stats as stats_service
from bot.services import users as user_service
from bot.states import AdminBroadcast, AdminCancel
from bot.utils.events import on_order_canceled, on_order_confirmed, on_status_changed
from bot.utils.format import money
from bot.utils.notify import fan_out, safe_location
from bot.utils.render import admin_card
from bot.utils.ui import edit
from core.models import OrderStatus, TgUser

router = Router(name="admin")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


@router.message(Command("admin"), StateFilter(None))
@router.message(F.text == rkb.BTN_ADMIN, StateFilter(None))
async def panel(message: Message) -> None:
    await message.answer(texts.ADMIN_PANEL, reply_markup=ikb.admin_panel())


@router.callback_query(AdminCB.filter(F.action == "panel"))
async def panel_cb(call: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await edit(call, texts.ADMIN_PANEL, ikb.admin_panel())
    await call.answer()


@router.callback_query(AdminCB.filter(F.action == "orders"))
async def orders_list(call: CallbackQuery, callback_data: AdminCB) -> None:
    if callback_data.value == "active":
        items = await order_service.active_orders()
        title = texts.ADMIN_ORDERS_ACTIVE_TITLE
    else:
        items = await order_service.orders_by_status(callback_data.value or OrderStatus.NEW)
        title = texts.ADMIN_ORDERS_NEW_TITLE
    if not items:
        await edit(call, texts.ADMIN_ORDERS_EMPTY, ikb.admin_panel())
    else:
        await edit(call, texts.ADMIN_LIST_COUNT.format(title=title, count=len(items)),
                   ikb.admin_orders_list(items))
    await call.answer()


@router.callback_query(AdminCB.filter(F.action.in_({"view", "refresh"})))
async def view_order(call: CallbackQuery, callback_data: AdminCB) -> None:
    order = await order_service.get(callback_data.order_id)
    if not order:
        await call.answer(texts.OLD_MESSAGE, show_alert=True)
        return
    await edit(call, admin_card(order), ikb.admin_order_actions(order))
    await call.answer("🔄" if callback_data.action == "refresh" else None)


@router.callback_query(AdminCB.filter(F.action == "confirm"))
async def confirm_order(call: CallbackQuery, callback_data: AdminCB, user: TgUser, bot: Bot) -> None:
    order = await order_service.get(callback_data.order_id)
    if not order or order["status"] != OrderStatus.NEW:
        await call.answer("Bu buyurtma allaqachon ko'rib chiqilgan.", show_alert=True)
        return
    order = await order_service.set_status(
        callback_data.order_id, OrderStatus.CONFIRMED, user.telegram_id, "Admin tasdiqladi"
    )
    await edit(call, admin_card(order), ikb.admin_order_actions(order))
    await call.answer(texts.ADMIN_ORDER_CONFIRMED.format(id=order["id"]), show_alert=True)
    await on_order_confirmed(bot, order)


@router.callback_query(AdminCB.filter(F.action == "preparing"))
async def preparing_order(call: CallbackQuery, callback_data: AdminCB, user: TgUser, bot: Bot) -> None:
    order = await order_service.set_status(
        callback_data.order_id, OrderStatus.PREPARING, user.telegram_id, "Tayyorlanmoqda"
    )
    if not order:
        await call.answer(texts.OLD_MESSAGE, show_alert=True)
        return
    await edit(call, admin_card(order), ikb.admin_order_actions(order))
    await call.answer("👨‍🍳")
    await on_status_changed(bot, order)


@router.callback_query(AdminCB.filter(F.action == "cancel"))
async def ask_cancel_reason(call: CallbackQuery, callback_data: AdminCB, state: FSMContext) -> None:
    await state.set_state(AdminCancel.reason)
    await state.update_data(order_id=callback_data.order_id)
    await call.message.answer(texts.ADMIN_ASK_CANCEL_REASON, reply_markup=rkb.cancel_only())
    await call.answer()


@router.message(AdminCancel.reason, F.text)
async def do_cancel(message: Message, state: FSMContext, user: TgUser, bot: Bot) -> None:
    data = await state.get_data()
    await state.clear()
    reason = (message.text or "").strip()[:255]
    order = await order_service.set_status(
        data.get("order_id"), OrderStatus.CANCELED, user.telegram_id, reason
    )
    if not order:
        await message.answer(texts.OLD_MESSAGE, reply_markup=rkb.main_menu(user.role))
        return
    await message.answer(
        texts.ADMIN_ORDER_CANCELED.format(id=order["id"]),
        reply_markup=rkb.main_menu(user.role),
    )
    await on_order_canceled(bot, order, reason)


@router.callback_query(AdminCB.filter(F.action == "location"))
async def order_location(call: CallbackQuery, callback_data: AdminCB, bot: Bot) -> None:
    order = await order_service.get(callback_data.order_id)
    if not order or order.get("latitude") is None:
        await call.answer(texts.NO_LOCATION, show_alert=True)
        return
    await safe_location(bot, call.from_user.id, order["latitude"], order["longitude"])
    await call.answer()


@router.callback_query(AdminCB.filter(F.action == "stats"))
async def show_stats(call: CallbackQuery) -> None:
    data = await stats_service.dashboard()
    top = "\n".join(f"• {name} — {qty} ta" for name, qty in data["top_products"]) or "• —"
    await edit(
        call,
        texts.ADMIN_STATS.format(
            orders_today=data["orders_today"],
            orders_month=data["orders_month"],
            orders_total=data["orders_total"],
            orders_active=data["orders_active"],
            revenue_today=money(data["revenue_today"]),
            revenue_month=money(data["revenue_month"]),
            revenue_total=money(data["revenue_total"]),
            clients=data["clients"],
            couriers=data["couriers"],
            blocked=data["blocked"],
            top_products=top,
        ),
        ikb.admin_panel(),
    )
    await call.answer()


@router.callback_query(AdminCB.filter(F.action == "shop"))
async def shop_settings(call: CallbackQuery) -> None:
    cfg = await catalog_service.shop_settings()
    await edit(
        call,
        texts.ADMIN_SHOP_SETTINGS.format(
            state="🟢 Ochiq" if cfg.is_open else "🔴 Yopiq",
            open_hour=cfg.open_hour,
            close_hour=cfg.close_hour,
            fee=money(cfg.delivery_fee),
            min_order=money(cfg.min_order_amount),
            free_from=money(cfg.free_delivery_from),
        ),
        ikb.admin_shop(cfg.is_open),
    )
    await call.answer()


@router.callback_query(AdminCB.filter(F.action == "toggle_shop"))
async def toggle_shop(call: CallbackQuery) -> None:
    is_open = await catalog_service.toggle_shop()
    await call.answer(texts.ADMIN_SHOP_OPENED if is_open else texts.ADMIN_SHOP_CLOSED, show_alert=True)
    await shop_settings(call)


@router.callback_query(AdminCB.filter(F.action == "broadcast"))
async def broadcast_start(call: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AdminBroadcast.text)
    await edit(call, texts.ADMIN_BROADCAST_ASK, None)
    await call.message.answer(texts.ADMIN_BROADCAST_PROMPT, reply_markup=rkb.cancel_only())
    await call.answer()


@router.message(AdminBroadcast.text, F.text)
async def broadcast_preview(message: Message, state: FSMContext) -> None:
    text = message.text or ""
    targets = await user_service.broadcast_targets()
    await state.update_data(text=text, count=len(targets))
    await state.set_state(AdminBroadcast.confirm)
    await message.answer(
        texts.ADMIN_BROADCAST_CONFIRM.format(count=len(targets), text=text),
        reply_markup=ikb.broadcast_confirm(),
    )


@router.callback_query(AdminBroadcast.confirm, AdminCB.filter(F.action == "broadcast_send"))
async def broadcast_send(call: CallbackQuery, state: FSMContext, user: TgUser, bot: Bot) -> None:
    data = await state.get_data()
    await state.clear()
    text = data.get("text") or ""
    if not text:
        await call.answer(texts.SOMETHING_WRONG, show_alert=True)
        return
    await edit(call, texts.ADMIN_BROADCAST_SENDING, None)
    targets = await user_service.broadcast_targets()
    sent, failed = await fan_out(bot, targets, text)
    await stats_service.log_broadcast(text, sent, failed, user.telegram_id)
    await call.message.answer(
        texts.ADMIN_BROADCAST_DONE.format(sent=sent, failed=failed),
        reply_markup=rkb.main_menu(user.role),
    )
    await call.answer()
