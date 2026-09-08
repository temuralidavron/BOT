# 6-dars — Django ulaymiz: modellar va admin panel

| | |
|---|---|
| **Davomiyligi** | 90 daqiqa |
| **Oldindan kerak** | 5-dars tugagan bo'lsin |
| **Tayyor kod** | `darslar/6-dars/` |
| **Oldingi darsdan farqi** | Ma'lumot `data.py` dan **bazaga** ko'chdi, admin panel paydo bo'ldi |

## Maqsad

Mahsulotlarni kodga tegmasdan boshqarish. Narx o'zgarsa — admin paneldan
o'zgartiriladi, dastur qayta ishga tushirilmaydi.

## Vazifalar — dars oxirida o'quvchi buni qila oladi

- [ ] Django loyihasi va app yaratadi
- [ ] `models.py` da jadval e'lon qiladi va field turlarini to'g'ri tanlaydi
- [ ] `makemigrations` va `migrate` farqini tushuntirib beradi
- [ ] `admin.py` ni sozlab, qulay boshqaruv paneli yasaydi
- [ ] Superuser yaratib, admin panelga kiradi
- [ ] Eski `data.py` ma'lumotini bazaga ko'chiradigan buyruq yozadi

## Yangi tushunchalar

`django-admin startproject` · app · `models.Model` · `CharField` / `DecimalField` /
`ForeignKey` · `on_delete` · `Meta` · `__str__` · migratsiya · `admin.site.register` ·
`list_display` · `list_editable` · management command

## Bugun **botga tegmaymiz**

> Bu muhim. O'quvchilarga ayting: "Bugun bot kodiga bitta ham o'zgartirish
> kiritmaymiz. Faqat Django tomonini quramiz. Ikkalasini **7-darsda** ulaymiz.
> Bir vaqtda ikkita yangi narsani o'rganib bo'lmaydi."

## Yaratiladigan fayllar

```
mening_botim/
├── manage.py                ← YANGI
├── config/                  ← YANGI: Django sozlamalari
│   ├── settings.py
│   └── urls.py
├── shop/                    ← YANGI: app
│   ├── models.py            ← jadvallar
│   ├── admin.py             ← boshqaruv paneli
│   └── management/commands/seed.py
├── db.sqlite3               ← YANGI: baza fayli
└── ...bot fayllari o'zgarmaydi
```

---

## 1-qism. Muammoni his qildiring (10 daqiqa)

`data.py` ni oching va so'rang:

> "Aytaylik, do'kon egasi qo'ng'iroq qildi: 'Klassik burger 32 000 emas,
> 35 000 bo'ldi'. Nima qilasiz?"

Javob: kodni ochib, tuzatib, botni qayta ishga tushirish.

> "Endi tasavvur qiling, u kuniga 10 marta qo'ng'iroq qiladi. Yoki yangi
> mahsulot qo'shmoqchi. Yoki rasm almashtirmoqchi. Har safar dasturchi
> kerakmi?"

**Keyin ayting:**

> "Bizga **boshqaruv paneli** kerak. Uni noldan yozsak — ikki hafta ketadi:
> forma, ro'yxat, qidiruv, filtr, ruxsatlar... Django buni **tekinga** beradi.
> Siz faqat jadvalni tasvirlab berasiz, qolganini u qiladi."

---

## 2-qism. Django o'rnatish va loyiha (15 daqiqa)

```bash
pip install django
django-admin startproject config .
```

> **Diqqat: oxiridagi nuqta.** Usiz Django ortiqcha papka yaratadi va
> loyiha ikki qavat chuqurga tushib ketadi.

Nima paydo bo'ldi:

| Fayl | Vazifasi |
|---|---|
| `manage.py` | Barcha buyruqlar shu orqali: `migrate`, `runserver`, `createsuperuser` |
| `config/settings.py` | Sozlamalar: baza, tillar, o'rnatilgan app'lar |
| `config/urls.py` | Manzillar. Bizda faqat `/admin/` bo'ladi |

### App yaratamiz

```bash
python manage.py startapp shop
```

**App nima ekanini tushuntiring:**

