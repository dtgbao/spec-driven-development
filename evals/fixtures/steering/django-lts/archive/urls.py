from django.urls import path

from letters import views

urlpatterns = [path("letters/<int:pk>/", views.letter)]
