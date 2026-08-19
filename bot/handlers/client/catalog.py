import logging

from aiogram import F, Router
from aiogram.types import CallbackQuery, FSInputFile, InputMediaPhoto
from django.conf import settings

from bot import texts
from bot.callbacks import CategoryCB, ProductCB
from bot.keyboards import inline as ikb
from bot.services import cart as cart_service
from bot.services import catalog as catalog_service
from bot.utils.format import money
from bot.utils.ui import edit
from core.models import TgUser

logger = logging.getLogger(__name__)
router = Router(name="client-catalog")

MAX_QTY = 20


@router.callback_query(CategoryCB.filter(F.action == "open"))
async def open_category(call: CallbackQuery, callback_data: CategoryCB) -> None:
    category = await catalog_service.get_category(callback_data.category_id)
    if not category:
        await call.answer(texts.OLD_MESSAGE, show_alert=True)
        return
    items = await catalog_service.products_of(category.pk)
    if not items:
        await call.answer(texts.CATEGORY_EMPTY, show_alert=True)
        return

    text = texts.CATEGORY_HEADER.format(emoji=category.emoji, name=category.name)
    markup = ikb.products(items, category.pk, callback_data.page)
    if call.message and call.message.photo:
        await _replace_with_text(call, text, markup)
    else:
        await edit(call, text, markup)
    await call.answer()


async def _replace_with_text(call: CallbackQuery, text: str, markup) -> None:
    try:
        await call.message.delete()
    except Exception:  # noqa: BLE001
        logger.debug("Could not delete photo message %s", call.message.message_id)
    await call.message.answer(text, reply_markup=markup)


async def _render_product(call: CallbackQuery, product, category_id: int, qty: int, page: int, user: TgUser) -> None:
    in_cart = await cart_service.quantity_of(user.telegram_id, product.pk)
    text = texts.PRODUCT_CARD.format(
        name=product.name,
        description=product.description or "—",
        price=money(product.price),
        in_cart=in_cart,
    )
    markup = ikb.product_card(product.pk, category_id, qty, page)

    photo = product.photo_file_id or None
    if not photo and product.photo and product.photo.name:
        path = settings.MEDIA_ROOT / product.photo.name
        if path.exists():
            photo = FSInputFile(path)

    if photo is None:
        if call.message and call.message.photo:
            await _replace_with_text(call, text, markup)
        else:
            await edit(call, text, markup)
        return

    if call.message and call.message.photo:
        try:
            await call.message.edit_media(InputMediaPhoto(media=photo, caption=text), reply_markup=markup)
            return
        except Exception:  # noqa: BLE001
            logger.debug("edit_media failed, resending")
    try:
        await call.message.delete()
    except Exception:  # noqa: BLE001
        pass
    sent = await call.message.answer_photo(photo, caption=text, reply_markup=markup)
    if sent.photo and not product.photo_file_id:
        await catalog_service.save_photo_file_id(product.pk, sent.photo[-1].file_id)


@router.callback_query(ProductCB.filter(F.action == "open"))
async def open_product(call: CallbackQuery, callback_data: ProductCB, user: TgUser) -> None:
    product = await catalog_service.get_product(callback_data.product_id)
    if not product:
        await call.answer(texts.OLD_MESSAGE, show_alert=True)
        return
    await _render_product(call, product, callback_data.category_id, 1, callback_data.page, user)
    await call.answer()


@router.callback_query(ProductCB.filter(F.action.in_({"inc", "dec"})))
async def change_qty(call: CallbackQuery, callback_data: ProductCB, user: TgUser) -> None:
    step = 1 if callback_data.action == "inc" else -1
    qty = max(1, min(MAX_QTY, callback_data.qty + step))
    if qty == callback_data.qty:
        await call.answer(texts.QTY_LIMIT.format(max=MAX_QTY))
        return
    markup = ikb.product_card(callback_data.product_id, callback_data.category_id, qty, callback_data.page)
    try:
        await call.message.edit_reply_markup(reply_markup=markup)
    except Exception:  # noqa: BLE001
        pass
    await call.answer()


@router.callback_query(ProductCB.filter(F.action == "add"))
async def add_to_cart(call: CallbackQuery, callback_data: ProductCB, user: TgUser) -> None:
    product = await catalog_service.get_product(callback_data.product_id)
    if not product:
        await call.answer(texts.OLD_MESSAGE, show_alert=True)
        return
    new_qty = await cart_service.add(user.telegram_id, product.pk, callback_data.qty)
    if not new_qty:
        await call.answer(texts.SOMETHING_WRONG, show_alert=True)
        return
    await call.answer(texts.PRODUCT_ADDED_TOAST.format(name=product.name, qty=new_qty))
    await _render_product(call, product, callback_data.category_id, callback_data.qty, callback_data.page, user)
