# Amaliy topshiriqlar

12 ta topshiriq: 8 tasi bot bo'yicha, 4 tasi Docker bo'yicha.

---

## Qanday boshlash

Hamma topshiriqlar **13-dars kodidan** boshlanadi. O'zingizga nusxa oling:

```bash
cp -r darslar/13-dars mening_topshirig_im
cd mening_topshirig_im
cp .env.example .env
python manage.py migrate
python manage.py seed
python -m pytest -q
```

Oxirgi buyruq `28 passed` ko'rsatishi kerak. Ko'rsatmasa — topshiriqni boshlamang,
avval muhitni tuzating.

## Topshirish qoidalari

- Har bir topshiriq **testi bilan** topshiriladi
- `python -m pytest -q` yashil bo'lishi shart — eski testlar ham buzilmasin
- Handler'da ORM yozilmaydi, servis `dict` qaytaradi, matnlar handler ichida
  qotib qolmaydi — `test_arxitektura.py` buni tekshiradi
- Model o'zgarsa — migratsiya ham topshiriladi

## Baholash

| Daraja | Topshiriqlar | Ball |
|---|---|---|
| ⭐ oson | 1, 2, 9 | 5 ball |
| ⭐⭐ o'rta | 3, 4, 5, 10, 11 | 10 ball |
| ⭐⭐⭐ qiyin | 6, 7, 8, 12 | 15 ball |

**Jami:** 135 ball.

---

## 1-qism. Bot bo'yicha topshiriqlar

### 1. Mahsulot qidiruvi · ⭐ oson

Menyuga `🔍 Qidirish` tugmasi qo'shing. Foydalanuvchi so'z yozadi, bot mos
mahsulotlarni inline tugmalar bilan chiqaradi.

**Talablar**

- [ ] `services.py` da `qidiruv(matn)` — `nom__icontains`, faqat `faol=True`, `dict` qaytaradi
- [ ] Yangi FSM holati: `Qidiruv.matn`
- [ ] 2 harfdan qisqa so'rov rad etiladi
- [ ] Natija yo'q bo'lsa "topilmadi" deyiladi
- [ ] Natijadagi tugma to'g'ridan-to'g'ri mahsulot kartasini ochadi

**Maslahat:** tugmaga `ProductCB(action="open", ...)` bering — mavjud handler o'zi ishlaydi.

**Mavzular:** 5-dars (FSM), 7-dars (servis qatlami)

---

### 2. Minimal buyurtma summasi · ⭐ oson

Hozir `buyurtma_yaratish` summani tekshirmaydi — 5 000 so'mlik buyurtma ham
o'tib ketadi.

**Talablar**

- [ ] 30 000 so'mdan kam savatda «Buyurtma berish» bosilsa:
      *"Yana 18 000 so'mlik mahsulot qo'shing"*
- [ ] Tekshiruv **servisda ham** bo'lsin, faqat handler'da emas
- [ ] Test: 1 ta Coca-Cola (12 000) bilan buyurtma yaratilmaydi

**Nima uchun servisda ham:** handler'ni chetlab o'tib callback'ni qo'lda yuborish
mumkin. Himoya faqat tugmada bo'lsa — u himoya emas.

**Mavzular:** 7-dars (servis qatlami), 8-dars (buyurtma)

---

### 3. Buyurtmaga izoh · ⭐⭐ o'rta

Manzildan keyin *"Izoh qoldirasizmi? (domofon, qavat)"* qadami.

**Talablar**

- [ ] `Order` ga `izoh` maydoni + migratsiya (`blank=True, default=""`)
- [ ] `Checkout` ga yangi holat, `⏭ O'tkazib yuborish` tugmasi bilan
- [ ] Izoh tasdiq ekranida, admin kartasida va kuryer kartasida ko'rinadi
- [ ] Mavjud buyurtmalar migratsiyadan keyin buzilmaydi

**Maslahat:** `events.buyurtma_matni()` ni bir joyda o'zgartirsangiz, admin va
kuryer kartasi birdaniga yangilanadi.

**Mavzular:** 5-dars (FSM), 6-dars (migratsiya), 10-dars (hodisalar)

---

### 4. Mijoz buyurtmani bekor qiladi · ⭐⭐ o'rta

«📦 Buyurtmalarim» da har bir buyurtma yonida `❌ Bekor qilish` tugmasi.

**Talablar**