> "Django'da loyiha — bu app'lar to'plami. Har bir app — mustaqil modul.
> Bizda bitta `shop` app'i bo'ladi: mahsulotlar, kategoriyalar. Katta loyihada
> `users`, `orders`, `payments` alohida bo'lardi."

### `settings.py` ni sozlang

```python
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'shop',                          # ← QO'SHING
]

LANGUAGE_CODE = 'uz'                 # ← o'zgartiring
TIME_ZONE = 'Asia/Tashkent'          # ← o'zgartiring
```

> **`TIME_ZONE` ni unutmang.** Aks holda statistika UTC bo'yicha hisoblanadi
> va "bugungi buyurtmalar" 5 soatga siljib ketadi.

---

## 3-qism. Modellar (25 daqiqa)

### `data.py` ni doskaga chizib, jadvalga aylantiring

```
data.py:
  "burger": {"nom": "🍔 Burgerlar", "mahsulotlar": [...]}
                    ↓
Jadval: Category
  ┌────┬───────────┬───────┬────────┬──────┐
  │ id │ nom       │ emoji │ tartib │ faol │
  ├────┼───────────┼───────┼────────┼──────┤
  │ 1  │ Burgerlar │ 🍔    │ 1      │ ha   │
  └────┴───────────┴───────┴────────┴──────┘
```

### `shop/models.py`

```python
from django.db import models


class Category(models.Model):
    nom = models.CharField("Nomi", max_length=120, unique=True)
    emoji = models.CharField("Emoji", max_length=8, blank=True, default="")
    tartib = models.PositiveIntegerField("Tartib", default=0)
    faol = models.BooleanField("Faol", default=True)

    class Meta:
        verbose_name = "Kategoriya"
        verbose_name_plural = "Kategoriyalar"
        ordering = ("tartib", "nom")

    def __str__(self):
        return f"{self.emoji} {self.nom}".strip()
```

**Har bir qismni tushuntiring:**

| Element | Ma'nosi |
|---|---|
| `class Category(models.Model)` | Bitta **jadval** |
| `nom = models.CharField(...)` | Bitta **ustun** |
| `"Nomi"` (birinchi argument) | Admin panelda ko'rinadigan yorliq |
| `max_length=120` | `CharField` uchun **majburiy** |
| `unique=True` | Ikkita bir xil nom bo'lmaydi |
| `default=""` | Yangi yozuv uchun boshlang'ich qiymat |
| `class Meta` | Jadval haqidagi sozlamalar |
| `ordering` | Doim shu tartibda chiqadi |
| `__str__` | Obyekt qanday ko'rinishda chiqishi |

> **`verbose_name` ni tashlab ketmang.** Usiz admin panelda "Categorys" deb
> chiqadi — chunki Django ingliz tilida ko'plik yasaydi.

### Ikkinchi model va bog'lanish

```python
class Product(models.Model):
    kategoriya = models.ForeignKey(
        Category, on_delete=models.CASCADE, related_name="mahsulotlar",
        verbose_name="Kategoriya",
    )
    nom = models.CharField("Nomi", max_length=180)
    tavsif = models.TextField("Tavsif", blank=True, default="")
    narx = models.DecimalField("Narx", max_digits=12, decimal_places=2)
    faol = models.BooleanField("Faol", default=True)
    tartib = models.PositiveIntegerField("Tartib", default=0)
    yaratilgan = models.DateTimeField("Yaratilgan", auto_now_add=True)

    class Meta:
        verbose_name = "Mahsulot"
        verbose_name_plural = "Mahsulotlar"
        ordering = ("tartib", "nom")

    def __str__(self):
        return self.nom
```

### `ForeignKey` — doskaga chizing

```
Category (1)  ──────▶  Product (ko'p)
  Burgerlar              Klassik burger
                         Chizburger
                         Double burger
```

### `on_delete` — muhim savol

> "Kategoriya o'chirilsa, uning mahsulotlari nima bo'ladi?"

| Variant | Nima bo'ladi | Qachon ishlatiladi |
|---|---|---|
| `CASCADE` | Mahsulotlar ham o'chadi | Kategoriya — mahsulotning "uyi" |
| `PROTECT` | O'chirishga **yo'l qo'ymaydi** | Buyurtmadagi mahsulot |
| `SET_NULL` | Bog'lanish bo'shaydi | Kuryer o'chsa, buyurtma qolsin |

