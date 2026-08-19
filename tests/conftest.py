from decimal import Decimal

import pytest
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import User

from tests.mocked import Conversation, MockedSession

CLIENT_ID = 111111
COURIER_ID = 222222
ADMIN_ID = 333333


@pytest.fixture
def session():
    return MockedSession()


@pytest.fixture
def bot(session):
    from bot.loader import build_bot

    return build_bot(token="42:TEST", session=session)


@pytest.fixture(scope="session")
def dp():
    """Routers are module-level singletons, so one Dispatcher is built per session."""
    from bot.loader import build_dispatcher

    return build_dispatcher(MemoryStorage(), throttle_rate=0)


@pytest.fixture(autouse=True)
def _reset_fsm(dp):
    """Wipe FSM state between tests so each scenario starts clean."""
    dp.storage.storage.clear()
    yield
    dp.storage.storage.clear()


@pytest.fixture
def talk(dp, bot, session):
    def factory(user_id: int = CLIENT_ID, first_name: str = "Alisher", username: str = "alisher"):
        return Conversation(
            dp,
            bot,
            session,
            User(id=user_id, is_bot=False, first_name=first_name, last_name="Vohidov", username=username),
        )

    return factory


@pytest.fixture
def client_talk(talk):
    return talk(CLIENT_ID, "Alisher", "alisher")


@pytest.fixture
def courier_talk(talk):
    return talk(COURIER_ID, "Bekzod", "bekzod")


@pytest.fixture
def admin_talk(talk):
    return talk(ADMIN_ID, "Admin", "admin")


@pytest.fixture
def shop(transactional_db):
    from core.models import Category, Product, ShopSettings

    cfg = ShopSettings.load()
    cfg.is_open = True
    cfg.open_hour = 0
    cfg.close_hour = 24
    cfg.delivery_fee = Decimal("15000")
    cfg.min_order_amount = Decimal("30000")
    cfg.free_delivery_from = Decimal("150000")
    cfg.save()

    burgers = Category.objects.create(name="Burgerlar", emoji="🍔", position=1)
    drinks = Category.objects.create(name="Ichimliklar", emoji="🥤", position=2)
    products = {
        "classic": Product.objects.create(category=burgers, name="Klassik burger", description="Mol go'shti", price=Decimal("32000")),
        "cheese": Product.objects.create(category=burgers, name="Chizburger", description="Pishloqli", price=Decimal("38000")),
        "cola": Product.objects.create(category=drinks, name="Coca-Cola", description="0.5L", price=Decimal("12000")),
    }
    return {"settings": cfg, "burgers": burgers, "drinks": drinks, "products": products}


@pytest.fixture
def registered_client(shop):
    from core.models import Cart, TgUser

    user = TgUser.objects.create(
        telegram_id=CLIENT_ID, full_name="Alisher Vohidov", username="alisher", phone="+998901112233"
    )
    Cart.objects.create(user=user)
    return user


@pytest.fixture
def courier(shop):
    from core.models import Cart, Role, TgUser

    user = TgUser.objects.create(
        telegram_id=COURIER_ID, full_name="Bekzod Kuryer", phone="+998903334455",
        role=Role.COURIER, is_on_shift=True,
    )
    Cart.objects.create(user=user)
    return user


@pytest.fixture
def admin_user(shop):
    from core.models import Cart, Role, TgUser

    user = TgUser.objects.create(
        telegram_id=ADMIN_ID, full_name="Admin Adminov", phone="+998905556677", role=Role.ADMIN
    )
    Cart.objects.create(user=user)
    return user
