"""All user-facing strings live here, so translation stays a one-file job."""

WELCOME = (
    "👋 Assalomu alaykum, <b>{name}</b>!\n\n"
    "<b>Tez Yetkazish</b> botiga xush kelibsiz.\n"
    "Menyudan taom tanlang, savatga qo'shing va manzilingizni yuboring — "
    "qolganini biz bajaramiz. 🛵"
)
ASK_NAME = "Ismingizni kiriting (masalan: <i>Alisher Vohidov</i>):"
ASK_NAME_INVALID = "❌ Ism kamida 3 ta harfdan iborat bo'lsin. Qayta kiriting:"
ASK_PHONE = "📱 Telefon raqamingizni yuboring.\n\nQuyidagi tugmani bosing yoki <code>+998901234567</code> ko'rinishida yozing."
ASK_PHONE_INVALID = "❌ Raqam noto'g'ri. Namuna: <code>+998901234567</code>"
REGISTERED = "✅ Ro'yxatdan o'tdingiz, <b>{name}</b>!\nEndi menyuni ko'rishingiz mumkin."

MAIN_MENU = "🏠 <b>Asosiy menyu</b>\nKerakli bo'limni tanlang:"
CATEGORIES = "🍽 <b>Kategoriyalar</b>\nQaysi biridan boshlaymiz?"
NO_CATEGORIES = "😕 Hozircha kategoriyalar yo'q. Keyinroq urinib ko'ring."
CATEGORY_EMPTY = "😕 Bu kategoriyada hozircha mahsulot yo'q."
PRODUCT_CARD = "<b>{name}</b>\n\n{description}\n\n💰 Narxi: <b>{price}</b>\n🧺 Savatda: <b>{in_cart} ta</b>"
PRODUCT_ADDED = "✅ <b>{name}</b> savatga qo'shildi ({qty} ta)"

CART_EMPTY = "🧺 Savatingiz bo'sh.\n\nMenyudan biror narsa tanlang!"
CART_HEADER = "🧺 <b>Savatingiz</b>\n\n{lines}\n\n➖➖➖➖➖➖➖➖\n💰 Mahsulotlar: <b>{items_total}</b>\n🛵 Yetkazish: <b>{delivery}</b>\n💳 Jami: <b>{total}</b>"
CART_CLEARED = "🗑 Savat tozalandi."
CART_MIN_ORDER = "⚠️ Minimal buyurtma summasi <b>{min_amount}</b>.\nSavatingiz: <b>{current}</b>. Yana <b>{need}</b> lik mahsulot qo'shing."
FREE_DELIVERY_HINT = "🎁 Yana <b>{need}</b> qo'shsangiz — yetkazish bepul!"
FREE_DELIVERY_APPLIED = "🎁 Yetkazish bepul!"

SHOP_CLOSED = "🌙 {message}"