> "Bizda `CASCADE` — kategoriyasiz mahsulotning ma'nosi yo'q. Lekin
> **buyurtmadagi** mahsulot uchun `PROTECT` ishlatamiz — 8-darsda ko'ramiz."

### `DecimalField` — nima uchun `FloatField` emas

```python
>>> 0.1 + 0.2
0.30000000000000004        # ← FloatField shunday xatolar beradi
```

> "Pul bilan ishlaganda **hech qachon** `FloatField` ishlatmang. Bir tiyin
> xato ming marta ko'payadi. `DecimalField` aniq hisoblaydi."

`max_digits=12, decimal_places=2` → maksimum `9999999999.99`

---

## 4-qism. Migratsiya (15 daqiqa)

```bash
python manage.py makemigrations shop
```

```
Migrations for 'shop':
  shop/migrations/0001_initial.py
    + Create model Category
    + Create model Product
```

**To'xtang va faylni oching:** `shop/migrations/0001_initial.py`

> "Ko'ryapsizmi — bu Python kodi. Django sizning modelingizni o'qib, bazani
> qanday o'zgartirish kerakligini **yozib qo'ydi**. Lekin hali bajarmadi."

```bash
python manage.py migrate
```

**Ikkovining farqini doskaga yozing:**

```
makemigrations  →  REJA yozadi   (fayl yaratadi, bazaga tegmaydi)
migrate         →  REJANI BAJARADI (bazani o'zgartiradi)
```

> "Nima uchun ikki qadam? Chunki reja — bu **fayl**, uni git'ga qo'shasiz.
> Jamoadagi boshqa dasturchi `migrate` qilsa, uning bazasi ham xuddi shunday
> bo'ladi. Bu — bazaning versiya nazorati."

`db.sqlite3` fayli paydo bo'ldi — bu butun baza.

---

## 5-qism. Admin panel (20 daqiqa)

### Superuser

```bash
python manage.py createsuperuser
```

Login, email, parol so'raydi. Parol yozilganda **ekranda ko'rinmaydi** — bu normal.

### Ishga tushiring

```bash
python manage.py runserver
```

Brauzerda: **http://127.0.0.1:8000/admin/**

Kiring. **Mahsulotlar ko'rinmaydi** — chunki hali ro'yxatga olmadik.

### `shop/admin.py`

Eng oddiy variant:

```python
from django.contrib import admin
from shop.models import Category, Product

admin.site.register(Category)
admin.site.register(Product)
```

Sahifani yangilang — jadvallar paydo bo'ldi. Bitta mahsulot qo'shib ko'ring.

> "Uch qator kod evaziga to'liq CRUD oldik: yaratish, ko'rish, tahrirlash,
> o'chirish. Buni qo'lda yozsangiz — bir hafta."

### Endi chiroyli qilamiz

```python
from django.contrib import admin
from shop.models import Category, Product

admin.site.site_header = "Mening botim — boshqaruv"
admin.site.index_title = "Boshqaruv paneli"


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("__str__", "tartib", "faol", "mahsulot_soni")
    list_editable = ("tartib", "faol")
    search_fields = ("nom",)

    @admin.display(description="Mahsulotlar")
    def mahsulot_soni(self, obj):
        return obj.mahsulotlar.count()


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("nom", "kategoriya", "narx", "faol", "tartib")
    list_editable = ("narx", "faol", "tartib")
    list_filter = ("kategoriya", "faol")
    search_fields = ("nom", "tavsif")
```

Har birini **qo'shib, sahifani yangilab** ko'rsating:

| Sozlama | Natija |
|---|---|
| `list_display` | Ro'yxatda qaysi ustunlar chiqadi |
| `list_editable` | **Ro'yxatning o'zida** tahrirlash — ochmasdan |
| `list_filter` | O'ng tomonda filtr paneli |
| `search_fields` | Yuqorida qidiruv maydoni |
| `mahsulot_soni` | Hisoblangan ustun — `related_name` shu yerda ishladi |

