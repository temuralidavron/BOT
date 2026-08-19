import pytest

pytestmark = pytest.mark.django_db(transaction=True)


async def test_start_asks_for_name_when_new(shop, client_talk):
    session = await client_talk.send("/start")
    assert session.contains("xush kelibsiz")
    assert session.contains("Ismingizni kiriting")


async def test_registration_flow(shop, client_talk):
    await client_talk.send("/start")
    session = await client_talk.send("Alisher Vohidov")
    assert session.contains("Telefon raqamingizni yuboring")

    session = await client_talk.send("+998901112233")
    assert session.contains("Ro'yxatdan o'tdingiz")

    from core.models import TgUser
    user = await TgUser.objects.aget(telegram_id=client_talk.user.id)
    assert user.phone == "+998901112233"
    assert user.full_name == "Alisher Vohidov"


async def test_invalid_phone_is_rejected(shop, client_talk):
    await client_talk.send("/start")
    await client_talk.send("Alisher Vohidov")
    session = await client_talk.send("12345")
    assert session.contains("Raqam noto'g'ri")