CHECKOUT_PHONE = "📱 Buyurtma uchun telefon raqam:\n\nJoriy raqam: <b>{phone}</b>"
CHECKOUT_LOCATION = (
    "📍 <b>Manzilni yuboring</b>\n\n"
    "<b>1-usul.</b> Pastdagi «📍 Lokatsiya yuborish» tugmasi — eng aniq usul.\n"
    "<i>Faqat telefondagi Telegramda ishlaydi. Kompyuterdagi Telegramda bu tugma "
    "hech nima qilmaydi — bu Telegramning cheklovi.</i>\n\n"
    "<b>2-usul.</b> Manzilni shunchaki <b>matn bilan yozing</b>:\n"
    "<code>Chilonzor 9-kvartal, 42-uy, 15-xonadon</code>\n\n"
    "Ikkalasi ham bir xil ishlaydi — qulayini tanlang."
)
CHECKOUT_LOCATION_INVALID = (
    "❌ Buni manzil sifatida qabul qila olmayman.\n\n"
    "📍 Lokatsiya yuboring <b>yoki</b> manzilni matn bilan yozing "
    "(kamida 5 ta belgi):\n<code>Chilonzor 9-kvartal, 42-uy</code>"
)
CHECKOUT_LOCATION_BUTTON_FAILED = (
    "🖥 <b>Kompyuterdagi Telegram lokatsiya yubora olmaydi.</b>\n\n"
    "Telefoningizdagi Telegramdan yuboring, yoki manzilni shu yerga "
    "<b>matn bilan yozing</b>:\n<code>Chilonzor 9-kvartal, 42-uy</code>"
)
CHECKOUT_COMMENT = "💬 Buyurtmaga izoh qoldirasizmi? (masalan: <i>domofon 12, 3-qavat</i>)\n\nKerak bo'lmasa «O'tkazib yuborish» tugmasini bosing."
CHECKOUT_PAYMENT = "💳 To'lov turini tanlang:"
CHECKOUT_CONFIRM = (
    "🧾 <b>Buyurtmani tasdiqlang</b>\n\n"
    "{lines}\n\n➖➖➖➖➖➖➖➖\n"
    "💰 Mahsulotlar: <b>{items_total}</b>\n"
    "🛵 Yetkazish: <b>{delivery}</b>\n"
    "💳 Jami: <b>{total}</b>\n\n"
    "📱 Telefon: <b>{phone}</b>\n"
    "📍 Manzil: {address}\n"
    "💵 To'lov: <b>{payment}</b>\n"
    "💬 Izoh: {comment}"
)
ORDER_CREATED = (
    "🎉 <b>Buyurtma #{id} qabul qilindi!</b>\n\n"
    "Operatorlarimiz tez orada tasdiqlaydi. Holatni «📦 Buyurtmalarim» bo'limidan kuzating."
)
ORDER_CANCELED_BY_USER = "❌ Buyurtma #{id} bekor qilindi."
CHECKOUT_ABORTED = "↩️ Buyurtma rasmiylashtirish bekor qilindi."

MY_ORDERS_EMPTY = "📦 Sizda hali buyurtma yo'q."
MY_ORDERS = "📦 <b>Buyurtmalarim</b>\n\nBatafsil ko'rish uchun tanlang:"
ORDER_CARD = (
    "🧾 <b>Buyurtma #{id}</b>\n"
    "📅 {created}\n"
    "📊 Holat: <b>{status}</b>\n\n"
    "{lines}\n\n➖➖➖➖➖➖➖➖\n"
    "💰 Mahsulotlar: <b>{items_total}</b>\n"
    "🛵 Yetkazish: <b>{delivery}</b>\n"
    "💳 Jami: <b>{total}</b>\n\n"
    "📱 {phone}\n"
    "📍 {address}\n"
    "💵 {payment}\n"
    "{courier}"
)
ORDER_RECEIVED_THANKS = "🎉 Rahmat! Buyurtma #{id} yakunlandi.\nYana buyurtma berishni kutamiz! 🍽"

PROFILE = (
    "👤 <b>Profil</b>\n\n"
    "Ism: <b>{name}</b>\n"
    "Telefon: <b>{phone}</b>\n"
    "Rol: <b>{role}</b>\n"
    "Buyurtmalar: <b>{orders}</b> ta\n"
    "Ro'yxatdan o'tgan: {created}"
)
PROFILE_NAME_UPDATED = "✅ Ism yangilandi: <b>{name}</b>"
PROFILE_PHONE_UPDATED = "✅ Telefon yangilandi: <b>{phone}</b>"

HELP = (
    "ℹ️ <b>Yordam</b>\n\n"
    "/start — botni qayta ishga tushirish\n"
    "/menu — menyuni ochish\n"
    "/cart — savat\n"
    "/orders — buyurtmalarim\n"
    "/help — shu yordam\n\n"
    "Savollar bo'lsa: @support"
)

BLOCKED = "🚫 Siz bloklangansiz. Administrator bilan bog'laning."
NOT_ALLOWED = "🚫 Bu bo'lim siz uchun emas."
SOMETHING_WRONG = "⚠️ Nimadir noto'g'ri ketdi. Qaytadan urinib ko'ring."
OLD_MESSAGE = "⚠️ Bu xabar eskirgan. /menu buyrug'ini yuboring."

