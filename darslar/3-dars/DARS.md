# 3-dars — Inline klaviatura va callback

| | |
|---|---|
| **Davomiyligi** | 80 daqiqa |
| **Oldindan kerak** | 2-dars tugagan bo'lsin |
| **Tayyor kod** | `darslar/3-dars/` |
| **Oldingi darsdan farqi** | Tugmalar xabar ostiga ko'chdi, katalog ichkariga kiradigan bo'ldi |

## Maqsad

Katalog tugmalar orqali aylansin: kategoriya → mahsulotlar → mahsulot kartasi → orqaga.
Va bularning hammasi **bitta xabar ichida** bo'lsin, chat to'lib ketmasin.

## Vazifalar — dars oxirida o'quvchi buni qila oladi

- [ ] Inline klaviatura yasaydi va `callback_data` beradi
- [ ] `@dp.callback_query` handler yozadi
- [ ] `edit_text` bilan xabarni **joyida** yangilaydi
- [ ] `call.answer()` nima uchun majburiy ekanini tushuntirib bera oladi
- [ ] `callback_data` satrini parslab, ma'lumot ajratib oladi
- [ ] "Orqaga" tugmasi bilan navigatsiya yasaydi

## Yangi tushunchalar

`InlineKeyboardBuilder` · `callback_data` · `CallbackQuery` · `call.answer()` ·
`edit_text` · `show_alert` · 64 bayt limiti

## Yaratiladigan fayllar

```
mening_botim/
├── main.py          ← inline klaviatura va callback handler'lar
├── data.py          ← o'zgarmaydi (2-darsdan)
└── .env
```

---

## 1-qism. Farqni ko'rsating (10 daqiqa)

> Prezentatsiya: **29–31-slaydlar**

2-darsdagi botni oching va `🍽 Menyu` ni bir necha marta bosing.

**So'rang:**

> "Nimani sezyapsiz?"

Javob: har bosishda **yangi xabar** qo'shiladi. Chat to'lib ketadi.

**Endi ayting:**

> "Reply tugma — bu foydalanuvchi nomidan xabar yuborish. Har safar yangi xabar. Katalog uchun bu yaramaydi. Bizga boshqa turdagi tugma kerak — bosilganda xabar yubormaydigan, balki **borini o'zgartiradigan**."

### Doskaga ikkita ustun chizing

| Reply | Inline |
|---|---|
| Klaviatura o'rnida | Xabar **ostida** |
| Matn xabari yuboradi | `CallbackQuery` yuboradi |
| Chat to'ladi | Chat toza qoladi |
| `F.text == "..."` | `@dp.callback_query(...)` |
| Doimiy menyu uchun | Katalog, tanlash uchun |

---

## 2-qism. Birinchi inline klaviatura (20 daqiqa)

### Import qo'shing

```python
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder
```

### Kategoriyalar klaviaturasi

```python
def kategoriyalar_kb() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for kalit, kategoriya in CATEGORIES.items():
        kb.button(text=kategoriya["nom"], callback_data=f"kat:{kalit}")
    kb.adjust(2)
    return kb.as_markup()
```

**To'xtang va `callback_data` ni tushuntiring:**

> "Har bir tugmaga bir **satr** biriktiramiz. Foydalanuvchi tugmani bosganda,
> Telegram bizga aynan shu satrni qaytaradi. Foydalanuvchi buni ko'rmaydi —
> bu bot bilan Telegram orasidagi ichki belgi."

Doskaga chizing:

```
Tugma: "🍔 Burgerlar"        ← foydalanuvchi KO'RADI
callback_data: "kat:burger"  ← bot OLADI
```

**Muhim limit — yozib qo'ying:**

```
callback_data — maksimum 64 BAYT
```

> "Nima uchun `kat:burger` deb qisqartirdik? Chunki 64 bayt. Kirill yoki emoji
> ishlatsangiz bitta harf 2–4 bayt oladi va tez to'lib qoladi. Shuning uchun
> callback ichida qisqa, lotincha kalitlar ishlatiladi."

### `adjust()` ni ko'rsating

