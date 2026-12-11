from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True
    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(
            name="Training",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("title", models.CharField(max_length=150, verbose_name="Название")),
                ("direction", models.CharField(max_length=100, verbose_name="Направление")),
                ("trainer", models.CharField(max_length=150, verbose_name="Имя тренера")),
                ("start_time", models.DateTimeField(verbose_name="Дата и время начала")),
                ("free_places", models.PositiveIntegerField(verbose_name="Свободные места")),
            ],
            options={"verbose_name": "Тренировка", "verbose_name_plural": "Тренировки", "ordering": ["start_time", "pk"]},
        ),
        migrations.CreateModel(
            name="Booking",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("comment", models.TextField(blank=True, verbose_name="Комментарий клиента")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")),
                ("status", models.CharField(choices=[("active", "Активна"), ("cancelled", "Отменена")], default="active", max_length=9, verbose_name="Статус")),
                ("training", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="bookings", to="training.training", verbose_name="Тренировка")),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="bookings", to=settings.AUTH_USER_MODEL, verbose_name="Клиент")),
            ],
            options={"verbose_name": "Запись", "verbose_name_plural": "Записи", "ordering": ["-created_at", "-pk"]},
        ),
        migrations.AddConstraint(
            model_name="booking",
            constraint=models.UniqueConstraint(condition=models.Q(status="active"), fields=("training", "user"), name="unique_active_booking"),
        ),
    ]
