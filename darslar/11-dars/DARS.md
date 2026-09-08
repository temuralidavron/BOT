# 11-dars — Kuryer oqimi va to'liq sikl

| | |
|---|---|
| **Davomiyligi** | 90 daqiqa |
| **Oldindan kerak** | 10-dars tugagan bo'lsin |
| **Tayyor kod** | `darslar/11-dars/` — 19/19 sinovdan o'tgan |
| **Oldingi darsdan farqi** | Uchinchi rol qo'shiladi va **sikl yopiladi** |

## Maqsad

Buyurtma to'liq yo'lni bosib o'tsin: mijoz → admin → kuryer → mijoz tasdig'i.
Bu — kursning cho'qqisi.

## Vazifalar — dars oxirida o'quvchi buni qila oladi

- [ ] Kuryer panelini yozadi (smena, bo'sh buyurtmalar, olish, yetkazish)
- [ ] **Poyga holatini** SQL darajasida hal qiladi
- [ ] Egalikni tekshiradi — boshqa kuryer/mijoz aralasha olmasin
- [ ] Mijozga tasdiqlash tugmasini yuboradi va siklni yopadi
- [ ] Butun oqimni uchidan-uchiga sinab ko'radi

## Yangi tushunchalar

Poyga holati (race condition) · shartli `update()` · `kuryer__isnull=True` ·
`transaction.atomic` · egalikni tekshirish · `url="tel:..."` tugmasi ·
holatlar zanjiri

## Yaratiladigan / o'zgaradigan fayllar

```
mening_botim/
├── handlers/courier.py       ← to'liq kuryer paneli
├── handlers/orders.py        ← YANGI: mijozning «Qabul qildim» tugmasi
├── callbacks.py              ← CourierCB, OrderCB
├── keyboards.py              ← kuryer tugmalari, qabul qilish tugmasi
├── events.py                 ← on_kuryer_oldi, on_kuryer_yetkazdi, on_mijoz_qabul_qildi
├── services.py               ← kuryer_olish, kuryer_yetkazdi, mijoz_qabul_qildi
└── shop/models.py            ← Order.kuryer + KUTILMOQDA holati
```

---

## 1-qism. Holatlar zanjirini chizing (10 daqiqa)

```
🕐 yangi → ✅ tasdiqlandi → 🛵 yolda → 📦 kutilmoqda → 🎉 yakunlandi
  mijoz        admin          kuryer      kuryer         MIJOZ
```

**Oxirgi qadamni ta'kidlang:**

> "Nima uchun oxirgi qadamni **mijoz** bosadi, kuryer emas? Chunki kuryer
> 'yetkazdim' desa ham, mijoz olmagan bo'lishi mumkin. Mijozning tasdig'i —
> yagona ishonchli dalil. Bu nizolarni oldini oladi."

`shop/models.py`:

```python
class OrderStatus(models.TextChoices):
    YANGI = "yangi", "Yangi"
    TASDIQLANDI = "tasdiqlandi", "Tasdiqlandi"
    YOLDA = "yolda", "Yo'lda"
    KUTILMOQDA = "kutilmoqda", "Mijoz tasdig'i kutilmoqda"     # ← YANGI
    YAKUNLANDI = "yakunlandi", "Yakunlandi"
    BEKOR = "bekor", "Bekor qilindi"


class Order(models.Model):
    user = models.ForeignKey(TgUser, on_delete=models.PROTECT, related_name="buyurtmalar")
    kuryer = models.ForeignKey(TgUser, on_delete=models.SET_NULL, null=True, blank=True,
                               related_name="yetkazishlar", verbose_name="Kuryer")
    ...
```

`SET_NULL` — kuryer o'chirilsa ham buyurtma qolsin.

---

## 2-qism. Kuryer paneli (20 daqiqa)

```python
router = Router(name="courier")
router.message.filter(IsCourier())
router.callback_query.filter(IsCourier())
```

### Smena

```python
@router.message(F.text.in_({BTN_SMENA_ON, BTN_SMENA_OFF}), StateFilter(None))
async def smena(message: Message, user: dict):
    smenada = await services.smena_almashtirish(user["telegram_id"])
    await message.answer(
        "🟢 Smena boshlandi. Yangi buyurtmalar sizga yuboriladi."
        if smenada else "🔴 Smena tugadi.",
        reply_markup=kuryer_menyu(smenada))
```

> "Nima uchun smena kerak? Tunda uxlayotgan kuryerga buyurtma taklifi yuborish —
> bema'nilik. Faqat smenadagilarga yuboramiz. 10-darsdagi zaxira mantiq esa
> hech kim smenada bo'lmasa hammaga yuboradi."

### Bo'sh buyurtmalar

```python
@sync_to_async
def bosh_buyurtmalar(limit: int = 20) -> list[dict]:
    qs = (Order.objects.select_related("user", "kuryer").prefetch_related("elementlar")
          .filter(holat=OrderStatus.TASDIQLANDI, kuryer__isnull=True)
          .order_by("yaratilgan")[:limit])
    return [_buyurtma_dict(o) for o in qs]
```

`kuryer__isnull=True` — hali hech kim olmagan buyurtmalar.

---

## 3-qism. POYGA HOLATI (25 daqiqa)

> Bu darsning eng muhim qismi va butun kursdagi eng qiziq savol.

### Savol bering

> "Ikkita kuryer bir vaqtda «Men olaman» bosdi. Nima bo'ladi?"

### Naiv yechimni doskaga yozing

```python
order = get(order_id)
if order.kuryer is None:        # ← 1-kuryer: None. 2-kuryer: HALI HAM None
    order.kuryer = men          #    (chunki 1-kuryer hali saqlamadi)
    order.save()
```

**Vaqt bo'yicha chizing:**

```
Vaqt →
Kuryer A:  o'qidi(None) ...... yozdi(A)
Kuryer B:  ....... o'qidi(None) ...... yozdi(B)   ← A ni bosib ketdi!
```

> "Ikkalasiga ham 'sizga biriktirildi' deyiladi. Ikkovi ham boradi. Mijoz
> hayron. Bunga **race condition** — poyga holati deyiladi."

### To'g'ri yechim

```python
@sync_to_async
def kuryer_olish(buyurtma_id: int, kuryer_tg_id: int) -> tuple[dict | None, str]:
    kuryer = TgUser.objects.filter(telegram_id=kuryer_tg_id).first()
    if not kuryer:
        return None, "kuryer_yoq"

    with transaction.atomic():
        olindi = Order.objects.filter(
            pk=buyurtma_id,
            kuryer__isnull=True,                 # ← SHART SQL ICHIDA
            holat=OrderStatus.TASDIQLANDI,
        ).update(kuryer=kuryer, holat=OrderStatus.YOLDA)

        if not olindi:                           # 0 qator = kimdir oldin ulgurdi
            return None, "band"

        OrderStatusLog.objects.create(buyurtma_id=buyurtma_id, holat=OrderStatus.YOLDA,
                                      kim=kuryer, izoh="Kuryer oldi")
    return _buyurtma_dict(_yuklash(buyurtma_id)), "ok"
```

**Doskaga yozing:**

```
Tekshiruv va yozish — BITTA SQL da.
Baza atomik kafolat beradi.
update() nechta qator o'zgarganini qaytaradi.
```

Handler:

```python
@router.callback_query(CourierCB.filter(F.action == "olaman"))
async def olaman(call: CallbackQuery, callback_data: CourierCB, user: dict, bot: Bot):
    b, natija = await services.kuryer_olish(callback_data.order_id, user["telegram_id"])

    if natija == "band":
        return await call.answer(f"⚠️ Buyurtma #{callback_data.order_id} allaqachon band.",
                                 show_alert=True)
    ...
    await events.on_kuryer_oldi(bot, b)
```

> "Bu naqsh faqat botda emas — navbat olish, chipta sotish, omborda mahsulot
> band qilish... **hamma joyda** kerak bo'ladi."

### Sinab ko'rsating

Ikkita kuryer akkaunti bilan bir buyurtmani olishga urining — ikkinchisi
«allaqachon band» oladi va buyurtma birinchisida qoladi.

---

## 4-qism. Egalikni tekshirish (15 daqiqa)

### Kuryer yetkazdi

```python
@sync_to_async
def kuryer_yetkazdi(buyurtma_id: int, kuryer_tg_id: int) -> dict | None:
    o = _yuklash(buyurtma_id)
    if not o or not o.kuryer or o.kuryer.telegram_id != kuryer_tg_id:
        return None                                  # ← boshqa kuryer emas
    if o.holat != OrderStatus.YOLDA:
        return None

    o.holat = OrderStatus.KUTILMOQDA                 # ← YAKUNLANDI EMAS
    o.save(update_fields=["holat"])
    OrderStatusLog.objects.create(buyurtma=o, holat=OrderStatus.KUTILMOQDA,
                                  kim=o.kuryer, izoh="Kuryer yetkazdi")
    return _buyurtma_dict(_yuklash(buyurtma_id))
```

**Ikkita narsani ta'kidlang:**

1. `o.kuryer.telegram_id != kuryer_tg_id` — boshqa kuryer yopa olmaydi
2. Holat `kutilmoqda` bo'ladi, `yakunlandi` emas — **sikl hali yopilmadi**

### Mijoz qabul qildi

```python
@sync_to_async
def mijoz_qabul_qildi(buyurtma_id: int, telegram_id: int) -> dict | None:
    o = _yuklash(buyurtma_id)
    if not o or o.user.telegram_id != telegram_id:      # ← faqat EGASI
        return None
    if o.holat not in (OrderStatus.KUTILMOQDA, OrderStatus.YOLDA):
        return None

    o.holat = OrderStatus.YAKUNLANDI
    o.save(update_fields=["holat"])
    ...
```

> "Boshqa odam callback'ni qo'lda yasab yuborishi mumkin — `ord:qabul:5`
> yozish qiyin emas. Har doim **egasini** tekshiring."

**Sinab ko'rsating:** kuryer akkauntidan mijozning tasdiqlash tugmasini bosing —
ishlamaydi.

---

## 5-qism. Kuryerga qulaylik (10 daqiqa)

```python
def kuryer_buyurtma_tugmalari(b: dict) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    if b["kuryer_id"] is None and b["holat"] == "tasdiqlandi":
        kb.button(text="🛵 Men olaman", callback_data=CourierCB(action="olaman", order_id=b["id"]))
    elif b["holat"] == "yolda":
        kb.button(text="📦 Yetkazdim", callback_data=CourierCB(action="yetkazdim", order_id=b["id"]))
    kb.button(text="📞 Mijozga qo'ng'iroq", url=f"tel:{b['telefon']}")
    kb.button(text="🔙 Ro'yxat", callback_data=CourierCB(action="bosh"))
    kb.adjust(1)
    return kb.as_markup()
```

> "`url='tel:...'` — bosilganda telefon ilovasi ochiladi. Kuryer raqamni qo'lda
> tergani shart emas. Kompyuterda ishlamaydi, telefonda ishlaydi."

### Mijozga tasdiqlash tugmasi

```python
async def on_kuryer_yetkazdi(bot: Bot, b: dict) -> None:
    await safe_send(bot, b["mijoz_id"],
                    f"📦 <b>Buyurtma #{b['id']} yetkazildi!</b>\n\n"
                    f"Iltimos, olganingizni tasdiqlang 👇",
                    kb.qabul_qilish_tugmasi(b["id"]))
```

---

## 6-qism. TO'LIQ SIKL — namoyish (10 daqiqa)

Uch xil akkaunt bilan (yoki `setrole` bilan rollarni almashtirib):

| # | Kim | Amal | Holat |
|---|---|---|---|
| 1 | Mijoz | Buyurtma beradi | `yangi` |
| 2 | Admin | ✅ Tasdiqlash | `tasdiqlandi` |
| 3 | Kuryer | 🛵 Men olaman | `yolda` |
| 4 | Kuryer | 📦 Yetkazdim | `kutilmoqda` |
| 5 | Mijoz | ✅ Qabul qildim | `yakunlandi` |

Admin panelda buyurtmani oching — `OrderStatusLog` inline'da beshala qadam
yozilgan turibdi.

**Yakuniy gap:**

> "Tabriklayman. Siz uch rolli, bazaga ulangan, admin paneli bor real biznes
> bot yozdingiz. Endi istalgan botni yoza olasiz — qolgani shu naqshlarni
> takrorlash."

---

## Dars natijasi

To'liq zanjir ishlaydi:

```
tasdiqlandi → yolda → kutilmoqda → yakunlandi
```

Va himoyalar ishlaydi:

| Urinish | Natija |
|---|---|
| Ikkinchi kuryer olmoqchi | «allaqachon band» |
| Boshqa kuryer yopmoqchi | Hech nima bo'lmaydi |
| Begona odam tasdiqlamoqchi | Hech nima bo'lmaydi |

Tayyor kod: `darslar/11-dars/`

---

## Uy vazifasi

1. Kuryer buyurtmani **qaytarib berishi** mumkin bo'lsin («Bekor qilaman»)
2. Yetkazilgandan keyin mijozdan **1–5 yulduz baho** so'rang
3. Kuryerga «📍 Lokatsiya» tugmasini qo'shing (buyurtmaga lokatsiya maydonini qo'shib)
4. Admin panelga «🔥 Faol buyurtmalar» bo'limini qo'shing

---

## Tez-tez chiqadigan xatolar

| Xato | Sabab | Yechim |
|---|---|---|
| Ikki kuryer bitta buyurtmani oldi | Python'da `if` bilan tekshirilgan | Shartli `update()` — SQL ichida |
| Kuryerga taklif bormayapti | Hech kim smenada emas | Zaxira: `faqat_smenada=False` |
| Boshqa kuryer «Yetkazdim» bosa oldi | Egasi tekshirilmagan | `o.kuryer.telegram_id != kuryer_tg_id` |
| Sikl `kutilmoqda` da qoldi | Mijoz tugmani bosmadi | Eslatma yuborish (uy vazifasi) |
| `tel:` tugmasi ishlamayapti | Kompyuterda telefon ilovasi yo'q | Normal. Telefonda ishlaydi |
| `RelatedObjectDoesNotExist` | `kuryer` `None` bo'lishi mumkin | `if b["kuryer_id"]` bilan tekshiring |
