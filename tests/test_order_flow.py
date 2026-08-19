
import pytest
from aiogram.types import Contact, Location

from bot.callbacks import AdminCB, CartCB, CheckoutCB, CourierCB, OrderCB, ProductCB

pytestmark = pytest.mark.django_db(transaction=True)


async def fill_cart(talk, shop, qty=2):
    classic = shop["products"]["classic"]
    await talk.click(
        ProductCB(action="add", product_id=classic.pk, category_id=shop["burgers"].pk, qty=qty).pack()
    )


async def test_checkout_blocked_below_minimum(registered_client, client_talk, shop):
    cola = shop["products"]["cola"]
    await client_talk.click(
        ProductCB(action="add", product_id=cola.pk, category_id=shop["drinks"].pk, qty=1).pack()
    )
    session = await client_talk.click(CartCB(action="checkout").pack())
    assert session.contains("Minimal buyurtma summasi")

    from core.models import Order

    assert not await Order.objects.aexists()


async def test_checkout_with_location_creates_order(registered_client, admin_user, client_talk, shop):
    from core.models import CartItem, Order, OrderItem, OrderStatus

    await fill_cart(client_talk, shop, qty=2)

    session = await client_talk.click(CartCB(action="checkout").pack())
    assert session.contains("Buyurtma uchun telefon raqam")

    session = await client_talk.click(CheckoutCB(action="phone_ok").pack())
    assert session.contains("Manzilni yuboring")

    session = await client_talk.send_event(location=Location(latitude=41.3111, longitude=69.2797))
    assert session.contains("izoh qoldirasizmi")

    session = await client_talk.send("Domofon 12, 3-qavat")
    assert session.contains("To'lov turini tanlang")

    session = await client_talk.click(CheckoutCB(action="payment", value="cash").pack())
    assert session.contains("Buyurtmani tasdiqlang")
    assert session.contains("64 000 so'm")

    session = await client_talk.click(CheckoutCB(action="submit").pack())
    assert session.contains("qabul qilindi")

    order = await Order.objects.select_related("user").afirst()
    assert order is not None
    assert order.status == OrderStatus.NEW
    assert order.latitude == pytest.approx(41.3111)
    assert order.comment == "Domofon 12, 3-qavat"
    assert order.items_total == 64000
    assert order.delivery_fee == 15000
    assert order.total == 79000
    assert await OrderItem.objects.filter(order=order).acount() == 1
    assert not await CartItem.objects.aexists(), "Savat buyurtmadan keyin tozalanishi kerak"


async def test_checkout_with_text_address(registered_client, admin_user, client_talk, shop):
    from core.models import Order

    await fill_cart(client_talk, shop, qty=2)
    await client_talk.click(CartCB(action="checkout").pack())
    await client_talk.click(CheckoutCB(action="phone_ok").pack())
    await client_talk.send("Chilonzor 9-kvartal, 42-uy")
    await client_talk.send("⏭ O'tkazib yuborish")
    await client_talk.click(CheckoutCB(action="payment", value="card").pack())
    await client_talk.click(CheckoutCB(action="submit").pack())

    order = await Order.objects.afirst()
    assert order.address == "Chilonzor 9-kvartal, 42-uy"
    assert order.latitude is None
    assert order.comment == ""
    assert order.payment_method == "card"


async def test_new_phone_during_checkout(registered_client, admin_user, client_talk, shop):
    from core.models import Order

    await fill_cart(client_talk, shop, qty=2)
    await client_talk.click(CartCB(action="checkout").pack())
    session = await client_talk.click(CheckoutCB(action="phone_new").pack())
    assert session.contains("Telefon raqamingizni yuboring")

    session = await client_talk.send_event(
        contact=Contact(phone_number="998907778899", first_name="Alisher", user_id=client_talk.user.id)
    )
    assert session.contains("Manzilni yuboring")

    await client_talk.send("Yunusobod 5-kvartal")
    await client_talk.send("⏭ O'tkazib yuborish")
    await client_talk.click(CheckoutCB(action="payment", value="cash").pack())
    await client_talk.click(CheckoutCB(action="submit").pack())

    order = await Order.objects.afirst()
    assert order.phone == "+998907778899"


async def test_abort_checkout_keeps_cart(registered_client, client_talk, shop):
    from core.models import CartItem

    await fill_cart(client_talk, shop, qty=2)
    await client_talk.click(CartCB(action="checkout").pack())
    session = await client_talk.click(CheckoutCB(action="abort").pack())
    assert session.contains("bekor qilindi")
    assert await CartItem.objects.acount() == 1


