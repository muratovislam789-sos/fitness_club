from django.urls import path
from . import views

urlpatterns = [
    path("", views.ScheduleView.as_view(), name="schedule"),
    path("trainings/<int:pk>/", views.TrainingDetailView.as_view(), name="training_detail"),
    path("trainings/<int:pk>/book/", views.book_training, name="book_training"),
    path("my-bookings/", views.MyBookingsView.as_view(), name="my_bookings"),
    path("bookings/<int:pk>/cancel/", views.cancel_booking, name="cancel_booking"),
]