- [ ] Faqat `yangi` holatda ishlaydi; `yolda` bo'lsa rad etiladi
- [ ] Faqat **egasi** bekor qila oladi
- [ ] `OrderStatusLog` ga yoziladi, adminga xabar ketadi
- [ ] Test: begona foydalanuvchi callback yuborsa holat o'zgarmaydi

**Maslahat:** 11-darsdagi `mijoz_qabul_qildi` funksiyasiga qarang — egalik
tekshiruvi aynan shunday yoziladi.

**Mavzular:** 10-dars (holat tarixi), 11-dars (egalikni tekshirish)

---

### 5. Admin reklama tarqatadi · ⭐⭐ o'rta

Admin panelda `📣 Reklama` → matn yozadi →
*"N ta foydalanuvchiga yuboriladi. Tasdiqlaysizmi?"* → yuboradi.

**Talablar**

- [ ] FSM: matn → tasdiq
- [ ] `notify.fan_out` ishlatiladi (pauza bilan)
- [ ] Bloklangan foydalanuvchilarga yuborilmaydi
- [ ] Oxirida: *"Yuborildi: 47, xato: 3"*
- [ ] `BroadcastLog` modeli — kim, qachon, nechtaga yubordi

**Diqqat:** `fan_out` dagi pauzani olib tashlamang. Telegram sekundiga ~30 ta
xabardan ko'pini qabul qilmaydi va botni vaqtincha bloklaydi.

**Mavzular:** 5-dars (FSM), 10-dars (`fan_out`, limitlar)

---

### 6. Kuryerga baho · ⭐⭐⭐ qiyin

Mijoz «Qabul qildim» bosgach: *"Kuryerni baholang"* va 1–5 yulduz tugmalari.

**Talablar**

- [ ] `Baho` modeli: buyurtma (`OneToOneField`), ball, vaqt
- [ ] Bitta buyurtmaga faqat bir marta baho — bazada `unique`
- [ ] Kuryer `📊 Statistikam` da o'rtacha reytingi: `⭐ 4.7 (23 ta baho)` — `Avg` bilan
- [ ] Admin panelda baholar ro'yxati
- [ ] Faqat buyurtma egasi baholay oladi

**Mavzular:** 8-dars (`OneToOneField`, constraint), 11-dars (kuryer oqimi)

---

### 7. Promokod · ⭐⭐⭐ qiyin

To'lov qadamidan oldin *"Promokodingiz bormi?"* qadami.

**Talablar**

- [ ] `Promo` modeli: kod, foiz, amal qilish muddati, ishlatish limiti, ishlatilgan soni
- [ ] Muddati o'tgan yoki limiti tugagan kod rad etiladi
- [ ] Chegirma `Order` ga **nusxalanadi** (`chegirma` maydoni)
- [ ] **Poyga holati:** limiti 1 bo'lgan kodni ikki kishi bir vaqtda ishlata olmasin

**Maslahat:** 11-darsdagi `kuryer_olish` bilan bir xil naqsh — shartli `update()`
va `F("ishlatilgan") + 1`. Python'dagi `if` bu yerda kech qoladi.

**Mavzular:** 8-dars (narxni muzlatish, `F()`), 11-dars (poyga holati)

---

### 8. Testlar bilan qulflash · ⭐⭐⭐ qiyin

2, 4 va 7-topshiriqlar uchun testlar yozing.

**Talablar**

- [ ] Minimal summa: chegaradan past va yuqori
- [ ] Bekor qilish: egasi / begona / noto'g'ri holat
- [ ] Promokod: muddati o'tgan, limiti tugagan, **ikki kishi bir vaqtda**
- [ ] `test_arxitektura.py` ga yangi qoida: `keyboards.py` `services` ni import qilmasin

**Mavzular:** 12-dars (testlash)

---

## 2-qism. Docker bo'yicha topshiriqlar

Bu topshiriqlar 13-dars fayllaridagi **haqiqiy kamchiliklarni** tuzatadi.
Boshlashdan oldin Docker Desktop ishga tushirilgan bo'lsin:

```bash
docker info
```

---

### 9. `.dockerignore` va sirlar xavfsizligi · ⭐ oson

Hozir `Dockerfile` da `COPY . .` bor, `.dockerignore` esa yo'q. Natijada
`db.sqlite3`, `__pycache__` va papkada bo'lsa — **tokenli `.env`** image ichiga
tushib qoladi. Image'ni kim olsa, token uniki.

**Talablar**

