from aiogram import Dispatcher

from bot.handlers import errors
from bot.handlers.admin import panel as admin_panel
from bot.handlers.client import cart as client_cart
from bot.handlers.client import catalog as client_catalog
from bot.handlers.client import checkout as client_checkout
from bot.handlers.client import menu as client_menu
from bot.handlers.client import orders as client_orders
from bot.handlers.client import profile as client_profile
from bot.handlers.courier import panel as courier_panel
from bot.handlers import common


def register_routers(dp: Dispatcher) -> None:
    """Order matters: errors first, then narrow (role-gated) before broad."""
    dp.include_router(errors.router)
    dp.include_router(common.router)
    dp.include_router(admin_panel.router)
    dp.include_router(courier_panel.router)
    dp.include_router(client_checkout.router)
    dp.include_router(client_cart.router)
    dp.include_router(client_catalog.router)
    dp.include_router(client_orders.router)
    dp.include_router(client_profile.router)
    dp.include_router(client_menu.router)