COURIER_PANEL = "🛵 <b>Kuryer paneli</b>\n\nSmena: <b>{shift}</b>"
COURIER_SHIFT_ON = "🟢 Smena boshlandi. Yangi buyurtmalar sizga yuboriladi."
COURIER_SHIFT_OFF = "🔴 Smena tugadi."
COURIER_NO_FREE = "📭 Hozircha bo'sh buyurtma yo'q."
COURIER_FREE_LIST = "📋 <b>Bo'sh buyurtmalar</b> ({count} ta)"
COURIER_ORDER_CARD = (
    "🧾 <b>Buyurtma #{id}</b>\n"
    "📊 {status}\n\n"
    "{lines}\n\n➖➖➖➖➖➖➖➖\n"
    "💳 Jami: <b>{total}</b> ({payment})\n\n"
    "👤 {client}\n"
    "📱 {phone}\n"
    "📍 {address}\n"
    "💬 {comment}"
)
COURIER_TOOK = "✅ Buyurtma #{id} sizga biriktirildi. Yaxshi yo'l! 🛵"
COURIER_ALREADY_TAKEN = "⚠️ Buyurtma #{id} allaqachon boshqa kuryerda."
COURIER_DELIVERED = "📦 Buyurtma #{id} yetkazildi deb belgilandi. Mijoz tasdig'ini kutamiz."
COURIER_MY_EMPTY = "📭 Sizda faol buyurtma yo'q."
COURIER_MY = "🛵 <b>Mening buyurtmalarim</b>"
COURIER_NEW_ORDER = "🆕 <b>Yangi buyurtma #{id}</b>\n\n{lines}\n\n💳 <b>{total}</b> ({payment})\n📍 {address}"
COURIER_STATS = (
    "📊 <b>Kuryer statistikasi</b>\n\n"
    "Bugun yetkazilgan: <b>{today}</b>\n"
    "Shu oy: <b>{month}</b>\n"
    "Jami: <b>{total}</b>\n"
    "Faol buyurtmalar: <b>{active}</b>"
)

ADMIN_PANEL = "⚙️ <b>Admin panel</b>\nBo'limni tanlang:"
ADMIN_NEW_ORDER = (
    "🔔 <b>YANGI BUYURTMA #{id}</b>\n\n"
    "{lines}\n\n➖➖➖➖➖➖➖➖\n"
    "💳 Jami: <b>{total}</b> ({payment})\n\n"
    "👤 {client}\n"
    "📱 {phone}\n"
    "📍 {address}\n"
    "💬 {comment}"
)
ADMIN_ORDER_CONFIRMED = "✅ #{id} tasdiqlandi. Kuryerlarga yuborildi."
ADMIN_ORDER_CANCELED = "❌ #{id} bekor qilindi."
ADMIN_ASK_CANCEL_REASON = "✍️ Bekor qilish sababini yozing:"
ADMIN_STATS = (
    "📊 <b>Statistika</b>\n\n"
    "<b>Buyurtmalar</b>\n"
    "• Bugun: <b>{orders_today}</b>\n"
    "• Shu oy: <b>{orders_month}</b>\n"
    "• Jami: <b>{orders_total}</b>\n"
    "• Faol: <b>{orders_active}</b>\n\n"
    "<b>Tushum (yakunlangan)</b>\n"
    "• Bugun: <b>{revenue_today}</b>\n"
    "• Shu oy: <b>{revenue_month}</b>\n"
    "• Jami: <b>{revenue_total}</b>\n\n"
    "<b>Foydalanuvchilar</b>\n"
    "• Mijozlar: <b>{clients}</b>\n"
    "• Kuryerlar: <b>{couriers}</b>\n"
    "• Bloklangan: <b>{blocked}</b>\n\n"
    "<b>TOP mahsulotlar</b>\n{top_products}"
)
ADMIN_ORDERS_EMPTY = "📭 Bu holatda buyurtma yo'q."
ADMIN_BROADCAST_ASK = "📣 Yubormoqchi bo'lgan xabaringizni yozing:"
ADMIN_BROADCAST_CONFIRM = "📣 Quyidagi xabar <b>{count}</b> ta foydalanuvchiga yuboriladi:\n\n{text}"
ADMIN_BROADCAST_DONE = "✅ Yuborildi: <b>{sent}</b>\n❌ Xatolik: <b>{failed}</b>"
ADMIN_SHOP_SETTINGS = (
    "🏪 <b>Do'kon sozlamalari</b>\n\n"
    "Holat: <b>{state}</b>\n"
    "Ish vaqti: <b>{open_hour}:00 - {close_hour}:00</b>\n"
    "Yetkazish: <b>{fee}</b>\n"
    "Minimal buyurtma: <b>{min_order}</b>\n"
    "Bepul yetkazish: <b>{free_from}</b> dan"
)
CANCELLED = "↩️ Bekor qilindi."

