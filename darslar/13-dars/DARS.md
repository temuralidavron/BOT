# 13-dars — Serverga chiqarish (deploy)

| | |
|---|---|
| **Davomiyligi** | 90 daqiqa |
| **Oldindan kerak** | 12-dars tugagan bo'lsin |
| **Tayyor kod** | `darslar/13-dars/` — botcheck, Docker, systemd |
| **Oldingi darsdan farqi** | Bot kompyuterdan **serverga** ko'chadi |

## Maqsad

Bot 24/7 ishlasin: kompyuter o'chsa ham, xato chiqsa ham o'zi qayta ko'tarilsin.

## Vazifalar — dars oxirida o'quvchi buni qila oladi

- [ ] Sozlamalarni `.env` orqali muhitga moslashtiradi
- [ ] SQLite → PostgreSQL, MemoryStorage → Redis o'tkazadi
- [ ] Tayyorlikni tekshiruvchi buyruq yozadi
- [ ] `systemd` xizmati yozadi yoki Docker Compose bilan ko'taradi
- [ ] Deploy ketma-ketligini biladi va nima uchun shu tartibda ekanini aytadi

## Yangi tushunchalar

`DEBUG=False` · `ALLOWED_HOSTS` · `SECRET_KEY` · PostgreSQL · `RedisStorage` ·
`collectstatic` · `systemd` · `Restart=always` · Docker Compose · `journalctl`

## Yaratiladigan fayllar

```
mening_botim/
├── requirements.txt
├── .env.example
├── Dockerfile
├── docker-compose.yml
├── mybot.service                          ← systemd
├── deploy.sh
├── config/settings.py                     ← muhitga moslashadi
└── shop/management/commands/botcheck.py   ← YANGI
```

---

## 1-qism. Nima uchun kompyuter yaramaydi (5 daqiqa)

> "Bot hozir sizning kompyuteringizda ishlayapti. Kompyuter uxlasa — bot
> o'ladi. Internetni uzsangiz — o'ladi. Terminal yopilsa — o'ladi.
> Mijozlar esa kechasi soat 2 da ham buyurtma beradi."

---

## 2-qism. Sozlamalar muhitga moslashsin (20 daqiqa)

### Bitta kod — ikki muhit

`config/settings.py`:

```python
SECRET_KEY = os.getenv('DJANGO_SECRET_KEY') or 'django-insecure-...'
DEBUG = os.getenv('DJANGO_DEBUG', '1') == '1'
ALLOWED_HOSTS = os.getenv('DJANGO_ALLOWED_HOSTS', '*').split(',')
```

> "Kod bir xil qoladi. Farq faqat `.env` faylida. Bu — 12 faktorli ilova
> tamoyili: **sozlama koddan tashqarida**."

### Baza — shartli

```python
if os.getenv("DB_NAME"):
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.getenv("DB_NAME"),
            "USER": os.getenv("DB_USER", "postgres"),
            "PASSWORD": os.getenv("DB_PASSWORD", ""),
            "HOST": os.getenv("DB_HOST", "localhost"),
            "PORT": os.getenv("DB_PORT", "5432"),
        }
    }
else:
    DATABASES = {
        "default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "db.sqlite3"}
    }
```

> "`DB_NAME` berilsa PostgreSQL, berilmasa SQLite. O'quvchi uyda hech nima
> o'rnatmasdan ishlaydi, serverda esa PostgreSQL."

**Nima uchun PostgreSQL kerak:**

> "SQLite bir vaqtda **bitta yozuvchini** ko'taradi. Bizda ikkita jarayon bor:
> bot va admin panel. Ular to'qnashadi — `database is locked`."

### `DEBUG=True` xavfi — ko'rsating

Xato sahifasini oching — u yerda butun `settings`, baza paroli, fayl yo'llari
ko'rinadi.

> "`DEBUG=True` bilan serverga chiqarish — eshikni ochiq qoldirish."

---

## 3-qism. Tayyorlik tekshiruvi (25 daqiqa)

> "Deploy'dan oldin nimalarni tekshirish kerak? Ro'yxatni yodlab yurmaymiz —
> **buyruq yozamiz**."

