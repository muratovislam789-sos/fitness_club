from datetime import timedelta
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from django.contrib.auth import get_user_model
from django.db import close_old_connections, connection
from django.test import Client, TestCase, TransactionTestCase
from django.urls import reverse
from django.utils import timezone

from .models import Booking, Training


def create_training(title, places, days=1, direction="Йога"):
    return Training.objects.create(
        title=title, direction=direction, trainer="Тренер",
        start_time=timezone.now() + timedelta(days=days), free_places=places,
    )


class BookingTests(TestCase):
    def setUp(self):
        self.user1 = get_user_model().objects.create_user("client1")
        self.user2 = get_user_model().objects.create_user("client2")
        self.first = create_training("Утренняя йога", 1)
        self.second = create_training("Вечерняя йога", 3, 2)
        self.past = create_training("Прошедшая йога", 4, -1)
        self.other = create_training("Пилатес", 5, 3, "Пилатес")
        self.client1 = Client()
        self.client2 = Client()
        self.client1.force_login(self.user1)
        self.client2.force_login(self.user2)

    def book(self, client, training=None):
        return client.post(
            reverse("book_training", args=[(training or self.first).pk]),
            {"comment": "Впервые на занятии"}, follow=True,
        )

    def cancel(self, client, booking):
        return client.post(reverse("cancel_booking", args=[booking.pk]), follow=True)

    def test_schedule_filters_summary(self):
        response = self.client.get(reverse("schedule"), {"direction": "Йога"})
        self.assertEqual(list(response.context["trainings"]), [self.first, self.second])
        self.assertEqual(response.context["summary"], {
            "count": 2, "total": 4, "average": 2.0, "minimum": 1, "maximum": 3,
        })
        self.assertEqual([t.active_count for t in response.context["trainings"]], [0, 0])
        for params in [
            {"q": "Утренняя"},
            {"q": "Утренняя", "direction": "Йога"},
        ]:
            response = self.client.get(reverse("schedule"), params)
            self.assertEqual(list(response.context["trainings"]), [self.first])
        response = self.client.get(reverse("schedule"), {"q": "ничего"})
        self.assertContains(response, "Тренировки не найдены")
        self.assertEqual(response.context["summary"]["count"], 0)

    def test_cyrillic_case_insensitive_search(self):
        if connection.vendor != "postgresql":
            self.skipTest("SQLite не поддерживает регистронезависимый LIKE для кириллицы")
        response = self.client.get(reverse("schedule"), {"q": "утренняя", "direction": "Йога"})
        self.assertEqual(list(response.context["trainings"]), [self.first])

    def test_admin_filter(self):
        self.book(self.client1)
        self.cancel(self.client1, Booking.objects.get(user=self.user1))
        self.book(self.client2)
        admin = get_user_model().objects.create_superuser("admin", password="test-password")
        self.client.force_login(admin)
        response = self.client.get(reverse("admin:training_booking_changelist"), {
            "training__id__exact": self.first.pk, "status__exact": "active",
        })
        self.assertEqual([b.user for b in response.context["cl"].result_list], [self.user2])

    def test_full_cancel_and_rebooking(self):
        detail = reverse("training_detail", args=[self.first.pk])
        self.assertContains(self.client.get(detail), "войдите в аккаунт")
        self.client1.get(detail)
        self.client2.get(detail)
        self.assertContains(self.book(self.client1), "Вы успешно записались")
        self.first.refresh_from_db()
        self.assertEqual(self.first.free_places, 0)
        response = self.client.get(reverse("schedule"), {"direction": "Йога"})
        self.assertEqual(response.context["summary"]["total"], 3)
        self.assertEqual(response.context["trainings"][0].active_count, 1)
        self.assertContains(self.book(self.client2), "Свободных мест больше нет")
        booking = Booking.objects.get(user=self.user1)
        self.assertEqual(booking.comment, "Впервые на занятии")
        self.assertEqual(self.cancel(self.client2, booking).status_code, 404)
        self.assertContains(self.cancel(self.client1, booking), "Отменена")
        self.first.refresh_from_db()
        self.assertEqual(self.first.free_places, 1)
        self.assertContains(self.cancel(self.client1, booking), "Запись уже отменена")
        self.first.refresh_from_db()
        self.assertEqual(self.first.free_places, 1)
        self.assertContains(self.book(self.client2), "Активна")
        self.assertEqual(Booking.objects.filter(status="active").get().user, self.user2)
        response = self.client.get(reverse("schedule"), {"direction": "Йога"})
        self.assertEqual(response.context["trainings"][0].active_count, 1)
        self.assertEqual(self.client1.get(reverse("my_bookings")).context["bookings"].count(), 1)
        self.assertEqual(self.client2.get(reverse("my_bookings")).context["bookings"].count(), 1)
        self.cancel(self.client2, Booking.objects.get(user=self.user2))
        self.book(self.client1)
        self.assertEqual(Booking.objects.filter(user=self.user1).count(), 2)

    def test_duplicate_and_past(self):
        self.book(self.client1, self.second)
        self.assertContains(self.book(self.client1, self.second), "У вас уже есть активная запись")
        self.second.refresh_from_db()
        self.assertEqual(self.second.free_places, 2)
        self.assertContains(self.book(self.client1, self.past), "Тренировка уже началась")
        self.assertEqual(Booking.objects.count(), 1)
        self.assertEqual(self.client.get(reverse("my_bookings")).status_code, 302)
        self.assertEqual(self.client.post(reverse("book_training", args=[self.first.pk])).status_code, 302)
        self.assertEqual(self.client1.get(reverse("book_training", args=[self.first.pk])).status_code, 405)


class ConcurrencyTests(TransactionTestCase):
    def test_last_place(self):
        if connection.vendor != "postgresql":
            self.skipTest("Для проверки блокировок требуется PostgreSQL")
        training = create_training("Йога", 1)
        users = [get_user_model().objects.create_user(f"client{i}") for i in range(2)]
        clients = [Client(), Client()]
        for client, user in zip(clients, users):
            client.force_login(user)
        barrier = Barrier(2, timeout=10)

        def book(client):
            close_old_connections()
            try:
                barrier.wait()
                return client.post(
                    reverse("book_training", args=[training.pk]), {"comment": "Тест"},
                    follow=True,
                ).content.decode()
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(book, clients))
        self.assertEqual(sum("Вы успешно записались" in r for r in results), 1)
        self.assertEqual(sum("Свободных мест больше нет" in r for r in results), 1)
        training.refresh_from_db()
        self.assertEqual(training.free_places, 0)
        self.assertEqual(Booking.objects.filter(status="active").count(), 1)