**`list_editable` ni albatta ko'rsating** — narxni ro'yxatdan turib
o'zgartiring, "Save" bosing. Bu do'kon egasi uchun eng kerakli narsa.

---

## 6-qism. Eski ma'lumotni ko'chiramiz (5 daqiqa)

Qo'lda 7 ta mahsulot kiritish zerikarli. Buyruq yozamiz.

```bash
mkdir -p shop/management/commands
touch shop/management/__init__.py shop/management/commands/__init__.py
```

`shop/management/commands/seed.py`:

```python
from decimal import Decimal
from django.core.management.base import BaseCommand

from data import CATEGORIES
from shop.models import Category, Product


class Command(BaseCommand):
    help = "data.py dagi mahsulotlarni bazaga ko'chiradi"

    def handle(self, *args, **options):
        for tartib, (kalit, kat) in enumerate(CATEGORIES.items(), 1):
            emoji, _, nom = kat["nom"].partition(" ")
            kategoriya, _ = Category.objects.get_or_create(
                nom=nom or kalit, defaults={"emoji": emoji, "tartib": tartib})

            for i, m in enumerate(kat["mahsulotlar"], 1):
                Product.objects.get_or_create(
                    kategoriya=kategoriya, nom=m["nom"],
                    defaults={"tavsif": m["tavsif"], "narx": Decimal(m["narx"]), "tartib": i})

        self.stdout.write(self.style.SUCCESS(
            f"Bazada: {Category.objects.count()} kategoriya, {Product.objects.count()} mahsulot."))
```

```bash
python manage.py seed
```

> "`get_or_create` — bor bo'lsa oladi, yo'q bo'lsa yaratadi. Shuning uchun
> buyruqni ikki marta ishlatsangiz ham dublikat chiqmaydi. Sinab ko'ring."

Admin panelni yangilang — 3 kategoriya, 7 mahsulot turibdi.

**Yakuniy gap:**

> "Endi `data.py` bizga kerak emas. Lekin bot hali undan o'qiyapti.
> **Keyingi darsda** botni bazaga ulaymiz."

---

## Dars natijasi

| Amal | Natija |
|---|---|
| `python manage.py runserver` | Admin panel `127.0.0.1:8000/admin/` da ochiladi |
| Admin panelda narx o'zgartirish | Bazada saqlanadi |
| `python manage.py seed` | 3 kategoriya, 7 mahsulot |
| Bot | Hali ishlayapti, lekin `data.py` dan o'qiyapti |

Tayyor kod: `darslar/6-dars/` (admin: `admin` / `admin12345`)

---

## Uy vazifasi

1. `Product` ga **`chegirma_narx`** maydonini qo'shing (bo'sh bo'lishi mumkin).
   `makemigrations` + `migrate` qiling
2. Admin panelda mahsulotlarni **narx bo'yicha** saralash imkonini qo'shing
   (maslahat: `ordering` ni `Meta` da emas, `ModelAdmin` da bering)
3. Yangi kategoriya va 3 ta mahsulotni **admin panel orqali** qo'shing
4. `Category` ga `tavsif` maydonini qo'shing va admin panelda ko'rsating

---

## Tez-tez chiqadigan xatolar

| Xato | Sabab | Yechim |
|---|---|---|
| `No installed app with label 'shop'` | `INSTALLED_APPS` ga qo'shilmagan | `settings.py` ga `'shop',` qo'shing |
| `no such table: shop_product` | `migrate` qilinmagan | `python manage.py migrate` |
| `You are trying to add a non-nullable field` | Mavjud jadvalga `default`siz maydon qo'shildi | `default=` bering yoki `null=True` |
| Admin panelda model ko'rinmaydi | `admin.py` da ro'yxatga olinmagan | `@admin.register(Model)` |
| `CharField must define a max_length` | `max_length` yo'q | Qo'shing |
| Ko'plik "Categorys" | `verbose_name_plural` yo'q | `Meta` ga qo'shing |
| `seed` da `ModuleNotFoundError: data` | Loyiha ildizidan ishga tushirilmagan | `cd` qilib, `manage.py` yonidan ishlating |
