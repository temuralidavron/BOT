# 4-dars — Struktura, CallbackData va savat

| | |
|---|---|
| **Davomiyligi** | 90 daqiqa |
| **Oldindan kerak** | 3-dars tugagan bo'lsin |
| **Tayyor kod** | `darslar/4-dars/` |
| **Oldingi darsdan farqi** | Bitta fayl → 7 ta fayl. Callback satr → tipli obyekt. Ishlaydigan savat |

## Maqsad

Kod o'sib ketdi — uni tartibga solamiz. Va nihoyat **ishlaydigan savat** yozamiz.

## Vazifalar — dars oxirida o'quvchi buni qila oladi

- [ ] Loyihani mantiqiy fayllarga bo'ladi va nima uchun shunday qilinganini aytadi
- [ ] `Router` yasaydi va `Dispatcher` ga to'g'ri tartibda ulaydi
- [ ] `CallbackData` factory yozadi va `.pack()` bilan ishlatadi
- [ ] Savatga qo'shish, sonini o'zgartirish, o'chirish funksiyalarini yozadi
- [ ] Router tartibi buzilganda nima bo'lishini **ko'rsatib** bera oladi

## Yangi tushunchalar

`Router` · `include_router` · `CallbackData` factory · `.pack()` · `callback_data` argumenti ·
`kb.attach()` · qatlamga bo'lish · fallback tartibi

## Yaratiladigan fayllar

```
mening_botim/
├── main.py              ← faqat yig'ish va ishga tushirish
├── data.py              ← mahsulotlar (o'zgarmaydi)
├── storage.py           ← YANGI: savat (xotirada)
├── callbacks.py         ← YANGI: CallbackData sxemalari
├── keyboards.py         ← YANGI: barcha tugmalar
└── handlers/            ← YANGI papka
    ├── __init__.py      ← router'lar tartibi
    ├── common.py        ← /start, menyu tugmalari
    ├── catalog.py       ← kategoriya, mahsulot
    └── cart.py          ← savat
```

---

## 1-qism. Muammoni his qildiring (10 daqiqa)

3-darsdagi `main.py` ni oching va pastga aylantiring.

**So'rang:**

> "Bu fayl necha qator? Endi tasavvur qiling, savat, buyurtma, admin panel,
> kuryer paneli ham qo'shildi. Necha qator bo'ladi?"

Javob: 1500–2000.

> "Shu faylda `savatga` handler'ini topib bera olasizmi? 30 soniya ichida?"

**Keyin ayting:**

> "Django'da `models.py`, `views.py`, `urls.py` alohida turadi. Nima uchun?
> Chunki har bir faylning **bitta vazifasi** bo'lsa, kerakli joyni izlamaysiz —
> bilasiz. Botda ham xuddi shunday qilamiz."

### Doskaga jadval chizing

| Django | Bizda | Vazifasi |
|---|---|---|
| `urls.py` | `handlers/__init__.py` | Qaysi so'rov qayerga ketadi |
| `views.py` | `handlers/*.py` | So'rovni qabul qilib javob berish |
| `models.py` | `data.py`, `storage.py` | Ma'lumot |
| `templates/` | `keyboards.py` | Foydalanuvchi ko'radigan narsa |

---

## 2-qism. `CallbackData` factory (20 daqiqa)

### Eski muammoni eslating

3-darsdan shu qatorni ko'rsating:

```python
kalit = next(k for k, v in CATEGORIES.items()
             if any(x["id"] == mahsulot_id for x in v["mahsulotlar"]))
```

> "Bu chirkin. Sababi — `callback_data` ga faqat `id` ni soldik, kategoriyani
> unutdik. Endi uni qaytadan qidirishga majburmiz."

Va yana bitta muammo:

```python
mahsulot_id = int(call.data.split(":")[1])
```

> "Bu yerda uchta xato qilish mumkin: `split` noto'g'ri, indeks noto'g'ri,
> `int()` portlaydi. Va buni kompilyator aytmaydi — faqat ishlatganda bilasiz."

### Yechim — `callbacks.py`

```bash
touch callbacks.py
```

