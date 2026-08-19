from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction

from core.demo_images import render
from core.models import Category, Product, Role, ShopSettings, TgUser

# (nomi, emoji, tartib, rasm turi, [(mahsulot, tavsif, narx), ...])
CATALOGUE = [
    ("Burgerlar", "🍔", 1, "burger", [
        ("Klassik burger", "Mol go'shti kotleti, cheddar pishloq, pomidor, salat bargi, maxsus sous", 32000),
        ("Chizburger", "Ikki qavat cheddar, karamellashgan piyoz, bodring", 38000),
        ("Double burger", "Ikkita kotlet, bekon, cheddar, achchiq sous", 52000),
        ("Chicken burger", "Panirlangan tovuq filesi, krem sous, aysberg salat", 30000),
        ("Fish burger", "Losos kotleti, tartar sousi, ko'katlar", 42000),
        ("Veggie burger", "Nut kotleti, avokado, pomidor, gorchitsa", 34000),
    ]),
    ("Pitsalar", "🍕", 2, "pizza", [
        ("Margarita", "Mozzarella, pomidor sousi, yangi rayhon", 65000),
        ("Pepperoni", "Achchiq pepperoni kolbasa, mozzarella", 85000),
        ("To'rt pishloq", "Mozzarella, cheddar, parmezan, dor blyu", 95000),
        ("Tovuqli BBQ", "Tovuq filesi, BBQ sous, qizil piyoz, mozzarella", 88000),
        ("Qo'ziqorinli", "Shampinon, mozzarella, timyan, zaytun moyi", 78000),
        ("Dengiz mahsulotlari", "Krevetka, kalmar, midiya, limon", 120000),
    ]),
    ("Salatlar", "🥗", 3, "salad", [
        ("Sezar", "Tovuq, romen salat, parmezan, kruton, sezar sousi", 42000),
        ("Grek salati", "Feta, zaytun, bodring, pomidor, qizil piyoz", 38000),
        ("Olivye", "Uy uslubida, klassik retsept", 28000),
        ("Achchiq tovuqli salat", "Tovuq filesi, bulg'or qalampiri, kunjut", 45000),
    ]),
    ("Ichimliklar", "🥤", 4, "drink", [
        ("Coca-Cola 0.5", "Sovutilgan", 12000),
        ("Fanta 0.5", "Sovutilgan", 12000),
        ("Sprite 0.5", "Sovutilgan", 12000),
        ("Suv 0.5", "Gazsiz, tabiiy", 5000),
        ("Ayron 0.3", "Uy ayroni", 9000),
        ("Yangi siqilgan apelsin", "300 ml, shakarsiz", 25000),
        ("Ko'k choy", "Choynak, 2 kishilik", 15000),
    ]),
    ("Shirinliklar", "🍰", 5, "dessert", [
        ("Cheesecake", "Nyu-York uslubida, rezavor sous bilan", 28000),
        ("Tiramisu", "Klassik italyan deserti, maskarpone", 32000),
        ("Shokoladli fondan", "Ichi suyuq, muzqaymoq bilan", 36000),
        ("Medovik", "Uy uslubidagi asalli tort", 26000),
    ]),
    ("Setlar", "🎁", 6, "set", [
        ("Oilaviy set", "2 burger + 2 fri + 2 ichimlik + sous", 120000),
        ("Do'stlar seti", "3 pitsa + 3 ichimlik", 210000),
        ("Lanch set", "1 burger + fri + ichimlik", 55000),
        ("Party set", "4 pitsa + 4 burger + 6 ichimlik", 380000),
    ]),
]


class Command(BaseCommand):
    help = "Demo katalog, rasmlar va foydalanuvchilarni yaratadi"

    def add_arguments(self, parser):
        parser.add_argument("--admin-id", type=int, help="Admin qilinadigan Telegram ID")
        parser.add_argument("--courier-id", type=int, action="append", default=[],
                            help="Kuryer qilinadigan Telegram ID (bir necha marta berish mumkin)")
        parser.add_argument("--no-images", action="store_true", help="Rasmlarsiz")
        parser.add_argument("--reset", action="store_true", help="Eski katalogni o'chirib, qaytadan yaratish")

    @transaction.atomic
    def handle(self, *args, **options):
        if options["reset"]:
            removed = Product.objects.all().delete()[0] + Category.objects.all().delete()[0]
            self.stdout.write(self.style.WARNING(f"Eski katalog o'chirildi ({removed} yozuv)."))

        cfg = ShopSettings.load()
        cfg.is_open = True
        cfg.delivery_fee = Decimal("15000")
        cfg.min_order_amount = Decimal("30000")
        cfg.free_delivery_from = Decimal("150000")
        cfg.open_hour, cfg.close_hour = 9, 23
        cfg.save()

        made_c = made_p = made_img = 0
        media_dir = Path(settings.MEDIA_ROOT) / "products"

        for name, emoji, position, kind, products in CATALOGUE:
            category, is_new = Category.objects.get_or_create(
                name=name, defaults={"emoji": emoji, "position": position}
            )
            made_c += int(is_new)

            for idx, (pname, desc, price) in enumerate(products, 1):
                product, created = Product.objects.get_or_create(
                    category=category, name=pname,
                    defaults={"description": desc, "price": Decimal(price), "position": idx},
                )
                made_p += int(created)

                if options["no_images"] or product.photo:
                    continue
                slug = f"{kind}-{product.pk}.jpg"
                render(kind, pname, f"{emoji} {name}", media_dir / slug)
                product.photo.name = f"products/{slug}"
                product.save(update_fields=["photo", "updated_at"])
                made_img += 1

        self._make_user(options.get("admin_id"), Role.ADMIN, "Admin")
        for courier_id in options["courier_id"]:
            self._make_user(courier_id, Role.COURIER, "Kuryer")

        self.stdout.write(self.style.SUCCESS(
            f"\nTayyor.\n"
            f"  Kategoriyalar : {Category.objects.count()} ta (+{made_c} yangi)\n"
            f"  Mahsulotlar   : {Product.objects.count()} ta (+{made_p} yangi)\n"
            f"  Rasmlar       : +{made_img} ta yaratildi\n"
            f"  Do'kon        : {'ochiq' if cfg.is_open else 'yopiq'}, "
            f"{cfg.open_hour}:00-{cfg.close_hour}:00, "
            f"yetkazish {cfg.delivery_fee:,.0f}, min {cfg.min_order_amount:,.0f}"
        ))

    def _make_user(self, telegram_id, role, label):
        if not telegram_id:
            return
        user, _ = TgUser.objects.get_or_create(
            telegram_id=telegram_id,
            defaults={"full_name": f"Demo {label}", "phone": "+998900000000"},
        )
        user.role = role
        user.is_on_shift = role == Role.COURIER
        user.save(update_fields=["role", "is_on_shift", "updated_at"])
        self.stdout.write(self.style.SUCCESS(f"  {label:8s}: {telegram_id}"))
