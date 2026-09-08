# 10-dars — Admin oqimi va hodisalar

| | |
|---|---|
| **Davomiyligi** | 90 daqiqa |
| **Oldindan kerak** | 9-dars tugagan bo'lsin |
| **Tayyor kod** | `darslar/10-dars/` — 17/17 sinovdan o'tgan |
| **Oldingi darsdan farqi** | Bot endi **o'zi xabar yuboradi** — javob berish emas |

## Maqsad

Mijoz buyurtma bersa, admin darhol bildirishnoma olsin va bir bosishda
tasdiqlasin. Mijoz esa holat o'zgarganini bilsin.

## Vazifalar — dars oxirida o'quvchi buni qila oladi

- [ ] Handler'dan boshqa foydalanuvchiga xabar yuboradi (`bot: Bot` argumenti)
- [ ] `safe_send` yozadi va Telegram xatolarini to'g'ri ushlaydi
- [ ] Hodisalarni alohida modulga ajratadi va sababini aytadi
- [ ] Buyurtma holatini o'zgartirish oqimini yozadi
- [ ] `OrderStatusLog` bilan tarixni yozib boradi
- [ ] Telegram limitlarini biladi va tarqatishda pauza qo'yadi

## Yangi tushunchalar

`bot: Bot` argumenti · `TelegramForbiddenError` · `TelegramRetryAfter` ·
`safe_send` · `fan_out` · hodisa (event) qatlami · `OrderStatusLog` ·
FSM bilan sabab so'rash · flood limitlari

## Yaratiladigan / o'zgaradigan fayllar

```
mening_botim/
├── notify.py                 ← YANGI: safe_send, fan_out
├── events.py                 ← YANGI: hodisalar qatlami
├── handlers/admin.py         ← to'liq admin oqimi
├── keyboards.py              ← admin tugmalari
├── callbacks.py              ← AdminCB
├── states.py                 ← AdminCancel
├── services.py               ← holat_ozgartirish, admin_idlar, kuryer_idlar
├── shop/models.py            ← OrderStatusLog
└── handlers/checkout.py      ← on_buyurtma_yaratildi chaqiriladi
```

---

## 1-qism. Yangi tushuncha (10 daqiqa)

> "Bugungacha bot **javob berardi**: xabar keldi → javob ketdi. Bugun boshqacha:
> mijoz buyurtma berdi → **adminga** xabar ketishi kerak. Bot birinchi bo'lib
> gapiradi."

### `bot` obyektini olish

```python
from aiogram import Bot

@router.callback_query(CheckoutCB.filter(F.action == "submit"))
async def tasdiq(call: CallbackQuery, state: FSMContext, user: dict, bot: Bot):
    ...
    await bot.send_message(admin_id, "Yangi buyurtma!")
```

> "`bot` deb nomlangan argumentni aiogram o'zi to'ldiradi — xuddi `state`,
> `user` va `callback_data` kabi."

---

## 2-qism. Xavfsiz yuborish (20 daqiqa)

### Naiv variant nima uchun yaramaydi

```python
for admin_id in adminlar:
    await bot.send_message(admin_id, matn)      # ← bittasi xato bersa, hammasi to'xtaydi
```

**Uchta haqiqiy vaziyat:**

| Nima bo'ladi | Istisno |
|---|---|
| Admin botni bloklagan | `TelegramForbiddenError` |
| Juda tez yubordik | `TelegramRetryAfter` |
| Chat topilmadi | `TelegramNotFound` |

`notify.py`:

```python
async def safe_send(bot: Bot, chat_id: int, text: str, reply_markup=None, **kwargs) -> bool:
    try:
        await bot.send_message(chat_id, text, reply_markup=reply_markup, **kwargs)
        return True
    except TelegramRetryAfter as exc:
        await asyncio.sleep(exc.retry_after)          # kutamiz va qayta urinamiz
        return await safe_send(bot, chat_id, text, reply_markup, **kwargs)
    except TelegramForbiddenError:
        logger.info("User %s blocked the bot", chat_id)
        return False
    except Exception as exc:
        logger.warning("send_message to %s failed: %s", chat_id, exc)
        return False
```

### Telegram limitlari — doskaga yozing

```
Bitta chatga  — sekundiga 1 ta
Umumiy        — sekundiga 30 ta
Guruhga       — daqiqasiga 20 ta
```

```python
async def fan_out(bot, chat_ids, text, reply_markup=None, delay: float = 0.05):
    sent = failed = 0
    for chat_id in chat_ids:
        if await safe_send(bot, chat_id, text, reply_markup):
            sent += 1
        else:
            failed += 1
        await asyncio.sleep(delay)          # ← 0.05 s = sekundiga ~20 ta
    return sent, failed
```

> "`sleep` ni olib tashlasangiz, 100-chi xabardan keyin bot **flood ban** oladi
> va bir necha soat ishlamaydi. Bu — eng ko'p uchraydigan production xatosi."