```python
kb.adjust(2)        # qatoriga 2 tadan
kb.adjust(1)        # har biri alohida qatorda
kb.adjust(1, 2, 3)  # 1-qator 1 ta, 2-qator 2 ta, qolgani 3 tadan
```

Har birini sinab, natijani telefonda ko'rsating.

### `/start` ni yangilang

```python
@dp.message(CommandStart())
@dp.message(Command("menyu"))
async def start(message: Message):
    await message.answer("🍽 <b>Menyu</b>\n\nKategoriyani tanlang:",
                         reply_markup=kategoriyalar_kb())
```

Ishga tushiring. Tugmalar xabar ostida chiqdi. **Bosing — hech nima bo'lmaydi.**
Handler yozmadik hali.

---

## 3-qism. Callback handler va ENG MUHIM QOIDA (25 daqiqa)

### Birinchi callback handler

```python
@dp.callback_query(F.data.startswith("kat:"))
async def kategoriya(call: CallbackQuery):
    kalit = call.data.split(":")[1]        # "kat:burger" -> "burger"
    kategoriya = CATEGORIES.get(kalit)
    if not kategoriya:
        return await call.answer("Bunday kategoriya yo'q", show_alert=True)

    await call.message.edit_text(f"<b>{kategoriya['nom']}</b>\n\nMahsulotni tanlang:",
                                 reply_markup=mahsulotlar_kb(kalit))
    await call.answer()
```

### ATAYLAB `call.answer()` ni yozmang

Avval **oxirgi qatorsiz** yozing va ishga tushiring. Tugmani bosing.

**Natija:** tugmada aylanuvchi soat paydo bo'ladi va ~30 soniya turadi. Bot "qotgan"dek.

**So'rang:**

> "Xabar o'zgardi. Demak handler ishladi. Unda nega soat aylanyapti?"

**Javob bering:**

> "Telegram har bir tugma bosilishida bizdan **tasdiq** kutadi: 'so'rovingni oldim'.
> Agar 30 soniya ichida javob bermasak, u 'bot javob bermayapti' deb hisoblaydi.
> `call.answer()` — aynan shu tasdiq."

Endi `await call.answer()` ni qo'shing va qayta sinang. Soat darhol yo'qoladi.

**Doskaga yozing va aylantiring:**

```
HAR BIR callback handler'da  →  await call.answer()
```

### `answer()` ning turlari — uchalasini ko'rsating

```python
await call.answer()                              # jimgina yopish
await call.answer("✅ Qo'shildi")                # yuqorida kichik yozuv
await call.answer("⚠️ Xatolik!", show_alert=True) # o'rtada oyna, OK tugmali
```

Uchalasini navbat bilan sinab ko'rsating — farqi darrov ko'rinadi.

### `edit_text` — sehr shu yerda

> "`answer` yangi xabar yuboradi. `edit_text` esa **borini o'zgartiradi**.
> Shuning uchun katalog bo'ylab yursak ham chat toza qoladi — bitta xabar
> ichida yuramiz."

---

## 4-qism. Ichkariga kirish va orqaga qaytish (20 daqiqa)

### Mahsulotlar klaviaturasi

```python
def mahsulotlar_kb(kalit: str) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for m in CATEGORIES[kalit]["mahsulotlar"]:
        kb.button(text=f"{m['nom']} — {narx(m['narx'])}", callback_data=f"mah:{m['id']}")
    kb.adjust(1)
    kb.row()
    kb.button(text="🔙 Kategoriyalar", callback_data="orqaga")
    return kb.as_markup()
```

`kb.row()` — bo'sh chaqiruv, "yangi qatordan boshla" degani.

### Mahsulot kartasi

```python
def mahsulot_kb(kalit: str) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="🛒 Savatga qo'shish", callback_data="savatga")
    kb.button(text="🔙 Orqaga", callback_data=f"kat:{kalit}")
    kb.adjust(1)
    return kb.as_markup()
```

