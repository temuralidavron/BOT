from decimal import Decimal

import pytest

from bot.services import cart as cart_service
from bot.services import orders as order_service
from bot.services import users as user_service
from bot.utils.format import money, normalize_phone

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("+998901112233", "+998901112233"),
        ("998901112233", "+998901112233"),
        ("901112233", "+998901112233"),
        ("+998 90 111 22 33", "+998901112233"),
        ("90-111-22-33", "+998901112233"),
        ("12345", None),
        ("", None),
        ("+7 999 123 45 67", None),
    ],
)
def test_normalize_phone(raw, expected):
    assert normalize_phone(raw) == expected


@pytest.mark.parametrize(
    "value,expected",
    [(0, "0 so'm"), (1500, "1 500 so'm"), (32000, "32 000 so'm"), (Decimal("1234567"), "1 234 567 so'm")],
)
def test_money_format(value, expected):
    assert money(value) == expected


async def test_add_same_product_twice_increments(registered_client, shop):
    product = shop["products"]["classic"]
    assert await cart_service.add(registered_client.telegram_id, product.pk, 2) == 2
    assert await cart_service.add(registered_client.telegram_id, product.pk, 3) == 5

    from core.models import CartItem

    assert await CartItem.objects.acount() == 1


async def test_add_inactive_product_is_rejected(registered_client, shop):
    product = shop["products"]["classic"]
    product.is_active = False
    await product.asave()
    assert await cart_service.add(registered_client.telegram_id, product.pk, 1) == 0


async def test_snapshot_math(registered_client, shop):
    await cart_service.add(registered_client.telegram_id, shop["products"]["classic"].pk, 2)
    await cart_service.add(registered_client.telegram_id, shop["products"]["cola"].pk, 3)

    snap = await cart_service.snapshot(registered_client.telegram_id)
    assert snap["items_total"] == Decimal("100000")
    assert snap["delivery_fee"] == Decimal("15000")
    assert snap["total"] == Decimal("115000")
    assert snap["count"] == 5


async def test_order_snapshots_price_at_purchase_time(registered_client, shop):
    product = shop["products"]["classic"]
    await cart_service.add(registered_client.telegram_id, product.pk, 2)
    order = await order_service.create_from_cart(
        registered_client.telegram_id, phone="+998901112233", address="Test"
    )
    assert order["items_total"] == Decimal("64000")

    product.price = Decimal("99000")
    await product.asave()

    fresh = await order_service.get(order["id"])
    assert fresh["items"][0]["price"] == Decimal("32000"), "Buyurtma narxi keyingi o'zgarishdan ta'sirlanmasligi kerak"
    assert fresh["items_total"] == Decimal("64000")


async def test_create_order_from_empty_cart_returns_none(registered_client, shop):
    assert await order_service.create_from_cart(registered_client.telegram_id, phone="+998901112233") is None


async def test_create_order_below_minimum_returns_none(registered_client, shop):
    await cart_service.add(registered_client.telegram_id, shop["products"]["cola"].pk, 1)
    assert await order_service.create_from_cart(registered_client.telegram_id, phone="+998901112233") is None


async def test_admin_ids_merges_settings_and_db(admin_user, settings):
    settings.ADMIN_IDS = [999999]
    ids = await user_service.admin_ids()
    assert admin_user.telegram_id in ids
    assert 999999 in ids


async def test_courier_ids_respects_shift(courier):
    assert courier.telegram_id in await user_service.courier_ids(only_on_shift=True)
    courier.is_on_shift = False
    await courier.asave()
    assert courier.telegram_id not in await user_service.courier_ids(only_on_shift=True)
    assert courier.telegram_id in await user_service.courier_ids(only_on_shift=False)


async def test_blocked_users_excluded_from_broadcast(registered_client, courier):
    registered_client.is_blocked = True
    await registered_client.asave()
    targets = await user_service.broadcast_targets()
    assert registered_client.telegram_id not in targets
    assert courier.telegram_id in targets


def test_shop_working_hours(shop):
    from unittest.mock import patch

    from django.utils import timezone

    from core.models import ShopSettings

    cfg = ShopSettings.load()
    cfg.open_hour, cfg.close_hour = 9, 23
    cfg.save()

    with patch.object(timezone, "localtime") as fake:
        fake.return_value.hour = 12
        assert cfg.is_working_now() is True
        fake.return_value.hour = 3
        assert cfg.is_working_now() is False

    cfg.open_hour, cfg.close_hour = 20, 4  # overnight shift
    with patch.object(timezone, "localtime") as fake:
        fake.return_value.hour = 2
        assert cfg.is_working_now() is True
        fake.return_value.hour = 10
        assert cfg.is_working_now() is False
