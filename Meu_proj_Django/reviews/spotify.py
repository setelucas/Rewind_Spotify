"""Integração do módulo de avaliações com a Web API do Spotify.

A camada traduz as respostas de três tipos de conteúdo para o mesmo contrato.
Ela não persiste metadados de busca, mas pode renovar credenciais no banco.
"""

from datetime import timedelta

import spotipy
from django.conf import settings
from django.utils import timezone
from spotipy.cache_handler import MemoryCacheHandler
from spotipy.oauth2 import SpotifyOAuth

from .models import MusicItem

CATALOG_PAGE_SIZE = 10
REQUEST_TIMEOUT_SECONDS = 8
REQUEST_RETRIES = 1


class ReconnectSpotify(Exception):
    """Indica que o usuário precisa reconectar a conta para renovar o acesso."""


def client(user):
    """Retorne um cliente Spotipy autenticado para um SpotifyUser persistido.

    Se o token expirou, usa refresh_token e atualiza access_token,
    refresh_token e token_expires_at no banco. Não retorna credenciais ao
    navegador. Levanta ReconnectSpotify se não houver refresh_token; erros
    de autenticação/rede do provedor são propagados para a view.
    """
    if user.is_token_expired():
        if not user.refresh_token:
            raise ReconnectSpotify
        oauth = SpotifyOAuth(
            client_id=settings.SPOTIPY_CLIENT_ID,
            client_secret=settings.SPOTIPY_CLIENT_SECRET,
            redirect_uri=settings.SPOTIPY_REDIRECT_URI,
            # Evita criar outro arquivo de cache OAuth com credenciais durante
            # o refresh; o registro SpotifyUser já é a fonte persistente.
            cache_handler=MemoryCacheHandler(),
        )
        token_info = oauth.refresh_access_token(user.refresh_token)
        user.access_token = token_info["access_token"]
        user.refresh_token = token_info.get("refresh_token") or user.refresh_token
        user.token_expires_at = timezone.now() + timedelta(seconds=token_info["expires_in"])
        user.save(update_fields=["access_token", "refresh_token", "token_expires_at"])
    return spotipy.Spotify(
        auth=user.access_token,
        requests_timeout=REQUEST_TIMEOUT_SECONDS,
        retries=REQUEST_RETRIES,
    )


def normalize(item, kind):
    """Converta uma resposta Spotify em um dicionário de metadados para a UI.

    item deve conter id e name; kind deve ser track, album ou artist. Retorna
    kind, id, title, artist, image, spotify_url, uri e duration_ms. Campos
    opcionais ausentes recebem os mesmos fallbacks da versão original.
    Não faz rede nem modifica item; campos obrigatórios ausentes podem gerar
    KeyError.
    """
    images = item.get("images") or (item.get("album") or {}).get("images") or []
    artist_names = ", ".join(artist["name"] for artist in item.get("artists", []) if artist.get("name"))
    if kind == MusicItem.Kind.ARTIST:
        artist_names = "Artista"
    return {
        "kind": kind,
        "id": item["id"],
        "title": item["name"],
        "artist": artist_names,
        "image": images[0]["url"] if images else "",
        "spotify_url": f"https://open.spotify.com/{kind}/{item['id']}",
        "uri": f"spotify:{kind}:{item['id']}",
        "duration_ms": item.get("duration_ms") or 0,
    }


def search(user, query, kind, offset=0):
    """Busque uma página de metadados no Spotify para o usuário informado.

    query é texto já validado pela view, kind é um tipo aceito e offset é
    o deslocamento não negativo. Retorna (lista_normalizada, tem_proxima).
    Pode renovar o token por meio de client(); propaga falhas do provedor.
    Nenhum MusicItem é criado no banco só por pesquisar.
    """
    catalog_response = client(user).search(
        q=query, type=kind, limit=CATALOG_PAGE_SIZE, offset=offset
    )
    result_page = catalog_response.get(f"{kind}s") or {}
    items = [
        normalize(item, kind) for item in result_page.get("items", [])
        if item and item.get("id") and item.get("name")
    ]
    return items, bool(result_page.get("next"))


def detail(user, kind, spotify_id):
    """Obtenha detalhes normalizados de uma faixa, álbum ou artista.

    kind deve ser track, album ou artist, e spotify_id identifica o item no
    catálogo. Álbuns também incluem tracks, more_tracks e, se a lista veio
    completa, last_track. Pode renovar o token e propaga erros da API.
    Não grava uma avaliação nem baixa áudio.
    """
    spotify_client = client(user)
    get_catalog_item = {
        "track": spotify_client.track,
        "album": spotify_client.album,
        "artist": spotify_client.artist,
    }[kind]
    raw_item = get_catalog_item(spotify_id)
    item = normalize(raw_item, kind)
    if kind == "album":
        album_tracks = raw_item.get("tracks") or {}
        item["tracks"] = [
            normalize(track, "track") for track in album_tracks.get("items", [])
            if track and track.get("id") and track.get("name")
        ]
        item["more_tracks"] = bool(album_tracks.get("next"))
        # A última faixa desta página não é necessariamente a última do álbum;
        # só oferecemos o convite automático quando identificamos o fim com segurança.
        if item["tracks"] and not item["more_tracks"]:
            item["last_track"] = item["tracks"][-1]
    return item
