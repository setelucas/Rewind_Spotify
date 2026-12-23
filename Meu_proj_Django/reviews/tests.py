from datetime import timedelta
from unittest.mock import patch
from django.db import IntegrityError, transaction
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from spotify_app.models import SpotifyUser
from .models import MusicItem, Review
from . import spotify


def sample(kind="track", item_id="abc123", title="Faixa de teste"):
    return {
        "id": item_id, "kind": kind, "title": title, "artist": "Artista de teste",
        "spotify_url": f"https://open.spotify.com/{kind}/{item_id}",
        "uri": f"spotify:{kind}:{item_id}", "duration_ms": 180000,
    }


class ReviewTests(TestCase):
    def setUp(self):
        self.user = SpotifyUser.objects.create(
            spotify_id="listener", display_name="Ouvinte teste", access_token="test",
            token_expires_at=timezone.now() + timedelta(hours=1),
        )
        self.other = SpotifyUser.objects.create(
            spotify_id="listener2", display_name="Outra pessoa", access_token="test",
            token_expires_at=timezone.now() + timedelta(hours=1),
        )
        self.client = Client(enforce_csrf_checks=True)
        session = self.client.session
        session["spotify_user_id"] = self.user.spotify_id
        session.save()
        self.url = reverse("reviews:detail", args=["track", "abc123"])

    def token(self):
        self.client.get(self.url)
        return self.client.cookies["csrftoken"].value

    def test_logged_out_redirect(self):
        self.assertRedirects(Client().get(reverse("reviews:index")), reverse("login"), fetch_redirect_response=False)

    @patch("reviews.spotify.search")
    def test_search_three_types(self, search):
        for kind in MusicItem.Kind.values:
            search.return_value = ([sample(kind)], False)
            response = self.client.get(reverse("reviews:index"), {"q": "Teste", "type": kind})
            self.assertContains(response, "Faixa de teste")
            search.assert_called_with(self.user, "Teste", kind, 0)

    @patch("reviews.spotify.detail", return_value=sample())
    def test_rating_create_edit_average(self, detail):
        csrf = self.token()
        res = self.client.post(self.url, {"rating": "5", "comment": "Excelente", "csrfmiddlewaretoken": csrf})
        self.assertRedirects(res, self.url, fetch_redirect_response=False)
        item = MusicItem.objects.get(kind="track", spotify_id="abc123")
        self.assertEqual(item.reviews.get().rating, 5)
        Review.objects.create(user=self.other, item=item, rating=3, comment="Boa")
        res = self.client.post(self.url, {"rating": "4", "comment": "Gostei", "csrfmiddlewaretoken": csrf})
        self.assertRedirects(res, self.url, fetch_redirect_response=False)
        self.assertEqual(item.reviews.count(), 2)
        self.assertEqual(item.reviews.get(user=self.user).rating, 4)
        self.assertEqual(item.reviews.get(user=self.other).rating, 3)
        response = self.client.get(self.url)
        self.assertEqual(response.context["summary"]["average"], 3.5)
        self.assertContains(response, "Terminei · Avaliar")
        self.assertContains(response, "Gostei")

    @patch("reviews.spotify.detail", return_value=sample())
    def test_invalid_rating_and_csrf(self, detail):
        self.assertEqual(self.client.post(self.url, {"rating":"5"}).status_code, 403)
        csrf = self.token()
        response = self.client.post(self.url, {"rating": "6", "comment":"x", "csrfmiddlewaretoken":csrf})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].errors)
        self.assertFalse(Review.objects.exists())
        response = self.client.post(self.url, {"rating":"3", "comment":"x"*3001, "csrfmiddlewaretoken":csrf})
        self.assertTrue(response.context["form"].errors)
        self.assertFalse(Review.objects.exists())

    @patch("reviews.spotify.detail")
    def test_album_and_artist_rating(self, detail):
        for kind in ("album", "artist"):
            detail.return_value = sample(kind)
            url = reverse("reviews:detail", args=[kind, "abc123"])
            self.client.get(url)
            csrf = self.client.cookies["csrftoken"].value
            response = self.client.post(url, {"rating":"3", "comment":"Bom", "csrfmiddlewaretoken":csrf})
            self.assertRedirects(response, url, fetch_redirect_response=False)
        self.assertEqual(Review.objects.filter(user=self.user).count(), 2)

    def test_database_constraints(self):
        item = MusicItem.objects.create(kind="track", spotify_id="abc123", title="Teste")
        Review.objects.create(user=self.user, item=item, rating=5)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Review.objects.create(user=self.user, item=item, rating=3)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Review.objects.create(user=self.other, item=item, rating=6)

    @patch("reviews.spotify.detail")
    def test_invalid_item_kind(self, detail):
        res = self.client.get(reverse("reviews:detail", args=["playlist", "abc123"]))
        self.assertEqual(res.status_code, 404)
        detail.assert_not_called()

    @patch("reviews.spotify.search", side_effect=spotify.ReconnectSpotify)
    def test_search_error(self, search):
        response = self.client.get(reverse("reviews:index"), {"q":"Teste"})
        self.assertContains(response, "Reconecte sua conta")

    @patch("spotify_app.views.spotipy.Spotify")
    def test_rewind_without_deprecated_fields(self, spotify_client):
        spotify_client.return_value.current_user_top_tracks.return_value = {
            "items": [{
                "id": "abc123", "name": "Teste", "artists": [{"name": "Pessoa"}],
                "album": {"name": "Álbum", "images": []},
                "duration_ms": 180000,
            }]
        }
        response = self.client.get(reverse("rewind"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "rewind-data")
        self.assertContains(response, "Avaliar")
        spotify_client.return_value.audio_features.assert_not_called()
