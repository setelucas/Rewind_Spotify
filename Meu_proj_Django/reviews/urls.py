"""Rotas do módulo de avaliações sob /avaliacoes/, namespace reviews."""

from django.urls import path
from . import views

app_name = "reviews"
urlpatterns = [
    path("", views.index, name="index"),
    path("<str:kind>/<str:spotify_id>/", views.item_detail, name="detail"),
]
