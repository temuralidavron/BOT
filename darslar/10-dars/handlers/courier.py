from aiogram import F, Router
from aiogram.filters import Command, StateFilter
from aiogram.types import KeyboardButton, Message, ReplyKeyboardMarkup
from aiogram.utils.keyboard import ReplyKeyboardBuilder

import keyboards as kb
import services
from filters import IsCourier

router = Router(name="courier")
router.message.filter(IsCourier())
router.callback_query.filter(IsCourier())

BTN_SMENA_ON = "🟢 Smenani boshlash"
BTN_SMENA_OFF = "🔴 Smenani tugatish"
BTN_ORQAGA = "🔙 Asosiy menyu"


def kuryer_menyu(smenada: bool) -> ReplyKeyboardMarkup:
    k = ReplyKeyboardBuilder()
    k.row(KeyboardButton(text=BTN_SMENA_OFF if smenada else BTN_SMENA_ON))
    k.row(KeyboardButton(text=BTN_ORQAGA))
    return k.as_markup(resize_keyboard=True)


@router.message(Command("kuryer"), StateFilter(None))
@router.message(F.text == kb.BTN_KURYER, StateFilter(None))
async def panel(message: Message, user: dict):
    await message.answer(
        f"🛵 <b>Kuryer paneli</b>\n\nSmena: <b>{'🟢 ochiq' if user['smenada'] else '🔴 yopiq'}</b>\n\n"
        "<i>Buyurtmalarni olish 11-darsda qo'shiladi.</i>",
        reply_markup=kuryer_menyu(user["smenada"]),
    )


@router.message(F.text.in_({BTN_SMENA_ON, BTN_SMENA_OFF}), StateFilter(None))
async def smena(message: Message, user: dict):
    smenada = await services.smena_almashtirish(user["telegram_id"])
    await message.answer(
        "🟢 Smena boshlandi. Yangi buyurtmalar sizga yuboriladi."
        if smenada else "🔴 Smena tugadi.",
        reply_markup=kuryer_menyu(smenada),
    )


@router.message(F.text == BTN_ORQAGA, StateFilter(None))
async def orqaga(message: Message, user: dict):
    dona = await services.savat_dona(user["telegram_id"])
    await message.answer("🏠 Asosiy menyu",
                         reply_markup=kb.bosh_menyu(user["rol"], dona))
