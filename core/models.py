from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import F, Sum
from django.utils import timezone


class Role(models.TextChoices):
    CLIENT = "client", "Mijoz"
    COURIER = "courier", "Kuryer"
    ADMIN = "admin", "Admin"


class OrderStatus(models.TextChoices):
    NEW = "new", "Yangi"
    CONFIRMED = "confirmed", "Tasdiqlandi"
    PREPARING = "preparing", "Tayyorlanmoqda"
    DELIVERING = "delivering", "Yo'lda"
    AWAITING_CONFIRM = "awaiting_confirm", "Mijoz tasdig'i kutilmoqda"
    COMPLETED = "completed", "Yakunlandi"
    CANCELED = "canceled", "Bekor qilindi"


class PaymentMethod(models.TextChoices):
    CASH = "cash", "Naqd"
    CARD = "card", "Karta"


class TimeStamped(models.Model):
    created_at = models.DateTimeField("Yaratilgan", auto_now_add=True)
    updated_at = models.DateTimeField("Yangilangan", auto_now=True)

    class Meta:
        abstract = True


class TgUser(TimeStamped):
    telegram_id = models.BigIntegerField("Telegram ID", unique=True, db_index=True)
    full_name = models.CharField("F.I.Sh.", max_length=255)
    username = models.CharField("Username", max_length=64, blank=True, default="")
    phone = models.CharField("Telefon", max_length=32, blank=True, default="")
    language = models.CharField("Til", max_length=5, default="uz")
    role = models.CharField("Rol", max_length=16, choices=Role.choices, default=Role.CLIENT)
    is_blocked = models.BooleanField("Bloklangan", default=False)
    is_on_shift = models.BooleanField("Smenada", default=False)

    class Meta:
        verbose_name = "Foydalanuvchi"
        verbose_name_plural = "Foydalanuvchilar"
        ordering = ("-created_at",)

    def __str__(self):
        return f"{self.full_name} ({self.telegram_id})"

    @property
    def is_staff_role(self):
        return self.role in (Role.ADMIN, Role.COURIER)


class Category(models.Model):
    name = models.CharField("Nomi", max_length=120, unique=True)
    emoji = models.CharField("Emoji", max_length=8, blank=True, default="")
    position = models.PositiveIntegerField("Tartib", default=0)
    is_active = models.BooleanField("Faol", default=True)

    class Meta:
        verbose_name = "Kategoriya"
        verbose_name_plural = "Kategoriyalar"
        ordering = ("position", "name")

    def __str__(self):
        return f"{self.emoji} {self.name}".strip()


class Product(TimeStamped):
    category = models.ForeignKey(
        Category, on_delete=models.CASCADE, related_name="products", verbose_name="Kategoriya"
    )
    name = models.CharField("Nomi", max_length=180)
    description = models.TextField("Tavsif", blank=True, default="")
    price = models.DecimalField(
        "Narx", max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal("0"))]
    )
    photo = models.ImageField("Rasm", upload_to="products/", blank=True, null=True)
    photo_file_id = models.CharField("Telegram file_id", max_length=255, blank=True, default="")
    is_active = models.BooleanField("Faol", default=True)
    position = models.PositiveIntegerField("Tartib", default=0)

    class Meta:
        verbose_name = "Mahsulot"
        verbose_name_plural = "Mahsulotlar"
        ordering = ("position", "name")
        constraints = [
            models.UniqueConstraint(fields=("category", "name"), name="uniq_product_per_category")
        ]

    def __str__(self):
        return self.name


class ShopSettings(models.Model):
    is_open = models.BooleanField("Do'kon ochiq", default=True)
    delivery_fee = models.DecimalField("Yetkazish narxi", max_digits=10, decimal_places=2, default=Decimal("15000"))
    min_order_amount = models.DecimalField("Minimal buyurtma", max_digits=10, decimal_places=2, default=Decimal("30000"))
    free_delivery_from = models.DecimalField("Bepul yetkazish chegarasi", max_digits=10, decimal_places=2, default=Decimal("150000"))
    open_hour = models.PositiveSmallIntegerField("Ochilish soati", default=9)
    close_hour = models.PositiveSmallIntegerField("Yopilish soati", default=23)
    closed_message = models.TextField("Yopiq matni", default="Hozircha yopiqmiz. 09:00 - 23:00 oralig'ida buyurtma bering.")

    class Meta:
        verbose_name = "Do'kon sozlamasi"
        verbose_name_plural = "Do'kon sozlamalari"

    def __str__(self):
        return "Do'kon sozlamalari"

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def is_working_now(self):
        if not self.is_open:
            return False
        hour = timezone.localtime().hour
        if self.open_hour <= self.close_hour:
            return self.open_hour <= hour < self.close_hour
        return hour >= self.open_hour or hour < self.close_hour


class Cart(TimeStamped):
    user = models.OneToOneField(TgUser, on_delete=models.CASCADE, related_name="cart", verbose_name="Foydalanuvchi")

    class Meta:
        verbose_name = "Savat"
        verbose_name_plural = "Savatlar"

    def __str__(self):
        return f"{self.user.full_name} savati"

    @property
    def total(self):
        agg = self.items.aggregate(s=Sum(F("quantity") * F("product__price")))
        return agg["s"] or Decimal("0")

    @property
    def items_count(self):
        return self.items.aggregate(s=Sum("quantity"))["s"] or 0


