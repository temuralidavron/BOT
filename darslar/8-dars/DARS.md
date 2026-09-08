# 8-dars — Savat va buyurtma bazada

| | |
|---|---|
| **Davomiyligi** | 90 daqiqa |
| **Oldindan kerak** | 7-dars tugagan bo'lsin |
| **Tayyor kod** | `darslar/8-dars/` |
| **Oldingi darsdan farqi** | `storage.py` o'chdi. Savat va buyurtma — bazada |

## Maqsad

Bot restart bo'lsa ham savat yo'qolmasin. Buyurtma bazaga yozilsin va admin
panelda ko'rinsin. Buyurtma tarixi keyingi narx o'zgarishlaridan ta'sirlanmasin.

## Vazifalar — dars oxirida o'quvchi buni qila oladi

- [ ] `OneToOneField`, `ForeignKey`, `UniqueConstraint` ni to'g'ri qo'llaydi
- [ ] `on_delete=PROTECT` qachon kerakligini aytadi
- [ ] Buyurtmada narx **nusxalanishi** shartligini asoslaydi
- [ ] `transaction.atomic()` va `F()` nima uchun kerakligini tushuntiradi
- [ ] Admin panelda `inlines` bilan buyurtma tarkibini ko'rsatadi

## Yangi tushunchalar

`OneToOneField` · `UniqueConstraint` · `on_delete=PROTECT` · `TextChoices` ·
`transaction.atomic` · `F()` · `bulk_create` · `select_related` · snapshot (nusxa) ·
`TabularInline`

## Yaratiladigan / o'zgaradigan fayllar

```
├── shop/models.py       ← TgUser, Cart, CartItem, Order, OrderItem qo'shiladi
├── shop/admin.py        ← buyurtmalar paneli
├── services.py          ← savat va buyurtma servislari
├── handlers/cart.py     ← bazadan o'qiydi
├── handlers/checkout.py ← buyurtma yaratadi
├── handlers/common.py   ← «📦 Buyurtmalarim» qo'shiladi
└── storage.py           ← O'CHIRILADI
```

---

## 1-qism. Muammoni ko'rsating (5 daqiqa)

1. Botda savatga 2 ta mahsulot qo'shing
2. `Ctrl+C` bilan to'xtating
3. Qayta ishga tushiring
4. `🧺 Savat` bosing

**Savat bo'sh.**

> "Ikkinchi muammo: kecha buyurtma berdik, bot 'qabul qilindi' dedi — lekin
> u **hech qayerga yozilmadi**. Do'kon egasi buyurtmani qayerdan ko'radi?"

Bugun ikkalasini ham hal qilamiz.

---

## 2-qism. Modellar (30 daqiqa)

### Foydalanuvchi

```python
class TgUser(models.Model):
    telegram_id = models.BigIntegerField("Telegram ID", unique=True, db_index=True)
    ism = models.CharField("Ism", max_length=255)
    telefon = models.CharField("Telefon", max_length=32, blank=True, default="")
    yaratilgan = models.DateTimeField("Ro'yxatdan o'tgan", auto_now_add=True)
```

| Nima | Nima uchun |
|---|---|
| `BigIntegerField` | Telegram ID katta son. `IntegerField` sig'maydi |
| `unique=True` | Bitta odam bir marta |
| `db_index=True` | Har bir xabarda shu bo'yicha qidiramiz — indeks tezlashtiradi |

### Savat — `OneToOneField`

```python
class Cart(models.Model):
    user = models.OneToOneField(TgUser, on_delete=models.CASCADE, related_name="savat")
```

> "`ForeignKey` — ko'pdan birga. `OneToOneField` — birdan birga. Bir odamning
> **bitta** savati bo'ladi, ikkitasi emas. Baza buni o'zi nazorat qiladi."

### Savat elementi — `UniqueConstraint`

```python
class CartItem(models.Model):
    savat = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name="elementlar")
    mahsulot = models.ForeignKey(Product, on_delete=models.CASCADE)
    soni = models.PositiveIntegerField("Soni", default=1)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("savat", "mahsulot"), name="uniq_savat_mahsulot")
        ]
```

> "Bir savatda bitta mahsulot **ikki qator** bo'lmasligi kerak. Bu tekshiruvni
> Python'da yozish mumkin, lekin bazada yozsak — hech kim aylanib o'ta olmaydi."

### Buyurtma holati — `TextChoices`

```python
class OrderStatus(models.TextChoices):
    YANGI = "yangi", "Yangi"
    TASDIQLANDI = "tasdiqlandi", "Tasdiqlandi"
    YOLDA = "yolda", "Yo'lda"
    YAKUNLANDI = "yakunlandi", "Yakunlandi"
    BEKOR = "bekor", "Bekor qilindi"
```

