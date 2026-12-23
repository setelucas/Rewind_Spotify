"""Modelos de identidade Spotify e curadoria local, separados do Django User."""

from django.db import models
from django.utils import timezone

class SpotifyUser(models.Model):
    """Identidade Spotify persistida e preferências pessoais do Rewind.

    spotify_id é a chave primária. Tokens são dados sensíveis armazenados
    localmente; não exporte o banco. Este modelo não é o User do Django.
    """
    spotify_id = models.CharField(max_length=100, primary_key=True)
    display_name = models.CharField(max_length=200, null=True, blank=True)
    email = models.EmailField(null=True, blank=True)
    profile_image = models.URLField(null=True, blank=True)
    access_token = models.TextField()
    refresh_token = models.TextField(null=True, blank=True)
    token_expires_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Campos editáveis pelo usuário
    bio = models.TextField(max_length=500, blank=True, default="Apaixonado por música, sempre descobrindo novos sons e compartilhando as melhores playlists.")
    custom_rewind_title = models.CharField(max_length=100, blank=True, default="Meu Rewind Musical")
    
    def __str__(self):
        """Retorne o nome exibido, ou o Spotify ID quando não houver nome."""
        return self.display_name or self.spotify_id

    def is_token_expired(self):
        """Informe se token_expires_at chegou ao instante atual, em fuso compatível."""
        return self.token_expires_at <= timezone.now()

class CustomRewindItem(models.Model):
    """Item de curadoria associado a um SpotifyUser, ordenado por position.

    Não representa um log de execução nem o ranking dinâmico da Web API.
    A exclusão do usuário propaga para seus itens via CASCADE.
    """
    user = models.ForeignKey(SpotifyUser, on_delete=models.CASCADE, related_name='custom_rewind_items')
    title = models.CharField(max_length=200)
    artist = models.CharField(max_length=200)
    album = models.CharField(max_length=200, blank=True, null=True)
    duration = models.CharField(max_length=10, blank=True, null=True)  # formato "3:45"
    popularity = models.IntegerField(blank=True, null=True)
    description = models.TextField(max_length=300, blank=True)
    position = models.PositiveSmallIntegerField()
    image = models.URLField(max_length=500, blank=True, null=True)
    spotify_url = models.URLField(max_length=500, blank=True, null=True)
    
    class Meta:
        ordering = ['position']
    
    def __str__(self):
        """Retorne uma descrição legível com posição, nome e artista."""
        return f"{self.position}º - {self.title} by {self.artist}"
