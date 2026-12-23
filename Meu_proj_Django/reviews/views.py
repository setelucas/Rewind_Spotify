import re
from django.contrib import messages
from django.db import transaction
from django.db.models import Avg, Count
from django.http import Http404
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods
from requests.exceptions import RequestException
from spotipy.exceptions import SpotifyException, SpotifyOauthError

from spotify_app.models import SpotifyUser
from . import spotify
from .forms import ReviewForm
from .models import MusicItem, Review


API_ERRORS = (SpotifyException, SpotifyOauthError, RequestException, spotify.ReconnectSpotify)


def current_user(request):
    return SpotifyUser.objects.filter(spotify_id=request.session.get("spotify_user_id")).first()


def not_logged_in(request):
    messages.info(request, "Entre com sua conta Spotify para acessar as avaliações.")
    return redirect("login")


def _error(exc):
    status = getattr(exc, "http_status", None)
    if isinstance(exc, spotify.ReconnectSpotify) or status in (401, 403):
        return "O Spotify não autorizou a consulta. Reconecte sua conta e confirme o acesso no Developer Dashboard."
    if status == 429:
        return "O Spotify limitou as consultas temporariamente. Tente novamente mais tarde."
    return "Não foi possível consultar o catálogo agora. Tente novamente."


@require_http_methods(["GET"])
def index(request):
    user = current_user(request)
    if not user:
        return not_logged_in(request)
    query = request.GET.get("q", "").strip()[:200]
    kind = request.GET.get("type", "track")
    if kind not in MusicItem.Kind.values:
        kind = "track"
    try:
        offset = max(0, min(990, int(request.GET.get("offset", 0))))
    except ValueError:
        offset = 0
    results, has_next, error = [], False, ""
    if query:
        try:
            results, has_next = spotify.search(user, query, kind, offset)
        except API_ERRORS as exc:
            error = _error(exc)
    own_reviews = Review.objects.filter(user=user).select_related("item")[:12]
    top_items = MusicItem.objects.annotate(
        average=Avg("reviews__rating"), count=Count("reviews")
    ).filter(count__gt=0).order_by("-average", "-count", "title")[:12]
    return render(request, "reviews/index.html", {
        "query": query, "kind": kind, "kinds": MusicItem.Kind.choices,
        "results": results, "error": error, "has_next": has_next and offset < 990,
        "offset": offset, "next_offset": offset + 10, "prev_offset": max(0, offset - 10),
        "own_reviews": own_reviews, "top_items": top_items, "spotify_user": user,
    })


@require_http_methods(["GET", "POST"])
def item_detail(request, kind, spotify_id):
    user = current_user(request)
    if not user:
        return not_logged_in(request)
    if kind not in MusicItem.Kind.values or not re.fullmatch(r"[A-Za-z0-9]{1,64}", spotify_id):
        raise Http404
    saved = MusicItem.objects.filter(kind=kind, spotify_id=spotify_id).first()
    error = ""
    try:
        item = spotify.detail(user, kind, spotify_id)
        if item["id"] != spotify_id:  # do not attach a review to a relinked/different item
            raise Http404
    except API_ERRORS as exc:
        if not saved:
            if getattr(exc, "http_status", None) == 404:
                raise Http404
            messages.error(request, _error(exc))
            return redirect("reviews:index")
        item = {
            "id": spotify_id, "kind": kind, "title": saved.title,
            "spotify_url": f"https://open.spotify.com/{kind}/{spotify_id}",
            "uri": f"spotify:{kind}:{spotify_id}", "duration_ms": 0,
        }
        error = _error(exc)
    existing = Review.objects.filter(user=user, item=saved).first() if saved else None
    form = ReviewForm(request.POST if request.method == "POST" else None, instance=existing)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            saved, _ = MusicItem.objects.update_or_create(
                kind=kind, spotify_id=spotify_id, defaults={"title": item["title"][:300]}
            )
            Review.objects.update_or_create(
                user=user, item=saved,
                defaults={"rating": form.cleaned_data["rating"], "comment": form.cleaned_data["comment"]},
            )
        messages.success(request, "Sua avaliação foi salva!")
        return redirect("reviews:detail", kind=kind, spotify_id=spotify_id)
    reviews = saved.reviews.select_related("user") if saved else Review.objects.none()
    summary = reviews.aggregate(average=Avg("rating"), count=Count("id"))
    return render(request, "reviews/detail.html", {
        "item": item, "kind_label": MusicItem.Kind(kind).label, "error": error,
        "form": form, "existing": existing, "reviews": reviews[:50],
        "summary": summary, "spotify_user": user,
        "show_form": request.method == "POST" or existing is not None,
    })
