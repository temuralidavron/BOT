from aiogram.filters.callback_data import CallbackData


class MenuCB(CallbackData, prefix="menu"):
    action: str


class CategoryCB(CallbackData, prefix="cat"):
    action: str
    category_id: int = 0
    page: int = 0


class ProductCB(CallbackData, prefix="prod"):
    action: str
    product_id: int = 0
    category_id: int = 0
    qty: int = 1
    page: int = 0


class CartCB(CallbackData, prefix="cart"):
    action: str
    item_id: int = 0


class CheckoutCB(CallbackData, prefix="chk"):
    action: str
    value: str = ""


class OrderCB(CallbackData, prefix="ord"):
    action: str
    order_id: int = 0


class AdminCB(CallbackData, prefix="adm"):
    action: str
    order_id: int = 0
    value: str = ""
    page: int = 0


class CourierCB(CallbackData, prefix="crr"):
    action: str
    order_id: int = 0
