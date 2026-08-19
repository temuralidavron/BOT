from django.core.management.base import BaseCommand, CommandError

from core.models import Role, TgUser


class Command(BaseCommand):
    help = "Foydalanuvchi rolini o'zgartiradi: python manage.py setrole 123456789 courier"

    def add_arguments(self, parser):
        parser.add_argument("telegram_id", type=int)
        parser.add_argument("role", choices=[r.value for r in Role])

    def handle(self, *args, **options):
        user = TgUser.objects.filter(telegram_id=options["telegram_id"]).first()
        if not user:
            raise CommandError("Bunday foydalanuvchi topilmadi. Avval botga /start yuborsin.")
        user.role = options["role"]
        user.save(update_fields=["role", "updated_at"])
        self.stdout.write(self.style.SUCCESS(f"{user.full_name} -> {user.get_role_display()}"))