```python
@dp.callback_query(F.data.startswith("mah:"))
async def mahsulot(call: CallbackQuery):
    mahsulot_id = int(call.data.split(":")[1])
    m = mahsulot_top(mahsulot_id)
    if not m:
        return await call.answer("Mahsulot topilmadi", show_alert=True)

    kalit = next(k for k, v in CATEGORIES.items()
                 if any(x["id"] == mahsulot_id for x in v["mahsulotlar"]))

    await call.message.edit_text(
        f"<b>{m['nom']}</b>\n\n{m['tavsif']}\n\n💰 Narxi: <b>{narx(m['narx'])}</b>",
        reply_markup=mahsulot_kb(kalit),
    )
    await call.answer()
```

### Bu joyda muammoni ko'rsating

`kalit = next(k for k, v in ...)` qatorini ko'rsatib ayting:

> "Ko'ryapsizmi, mahsulot qaysi kategoriyada ekanini bilish uchun butun lug'atni
> aylanib chiqishga to'g'ri keldi. Chunki `callback_data` ga faqat `id` ni
> soldik. Agar kategoriyani ham solganimizda, bu qidiruv kerak bo'lmasdi.
> **4-darsda** bunga chiroyli yechim ko'ramiz — `CallbackData` factory."

Bu — keyingi darsga ko'prik. O'quvchi muammoni **his qilib** tursin.

### Orqaga

```python
@dp.callback_query(F.data == "orqaga")
async def orqaga(call: CallbackQuery):
    await call.message.edit_text("🍽 <b>Menyu</b>\n\nKategoriyani tanlang:",
                                 reply_markup=kategoriyalar_kb())
    await call.answer()
```

### Savatga (hozircha soxta)

```python
@dp.callback_query(F.data == "savatga")
async def savatga(call: CallbackQuery):
    await call.answer("✅ Savatga qo'shildi!\n\n(Savatni 4-darsda yozamiz)", show_alert=True)
```

---

## 5-qism. To'liq sinov (5 daqiqa)

O'quvchilar shu yo'lni bosib chiqsin:

```
/start → 🍔 Burgerlar → Klassik burger → 🔙 Orqaga → 🔙 Kategoriyalar
```

**Diqqat qiling:** chatda **bitta xabar** turibdi, u shunchaki o'zgarib turadi.
Shuni alohida ta'kidlang — bu inline klaviaturaning asosiy foydasi.

---

## Dars natijasi

| Amal | Natija |
|---|---|
| `/start` | Kategoriyalar tugmalari |
| `🍔 Burgerlar` | Burgerlar ro'yxati (xabar o'zgardi) |
| `Klassik burger` | Mahsulot kartasi, narxi |
| `🔙 Orqaga` | Burgerlar ro'yxatiga qaytdi |
| `🛒 Savatga qo'shish` | Modal oyna chiqdi |

Tayyor kod: `darslar/3-dars/`

---

## Uy vazifasi

1. Mahsulot kartasiga **`🔙 Kategoriyalar`** tugmasini ham qo'shing (ikki qadam orqaga)
2. Kategoriya ro'yxatiga **nechta mahsulot borligini** yozing:
   `🍔 Burgerlar (3 ta)`
3. `savatga` handler'ida `show_alert=True` ni `False` ga o'zgartiring — farqni ko'ring
4. **Sinov:** `call.answer()` ni bitta handler'dan olib tashlang, telefonda soat
   aylanishini ko'ring, keyin qaytaring

---

## Tez-tez chiqadigan xatolar

| Xato | Sabab | Yechim |
|---|---|---|
| Tugmada soat aylanaveradi | `call.answer()` yo'q | Har bir callback handler oxiriga qo'shing |
| `TelegramBadRequest: message is not modified` | `edit_text` bir xil matn bilan chaqirildi | Matn yoki klaviatura o'zgarayotganiga ishonch hosil qiling |
| `BUTTON_DATA_INVALID` | `callback_data` 64 baytdan oshdi | Qisqartiring, kirill/emoji ishlatmang |
| Tugma bosilsa hech nima bo'lmaydi | Handler yozilmagan yoki filtr mos emas | `F.data.startswith("kat:")` ni tekshiring |
| `IndexError: list index out of range` | `split(":")` kutilgan formatda emas | `callback_data` ni chop etib ko'ring: `print(call.data)` |
