# 2-dars — Reply klaviatura va menyu

| | |
|---|---|
| **Davomiyligi** | 70 daqiqa |
| **Oldindan kerak** | 1-dars tugagan bo'lsin |
| **Tayyor kod** | `darslar/2-dars/` |
| **Oldingi darsdan farqi** | Tugmalar qo'shildi, ma'lumot alohida faylga chiqdi |

## Maqsad

Foydalanuvchi buyruq yodlab o'tirmasin — pastda doimiy tugmalar chiqsin va menyu ko'rinsin.

## Vazifalar — dars oxirida o'quvchi buni qila oladi

- [ ] Reply klaviatura yasaydi va `/start` da ko'rsatadi
- [ ] Tugma bosilganda **oddiy matn** kelishini tushuntirib bera oladi
- [ ] `F.text == "..."` filtri bilan tugmani ushlaydi
- [ ] Ma'lumotni `data.py` ga ajratib saqlaydi va import qiladi
- [ ] Fallback handler yozadi va uni to'g'ri joyga qo'yadi

## Yangi tushunchalar

`ReplyKeyboardBuilder` · `KeyboardButton` · `reply_markup` · `resize_keyboard` ·
`F.text == ...` · ma'lumotni koddan ajratish · fallback handler

## Yaratiladigan fayllar

```
mening_botim/
├── main.py          ← handler'lar va klaviatura
├── data.py          ← YANGI: mahsulotlar ro'yxati
├── .env
└── .gitignore
```

> **Diqqat.** Bu dars 1-darsning davomi emas, **to'liq loyiha**. O'quvchi xohlasa
> 1-darsdagi `main.py` ni davom ettiradi, xohlasa `darslar/2-dars/` papkasidan
> nusxa olib boshlaydi — ikkalasi ham ishlaydi.

---
## Dars maqsadi

1. Tugma bosilganda aslida nima yuborilishini tushunish
2. Ma'lumotni koddan **ajratib** saqlashni o'rganish
3. Bir nechta handler'ni tartib bilan joylashtirish

---

## 1-qism. Muammoni ko'rsating (5 daqiqa)

Botni oching va so'rang:

> "Kecha botimiz ishladi. Lekin foydalanuvchi qanday biladi — nima yozish kerakligini? Har safar `/help` yozib, buyruqlarni eslab qolishi kerakmi?"

Javob: yo'q. **Tugma qo'yamiz.**

Telegram'da ikki xil tugma bor. Bugun birinchisini o'rganamiz.

| Tur | Qayerda chiqadi | Bosilganda |
|---|---|---|
| **Reply** | Klaviatura o'rnida, pastda | **Oddiy matn xabari** yuboradi |
| **Inline** | Xabarning ostida | Maxsus signal yuboradi (3-darsda) |

**Eng muhim jumla — doskaga yozing:**

```
Reply tugma bosilganda — oddiy MATN keladi.
Ya'ni "🍽 Menyu" tugmasi = foydalanuvchi "🍽 Menyu" deb yozgani.
```

---

## 2-qism. Ma'lumotni ajratamiz (10 daqiqa)

### Nima uchun alohida fayl

So'rang:

> "Mahsulotlar ro'yxatini qayerga yozamiz?"

Ko'pchilik "handler ichiga" deydi. Shu paytda tushuntiring:

> "Agar mahsulotni handler ichiga yozsak, narx o'zgarganda handler'ni ochib, kod orasidan qidirib topib, tuzatishimiz kerak bo'ladi. Ma'lumot va mantiq — **ikki xil narsa**, ularni aralashtirmaymiz."

### `data.py` faylini yarating

```bash
touch data.py
```

Ichiga:

