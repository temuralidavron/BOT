"""Ishga tushirishdan oldin hamma narsa joyidami — bitta buyruq bilan tekshiradi."""
import json
import urllib.error
import urllib.request

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import connection
from django.db.migrations.executor import MigrationExecutor

from core.models import Category, Product, Role, ShopSettings, TgUser

OK, WARN, BAD = "✅", "⚠️ ", "❌"


class Command(BaseCommand):
    help = "Bot va admin panel ishga tushishga tayyorligini tekshiradi"

    def handle(self, *args, **options):
        self.problems = []
        self.warnings = []

        self.stdout.write(self.style.MIGRATE_HEADING("\n  TEZ YETKAZISH — TAYYORLIK TEKSHIRUVI\n"))

        self._section("Sozlamalar")
        token = self._check_token()
        self._check_admin_ids()

        self._section("Ma'lumotlar bazasi")
        self._check_db()
        self._check_migrations()
        self._check_superuser()

        self._section("Katalog")
        self._check_catalogue()
        self._check_shop()

        self._section("Rollar")
        self._check_roles()

        if token:
            self._section("Telegram")
            self._check_telegram(token)

        self._summary()

    # ------------------------------------------------------------------ helpers
    def _section(self, title):
        self.stdout.write(self.style.MIGRATE_LABEL(f"\n  {title}"))
        self.stdout.write("  " + "─" * 58)

    def _line(self, mark, text, hint=""):
        self.stdout.write(f"  {mark} {text}")
        if hint:
            self.stdout.write(self.style.WARNING(f"      → {hint}"))

    def _fail(self, text, hint=""):
        self.problems.append(text)
        self._line(BAD, text, hint)

    def _warn(self, text, hint=""):
        self.warnings.append(text)
        self._line(WARN, text, hint)

    # ------------------------------------------------------------------- checks
    def _check_token(self):
        token = settings.BOT_TOKEN
        if not token:
            self._fail("BOT_TOKEN topilmadi",
                       ".env faylini oching va BOT_TOKEN=... qatorini to'ldiring")
            return None
        if ":" not in token or not token.split(":")[0].isdigit():
            self._fail("BOT_TOKEN formati noto'g'ri",
                       "To'g'ri ko'rinish: 123456789:AAH...   (BotFather bergan satrni to'liq nusxalang)")
            return None
        self._line(OK, f"BOT_TOKEN o'qildi (bot id: {token.split(':')[0]})")
        return token

    def _check_admin_ids(self):
        if not settings.ADMIN_IDS:
            self._warn("ADMIN_IDS bo'sh",
                       "@userinfobot dan ID oling va .env ga ADMIN_IDS=123456789 deb yozing")
        else:
            self._line(OK, f"ADMIN_IDS: {', '.join(map(str, settings.ADMIN_IDS))}")

    def _check_db(self):
        try:
            connection.ensure_connection()
            engine = connection.settings_dict["ENGINE"].rsplit(".", 1)[-1]
            self._line(OK, f"Baza ulanishi ishlaydi ({engine})")
        except Exception as exc:  # noqa: BLE001
            self._fail(f"Bazaga ulanib bo'lmadi: {exc}")

    def _check_migrations(self):
        try:
            executor = MigrationExecutor(connection)
            plan = executor.migration_plan(executor.loader.graph.leaf_nodes())
        except Exception as exc:  # noqa: BLE001
            self._fail(f"Migratsiyalarni tekshirib bo'lmadi: {exc}")
            return
        if plan:
            self._fail(f"{len(plan)} ta migratsiya qo'llanmagan",
                       "python manage.py migrate")
        else:
            self._line(OK, "Barcha migratsiyalar qo'llangan")

    def _check_superuser(self):
        from django.contrib.auth import get_user_model

        count = get_user_model().objects.filter(is_superuser=True).count()
        if count:
            self._line(OK, f"Admin panel foydalanuvchisi: {count} ta")
        else:
            self._warn("Superuser yo'q", "python manage.py createsuperuser")

    def _check_catalogue(self):
        cats = Category.objects.filter(is_active=True).count()
        prods = Product.objects.filter(is_active=True).count()
        with_photo = Product.objects.exclude(photo="").exclude(photo=None).count()

        if not prods:
            self._fail("Katalog bo'sh — botda ko'rsatadigan narsa yo'q",
                       "python manage.py seed_demo")
            return
        self._line(OK, f"Katalog: {cats} kategoriya, {prods} mahsulot")

        empty = Category.objects.filter(is_active=True, products__isnull=True).count()
        if empty:
            self._warn(f"{empty} ta kategoriyada mahsulot yo'q",
                       "Ular botda ko'rinmaydi — admin paneldan mahsulot qo'shing")

        if with_photo == prods:
            self._line(OK, f"Barcha {prods} mahsulotda rasm bor")
        elif with_photo:
            self._warn(f"Rasmi yo'q mahsulot: {prods - with_photo} ta")
        else:
            self._warn("Hech qaysi mahsulotda rasm yo'q",
                       "python manage.py seed_demo   (rasmlarni o'zi chizadi)")

    def _check_shop(self):
        cfg = ShopSettings.load()
        if not cfg.is_open:
            self._warn("Do'kon YOPIQ — mijozlar menyuni ocholmaydi",
                       "Admin panel → Do'kon sozlamalari → «Do'kon ochiq» belgilang")
        elif not cfg.is_working_now():
            self._warn(f"Hozir ish vaqti emas ({cfg.open_hour}:00-{cfg.close_hour}:00)",
                       "Test uchun soatlarni 0 va 24 qilib qo'ying")
        else:
            self._line(OK, f"Do'kon ochiq ({cfg.open_hour}:00-{cfg.close_hour}:00)")
        self._line(OK, f"Yetkazish {cfg.delivery_fee:,.0f} · minimal {cfg.min_order_amount:,.0f} · "
                       f"bepul {cfg.free_delivery_from:,.0f} dan")

    def _check_roles(self):
        admins = TgUser.objects.filter(role=Role.ADMIN).count()
        couriers = TgUser.objects.filter(role=Role.COURIER)
        on_shift = couriers.filter(is_on_shift=True).count()

        if admins or settings.ADMIN_IDS:
            self._line(OK, f"Adminlar: bazada {admins} ta, .env da {len(settings.ADMIN_IDS)} ta")
        else:
            self._fail("Admin yo'q — yangi buyurtmani hech kim tasdiqlay olmaydi",
                       ".env ga ADMIN_IDS qo'shing yoki: python manage.py setrole <id> admin")

        if not couriers.exists():
            self._warn("Kuryer yo'q — buyurtmani olib ketadigan odam yo'q",
                       "Kuryer botga /start yuborsin, keyin: python manage.py setrole <id> courier")
        else:
            self._line(OK, f"Kuryerlar: {couriers.count()} ta ({on_shift} tasi smenada)")
            if not on_shift:
                self._warn("Hech bir kuryer smenada emas",
                           "Kuryer botda «🟢 Smenani boshlash» tugmasini bossin")

    def _check_telegram(self, token):
        me = self._api(token, "getMe")
        if not me:
            self._fail("Telegram API javob bermadi",
                       "Internet yoki token noto'g'ri. BotFather → /mybots → API Token")
            return
        if not me.get("ok"):
            self._fail(f"Token rad etildi: {me.get('description')}",
                       "BotFather → /mybots → botni tanlang → API Token")
            return

        bot = me["result"]
        self._line(OK, f"Bot topildi: @{bot['username']} ({bot['first_name']})")
        if not bot.get("can_read_all_group_messages", True):
            pass

        hook = self._api(token, "getWebhookInfo")
        if hook and hook.get("ok"):
            url = hook["result"].get("url") or ""
            pending = hook["result"].get("pending_update_count", 0)
            if url:
                self._fail(f"Webhook o'rnatilgan: {url}",
                           "Polling ishlamaydi. Yechim: python manage.py runbot --skip-updates")
            else:
                self._line(OK, "Webhook o'rnatilmagan — long polling uchun tayyor")
            if pending > 20:
                self._warn(f"{pending} ta kutilayotgan update bor",
                           "python manage.py runbot --skip-updates")

    @staticmethod
    def _api(token, method):
        try:
            with urllib.request.urlopen(
                f"https://api.telegram.org/bot{token}/{method}", timeout=10
            ) as resp:
                return json.loads(resp.read().decode())
        except urllib.error.HTTPError as exc:
            try:
                return json.loads(exc.read().decode())
            except Exception:  # noqa: BLE001
                return None
        except Exception:  # noqa: BLE001
            return None

    def _summary(self):
        self.stdout.write("\n  " + "═" * 58)
        if self.problems:
            self.stdout.write(self.style.ERROR(
                f"\n  {len(self.problems)} ta jiddiy muammo — bot to'liq ishlamaydi:\n"))
            for item in self.problems:
                self.stdout.write(self.style.ERROR(f"    • {item}"))
        elif self.warnings:
            self.stdout.write(self.style.WARNING(
                f"\n  Bot ishga tushadi, lekin {len(self.warnings)} ta ogohlantirish bor.\n"))
        else:
            self.stdout.write(self.style.SUCCESS(
                "\n  🎉 Hammasi joyida. Ishga tushiring:\n"
                "\n     python manage.py runbot"
                "\n     python manage.py runserver\n"))
        self.stdout.write("")
