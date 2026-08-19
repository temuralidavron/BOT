import asyncio
import logging

from aiogram import Bot
from aiogram.exceptions import TelegramUnauthorizedError
from aiogram.types import BotCommand, BotCommandScopeDefault
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from bot.loader import build_bot, build_dispatcher

logger = logging.getLogger(__name__)

COMMANDS = [
    BotCommand(command="start", description="Botni ishga tushirish"),
    BotCommand(command="menu", description="Menyu"),
    BotCommand(command="cart", description="Savat"),
    BotCommand(command="orders", description="Buyurtmalarim"),
    BotCommand(command="profile", description="Profil"),
    BotCommand(command="help", description="Yordam"),
]


async def set_commands(bot: Bot) -> None:
    await bot.set_my_commands(COMMANDS, scope=BotCommandScopeDefault())


async def run(skip_updates: bool) -> None:
    bot = build_bot()
    dp = build_dispatcher()
    try:
        me = await bot.get_me()
        logger.info("Starting bot @%s (id=%s)", me.username, me.id)
        await set_commands(bot)
        if skip_updates:
            await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await bot.session.close()
        await dp.storage.close()


class Command(BaseCommand):
    help = "Telegram botni long-polling rejimida ishga tushiradi"

    def add_arguments(self, parser):
        parser.add_argument("--skip-updates", action="store_true", help="Kutilayotgan update'larni tashlab yuborish")

    def handle(self, *args, **options):
        if not settings.BOT_TOKEN:
            raise CommandError("BOT_TOKEN .env faylida ko'rsatilmagan.")
        try:
            asyncio.run(run(options["skip_updates"]))
        except KeyboardInterrupt:
            self.stdout.write(self.style.WARNING("\nBot to'xtatildi."))
        except TelegramUnauthorizedError as exc:
            raise CommandError(f"BOT_TOKEN noto'g'ri: {exc}") from exc