class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name="items", verbose_name="Savat")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, verbose_name="Mahsulot")
    quantity = models.PositiveIntegerField("Soni", default=1, validators=[MinValueValidator(1)])

    class Meta:
        verbose_name = "Savat elementi"
        verbose_name_plural = "Savat elementlari"
        constraints = [
            models.UniqueConstraint(fields=("cart", "product"), name="uniq_cart_product")
        ]

    def __str__(self):
        return f"{self.product.name} x{self.quantity}"

    @property
    def subtotal(self):
        return self.product.price * self.quantity


class Order(TimeStamped):
    user = models.ForeignKey(TgUser, on_delete=models.PROTECT, related_name="orders", verbose_name="Mijoz")
    courier = models.ForeignKey(
        TgUser, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="deliveries", verbose_name="Kuryer",
    )
    status = models.CharField("Holat", max_length=24, choices=OrderStatus.choices, default=OrderStatus.NEW, db_index=True)
    payment_method = models.CharField("To'lov turi", max_length=8, choices=PaymentMethod.choices, default=PaymentMethod.CASH)
    phone = models.CharField("Telefon", max_length=32)
    address = models.CharField("Manzil", max_length=255, blank=True, default="")
    latitude = models.FloatField("Kenglik", null=True, blank=True)
    longitude = models.FloatField("Uzunlik", null=True, blank=True)
    comment = models.TextField("Izoh", blank=True, default="")
    items_total = models.DecimalField("Mahsulotlar summasi", max_digits=12, decimal_places=2, default=Decimal("0"))
    delivery_fee = models.DecimalField("Yetkazish narxi", max_digits=10, decimal_places=2, default=Decimal("0"))
    total = models.DecimalField("Jami", max_digits=12, decimal_places=2, default=Decimal("0"))
    cancel_reason = models.CharField("Bekor qilish sababi", max_length=255, blank=True, default="")
    confirmed_at = models.DateTimeField("Tasdiqlangan vaqt", null=True, blank=True)
    delivering_at = models.DateTimeField("Yo'lga chiqqan vaqt", null=True, blank=True)
    completed_at = models.DateTimeField("Yakunlangan vaqt", null=True, blank=True)

    class Meta:
        verbose_name = "Buyurtma"
        verbose_name_plural = "Buyurtmalar"
        ordering = ("-created_at",)
        indexes = [models.Index(fields=("status", "-created_at"))]

    def __str__(self):
        return f"Buyurtma #{self.pk}"

    ACTIVE_STATUSES = (
        OrderStatus.NEW,
        OrderStatus.CONFIRMED,
        OrderStatus.PREPARING,
        OrderStatus.DELIVERING,
        OrderStatus.AWAITING_CONFIRM,
    )

    @property
    def is_active(self):
        return self.status in self.ACTIVE_STATUSES

    @property
    def has_location(self):
        return self.latitude is not None and self.longitude is not None

    def recalc(self, save=True):
        agg = self.items.aggregate(s=Sum(F("quantity") * F("unit_price")))
        self.items_total = agg["s"] or Decimal("0")
        self.total = self.items_total + self.delivery_fee
        if save:
            self.save(update_fields=["items_total", "total", "updated_at"])
        return self.total


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items", verbose_name="Buyurtma")
    product = models.ForeignKey(Product, on_delete=models.PROTECT, verbose_name="Mahsulot")
    product_name = models.CharField("Mahsulot nomi", max_length=180)
    unit_price = models.DecimalField("Dona narxi", max_digits=12, decimal_places=2)
    quantity = models.PositiveIntegerField("Soni", default=1)

    class Meta:
        verbose_name = "Buyurtma elementi"
        verbose_name_plural = "Buyurtma elementlari"

    def __str__(self):
        return f"{self.product_name} x{self.quantity}"

    @property
    def subtotal(self):
        return self.unit_price * self.quantity


class OrderStatusLog(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="logs", verbose_name="Buyurtma")
    status = models.CharField("Holat", max_length=24, choices=OrderStatus.choices)
    actor = models.ForeignKey(TgUser, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Kim o'zgartirdi")
    note = models.CharField("Izoh", max_length=255, blank=True, default="")
    created_at = models.DateTimeField("Vaqt", auto_now_add=True)

    class Meta:
        verbose_name = "Holat tarixi"
        verbose_name_plural = "Holatlar tarixi"
        ordering = ("-created_at",)

    def __str__(self):
        return f"#{self.order_id} -> {self.status}"


class BroadcastLog(TimeStamped):
    text = models.TextField("Matn")
    sent = models.PositiveIntegerField("Yuborildi", default=0)
    failed = models.PositiveIntegerField("Xatolik", default=0)
    author = models.ForeignKey(TgUser, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Muallif")

    class Meta:
        verbose_name = "Reklama yuborish"
        verbose_name_plural = "Reklama yuborishlar"
        ordering = ("-created_at",)

    def __str__(self):
        return f"Broadcast #{self.pk}"
