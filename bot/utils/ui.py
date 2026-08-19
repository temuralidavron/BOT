import logging

from aiogram.exceptions import TelegramBadRequest
from aiogram.types import CallbackQuery, InlineKeyboardMarkup

logger = logging.getLogger(__name__)


async def edit(call: CallbackQuery, text: str, markup: InlineKeyboardMarkup | None = None) -> None:
    """Edit the message behind a callback, tolerating photo captions and no-op edits."""
    message = call.message
    if message is None:
        await call.answer()
        return
    try:
        if message.photo or message.video:
            await message.edit_caption(caption=text, reply_markup=markup)
        else:
            await message.edit_text(text, reply_markup=markup)
    except TelegramBadRequest as exc:
        if "message is not modified" in str(exc):
            return
        try:
            await message.answer(text, reply_markup=markup)
        except Exception:  # noqa: BLE001
            logger.debug("Fallback answer failed for %s", call.id)
