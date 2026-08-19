import pytest

from bot.callbacks import CartCB, CategoryCB, MenuCB, ProductCB

pytestmark = pytest.mark.django_db(transaction=True)


async def test_menu_lists_only_categories_with_products(registered_client, client_talk, shop):
    from core.models import Category

    await Category.objects.acreate(name="Bo'sh kategoriya", emoji="📭", position=9)

    session = await client_talk.send("🍽 Menyu")
    labels = [text for text, _ in client_talk.buttons()]
    assert any("Burgerlar" in label for label in labels)
    assert any("Ichimliklar" in label for label in labels)
    assert not any("Bo'sh kategoriya" in label for label in labels)


async def test_closed_shop_blocks_menu(registered_client, client_talk, shop):
    cfg = shop["settings"]
    cfg.is_open = False
    await cfg.asave()

    session = await client_talk.send("🍽 Menyu")
    assert session.contains("Hozircha yopiqmiz")


async def test_open_category_shows_products(registered_client, client_talk, shop):
    session = await client_talk.click(CategoryCB(action="open", category_id=shop["burgers"].pk).pack())
    labels = [text for text, _ in client_talk.buttons()]
    assert any("Klassik burger" in label for label in labels)
    assert any("Chizburger" in label for label in labels)


async def test_product_card_shows_price_and_cart_count(registered_client, client_talk, shop):
    product = shop["products"]["classic"]
    session = await client_talk.click(
        ProductCB(action="open", product_id=product.pk, category_id=shop["burgers"].pk).pack()
    )
    assert session.contains("Klassik burger")
    assert session.contains("32 000 so'm")
    assert session.contains("Savatda: <b>0 ta</b>")


async def test_add_to_cart_and_totals(registered_client, client_talk, shop):
    classic = shop["products"]["classic"]
    cola = shop["products"]["cola"]

    await client_talk.click(
        ProductCB(action="add", product_id=classic.pk, category_id=shop["burgers"].pk, qty=2).pack()
    )
    await client_talk.click(
        ProductCB(action="add", product_id=cola.pk, category_id=shop["drinks"].pk, qty=1).pack()
    )

    session = await client_talk.send("🧺 Savat")
    # 2 x 32000 + 1 x 12000 = 76000, delivery 15000 -> 91000
    assert session.contains("76 000 so'm")
    assert session.contains("15 000 so'm")
    assert session.contains("91 000 so'm")


async def test_free_delivery_over_threshold(registered_client, client_talk, shop):
    classic = shop["products"]["classic"]
    await client_talk.click(
        ProductCB(action="add", product_id=classic.pk, category_id=shop["burgers"].pk, qty=5).pack()
    )
    session = await client_talk.send("🧺 Savat")
    # 5 x 32000 = 160000 >= 150000 -> free delivery
    assert session.contains("Yetkazish bepul")
    assert session.contains("160 000 so'm")


async def test_cart_quantity_buttons(registered_client, client_talk, shop):
    from core.models import CartItem

    classic = shop["products"]["classic"]
    await client_talk.click(
        ProductCB(action="add", product_id=classic.pk, category_id=shop["burgers"].pk, qty=1).pack()
    )
    await client_talk.send("🧺 Savat")
    item_id = await CartItem.objects.values_list("id", flat=True).afirst()

    await client_talk.click(CartCB(action="inc", item_id=item_id).pack())
    assert await CartItem.objects.aget(pk=item_id) and (await CartItem.objects.aget(pk=item_id)).quantity == 2

    await client_talk.click(CartCB(action="dec", item_id=item_id).pack())
    assert (await CartItem.objects.aget(pk=item_id)).quantity == 1

    await client_talk.click(CartCB(action="dec", item_id=item_id).pack())
    assert not await CartItem.objects.filter(pk=item_id).aexists()


async def test_clear_cart(registered_client, client_talk, shop):
    from core.models import CartItem

    classic = shop["products"]["classic"]
    await client_talk.click(
        ProductCB(action="add", product_id=classic.pk, category_id=shop["burgers"].pk, qty=3).pack()
    )
    session = await client_talk.click(CartCB(action="clear").pack())
    assert session.contains("Savatingiz bo'sh")
    assert not await CartItem.objects.aexists()


async def test_stale_product_callback_is_handled(registered_client, client_talk, shop):
    session = await client_talk.click(
        ProductCB(action="open", product_id=99999, category_id=shop["burgers"].pk).pack()
    )
    answers = session.calls("AnswerCallbackQuery")
    assert answers and "eskirgan" in answers[-1].text
