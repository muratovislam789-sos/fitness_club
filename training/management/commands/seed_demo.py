from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from training.models import Training


class Command(BaseCommand):
    help = "Создаёт два аккаунта клиентов, администратора и четыре тренировки."

    @transaction.atomic
    def handle(self, *args, **options):
        User = get_user_model()
        for username, password, staff in [
            ("client1", "Client1Demo2026!", False),
            ("client2", "Client2Demo2026!", False),
            ("admin", "AdminDemo2026!", True),
        ]:
            if not User.objects.filter(username=username).exists():
                User.objects.create_user(
                    username=username, password=password,
                    is_staff=staff, is_superuser=staff,
                )

        now = timezone.localtime()
        trainings = [
            ("Утренняя йога", "Йога", "Анна Иванова", 1, 9, 1),
            ("Вечерняя йога", "Йога", "Анна Иванова", 2, 18, 3),
            ("Пилатес", "Пилатес", "Мария Орлова", 3, 12, 5),
            ("Растяжка", "Стретчинг", "Алексей Петров", -1, 16, 4),
        ]
        for title, direction, trainer, days, hour, places in trainings:
            start = (now + timedelta(days=days)).replace(
                hour=hour, minute=0, second=0, microsecond=0
            )
            Training.objects.get_or_create(title=title, defaults={
                "direction": direction,
                "trainer": trainer,
                "start_time": start,
                "free_places": places,
            })
        self.stdout.write(self.style.SUCCESS("Демонстрационные данные готовы."))
        self.stdout.write("client1 / Client1Demo2026!")
        self.stdout.write("client2 / Client2Demo2026!")
        self.stdout.write("admin / AdminDemo2026!")
