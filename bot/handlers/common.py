from aiogram import F, Router
from aiogram.filters import Command, CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from bot import texts
from bot.keyboards import reply as rkb
from bot.services import cart as cart_service
from bot.services import users as user_service
from bot.states import Registration
from bot.utils.format import normalize_phone
from core.models import TgUser

router = Router(name="common")


async def show_main_menu(message: Message, user: TgUser, text: str = texts.MAIN_MENU) -> None:
    count = await cart_service.badge_count(user.telegram_id)
    await message.answer(text, reply_markup=rkb.main_menu(user.role, count))


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext, user: TgUser) -> None:
    await state.clear()
    await message.answer(texts.WELCOME.format(name=user.full_name), reply_markup=rkb.remove)
    if not user.phone:
        await state.set_state(Registration.name)
        await message.answer(texts.ASK_NAME, reply_markup=rkb.cancel_only())
        return
    await show_main_menu(message, user)


@router.message(Registration.name, F.text)
async def reg_name(message: Message, state: FSMContext, user: TgUser) -> None:
    name = (message.text or "").strip()
    if name == rkb.BTN_CANCEL:
        name = user.full_name
    if len(name) < 3:
        await message.answer(texts.ASK_NAME_INVALID)
        return
    await state.update_data(full_name=name[:255])
    await state.set_state(Registration.phone)
    await message.answer(texts.ASK_PHONE, reply_markup=rkb.request_phone())


@router.message(Registration.phone, F.contact)
async def reg_phone_contact(message: Message, state: FSMContext, user: TgUser) -> None:
    await _finish_registration(message, state, user, message.contact.phone_number)


@router.message(Registration.phone, F.text)
async def reg_phone_text(message: Message, state: FSMContext, user: TgUser) -> None:
    await _finish_registration(message, state, user, message.text or "")


async def _finish_registration(message: Message, state: FSMContext, user: TgUser, raw_phone: str) -> None:
    phone = normalize_phone(raw_phone)
    if not phone:
        await message.answer(texts.ASK_PHONE_INVALID)
        return
    data = await state.get_data()
    full_name = data.get("full_name") or user.full_name
    updated = await user_service.update_user(user.telegram_id, full_name=full_name, phone=phone)
    await state.clear()
    await message.answer(texts.REGISTERED.format(name=full_name), reply_markup=rkb.remove)
    await show_main_menu(message, updated or user)


@router.message(Command("help"))
@router.message(F.text == rkb.BTN_HELP)
async def cmd_help(message: Message, user: TgUser) -> None:
    count = await cart_service.badge_count(user.telegram_id)
    await message.answer(texts.HELP, reply_markup=rkb.main_menu(user.role, count))


@router.message(Command("cancel"))
@router.message(F.text == rkb.BTN_CANCEL)
async def cmd_cancel(message: Message, state: FSMContext, user: TgUser) -> None:
    current = await state.get_state()
    await state.clear()
    if current is None:
        await show_main_menu(message, user)
        return
    await message.answer(texts.CANCELLED, reply_markup=rkb.remove)
    await show_main_menu(message, user)


@router.message(F.text == "🔙 Asosiy menyu", StateFilter(None))
async def back_to_main(message: Message, user: TgUser) -> None:
    await show_main_menu(message, user)