async def test_admin_is_notified_about_new_order(registered_client, admin_user, client_talk, shop):
    await fill_cart(client_talk, shop, qty=2)
    await client_talk.click(CartCB(action="checkout").pack())
    await client_talk.click(CheckoutCB(action="phone_ok").pack())
    await client_talk.send_event(location=Location(latitude=41.31, longitude=69.27))
    await client_talk.send("⏭ O'tkazib yuborish")
    await client_talk.click(CheckoutCB(action="payment", value="cash").pack())
    session = await client_talk.click(CheckoutCB(action="submit").pack())

    sends = session.calls("SendMessage")
    to_admin = [m for m in sends if m.chat_id == admin_user.telegram_id]
    assert to_admin, "Admin yangi buyurtma haqida xabar olishi kerak"
    assert "YANGI BUYURTMA" in to_admin[0].text
    assert "Alisher Vohidov" in to_admin[0].text

    locations = [m for m in session.calls("SendLocation") if m.chat_id == admin_user.telegram_id]
    assert locations, "Admin lokatsiyani ham olishi kerak"


async def test_full_lifecycle(registered_client, admin_user, courier, client_talk, admin_talk, courier_talk, shop):
    """Mijoz buyurtma beradi -> admin tasdiqlaydi -> kuryer oladi -> yetkazadi -> mijoz qabul qiladi."""
    from core.models import Order, OrderStatus, OrderStatusLog

    await fill_cart(client_talk, shop, qty=2)
    await client_talk.click(CartCB(action="checkout").pack())
    await client_talk.click(CheckoutCB(action="phone_ok").pack())
    await client_talk.send_event(location=Location(latitude=41.31, longitude=69.27))
    await client_talk.send("⏭ O'tkazib yuborish")
    await client_talk.click(CheckoutCB(action="payment", value="cash").pack())
    await client_talk.click(CheckoutCB(action="submit").pack())

    order = await Order.objects.afirst()
    assert order.status == OrderStatus.NEW

    # --- admin confirms
    session = await admin_talk.click(AdminCB(action="confirm", order_id=order.pk).pack())
    await order.arefresh_from_db()
    assert order.status == OrderStatus.CONFIRMED
    assert order.confirmed_at is not None

    to_client = [m for m in session.calls("SendMessage") if m.chat_id == registered_client.telegram_id]
    assert to_client and "tasdiqlandi" in to_client[0].text
    to_courier = [m for m in session.calls("SendMessage") if m.chat_id == courier.telegram_id]
    assert to_courier, "Smenadagi kuryer xabar olishi kerak"

    # --- courier takes it
    session = await courier_talk.click(CourierCB(action="take", order_id=order.pk).pack())
    await order.arefresh_from_db()
    assert order.status == OrderStatus.DELIVERING
    assert order.courier_id == courier.pk
    assert order.delivering_at is not None
    notified = [m for m in session.calls("SendMessage") if m.chat_id == registered_client.telegram_id]
    assert notified and "yo'lga chiqdi" in notified[0].text

    # --- courier marks delivered
    session = await courier_talk.click(CourierCB(action="delivered", order_id=order.pk).pack())
    await order.arefresh_from_db()
    assert order.status == OrderStatus.AWAITING_CONFIRM

    prompt = [m for m in session.calls("SendMessage") if m.chat_id == registered_client.telegram_id]
    assert prompt and "tasdiqlang" in prompt[0].text
    keyboard = prompt[0].reply_markup.inline_keyboard
    assert any("Qabul qildim" in b.text for row in keyboard for b in row)

    # --- client confirms receipt
    session = await client_talk.click(OrderCB(action="received", order_id=order.pk).pack())
    await order.arefresh_from_db()
    assert order.status == OrderStatus.COMPLETED
    assert order.completed_at is not None
    assert session.contains("yakunlandi")

    statuses = [log.status async for log in OrderStatusLog.objects.filter(order=order).order_by("created_at")]
    assert statuses == [
        OrderStatus.NEW,
        OrderStatus.CONFIRMED,
        OrderStatus.DELIVERING,
        OrderStatus.AWAITING_CONFIRM,
        OrderStatus.COMPLETED,
    ]


async def test_two_couriers_cannot_take_same_order(registered_client, admin_user, courier, client_talk, admin_talk, courier_talk, talk, shop):
    from core.models import Order, OrderStatus, Role, TgUser

    second = await TgUser.objects.acreate(
        telegram_id=444444, full_name="Ikkinchi kuryer", phone="+998901010101",
        role=Role.COURIER, is_on_shift=True,
    )
    second_talk = talk(second.telegram_id, "Ikkinchi", "second")

    await fill_cart(client_talk, shop, qty=2)
    await client_talk.click(CartCB(action="checkout").pack())
    await client_talk.click(CheckoutCB(action="phone_ok").pack())
    await client_talk.send("Test manzil 12")
    await client_talk.send("⏭ O'tkazib yuborish")
    await client_talk.click(CheckoutCB(action="payment", value="cash").pack())
    await client_talk.click(CheckoutCB(action="submit").pack())

    order = await Order.objects.afirst()
    await admin_talk.click(AdminCB(action="confirm", order_id=order.pk).pack())

    await courier_talk.click(CourierCB(action="take", order_id=order.pk).pack())
    session = await second_talk.click(CourierCB(action="take", order_id=order.pk).pack())

    answers = session.calls("AnswerCallbackQuery")
    assert answers and "band" in answers[-1].text.lower() or "boshqa kuryerda" in answers[-1].text

    await order.arefresh_from_db()
    assert order.courier_id == courier.pk
    assert order.status == OrderStatus.DELIVERING