```python
from aiogram.filters.callback_data import CallbackData


class MenuCB(CallbackData, prefix="menu"):
    action: str                    # categories | cart | noop


class CategoryCB(CallbackData, prefix="cat"):
    key: str


class ProductCB(CallbackData, prefix="prod"):
    action: str                    # open | add | inc | dec
    product_id: int = 0
    qty: int = 1


class CartCB(CallbackData, prefix="cart"):
    action: str                    # inc | dec | del | clear | checkout
    product_id: int = 0
```

### Amalda ko'rsating

Terminalda Python ochib, jonli ko'rsating:

```python
>>> from callbacks import ProductCB
>>> ProductCB(action="add", product_id=12, qty=3).pack()
'prod:add:12:3'
>>> ProductCB.unpack('prod:add:12:3')
ProductCB(action='add', product_id=12, qty=3)
```

**Ayting:**

> "Ko'ryapsizmi — `product_id` **son** bo'lib qaytdi, satr emas. Tartibni ham
> o'zi biladi. Va agar kimdir buzilgan callback yuborsa, handler'ga umuman
> yetib bormaydi."

`prefix` nima uchun kerak: `prod:...` bilan boshlangan callback'lar faqat
`ProductCB` handler'lariga tushadi. Bu — manzil kabi.

---

## 3-qism. Savat (25 daqiqa)

### `storage.py`

```python
from data import mahsulot_top

_SAVATLAR: dict[int, dict[int, int]] = {}
```

**Strukturani doskaga chizing:**

```
_SAVATLAR = {
    792779122: {1: 2, 6: 3},     ← Ali: 1-mahsulotdan 2 ta, 6-dan 3 ta
    123456789: {4: 1},           ← Vali: 4-mahsulotdan 1 ta
}
```

> "Tashqi kalit — foydalanuvchi ID. Ichki lug'at — mahsulot ID va soni.
> Har kimning savati alohida."

Funksiyalarni birga yozing:

```python
def qoshish(user_id: int, product_id: int, soni: int = 1) -> int:
    savat = _SAVATLAR.setdefault(user_id, {})
    savat[product_id] = savat.get(product_id, 0) + soni
    return savat[product_id]


def ozgartirish(user_id: int, product_id: int, farq: int) -> int:
    savat = _SAVATLAR.setdefault(user_id, {})
    yangi = savat.get(product_id, 0) + farq
    if yangi < 1:
        savat.pop(product_id, None)      # 0 ga tushsa — o'chiramiz
        return 0
    savat[product_id] = yangi
    return yangi


def olish(user_id: int) -> list[dict]:
    natija = []
    for product_id, soni in _SAVATLAR.get(user_id, {}).items():
        m = mahsulot_top(product_id)
        if m:
            natija.append({**m, "soni": soni, "summa": m["narx"] * soni})
    return natija


def jami(user_id: int) -> int:
    return sum(x["summa"] for x in olish(user_id))


def dona(user_id: int) -> int:
    return sum(_SAVATLAR.get(user_id, {}).values())
```

`setdefault` ni tushuntiring:

```python
savat = _SAVATLAR.setdefault(user_id, {})
# = agar user_id bor bo'lsa uni ol, yo'q bo'lsa bo'sh lug'at yaratib qo'y
```

### Muhim ogohlantirish

> "Bu savat **xotirada**. Bot o'chsa — hammasi yo'qoladi. Sinab ko'ring:
> savatga narsa qo'shing, botni `Ctrl+C` bilan to'xtatib qayta ishga tushiring.
> Savat bo'sh."

Buni **haqiqatan sinab ko'rsating**. O'quvchi muammoni his qilsin.

> "**8-darsda** buni Django bazasiga ko'chiramiz va muammo yo'qoladi."

---

## 4-qism. Router va TARTIB (25 daqiqa)

### `handlers/` papkasini yarating

```bash
mkdir handlers
touch handlers/__init__.py handlers/common.py handlers/catalog.py handlers/cart.py
```

### Har bir faylda router bo'ladi

`handlers/cart.py` boshi:

```python
from aiogram import F, Router

router = Router(name="cart")


@router.callback_query(CartCB.filter(F.action == "del"))
async def ochirish(call: CallbackQuery, callback_data: CartCB):
    ...
```

**Farqni ko'rsating:** `@dp.callback_query` emas, `@router.callback_query`.

