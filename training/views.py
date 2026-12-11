from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import transaction
from django.db.models import Avg, Count, F, Max, Min, Q, Sum
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.views.generic import DetailView, ListView

from .forms import BookingForm
from .models import Booking, Training


class ScheduleView(ListView):
    model = Training
    template_name = "training/schedule.html"
    context_object_name = "trainings"

    def get_queryset(self):
        queryset = Training.objects.filter(start_time__gt=timezone.now())
        title = self.request.GET.get("q", "").strip()
        direction = self.request.GET.get("direction", "").strip()
        if title:
            queryset = queryset.filter(title__icontains=title)
        if direction:
            queryset = queryset.filter(direction__iexact=direction)
        return queryset.annotate(
            active_count=Count("bookings", filter=Q(bookings__status=Booking.Status.ACTIVE))
        ).order_by("start_time", "pk")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["summary"] = self.object_list.aggregate(
            count=Count("pk"), total=Sum("free_places"), average=Avg("free_places"),
            minimum=Min("free_places"), maximum=Max("free_places"),
        )
        context["directions"] = Training.objects.filter(
            start_time__gt=timezone.now()
        ).order_by("direction").values_list("direction", flat=True).distinct()
        context["q"] = self.request.GET.get("q", "").strip()
        context["selected_direction"] = self.request.GET.get("direction", "").strip()
        return context


class TrainingDetailView(DetailView):
    model = Training
    template_name = "training/detail.html"
    context_object_name = "training"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["form"] = BookingForm()
        context["is_upcoming"] = self.object.start_time > timezone.now()
        return context


@login_required
@require_POST
def book_training(request, pk):
    form = BookingForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Проверьте комментарий.")
        return redirect("training_detail", pk=pk)

    # Блокируем строку тренировки до завершения транзакции.
    # Второй клиент увидит уже обновлённое число мест.
    with transaction.atomic():
        training = get_object_or_404(Training.objects.select_for_update(), pk=pk)
        if training.start_time <= timezone.now():
            messages.error(request, "Тренировка уже началась.")
        elif training.free_places == 0:
            messages.error(request, "Свободных мест больше нет")
        elif Booking.objects.filter(
            training=training, user=request.user, status=Booking.Status.ACTIVE
        ).exists():
            messages.error(request, "У вас уже есть активная запись на эту тренировку.")
        else:
            booking = form.save(commit=False)
            booking.training = training
            booking.user = request.user
            booking.save()
            Training.objects.filter(pk=pk).update(free_places=F("free_places") - 1)
            messages.success(request, "Вы успешно записались на тренировку.")
            return redirect("my_bookings")
    return redirect("training_detail", pk=pk)


class MyBookingsView(LoginRequiredMixin, ListView):
    model = Booking
    template_name = "training/my_bookings.html"
    context_object_name = "bookings"

    def get_queryset(self):
        return Booking.objects.filter(user=self.request.user).select_related("training")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["now"] = timezone.now()
        return context


@login_required
@require_POST
def cancel_booking(request, pk):
    # Сначала узнаём тренировку, затем блокируем её и запись в том же
    # порядке, что и при бронировании.
    own_booking = get_object_or_404(Booking, pk=pk, user=request.user)
    with transaction.atomic():
        training = get_object_or_404(
            Training.objects.select_for_update(), pk=own_booking.training_id
        )
        booking = get_object_or_404(
            Booking.objects.select_for_update(), pk=pk, user=request.user
        )
        if booking.status != Booking.Status.ACTIVE:
            messages.error(request, "Запись уже отменена.")
        elif training.start_time <= timezone.now():
            messages.error(request, "Нельзя отменить запись после начала тренировки.")
        else:
            booking.status = Booking.Status.CANCELLED
            booking.save(update_fields=["status"])
            Training.objects.filter(pk=training.pk).update(free_places=F("free_places") + 1)
            messages.success(request, "Запись отменена. Место освобождено.")
    return redirect("my_bookings")
