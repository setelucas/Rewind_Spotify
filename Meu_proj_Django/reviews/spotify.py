from datetime import timedelta
import spotipy
from spotipy.cache_handler import MemoryCacheHandler
from spotipy.oauth2 import SpotifyOAuth
from django.conf import settings
from django.utils import timezone
from .models import MusicItem


class ReconnectSpotify(Exception):
    pass


def client(user):
    if user.is_token_expired():
        if not user.refresh_token:
            raise ReconnectSpotify
        oauth = SpotifyOAuth(
            client_id=settings.SPOTIPY_CLIENT_ID,
            client_secret=settings.SPOTIPY_CLIENT_SECRET,
            redirect_uri=settings.SPOTIPY_REDIRECT_URI,
            cache_handler=MemoryCacheHandler(),
        )
        token = oauth.refresh_access_token(user.refresh_token)
        user.access_token = token["access_token"]
        user.refresh_token = token.get("refresh_token") or user.refresh_token
        user.token_expires_at = timezone.now() + timedelta(seconds=token["expires_in"])
        user.save(update_fields=["access_token", "refresh_token", "token_expires_at"])
    return spotipy.Spotify(auth=user.access_token, requests_timeout=8, retries=1)


def normalize(item, kind):
    images = item.get("images") or (item.get("album") or {}).get("images") or []
    owner = ", ".join(a["name"] for a in item.get("artists", []) if a.get("name"))
    if kind == MusicItem.Kind.ARTIST:
        owner = "Artista"
    return {
        "kind": kind, "id": item["id"], "title": item["name"],
        "artist": owner, "image": images[0]["url"] if images else "",
        "spotify_url": f"https://open.spotify.com/{kind}/{item['id']}",
        "uri": f"spotify:{kind}:{item['id']}",
        "duration_ms": item.get("duration_ms") or 0,
    }


def search(user, query, kind, offset=0):
    result = client(user).search(q=query, type=kind, limit=10, offset=offset)
    page = result.get(f"{kind}s") or {}
    items = [
        normalize(item, kind) for item in page.get("items", [])
        if item and item.get("id") and item.get("name")
    ]
    return items, bool(page.get("next"))


def detail(user, kind, spotify_id):
    api = client(user)
    getter = {"track": api.track, "album": api.album, "artist": api.artist}[kind]
    raw = getter(spotify_id)
    item = normalize(raw, kind)
    if kind == "album":
        album_tracks = raw.get("tracks") or {}
        item["tracks"] = [
            normalize(track, "track") for track in album_tracks.get("items", [])
            if track and track.get("id") and track.get("name")
        ]
        item["more_tracks"] = bool(album_tracks.get("next"))
        if item["tracks"] and not item["more_tracks"]:
            item["last_track"] = item["tracks"][-1]
    return item
