# 9-dars — Rollar va middleware

| | |
|---|---|
| **Davomiyligi** | 90 daqiqa |
| **Oldindan kerak** | 8-dars tugagan bo'lsin |
| **Tayyor kod** | `darslar/9-dars/` — 16/16 sinovdan o'tgan |
| **Oldingi darsdan farqi** | Bot endi "kim gaplashayotganini" biladi va ruxsatni tekshiradi |

## Maqsad

Bir xil bot uch xil odamga uch xil ko'rinsin: mijoz, kuryer, admin.

## Vazifalar — dars oxirida o'quvchi buni qila oladi

- [ ] `TextChoices` bilan rol maydonini qo'shadi
- [ ] Middleware yozadi va `data["user"]` orqali handler'ga uzatadi
- [ ] `Filter` sinfini yozib, router darajasida qo'llaydi
- [ ] Throttling middleware yozadi va ulash tartibini asoslaydi
- [ ] `Update` va `Message` farqini middleware ichida tushuntirib beradi

## Yangi tushunchalar

`BaseMiddleware` · outer middleware · `data` lug'ati · dependency injection ·
`Filter` sinfi · `router.message.filter()` · throttling · `event.event` ·
management command

## Yaratiladigan / o'zgaradigan fayllar

```
mening_botim/
├── middlewares.py            ← YANGI: AuthMiddleware, ThrottlingMiddleware
├── filters.py                ← YANGI: RoleFilter, IsAdmin, IsCourier
├── handlers/admin.py         ← YANGI: admin paneli (hozircha oddiy)
├── handlers/courier.py       ← YANGI: kuryer paneli (hozircha oddiy)
├── shop/models.py            ← Role + rol, bloklangan, smenada maydonlari
├── shop/admin.py             ← rol ustuni va action'lar
├── keyboards.py              ← menyu rolga qarab o'zgaradi
├── services.py               ← user_olish rolni ham qaytaradi
├── config/settings.py        ← ADMIN_IDS
└── shop/management/commands/setrole.py   ← YANGI
```

---

## 1-qism. Muammoni ko'rsating (10 daqiqa)

Doskaga yozing — har bir handler'da shu takrorlanishi kerak bo'lardi:

```python
user = await services.user_olish(message.from_user.id, ...)
if user["bloklangan"]:
    return
if user["rol"] != "admin":
    return
```

**So'rang:**

> "20 ta handler bor. Har birida shu uch qatorni yozamizmi? Va bittasida
> unutsak nima bo'ladi?"

Javob: xavfsizlik teshigi. Va uni hech kim sezmaydi.

**Yechim:** middleware — har bir update yo'lida turadigan qatlam.

### Doskaga chizing

```
Telegram Update → [Throttling] → [Auth] → Filtrlar → Handler
                       ↓             ↓
                 tez bosishni   foydalanuvchini
                 to'xtatadi     bazadan oladi
```

---

## 2-qism. Rol maydoni (15 daqiqa)

`shop/models.py`:

```python
class Role(models.TextChoices):
    MIJOZ = "mijoz", "Mijoz"
    KURYER = "kuryer", "Kuryer"
    ADMIN = "admin", "Admin"


class TgUser(models.Model):
    telegram_id = models.BigIntegerField("Telegram ID", unique=True, db_index=True)
    ism = models.CharField("Ism", max_length=255)
    telefon = models.CharField("Telefon", max_length=32, blank=True, default="")
    rol = models.CharField("Rol", max_length=16, choices=Role.choices, default=Role.MIJOZ)
    bloklangan = models.BooleanField("Bloklangan", default=False)
    smenada = models.BooleanField("Smenada", default=False)
    yaratilgan = models.DateTimeField("Ro'yxatdan o'tgan", auto_now_add=True)
```

```bash
python manage.py makemigrations shop
python manage.py migrate
```

### Muhim qaror — tushuntiring

> "Rol **bazada** saqlanadi, kodda emas. `.env` dagi `ADMIN_IDS` faqat
> **birinchi adminni urug'lantirish** uchun. Shunda yangi kuryerni admin
> paneldan bir bosishda qo'shasiz — kodga tegmasdan, qayta deploy qilmasdan."

`config/settings.py`:

```python
BOT_TOKEN = os.getenv('BOT_TOKEN', '')
ADMIN_IDS = [int(x) for x in os.getenv('ADMIN_IDS', '').replace(' ', '').split(',') if x]
```

### Buyruq ham yozamiz

`shop/management/commands/setrole.py`:

```python
class Command(BaseCommand):
    help = "python manage.py setrole 123456789 kuryer"

    def add_arguments(self, parser):
        parser.add_argument("telegram_id", type=int)
        parser.add_argument("rol", choices=[r.value for r in Role])

    def handle(self, *args, **options):
        user = TgUser.objects.filter(telegram_id=options["telegram_id"]).first()
        if not user:
            raise CommandError("Bunday foydalanuvchi topilmadi. Avval botga /start yuborsin.")
        user.rol = options["rol"]
        user.save(update_fields=["rol"])
        self.stdout.write(self.style.SUCCESS(f"{user.ism} -> {user.get_rol_display()}"))
```

