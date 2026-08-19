from asgiref.sync import sync_to_async
from django.conf import settings

from core.models import Cart, Role, TgUser


@sync_to_async
def get_or_create_user(telegram_id: int, full_name: str, username: str = "") -> tuple[TgUser, bool]:
    role = Role.ADMIN if telegram_id in settings.ADMIN_IDS else Role.CLIENT
    user, created = TgUser.objects.get_or_create(
        telegram_id=telegram_id,
        defaults={"full_name": full_name[:255], "username": username or "", "role": role},
    )
    changed = []
    if username and user.username != username:
        user.username = username
        changed.append("username")
    if telegram_id in settings.ADMIN_IDS and user.role != Role.ADMIN:
        user.role = Role.ADMIN
        changed.append("role")
    if changed:
        user.save(update_fields=changed + ["updated_at"])
    Cart.objects.get_or_create(user=user)
    return user, created


@sync_to_async
def get_user(telegram_id: int) -> TgUser | None:
    return TgUser.objects.filter(telegram_id=telegram_id).first()


@sync_to_async
def update_user(telegram_id: int, **fields) -> TgUser | None:
    user = TgUser.objects.filter(telegram_id=telegram_id).first()
    if not user:
        return None
    for key, value in fields.items():
        setattr(user, key, value)
    user.save(update_fields=list(fields) + ["updated_at"])
    return user


@sync_to_async
def is_registered(telegram_id: int) -> bool:
    return TgUser.objects.filter(telegram_id=telegram_id).exclude(phone="").exists()


@sync_to_async
def toggle_shift(telegram_id: int) -> bool:
    user = TgUser.objects.filter(telegram_id=telegram_id).first()
    if not user:
        return False
    user.is_on_shift = not user.is_on_shift
    user.save(update_fields=["is_on_shift", "updated_at"])
    return user.is_on_shift


@sync_to_async
def courier_ids(only_on_shift: bool = True) -> list[int]:
    qs = TgUser.objects.filter(role=Role.COURIER, is_blocked=False)
    if only_on_shift:
        qs = qs.filter(is_on_shift=True)
    return list(qs.values_list("telegram_id", flat=True))


@sync_to_async
def admin_ids() -> list[int]:
    db_ids = set(
        TgUser.objects.filter(role=Role.ADMIN, is_blocked=False).values_list("telegram_id", flat=True)
    )
    return sorted(db_ids | set(settings.ADMIN_IDS))


@sync_to_async
def broadcast_targets() -> list[int]:
    return list(TgUser.objects.filter(is_blocked=False).values_list("telegram_id", flat=True))
