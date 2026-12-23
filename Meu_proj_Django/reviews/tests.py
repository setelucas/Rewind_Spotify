"""Testes de contrato do Rewind com dependências Spotify simuladas."""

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
    """Monte metadados normalizados fictícios para testes, sem chamar a API."""
    return {
        "id": item_id, "kind": kind, "title": title, "artist": "Artista de teste",
        "spotify_url": f"https://open.spotify.com/{kind}/{item_id}",
        "uri": f"spotify:{kind}:{item_id}", "duration_ms": 180000,
    }


class ReviewTests(TestCase):
    """Cubra regras de avaliação, busca, autenticação e páginas do Rewind.

    Usa banco efêmero do Django e unittest.mock para evitar chamadas reais.
    O Client exige CSRF onde aplicável.
    """
    def setUp(self):
        """Crie dois ouvintes fictícios e prepare sessão autenticada e URL de teste."""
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
        """Faça GET ao detalhe e retorne o cookie CSRF para os POSTs de teste."""
        self.client.get(self.url)
        return self.client.cookies["csrftoken"].value

    def test_logged_out_redirect(self):
        """Visitante sem sessão recebe redirecionamento para login."""
        self.assertRedirects(Client().get(reverse("reviews:index")), reverse("login"), fetch_redirect_response=False)

    @patch("reviews.spotify.search")
    def test_search_three_types(self, search):
        """O filtro track, album e artist chega ao serviço e produz resultados."""
        for kind in MusicItem.Kind.values:
            search.return_value = ([sample(kind)], False)
            response = self.client.get(reverse("reviews:index"), {"q": "Teste", "type": kind})
            self.assertContains(response, "Faixa de teste")
            search.assert_called_with(self.user, "Teste", kind, 0)

    @patch("reviews.spotify.detail", return_value=sample())
    def test_rating_create_edit_average(self, detail):
        """A edição altera somente a nota do autor e recalcula a média."""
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
        """Rejeita nota inválida, comentário acima do limite e POST sem CSRF."""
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
        """Álbuns e artistas têm identidade e avaliações independentes."""
        for kind in ("album", "artist"):
            detail.return_value = sample(kind)
            url = reverse("reviews:detail", args=[kind, "abc123"])
            self.client.get(url)
            csrf = self.client.cookies["csrftoken"].value
            response = self.client.post(url, {"rating":"3", "comment":"Bom", "csrfmiddlewaretoken":csrf})
            self.assertRedirects(response, url, fetch_redirect_response=False)
        self.assertEqual(Review.objects.filter(user=self.user).count(), 2)

    def test_database_constraints(self):
        """O banco rejeita duplicação do par autor/item e notas fora de 1–5."""
        item = MusicItem.objects.create(kind="track", spotify_id="abc123", title="Teste")
        Review.objects.create(user=self.user, item=item, rating=5)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Review.objects.create(user=self.user, item=item, rating=3)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Review.objects.create(user=self.other, item=item, rating=6)

    @patch("reviews.spotify.detail")
    def test_invalid_item_kind(self, detail):
        """Um tipo inválido retorna 404 antes de consultar o catálogo."""
        res = self.client.get(reverse("reviews:detail", args=["playlist", "abc123"]))
        self.assertEqual(res.status_code, 404)
        detail.assert_not_called()

    @patch("reviews.spotify.search", side_effect=spotify.ReconnectSpotify)
    def test_search_error(self, search):
        """Falha de reconexão é apresentada sem derrubar a página de busca."""
        response = self.client.get(reverse("reviews:index"), {"q":"Teste"})
        self.assertContains(response, "Reconecte sua conta")

    @patch("spotify_app.views.spotipy.Spotify")
    def test_rewind_without_deprecated_fields(self, spotify_client):
        """Rewind funciona mesmo sem popularidade ou audio_features."""
        spotify_client.return_value.current_user_top_tracks.return_value = {
            "items": [{
                "id": "abc123", "name": "Teste", "artists": [{"name": "Pessoa"}],
                "album": {"name": "Álbum", "images": []},
                "duration_ms": 180000,
            }]
        }
        response = self.client.get(reverse("rewind"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "A lista completa")
        self.assertContains(response, "Avaliar")
        spotify_client.return_value.audio_features.assert_not_called()

    @patch("spotify_app.views.SpotifyOAuth")
    def test_login_identity_and_oauth(self, oauth):
        """Página de login inclui a URL do provedor e o CSS da identidade visual."""
        oauth.return_value.get_authorize_url.return_value = "https://accounts.spotify.com/authorize"
        response = Client().get(reverse("login"))
        self.assertContains(response, "O que você")
        self.assertContains(response, "Conectar com Spotify")
        self.assertContains(response, "https://accounts.spotify.com/authorize")
        self.assertContains(response, "rewind_identity.css")

    @patch("spotify_app.views.spotipy.Spotify")
    def test_profile_shows_real_reviews_and_edit_forms(self, spotify_client):
        """Perfil usa registros locais e persiste bio/título via POST protegido."""
        spotify_client.return_value.current_user.return_value = {"display_name": "Ouvinte", "images": []}
        spotify_client.return_value.current_user_top_tracks.return_value = {
            "items": [{"id": "abc123", "name": "Teste", "artists": [{"name": "Pessoa"}],
                       "album": {"name": "Álbum", "images": []}}]
        }
        item = MusicItem.objects.create(kind="track", spotify_id="abc123", title="Minha faixa")
        Review.objects.create(user=self.user, item=item, rating=4, comment="Boa música.")
        response = self.client.get(reverse("profile"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Minha faixa")
        self.assertContains(response, "Boa música.")
        self.assertContains(response, "Editar bio")
        self.assertContains(response, "csrfmiddlewaretoken")
        self.assertEqual(response.context["reviews_count"], 1)
        self.assertEqual(response.context["reviews_average"], 4)
        csrf = self.client.cookies["csrftoken"].value
        bio = self.client.post(reverse("update_bio"), '{"bio":"Nova bio"}', content_type="application/json",
                               HTTP_X_CSRFTOKEN=csrf)
        self.assertEqual(bio.json()["bio"], "Nova bio")
        title = self.client.post(reverse("update_rewind_title"), '{"title":"Minha trilha"}',
                                 content_type="application/json", HTTP_X_CSRFTOKEN=csrf)
        self.assertEqual(title.json()["title"], "Minha trilha")
        response = self.client.get(reverse("profile"))
        self.assertContains(response, "Nova bio")
        self.assertContains(response, "Minha trilha")
