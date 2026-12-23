from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models


class MusicItem(models.Model):
    class Kind(models.TextChoices):
        TRACK = "track", "Música"
        ALBUM = "album", "Álbum"
        ARTIST = "artist", "Artista"

    kind = models.CharField(max_length=6, choices=Kind.choices)
    spotify_id = models.CharField(max_length=64)
    title = models.CharField(max_length=300)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["kind", "spotify_id"], name="unique_review_item"),
        ]

    def __str__(self):
        return self.title


class Review(models.Model):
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
            models.CheckConstraint(condition=models.Q(rating__gte=1, rating__lte=5), name="review_rating_range"),
        ]

    def __str__(self):
        return f"{self.item}: {self.rating}/5"
