from aiogram.filters import Filter
from aiogram.types import TelegramObject

from core.models import Role, TgUser


class RoleFilter(Filter):
    def __init__(self, *roles: str):
        self.roles = set(roles)

    async def __call__(self, event: TelegramObject, user: TgUser | None = None) -> bool:
        return bool(user) and user.role in self.roles


class IsAdmin(RoleFilter):
    def __init__(self):
        super().__init__(Role.ADMIN)


class IsCourier(RoleFilter):
    """Admins can use courier tooling too."""

    def __init__(self):
        super().__init__(Role.COURIER, Role.ADMIN)


class IsRegistered(Filter):
    async def __call__(self, event: TelegramObject, user: TgUser | None = None) -> bool:
        return bool(user and user.phone)