---

## 3-qism. Hodisalar qatlami (25 daqiqa)

### Muammo

> "Buyurtma yaratilganda kimga xabar berish kerak? Adminlarga. Tasdiqlangada?
> Mijozga va kuryerlarga. Bu kodni handler ichiga yozsakmi?"

Yozib ko'rsating — handler 60 qatorga o'sadi va o'qib bo'lmaydigan bo'ladi.

**Yechim:** hodisa nomi bo'yicha alohida modul — `events.py`.

```python
def buyurtma_matni(b: dict, sarlavha: str) -> str:
    qatorlar = "\n".join(
        f"{i}. {e['nom']} — {e['soni']} x {services.narx(e['narx'])}"
        for i, e in enumerate(b["elementlar"], 1))
    return (f"{sarlavha}\n\n{qatorlar}\n\n"
            f"➖➖➖➖➖➖➖➖\n"
            f"💳 Jami: <b>{services.narx(b['jami'])}</b> ({b['tolov']})\n\n"
            f"👤 {b['ism']}\n📱 {b['telefon']}\n📍 {b['manzil']}")


async def on_buyurtma_yaratildi(bot: Bot, b: dict) -> None:
    matn = buyurtma_matni(b, f"🔔 <b>YANGI BUYURTMA #{b['id']}</b>")
    for admin_id in await services.admin_idlar():
        await safe_send(bot, admin_id, matn, kb.admin_buyurtma_tugmalari(b))


async def on_tasdiqlandi(bot: Bot, b: dict) -> None:
    await safe_send(bot, b["mijoz_id"],
                    f"✅ <b>Buyurtmangiz #{b['id']} tasdiqlandi!</b>\n\n"
                    f"Tez orada kuryer yo'lga chiqadi. 🛵")

    kuryerlar = await services.kuryer_idlar(faqat_smenada=True)
    if not kuryerlar:
        kuryerlar = await services.kuryer_idlar(faqat_smenada=False)
    if kuryerlar:
        matn = buyurtma_matni(b, f"🆕 <b>Yangi buyurtma #{b['id']}</b>")
        await fan_out(bot, kuryerlar, matn, kb.kuryer_olish_tugmasi(b["id"]))
```

Handler esa bir qator bo'lib qoladi:

```python
await events.on_buyurtma_yaratildi(bot, toliq)
```

**Nima uchun shunday — ayting:**

> "Handler faqat **'nima bo'ldi'** ni biladi, **'kimga xabar berish'** ni emas.
> Ertaga SMS yoki push qo'shsangiz — bitta faylni o'zgartirasiz, 20 ta
> handler'ni emas. Django'dagi **signals** ga o'xshaydi."

### Zaxira mantiq — ta'kidlang

```python
kuryerlar = await services.kuryer_idlar(faqat_smenada=True)
if not kuryerlar:
    kuryerlar = await services.kuryer_idlar(faqat_smenada=False)
```

> "Agar hech kim smenada bo'lmasa, buyurtma osilib qolmasin — hammaga yuboramiz."

---

## 4-qism. Holat tarixi (15 daqiqa)

`shop/models.py`:

```python
class OrderStatusLog(models.Model):
    buyurtma = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="loglar")
    holat = models.CharField("Holat", max_length=16, choices=OrderStatus.choices)
    kim = models.ForeignKey(TgUser, on_delete=models.SET_NULL, null=True, blank=True)
    izoh = models.CharField("Izoh", max_length=255, blank=True, default="")
    vaqt = models.DateTimeField("Vaqt", auto_now_add=True)

    class Meta:
        ordering = ("vaqt",)
```

`services.py`:

```python
@sync_to_async
def holat_ozgartirish(buyurtma_id: int, holat: str,
                      kim_tg_id: int | None = None, izoh: str = "") -> dict | None:
    o = _yuklash(buyurtma_id)
    if not o:
        return None
    kim = TgUser.objects.filter(telegram_id=kim_tg_id).first() if kim_tg_id else None
    o.holat = holat
    o.save(update_fields=["holat"])
    OrderStatusLog.objects.create(buyurtma=o, holat=holat, kim=kim, izoh=izoh[:255])
    return _buyurtma_dict(_yuklash(buyurtma_id))
```

> "Kim, qachon, nima sababdan o'zgartirdi — hammasi yozib boriladi. Nizo
> chiqqanda shu yagona haqiqat manbai bo'ladi."

`on_delete=SET_NULL` — admin o'chirilsa ham tarix qolsin.

---

## 5-qism. Admin oqimi (20 daqiqa)

### Holatga qarab o'zgaradigan tugmalar