```python
CATEGORIES = {
    "burger": {
        "nom": "🍔 Burgerlar",
        "mahsulotlar": [
            {"id": 1, "nom": "Klassik burger", "narx": 32000, "tavsif": "Mol go'shti, pishloq, pomidor"},
            {"id": 2, "nom": "Chizburger", "narx": 38000, "tavsif": "Ikki qavat cheddar"},
            {"id": 3, "nom": "Double burger", "narx": 52000, "tavsif": "Ikkita kotlet, bekon"},
        ],
    },
    "pizza": {
        "nom": "🍕 Pitsalar",
        "mahsulotlar": [
            {"id": 4, "nom": "Margarita", "narx": 65000, "tavsif": "Mozzarella, rayhon"},
            {"id": 5, "nom": "Pepperoni", "narx": 85000, "tavsif": "Achchiq kolbasa"},
        ],
    },
    "ichimlik": {
        "nom": "🥤 Ichimliklar",
        "mahsulotlar": [
            {"id": 6, "nom": "Coca-Cola 0.5", "narx": 12000, "tavsif": "Sovutilgan"},
            {"id": 7, "nom": "Suv 0.5", "narx": 5000, "tavsif": "Gazsiz"},
        ],
    },
}


def narx(son: int) -> str:
    """32000 -> '32 000 so'm'"""
    return f"{son:,}".replace(",", " ") + " so'm"


def mahsulot_top(mahsulot_id: int) -> dict | None:
    for kategoriya in CATEGORIES.values():
        for m in kategoriya["mahsulotlar"]:
            if m["id"] == mahsulot_id:
                return m
    return None
```

### Shu joyda muhim gapni ayting

> "Hozir bu oddiy Python lug'ati. **6-darsda uni Django modeliga aylantiramiz** va admin paneldan boshqaradigan bo'lamiz. Hozircha shunday — chunki bir vaqtda ikkita yangi narsani o'rganib bo'lmaydi."

### `narx()` funksiyasini tushuntiring

```python
f"{32000:,}"                        # '32,000'   ← vergul bilan
f"{32000:,}".replace(",", " ")      # '32 000'   ← bo'shliq bilan
```

`,` — Python'ning ichki formatlash belgisi. Uni bo'shliqqa almashtiramiz, chunki bizda shunday yoziladi.

---

## 3-qism. Klaviatura yasaymiz (20 daqiqa)

### `main.py` ni yangilang

Yuqoriga importlar:

```python
from aiogram.types import KeyboardButton, Message, ReplyKeyboardMarkup
from aiogram.utils.keyboard import ReplyKeyboardBuilder

from data import CATEGORIES, narx
```

Tugma matnlarini **o'zgaruvchiga** oling:

```python
BTN_MENYU = "🍽 Menyu"
BTN_SAVAT = "🧺 Savat"
BTN_PROFIL = "👤 Profil"
BTN_YORDAM = "ℹ️ Yordam"
```

**Nima uchun o'zgaruvchi** — so'rang, keyin javob bering:

> "Tugma matni ikki joyda kerak: klaviatura yasaganda va handler filtri yozganda. Agar ikkovini qo'lda yozsak, birini o'zgartirib ikkinchisini unutamiz — tugma ishlamay qoladi va sabab topilmaydi. O'zgaruvchida esa bitta joydan o'zgaradi."

### Klaviatura funksiyasi

```python
def bosh_menyu() -> ReplyKeyboardMarkup:
    kb = ReplyKeyboardBuilder()
    kb.row(KeyboardButton(text=BTN_MENYU), KeyboardButton(text=BTN_SAVAT))
    kb.row(KeyboardButton(text=BTN_PROFIL), KeyboardButton(text=BTN_YORDAM))
    return kb.as_markup(resize_keyboard=True, input_field_placeholder="Bo'limni tanlang…")
```

| Element | Nima qiladi |
|---|---|
| `ReplyKeyboardBuilder()` | Klaviatura yasovchi. Tugmalarni qatorlarga joylaydi |
| `kb.row(a, b)` | Bitta qatorga ikkita tugma |
| `resize_keyboard=True` | Tugmalar ixcham bo'ladi. **Qo'ymasangiz — ekranning yarmini egallaydi** |
| `input_field_placeholder` | Yozish maydonidagi kulrang maslahat |

> **Sinab ko'rsating:** `resize_keyboard=True` ni olib tashlang va ishga tushiring. Tugmalar ulkan bo'lib ketadi. Keyin qaytaring.

### `/start` ni yangilang

```python
@dp.message(CommandStart())
async def start(message: Message):
    await message.answer(
        f"Salom, <b>{message.from_user.full_name}</b>!\n\nQuyidagi menyudan tanlang 👇",
        reply_markup=bosh_menyu(),
    )
```

Yangi narsa — `reply_markup=`. Ishga tushiring, `/start` yozing. **Pastda tugmalar paydo bo'ldi.**

---

## 4-qism. Tugmalarga handler (20 daqiqa)

Endi eng muhim tushuncha amalda ko'rinadi.

```python
@dp.message(F.text == BTN_MENYU)
async def menyu(message: Message):
    qatorlar = []
    for kalit, kategoriya in CATEGORIES.items():
        qatorlar.append(f"\n<b>{kategoriya['nom']}</b>")
        for m in kategoriya["mahsulotlar"]:
            qatorlar.append(f"  • {m['nom']} — {narx(m['narx'])}")
    await message.answer("\n".join(qatorlar))
```