```bash
python manage.py botcheck
```

### Nimalarni tekshiradi

| Bo'lim | Tekshiruv |
|---|---|
| Sozlamalar | `BOT_TOKEN` bormi, formati to'g'rimi, `ADMIN_IDS`, `DEBUG` |
| Baza | Ulanish, migratsiyalar, superuser, production'da SQLite emasmi |
| Katalog | Mahsulot bormi, bo'sh kategoriya bormi |
| Rollar | Admin bormi, kuryer bormi, smenada kim bor, kutayotgan buyurtma |
| Telegram | Token haqiqiymi, webhook polling'ga xalaqit bermayaptimi |

### Eng muhim tafsilot

```python
def _token(self):
    token = settings.BOT_TOKEN
    if not token:
        self._xato("BOT_TOKEN topilmadi",
                   ".env faylini oching va BOT_TOKEN=... qatorini to'ldiring")
        return None
    if ":" not in token or not token.split(":")[0].isdigit():
        self._xato("BOT_TOKEN formati noto'g'ri",
                   "To'g'ri ko'rinish: 123456789:AAH...")
        return None
    self._qator(OK, f"BOT_TOKEN o'qildi (bot id: {token.split(':')[0]})")
    return token
```

> "Har bir muammoga **aniq yechim** yozib bering. 'Xato' deb yozish foydasiz.
> 'Webhook o'rnatilgan → uni o'chiring' — foydali."

### Natijasi

```
  Katalog
  ──────────────────────────────────────────────
  ✅ Katalog: 3 kategoriya, 7 mahsulot

  Rollar
  ──────────────────────────────────────────────
  ✅ Adminlar: bazada 1 ta, .env da 1 ta
  ✅ Kuryerlar: 1 ta (1 tasi smenada)

  Telegram
  ──────────────────────────────────────────────
  ✅ Bot topildi: @my_delivery_bot
  ✅ Webhook o'rnatilmagan — long polling uchun tayyor
```

Sinab ko'rsating: `.env` dan `BOT_TOKEN` ni o'chiring va qayta ishlating —
aniq yo'riqnoma chiqadi.

---

## 4-qism. systemd (20 daqiqa)

`mybot.service` → `/etc/systemd/system/mybot.service`:

```ini
[Unit]
Description=Telegram bot
After=network.target postgresql.service

[Service]
Type=simple
User=botuser
WorkingDirectory=/srv/mybot
EnvironmentFile=/srv/mybot/.env
ExecStart=/srv/mybot/.venv/bin/python manage.py runbot
Restart=always
RestartSec=5
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now mybot
sudo systemctl status mybot
journalctl -u mybot -f          # jonli loglar
```

**`Restart=always` ni ta'kidlang:**

> "Bot xato bilan yiqilsa, systemd uni 5 soniyada qayta ko'taradi. Siz uxlab
> yotgan bo'lasiz, bot esa ishlab turadi."

Sinab ko'rsating: `sudo systemctl kill mybot` → `status` → o'zi ko'tarilgan.

**`EnvironmentFile`** — `.env` ni systemd o'zi o'qiydi, `WorkingDirectory` esa
`manage.py` qayerdaligini aytadi. Ikkalasi ham bo'lishi shart.

---

## 5-qism. Docker Compose (15 daqiqa)

```yaml
services:
  web:
    build: .
    command: gunicorn config.wsgi:application --bind 0.0.0.0:8000
    env_file: .env
    environment:
      DB_HOST: db
      REDIS_URL: redis://redis:6379/0
    depends_on: [db, redis]
    ports: ["8000:8000"]
    restart: always

  bot:
    build: .
    command: python manage.py runbot          # bir xil image, boshqa buyruq
    env_file: .env
    environment:
      DB_HOST: db
      REDIS_URL: redis://redis:6379/0
    depends_on: [db, redis]
    restart: always

  db:
    image: postgres:17-alpine
    environment:
      POSTGRES_DB: ${DB_NAME:-mybot}
      POSTGRES_USER: ${DB_USER:-postgres}
      POSTGRES_PASSWORD: ${DB_PASSWORD:-secret}
    volumes: ["pgdata:/var/lib/postgresql/data"]

  redis:
    image: redis:7-alpine
    restart: always

volumes:
  pgdata: {}
```

