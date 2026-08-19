from aiogram import F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from bot import texts
from bot.keyboards import reply as rkb
from bot.services import cart as cart_service
from bot.services import orders as order_service
from bot.services import users as user_service
from bot.states import Profile
from bot.utils.format import dt, normalize_phone
from core.models import Role, TgUser

router = Router(name="client-profile")

@router.message(Command("profile"), StateFilter(None))
@router.message(F.text == rkb.BTN_PROFILE, StateFilter(None))
async def show_profile(message: Message, user: TgUser) -> None:
    orders_count = await order_service.count_user_orders(user.telegram_id)
    await message.answer(
        texts.PROFILE.format(
            name=user.full_name,
            phone=user.phone or "—",
            role=Role(user.role).label,
            orders=orders_count,
            created=dt(user.created_at),
        ),
        reply_markup=rkb.profile_menu(),
    )


@router.message(F.text == rkb.BTN_EDIT_NAME, StateFilter(None))
async def ask_name(message: Message, state: FSMContext) -> None:
    await state.set_state(Profile.name)
    await message.answer(texts.ASK_NAME, reply_markup=rkb.cancel_only())


@router.message(Profile.name, F.text)
async def save_name(message: Message, state: FSMContext, user: TgUser) -> None:
    name = (message.text or "").strip()
    if len(name) < 3:
        await message.answer(texts.ASK_NAME_INVALID)
        return
    updated = await user_service.update_user(user.telegram_id, full_name=name[:255])
    await state.clear()
    count = await cart_service.badge_count(user.telegram_id)
    await message.answer(
        texts.PROFILE_NAME_UPDATED.format(name=name),
        reply_markup=rkb.main_menu((updated or user).role, count),
    )


@router.message(F.text == rkb.BTN_EDIT_PHONE, StateFilter(None))
async def ask_phone(message: Message, state: FSMContext) -> None:
    await state.set_state(Profile.phone)
    await message.answer(texts.ASK_PHONE, reply_markup=rkb.request_phone())


@router.message(Profile.phone, F.contact)
async def save_phone_contact(message: Message, state: FSMContext, user: TgUser) -> None:
    await _save_phone(message, state, user, message.contact.phone_number)


@router.message(Profile.phone, F.text)
async def save_phone_text(message: Message, state: FSMContext, user: TgUser) -> None:
    await _save_phone(message, state, user, message.text or "")


async def _save_phone(message: Message, state: FSMContext, user: TgUser, raw: str) -> None:
    phone = normalize_phone(raw)
    if not phone:
        await message.answer(texts.ASK_PHONE_INVALID)
        return
    updated = await user_service.update_user(user.telegram_id, phone=phone)
    await state.clear()
    count = await cart_service.badge_count(user.telegram_id)
    await message.answer(
        texts.PROFILE_PHONE_UPDATED.format(phone=phone),
        reply_markup=rkb.main_menu((updated or user).role, count),
    )