> "Chapdagi — bazada saqlanadigan qiymat. O'ngdagi — odamga ko'rinadigan matn.
> `obj.get_holat_display()` chaqirsangiz, o'ngdagisini beradi."

### Buyurtma va ENG MUHIM QAROR

```python
class OrderItem(models.Model):
    buyurtma = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="elementlar")
    mahsulot = models.ForeignKey(Product, on_delete=models.PROTECT)   # ← PROTECT
    mahsulot_nomi = models.CharField("Mahsulot nomi", max_length=180) # ← NUSXA
    narx = models.DecimalField("Dona narxi", max_digits=12, decimal_places=2)  # ← NUSXA
    soni = models.PositiveIntegerField("Soni", default=1)
```

**To'xtang. Bu darsning eng muhim 10 daqiqasi.**

**Savol bering:**

> "Mahsulot nomi va narxi `Product` da bor-ku. Nega uni yana bu yerga
> ko'chiryapmiz? Bu ma'lumot takrorlanishi emasmi?"

O'quvchilar "ha, ortiqcha" deydi. Keyin ssenariyni aytib bering:

> "Mijoz kecha Klassik burgerni **32 000** ga oldi. Bugun do'kon egasi narxni
> **99 000** qildi. Mijoz kechagi chekiga qaraydi — u yerda **99 000** yozilgan.
>
> Mijoz: 'Men 32 000 ga olganman!'
> Siz: 'Bazada 99 000 turibdi...'
>
> Kim haq? **Mijoz haq.** Chunki u kechagi narxda sotib olgan."

**Doskaga yozing:**

```
Buyurtma — bu TARIX.
Tarix o'zgarmaydi.
Shuning uchun narx va nom NUSXALANADI.
```

### `on_delete=PROTECT`

> "`CASCADE` bo'lsa nima bo'lardi? Admin mahsulotni o'chirsa — o'sha mahsulot
> bo'lgan **barcha buyurtmalar** ham o'chib ketardi. Butun sotuv tarixi
> yo'qolardi. `PROTECT` esa o'chirishga yo'l qo'ymaydi."

Amalda ko'rsating: buyurtma yarating, keyin admin panelda o'sha mahsulotni
o'chirishga urining — Django rad etadi.

```bash
python manage.py makemigrations shop
python manage.py migrate
```

---

## 3-qism. Servislar (25 daqiqa)

### Savatga qo'shish — ikkita muhim narsa

```python
@sync_to_async
def savatga_qoshish(telegram_id: int, mahsulot_id: int, soni: int = 1) -> int:
    savat = _savat(telegram_id)
    if not savat or soni < 1:
        return 0
    if not Product.objects.filter(pk=mahsulot_id, faol=True).exists():
        return 0

    with transaction.atomic():
        element, yangi = CartItem.objects.get_or_create(
            savat=savat, mahsulot_id=mahsulot_id, defaults={"soni": soni})
        if not yangi:
            CartItem.objects.filter(pk=element.pk).update(soni=F("soni") + soni)
            element.refresh_from_db(fields=["soni"])
    return element.soni
```

**`F()` ni tushuntiring:**

```python
# ❌ Xavfli
element.soni = element.soni + 1      # o'qidik ... 1 qo'shdik ... yozdik
element.save()

# ✅ Xavfsiz
CartItem.objects.filter(pk=...).update(soni=F("soni") + 1)   # bitta SQL
```

> "Birinchi variantda o'qish va yozish orasida vaqt bor. Foydalanuvchi `➕` ni
> tez-tez bosса, ikki so'rov bir-birini bosib ketishi mumkin va bitta bosish
> yo'qoladi. `F()` esa hisoblashni **bazaning o'ziga** topshiradi."

**`transaction.atomic()`:**

> "Ichidagi hamma narsa yo yoziladi, yo hech nima yozilmaydi. O'rtada xato
> chiqsa, baza avvalgi holatiga qaytadi."

### Buyurtma yaratish

```python
@sync_to_async
def buyurtma_yaratish(telegram_id, ism, telefon, manzil, tolov) -> dict | None:
    user = TgUser.objects.filter(telegram_id=telegram_id).first()
    if not user:
        return None
    savat, _ = Cart.objects.get_or_create(user=user)
    qatorlar = list(CartItem.objects.filter(savat=savat).select_related("mahsulot"))
    if not qatorlar:
        return None

    jami = sum((q.mahsulot.narx * q.soni for q in qatorlar), Decimal("0"))

    with transaction.atomic():
        buyurtma = Order.objects.create(
            user=user, ism=ism[:255], telefon=telefon[:32],
            manzil=manzil[:255], tolov=tolov, jami=jami)

        OrderItem.objects.bulk_create([
            OrderItem(buyurtma=buyurtma, mahsulot=q.mahsulot,
                      mahsulot_nomi=q.mahsulot.nom,   # ← NUSXA
                      narx=q.mahsulot.narx,           # ← NUSXA
                      soni=q.soni)
            for q in qatorlar
        ])
        user.ism, user.telefon = ism[:255], telefon[:32]
        user.save(update_fields=["ism", "telefon"])
        CartItem.objects.filter(savat=savat).delete()   # savat tozalanadi
    return {"id": buyurtma.pk, "jami": int(jami), ...}
```

