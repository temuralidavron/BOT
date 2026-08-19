import time
from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, TelegramObject, Update


class ThrottlingMiddleware(BaseMiddleware):
    """Drops events that arrive faster than `rate` seconds apart, per user."""

    def __init__(self, rate: float = 0.4, cache_size: int = 10_000):
        self.rate = rate
        self.cache_size = cache_size
        self._seen: dict[int, float] = {}

    def _prune(self) -> None:
        if len(self._seen) <= self.cache_size:
            return
        cutoff = time.monotonic() - 60
        self._seen = {k: v for k, v in self._seen.items() if v > cutoff}

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        tg_user = data.get("event_from_user")
        if tg_user is None:
            return await handler(event, data)

        now = time.monotonic()
        last = self._seen.get(tg_user.id, 0.0)
        if now - last < self.rate:
            target = event.event if isinstance(event, Update) else event
            if isinstance(target, CallbackQuery):
                await target.answer("⏳ Sekinroq…")
            return None
        self._seen[tg_user.id] = now
        self._prune()
        return await handler(event, data)
