"""Modelagem relacional do conteúdo avaliado e das opiniões dos usuários."""

from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models


class MusicItem(models.Model):
    """Identifique um conteúdo musical avaliado, pelo par kind e spotify_id.

    O título é um rótulo persistido para fallback; não armazena audio/capa.
    O par tipo + ID externo é único no banco.
    """
    class Kind(models.TextChoices):
        """Tipos aceitos de conteúdo, com valores de API e rótulos para a interface."""
        TRACK = "track", "Música"
        ALBUM = "album", "Álbum"
        ARTIST = "artist", "Artista"

    kind = models.CharField(max_length=6, choices=Kind.choices)
    spotify_id = models.CharField(max_length=64)
    title = models.CharField(max_length=300)

    class Meta:
        constraints = [
            # Títulos não identificam uma gravação de forma inequívoca.
            models.UniqueConstraint(fields=["kind", "spotify_id"], name="unique_review_item"),
        ]

    def __str__(self):
        """Use o título do catálogo como representação legível do registro."""
        return self.title


class Review(models.Model):
    """Avaliação escrita por um SpotifyUser sobre um MusicItem.

    A nota precisa estar entre 1 e 5 e há uma única avaliação por autor/item;
    a exclusão do autor ou item remove a opinião associada. A ordenação
    padrão privilegia a atualização mais recente.
    """
    user = models.ForeignKey("spotify_app.SpotifyUser", on_delete=models.CASCADE, related_name="reviews")
    item = models.ForeignKey(MusicItem, on_delete=models.CASCADE, related_name="reviews")
    rating = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    comment = models.TextField(max_length=3000, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        constraints = [
            models.UniqueConstraint(fields=["user", "item"], name="one_review_per_user_item"),
            # O banco também precisa rejeitar valores inválidos quando a gravação
            # não passa pelo ModelForm.
            models.CheckConstraint(condition=models.Q(rating__gte=1, rating__lte=5), name="review_rating_range"),
        ]

    def __str__(self):
        """Retorne título e nota como representação amigável, sem incluir tokens."""
        return f"{self.item}: {self.rating}/5"
