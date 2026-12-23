"""Configuração de registro do app de integração Spotify."""

from django.apps import AppConfig


class SpotifyAppConfig(AppConfig):
    """Registre o nome do app e o tipo padrão de chave primária Django."""
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'spotify_app'
