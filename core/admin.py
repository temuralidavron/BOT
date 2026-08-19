from django.contrib import admin, messages
from django.db.models import Count, Sum
from django.utils.html import format_html
from django.utils import timezone

from core import notifier
from core.models import (
    BroadcastLog,
    Cart,
    CartItem,
    Category,
    Order,
    OrderItem,
    OrderStatus,
    OrderStatusLog,
    Product,
    Role,
    ShopSettings,
    TgUser,
)

admin.site.site_header = "Yetkazib berish boti — boshqaruv"
admin.site.site_title = "Bot admin"
admin.site.index_title = "Boshqaruv paneli"

STATUS_COLORS = {
    OrderStatus.NEW: "#f59e0b",
    OrderStatus.CONFIRMED: "#3b82f6",
    OrderStatus.PREPARING: "#8b5cf6",
    OrderStatus.DELIVERING: "#06b6d4",
    OrderStatus.AWAITING_CONFIRM: "#eab308",
    OrderStatus.COMPLETED: "#22c55e",
    OrderStatus.CANCELED: "#ef4444",
}

CLIENT_STATUS_TEXT = {
    OrderStatus.CONFIRMED: "✅ Buyurtmangiz #{id} tasdiqlandi.",
    OrderStatus.PREPARING: "👨‍🍳 Buyurtmangiz #{id} tayyorlanmoqda.",
    OrderStatus.DELIVERING: "🛵 Buyurtmangiz #{id} yo'lga chiqdi.",
    OrderStatus.AWAITING_CONFIRM: "📦 Buyurtmangiz #{id} yetkazildi. Iltimos, botda «Qabul qildim» tugmasini bosing.",
    OrderStatus.COMPLETED: "🎉 Buyurtmangiz #{id} yakunlandi. Rahmat!",
    OrderStatus.CANCELED: "❌ Buyurtmangiz #{id} bekor qilindi.",
}


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("__str__", "position", "is_active", "product_count")
    list_editable = ("position", "is_active")
    search_fields = ("name",)
    list_filter = ("is_active",)

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_pc=Count("products"))

    @admin.display(description="Mahsulotlar", ordering="_pc")
    def product_count(self, obj):
        return obj._pc


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("preview", "name", "category", "price", "is_active", "position")
    list_display_links = ("preview", "name")
    list_editable = ("price", "is_active", "position")
    list_filter = ("category", "is_active")
    search_fields = ("name", "description")
    autocomplete_fields = ("category",)
    readonly_fields = ("photo_file_id", "created_at", "updated_at")
    fieldsets = (
        (None, {"fields": ("category", "name", "description", "price")}),
        ("Rasm", {"fields": ("photo", "photo_file_id")}),
        ("Ko'rinish", {"fields": ("is_active", "position")}),
        ("Vaqtlar", {"fields": ("created_at", "updated_at"), "classes": ("collapse",)}),
    )
    actions = ("activate", "deactivate")

    @admin.display(description="Rasm")
    def preview(self, obj):
        if obj.photo:
            return format_html('<img src="{}" style="height:44px;border-radius:8px" />', obj.photo.url)
        return "—"

    @admin.action(description="Faollashtirish")
    def activate(self, request, queryset):
        self.message_user(request, f"{queryset.update(is_active=True)} ta mahsulot faollashtirildi.")

    @admin.action(description="O'chirish (faolsiz)")
    def deactivate(self, request, queryset):
        self.message_user(request, f"{queryset.update(is_active=False)} ta mahsulot faolsiz qilindi.")


@admin.register(TgUser)
class TgUserAdmin(admin.ModelAdmin):
    list_display = ("full_name", "telegram_id", "username", "phone", "role", "is_on_shift", "is_blocked", "orders_count")
    list_filter = ("role", "is_blocked", "is_on_shift")
    search_fields = ("full_name", "username", "phone", "telegram_id")
    list_editable = ("role", "is_blocked")
    readonly_fields = ("telegram_id", "created_at", "updated_at")
    actions = ("make_courier", "make_client", "block", "unblock")

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_oc=Count("orders"))

    @admin.display(description="Buyurtmalar", ordering="_oc")
    def orders_count(self, obj):
        return obj._oc

    @admin.action(description="Kuryer qilish")
    def make_courier(self, request, queryset):
        self.message_user(request, f"{queryset.update(role=Role.COURIER)} ta foydalanuvchi kuryer bo'ldi.")

    @admin.action(description="Mijoz qilish")
    def make_client(self, request, queryset):
        self.message_user(request, f"{queryset.update(role=Role.CLIENT)} ta foydalanuvchi mijoz bo'ldi.")

    @admin.action(description="Bloklash")
    def block(self, request, queryset):
        self.message_user(request, f"{queryset.update(is_blocked=True)} ta foydalanuvchi bloklandi.")

    @admin.action(description="Blokdan chiqarish")
    def unblock(self, request, queryset):
        self.message_user(request, f"{queryset.update(is_blocked=False)} ta foydalanuvchi blokdan chiqdi.")


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    autocomplete_fields = ("product",)
    readonly_fields = ("subtotal_display",)
    fields = ("product", "product_name", "unit_price", "quantity", "subtotal_display")

    @admin.display(description="Summa")
    def subtotal_display(self, obj):
        return f"{obj.subtotal:,.0f}" if obj.pk else "—"