**Uchta narsani ta'kidlang:**

1. `web` va `bot` — **bir xil image**, faqat `command` boshqa
2. `DB_HOST: db` — konteynerlar bir-birini xizmat nomi bilan topadi
3. `volumes: pgdata` — konteyner o'chsa ham baza qoladi

```bash
docker compose up -d
docker compose exec web python manage.py migrate
docker compose logs -f bot
```

---

## 6-qism. Deploy ketma-ketligi (5 daqiqa)

`deploy.sh`:

```bash
#!/usr/bin/env bash
set -e

git pull
.venv/bin/pip install -r requirements.txt
.venv/bin/python manage.py migrate
.venv/bin/python manage.py collectstatic --noinput
.venv/bin/python -m pytest -q
.venv/bin/python manage.py botcheck
sudo systemctl restart mybot
```

**Tartibni ta'kidlang:**

> "`set -e` — birinchi xatoda to'xtaydi. `pytest` **restart'dan oldin** —
> buzilgan kod serverga chiqmasin. `botcheck` esa restart'dan oldin oxirgi
> ogohlantirish."

### Production ro'yxati

| ✅ Shart | ⚠️ Ko'p uchraydigan xato |
|---|---|
| `DEBUG=False`, `ALLOWED_HOSTS` aniq | Ikki joyda polling → `TelegramConflictError` |
| Yangi `SECRET_KEY` | `.env` git'ga tushib ketgan |
| PostgreSQL | Tarqatishda `sleep` yo'q → flood ban |
| `USE_REDIS=1` | `media/` uchun nginx sozlanmagan |
| `collectstatic` + nginx | `TIME_ZONE` UTC qolgan |
| Bazaning avtomatik zaxirasi | Migratsiyalar ishlatilmagan |

---

## Dars natijasi

| Nima | Natija |
|---|---|
| `systemctl status mybot` | active (running) |
| Serverni qayta ishga tushirish | Bot o'zi ko'tariladi |
| Bot yiqilsa | 5 soniyada qayta ishga tushadi |
| `journalctl -u mybot -f` | Jonli loglar |
| `manage.py botcheck` | Hammasi yashil |

Tayyor kod: `darslar/13-dars/`

---

## Uy vazifasi

1. Arzon VPS oling va botni `systemd` bilan ko'taring
2. `botcheck` ga yangi tekshiruv qo'shing: bazaning oxirgi zaxirasi qachon olingan
3. Bazani har kuni avtomatik zaxiralaydigan `cron` yozing
4. Bot yiqilganda adminga xabar yuboradigan mexanizm o'ylang

---

## Kurs yakuni

Siz noldan boshlab quyidagini yozdingiz:

- 3 rolli Telegram bot (mijoz, kuryer, admin)
- Django admin paneliga ulangan baza
- To'liq buyurtma sikli, poyga holati himoyasi bilan
- 28 ta avtomatik test
- Production'ga chiqarish uchun to'liq to'plam

> "Endi istalgan botni yoza olasiz. Qolgani — shu naqshlarni takrorlash.
> `BOT_YOZISH_QOLLANMA.md` ning 16-bo'limida universal algoritm bor —
> keyingi loyihangizni o'sha 8 qadam bo'yicha boshlang."

---

## Tez-tez chiqadigan xatolar

| Xato | Sabab | Yechim |
|---|---|---|
| `TelegramConflictError` | Lokal bot ham ishlayapti | Bittasini to'xtating |
| `DisallowedHost` | `ALLOWED_HOSTS` bo'sh | Domen yoki IP qo'shing |
| Statik fayllar yo'q | `collectstatic` qilinmagan | Buyruqni ishlating + nginx |
| `database is locked` | Production'da SQLite | PostgreSQL ga o'ting |
| Bot restartdan keyin FSM unutdi | MemoryStorage | `USE_REDIS=1` |
| `systemd` bot topmayapti | `WorkingDirectory` noto'g'ri | To'liq yo'l bering |
| Statistika 5 soatga siljigan | `TIME_ZONE` UTC | `Asia/Tashkent` |