**To'xtang va so'rang:**

> "`F.text == BTN_MENYU` nimani anglatadi?"

Javob: "Agar kelgan xabarning matni aynan `🍽 Menyu` bo'lsa."

> "Ya'ni biz tugmani emas, **matnni** ushlayapmiz. Chunki tugma bosilganda oddiy matn keladi. Tugma — bu shunchaki foydalanuvchiga yozishni osonlashtiradigan narsa."

**Isbot:** botga qo'lda `🍽 Menyu` deb yozing (tugmani bosmasdan, emoji bilan). Xuddi shunday ishlaydi.

### Qolgan tugmalar

```python
@dp.message(F.text == BTN_SAVAT)
async def savat(message: Message):
    await message.answer("🧺 Savatingiz bo'sh.\n\n<i>Savatni 4-darsda yozamiz.</i>")


@dp.message(F.text == BTN_PROFIL)
async def profil(message: Message):
    u = message.from_user
    await message.answer(
        f"👤 <b>Profil</b>\n\n"
        f"Ism: <b>{u.full_name}</b>\n"
        f"Username: @{u.username or '—'}\n"
        f"ID: <code>{u.id}</code>"
    )


@dp.message(F.text == BTN_YORDAM)
async def yordam(message: Message):
    await message.answer("Menyudan tanlang yoki /start yozing.")
```

`u.username or '—'` — agar username yo'q bo'lsa (`None`), chiziqcha qo'yadi. Aks holda `@None` chiqadi.

### Fallback — eng oxirida

```python
@dp.message(F.text)
async def boshqa(message: Message):
    await message.answer("Tushunmadim. Menyudan tanlang 👇", reply_markup=bosh_menyu())
```

**1-darsdagi qoidani eslating:**

> "Bu handler `F.text` — ya'ni har qanday matnni ushlaydi. Shuning uchun u **eng oxirida** turishi shart. Yuqoriga qo'ysangiz, hech qaysi tugma ishlamaydi."

Xohlasangiz yana ataylab ko'chirib, buzilganini ko'rsating.

---

## 5-qism. ID ni ko'rsating (5 daqiqa)

`👤 Profil` tugmasini bosing — `ID: 792779122` kabi raqam chiqadi.

**Ayting:**

> "Bu raqamni eslab qoling. Har bir Telegram foydalanuvchisining o'z raqami bor va u hech qachon o'zgarmaydi. **9-darsda** aynan shu raqam orqali 'bu odam admin' yoki 'bu odam kuryer' deb belgilaymiz."

---

## Dars natijasi

| Foydalanuvchi | Bot |
|---|---|
| `/start` | Salom + 4 ta tugmali menyu |
| `🍽 Menyu` | Kategoriya bo'yicha mahsulotlar ro'yxati |
| `👤 Profil` | Ism, username, ID |
| `qwerty` | "Tushunmadim" + menyu |

Tayyor kod: `darslar/2-dars/`

---

## Uy vazifasi

1. `data.py` ga **to'rtinchi kategoriya** qo'shing (masalan `🍰 Shirinliklar`) — 3 ta mahsulot bilan
2. Menyuga `📞 Aloqa` tugmasini qo'shing — telefon va manzil chiqarsin
3. Profilda yana bitta qator chiqarsin: foydalanuvchi tili (`u.language_code`)
4. `narx()` funksiyasini shunday o'zgartiring: 1000 dan kichik son uchun ham to'g'ri ishlasin

---

## Tez-tez chiqadigan xatolar

| Xato | Sabab | Yechim |
|---|---|---|
| Tugmalar chiqmayapti | `reply_markup=` berilmagan | `message.answer(..., reply_markup=bosh_menyu())` |
| Tugmalar juda katta | `resize_keyboard` yo'q | `as_markup(resize_keyboard=True)` |
| Tugma bosilsa "Tushunmadim" | Fallback yuqorida turibdi | Uni eng pastga ko'chiring |
| `ImportError: cannot import name 'CATEGORIES'` | `data.py` boshqa papkada | `main.py` yonida bo'lsin, `cd` qilib ishga tushiring |
| Tugma matni mos kelmayapti | Emoji yoki bo'shliq farq qilyapti | Doim `BTN_...` o'zgaruvchisidan foydalaning |
