"""
URL configuration for Meu_proj_Django project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.http import HttpResponse
from django.core.cache import cache

def clear_all_cache(request):
    cache.clear()
    return HttpResponse("Cache limpo com sucesso!")

urlpatterns = [
    path('admin/', admin.site.urls),
    path('avaliacoes/', include('reviews.urls')),
    path('spotify/', include('spotify_app.urls')),
    path('', include('spotify_app.urls')),
    path('clear-all-cache/', clear_all_cache, name='clear_all_cache'),
]
