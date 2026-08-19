import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from django.conf import settings

from bot.middlewares import AuthMiddleware, ThrottlingMiddleware

logger = logging.getLogger(__name__)


def build_storage():
    if settings.USE_REDIS:
        try:
            from aiogram.fsm.storage.redis import RedisStorage

            logger.info("FSM storage: Redis (%s)", settings.REDIS_URL)
            return RedisStorage.from_url(settings.REDIS_URL)
        except ImportError:
            logger.warning("redis extra is not installed, falling back to MemoryStorage")
    logger.info("FSM storage: memory")
    return MemoryStorage()


def build_bot(token: str | None = None, session=None) -> Bot:
    return Bot(
        token=token or settings.BOT_TOKEN,
        session=session,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML, link_preview_is_disabled=True),
    )


def build_dispatcher(storage=None, throttle_rate: float = 0.35) -> Dispatcher:
    from bot.handlers import register_routers

    dp = Dispatcher(storage=storage or build_storage())
    if throttle_rate > 0:
        dp.update.middleware(ThrottlingMiddleware(rate=throttle_rate))
    dp.update.middleware(AuthMiddleware())
    register_routers(dp)
    return dp
