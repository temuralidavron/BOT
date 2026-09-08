# 12-dars — Testlash

| | |
|---|---|
| **Davomiyligi** | 90 daqiqa |
| **Oldindan kerak** | 11-dars tugagan bo'lsin |
| **Tayyor kod** | `darslar/12-dars/` — `pytest -q` → 28 passed |
| **Oldingi darsdan farqi** | Bot ishlayotganini **qo'lda emas, avtomatik** tekshiramiz |

## Maqsad

Telegramga ulanmasdan turib, butun buyurtma siklini bir soniyada tekshirish.

## Vazifalar — dars oxirida o'quvchi buni qila oladi

- [ ] `BaseSession` ni almashtirib, soxta transport yozadi
- [ ] `Dispatcher.feed_update` orqali real update yuboradi
- [ ] `pytest-django` ni sozlaydi va fixture yozadi
- [ ] Async testda Django ORM'ni to'g'ri ishlatadi
- [ ] Arxitektura qoidalarini test bilan qulflaydi

## Yangi tushunchalar

`pytest` · fixture · `conftest.py` · `BaseSession` · mock · `feed_update` ·
`pytest-asyncio` · `django_db(transaction=True)` · async ORM (`aget`, `acreate`) ·
`scope="session"` · `autouse`

## Yaratiladigan fayllar

```
mening_botim/
├── pytest.ini
└── tests/
    ├── __init__.py
    ├── mocked.py             ← soxta transport + Conversation
    ├── conftest.py           ← fixture'lar
    ├── test_savat.py         ← 7 ta test
    ├── test_buyurtma.py      ← 7 ta test
    ├── test_rollar.py        ← 8 ta test
    └── test_arxitektura.py   ← 6 ta test
```

---

## 1-qism. Muammoni sanab bering (10 daqiqa)

Doskaga yozing:

```
3 rol × 6 holat × 15 ekran
```

**So'rang:**

> "Har bir o'zgarishdan keyin bularning hammasini qo'lda tekshirsangiz,
> qancha vaqt ketadi?"

Javob: 20–30 daqiqa. Va baribir biror narsa qolib ketadi.

> "9-darsda `bosh_menyu()` funksiyasiga yangi argument qo'shdik. Uni chaqiradigan
> to'rtta joy bor edi. Bittasini unutsak — bot faqat o'sha yo'lda yiqiladi va
> siz buni foydalanuvchidan eshitasiz."

```bash
pip install pytest pytest-asyncio pytest-django
```

---

## 2-qism. Soxta transport (25 daqiqa)

### G'oya

```
Haqiqiy bot:   Handler → Bot → aiohttp → Telegram
Testdagi bot:  Handler → Bot → MockedSession → (yozib oladi)
                                     ↑
                             faqat SHU almashtiriladi
```

`tests/mocked.py`:

```python
class MockedSession(BaseSession):
    def __init__(self):
        super().__init__()
        self.requests: list[TelegramMethod] = []

    async def make_request(self, bot, method, timeout=None):
        self.requests.append(method)        # ← chaqiruvni yozib olamiz
        name = type(method).__name__
        if name == "GetMe":
            return TEST_BOT
        if name.startswith(("Send", "Edit", "Copy")):
            return Message(...)             # ← soxta javob
        return True

    @property
    def texts(self) -> list[str]:
        out = []
        for req in self.requests:
            for field in ("text", "caption"):
                value = getattr(req, field, None)
                if isinstance(value, str):
                    out.append(value)
        return out

    def contains(self, needle: str) -> bool:
        return any(needle in t for t in self.texts)
```

**Nima uchun bu kuchli — ta'kidlang:**

> "Test **haqiqiy Dispatcher** orqali o'tadi: middleware'lar, filtrlar, FSM,
> router tartibi — hammasi real. Faqat tarmoq soxta. Ya'ni test 'kod
> ishlayaptimi' emas, **'bot ishlayaptimi'** ni tekshiradi."

### Foydalanuvchi taqlidi

```python
class Conversation:
    async def send(self, text=None, **extra):
        self.session.clear()
        n = self._next()
        message = Message(message_id=n, date=..., chat=self.chat,
                          from_user=self.user, text=text, **extra)
        await self.dp.feed_update(self.bot, Update(update_id=n, message=message))
        return self.session

    async def click(self, data: str):
        call = CallbackQuery(id=f"cb{n}", from_user=self.user,
                             chat_instance="test", data=data, message=source)
        await self.dp.feed_update(self.bot, Update(update_id=n, callback_query=call))
        return self.session

    def find(self, needle: str) -> str | None:
        """Oxirgi klaviaturadan tugmani MATNI bo'yicha topadi."""
        return next((d for t, d in self.buttons() if needle in t), None)
```

