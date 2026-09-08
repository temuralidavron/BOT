from aiogram import F, Router
from aiogram.filters import Command, StateFilter
from aiogram.types import Message

import keyboards as kb
import services
from filters import IsAdmin

router = Router(name="admin")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


@router.message(Command("admin"), StateFilter(None))
@router.message(F.text == kb.BTN_ADMIN, StateFilter(None))
async def panel(message: Message):
    statistika = await services.admin_statistika()
    await message.answer(
        "⚙️ <b>Admin panel</b>\n\n"
        f"🆕 Yangi buyurtmalar: <b>{statistika['yangi']}</b>\n"
        f"📦 Jami buyurtmalar: <b>{statistika['jami']}</b>\n"
        f"👥 Foydalanuvchilar: <b>{statistika['mijozlar']}</b>\n"
        f"🛵 Kuryerlar: <b>{statistika['kuryerlar']}</b>\n\n"
        "<i>Buyurtmalarni boshqarish 10-darsda qo'shiladi.</i>"
    )
