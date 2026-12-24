from django.urls import path

from bookings import views

urlpatterns = [path("slots/", views.slots)]
