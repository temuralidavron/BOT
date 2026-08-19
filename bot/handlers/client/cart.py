from aiogram import F, Router
from aiogram.filters import Command, StateFilter
from aiogram.types import CallbackQuery, Message

from bot import texts
from bot.callbacks import CartCB, MenuCB
from bot.keyboards import inline as ikb
from bot.keyboards import reply as rkb
from bot.services import cart as cart_service
from bot.utils.render import cart_text
from bot.utils.ui import edit
from core.models import TgUser

router = Router(name="client-cart")


async def render_cart(target: Message | CallbackQuery, user: TgUser) -> dict:
    snap = await cart_service.snapshot(user.telegram_id)
    if not snap["items"]:
        text, markup = texts.CART_EMPTY, None
    else:
        text, markup = cart_text(snap), ikb.cart(snap["items"])
    if isinstance(target, CallbackQuery):
        await edit(target, text, markup)
    else:
        await target.answer(text, reply_markup=markup)
    return snap


@router.message(Command("cart"), StateFilter(None))
@router.message(F.text.startswith(rkb.BTN_CART), StateFilter(None))
async def open_cart(message: Message, user: TgUser) -> None:
    await render_cart(message, user)


@router.callback_query(MenuCB.filter(F.action == "cart"))
async def open_cart_cb(call: CallbackQuery, user: TgUser) -> None:
    await render_cart(call, user)
    await call.answer()


@router.callback_query(CartCB.filter(F.action.in_({"inc", "dec"})))
async def change_qty(call: CallbackQuery, callback_data: CartCB, user: TgUser) -> None:
    delta = 1 if callback_data.action == "inc" else -1
    await cart_service.set_quantity(user.telegram_id, callback_data.item_id, delta)
    await render_cart(call, user)
    await call.answer()


@router.callback_query(CartCB.filter(F.action == "del"))
async def delete_item(call: CallbackQuery, callback_data: CartCB, user: TgUser) -> None:
    await cart_service.remove(user.telegram_id, callback_data.item_id)
    await render_cart(call, user)
    await call.answer("🗑 O'chirildi")


@router.callback_query(CartCB.filter(F.action == "clear"))
async def clear_cart(call: CallbackQuery, user: TgUser) -> None:
    await cart_service.clear(user.telegram_id)
    await edit(call, texts.CART_EMPTY, None)
    await call.answer(texts.CART_CLEARED)
