from django.conf import settings
from django.db import models


class Training(models.Model):
    title = models.CharField("Название", max_length=150)
    direction = models.CharField("Направление", max_length=100)
    trainer = models.CharField("Имя тренера", max_length=150)
    start_time = models.DateTimeField("Дата и время начала")
    free_places = models.PositiveIntegerField("Свободные места")

    class Meta:
        verbose_name = "Тренировка"
        verbose_name_plural = "Тренировки"
        ordering = ["start_time", "pk"]

    def __str__(self):
        return self.title


class Booking(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", "Активна"
        CANCELLED = "cancelled", "Отменена"

    training = models.ForeignKey(
        Training, on_delete=models.CASCADE, related_name="bookings",
        verbose_name="Тренировка",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name="bookings", verbose_name="Клиент",
    )
    comment = models.TextField("Комментарий клиента", blank=True)
    created_at = models.DateTimeField("Дата создания", auto_now_add=True)
    status = models.CharField(
        "Статус", max_length=9, choices=Status.choices, default=Status.ACTIVE,
    )

    class Meta:
        verbose_name = "Запись"
        verbose_name_plural = "Записи"
        ordering = ["-created_at", "-pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["training", "user"],
                condition=models.Q(status="active"),
                name="unique_active_booking",
            )
        ]

    def __str__(self):
        return f"{self.user} — {self.training}"
