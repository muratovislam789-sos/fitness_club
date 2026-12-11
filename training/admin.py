from django.contrib import admin
from .models import Booking, Training


@admin.register(Training)
class TrainingAdmin(admin.ModelAdmin):
    list_display = ("title", "direction", "trainer", "start_time", "free_places")
    list_filter = ("direction", "start_time")
    search_fields = ("title", "trainer")


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("training", "user", "comment", "status", "created_at")
    list_filter = ("training", "status")
    search_fields = ("user__username", "comment")
    # Записи и статус меняются через клиентское приложение, чтобы
    # администратор случайно не нарушил счётчик свободных мест.
    readonly_fields = ("training", "user", "comment", "status", "created_at")

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


admin.site.site_header = "Администрирование фитнес-клуба"
admin.site.site_title = "Фитнес-клуб"
