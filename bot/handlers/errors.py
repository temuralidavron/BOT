import logging

from aiogram import Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import ErrorEvent

from bot import texts

logger = logging.getLogger(__name__)
router = Router(name="errors")


@router.errors()
async def catch_all(event: ErrorEvent) -> bool:
    exc = event.exception
    if isinstance(exc, TelegramBadRequest) and "message is not modified" in str(exc):
        return True

    logger.exception("Unhandled error while processing update", exc_info=exc)

    update = event.update
    try:
        if getattr(update, "callback_query", None):
            await update.callback_query.answer(texts.SOMETHING_WRONG, show_alert=True)
        elif getattr(update, "message", None):
            await update.message.answer(texts.SOMETHING_WRONG)
    except Exception:  # noqa: BLE001
        logger.debug("Failed to notify user about the error")
    return True
