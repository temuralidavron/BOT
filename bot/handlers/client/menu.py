from aiogram import F, Router
from aiogram.filters import Command, StateFilter
from aiogram.types import CallbackQuery, Message

from bot import texts
from bot.callbacks import MenuCB
from bot.keyboards import inline as ikb
from bot.keyboards import reply as rkb
from bot.services import catalog as catalog_service
from bot.utils.ui import edit
from core.models import TgUser

router = Router(name="client-menu")


async def render_categories(target: Message | CallbackQuery) -> None:
    items = await catalog_service.active_categories()
    if not items:
        text, markup = texts.NO_CATEGORIES, None
    else:
        text, markup = texts.CATEGORIES, ikb.categories(items)
    if isinstance(target, CallbackQuery):
        await edit(target, text, markup)
        await target.answer()
    else:
        await target.answer(text, reply_markup=markup)


@router.message(Command("menu"), StateFilter(None))
@router.message(F.text == rkb.BTN_MENU, StateFilter(None))
async def open_menu(message: Message, user: TgUser) -> None:
    is_open, closed_message = await catalog_service.shop_is_open()
    if not is_open:
        await message.answer(texts.SHOP_CLOSED.format(message=closed_message))
        return
    await render_categories(message)


@router.callback_query(MenuCB.filter(F.action == "categories"))
async def back_to_categories(call: CallbackQuery) -> None:
    await render_categories(call)


@router.callback_query(MenuCB.filter(F.action == "noop"))
async def noop(call: CallbackQuery) -> None:
    await call.answer()


@router.message(StateFilter(None))
async def fallback(message: Message, user: TgUser) -> None:
    """Anything unrecognised lands back on the main menu instead of silence."""
    from bot.handlers.common import show_main_menu

    await show_main_menu(message, user, texts.MAIN_MENU)
