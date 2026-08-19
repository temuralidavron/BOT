from asgiref.sync import sync_to_async

from core.models import Category, Product, ShopSettings


@sync_to_async
def active_categories() -> list[Category]:
    return list(Category.objects.filter(is_active=True, products__is_active=True).distinct())


@sync_to_async
def get_category(category_id: int) -> Category | None:
    return Category.objects.filter(pk=category_id, is_active=True).first()


@sync_to_async
def products_of(category_id: int) -> list[Product]:
    return list(Product.objects.filter(category_id=category_id, is_active=True))


@sync_to_async
def get_product(product_id: int) -> Product | None:
    return Product.objects.select_related("category").filter(pk=product_id, is_active=True).first()


@sync_to_async
def save_photo_file_id(product_id: int, file_id: str) -> None:
    Product.objects.filter(pk=product_id).update(photo_file_id=file_id)


@sync_to_async
def shop_settings() -> ShopSettings:
    return ShopSettings.load()


@sync_to_async
def shop_is_open() -> tuple[bool, str]:
    cfg = ShopSettings.load()
    return cfg.is_working_now(), cfg.closed_message


@sync_to_async
def toggle_shop() -> bool:
    cfg = ShopSettings.load()
    cfg.is_open = not cfg.is_open
    cfg.save(update_fields=["is_open"])
    return cfg.is_open