---

## 3-qism. Auth middleware (25 daqiqa)

`middlewares.py`:

```python
class AuthMiddleware(BaseMiddleware):
    async def __call__(self, handler, event: TelegramObject, data: dict):
        tg_user = data.get("event_from_user")
        if tg_user is None or tg_user.is_bot:
            return await handler(event, data)

        user = await services.user_olish(tg_user.id, tg_user.full_name)
        if user["bloklangan"]:
            await self._rad_etish(event)
            return None                      # ← handler CHAQIRILMAYDI

        data["user"] = user                  # ← handler argumenti bo'ladi
        return await handler(event, data)
```

### Uchta narsani ta'kidlang

**1. `data["user"] = user`** — bundan keyin har qanday handler shunday yozadi:

```python
async def biror_handler(message: Message, user: dict):    # ← o'zi keladi
    ...
```

> "Bu — **dependency injection**. Django'dagi `request.user` ga o'xshaydi.
> Aiogram argument nomiga qarab `data` lug'atidan qiymatni topadi."

**2. `return None`** — handler umuman chaqirilmaydi. Bloklangan odam botga kira olmaydi.

**3. TUZOQ — buni albatta ko'rsating:**

```python
@staticmethod
async def _rad_etish(event: TelegramObject) -> None:
    target = event.event if isinstance(event, Update) else event    # ← MUHIM
    if isinstance(target, Message):
        await target.answer(BLOKLANGAN)
    elif isinstance(target, CallbackQuery):
        await target.answer(BLOKLANGAN, show_alert=True)
```

> "`dp.update.middleware()` ga ulangan middleware `event` sifatida **`Update`**
> oladi, `Message` emas. Ya'ni `isinstance(event, Message)` **hech qachon**
> `True` bo'lmaydi va kodingiz jimgina ishlamay qo'yadi.
>
> Xato ham chiqmaydi, bot ham yiqilmaydi — shunchaki bloklangan odamga hech nima
> yozilmaydi. Bunday xatolarni topish eng qiyin."

**Sinab ko'rsating:** `event.event` ni olib tashlang, foydalanuvchini bloklang —
u hech qanday xabar olmaydi.

### `services.py` da rol qaytariladi

```python
def _user_dict(u: TgUser) -> dict:
    return {"id": u.pk, "telegram_id": u.telegram_id, "ism": u.ism,
            "telefon": u.telefon, "rol": u.rol,
            "bloklangan": u.bloklangan, "smenada": u.smenada}


@sync_to_async
def user_olish(telegram_id: int, ism: str) -> dict:
    rol = Role.ADMIN if telegram_id in settings.ADMIN_IDS else Role.MIJOZ
    user, _ = TgUser.objects.get_or_create(
        telegram_id=telegram_id, defaults={"ism": ism[:255], "rol": rol})

    if telegram_id in settings.ADMIN_IDS and user.rol != Role.ADMIN:
        user.rol = Role.ADMIN
        user.save(update_fields=["rol"])

    Cart.objects.get_or_create(user=user)
    return _user_dict(user)
```

---

## 4-qism. Throttling (15 daqiqa)

```python
class ThrottlingMiddleware(BaseMiddleware):
    def __init__(self, rate: float = 0.35):
        self.rate = rate
        self._korilgan: dict[int, float] = {}

    async def __call__(self, handler, event, data: dict):
        tg_user = data.get("event_from_user")
        if tg_user is None:
            return await handler(event, data)

        hozir = time.monotonic()
        if hozir - self._korilgan.get(tg_user.id, 0.0) < self.rate:
            target = event.event if isinstance(event, Update) else event
            if isinstance(target, CallbackQuery):
                await target.answer("⏳ Sekinroq…")
            return None

        self._korilgan[tg_user.id] = hozir
        return await handler(event, data)
```

### Ulash tartibi — muhim

`shop/management/commands/runbot.py`:

```python
def dispatcher_yasash(throttle_rate: float = 0.35) -> Dispatcher:
    dp = Dispatcher(storage=MemoryStorage())
    if throttle_rate > 0:
        dp.update.middleware(ThrottlingMiddleware(rate=throttle_rate))   # avval
    dp.update.middleware(AuthMiddleware())                               # keyin
    register(dp)
    return dp
```

**So'rang:** "Nima uchun throttling birinchi?"

> "Throttling — arzon tekshiruv, xotiradagi lug'at. Auth esa **bazaga so'rov**.
> Flood paytida throttling birinchi tursa, bazaga umuman bormaymiz. Teskarisi
> bo'lsa, har bir spam xabar uchun SQL so'rov ketadi."

**`throttle_rate` parametri nima uchun** — 12-darsda ko'rasiz: testlar update'larni
bir zumda yuboradi va throttling ularni tashlab yuboradi. Testda `throttle_rate=0`
beriladi.