```python
def admin_buyurtma_tugmalari(b: dict) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    if b["holat"] == "yangi":
        kb.button(text="✅ Tasdiqlash", callback_data=AdminCB(action="tasdiq", order_id=b["id"]))
        kb.button(text="❌ Bekor qilish", callback_data=AdminCB(action="bekor", order_id=b["id"]))
    elif b["holat"] == "tasdiqlandi":
        kb.button(text="❌ Bekor qilish", callback_data=AdminCB(action="bekor", order_id=b["id"]))
    kb.button(text="🔄 Yangilash", callback_data=AdminCB(action="korish", order_id=b["id"]))
    kb.adjust(2)
    return kb.as_markup()
```

> "Yakunlangan buyurtmada 'Tasdiqlash' tugmasi bo'lmasligi kerak."

### Tasdiqlash handler'i

```python
@router.callback_query(AdminCB.filter(F.action == "tasdiq"))
async def tasdiq(call: CallbackQuery, callback_data: AdminCB, user: dict, bot: Bot):
    b = await services.buyurtma_olish(callback_data.order_id)
    if not b or b["holat"] != OrderStatus.YANGI:
        return await call.answer("Bu buyurtma allaqachon ko'rib chiqilgan.", show_alert=True)

    b = await services.holat_ozgartirish(
        callback_data.order_id, OrderStatus.TASDIQLANDI,
        user["telegram_id"], "Admin tasdiqladi")

    matn = events.buyurtma_matni(b, f"🧾 <b>Buyurtma #{b['id']}</b> — {b['holat_nomi']}")
    await call.message.edit_text(matn, reply_markup=kb.admin_buyurtma_tugmalari(b))
    await call.answer(f"✅ #{b['id']} tasdiqlandi", show_alert=True)
    await events.on_tasdiqlandi(bot, b)
```

**Birinchi `if` ni ta'kidlang:**

> "Ikkita admin bir vaqtda 'Tasdiqlash' bosishi mumkin. Yoki bitta admin eski
> xabardagi tugmani bosishi mumkin. Har doim **hozirgi holatni** tekshiring."

Sinab ko'rsating: tasdiqlangandan keyin yana bosing — «allaqachon ko'rib chiqilgan».

### Bekor qilish — sabab bilan (FSM)

```python
@router.callback_query(AdminCB.filter(F.action == "bekor"))
async def bekor_sorash(call: CallbackQuery, callback_data: AdminCB, state: FSMContext):
    await state.set_state(AdminCancel.sabab)
    await state.update_data(order_id=callback_data.order_id)
    await call.message.answer("✍️ Bekor qilish sababini yozing:")
    await call.answer()


@router.message(AdminCancel.sabab, F.text)
async def bekor_qilish(message: Message, state: FSMContext, user: dict, bot: Bot):
    data = await state.get_data()
    await state.clear()
    sabab = (message.text or "").strip()[:255]

    b = await services.holat_ozgartirish(
        data.get("order_id"), OrderStatus.BEKOR, user["telegram_id"], sabab)
    await message.answer(f"❌ Buyurtma #{b['id']} bekor qilindi.")
    await events.on_bekor_qilindi(bot, b, sabab)
```

> "5-darsdagi FSM shu yerda qayta ishlatildi. Admin ham foydalanuvchi —
> unda ham ko'p qadamli oqim bo'lishi mumkin."

---

## Dars natijasi

| Kim | Nima qiladi | Kim xabar oladi |
|---|---|---|
| Mijoz | Buyurtma beradi | Adminlar (karta + tugmalar) |
| Admin | ✅ Tasdiqlaydi | Mijoz + smenadagi kuryerlar |
| Admin | ❌ Bekor qiladi (sabab bilan) | Mijoz (sabab bilan) + kuryer |

Admin panelda `OrderStatusLog` inline ko'rinadi — butun tarix.

Tayyor kod: `darslar/10-dars/`

---

## Uy vazifasi

1. «👨‍🍳 Tayyorlanmoqda» holatini qo'shing (`yangi` va `tasdiqlandi` orasiga)
2. Barcha foydalanuvchilarga reklama tarqatish yozing (`fan_out`, `sleep` unutmang)
3. `safe_send` dan `TelegramForbiddenError` ni olib tashlang va bitta bloklagan
   foydalanuvchi butun tarqatishni to'xtatishini ko'ring
4. Admin statistikasiga bugungi tushumni qo'shing

---

## Tez-tez chiqadigan xatolar

| Xato | Sabab | Yechim |
|---|---|---|
| `TelegramForbiddenError` | Foydalanuvchi botni bloklagan | `safe_send` bilan ushlang |
| Bot flood ban oldi | Tarqatishda pauza yo'q | `await asyncio.sleep(0.05)` |
| Adminga xabar bormayapti | `admin_idlar()` bo'sh | `.env` dagi `ADMIN_IDS` yoki bazadagi rol |
| `bot` argumenti `None` | Nomi noto'g'ri | Aynan `bot: Bot` deb nomlang |
| Ikki marta tasdiqlandi | Holat tekshirilmagan | `if b["holat"] != YANGI: return` |
| `AdminCB.unpack` xatosi | Callback satri qo'lda yozilgan | Doim `.pack()` ishlating |