> "`find` juda qulay. Test callback satrini bilishi shart emas — xuddi odam
> kabi 'Savatga qo'shish yozuvli tugmani bos' deydi."

---

## 3-qism. Fixture'lar (15 daqiqa)

`pytest.ini`:

```ini
[pytest]
DJANGO_SETTINGS_MODULE = config.settings
python_files = test_*.py
asyncio_mode = auto
testpaths = tests
```

`tests/conftest.py`:

```python
@pytest.fixture(scope="session")
def dp():
    """Router'lar modul singleton — sessiyaga BITTA Dispatcher."""
    from shop.management.commands.runbot import dispatcher_yasash
    return dispatcher_yasash(throttle_rate=0)


@pytest.fixture(autouse=True)
def _fsm_tozalash(dp):
    dp.storage.storage.clear()
    yield
    dp.storage.storage.clear()


@pytest.fixture
def katalog(transactional_db):
    burgerlar = Category.objects.create(nom="Burgerlar", emoji="🍔", tartib=1)
    return {
        "burgerlar": burgerlar,
        "klassik": Product.objects.create(kategoriya=burgerlar, nom="Klassik burger",
                                          narx=Decimal("32000")),
        ...
    }
```

> "9-darsda `dispatcher_yasash` funksiyasini alohida ajratgan edik — aynan shu
> uchun. Endi test ham, `runbot` ham bir xil dispatcher'ni ishlatadi."

---

## 4-qism. TO'RTTA TUZOQ (20 daqiqa)

> Bularning har biri amaliyotda yarim kun oladi. Oldindan ayting.

### 1. `scope="session"` nima uchun

Oddiy fixture yozsangiz:

```
RuntimeError: Router is already attached to <Dispatcher>
```

> "Router'lar — modul darajasidagi **singleton**. `handlers/admin.py` da
> `router = Router(name='admin')` fayl yuklanganda **bir marta** yaratiladi.
> Uni ikkinchi Dispatcher'ga ulab bo'lmaydi."

Yechim: sessiyaga bitta Dispatcher + FSM'ni har testdan oldin tozalash.

### 2. `throttle_rate=0`

Testlar update'larni bir zumda yuboradi. Throttling ularni **tashlab yuboradi**
va testlar sababsiz yiqiladi.

> "Belgisi: log'da `Duration 0 ms` yozadi, lekin hech qanday javob yo'q."

### 3. `transaction=True`

```python
pytestmark = pytest.mark.django_db(transaction=True)
```

> "`sync_to_async` ORM'ni **boshqa oqimda** (thread) ishlatadi. Oddiy
> `django_db` esa tranzaksiya ichida ishlaydi va boshqa oqim uni ko'rmaydi.
> `transaction=True` — ma'lumot haqiqatan yoziladi."

### 4. Async testda ORM

```python
# ❌ SynchronousOnlyOperation
order = Order.objects.first()

# ✅
order = await Order.objects.afirst()
```

Django'ning async metodlari: `aget`, `acreate`, `afirst`, `acount`, `aexists`,
`asave`, `arefresh_from_db`.

---

## 5-qism. Testlarni yozamiz (15 daqiqa)

### Savat matematikasi

```python
async def test_savat_matematikasi(mijoz, talk, katalog):
    t = talk(MIJOZ_ID)
    await t.click(ProductCB(action="add", product_id=katalog["klassik"].pk, qty=2).pack())
    await t.click(ProductCB(action="add", product_id=katalog["cola"].pk, qty=1).pack())

    session = await t.send("🧺 Savat")
    # 2 x 32000 + 1 x 12000 = 76000
    assert session.contains("76 000 so'm")
```

### Narx muzlatiladi

```python
async def test_narx_muzlatiladi(mijoz, admin, talk, katalog):
    await buyurtma_ber(talk(MIJOZ_ID), katalog)

    katalog["klassik"].narx = 99000
    await katalog["klassik"].asave()

    order = await Order.objects.afirst()
    element = await OrderItem.objects.afirst()
    assert order.jami == 64000
    assert element.narx == 32000
```

### To'liq sikl — bitta testda

