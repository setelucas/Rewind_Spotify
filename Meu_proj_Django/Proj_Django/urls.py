"""Roteamento global de Django Admin, integração Spotify e avaliações."""
from django.contrib import admin
from django.urls import path, include
from django.http import HttpResponse
from django.core.cache import cache

def clear_all_cache(request):
    """Limpe o cache Django configurado e retorne texto de confirmação.

    Afeta o cache do processo, não o banco nem o cache do navegador. Esta
    rota de diagnóstico legada não exige autorização; deve ser protegida ou
    removida antes de deployment público.
    """
    cache.clear()
    return HttpResponse("Cache limpo com sucesso!")

urlpatterns = [
    path('admin/', admin.site.urls),
    path('avaliacoes/', include('reviews.urls')),
    path('spotify/', include('spotify_app.urls')),
    path('', include('spotify_app.urls')),
    path('clear-all-cache/', clear_all_cache, name='clear_all_cache'),
]
