"""A fake Telegram transport: records every outgoing API call and answers it locally."""
from __future__ import annotations

import datetime as dt
from collections.abc import AsyncGenerator
from typing import Any

from aiogram import Bot
from aiogram.client.session.base import BaseSession
from aiogram.methods import TelegramMethod
from aiogram.types import Chat, Message, Update, User

TEST_BOT = User(id=42, is_bot=True, first_name="TestBot", username="test_bot")


class MockedSession(BaseSession):
    def __init__(self):
        super().__init__()
        self.requests: list[TelegramMethod[Any]] = []
        self.closed = False
        self._message_id = 1000

    # ------------------------------------------------------------------ helpers
    def calls(self, method_name: str) -> list[TelegramMethod[Any]]:
        return [r for r in self.requests if type(r).__name__ == method_name]

    def last(self, method_name: str) -> TelegramMethod[Any] | None:
        found = self.calls(method_name)
        return found[-1] if found else None

    @property
    def texts(self) -> list[str]:
        out = []
        for req in self.requests:
            for field in ("text", "caption"):
                value = getattr(req, field, None)
                if isinstance(value, str):
                    out.append(value)
        return out

    def contains(self, needle: str) -> bool:
        return any(needle in t for t in self.texts)

    def clear(self) -> None:
        self.requests.clear()

    # ----------------------------------------------------------------- protocol
    async def close(self) -> None:
        self.closed = True

    async def stream_content(self, *args, **kwargs) -> AsyncGenerator[bytes, None]:
        yield b""

    async def make_request(self, bot: Bot, method: TelegramMethod[Any], timeout: int | None = None):
        self.requests.append(method)
        return self._respond(bot, method)

    # ------------------------------------------------------------------ replies
    def _respond(self, bot: Bot, method: TelegramMethod[Any]):
        name = type(method).__name__
        if name == "GetMe":
            return TEST_BOT
        if name in {"SendMessage", "SendPhoto", "SendLocation", "SendVenue", "CopyMessage"}:
            return self._fake_message(method)
        if name in {"EditMessageText", "EditMessageCaption", "EditMessageMedia", "EditMessageReplyMarkup"}:
            return self._fake_message(method)
        if name in {"AnswerCallbackQuery", "DeleteMessage", "SetMyCommands", "DeleteWebhook"}:
            return True
        return True

    def _fake_message(self, method) -> Message:
        self._message_id += 1
        chat_id = getattr(method, "chat_id", None) or 1
        return Message(
            message_id=self._message_id,
            date=dt.datetime.now(dt.UTC),
            chat=Chat(id=int(chat_id), type="private"),
            from_user=TEST_BOT,
            text=getattr(method, "text", None) or getattr(method, "caption", None) or "",
        )


class Conversation:
    """Feeds updates into a Dispatcher as if a real person were tapping buttons."""

    def __init__(self, dp, bot: Bot, session: MockedSession, user: User):
        self.dp = dp
        self.bot = bot
        self.session = session
        self.user = user
        self._update_id = 0
        self._message_id = 0

    def _next(self, attr: str) -> int:
        value = getattr(self, attr) + 1
        setattr(self, attr, value)
        return value

    def _chat(self) -> Chat:
        return Chat(id=self.user.id, type="private")

    def message(self, text: str, **extra) -> Message:
        return Message(
            message_id=self._next("_message_id"),
            date=dt.datetime.now(dt.UTC),
            chat=self._chat(),
            from_user=self.user,
            text=text,
            **extra,
        )

    async def send(self, text: str, **extra):
        self.session.clear()
        update = Update(update_id=self._next("_update_id"), message=self.message(text, **extra))
        await self.dp.feed_update(self.bot, update)
        return self.session

    async def send_event(self, **kwargs):
        """Send a non-text message: contact=..., location=..."""
        self.session.clear()
        message = Message(
            message_id=self._next("_message_id"),
            date=dt.datetime.now(dt.UTC),
            chat=self._chat(),
            from_user=self.user,
            **kwargs,
        )
        await self.dp.feed_update(self.bot, Update(update_id=self._next("_update_id"), message=message))
        return self.session

    async def click(self, data: str, message_id: int = 1, has_photo: bool = False):
        from aiogram.types import CallbackQuery

        self.session.clear()
        source = Message(
            message_id=message_id,
            date=dt.datetime.now(dt.UTC),
            chat=self._chat(),
            from_user=TEST_BOT,
            text="…",
        )
        call = CallbackQuery(
            id=f"cb{self._next('_update_id')}",
            from_user=self.user,
            chat_instance="test-instance",
            data=data,
            message=source,
        )
        await self.dp.feed_update(self.bot, Update(update_id=self._update_id, callback_query=call))
        return self.session

    def buttons(self) -> list[tuple[str, str]]:
        """(text, callback_data) pairs from the most recent outgoing keyboard."""
        pairs: list[tuple[str, str]] = []
        for req in reversed(self.session.requests):
            markup = getattr(req, "reply_markup", None)
            rows = getattr(markup, "inline_keyboard", None)
            if not rows:
                continue
            for row in rows:
                for btn in row:
                    if btn.callback_data:
                        pairs.append((btn.text, btn.callback_data))
            if pairs:
                break
        return pairs

    def find_button(self, needle: str) -> str | None:
        for text, data in self.buttons():
            if needle in text:
                return data
        return None