async def test_client_cannot_confirm_someone_elses_order(registered_client, admin_user, courier, client_talk, talk, shop):
    from core.models import Cart, Order, OrderStatus, TgUser

    stranger = await TgUser.objects.acreate(telegram_id=555555, full_name="Begona", phone="+998901234567")
    await Cart.objects.acreate(user=stranger)
    stranger_talk = talk(stranger.telegram_id, "Begona", "stranger")

    order = await Order.objects.acreate(
        user=registered_client, phone="+998901112233", status=OrderStatus.AWAITING_CONFIRM,
        items_total=64000, delivery_fee=15000, total=79000,
    )

    session = await stranger_talk.click(OrderCB(action="received", order_id=order.pk).pack())
    await order.arefresh_from_db()
    assert order.status == OrderStatus.AWAITING_CONFIRM
    answers = session.calls("AnswerCallbackQuery")
    assert answers and answers[-1].show_alert


async def test_client_can_cancel_only_early(registered_client, admin_user, client_talk, shop):
    from core.models import Order, OrderStatus

    order = await Order.objects.acreate(
        user=registered_client, phone="+998901112233", status=OrderStatus.NEW,
        items_total=64000, delivery_fee=15000, total=79000,
    )
    session = await client_talk.click(OrderCB(action="cancel", order_id=order.pk).pack())
    await order.arefresh_from_db()
    assert order.status == OrderStatus.CANCELED

    order2 = await Order.objects.acreate(
        user=registered_client, phone="+998901112233", status=OrderStatus.DELIVERING,
        items_total=64000, delivery_fee=15000, total=79000,
    )
    session = await client_talk.click(OrderCB(action="cancel", order_id=order2.pk).pack())
    await order2.arefresh_from_db()
    assert order2.status == OrderStatus.DELIVERING


async def test_location_step_rejects_button_labels(registered_client, admin_user, client_talk, shop):
    """Desktop Telegram tugma yorlig'ini matn qilib yuborsa — manzil deb qabul qilinmasin."""
    from core.models import Order

    await fill_cart(client_talk, shop, qty=2)
    await client_talk.click(CartCB(action="checkout").pack())
    await client_talk.click(CheckoutCB(action="phone_ok").pack())

    session = await client_talk.send("📍 Lokatsiya yuborish")
    assert session.contains("Kompyuterdagi Telegram lokatsiya yubora olmaydi")

    session = await client_talk.send("🍽 Menyu")
    assert session.contains("Buni manzil sifatida qabul qila olmayman")

    session = await client_talk.send("/orders")
    assert session.contains("Buni manzil sifatida qabul qila olmayman")

    # to'g'ri manzil — oqim davom etadi
    session = await client_talk.send("Chilonzor 9-kvartal, 42-uy")
    assert session.contains("izoh qoldirasizmi")

    await client_talk.send("⏭ O'tkazib yuborish")
    await client_talk.click(CheckoutCB(action="payment", value="cash").pack())
    await client_talk.click(CheckoutCB(action="submit").pack())

    order = await Order.objects.afirst()
    assert order.address == "Chilonzor 9-kvartal, 42-uy"


async def test_location_step_accepts_venue(registered_client, admin_user, client_talk, shop):
    from aiogram.types import Venue

    from core.models import Order

    await fill_cart(client_talk, shop, qty=2)
    await client_talk.click(CartCB(action="checkout").pack())
    await client_talk.click(CheckoutCB(action="phone_ok").pack())

    session = await client_talk.send_event(
        venue=Venue(
            location=Location(latitude=41.3111, longitude=69.2797),
            title="Do'kon",
            address="Amir Temur ko'chasi 12",
        )
    )
    assert session.contains("izoh qoldirasizmi")

    await client_talk.send("⏭ O'tkazib yuborish")
    await client_talk.click(CheckoutCB(action="payment", value="cash").pack())
    await client_talk.click(CheckoutCB(action="submit").pack())

    order = await Order.objects.afirst()
    assert order.latitude == pytest.approx(41.3111)
    assert order.address == "Amir Temur ko'chasi 12"


async def test_short_address_is_rejected(registered_client, client_talk, shop):
    await fill_cart(client_talk, shop, qty=2)
    await client_talk.click(CartCB(action="checkout").pack())
    await client_talk.click(CheckoutCB(action="phone_ok").pack())
    session = await client_talk.send("uy")
    assert session.contains("kamida 5 ta belgi")
