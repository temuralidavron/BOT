import pytest

from bot.callbacks import AdminCB, CourierCB

pytestmark = pytest.mark.django_db(transaction=True)


async def test_client_cannot_open_admin_panel(registered_client, client_talk, shop):
    session = await client_talk.send("⚙️ Admin panel")
    assert not session.contains("Admin panel\nBo'limni tanlang")


async def test_client_cannot_confirm_order_via_callback(registered_client, admin_user, client_talk, shop):
    from core.models import Order, OrderStatus

    order = await Order.objects.acreate(
        user=registered_client, phone="+998901112233", status=OrderStatus.NEW,
        items_total=64000, delivery_fee=15000, total=79000,
    )
    await client_talk.click(AdminCB(action="confirm", order_id=order.pk).pack())
    await order.arefresh_from_db()
    assert order.status == OrderStatus.NEW, "Mijoz admin callback'ini ishlata olmasligi kerak"


async def test_client_cannot_take_order_as_courier(registered_client, admin_user, client_talk, shop):
    from core.models import Order, OrderStatus

    order = await Order.objects.acreate(
        user=registered_client, phone="+998901112233", status=OrderStatus.CONFIRMED,
        items_total=64000, delivery_fee=15000, total=79000,
    )
    await client_talk.click(CourierCB(action="take", order_id=order.pk).pack())
    await order.arefresh_from_db()
    assert order.courier_id is None


async def test_blocked_user_is_stopped(registered_client, client_talk, shop):
    registered_client.is_blocked = True
    await registered_client.asave()

    session = await client_talk.send("🍽 Menyu")
    assert session.contains("Siz bloklangansiz")


async def test_admin_panel_opens(admin_user, admin_talk, shop):
    session = await admin_talk.send("⚙️ Admin panel")
    assert session.contains("Admin panel")
    labels = [text for text, _ in admin_talk.buttons()]
    assert any("Statistika" in label for label in labels)
    assert any("Reklama" in label for label in labels)


async def test_admin_stats(admin_user, registered_client, admin_talk, shop):
    from core.models import Order, OrderItem, OrderStatus
    from django.utils import timezone

    order = await Order.objects.acreate(
        user=registered_client, phone="+998901112233", status=OrderStatus.COMPLETED,
        items_total=64000, delivery_fee=15000, total=79000, completed_at=timezone.now(),
    )
    await OrderItem.objects.acreate(
        order=order, product=shop["products"]["classic"], product_name="Klassik burger",
        unit_price=32000, quantity=2,
    )

    session = await admin_talk.click(AdminCB(action="stats").pack())
    assert session.contains("Statistika")
    assert session.contains("79 000 so'm")
    assert session.contains("Klassik burger — 2 ta")


async def test_admin_cancel_with_reason_notifies_client(admin_user, registered_client, admin_talk, shop):
    from core.models import Order, OrderStatus

    order = await Order.objects.acreate(
        user=registered_client, phone="+998901112233", status=OrderStatus.NEW,
        items_total=64000, delivery_fee=15000, total=79000,
    )
    session = await admin_talk.click(AdminCB(action="cancel", order_id=order.pk).pack())
    assert session.contains("sababini yozing")

    session = await admin_talk.send("Mahsulot tugadi")
    await order.arefresh_from_db()
    assert order.status == OrderStatus.CANCELED
    assert order.cancel_reason == "Mahsulot tugadi"

    to_client = [m for m in session.calls("SendMessage") if m.chat_id == registered_client.telegram_id]
    assert to_client and "Mahsulot tugadi" in to_client[0].text


async def test_admin_toggles_shop(admin_user, admin_talk, shop):
    from core.models import ShopSettings

    await admin_talk.click(AdminCB(action="toggle_shop").pack())
    cfg = await ShopSettings.objects.aget(pk=1)
    assert cfg.is_open is False

    await admin_talk.click(AdminCB(action="toggle_shop").pack())
    cfg = await ShopSettings.objects.aget(pk=1)
    assert cfg.is_open is True


async def test_admin_broadcast(admin_user, registered_client, courier, admin_talk, shop):
    from core.models import BroadcastLog

    session = await admin_talk.click(AdminCB(action="broadcast").pack())
    assert session.contains("Matnni yuboring")

    session = await admin_talk.send("Bugun 20% chegirma!")
    assert session.contains("Bugun 20% chegirma!")

    session = await admin_talk.click(AdminCB(action="broadcast_send").pack())
    recipients = {m.chat_id for m in session.calls("SendMessage") if m.text == "Bugun 20% chegirma!"}
    assert registered_client.telegram_id in recipients
    assert courier.telegram_id in recipients
    assert admin_user.telegram_id in recipients

    log = await BroadcastLog.objects.afirst()
    assert log.sent == 3
    assert log.failed == 0


async def test_courier_shift_toggle_and_free_list(courier, registered_client, courier_talk, shop):
    from core.models import Order, OrderStatus, TgUser

    session = await courier_talk.send("🔴 Smenani tugatish")
    assert session.contains("Smena tugadi")
    assert not (await TgUser.objects.aget(pk=courier.pk)).is_on_shift

    session = await courier_talk.send("🟢 Smenani boshlash")
    assert session.contains("Smena boshlandi")

    session = await courier_talk.send("📋 Bo'sh buyurtmalar")
    assert session.contains("Hozircha bo'sh buyurtma yo'q")

    await Order.objects.acreate(
        user=registered_client, phone="+998901112233", status=OrderStatus.CONFIRMED,
        address="Chilonzor 5", items_total=64000, delivery_fee=15000, total=79000,
    )
    session = await courier_talk.send("📋 Bo'sh buyurtmalar")
    assert session.contains("Bo'sh buyurtmalar")
    assert any("79 000" in text for text, _ in courier_talk.buttons())


async def test_courier_stats(courier, registered_client, courier_talk, shop):
    from django.utils import timezone

    from core.models import Order, OrderStatus

    await Order.objects.acreate(
        user=registered_client, courier=courier, phone="+998901112233",
        status=OrderStatus.COMPLETED, completed_at=timezone.now(),
        items_total=64000, delivery_fee=15000, total=79000,
    )
    session = await courier_talk.send("📊 Statistikam")
    assert session.contains("Kuryer statistikasi")
    assert session.contains("Bugun yetkazilgan: <b>1</b>")
