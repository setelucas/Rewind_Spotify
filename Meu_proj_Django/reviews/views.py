"""Views HTTP do catálogo, ranking e avaliações persistidas.

O autor sempre vem da sessão Spotify. O catálogo é consultado externamente,
enquanto notas, comentários e médias são responsabilidade do banco local.
"""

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
MAX_SEARCH_QUERY_LENGTH = 200
MAX_SEARCH_OFFSET = 990
RANKING_LIMIT = 12
PERSONAL_HISTORY_LIMIT = 12
COMMUNITY_REVIEWS_LIMIT = 50


def current_user(request):
    """Retorne o SpotifyUser identificado pela sessão, ou None se ausente.

    Realiza somente uma consulta de banco. Não usa request.user, pois o
    cadastro local Django e a identidade Spotify são fluxos distintos.
    """
    return SpotifyUser.objects.filter(spotify_id=request.session.get("spotify_user_id")).first()


def not_logged_in(request):
    """Registre uma mensagem informativa e retorne um redirecionamento ao login."""
    messages.info(request, "Entre com sua conta Spotify para acessar as avaliações.")
    return redirect("login")


def _error(exc):
    """Traduza uma falha conhecida em mensagem de interface sem expor tokens."""
    status = getattr(exc, "http_status", None)
    if isinstance(exc, spotify.ReconnectSpotify) or status in (401, 403):
        return "O Spotify não autorizou a consulta. Reconecte sua conta e confirme o acesso no Developer Dashboard."
    if status == 429:
        return "O Spotify limitou as consultas temporariamente. Tente novamente mais tarde."
    return "Não foi possível consultar o catálogo agora. Tente novamente."


@require_http_methods(["GET"])
def index(request):
    """Renderize busca, ranking e histórico de avaliações (GET).

    Requer sessão Spotify. Aceita q (texto), type (track/album/artist) e
    offset (inteiro). Valores inválidos usam os fallbacks definidos aqui;
    falha no catálogo exibe mensagem e preserva as informações locais.
    Retorna HTML ou redirecionamento. A busca pode renovar o token via
    serviço Spotify, mas não grava MusicItem ou Review.
    """
    user = current_user(request)
    if not user:
        return not_logged_in(request)
    query = request.GET.get("q", "").strip()[:MAX_SEARCH_QUERY_LENGTH]
    kind = request.GET.get("type", "track")
    if kind not in MusicItem.Kind.values:
        kind = "track"
    try:
        offset = max(0, min(MAX_SEARCH_OFFSET, int(request.GET.get("offset", 0))))
    except ValueError:
        offset = 0

    results, has_next, error = [], False, ""
    if query:
        try:
            results, has_next = spotify.search(user, query, kind, offset)
        except API_ERRORS as exc:
            error = _error(exc)

    own_reviews = Review.objects.filter(user=user).select_related("item")[:PERSONAL_HISTORY_LIMIT]
    # O número de avaliações desempata médias iguais; título estabiliza a ordem
    # final sem substituir as estrelas reais por popularidade do Spotify.
    top_items = MusicItem.objects.annotate(
        average=Avg("reviews__rating"), count=Count("reviews")
    ).filter(count__gt=0).order_by("-average", "-count", "title")[:RANKING_LIMIT]
    return render(request, "reviews/index.html", {
        "query": query, "kind": kind, "kinds": MusicItem.Kind.choices,
        "results": results, "error": error, "has_next": has_next and offset < MAX_SEARCH_OFFSET,
        "offset": offset, "next_offset": offset + spotify.CATALOG_PAGE_SIZE,
        "prev_offset": max(0, offset - spotify.CATALOG_PAGE_SIZE),
        "own_reviews": own_reviews, "top_items": top_items, "spotify_user": user,
    })


@require_http_methods(["GET", "POST"])
def item_detail(request, kind, spotify_id):
    """Exiba um item e permita publicar ou editar a própria avaliação.

    GET recebe kind e spotify_id pela URL. POST exige CSRF, rating inteiro
    de 1 a 5, e comment opcional de até 3.000 caracteres. O usuário vem da
    sessão, não do corpo da requisição. Formulário válido grava MusicItem e
    Review em transação atômica e redireciona; inválido renderiza erros.
    Tipos/IDs inválidos retornam 404. Falha no Spotify usa o item local, se
    existente, ou redireciona com mensagem. Pode renovar credenciais.
    """
    user = current_user(request)
    if not user:
        return not_logged_in(request)
    if kind not in MusicItem.Kind.values or not re.fullmatch(r"[A-Za-z0-9]{1,64}", spotify_id):
        raise Http404

    saved_item = MusicItem.objects.filter(kind=kind, spotify_id=spotify_id).first()
    error = ""
    try:
        item = spotify.detail(user, kind, spotify_id)
        if item["id"] != spotify_id:
            # Um relinking do Spotify pode apontar para outra gravação;
            # não associamos a nota a uma identidade musical diferente.
            raise Http404
    except API_ERRORS as exc:
        if not saved_item:
            if getattr(exc, "http_status", None) == 404:
                raise Http404
            messages.error(request, _error(exc))
            return redirect("reviews:index")
        # A opinião do usuário pertence ao banco local; uma indisponibilidade
        # do catálogo não deve impedir consultar ou editar uma nota existente.
        item = {
            "id": spotify_id, "kind": kind, "title": saved_item.title,
            "spotify_url": f"https://open.spotify.com/{kind}/{spotify_id}",
            "uri": f"spotify:{kind}:{spotify_id}", "duration_ms": 0,
        }
        error = _error(exc)

    existing_review = Review.objects.filter(user=user, item=saved_item).first() if saved_item else None
    form = ReviewForm(request.POST if request.method == "POST" else None, instance=existing_review)
    if request.method == "POST" and form.is_valid():
        # Item e avaliação representam a mesma publicação: ambas as gravações
        # precisam ser concluídas juntas, ou ambas revertidas.
        with transaction.atomic():
            saved_item, _ = MusicItem.objects.update_or_create(
                kind=kind, spotify_id=spotify_id, defaults={"title": item["title"][:300]}
            )
            Review.objects.update_or_create(
                user=user, item=saved_item,
                defaults={"rating": form.cleaned_data["rating"], "comment": form.cleaned_data["comment"]},
            )
        messages.success(request, "Sua avaliação foi salva!")
        # POST-Redirect-GET evita reenviar uma avaliação ao recarregar a página.
        return redirect("reviews:detail", kind=kind, spotify_id=spotify_id)

    community_reviews = saved_item.reviews.select_related("user") if saved_item else Review.objects.none()
    summary = community_reviews.aggregate(average=Avg("rating"), count=Count("id"))
    return render(request, "reviews/detail.html", {
        "item": item, "kind_label": MusicItem.Kind(kind).label, "error": error,
        "form": form, "existing": existing_review,
        "reviews": community_reviews[:COMMUNITY_REVIEWS_LIMIT],
        "summary": summary, "spotify_user": user,
        "show_form": request.method == "POST" or existing_review is not None,
    })