- [ ] `.dockerignore`: `.env`, `.venv/`, `db.sqlite3`, `__pycache__/`, `.git/`, `media/`
- [ ] Tekshiruv: bu fayllar image ichida yo'q
- [ ] Image hajmini oldin va keyin solishtiring

**Tekshirish buyruqlari**

```bash
docker build -t mybot .
```

```bash
docker run --rm mybot ls -a
```

```bash
docker images mybot
```

**Mavzular:** 13-dars (Docker), 1-dars (token xavfsizligi)

---

### 10. Toza ishga tushirish: migratsiya va healthcheck · ⭐⭐ o'rta

Hozir `depends_on: [db, redis]` faqat konteyner **boshlanishini** kutadi,
PostgreSQL **tayyor bo'lishini** emas. Migratsiya ham avtomatik ishlamaydi.

**Talablar**

- [ ] `depends_on` → `condition: service_healthy` (db'da healthcheck allaqachon bor)
- [ ] Alohida `migrate` servisi: `python manage.py migrate`, bir marta ishlaydi
- [ ] `web` va `bot` → `condition: service_completed_successfully` bilan `migrate` ni kutadi
- [ ] Noldan, qo'lda hech qanday buyruqsiz ishga tushadi

**Tekshirish buyruqlari**

```bash
docker compose down -v
```

```bash
docker compose up -d
```

```bash
docker compose ps
```

`migrate` — `exited (0)`, qolganlari — `running` bo'lishi kerak.

**Mavzular:** 6-dars (migratsiya), 13-dars (Docker Compose)

---

### 11. FSM'ni Redis'ga ulash · ⭐⭐ o'rta

`config/settings.py` da `USE_REDIS` sozlamasi bor, lekin
`shop/management/commands/runbot.py` dagi `dispatcher_yasash()` doim
`MemoryStorage()` ishlatadi — sozlama e'tiborsiz qolyapti. Natijada bot
qayta ishga tushsa, buyurtma rasmiylashtirayotgan foydalanuvchi o'rtada
qolib ketadi.

**Talablar**

- [ ] `USE_REDIS=1` bo'lsa `RedisStorage.from_url(settings.REDIS_URL)`, aks holda `MemoryStorage`
- [ ] Testlar Redis'siz ishlashda davom etadi
- [ ] Tekshiruv: bot restartdan keyin FSM holati saqlanadi

**Tekshirish tartibi**

1. Botda buyurtmani boshlang va ismingizni yozing
2. Botni qayta ishga tushiring:

```bash
docker compose restart bot
```

3. Telefon raqamingizni yozing — oqim **davom etishi** kerak

**Maslahat:** `from aiogram.fsm.storage.redis import RedisStorage`.
`redis` paketi `requirements.txt` da allaqachon bor.

**Mavzular:** 5-dars (FSM storage), 13-dars (Redis)

---

### 12. Production image · ⭐⭐⭐ qiyin

**Talablar**

- [ ] Konteyner `root` emas, alohida foydalanuvchi bilan ishlaydi (`USER botuser`)
- [ ] Admin panel gunicorn ostida ham CSS bilan ochiladi — hozir statik fayllar
      berilmaydi (`collectstatic` + `whitenoise`)
- [ ] Bot yiqilsa o'zi qayta ko'tarilishini isbotlang
- [ ] Qisqa hisobot: image hajmi, ishga tushish vaqti, loglardan parcha

**Qayta ko'tarilishni tekshirish**

`.env` ga ataylab noto'g'ri token qo'ying va konteynerlarni qayta yarating:

```bash
docker compose up -d --force-recreate bot
```

Bir necha soniyadan keyin qayta ishga tushishlar sonini ko'ring — u o'sib borishi kerak:

```bash
docker inspect -f '{{.RestartCount}}' $(docker compose ps -q bot)
```

Keyin tokenni to'g'rilab, qaytadan yarating.

**Mavzular:** 13-dars (Docker, systemd, production ro'yxati)

---

## Qayerdan yordam olish

| Savol | Qayerga qarash |
|---|---|
| FSM qanday ishlaydi | `darslar/5-dars/DARS.md` |
| Servis nima uchun `dict` qaytaradi | `darslar/7-dars/DARS.md` |
| Narx nima uchun nusxalanadi | `darslar/8-dars/DARS.md` |
| Poyga holati | `darslar/11-dars/DARS.md` |
| Test qanday yoziladi | `darslar/12-dars/DARS.md` |
| Docker va deploy | `darslar/13-dars/DARS.md` |
| Umumiy qo'llanma | `BOT_YOZISH_QOLLANMA.md` |