class OrderStatusLogInline(admin.TabularInline):
    model = OrderStatusLog
    extra = 0
    can_delete = False
    readonly_fields = ("status", "actor", "note", "created_at")
    fields = readonly_fields

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "status_badge", "user", "courier", "phone", "total_fmt", "payment_method", "map_link", "created_at")
    list_filter = ("status", "payment_method", "created_at")
    search_fields = ("id", "phone", "user__full_name", "user__telegram_id", "address")
    autocomplete_fields = ("user", "courier")
    date_hierarchy = "created_at"
    inlines = (OrderItemInline, OrderStatusLogInline)
    readonly_fields = ("items_total", "total", "created_at", "updated_at", "confirmed_at", "delivering_at", "completed_at", "map_link")
    actions = ("act_confirm", "act_preparing", "act_delivering", "act_complete", "act_cancel")
    fieldsets = (
        ("Holat", {"fields": ("status", "user", "courier", "cancel_reason")}),
        ("Yetkazish", {"fields": ("phone", "address", "latitude", "longitude", "map_link", "comment")}),
        ("Pul", {"fields": ("payment_method", "items_total", "delivery_fee", "total")}),
        ("Vaqtlar", {"fields": ("created_at", "confirmed_at", "delivering_at", "completed_at", "updated_at"), "classes": ("collapse",)}),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("user", "courier")

    @admin.display(description="Holat", ordering="status")
    def status_badge(self, obj):
        return format_html(
            '<span style="background:{};color:#fff;padding:3px 9px;border-radius:99px;'
            'font-size:11px;font-weight:600;white-space:nowrap">{}</span>',
            STATUS_COLORS.get(obj.status, "#64748b"),
            obj.get_status_display(),
        )

    @admin.display(description="Jami", ordering="total")
    def total_fmt(self, obj):
        return f"{obj.total:,.0f} so'm"

    @admin.display(description="Xarita")
    def map_link(self, obj):
        if not obj.has_location:
            return "—"
        return format_html(
            '<a href="https://maps.google.com/?q={},{}" target="_blank">📍 Ochish</a>',
            obj.latitude, obj.longitude,
        )

    def save_model(self, request, obj, form, change):
        old_status = None
        if change:
            old_status = Order.objects.filter(pk=obj.pk).values_list("status", flat=True).first()
        super().save_model(request, obj, form, change)
        if old_status and old_status != obj.status:
            self._apply_status_side_effects(obj, request)

    def _apply_status_side_effects(self, order, request):
        now = timezone.now()
        stamp = {
            OrderStatus.CONFIRMED: "confirmed_at",
            OrderStatus.DELIVERING: "delivering_at",
            OrderStatus.COMPLETED: "completed_at",
        }.get(order.status)
        if stamp and not getattr(order, stamp):
            setattr(order, stamp, now)
            order.save(update_fields=[stamp])
        OrderStatusLog.objects.create(order=order, status=order.status, note=f"Admin panel: {request.user}")
        text = CLIENT_STATUS_TEXT.get(order.status)
        if text:
            notifier.send_message(order.user.telegram_id, text.format(id=order.pk))

    def _bulk_status(self, request, queryset, status):
        changed = 0
        for order in queryset:
            if order.status == status:
                continue
            order.status = status
            order.save(update_fields=["status", "updated_at"])
            self._apply_status_side_effects(order, request)
            changed += 1
        self.message_user(request, f"{changed} ta buyurtma yangilandi.", messages.SUCCESS)

    @admin.action(description="Tasdiqlash")
    def act_confirm(self, request, queryset):
        self._bulk_status(request, queryset, OrderStatus.CONFIRMED)

    @admin.action(description="Tayyorlanmoqda")
    def act_preparing(self, request, queryset):
        self._bulk_status(request, queryset, OrderStatus.PREPARING)

    @admin.action(description="Yo'lda")
    def act_delivering(self, request, queryset):
        self._bulk_status(request, queryset, OrderStatus.DELIVERING)

    @admin.action(description="Yakunlash")
    def act_complete(self, request, queryset):
        self._bulk_status(request, queryset, OrderStatus.COMPLETED)

    @admin.action(description="Bekor qilish")
    def act_cancel(self, request, queryset):
        self._bulk_status(request, queryset, OrderStatus.CANCELED)


class CartItemInline(admin.TabularInline):
    model = CartItem
    extra = 0
    autocomplete_fields = ("product",)


@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ("user", "items_count", "total_fmt", "updated_at")
    search_fields = ("user__full_name", "user__telegram_id")
    autocomplete_fields = ("user",)
    inlines = (CartItemInline,)

    @admin.display(description="Jami")
    def total_fmt(self, obj):
        return f"{obj.total:,.0f} so'm"


@admin.register(ShopSettings)
class ShopSettingsAdmin(admin.ModelAdmin):
    list_display = ("__str__", "is_open", "delivery_fee", "min_order_amount", "open_hour", "close_hour")

    def has_add_permission(self, request):
        return not ShopSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(BroadcastLog)
class BroadcastLogAdmin(admin.ModelAdmin):
    list_display = ("id", "short_text", "sent", "failed", "author", "created_at")
    readonly_fields = ("sent", "failed", "author", "created_at", "updated_at")
    search_fields = ("text",)

    @admin.display(description="Matn")
    def short_text(self, obj):
        return obj.text[:70] + ("…" if len(obj.text) > 70 else "")


@admin.register(OrderStatusLog)
class OrderStatusLogAdmin(admin.ModelAdmin):
    list_display = ("order", "status", "actor", "note", "created_at")
    list_filter = ("status",)
    search_fields = ("order__id",)
