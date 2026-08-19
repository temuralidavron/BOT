# Telegram bot yozish — to'liq qo'llanma

> Bu hujjatni o'qib chiqqan odam **istalgan Telegram botni** noldan yoza olishi kerak.
> Bu yerda faqat "qanday" emas, har bir qadamda **"nima uchun"** ham tushuntirilgan —
> chunki sabab tushunilmasa, kod ko'chirib olinadi, lekin o'zgartirib bo'lmaydi.
>
> Muhit: **aiogram 3.30 · Python 3.11+ · Django 6.1**

---

## Mundarija

| Bo'lim | Nima o'rganasiz |
|---|---|
| [1. Bot aslida nima](#1-bot-aslida-nima) | Ichki mexanizm: HTTP, Update, polling |
| [2. Tayyorgarlik](#2-tayyorgarlik) | Python, venv, paketlar, `.env` |
| [3. BotFather](#3-botfather--bot-yaratish) | Bot yaratish, token, sozlamalar |
| [4. Birinchi bot](#4-birinchi-bot--20-qator-kod) | Ishlaydigan minimal kod |
| [5. Struktura](#5-struktura--nega-bitta-fayl-yetmaydi) | Django MVT bilan solishtirish |
| [6. Router](#6-router-va-handler) | Yo'naltirish, tartib |
| [7. Filtrlar](#7-filtrlar) | `Command`, `F`, o'z filtringiz |
| [8. Klaviaturalar](#8-klaviaturalar) | Reply, inline, builder |
| [9. Callback](#9-callback-query) | Tugma bosilishi, `CallbackData` |
| [10. FSM](#10-fsm--kop-qadamli-dialog) | Ko'p qadamli suhbat |
| [11. Middleware](#11-middleware) | Auth, throttling, DI |
| [12. Baza](#12-malumotlar-bazasi) | Django ORM + `sync_to_async` |
| [13. Xatoliklar](#13-xatoliklar-va-barqarorlik) | Bot yiqilmasin |
| [14. Test](#14-testlash) | Telegramsiz tekshirish |
| [15. Deploy](#15-ishga-tushirish) | Serverga chiqarish |
| [16. Universal retsept](#16-universal-retsept--istalgan-bot-uchun) | **Har qanday bot uchun algoritm** |
| [17. Tuzoqlar](#17-tuzoqlar--oldindan-bilib-qoying) | Amaliyotda uchraydigan muammolar |
| [18. Mashqlar](#18-mashqlar) | Mustaqil ish |

---

## 1. Bot aslida nima

### Nima uchun bu bo'lim kerak

Ko'p odam botni "sehrli narsa" deb o'ylaydi va kutubxonani yodlab oladi. Natijada
kutubxona o'zgarganda yoki nostandart vazifa chiqqanda qotib qoladi. Ichki mexanizmni
bilsangiz — istalgan kutubxonada, hatto kutubxonasiz ham yoza olasiz.

### Mexanizm

Telegram bot — bu **HTTPS orqali JSON almashadigan oddiy dastur**. Boshqa hech nima yo'q.

```
https://api.telegram.org/bot<TOKEN>/sendMessage?chat_id=123&text=Salom
                        └───┬───┘ └─────┬─────┘ └──────────┬─────────┘
                        prefiks       metod            parametrlar
```

Ikki yo'nalish bor:

| Yo'nalish | Nomi | Misol |
|---|---|---|
| Siz → Telegram | **Metod** | `sendMessage`, `sendPhoto`, `editMessageText`, `answerCallbackQuery` |
| Telegram → Siz | **Update** | yangi xabar, tugma bosilishi, lokatsiya, to'lov |

Buni brauzerda ham sinab ko'rishingiz mumkin — token o'rniga o'zingiznikini qo'ying:

```
https://api.telegram.org/bot<TOKEN>/getMe
```

**Aiogram nima qiladi?** Shu HTTP so'rovlarni Python funksiyalariga aylantiradi, JSON'ni
tipli obyektlarga o'giradi va kelgan update'ni to'g'ri funksiyaga yo'naltiradi. Ostida
baribir o'sha HTTP.

### Update'ni qanday olamiz: polling yoki webhook

| | Long polling | Webhook |
|---|---|---|
| Kim tashabbuskor | **Bot so'raydi** (`getUpdates`) | **Telegram yuboradi** (POST) |
| Domen, SSL kerakmi | Yo'q | Ha, majburiy |
| Lokal kompyuterda | Ishlaydi | Ngrok kabi tunnel kerak |
| Bir nechta instansiya | Mumkin emas (konflikt) | Mumkin |
| Qachon ishlatiladi | O'rganish, kichik-o'rta bot | Yuqori yuklama |

**Tavsiya:** boshlaganda — polling. Kod deyarli bir xil, faqat ishga tushirish qismi
o'zgaradi. Kunlik o'n minglab xabar bo'lganda webhook'ga o'tasiz.

---

## 2. Tayyorgarlik

### Nima uchun virtual muhit kerak

Har bir loyihaning o'z paket versiyalari bo'ladi. Global Python'ga o'rnatsangiz,
ikkinchi loyiha birinchisini buzadi. `venv` — har bir loyiha uchun alohida, izolyatsiyalangan
Python nusxasi.

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

pip install aiogram python-dotenv
python -c "import aiogram; print(aiogram.__version__)"
```

> **Diqqat.** Internetda aiogram **2.x** bo'yicha juda ko'p eski darslik bor.
> 2.x va 3.x mos kelmaydi — API butunlay o'zgargan. Kodda `@dp.message_handler`
> yoki `executor.start_polling` ko'rsangiz — bu 2.x, tashlab yuboring.

### Nima uchun `.env` kerak

Token — bu **parol**. U bilan kim bo'lsa ham botingizni to'liq boshqara oladi:
xabar yuborishi, o'chirishi, foydalanuvchilar bilan yozishishi mumkin. Shuning uchun
token hech qachon kod ichida yozilmaydi.

```
my_bot/
├── .env              ← BOT_TOKEN=...   (git'ga TUSHMAYDI)
├── .env.example      ← namuna, tokensiz  (git'ga tushadi)
├── .gitignore        ← ichida .env bor
└── main.py
```

`.env`:

```
BOT_TOKEN=123456789:AAH...
ADMIN_IDS=792779122
```

`.gitignore`:

```
.venv/
__pycache__/
.env
*.sqlite3
```

**Agar token tushib ketsa** — BotFather'da `/revoke` qiling, eskisi darhol o'chadi.

---

## 3. BotFather — bot yaratish

Telegram'da **@BotFather** ni oching.

| Qadam | Buyruq | Natija |
|---|---|---|
| 1 | `/newbot` | Yaratish boshlanadi |
| 2 | Nom yozasiz | Masalan: `Tez Yetkazish` |
| 3 | Username yozasiz | `bot` bilan tugashi shart: `tez_yetkazish_bot` |
| 4 | — | **Token** beriladi |

### Foydali sozlamalar

| Buyruq | Nima uchun kerak |
|---|---|
| `/setdescription` | Bot birinchi ochilganda ko'rinadigan matn — foydalanuvchi nima qilishini tushunadi |
| `/setabouttext` | Profildagi qisqa tavsif |
| `/setuserpic` | Avatar — ishonch beradi |
| `/setcommands` | Menyudagi buyruqlar (koddan ham qo'yish mumkin) |
| `/setprivacy` | Guruhda **barcha** xabarlarni ko'rish uchun `Disable` qiling |
| `/mybots` → `API Token` | Mavjud botning tokenini olish |
| `/revoke` | Tokenni bekor qilib, yangisini olish |

> **20 ta bot limiti.** BotFather 20 tadan ortiq bot yaratishga ruxsat bermaydi.
> Yechim: `/mybots` → keraksiz botni tanlang → `Delete Bot`. Yoki mavjud botning
> tokenini qayta ishlating — yangi yaratish shart emas.

### O'z Telegram ID'ingizni bilish

Adminni belgilash uchun raqamli ID kerak. **@userinfobot** ga `/start` yozing —
u sizga ID'ingizni qaytaradi.

---

## 4. Birinchi bot — 20 qator kod

```python
import asyncio
import os

from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart
from aiogram.types import Message
from dotenv import load_dotenv

load_dotenv()

dp = Dispatcher()


@dp.message(CommandStart())
async def start(message: Message):
    await message.answer(f"Salom, {message.from_user.full_name}!")


@dp.message()
async def echo(message: Message):
    await message.answer(message.text or "Matn yubormadingiz")


async def main():
    bot = Bot(token=os.getenv("BOT_TOKEN"))
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
```

```bash
python main.py
```

### Har bir qism nima qiladi

| Element | Roli | Nima uchun kerak |
|---|---|---|
| `Bot` | **Chiquvchi** yo'nalish | Telegram API metodlarini chaqiradi. Token shu yerda |
| `Dispatcher` | **Kiruvchi** yo'nalish | Update'ni olib, mos handler'ga uzatadi. Botning "miyasi" |
| `@dp.message(...)` | Ro'yxatga olish | Qavs ichidagi — **filtr**: qaysi xabarlar bu funksiyaga tushishi |
| `async def` | Asinxronlik | Bot bir vaqtda yuzlab foydalanuvchiga xizmat qiladi. Bitta sekin so'rov qolganlarni to'xtatmaydi |
| `message.answer()` | Qisqa yozuv | To'liq shakli: `bot.send_message(message.chat.id, ...)` |
| `start_polling` | Cheksiz sikl | `getUpdates` → dispatcher → handler |

### Birinchi muhim qoida: **tartib**

Yuqoridagi kodda `echo` **oxirida** turibdi. Agar uni `start` dan oldin qo'ysangiz,
u barcha xabarlarni yutib yuboradi va `/start` hech qachon ishlamaydi.

> **Aiogram birinchi mos kelgan handler'da to'xtaydi.** Bu qoidani unutmang —
> botdagi "sababsiz ishlamayapti" muammolarining yarmi shundan chiqadi.

### Bot'ni to'g'ri sozlash

Har bir xabarda `parse_mode="HTML"` yozib o'tirmaslik uchun:

```python
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

bot = Bot(
    token=BOT_TOKEN,
    default=DefaultBotProperties(
        parse_mode=ParseMode.HTML,        # barcha xabarlar HTML
        link_preview_is_disabled=True,    # havola oldi ko'rinishi o'chiq
    ),
)
```

---

## 5. Struktura — nega bitta fayl yetmaydi

### Muammo

Bot o'sgan sari `main.py` o'nlab handler bilan to'ladi. 500-qatordan keyin siz
o'z kodingizni tushunmay qolasiz. Kim nimani chaqirayotgani chalkashadi, testlash
imkonsiz bo'ladi.

### Yechim: Django MVT mantig'i

Agar Django bilsangiz, botda **yangi hech nima yo'q** — xuddi shu rollar, boshqa nom bilan:

| Django | Vazifasi | Botdagi ekvivalenti | Fayl |
|---|---|---|---|
| `urls.py` | So'rovni qaysi funksiyaga yo'naltirish | **Router + filtr** | `bot/handlers/__init__.py` |
| `View` | So'rovni qabul qilib, javob qaytarish | **Handler** | `bot/handlers/client/cart.py` |
| `Model` | Ma'lumot va biznes qoidalari | **Model + servis** | `core/models.py`, `bot/services/` |
| `Template` | Foydalanuvchi nimani ko'radi | **Matn + klaviatura** | `bot/texts.py`, `bot/keyboards/` |
| `Form` | Kiruvchi ma'lumotni tekshirish | **FSM + validator** | `bot/states/`, `bot/utils/format.py` |
| `Middleware` | Har bir so'rov oldidan | **Middleware** | `bot/middlewares/` |
| `request.session` | Holatni eslab qolish | **FSMContext + storage** | MemoryStorage / Redis |
| `@login_required` | Ruxsatni tekshirish | **Filtr** | `bot/filters/role.py` |
| `signals` | Hodisaga reaksiya | **events** | `bot/utils/events.py` |
| `manage.py runserver` | Ishga tushirish | **`manage.py runbot`** | `core/management/commands/` |

**Asosiy farq:** Django'da so'rovni brauzer yuboradi va **bitta** javob kutadi.
Botda so'rovni Telegram yuboradi, javob esa **bir nechta** bo'lishi mumkin —
mijozga xabar, adminga bildirishnoma, kuryerga taklif. Shuning uchun alohida
`events.py` qatlami paydo bo'ladi.

### Papka xaritasi

```
bot/
├── loader.py         Bot + Dispatcher yig'iladi           ← "wsgi.py"
├── callbacks.py      CallbackData sxemalari               ← "URL pattern"
├── texts.py          BARCHA matnlar                       ← "templates/"
│
├── handlers/         View'lar — rol bo'yicha
│   ├── __init__.py       router'lar tartibi               ← "urls.py"
│   ├── common.py         /start, /cancel, ro'yxatdan o'tish
│   ├── errors.py         global xatolik ushlagich
│   ├── client/           menyu, katalog, savat, checkout, buyurtmalar
│   ├── courier/          kuryer paneli
│   └── admin/            admin paneli
│
├── keyboards/        Tugmalar
│   ├── reply.py          doimiy menyu klaviaturalari
│   └── inline.py         xabar ostidagi tugmalar
│
├── states/           FSM bosqichlari                      ← "Form"
├── filters/          Ruxsat va shartlar                   ← "@login_required"
├── middlewares/      auth, throttling                     ← "MIDDLEWARE"
│
├── services/         BAZA bilan ishlash                   ← "Model manager"
│   ├── users.py          foydalanuvchi, rol
│   ├── catalog.py        kategoriya, mahsulot
│   ├── cart.py           savat
│   ├── orders.py         buyurtma sikli
│   └── stats.py          statistika
│
└── utils/
    ├── format.py         money(), normalize_phone()
    ├── render.py         obyektni matnga aylantirish
    ├── notify.py         safe_send(), fan_out()
    └── events.py         on_order_created(), ...
```

### Bog'liqlik yo'nalishi — eng muhim qoida

Bog'liqlik **faqat bir tomonga** yo'naladi:

```
handlers/  ──▶  services/  ──▶  core/models.py
    │
    ├────────▶  keyboards/
    ├────────▶  texts.py
    ├────────▶  states/
    └────────▶  utils/events.py
```

| ❌ Shunday yozmang | ✅ Shunday yozing |
|---|---|
| Handler ichida `Order.objects.filter(...)` | Handler servisni chaqiradi |
| Servis ichida `await message.answer(...)` | Servis `dict` qaytaradi, Telegram'ni bilmaydi |
| Klaviatura funksiyasida bazaga so'rov | Klaviatura tayyor ma'lumot oladi |
| Matnni handler ichida `f"..."` bilan yig'ish | Barcha matn `texts.py` da |
| Bitta `handlers.py` — 2000 qator | Har bir rol o'z papkasida |

**Tekshirish usuli:** servis faylini oching va `aiogram` so'zini qidiring.
Topilsa — qatlam buzilgan.

### Yangi funksiya qo'shish tartibi

Doim bir xil, hech qachon adashmaysiz:

```
model → servis → matn → klaviatura → handler → event → test
```

---

## 6. Router va handler

### Nima uchun kerak

`Router` — handler'lar to'plamini alohida faylga chiqarish va Dispatcher'ga ulash imkoni.

`bot/handlers/client/cart.py`:

```python
from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

router = Router(name="client-cart")      # nom loglarda ko'rinadi


@router.message(Command("cart"))
async def open_cart(message: Message):
    await message.answer("Savatingiz bo'sh")
```

`bot/handlers/__init__.py`:

```python
def register_routers(dp: Dispatcher) -> None:
    """Tartib muhim: avval xatoliklar, keyin tor, keyin keng."""
    dp.include_router(errors.router)       # eng birinchi
    dp.include_router(common.router)       # /start, /cancel
    dp.include_router(admin_panel.router)  # rol bilan qulflangan
    dp.include_router(courier_panel.router)
    dp.include_router(client_cart.router)  # oddiy foydalanuvchi
    dp.include_router(client_menu.router)  # fallback — eng oxirida
```

> **Oltin qoida: tordan kengga.** Admin router'i user router'idan **oldin** turishi kerak,
> aks holda admin buyruqlari user handler'iga tushib ketadi.

### Router darajasidagi filtr — xavfsizlikni bir joyga jamlash

Har bir handler'ga alohida `IsAdmin()` yozish o'rniga:

```python
router = Router(name="admin")

router.message.filter(IsAdmin())          # barcha message handler'lar uchun
router.callback_query.filter(IsAdmin())   # barcha callback handler'lar uchun


@router.message(Command("stats"))
async def stats(message: Message):
    # bu yerga faqat admin yeta oladi — qo'shimcha tekshiruv shart emas
    await message.answer("Statistika...")
```

**Nima uchun bu muhim:** yangi handler qo'shganingizda ruxsat tekshiruvini
unutib qolish imkonsiz bo'ladi. Xavfsizlik "unutilmaydigan" bo'ladi.

### Handler qanday hodisalarga yoziladi

```
router.message           router.callback_query      router.edited_message
router.inline_query      router.chat_member          router.my_chat_member
router.pre_checkout_query  router.poll_answer        router.errors
```

---

## 7. Filtrlar

### Nima uchun kerak

Filtr — "bu handler qaysi xabarlarni oladi" degan savolga javob. Usiz har bir
handler ichida `if message.text == ...` yozishga to'g'ri kelardi.

### Tayyor filtrlar

```python
from aiogram.filters import Command, CommandStart, CommandObject, StateFilter, or_f, and_f

@router.message(CommandStart())                      # /start
@router.message(Command("help", "yordam"))           # /help yoki /yordam
@router.message(Command("ban", prefix="!/"))         # !ban va /ban
@router.message(StateFilter(None))                   # FSM holati yo'q paytda
@router.message(StateFilter(Checkout.phone))         # aniq holatda
@router.message(or_f(Command("a"), Command("b")))    # YOKI
@router.message(and_f(IsAdmin(), Command("x")))      # VA
```

**Buyruq argumentlari:**

```python
@router.message(Command("ban"))
async def ban(message: Message, command: CommandObject):
    if not command.args:
        return await message.answer("Foydalanish: /ban <id> <sabab>")
    user_id, _, reason = command.args.partition(" ")
    await message.answer(f"{user_id} bloklandi. Sabab: {reason or '—'}")
```

> `StateFilter(None)` — juda muhim. Usiz FSM ichidagi foydalanuvchi tugma bosganda
> ikkita handler bir-biriga xalaqit beradi. Barcha "asosiy menyu" handler'lariga
> shu filtrni qo'ying.

### Magic filter — `F`

`F` update obyektining istalgan maydonini deklarativ tekshiradi.

```python
from aiogram import F

@router.message(F.text)                      # har qanday matn
@router.message(F.text == "🧺 Savat")        # aniq matn (tugma!)
@router.message(F.text.startswith("🧺"))     # boshlanishi
@router.message(F.text.lower().contains("salom"))
@router.message(F.text.regexp(r"^\+998\d{9}$"))
@router.message(F.text.in_({"ha", "yo'q"}))

@router.message(F.photo)                     # rasm
@router.message(F.document)                  # fayl
@router.message(F.location)                  # lokatsiya
@router.message(F.contact)                   # kontakt
@router.message(F.voice | F.video_note)      # YOKI

@router.message(F.chat.type == "private")            # ichma-ich maydon
@router.message(F.document.mime_type == "application/pdf")
@router.message(~F.text.startswith("/"))             # INKOR

@router.message(F.text.func(lambda t: len(t) > 100)) # o'z shartingiz
```

### O'z filtringizni yozish

Filtr `False` qaytarsa — handler ishlamaydi. **`dict` qaytarsa** — uning kalitlari
handler'ga argument bo'lib uzatiladi.

```python
from aiogram.filters import Filter


class RoleFilter(Filter):
    def __init__(self, *roles: str):
        self.roles = set(roles)

    async def __call__(self, event, user=None) -> bool:
        # `user` middleware tomonidan solingan
        return bool(user) and user.role in self.roles


class IsAdmin(RoleFilter):
    def __init__(self):
        super().__init__(Role.ADMIN)


class IsCourier(RoleFilter):
    """Adminlar kuryer bo'limidan ham foydalana oladi."""
    def __init__(self):
        super().__init__(Role.COURIER, Role.ADMIN)
```

`dict` qaytaradigan filtr:

```python
class HasProductId(Filter):
    async def __call__(self, message: Message) -> bool | dict:
        parts = (message.text or "").split()
        if len(parts) == 2 and parts[1].isdigit():
            return {"product_id": int(parts[1])}     # handler argumenti bo'ladi
        return False


@router.message(Command("product"), HasProductId())
async def show(message: Message, product_id: int):   # ← avtomatik keldi
    ...
```

---

## 8. Klaviaturalar

### Ikki tur va ular orasidagi farq

| | ReplyKeyboard | InlineKeyboard |
|---|---|---|
| Qayerda chiqadi | Klaviatura o'rnida | Xabarning **ostida** |
| Bosilganda nima yuboradi | **Oddiy matnli xabar** | `CallbackQuery` |
| Handler | `F.text == "🧺 Savat"` | `router.callback_query(...)` |
| Chatni ifloslantiradimi | Ha, har bosishda xabar | Yo'q |
| Xabarni yangilash | Mumkin emas | **Joyida tahrirlash mumkin** |
| Qachon ishlatiladi | Doimiy asosiy menyu, telefon/lokatsiya so'rash | Katalog, savat, tasdiqlash, pagination |

### ReplyKeyboard

```python
from aiogram.types import KeyboardButton, ReplyKeyboardRemove
from aiogram.utils.keyboard import ReplyKeyboardBuilder

kb = ReplyKeyboardBuilder()
kb.row(KeyboardButton(text="🍽 Menyu"), KeyboardButton(text="🧺 Savat"))
kb.row(KeyboardButton(text="📦 Buyurtmalarim"))
kb.row(KeyboardButton(text="📱 Raqamni yuborish", request_contact=True))
kb.row(KeyboardButton(text="📍 Lokatsiya yuborish", request_location=True))

markup = kb.as_markup(
    resize_keyboard=True,                       # tugmalar ixcham bo'ladi
    one_time_keyboard=False,                    # bosilgach yopilsinmi
    input_field_placeholder="Bo'limni tanlang…",
)
await message.answer("Menyu:", reply_markup=markup)

# Klaviaturani olib tashlash
await message.answer("Tayyor", reply_markup=ReplyKeyboardRemove())
```

> ### ⚠️ Hech qaysi darslik aytmaydigan tuzoq
>
> `request_location=True` tugmasi **faqat telefondagi Telegramda** ishlaydi.
> Kompyuter (Desktop) va brauzer versiyasida u bosilganda **umuman hech nima
> qilmaydi** — foydalanuvchi bosadi, hech nima bo'lmaydi, va u "bot buzuq" deb
> o'ylaydi.
>
> **Yechim:** lokatsiya so'raganda doim **matnli muqobil** bering va buni
> foydalanuvchiga **oldindan ayting**. `request_contact` da bunday muammo yo'q —
> u hamma joyda ishlaydi.

### InlineKeyboard va `adjust`

```python
from aiogram.utils.keyboard import InlineKeyboardBuilder

kb = InlineKeyboardBuilder()
for category in categories:
    kb.button(text=category.name, callback_data=f"cat:{category.id}")

kb.adjust(2)          # qatoriga 2 tadan
# kb.adjust(1, 2, 3)  # 1-qator 1 ta, 2-qator 2 ta, qolganlari 3 tadan

await message.answer("Kategoriyalar:", reply_markup=kb.as_markup())
```

Boshqa tugma turlari:

```python
kb.button(text="🌐 Saytimiz", url="https://example.uz")
kb.button(text="📞 Qo'ng'iroq", url="tel:+998901112233")
kb.button(text="🔍 Kanalda izlash", switch_inline_query="qidiruv")
kb.button(text="🎮 Ilova", web_app=WebAppInfo(url="https://app.example.uz"))
```

### Amaliy maslahat

Klaviaturalarni **alohida modulga** chiqaring. Handler'da faqat `ikb.cart(items)`
chaqiriladi — kod toza bo'ladi va dizaynni bir joydan o'zgartirasiz.

---

## 9. Callback query

### Asosiy qoida

```python
@router.callback_query(F.data == "cart")
async def open_cart(call: CallbackQuery):
    await call.message.edit_text("🧺 Savatingiz…")   # xabarni joyida yangilash
    await call.answer()                              # ← MAJBURIY!
```

> **Eng ko'p unutiladigan narsa.** `await call.answer()` — bu Telegram'ga
> "so'rovni qabul qildim" deyish. Chaqirmasangiz, foydalanuvchi tugmada aylanuvchi
> soatni ~30 soniya ko'radi va bot "qotgan"dek tuyuladi.

`answer()` ning turlari:

```python
await call.answer()                                  # jimgina yopish
await call.answer("✅ Savatga qo'shildi")            # yuqorida toast
await call.answer("⚠️ Xatolik!", show_alert=True)    # modal oyna (OK tugmali)
```

| Xususiyat | Ma'nosi |
|---|---|
| `call.data` | Tugmadagi satr — **maksimum 64 bayt** |
| `call.message` | Tugma yopishgan xabar. Eski bo'lsa `None` bo'lishi mumkin |
| `call.from_user` | Tugmani **kim** bosgani — ruxsatni shu bo'yicha tekshiring |

### `CallbackData` factory — professional yondashuv

`f"prod:add:{id}:{qty}"` qo'lda yig'ish xatoga yo'l ochadi: tipni unutasiz,
tartibni chalkashtirasiz, 64 baytdan oshib ketasiz.

```python
from aiogram.filters.callback_data import CallbackData


class ProductCB(CallbackData, prefix="prod"):
    action: str            # open | add | inc | dec
    product_id: int = 0
    category_id: int = 0
    qty: int = 1
    page: int = 0


# Yig'ish → "prod:add:12:3:2:0"
data = ProductCB(action="add", product_id=12, category_id=3, qty=2).pack()
kb.button(text="🛒 Savatga", callback_data=data)
```

```python
@router.callback_query(ProductCB.filter(F.action == "add"))
async def add_to_cart(call: CallbackQuery, callback_data: ProductCB):
    #  ↑ pydantic tekshirib, tiplab berdi
    product = await catalog.get_product(callback_data.product_id)
    if not product:
        return await call.answer("Bu mahsulot endi yo'q", show_alert=True)

    qty = await cart.add(call.from_user.id, product.pk, callback_data.qty)
    await call.answer(f"✅ Savatda {qty} ta")
```

**Yutuq:** `callback_data.qty` — bu **int**, satr emas. Noto'g'ri formatdagi
callback handler'ga umuman yetib bormaydi.

### Pagination naqshi

```python
PAGE_SIZE = 6

def products(items, category_id: int, page: int = 0):
    kb = InlineKeyboardBuilder()
    for product in items[page * PAGE_SIZE:(page + 1) * PAGE_SIZE]:
        kb.button(text=product.name,
                  callback_data=ProductCB(action="open", product_id=product.pk,
                                          category_id=category_id, page=page))
    kb.adjust(1)

    total_pages = max(1, (len(items) + PAGE_SIZE - 1) // PAGE_SIZE)
    if total_pages > 1:
        nav = InlineKeyboardBuilder()
        if page > 0:
            nav.button(text="◀️", callback_data=CategoryCB(action="open",
                       category_id=category_id, page=page - 1))
        nav.button(text=f"{page + 1}/{total_pages}", callback_data=MenuCB(action="noop"))
        if page < total_pages - 1:
            nav.button(text="▶️", callback_data=CategoryCB(action="open",
                       category_id=category_id, page=page + 1))
        nav.adjust(3)
        kb.attach(nav)         # builder'ni builder'ga ulash

    return kb.as_markup()
```

> "1/3" ko'rsatkichi ham tugma — bosilganda hech nima bo'lmasligi kerak.
> Shuning uchun `MenuCB(action="noop")` va unga bo'sh handler yoziladi:
> `await call.answer()`. Aks holda foydalanuvchi soatni ko'radi.

---

## 10. FSM — ko'p qadamli dialog

### Muammo

Bot foydalanuvchidan ketma-ket 4 ta ma'lumot so'rashi kerak. Lekin har bir xabar —
**alohida, mustaqil update**. Bot "hozir qaysi savoldamiz" ni qayerdadir eslab qolishi
kerak. Aynan shu — **state** (holat).

### States

```python
from aiogram.fsm.state import State, StatesGroup


class Checkout(StatesGroup):
    phone = State()
    location = State()
    comment = State()
    payment = State()
    confirm = State()
```

Holat kaliti — `(bot_id, chat_id, user_id)` uchligi. Ya'ni har bir foydalanuvchining
holati alohida.

### FSMContext API

```python
from aiogram.fsm.context import FSMContext

async def handler(message: Message, state: FSMContext):
    await state.set_state(Checkout.phone)      # holatga o'tish
    current = await state.get_state()          # "Checkout:phone" yoki None

    await state.update_data(phone="+998901112233")   # qo'shish/yangilash
    data = await state.get_data()                    # dict qaytaradi

    await state.clear()          # holat + ma'lumot tozalanadi
    await state.set_state(None)  # faqat holat tozalanadi, data qoladi
```

> `state.get_data()` — bu **vaqtinchalik** xotira, ma'lumotlar bazasi emas.
> U yerga faqat oqim davomida kerak bo'ladigan kichik narsalarni soling.
> Oqim tugagach — `state.clear()`.

### Storage — holat qayerda saqlanadi

| | MemoryStorage | RedisStorage |
|---|---|---|
| Qayerda | Operativ xotirada | Redis'da |
| Restart'dan keyin | **Yo'qoladi** | Saqlanadi |
| Bir nechta jarayon | Mumkin emas | Mumkin |
| Qachon | Ishlab chiqish | Production |

```python
from aiogram.fsm.storage.redis import RedisStorage
dp = Dispatcher(storage=RedisStorage.from_url("redis://localhost:6379/0"))
```

### Bir qadamning to'liq kodi

Diqqat qiling: **uchta** handler bir holat uchun — pin, matn va "qolgan hammasi".

```python
@router.message(Checkout.location, F.location)          # xaritadan pin
async def location_pin(message: Message, state: FSMContext):
    await state.update_data(latitude=message.location.latitude,
                            longitude=message.location.longitude, address="")
    await _ask_comment(message, state)


@router.message(Checkout.location, F.venue)             # joy (venue) xabari
async def location_venue(message: Message, state: FSMContext):
    venue = message.venue
    await state.update_data(latitude=venue.location.latitude,
                            longitude=venue.location.longitude,
                            address=(venue.address or venue.title)[:255])
    await _ask_comment(message, state)


@router.message(Checkout.location, F.text)              # matnli manzil
async def location_text(message: Message, state: FSMContext):
    address = (message.text or "").strip()

    if address == rkb.BTN_SHARE_LOCATION:
        # Desktop tugmani matn qilib yuborishi mumkin — manzil deb qabul qilmaymiz
        return await message.answer(texts.CHECKOUT_LOCATION_BUTTON_FAILED)
    if rkb.is_button_label(address) or address.startswith("/"):
        return await message.answer(texts.CHECKOUT_LOCATION_INVALID)
    if len(address) < 5:
        return await message.answer(texts.CHECKOUT_LOCATION_INVALID)

    await state.update_data(address=address[:255], latitude=None, longitude=None)
    await _ask_comment(message, state)


@router.message(Checkout.location)                      # rasm, stiker, ovoz…
async def location_invalid(message: Message):
    await message.answer(texts.CHECKOUT_LOCATION_INVALID)
```

> **Umumiy qoida:** FSM ichida **tugma yorlig'i matn sifatida kelib qolishi**ni
> doim hisobga oling. Barcha yorliqlarni bitta to'plamda saqlang —
> shunda "🍽 Menyu" hech qachon manzil yoki ism bo'lib bazaga tushmaydi.

### Chiqish yo'li doim bo'lsin

Foydalanuvchi FSM ichida "qamalib" qolmasligi kerak.

```python
@router.message(Command("cancel"))
@router.message(F.text == "❌ Bekor qilish")
async def cmd_cancel(message: Message, state: FSMContext, user: TgUser):
    current = await state.get_state()
    await state.clear()
    if current is None:
        return await show_main_menu(message, user)
    await message.answer("↩️ Bekor qilindi", reply_markup=rkb.remove)
    await show_main_menu(message, user)
```

Bu handler **eng birinchi** router'da turishi shart — shunda har qanday holatda ishlaydi.

---

## 11. Middleware

### Nima uchun kerak

Har bir handler'da takrorlanadigan kod bor: foydalanuvchini bazadan topish,
bloklanganini tekshirish, spamdan himoya. Middleware buni **bir marta** yozib,
hammasiga qo'llash imkonini beradi.

### Update yo'li

```
Telegram Update → Outer MW → Filtrlar → Inner MW → Handler
```

| Tur | Qachon ishlaydi | Nima uchun |
|---|---|---|
| `outer_middleware` | Filtrlardan **oldin**, har bir update uchun | Throttling, blok tekshiruvi, foydalanuvchini olish |
| `middleware` (inner) | Filtrlardan **keyin**, faqat mos handler bo'lsa | Logging, tranzaksiya, statistika |

### Skelet

```python
from aiogram import BaseMiddleware


class MyMiddleware(BaseMiddleware):
    async def __call__(self, handler, event, data: dict):
        # --- handler'dan OLDIN
        data["something"] = "handler argumenti bo'ladi"

        result = await handler(event, data)     # keyingi qatlamga uzatish

        # --- handler'dan KEYIN
        return result
        # `return None` qilsangiz — handler umuman chaqirilmaydi
```

### Auth middleware — amaliy misol

```python
class AuthMiddleware(BaseMiddleware):
    async def __call__(self, handler, event, data: dict):
        tg_user = data.get("event_from_user")
        if tg_user is None or tg_user.is_bot:
            return await handler(event, data)

        user, created = await user_service.get_or_create_user(
            telegram_id=tg_user.id,
            full_name=tg_user.full_name,
            username=tg_user.username or "",
        )
        if user.is_blocked:
            await self._reject(event)
            return None                      # ← handler chaqirilmaydi

        data["user"] = user                  # ← handler argumenti bo'ladi
        return await handler(event, data)

    @staticmethod
    async def _reject(event):
        """Outer middleware Update oladi — ichidagi hodisani ochib olamiz."""
        target = event.event if isinstance(event, Update) else event
        if isinstance(target, Message):
            await target.answer(texts.BLOCKED)
        elif isinstance(target, CallbackQuery):
            await target.answer(texts.BLOCKED, show_alert=True)
```

> ### ⚠️ Amalda tushiladigan tuzoq
>
> `dp.update.middleware(...)` ga ulangan middleware `event` sifatida
> **`Update`** oladi, `Message` emas. Ya'ni `isinstance(event, Message)`
> hech qachon `True` bo'lmaydi va sizning kodingiz jimgina ishlamay qo'yadi.
>
> **Yechim:** `event.event` orqali ichki hodisani ochib oling.

### Throttling — flood'dan himoya

```python
class ThrottlingMiddleware(BaseMiddleware):
    def __init__(self, rate: float = 0.4):
        self.rate = rate
        self._seen: dict[int, float] = {}

    async def __call__(self, handler, event, data: dict):
        tg_user = data.get("event_from_user")
        if tg_user is None:
            return await handler(event, data)

        now = time.monotonic()
        if now - self._seen.get(tg_user.id, 0.0) < self.rate:
            target = event.event if isinstance(event, Update) else event
            if isinstance(target, CallbackQuery):
                await target.answer("⏳ Sekinroq…")
            return None

        self._seen[tg_user.id] = now
        return await handler(event, data)
```

Ulash tartibi ham muhim:

```python
dp.update.middleware(ThrottlingMiddleware(rate=0.35))   # avval — arzon tekshiruv
dp.update.middleware(AuthMiddleware())                  # keyin — bazaga so'rov
```

**Nima uchun shu tartibda:** throttling birinchi tursa, flood paytida bazaga
**umuman bormaymiz**. Teskarisi bo'lsa, har bir spam xabar uchun SQL so'rov ketadi.

---

## 12. Ma'lumotlar bazasi

### Nima uchun Django

Botga admin panel kerak bo'ladi: mahsulot qo'shish, narx o'zgartirish, buyurtmalarni
ko'rish, foydalanuvchini bloklash. Buni botda yozish — haftalar. Django buni **tekinga**
beradi: model yozdingiz — CRUD, filtr, qidiruv, inline, action'lar avtomatik paydo bo'ladi.

Qo'shimcha yutuqlar:

- Bot va admin panel **bir xil modellar** bilan ishlaydi — sinxronizatsiya kerak emas
- Migratsiyalar versiyalanadi — jamoada ishlash oson
- Tayyor autentifikatsiya, ruxsatlar, admin loglari

### Asosiy qiyinchilik va yechim

Django ORM — **sinxron**. Uni to'g'ridan-to'g'ri `async def` ichida chaqirsangiz:

```
django.core.exceptions.SynchronousOnlyOperation:
You cannot call this from an async context - use a thread or sync_to_async.
```

**Yechim:** `sync_to_async` bilan o'ralgan servis qatlami.

```python
from asgiref.sync import sync_to_async
from django.db import transaction
from django.db.models import F


@sync_to_async
def add(telegram_id: int, product_id: int, qty: int = 1) -> int:
    """Savatga qo'shadi, yangi sonni qaytaradi (0 = muvaffaqiyatsiz)."""
    cart = _cart_of(telegram_id)
    if not cart or qty < 1:
        return 0
    if not Product.objects.filter(pk=product_id, is_active=True).exists():
        return 0

    with transaction.atomic():
        item, created = CartItem.objects.get_or_create(
            cart=cart, product_id=product_id, defaults={"quantity": qty}
        )
        if not created:
            # F() — poyga holatiga chidamli o'sish
            CartItem.objects.filter(pk=item.pk).update(quantity=F("quantity") + qty)
            item.refresh_from_db(fields=["quantity"])
    return item.quantity
```

Handler'da esa oddiy:

```python
new_qty = await cart_service.add(user_id, product_id, 2)
```

### Eng nozik tuzoq: lazy loading

```python
# ❌ Ishlamaydi
order = await get_order(1)
print(order.user.full_name)     # ← SynchronousOnlyOperation!
                                #   FK hozir yangi SQL so'rov qiladi
```

```python
# ✅ Ishlaydi
@sync_to_async
def get(order_id: int) -> dict | None:
    order = (Order.objects
             .select_related("user", "courier")
             .prefetch_related("items")
             .filter(pk=order_id).first())
    return serialize(order) if order else None
```

> **Oltin qoida:** servis qatlami handler'ga **hech qachon "jonli" model obyektini
> bermaydi** — u `dict` qaytaradi. Shunda handler'da tasodifan lazy FK'ga tegib
> ketish **imkonsiz** bo'ladi.

```python
def serialize(order: Order) -> dict:
    """Order'ni tekis dict'ga aylantiradi — lazy FK xavfi yo'qoladi."""
    return {
        "id": order.pk,
        "status": order.status,
        "status_display": order.get_status_display(),
        "total": order.total,
        "client_id": order.user.telegram_id,
        "client_name": order.user.full_name,
        "courier_id": order.courier.telegram_id if order.courier else None,
        "items": [
            {"name": i.product_name, "qty": i.quantity, "price": i.unit_price}
            for i in order.items.all()          # prefetch qilingan
        ],
    }
```

### Poyga holati (race condition)

Ikki kuryer bir vaqtda «Men olaman» bosdi. Naiv kod ikkalasiga ham "sizga biriktirildi"
deydi.

```python
# ❌ Naiv usul — ikki so'rov orasida boshqasi ulgurishi mumkin
order = get(id)
if order.courier is None:
    order.courier = me
    order.save()
```

```python
# ✅ To'g'ri usul — tekshiruv va yozish BITTA SQL'da
with transaction.atomic():
    taken = Order.objects.filter(
        pk=order_id,
        courier__isnull=True,                    # ← shart SQL ichida
        status__in=[OrderStatus.CONFIRMED, OrderStatus.PREPARING],
    ).update(courier=courier, status=OrderStatus.DELIVERING)

    if not taken:              # 0 qator o'zgardi = kimdir oldin ulgurdi
        return None, "taken"
```

### Narxni "muzlatish"

Buyurtmada mahsulot **nomi va narxi nusxalanadi**:

```python
class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    product_name = models.CharField(max_length=180)   # ← nusxa
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)  # ← nusxa
    quantity = models.PositiveIntegerField(default=1)
```

**Nima uchun:** ertaga narx oshsa, eski chek o'zgarmasligi kerak. Aks holda
mijoz "men 32 000 ga oldim, nega 99 000 yozilgan?" deydi va haq bo'ladi.

### Botni Django buyrug'i qilib ishga tushirish

```python
# core/management/commands/runbot.py
class Command(BaseCommand):
    help = "Telegram botni long-polling rejimida ishga tushiradi"

    def handle(self, *args, **options):
        if not settings.BOT_TOKEN:
            raise CommandError("BOT_TOKEN .env faylida ko'rsatilmagan.")
        try:
            asyncio.run(run(options["skip_updates"]))
        except KeyboardInterrupt:
            self.stdout.write(self.style.WARNING("\nBot to'xtatildi."))


async def run(skip_updates: bool) -> None:
    bot = build_bot()
    dp = build_dispatcher()
    try:
        me = await bot.get_me()
        logger.info("Starting bot @%s (id=%s)", me.username, me.id)
        await set_commands(bot)
        if skip_updates:
            await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await bot.session.close()      # ← sessiyani DOIM yopish
        await dp.storage.close()
```

> `try/finally` **butun blokni** o'rashi kerak. Agar `get_me()` xato bersa
> (token noto'g'ri) va `try` undan keyin boshlansa — aiohttp sessiyasi yopilmay
> qoladi: `Unclosed client session`. Kichik narsa, lekin production'da resurs oqishi.

Ishga tushirish:

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runbot          # 1-terminal
python manage.py runserver       # 2-terminal
```

---

## 13. Xatoliklar va barqarorlik

### Markazlashgan ushlagich

```python
router = Router(name="errors")


@router.errors()
async def catch_all(event: ErrorEvent) -> bool:
    exc = event.exception

    # "message is not modified" — bu xato emas, shovqin
    if isinstance(exc, TelegramBadRequest) and "message is not modified" in str(exc):
        return True

    logger.exception("Unhandled error while processing update", exc_info=exc)

    update = event.update
    try:
        if getattr(update, "callback_query", None):
            await update.callback_query.answer("⚠️ Xatolik", show_alert=True)
        elif getattr(update, "message", None):
            await update.message.answer("⚠️ Xatolik. Qaytadan urinib ko'ring.")
    except Exception:
        logger.debug("Failed to notify user about the error")
    return True          # True = ushladik, bot ishlashda davom etadi
```

Bu router **eng birinchi** ulanadi — shunda pastdagi barcha router'lardagi
xatoliklar shu yerga tushadi va bot hech qachon yiqilmaydi.

### Bilish shart bo'lgan istisnolar

| Istisno | Sababi | Nima qilish |
|---|---|---|
| `TelegramForbiddenError` | Foydalanuvchi botni bloklagan | Bazada belgilash, boshqa xabar yubormaslik |
| `TelegramRetryAfter` | Flood limit | `await asyncio.sleep(exc.retry_after)` va qayta urinish |
| `TelegramBadRequest` | Noto'g'ri HTML, eski xabar, bo'sh matn | Matnni `escape` qilish |
| `TelegramNotFound` | Chat/xabar topilmadi | E'tiborsiz qoldirish |
| `TelegramUnauthorizedError` | Token noto'g'ri | Ishga tushishda darhol to'xtatish |
| `TelegramConflictError` | Ikki joyda polling ishlayapti | Bittasini o'chirish |

### Xavfsiz yuborish

```python
async def safe_send(bot, chat_id: int, text: str, reply_markup=None, **kwargs) -> bool:
    try:
        await bot.send_message(chat_id, text, reply_markup=reply_markup, **kwargs)
        return True
    except TelegramRetryAfter as exc:
        await asyncio.sleep(exc.retry_after)
        return await safe_send(bot, chat_id, text, reply_markup, **kwargs)
    except TelegramForbiddenError:
        logger.info("User %s blocked the bot", chat_id)
        return False
    except Exception as exc:
        logger.warning("send_message to %s failed: %s", chat_id, exc)
        return False


async def fan_out(bot, chat_ids, text, reply_markup=None, delay: float = 0.05):
    """Reklama tarqatish: sekundiga ~20 ta xabar — Telegram limitiga mos."""
    sent = failed = 0
    for chat_id in chat_ids:
        if await safe_send(bot, chat_id, text, reply_markup):
            sent += 1
        else:
            failed += 1
        await asyncio.sleep(delay)
    return sent, failed
```

### Telegram limitlari

| Limit | Qiymat |
|---|---|
| Bitta chatga | sekundiga **1** xabar |
| Umumiy | sekundiga **30** xabar |
| Guruhga | daqiqasiga **20** xabar |
| Xabar matni | **4096** belgi |
| Rasm izohi (caption) | **1024** belgi |
| `callback_data` | **64** bayt |
| Xabarni o'chirish | **48 soat** ichida |

Broadcast'da `sleep(0.05)` qo'ymasangiz, 100-chi xabardan keyin bot bloklanadi.

---

## 14. Testlash

### Nima uchun kerak

Bot 3 ta rol, 7 ta holat, 20 ta ekranga ega bo'lganda — har o'zgarishdan keyin
qo'lda tekshirish 20 daqiqa oladi va baribir biror narsa qolib ketadi.
Avtomatik testlar buni **2 soniyaga** tushiradi.

### G'oya: soxta transport

Aiogram'da tarmoq qatlami — `BaseSession`. Uni almashtiramiz: haqiqiy HTTP o'rniga
**chaqiruvlarni yozib boruvchi** soxta sessiya qo'yamiz. Bot buni sezmaydi ham.

```python
class MockedSession(BaseSession):
    def __init__(self):
        super().__init__()
        self.requests: list[TelegramMethod] = []

    async def make_request(self, bot, method, timeout=None):
        self.requests.append(method)        # ← chaqiruvni yozib olamiz
        return self._respond(bot, method)   # ← mahalliy javob qaytaramiz

    @property
    def texts(self) -> list[str]:
        return [v for r in self.requests
                for f in ("text", "caption")
                if isinstance(v := getattr(r, f, None), str)]

    def contains(self, needle: str) -> bool:
        return any(needle in t for t in self.texts)
```

**Nima uchun bu kuchli:** test **haqiqiy Dispatcher** orqali o'tadi — middleware'lar,
filtrlar, FSM, router tartibi — hammasi real. Faqat tarmoq soxta. Ya'ni test
"kod ishlayaptimi" emas, **"bot ishlayaptimi"** ni tekshiradi.

### To'liq sikl — bitta testda

```python
async def test_full_lifecycle(registered_client, admin_user, courier,
                              client_talk, admin_talk, courier_talk, shop):
    await fill_cart(client_talk, shop, qty=2)
    await client_talk.click(CartCB(action="checkout").pack())
    await client_talk.click(CheckoutCB(action="phone_ok").pack())
    await client_talk.send_event(location=Location(latitude=41.31, longitude=69.27))
    await client_talk.send("⏭ O'tkazib yuborish")
    await client_talk.click(CheckoutCB(action="payment", value="cash").pack())
    await client_talk.click(CheckoutCB(action="submit").pack())

    order = await Order.objects.afirst()
    assert order.status == OrderStatus.NEW

    session = await admin_talk.click(AdminCB(action="confirm", order_id=order.pk).pack())
    await order.arefresh_from_db()
    assert order.status == OrderStatus.CONFIRMED

    await courier_talk.click(CourierCB(action="take", order_id=order.pk).pack())
    await courier_talk.click(CourierCB(action="delivered", order_id=order.pk).pack())
    await client_talk.click(OrderCB(action="received", order_id=order.pk).pack())

    await order.arefresh_from_db()
    assert order.status == OrderStatus.COMPLETED
```

### Django + async testda 4 ta tuzoq

| Muammo | Yechim |
|---|---|
| `SynchronousOnlyOperation` test ichida | Django'ning async ORM metodlari: `aget`, `acreate`, `afirst`, `acount`, `asave`, `arefresh_from_db` |
| Handler bazadagi ma'lumotni ko'rmayapti | `@pytest.mark.django_db(transaction=True)` — `sync_to_async` boshqa oqimda ishlaydi |
| `Router is already attached` | Router'lar modul singleton. Dispatcher fixture'ini `scope="session"` qiling |
| Testlar "jim" — hech nima yuborilmayapti | Throttling middleware tashlab yuboryapti. `build_dispatcher(throttle_rate=0)` |

### Arxitektura testlari

Qatlam qoidalari hujjatda emas, **testda** yashashi kerak:

```python
def test_services_do_not_know_about_telegram():
    assert not offenders(sources("bot", "services"), r"\bimport aiogram|from aiogram\b")


def test_handlers_do_not_touch_the_orm_directly():
    assert not offenders(sources("bot", "handlers"), r"\.objects\.|sync_to_async")


def test_admin_and_courier_routers_come_before_client_routers(dp):
    order = [r.name for r in dp.sub_routers]
    assert order.index("errors") == 0
    first_client = min(i for i, name in enumerate(order) if name.startswith("client"))
    assert order.index("admin") < first_client
    assert order[-1] == "client-menu"      # fallback eng oxirida
```

**Nima uchun qimmatli:** router tartibi — botdagi eng jimgina buziladigan narsa.
Kimdir yangi router'ni noto'g'ri joyga qo'shsa, bot "sababsiz" ishlamay qoladi.
Test buni bir soniyada aytadi.

---

## 15. Ishga tushirish

### Webhook'ga o'tish

Handler kodi **umuman o'zgarmaydi**. Faqat ishga tushirish qismi:

```python
from aiohttp import web
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application

WEBHOOK_PATH = "/webhook"
BASE_URL = "https://bot.example.uz"
SECRET = os.getenv("WEBHOOK_SECRET")


async def on_startup(bot: Bot):
    await bot.set_webhook(f"{BASE_URL}{WEBHOOK_PATH}",
                          secret_token=SECRET, drop_pending_updates=True)


def main():
    dp = build_dispatcher()
    dp.startup.register(on_startup)

    app = web.Application()
    SimpleRequestHandler(dispatcher=dp, bot=bot, secret_token=SECRET) \
        .register(app, path=WEBHOOK_PATH)
    setup_application(app, dp, bot=bot)
    web.run_app(app, host="127.0.0.1", port=8080)
```

> `secret_token` ni **albatta** ishlating. Usiz webhook manzilingizni bilgan har kim
> soxta update yuborishi mumkin — "admin buyurtmani tasdiqladi" degan yolg'on so'rov ham.

### systemd

```ini
[Unit]
Description=Telegram bot
After=network.target postgresql.service

[Service]
Type=simple
User=botuser
WorkingDirectory=/srv/mybot
ExecStart=/srv/mybot/.venv/bin/python manage.py runbot
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now mybot
journalctl -u mybot -f          # jonli loglar
```

### Docker Compose

```yaml
services:
  web:                      # Django admin panel
    build: .
    command: gunicorn config.wsgi:application --bind 0.0.0.0:8000
    env_file: .env
    depends_on: [db]
    ports: ["8000:8000"]

  bot:                      # aiogram — bir xil image, boshqa buyruq
    build: .
    command: python manage.py runbot
    env_file: .env
    depends_on: [db, redis]
    restart: always

  db:
    image: postgres:17-alpine
    environment: {POSTGRES_DB: mybot, POSTGRES_PASSWORD: secret}
    volumes: ["pgdata:/var/lib/postgresql/data"]

  redis:
    image: redis:7-alpine

volumes: {pgdata: {}}
```

### Production ro'yxati

| ✅ Bajarilishi shart | ⚠️ Ko'p uchraydigan xatolar |
|---|---|
| `DEBUG=False`, `ALLOWED_HOSTS` aniq | Ikki joyda polling → `TelegramConflictError` |
| Yangi `SECRET_KEY` | `.env` git'ga tushib ketgan |
| SQLite → **PostgreSQL** | Broadcast'da `sleep` yo'q → flood ban |
| FSM → **RedisStorage** | `media/` uchun nginx sozlanmagan |
| `collectstatic` + nginx | Vaqt zonasi UTC qolgan → statistika noto'g'ri |
| Bazaning avtomatik zaxirasi | Migratsiyalar deploy'da ishlatilmagan |

```bash
git pull
pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
pytest -q
sudo systemctl restart mybot gunicorn
```

---

## 16. Universal retsept — istalgan bot uchun

> Bu bo'lim qo'llanmaning **yuragi**. Yuqoridagi hamma narsa vosita edi.
> Bu yerda esa — o'sha vositalarni **qanday tartibda** ishlatish kerakligi.
>
> Quyidagi 8 qadam yetkazib berish botiga ham, so'rovnoma botiga ham, navbat
> botiga ham bir xil ishlaydi.

### Qadam 1. Maqsadni bitta jumlada yozing

Kod yozishdan oldin daftar oling va **bitta jumla** yozing:

> "Bu bot **[kim]** ga **[nima]** qilishda yordam beradi."

| ✅ Yaxshi | ❌ Yomon |
|---|---|
| "Bu bot mijozga taom buyurtma qilishda yordam beradi" | "Bu bot hamma narsani qiladi" |
| "Bu bot talabaga dars jadvalini ko'rishda yordam beradi" | "Universitet uchun bot" |
| "Bu bot mijozga shifokorga navbat olishda yordam beradi" | "Klinika boti" |

Jumla yozilmasa — hali o'ylab bo'lmagansiz. Kod bu muammoni hal qilmaydi.

### Qadam 2. Rollarni sanang

Botdan **kim** foydalanadi? Odatda 1 dan 4 tagacha rol bo'ladi.

| Bot turi | Rollar |
|---|---|
| Yetkazib berish | mijoz · kuryer · admin |
| Navbat olish | bemor · shifokor · registrator |
| Do'kon | xaridor · sotuvchi |
| So'rovnoma | ishtirokchi · tashkilotchi |
| Qo'llab-quvvatlash | mijoz · operator · supervizor |

Har bir rol → alohida router papkasi: `handlers/client/`, `handlers/courier/`, `handlers/admin/`.

### Qadam 3. Ssenariylarni yozing

Har bir rol uchun **"men ... qilaman"** shaklida jumlalar yozing:

```
MIJOZ
  - men menyuni ko'raman
  - men mahsulotni savatga qo'shaman
  - men manzilimni yuboraman
  - men buyurtma holatini kuzataman
  - men buyurtmani qabul qilganimni tasdiqlayman

KURYER
  - men smenani ochaman
  - men bo'sh buyurtmalarni ko'raman
  - men buyurtmani o'zimga olaman
  - men yetkazganimni belgilayman

ADMIN
  - men yangi buyurtma haqida xabar olaman
  - men buyurtmani tasdiqlayman yoki bekor qilaman
  - men statistikani ko'raman
```

**Har bir jumla = kamida bitta handler.** Ro'yxat tugagach, siz botning
hajmini bilasiz.

### Qadam 4. Ekranlar xaritasini chizing

Qaysi ekrandan qaysisiga o'tiladi:

```
/start
  └─ Asosiy menyu
       ├─ 🍽 Menyu ──▶ Kategoriyalar ──▶ Mahsulotlar ──▶ Mahsulot kartasi
       ├─ 🧺 Savat ──▶ Checkout (FSM: telefon → manzil → izoh → to'lov → tasdiq)
       ├─ 📦 Buyurtmalarim ──▶ Buyurtma kartasi ──▶ [Qabul qildim]
       └─ 👤 Profil
```

Bu xarita to'g'ridan-to'g'ri klaviatura fayllariga aylanadi.

### Qadam 5. Ma'lumot modelini chizing

Har bir **ot** (mijoz, buyurtma, mahsulot) — ehtimol model. Har bir **bog'lanish** — FK.

```
TgUser ──1:1──▶ Cart ──1:N──▶ CartItem ──N:1──▶ Product ──N:1──▶ Category
   │
   └──1:N──▶ Order ──1:N──▶ OrderItem
                │
                └──1:N──▶ OrderStatusLog
```

Har bir model uchun o'zingizga uchta savol bering:

1. **Bu ma'lumot o'zgaradimi?** Agar tarixiy qiymat kerak bo'lsa — nusxasini saqlang
   (`OrderItem.unit_price`)
2. **Kim o'chira oladi?** `on_delete=CASCADE` (birga o'chsin) yoki `PROTECT`
   (o'chirishga yo'l qo'yma)
3. **Bu bo'yicha qidiriladimi?** Unda `db_index=True`

### Qadam 6. Kod yozish tartibi

Har bir funksiya uchun **doim bir xil** ketma-ketlik:

| # | Qatlam | Fayl | Savol |
|---|---|---|---|
| 1 | **Model** | `core/models.py` | Qanday ma'lumot saqlanadi? |
| 2 | **Migratsiya** | `makemigrations` + `migrate` | — |
| 3 | **Admin** | `core/admin.py` | Operator buni qanday boshqaradi? |
| 4 | **Servis** | `bot/services/` | Bazadan qanday olinadi/yoziladi? |
| 5 | **Matn** | `bot/texts.py` | Foydalanuvchi nimani o'qiydi? |
| 6 | **Klaviatura** | `bot/keyboards/` | Qanday tugmalar bo'ladi? |
| 7 | **State** | `bot/states/` | Ko'p qadamli bo'lsa — bosqichlar |
| 8 | **Handler** | `bot/handlers/` | Kim, qachon, nima qiladi? |
| 9 | **Event** | `bot/utils/events.py` | Boshqa rollarga xabar kerakmi? |
| 10 | **Test** | `tests/` | Bu ishlayotganini qanday isbotlayman? |

Pastdan yuqoriga (model → handler) yurish shart. Teskarisi — handler'dan
boshlash — chalkashlikka olib keladi.

### Qadam 7. Sinovdan o'tkazing

```bash
pytest -q                        # avtomatik testlar
python manage.py runbot          # o'zingiz Telegramda sinang
```

Har bir rol uchun **to'liq siklni bosib chiqing**. Rolni almashtirish uchun:

```bash
python manage.py setrole 123456789 courier
```

### Qadam 8. Ishga tushiring

Ketma-ketlik doim bir xil — birinchi marta ham, yuzinchi deploy'da ham:

| # | Nima qilinadi | Nima uchun |
|---|---|---|
| 1 | `.env` ni serverda to'ldiring | Token va sozlamalar koddan tashqarida bo'lishi kerak |
| 2 | `DEBUG=False`, yangi `SECRET_KEY` | `DEBUG=True` xatolik sahifasida butun sozlamangizni ko'rsatadi |
| 3 | SQLite → PostgreSQL | SQLite bir vaqtda bitta yozuvchini ko'taradi, bot + admin panel ikkita |
| 4 | MemoryStorage → RedisStorage | Restart'da foydalanuvchilar FSM'ning o'rtasida qolib ketmasin |
| 5 | `migrate` + `collectstatic` | Sxema va statik fayllar yangilansin |
| 6 | `pytest -q` | Buzilgan kod serverga chiqmasin |
| 7 | systemd yoki Docker | Bot yiqilsa — avtomatik qayta ko'tarilsin |
| 8 | Loglarni tekshiring | `journalctl -u mybot -f` |

```bash
git pull
pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
pytest -q
sudo systemctl restart mybot
```

**Birinchi ishga tushirishdan oldin** tayyorlikni tekshiring — bu loyihada shu
uchun alohida buyruq bor:

```bash
python manage.py botcheck
```

U token haqiqiyligini, migratsiyalarni, katalog bo'shligini, do'kon ochiqligini,
admin va kuryer borligini, webhook polling'ga xalaqit bermayotganini tekshiradi
va **har bir muammoga aniq yechim** yozib beradi:

```
  Katalog
  ──────────────────────────────────────────────
  ✅ Katalog: 6 kategoriya, 31 mahsulot
  ✅ Barcha 31 mahsulotda rasm bor
  ⚠️  Do'kon YOPIQ — mijozlar menyuni ocholmaydi
      → Admin panel → Do'kon sozlamalari → «Do'kon ochiq» belgilang

  Telegram
  ──────────────────────────────────────────────
  ✅ Bot topildi: @my_delivery_bot
  ❌ Webhook o'rnatilgan: https://old.example.uz/hook
      → Polling ishlamaydi. Yechim: python manage.py runbot --skip-updates
```

O'z botingizni yozganingizda shunga o'xshash tekshiruv buyrug'ini yozing —
u sizni o'nlab soatlik "nega ishlamayapti" dan qutqaradi.

To'liq production ro'yxati — [15-bo'limda](#15-ishga-tushirish).

---

### Retsept amalda: uchta boshqa bot

Xuddi shu 8 qadam butunlay boshqa botlarga qanday qo'llanishini ko'ring.

#### A. Navbat olish boti (klinika)

| Qadam | Natija |
|---|---|
| Maqsad | "Bu bot bemorga shifokorga navbat olishda yordam beradi" |
| Rollar | bemor · shifokor · registrator |
| Ssenariylar | bemor: yo'nalish tanlayman → shifokor tanlayman → kun/vaqt tanlayman → tasdiqlayman → eslatma olaman |
| Ekranlar | Menyu → Yo'nalishlar → Shifokorlar → Kalendar → Vaqt → Tasdiq |
| Modellar | `Specialty`, `Doctor`, `Slot`, `Appointment`, `TgUser` |
| FSM | `Booking.specialty → doctor → date → time → confirm` |
| Eventlar | `on_booked` → shifokorga xabar; `on_reminder` → bemorga 1 soat oldin |
| Nozik joy | **Bitta slot ikki kishiga berilmasin** → shartli `update()` (12-bo'lim) |

#### B. So'rovnoma / test boti

| Qadam | Natija |
|---|---|
| Maqsad | "Bu bot o'qituvchiga talabalar bilimini tekshirishda yordam beradi" |
| Rollar | talaba · o'qituvchi |
| Ssenariylar | talaba: testni boshlayman → savollarga javob beraman → natijamni ko'raman |
| Ekranlar | Menyu → Testlar → Savol (inline variantlar) → Natija |
| Modellar | `Quiz`, `Question`, `Choice`, `Attempt`, `Answer` |
| FSM | Kerak emas — joriy savol `Attempt` da saqlanadi |
| Nozik joy | Javob tugmasi bosilgach `edit_message_text` bilan keyingi savolga o'tish — chat toza qoladi |

#### C. Qo'llab-quvvatlash (support) boti

| Qadam | Natija |
|---|---|
| Maqsad | "Bu bot mijozga operatorga murojaat qilishda yordam beradi" |
| Rollar | mijoz · operator · supervizor |
| Ssenariylar | mijoz: murojaat yozaman → javob olaman; operator: murojaatni olaman → javob beraman |
| Ekranlar | Menyu → Murojaat yozish (FSM) → Mening murojaatlarim |
| Modellar | `Ticket`, `TicketMessage`, `TgUser` |
| FSM | `NewTicket.subject → body → attachment` |
| Eventlar | `on_ticket_created` → bo'sh operatorlarga; `on_operator_replied` → mijozga |
| Nozik joy | Operator javobi mijozga **bot nomidan** boradi — `copy_message` yoki matn ko'chirish |

**Xulosa:** modellar, matnlar va ekranlar o'zgaradi. **Struktura — bir xil.**

---

## 17. Tuzoqlar — oldindan bilib qo'ying

Bularning har biri amaliyotda soatlab vaqt oladi. Oldindan bilsangiz — bir daqiqa.

| # | Muammo | Sabab | Yechim |
|---|---|---|---|
| 1 | `/start` ishlamayapti | Yuqorida `@dp.message()` (filtrsiz) handler turibdi | Filtrsiz handler **eng oxirida** bo'lsin |
| 2 | Admin buyrug'i user handler'ga tushmoqda | Router tartibi noto'g'ri | Admin router'ini **oldin** ulang |
| 3 | Tugmada soat aylanaveradi | `call.answer()` chaqirilmagan | Har bir callback handler'da chaqiring |
| 4 | «Lokatsiya yuborish» ishlamaydi | Desktop Telegram lokatsiya yubora olmaydi | Matnli muqobil bering, oldindan ogohlantiring |
| 5 | `SynchronousOnlyOperation` | Async ichida sinxron ORM | `sync_to_async` bilan o'rang |
| 6 | `SynchronousOnlyOperation` — servis ichida emas, handler'da | Lazy FK (`order.user.name`) | `select_related` + `dict` qaytarish |
| 7 | Xabar yuborilmayapti, `TelegramBadRequest` | Ismda `<` yoki `&` bor | `html.escape()` yoki `hbold()` |
| 8 | Uzun matn yuborilmayapti | 4096 belgi limiti | Bo'lib yuboring |
| 9 | `callback_data` xatosi | 64 baytdan oshgan | `CallbackData` factory, qisqa prefiks |
| 10 | 100-chi xabardan keyin ban | Broadcast'da pauza yo'q | `await asyncio.sleep(0.05)` |
| 11 | `TelegramConflictError` | Ikki joyda polling ishlayapti | Eskisini o'chiring |
| 12 | Bot restartdan keyin FSM'ni unutdi | `MemoryStorage` | Production'da `RedisStorage` |
| 13 | Foydalanuvchi FSM'da qamalib qoldi | `/cancel` yo'q yoki pastda | Global cancel, **eng birinchi** router'da |
| 14 | Tugma yorlig'i ism/manzil bo'lib saqlandi | Matn filtri yorliqni ham qabul qildi | `is_button_label()` bilan tekshiring |
| 15 | Rasm admin panelda 404 | `DEBUG` da media URL sozlanmagan | `urlpatterns += static(settings.MEDIA_URL, ...)` |
| 16 | Statistika noto'g'ri | Vaqt zonasi UTC | `TIME_ZONE = "Asia/Tashkent"`, `USE_TZ = True` |
| 17 | Eski narx bilan chek chiqdi | Narx nusxalanmagan | `OrderItem.unit_price` snapshot |
| 18 | Ikki kuryer bitta buyurtmani oldi | Python'da `if` bilan tekshirilgan | Shartli `update()` — SQL ichida |
| 19 | `Unclosed client session` | Xato paytida sessiya yopilmadi | `try/finally` butun blokni o'rasin |
| 20 | Test hech nima ko'rmayapti | Throttling middleware bloklayapti | Testda `throttle_rate=0` |

---

## 18. Mashqlar

Loyihani ochib, quyidagilarni **o'zingiz** qo'shing. Har biridan keyin `pytest` ishlating.

### 🟢 1-daraja — bir necha qator

- Mahsulot kartasiga **«❤️ Sevimlilarga»** tugmasini qo'shing
- Buyurtma kartasida **bosqich indikatori** chiqaring: 🟢🟢⚪️⚪️⚪️
- `/random` buyrug'i — tasodifiy mahsulot tavsiya qilsin
- Savatga «🗑 Hammasini o'chirish» tasdiqlash oynasini qo'shing

### 🟡 2-daraja — yangi model + oqim

- **Promokod** tizimi: `Promo` modeli, foiz yoki summa chegirma, amal qilish muddati,
  ishlatilish limiti. Checkout'ga yangi qadam qo'shing
- Buyurtma yakunlangach **1–5 yulduz baho** so'rash, kuryer reytingini hisoblash
- Katalogda **qidiruv**: `inline_query` orqali

### 🟠 3-daraja — arxitekturaga tegadi

- **Ikki tilli interfeys** (uz/ru): `texts.py` ni lug'atga aylantiring, tilni
  `TgUser.language` dan oling, middleware orqali `i18n` soling
- **Yetkazish narxini masofaga qarab** hisoblang (do'kon koordinatasidan
  Haversine formulasi bilan)
- Kuryerga **«Yaqin buyurtmalar»** — o'z lokatsiyasiga eng yaqinlarini ko'rsatish

### 🔴 4-daraja — production darajasi

- **Click / Payme** orqali onlayn to'lov (`pre_checkout_query`)
- **Webhook** ga o'tkazish + Docker Compose bilan deploy
- **Analitika paneli**: Django admin ichida grafik (kunlik tushum, konversiya)
- Har bir yangi funksiya uchun **test** yozing — qamrov pasaymasin

---

## Xotirada qolsin — 10 ta asosiy qoida

| # | Qoida | Nima uchun |
|---|---|---|
| 1 | **Tordan kengga** | Birinchi mos kelgan handler g'olib. Admin router'i doim yuqorida |
| 2 | **`call.answer()` ni unutmang** | Aks holda foydalanuvchi soatni ko'radi va bot qotgandek tuyuladi |
| 3 | **`CallbackData` factory** | Qo'lda satr yig'ish — tip xatosi va 64 bayt muammosi |
| 4 | **FSM'dan chiqish yo'li** | `/cancel` global va eng yuqorida. Foydalanuvchi qamalib qolmasin |
| 5 | **Servis `dict` qaytarsin** | Jonli ORM obyekti async'da lazy FK bilan portlaydi |
| 6 | **Poyga holatini SQL'da yeching** | Python'dagi `if` kech qoladi. Shartli `update()` |
| 7 | **Narxni nusxalang** | Buyurtma tarixi keyingi o'zgarishlardan ta'sirlanmasin |
| 8 | **Har doim `safe_send`** | Bitta bloklagan foydalanuvchi butun broadcast'ni to'xtatmasin |
| 9 | **Matnlar bitta faylda** | Tarjima, tahrir, brend o'zgarishi — bir joydan |
| 10 | **Test yozing** | 3 rol × 7 holat qo'lda tekshirilmaydi. 2 soniyada tekshiriladi |

---

## Foydali havolalar

| Manba | Havola |
|---|---|
| Aiogram hujjati | https://docs.aiogram.dev |
| Telegram Bot API | https://core.telegram.org/bots/api |
| Django hujjati | https://docs.djangoproject.com |
| Bot yaratish | https://t.me/BotFather |
| O'z ID'ingizni bilish | https://t.me/userinfobot |

---

*Bilim kod yozganda mustahkamlanadi. Loyihani oching, biror funksiyani buzing,
tuzating, keyin yangisini qo'shing — eng tez o'rganish yo'li shu.*