---

## 5-qism. Filtrlar va router qulfi (20 daqiqa)

`filters.py`:

```python
class RoleFilter(Filter):
    def __init__(self, *rollar: str):
        self.rollar = set(rollar)

    async def __call__(self, event: TelegramObject, user: dict | None = None) -> bool:
        return bool(user) and user["rol"] in self.rollar


class IsAdmin(RoleFilter):
    def __init__(self):
        super().__init__(Role.ADMIN)


class IsCourier(RoleFilter):
    """Adminlar kuryer bo'limidan ham foydalana oladi."""
    def __init__(self):
        super().__init__(Role.KURYER, Role.ADMIN)
```

> "`user` argumenti qayerdan keldi? Middleware solgan `data['user']` dan.
> Filtr ham xuddi handler kabi ularni oladi."

### Router darajasida qulflash

`handlers/admin.py`:

```python
router = Router(name="admin")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


@router.message(F.text == kb.BTN_ADMIN, StateFilter(None))
async def panel(message: Message):
    statistika = await services.admin_statistika()
    await message.answer(f"⚙️ <b>Admin panel</b>\n\n"
                         f"🆕 Yangi buyurtmalar: <b>{statistika['yangi']}</b>\n...")
```

> "Endi bu router'ga **yangi handler qo'shsangiz ham** ruxsat tekshiruvi
> avtomatik ishlaydi. Uni unutish **imkonsiz**. Xavfsizlik bitta joyga jamlandi."

### Menyu rolga qarab

`keyboards.py`:

```python
def bosh_menyu(rol: str = "mijoz", savatda: int = 0) -> ReplyKeyboardMarkup:
    kb = ReplyKeyboardBuilder()
    savat_matni = f"{BTN_SAVAT} ({savatda})" if savatda else BTN_SAVAT
    kb.row(KeyboardButton(text=BTN_MENYU), KeyboardButton(text=savat_matni))
    kb.row(KeyboardButton(text=BTN_BUYURTMALAR), KeyboardButton(text=BTN_PROFIL))
    if rol == "kuryer":
        kb.row(KeyboardButton(text=BTN_KURYER))
    elif rol == "admin":
        kb.row(KeyboardButton(text=BTN_ADMIN), KeyboardButton(text=BTN_KURYER))
    return kb.as_markup(resize_keyboard=True)
```

---

## 6-qism. Namoyish (5 daqiqa)

Uchta akkaunt bilan (yoki `setrole` bilan rollarni almashtirib):

| Kim | `/start` da nima ko'radi |
|---|---|
| Mijoz | Menyu, Savat, Buyurtmalarim, Profil |
| Kuryer | + 🛵 Kuryer paneli |
| Admin | + ⚙️ Admin panel + 🛵 Kuryer paneli |

**Eng muhim sinov:** mijoz akkauntidan `⚙️ Admin panel` deb **yozing**
(tugmasiz). Hech nima bo'lmaydi — router filtri to'sib qo'yadi.

```bash
python manage.py setrole 123456789 kuryer
```

Keyin kuryer akkauntida `/start` — panel paydo bo'ldi.

---

## Dars natijasi

| Amal | Natija |
|---|---|
| Har qanday xabar | Foydalanuvchi bazadan olinadi, `data["user"]` ga solinadi |
| Mijoz admin panelga urinadi | Hech nima bo'lmaydi |
| Admin kuryer paneliga kiradi | Ishlaydi (`IsCourier` adminni ham qabul qiladi) |
| Bloklangan foydalanuvchi | «Siz bloklangansiz» |
| Tugmani tez-tez bosish | «⏳ Sekinroq…» |

Tayyor kod: `darslar/9-dars/`

---

## Uy vazifasi

1. `LoggingMiddleware` yozing — har bir handler qancha vaqt ishlaganini logga yozsin
2. `IsRegistered` filtri — telefoni yo'q foydalanuvchini ro'yxatdan o'tishga yo'naltirsin
3. Throttling'ni `rate=2.0` qiling va tugmalarni tez bosib ko'ring
4. Admin panelga «👥 Foydalanuvchilar» bo'limini qo'shing — oxirgi 10 tasini ko'rsatsin

---

## Tez-tez chiqadigan xatolar

| Xato | Sabab | Yechim |
|---|---|---|
| `user` argumenti kelmayapti | Middleware ulanmagan | `dp.update.middleware(AuthMiddleware())` |
| Bloklanganga xabar bormaydi | `event` — `Update`, `Message` emas | `event.event` orqali oching |
| Admin router ishlamayapti | Router tartibi | Admin router `common` dan **oldin** |
| Filtr doim `False` | `user` argumenti nomlanishi boshqa | Middleware'dagi kalit bilan bir xil bo'lsin |
| `TypeError: bosh_menyu() takes 1 positional` | Eski chaqiruv qolgan | `bosh_menyu(user["rol"], dona)` |
| Testlar "jim" | Throttling bloklayapti | `dispatcher_yasash(throttle_rate=0)` |
