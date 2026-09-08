# Aiogram kursi — o'qituvchi uchun yo'riqnoma

13 dars. Har bir darsda **`DARS.md`** (siz o'qiydigan stsenariy) va
**ishlaydigan kod** bor.

---

## Darslar ro'yxati

| # | Mavzu | Dars oxirida ishlaydigan narsa | Vaqt | Kod |
|---|---|---|---|---|
| [1](1-dars/DARS.md) | Birinchi bot | `/start`, `/help`, echo | 70 daq | `1-dars/` |
| [2](2-dars/DARS.md) | Reply klaviatura | Doimiy menyu, mahsulotlar ro'yxati | 70 daq | `2-dars/` |
| [3](3-dars/DARS.md) | Inline + callback | Katalog aylanadi, chat toza qoladi | 80 daq | `3-dars/` |
| [4](4-dars/DARS.md) | Struktura + savat | 7 faylga bo'lindi, savat ishlaydi | 90 daq | `4-dars/` |
| [5](5-dars/DARS.md) | FSM | Ko'p qadamli buyurtma rasmiylashtirish | 90 daq | `5-dars/` |
| [6](6-dars/DARS.md) | **Django ulanadi** | Admin panel, modellar, migratsiya | 90 daq | `6-dars/` |
| [7](7-dars/DARS.md) | **Servis qatlami** | Bot bazadan o'qiydi | 90 daq | `7-dars/` |
| [8](8-dars/DARS.md) | Savat va buyurtma bazada | Buyurtma tarixi, narx muzlatiladi | 90 daq | `8-dars/` |
| [9](9-dars/DARS.md) | Rollar va middleware | Mijoz / kuryer / admin | 90 daq | `9-dars/` |
| [10](10-dars/DARS.md) | Admin oqimi | Bildirishnoma, tasdiqlash | 90 daq | `10-dars/` |
| [11](11-dars/DARS.md) | Kuryer oqimi | **To'liq sikl yopiladi** | 90 daq | `11-dars/` |
| [12](12-dars/DARS.md) | Testlash | `pytest -q` → 28 passed | 90 daq | `12-dars/` |
| [13](13-dars/DARS.md) | Deploy | Bot serverda 24/7 ishlaydi | 90 daq | `13-dars/` |

**Jami:** ~19 soat dars.

> **Har bir dars papkasi mustaqil va ishlaydi.** 9–13 darslar ham o'z kod
> papkasiga ega — 8-darsning davomi sifatida qurilgan. Asosiy loyiha
> (`bot/`, `core/`) esa shu yondashuvning kattaroq, ishlab chiqarishga
> tayyor varianti.

---

## Har bir `DARS.md` ichida nima bor

| Bo'lim | Vazifasi |
|---|---|
| **Maqsad** | Bir jumlada — dars nima uchun |
| **Vazifalar** | O'quvchi dars oxirida nima qila olishi (belgilab boring) |
| **Yangi tushunchalar** | Ro'yxat — takrorlash uchun |
| **Yaratiladigan fayllar** | Daraxt ko'rinishida |
| **Qismlar** | Tahtada nima aytish → qaysi kod → ishga tushirish → natija |
| **Ataylab xato** | Buzib ko'rsatib, sababini tushuntirish |
| **Uy vazifasi** | 4 ta topshiriq |
| **Tez-tez chiqadigan xatolar** | Xato → sabab → yechim jadvali |

---

## Muhim tamoyillar

**1. Django 6-darsda boshlanadi, 1-darsda emas.**
Dastlabki 5 darsda mahsulotlar oddiy Python lug'atida. 6-darsga kelib o'quvchi
o'zi so'raydi: *"narxni o'zgartirish uchun har safar kodga kirish kerakmi?"*
Aynan shu paytda Django admin **javob** bo'lib keladi.

**2. Har bir dars papkasi — mustaqil loyiha.**
2-dars 1-darsning yamog'i emas. O'quvchi xohlasa oldingi kodini davom ettiradi,
xohlasa yangi papkadan boshlaydi.

**3. Har darsda bitta narsani ataylab buzing.**
20 ta tuzoq jadvalidan faqat shu yo'l bilan yodda qoladi:

| Dars | Nimani buzasiz | Nima bo'ladi |
|---|---|---|
| 1 | `echo` ni yuqoriga ko'chirasiz | `/start` ishlamay qoladi |
| 2 | `resize_keyboard` ni olib tashlaysiz | Tugmalar ulkan bo'ladi |
| 3 | `call.answer()` ni yozmaysiz | Tugmada soat aylanaveradi |
| 4 | `common.router` ni yuqoriga ko'chirasiz | Savat tugmasi ishlamay qoladi |
| 5 | Desktop'da lokatsiya tugmasini bosasiz | Hech nima bo'lmaydi |
| 7 | Servisdan model qaytarasiz | `SynchronousOnlyOperation` |
| 8 | Narxni oshirasiz | Eski chek o'zgarmaydi (bu — to'g'ri) |

**4. Dars tuzilishi:** slayd (15 daq) → birga kod yozish (40 daq) →
o'quvchi o'zi qo'shimcha qiladi (20 daq).

---

## Ishga tushirish

**1–5 darslar** (Django yo'q):

```bash
cd darslar/1-dars
cp .env.example .env          # ichiga tokenni yozing
python main.py
```

**6–13 darslar** (Django bor):

```bash
cd darslar/6-dars
python manage.py migrate
python manage.py seed
python manage.py createsuperuser
python manage.py runserver        # 1-terminal: admin panel
python manage.py runbot           # 2-terminal: bot (7-darsdan boshlab)
```

Tayyor admin: `admin` / `admin12345`

**9–11 darslar** — asosiy loyiha (`bot/`, `core/`):

```bash
cd /Users/macbookm4pro/AIOGRAM_PRO
python manage.py botcheck         # tayyorlikni tekshiradi
python manage.py runbot
```

> **Muhim:** har bir o'quvchida **o'z boti** bo'lishi kerak. Bitta token bilan
> bir vaqtda faqat bitta bot ishlaydi — aks holda `TelegramConflictError`.

---

## Qo'shimcha materiallar

| Nima | Qayerda | Kimga |
|---|---|---|
| Prezentatsiya (78 slayd) | `presentation/index.html` | Dars vaqtida |
| To'liq qo'llanma | `BOT_YOZISH_QOLLANMA.md` | Uy vazifasi, ma'lumotnoma |
| Universal retsept | Qo'llanma 16-bo'lim | 11-darsdan keyin |
| Asosiy loyiha | `bot/`, `core/`, `tests/` | 9–11 darslar uchun |