CLIENT_CONFIRMED = "✅ <b>Buyurtma #{id} tasdiqlandi!</b>\n\nTez orada kuryer yo'lga chiqadi. 🛵"
CLIENT_CANCELED = "❌ <b>Buyurtma #{id} bekor qilindi.</b>"
CLIENT_COURIER_ASSIGNED = (
    "🛵 <b>Buyurtma #{id} yo'lga chiqdi!</b>\n\n"
    "Kuryer: <b>{courier}</b>\n📱 {phone}"
)
CLIENT_AWAITING_CONFIRM = (
    "📦 <b>Buyurtma #{id} yetkazildi!</b>\n\n"
    "Iltimos, buyurtmani olganingizni tasdiqlang 👇"
)
CLIENT_PROBLEM_SENT = "📨 Murojaatingiz operatorlarga yuborildi. Tez orada bog'lanamiz."

CLIENT_STATUS = {
    "confirmed": CLIENT_CONFIRMED,
    "preparing": "👨‍🍳 Buyurtma #{id} tayyorlanmoqda…",
    "delivering": "🛵 Buyurtma #{id} yo'lda!",
    "awaiting_confirm": CLIENT_AWAITING_CONFIRM,
    "completed": "🎉 Buyurtma #{id} yakunlandi. Rahmat!",
    "canceled": CLIENT_CANCELED,
}

CATEGORY_HEADER = "{emoji} <b>{name}</b>\n\nMahsulotni tanlang:"
PRODUCT_ADDED_TOAST = "✅ {name} — savatda {qty} ta"
CHECKOUT_PHONE_REQUIRED = "Avval raqam kiriting"
ORDER_NOT_CANCELABLE = "Buyurtma allaqachon jarayonda, bekor qilib bo'lmaydi."
ORDER_NOT_CONFIRMABLE = "Bu buyurtmani hozir tasdiqlab bo'lmaydi."
PROBLEM_REPORT = (
    "⚠️ <b>Muammo</b> — buyurtma #{id}\n"
    "👤 {name} ({phone})\n"
    "📊 {status}"
)
CLIENT_CANCELED_ADMIN = "❌ Mijoz #{id} buyurtmani bekor qildi."

ADMIN_ORDERS_NEW_TITLE = "🆕 <b>Yangi buyurtmalar</b>"
ADMIN_ORDERS_ACTIVE_TITLE = "🔥 <b>Faol buyurtmalar</b>"
ADMIN_LIST_COUNT = "{title} ({count} ta)"
ADMIN_BROADCAST_PROMPT = "✍️ Matnni yuboring:"
ADMIN_BROADCAST_SENDING = "📤 Yuborilmoqda…"
ADMIN_SHOP_OPENED = "🟢 Do'kon ochildi"
ADMIN_SHOP_CLOSED = "🔴 Do'kon yopildi"
ADMIN_ORDER_TAKEN = "🛵 #{id} — {courier} oldi."
ADMIN_ORDER_DONE = "🎉 #{id} yakunlandi — {total}"
NO_LOCATION = "Lokatsiya yo'q"

COURIER_ORDER_BUSY = "⚠️ Buyurtma #{id} band."
COURIER_ORDER_CANCELED = "❌ Buyurtma #{id} bekor qilindi."
COURIER_ORDER_CONFIRMED_BY_CLIENT = "🎉 #{id} mijoz tomonidan tasdiqlandi."
COURIER_CANNOT_CLOSE = "Bu buyurtmani yopib bo'lmaydi."
CANCEL_REASON_SUFFIX = "\n\nSabab: <i>{reason}</i>"
PLACEHOLDER_MAIN = "Bo'limni tanlang…"
PLACEHOLDER_LOCATION = "Lokatsiya yoki manzil matni…"
QTY_LIMIT = "1 dan {max} gacha tanlash mumkin"
