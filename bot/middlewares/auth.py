import logging
from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject, Update

from bot import texts
from bot.services import users as user_service

logger = logging.getLogger(__name__)


class AuthMiddleware(BaseMiddleware):
    """Resolves the Telegram user into a TgUser row and injects it as `user`."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        tg_user = data.get("event_from_user")
        if tg_user is None or tg_user.is_bot:
            return await handler(event, data)

        user, created = await user_service.get_or_create_user(
            telegram_id=tg_user.id,
            full_name=tg_user.full_name,
            username=tg_user.username or "",
        )
        if created:
            logger.info("New user registered: %s (%s)", tg_user.id, tg_user.full_name)

        if user.is_blocked:
            await self._reject(event)
            return None

        data["user"] = user
        data["is_new_user"] = created
        return await handler(event, data)

    @staticmethod
    async def _reject(event: TelegramObject) -> None:
        """Outer middlewares receive an Update, so unwrap it before replying."""
        target = event.event if isinstance(event, Update) else event
        if isinstance(target, Message):
            await target.answer(texts.BLOCKED)
        elif isinstance(target, CallbackQuery):
            await target.answer(texts.BLOCKED, show_alert=True)
