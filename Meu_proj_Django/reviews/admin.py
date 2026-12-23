"""Registros de MusicItem e Review no admin padrão do Django."""

from django.contrib import admin
from .models import MusicItem, Review

@admin.register(MusicItem)
class MusicItemAdmin(admin.ModelAdmin):
    """Configure lista, busca e filtro de tipo no admin de itens."""
    list_display = ("title", "kind", "spotify_id")
    search_fields = ("title", "spotify_id")
    list_filter = ("kind",)

@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    """Configure lista de avaliações, filtros de nota/tipo e busca textual."""
    list_display = ("item", "user", "rating", "updated_at")
    list_filter = ("rating", "item__kind")
    search_fields = ("item__title", "comment")