> "`dp` — bitta, global. `router` — har bir modulda o'ziniki. Keyin ularni
> `dp` ga ulaymiz."

### `callback_data` argumenti — sehr

```python
async def ochirish(call: CallbackQuery, callback_data: CartCB):
```

> "`callback_data` deb nomlangan argumentni aiogram **o'zi to'ldiradi**.
> Siz `callback_data.product_id` deysiz — tayyor son. Hech qanday `split`,
> hech qanday `int()`."

### `handlers/__init__.py` — eng muhim fayl

```python
from aiogram import Dispatcher

from handlers import cart, catalog, common


def register(dp: Dispatcher) -> None:
    dp.include_router(cart.router)      # aniq: savat tugmalari
    dp.include_router(catalog.router)   # aniq: katalog tugmalari
    dp.include_router(common.router)    # /start + FALLBACK — eng oxirida
```

---

## 5-qism. ATAYLAB BUZING (10 daqiqa)

> Bu darsning eng muhim qismi.

`common.router` ni **eng yuqoriga** ko'chiring:

```python
def register(dp: Dispatcher) -> None:
    dp.include_router(common.router)    # ← yuqoriga ko'chirildi
    dp.include_router(cart.router)
    dp.include_router(catalog.router)
```

Ishga tushiring va **`🧺 Savat`** tugmasini bosing.

**Natija:** "Menyudan tanlang 👇" — savat ochilmaydi.

**So'rang:**

> "Nega? Savat handler'i bor-ku."

**Javob:**

`common.py` ning oxirida shu handler bor:

```python
@router.message(F.text)
async def boshqa(message: Message):
    ...
```

> "`F.text` — har qanday matn. `🧺 Savat` ham matn. Common birinchi ulanganligi
> uchun u savat tugmasini birinchi bo'lib ushlab oldi va pastga o'tkazmadi."

Tartibni qaytaring, yana sinang — ishlaydi.

**Doskaga yozing:**

```
QOIDA: tordan kengga.
Aniq filtrli router'lar — yuqorida.
Hamma narsani ushlaydigan router — ENG OXIRIDA.
```

> "1-darsda buni handler darajasida ko'rgan edik. Endi **router** darajasida
> ham xuddi shu. Bu qoida butun kurs davomida takrorlanadi."

---

## Dars natijasi

| Amal | Natija |
|---|---|
| Mahsulot kartasida `➕` | Soni 2 ga oshdi |
| `🛒 Savatga qo'shish (2)` | "Klassik burger — savatda 2 ta" |
| `🧺 Savat` | Ro'yxat, sonlar, jami summa |
| Savatda `➖` | Soni kamaydi, jami qayta hisoblandi |
| `🗑` | Mahsulot o'chdi |

Tayyor kod: `darslar/4-dars/`

---

## Uy vazifasi

1. Savatda **`🗑 Tozalash`** tugmasi bosilganda "Rostdan?" deb so'rasin (tasdiqlash bosqichi)
2. `storage.py` ga `mahsulot_soni(user_id, product_id)` funksiyasini qo'shing
3. Mahsulot kartasida `➕` ni 20 martadan ko'p bosib bo'lmasin (hozir shunday, kodni toping va tushuning)
4. **Yangi router** yarating: `handlers/info.py` — `ℹ️ Yordam` tugmasi uchun.
   To'g'ri joyga ulang

---

## Tez-tez chiqadigan xatolar

| Xato | Sabab | Yechim |
|---|---|---|
| `ModuleNotFoundError: No module named 'data'` | Boshqa papkadan ishga tushirildi | `cd mening_botim` qilib keyin `python main.py` |
| Tugma bosilsa fallback ishlaydi | Router tartibi noto'g'ri | `common` eng oxirida bo'lsin |
| `callback_data` argumenti `None` | Handler'da `.filter()` ishlatilmagan | `@router.callback_query(CartCB.filter())` |
| `ImportError: cannot import name 'router'` | Faylda `router = Router()` yozilmagan | Har bir handler faylida router bo'lsin |
| Savat restartdan keyin bo'sh | Xotirada saqlanadi | To'g'ri. 8-darsda bazaga ko'chiramiz |