Uchta narsani ta'kidlang:

| Nima | Nima uchun |
|---|---|
| `select_related("mahsulot")` | N+1 muammosi. Bitta so'rovda mahsulotlar ham keladi |
| `bulk_create` | 10 ta element = **1 ta** INSERT, 10 ta emas |
| `atomic` ichida savat tozalanadi | Buyurtma yaratilmasa, savat ham tozalanmaydi |

---

## 4-qism. Handler'lar va admin (20 daqiqa)

### `storage.py` ni **o'chiring**

> "Endi u kerak emas. Savat bazada."

### `handlers/cart.py` — oldin va keyin

```python
# 7-dars
elementlar = await savat_elementlari(user_id)     # storage + servis birlashtirish

# 8-dars
elementlar = await services.savat_olish(user_id)  # to'g'ridan-to'g'ri bazadan
```

### Buyurtmalarim bo'limi

`keyboards.py` ga tugma qo'shing, `common.py` ga handler:

```python
@router.message(F.text == kb.BTN_BUYURTMALAR)
async def buyurtmalarim(message: Message):
    royxat = await services.buyurtmalarim(message.from_user.id)
    if not royxat:
        return await message.answer("📦 Sizda hali buyurtma yo'q.")
    ...
```

### Admin panel — `inlines`

```python
class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ("mahsulot_nomi", "narx", "soni")


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "holat", "ism", "telefon", "jami", "yaratilgan")
    list_filter = ("holat", "yaratilgan")
    search_fields = ("id", "ism", "telefon", "manzil")
    inlines = (OrderItemInline,)

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("user")
```

> "`inlines` — buyurtma sahifasida uning tarkibini ham ko'rsatadi.
> `readonly_fields` — tarixni tasodifan o'zgartirib qo'ymaslik uchun."

---

## 5-qism. Ikkita namoyish (10 daqiqa)

### Namoyish 1 — savat restartdan omon qoladi

Savatga mahsulot qo'shing → botni to'xtating → qayta ishga tushiring →
`🧺 Savat` → **hammasi joyida**.

### Namoyish 2 — narx muzlatilgan

1. Buyurtma bering (jami 64 000)
2. Admin panelda Klassik burger narxini **99 000** qiling
3. Botda `📦 Buyurtmalarim`

**Buyurtma hali ham 64 000.** Yangi buyurtma esa 99 000 dan hisoblanadi.

> "Mana shu — professional bot bilan havaskor bot orasidagi farq."

---

## Dars natijasi

| Amal | Natija |
|---|---|
| `/start` | Foydalanuvchi bazaga yoziladi |
| Savatga qo'shish | `CartItem` yaratiladi |
| Bot restart | Savat joyida qoladi |
| Buyurtma tasdiqlash | `Order` + `OrderItem` yaratiladi, savat tozalanadi |
| Admin panel | Buyurtma va uning tarkibi ko'rinadi |
| Narx o'zgarishi | Eski buyurtma **o'zgarmaydi** |

Tayyor kod: `darslar/8-dars/`

---

## Uy vazifasi

1. `Order` ga **`izoh`** maydonini qo'shing va FSM'ga qadam qo'shing
2. Admin panelga **action** qo'shing: tanlangan buyurtmalarni «Tasdiqlandi» qilish
3. `services.py` ga `bekor_qilish(buyurtma_id, telegram_id)` yozing —
   faqat `yangi` holatdagi buyurtmani va faqat egasi bekor qila olsin
4. Savatda **minimal summa** tekshiruvini qo'shing (30 000 dan kam bo'lsa buyurtma bermasin)

---

## Tez-tez chiqadigan xatolar

| Xato | Sabab | Yechim |
|---|---|---|
| `UNIQUE constraint failed` | Bir savatga bir mahsulot ikki marta | `get_or_create` ishlating |
| `ProtectedError` | Buyurtmadagi mahsulot o'chirilmoqchi | To'g'ri ishlayapti. `faol=False` qiling |
| Savat bo'sh ko'rinadi | `TgUser` yaratilmagan | `/start` da `user_olish` chaqirilyaptimi |
| Buyurtma jami 0 | `jami` hisoblanmagan | `Decimal("0")` boshlang'ich qiymat bilan `sum` |
| Admin panelda elementlar yo'q | `inlines` qo'shilmagan | `inlines = (OrderItemInline,)` |
| Bot sekin ishlayapti | N+1 so'rov | `select_related("mahsulot")` |
