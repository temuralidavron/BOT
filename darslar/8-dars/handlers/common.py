from aiogram import F, Router
from aiogram.filters import Command, CommandStart, StateFilter
from aiogram.types import Message

import keyboards as kb
import services

router = Router(name="common")


@router.message(CommandStart())
async def start(message: Message):
    # 8-dars: har bir foydalanuvchi bazaga yoziladi
    await services.user_olish(message.from_user.id, message.from_user.full_name)
    dona = await services.savat_dona(message.from_user.id)
    await message.answer(
        f"Salom, <b>{message.from_user.full_name}</b>!\n\nMenyudan tanlang 👇",
        reply_markup=kb.bosh_menyu(dona),
    )


@router.message(Command("menyu"))
@router.message(F.text == kb.BTN_MENYU)
async def menyu(message: Message):
    royxat = await services.kategoriyalar()
    if not royxat:
        return await message.answer("😕 Hozircha katalog bo'sh.")
    await message.answer("🍽 <b>Menyu</b>\n\nKategoriyani tanlang:",
                         reply_markup=kb.kategoriyalar(royxat))


@router.message(Command("buyurtmalarim"))
@router.message(F.text == kb.BTN_BUYURTMALAR)
async def buyurtmalarim(message: Message):
    royxat = await services.buyurtmalarim(message.from_user.id)
    if not royxat:
        return await message.answer("📦 Sizda hali buyurtma yo'q.")

    qismlar = []
    for b in royxat:
        elementlar = "\n".join(f"    • {e['nom']} x{e['soni']}" for e in b["elementlar"])
        qismlar.append(
            f"🧾 <b>#{b['id']}</b> — {b['holat']}\n{b['sana']}\n{elementlar}\n"
            f"    💳 <b>{services.narx(b['jami'])}</b>")
    await message.answer("📦 <b>Buyurtmalarim</b>\n\n" + "\n\n".join(qismlar))


@router.message(F.text == kb.BTN_PROFIL)
async def profil(message: Message):
    u = await services.user_olish(message.from_user.id, message.from_user.full_name)
    dona = await services.savat_dona(message.from_user.id)
    await message.answer(
        f"👤 <b>Profil</b>\n\nIsm: <b>{u['ism']}</b>\n"
        f"Telefon: <b>{u['telefon'] or '—'}</b>\n"
        f"ID: <code>{u['telegram_id']}</code>\nSavatda: <b>{dona}</b> dona"
    )


@router.message(F.text, StateFilter(None))
async def boshqa(message: Message):
    dona = await services.savat_dona(message.from_user.id)
    await message.answer("Menyudan tanlang 👇", reply_markup=kb.bosh_menyu(dona))