```python
async def test_toliq_sikl(mijoz, admin, kuryer, talk, katalog):
    m, a, k = talk(MIJOZ_ID), talk(ADMIN_ID), talk(KURYER_ID)

    await buyurtma_ber(m, katalog)
    order = await Order.objects.afirst()
    assert order.holat == OrderStatus.YANGI

    session = await a.click(AdminCB(action="tasdiq", order_id=order.pk).pack())
    await order.arefresh_from_db()
    assert order.holat == OrderStatus.TASDIQLANDI
    assert [x for x in session.calls("SendMessage") if x.chat_id == KURYER_ID]

    await k.click(CourierCB(action="olaman", order_id=order.pk).pack())
    await order.arefresh_from_db()
    assert order.holat == OrderStatus.YOLDA

    await k.click(CourierCB(action="yetkazdim", order_id=order.pk).pack())
    await order.arefresh_from_db()
    assert order.holat == OrderStatus.KUTILMOQDA, "Kuryer emas, MIJOZ yakunlaydi"

    await m.click(OrderCB(action="qabul", order_id=order.pk).pack())
    await order.arefresh_from_db()
    assert order.holat == OrderStatus.YAKUNLANDI

    zanjir = [log.holat async for log in OrderStatusLog.objects.order_by("vaqt")]
    assert zanjir == ["tasdiqlandi", "yolda", "kutilmoqda", "yakunlandi"]
```

### Poyga holati

```python
async def test_ikki_kuryer_bitta_buyurtmani_ololmaydi(...):
    await talk(KURYER_ID).click(CourierCB(action="olaman", order_id=order.pk).pack())
    session = await talk(100004).click(CourierCB(action="olaman", order_id=order.pk).pack())

    await order.arefresh_from_db()
    assert order.kuryer_id == kuryer.pk
    assert any("band" in a.text.lower() for a in session.calls("AnswerCallbackQuery") if a.text)
```

```bash
pytest -q
```

```
28 passed in 0.59s
```

> "Qo'lda 30 daqiqa ketadigan ish — yarim soniyada."

---

## 6-qism. Arxitektura testlari (5 daqiqa)

> "Qoidalar hujjatda emas, **testda** yashashi kerak."

```python
def test_servis_telegramni_bilmaydi():
    assert not buzganlar(["services.py"], r"\bimport aiogram|from aiogram\b")


def test_handlerlarda_orm_yoq():
    assert not buzganlar(HANDLERLAR, r"\.objects\.|sync_to_async")


def test_middleware_update_ni_ochadi():
    matn = (ROOT / "middlewares.py").read_text()
    assert "event.event if isinstance(event, Update)" in matn


def test_router_tartibi(dp):
    tartib = [r.name for r in dp.sub_routers]
    assert tartib[0] == "checkout", "FSM + /bekor eng birinchi"
    birinchi_umumiy = tartib.index("common")
    assert tartib.index("admin") < birinchi_umumiy
    assert tartib[-1] == "common", "fallback eng oxirida"
```

> "Oxirgi test router tartibini qulflaydi — 4-darsda buzilgan narsa endi
> **bir soniyada** aniqlanadi."

**Kichik tafsilot:** `buzganlar()` funksiyasi izoh qatorlarini o'tkazib
yuboradi — aks holda kodda yozilgan `# .objects. yo'q` izohining o'zi
testni yiqitadi.

---

## Dars natijasi

| Nima | Natija |
|---|---|
| `pytest -q` | 28 passed in ~0.6 s |
| Router tartibi buzilsa | Test darhol qizil |
| Handler'ga ORM yozilsa | Test darhol qizil |
| To'liq sikl | Bitta test bilan qoplangan |
| Poyga holati | Test bilan qulflangan |

Tayyor kod: `darslar/12-dars/`

---

## Uy vazifasi

1. Test yozing: bloklangan foydalanuvchi buyurtma bera olmasin
2. Test yozing: minimal summa tekshiruvi (agar 8-darsdagi vazifani bajargan bo'lsangiz)
3. `pytest --cov` o'rnatib, qamrovni o'lchang
4. Ataylab bitta handler'ni buzing va qaysi test qizil bo'lishini ko'ring

---

## Tez-tez chiqadigan xatolar

| Xato | Sabab | Yechim |
|---|---|---|
| `Router is already attached` | Har testga yangi Dispatcher | `scope="session"` |
| Testlar "jim" | Throttling bloklayapti | `throttle_rate=0` |
| Handler ma'lumotni ko'rmayapti | Tranzaksiya boshqa oqimda | `django_db(transaction=True)` |
| `SynchronousOnlyOperation` | Async testda sinxron ORM | `aget`, `acreate`, `asave` |
| FSM oldingi testdan qolgan | Storage tozalanmagan | `autouse` fixture bilan tozalang |
| Arxitektura testi izohni ushladi | Izohlar filtrlanmagan | `startswith("#")` bilan o'tkazib yuboring |
