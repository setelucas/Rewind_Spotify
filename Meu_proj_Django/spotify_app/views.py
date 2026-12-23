"""Views do login Spotify, retrospectiva, perfil e rotas legadas.

As páginas principais usam identidade guardada na sessão do Django. O
tratamento de OAuth e APIs deste app é anterior ao serviço de reviews;
algumas rotas de cadastro e curadoria ainda são experimentais.
"""

from django.http import HttpResponse, JsonResponse
from django.shortcuts import redirect, render, get_object_or_404
from django.contrib import messages
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
import json
import spotipy
from spotipy.oauth2 import SpotifyOAuth
from django.conf import settings
import urllib.parse
from .models import SpotifyUser, CustomRewindItem
from django.utils import timezone
import datetime
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login

REWIND_TRACK_LIMIT = 50
PROFILE_TRACK_LIMIT = 5
REWIND_TIME_RANGE = "medium_term"
MAX_BIO_LENGTH = 500
MAX_REWIND_TITLE_LENGTH = 100
MAX_CUSTOM_REWIND_ITEMS = 4
LEGACY_TRACK_SEARCH_LIMIT = 5

def test_view(request):
    """Retorne texto HTTP simples para diagnóstico do roteamento; não grava dados."""
    return HttpResponse("URLs funcionando! Teste OK.")

def home(request):
    """Redirecione a entrada do site à página de autenticação Spotify."""
    return redirect('login')

def spotify_login(request):
    """Renderize o login com a URL de autorização do Spotify.

    Usa as credenciais configuradas no servidor e pede acesso às informações
    do perfil e top tracks. Não recebe senha do usuário; o consentimento
    ocorre no provedor. A resposta é HTML com auth_url.
    """
    oauth_client = SpotifyOAuth(
        client_id=settings.SPOTIPY_CLIENT_ID,
        client_secret=settings.SPOTIPY_CLIENT_SECRET,
        redirect_uri=settings.SPOTIPY_REDIRECT_URI,
        scope="user-top-read user-read-private user-read-email"
    )
    
    auth_url = oauth_client.get_authorize_url()
    
    return render(request, 'Spotify/login.html', {'auth_url': auth_url})

def callback(request):
    """Conclua o OAuth Authorization Code retornado pelo Spotify.

    Espera code ou error na query. Troca code por tokens, consulta o perfil,
    cria/atualiza SpotifyUser e guarda spotify_user_id na sessão. Retorna
    redirecionamento ao perfil ou login com mensagem. O fluxo legado ainda
    não valida state explicitamente e armazena tokens no banco local.
    """
    code = request.GET.get('code')
    error = request.GET.get('error')
    
    if error:
        messages.error(request, f"Erro na autenticação: {error}")
        return redirect('login')
    
    if not code:
        messages.error(request, "Código de autorização não encontrado")
        return redirect('login')
    
    try:
        oauth_client = SpotifyOAuth(
            client_id=settings.SPOTIPY_CLIENT_ID,
            client_secret=settings.SPOTIPY_CLIENT_SECRET,
            redirect_uri=settings.SPOTIPY_REDIRECT_URI,
            scope="user-top-read user-read-private user-read-email"
        )
        
        token_info = oauth_client.get_access_token(code)
        
        if token_info:
            spotify_client = spotipy.Spotify(auth=token_info['access_token'])
            user_info = spotify_client.current_user()
            
            spotify_user, created = SpotifyUser.objects.update_or_create(
                spotify_id=user_info['id'],
                defaults={
                    'display_name': user_info.get('display_name', ''),
                    'email': user_info.get('email', ''),
                    'profile_image': user_info['images'][0]['url'] if user_info.get('images') else None,
                    'access_token': token_info['access_token'],
                    'refresh_token': token_info.get('refresh_token'),
                    'token_expires_at': timezone.now() + datetime.timedelta(seconds=token_info['expires_in'])
                }
            )
            
            # Autorizar as rotas locais pelo ID da sessão evita aceitar identidade enviada pelo navegador.
            request.session['spotify_user_id'] = spotify_user.spotify_id
            
            if created:
                messages.success(request, f"Bem-vindo, {spotify_user.display_name}! Conta criada com sucesso!")
            else:
                messages.success(request, f"Bem-vindo de volta, {spotify_user.display_name}!")
                
            return redirect('profile')
        else:
            messages.error(request, "Erro ao obter token de acesso")
            return redirect('login')
            
    except Exception as e:
        messages.error(request, f"Erro na autenticação: {str(e)}")
        return redirect('login')

def rewind(request):
    """Renderize até 50 faixas em destaque no período medium_term do Spotify.

    Requer spotify_user_id na sessão e token não expirado. Preserva a ordem
    retornada pela API; não calcula contagem de reprodução. Normaliza título,
    artista, álbum, capa, duração e link; renderiza Spotify/rewind.html.
    Falha de sessão/API redireciona ao login com mensagem. Não grava ranking.
    """
    spotify_user_id = request.session.get('spotify_user_id')
    
    if not spotify_user_id:
        messages.error(request, "Você precisa fazer login primeiro")
        return redirect('login')
    
    try:
        spotify_user = SpotifyUser.objects.get(spotify_id=spotify_user_id)
        
        if spotify_user.is_token_expired():
            messages.error(request, "Sua sessão expirou. Faça login novamente.")
            return redirect('login')
        
        spotify_client = spotipy.Spotify(auth=spotify_user.access_token)
        
        # medium_term é a janela de afinidade usada pelo Spotify, não uma contagem de plays.
        top_tracks = spotify_client.current_user_top_tracks(
            limit=REWIND_TRACK_LIMIT,
            time_range=REWIND_TIME_RANGE
        )
        
        # Os campos audio_features/popularity podem não estar disponíveis no
        # modo Personal. O Rewind só precisa dos metadados básicos do Top Tracks.
        tracks_data = []
        for track in top_tracks.get('items', []):
            if not track or not track.get('id'):
                continue
            album = track.get('album') or {}
            images = album.get('images') or []
            artists = [artist['name'] for artist in track.get('artists', []) if artist.get('name')]
            seconds = (track.get('duration_ms') or 0) // 1000
            tracks_data.append({
                'id': track['id'],
                'name': track.get('name', ''),
                'artists': artists,
                'artist_names': ', '.join(artists),
                'album': album.get('name', ''),
                'image': images[0]['url'] if images else None,
                'external_url': f"https://open.spotify.com/track/{track['id']}",
                'duration_ms': track.get('duration_ms') or 0,
                'duration': f'{seconds // 60}:{seconds % 60:02d}',
            })

        context = {
            'top_tracks': tracks_data,
            'total_tracks': len(tracks_data),
            'spotify_user': spotify_user,
            'time_period': 'últimos 6 meses'
        }
        
        return render(request, 'Spotify/rewind.html', context)
        
    except SpotifyUser.DoesNotExist:
        messages.error(request, "Usuário não encontrado. Faça login novamente.")
        return redirect('login')
    except Exception as e:
        messages.error(request, f"Erro ao buscar dados do Spotify: {str(e)}")
        return redirect('login')

def profile(request):
    """Renderize o perfil Spotify e o diário local do usuário.

    Exige sessão e token ativo; consulta perfil e cinco top tracks na API.
    Consulta avaliações recentes, média pessoal e curadoria local; retorna
    HTML de Spotify/profile.html ou redireciona ao login em caso de erro.
    """
    spotify_user_id = request.session.get('spotify_user_id')
    
    if not spotify_user_id:
        messages.error(request, "Você precisa fazer login primeiro")
        return redirect('login')
    
    try:
        spotify_user = SpotifyUser.objects.get(spotify_id=spotify_user_id)
        
        if spotify_user.is_token_expired():
            messages.error(request, "Sua sessão expirou. Faça login novamente.")
            return redirect('login')
        
        spotify_client = spotipy.Spotify(auth=spotify_user.access_token)
        
        user_info = spotify_client.current_user()
        top_tracks = spotify_client.current_user_top_tracks(limit=PROFILE_TRACK_LIMIT, time_range=REWIND_TIME_RANGE)
        
        from django.db.models import Avg, Count
        recent_reviews = spotify_user.reviews.select_related('item')
        rating_summary = recent_reviews.aggregate(count=Count('id'), average=Avg('rating'))

        custom_rewind_items = spotify_user.custom_rewind_items.all()[:MAX_CUSTOM_REWIND_ITEMS]
        
        context = {
            'user_info': user_info,
            'top_tracks': top_tracks['items'],
            'spotify_user': spotify_user,
            'custom_rewind_items': custom_rewind_items,
            'recent_reviews': recent_reviews[:4],
            'reviews_count': rating_summary['count'],
            'reviews_average': rating_summary['average'],
            'message': f'Bem-vindo, {user_info.get("display_name", "Usuário")}!'
        }
        
        return render(request, 'Spotify/profile.html', context)
        
    except SpotifyUser.DoesNotExist:
        messages.error(request, "Usuário não encontrado. Faça login novamente.")
        return redirect('login')
    except Exception as e:
        messages.error(request, f"Erro ao buscar dados: {str(e)}")
        return redirect('login')

def profile_test(request):
    """Renderize o perfil com contexto fictício legado. Não está no URLconf atual."""
    context = {
        'user_info': {
            'display_name': 'Usuário Teste',
            'images': [{'url': 'https://via.placeholder.com/80x80/1db954/ffffff?text=U'}]
        },
        'user_bio': 'Apaixonado por música, sempre descobrindo novos sons.',
        'custom_rewind_title': 'Meu Rewind Musical'
    }
    return render(request, 'Spotify/profile.html', context)

def logout(request):
    """Remova a identidade Spotify da sessão e redirecione ao login.

    Não revoga tokens no provedor nem apaga usuário, avaliações ou banco;
    não encerra automaticamente o fluxo separado de autenticação local.
    """
    if 'spotify_user_id' in request.session:
        del request.session['spotify_user_id']
    messages.success(request, "Logout realizado com sucesso!")
    return redirect('login')

def login_alt(request):
    """Tente renderizar o login local legado; seu template ainda não está presente."""
    return render(request, 'Spotify/auth/login_alt.html')

def register_user(request):
    """Renderize ou processe o cadastro local legado do Django.

    GET apresenta o formulário; POST valida campos, confirmação de senha,
    comprimento mínimo, aceite e duplicidade. Pode criar um Django User e
    iniciar sua sessão. Ainda não vincula esse User ao SpotifyUser; as telas
    seguintes do fluxo local estão incompletas.
    """
    if request.method == 'POST':
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        username = request.POST.get('username')
        email = request.POST.get('email')
        password1 = request.POST.get('password1')
        password2 = request.POST.get('password2')
        terms = request.POST.get('terms')
        newsletter = request.POST.get('newsletter')
        
        if not all([first_name, last_name, username, email, password1, password2]):
            messages.error(request, "Todos os campos obrigatórios devem ser preenchidos")
            return render(request, 'Spotify/auth/register.html')
        
        if password1 != password2:
            messages.error(request, "As senhas não coincidem")
            return render(request, 'Spotify/auth/register.html')
        
        if len(password1) < 6:
            messages.error(request, "A senha deve ter pelo menos 6 caracteres")
            return render(request, 'Spotify/auth/register.html')
        
        if not terms:
            messages.error(request, "Você deve aceitar os termos de uso")
            return render(request, 'Spotify/auth/register.html')
        
        if User.objects.filter(username=username).exists():
            messages.error(request, "Nome de usuário já existe")
            return render(request, 'Spotify/auth/register.html')
        
        if User.objects.filter(email=email).exists():
            messages.error(request, "Email já cadastrado")
            return render(request, 'Spotify/auth/register.html')
        
        try:
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password1,
                first_name=first_name,
                last_name=last_name
            )
            
            user = authenticate(username=username, password=password1)
            if user:
                login(request, user)
                messages.success(request, f"Conta criada com sucesso! Bem-vindo, {first_name}!")
                return redirect('dashboard')
            else:
                messages.success(request, "Conta criada com sucesso! Faça login para continuar.")
                return redirect('login_alt')
                
        except Exception as e:
            messages.error(request, f"Erro ao criar conta: {str(e)}")
            return render(request, 'Spotify/auth/register.html')
    
    return render(request, 'Spotify/auth/register.html')

def dashboard(request):
    """Procure o SpotifyUser da sessão e tente renderizar dashboard legado.

    Redireciona ao login se não houver sessão/usuário; template ainda ausente.
    """
    spotify_user_id = request.session.get('spotify_user_id')
    
    if not spotify_user_id:
        messages.error(request, "Você precisa fazer login primeiro")
        return redirect('login')
    
    try:
        spotify_user = SpotifyUser.objects.get(spotify_id=spotify_user_id)
        context = {
            'spotify_user': spotify_user,
        }
        return render(request, 'Spotify/user/dashboard.html', context)
    except SpotifyUser.DoesNotExist:
        messages.error(request, "Usuário não encontrado")
        return redirect('login')

def user_settings(request):
    """Procure o SpotifyUser da sessão e tente renderizar configurações legadas.

    Redireciona ao login se a identidade não for encontrada; template ausente.
    """
    spotify_user_id = request.session.get('spotify_user_id')
    
    if not spotify_user_id:
        messages.error(request, "Você precisa fazer login primeiro")
        return redirect('login')
    
    try:
        spotify_user = SpotifyUser.objects.get(spotify_id=spotify_user_id)
        context = {
            'spotify_user': spotify_user,
        }
        return render(request, 'Spotify/user/settings.html', context)
    except SpotifyUser.DoesNotExist:
        messages.error(request, "Usuário não encontrado")
        return redirect('login')

@require_http_methods(["POST"])
def update_bio(request):
    """Atualize a bio do SpotifyUser identificado pela sessão (POST JSON).

    Aceita bio opcional, remove espaços externos e rejeita mais de 500
    caracteres. Requer CSRF; retorna JsonResponse com success e bio, ou error.
    Persiste no banco sem modificar avaliações ou dados no Spotify.
    """
    spotify_user_id = request.session.get('spotify_user_id')
    
    if not spotify_user_id:
        return JsonResponse({'success': False, 'error': 'Usuário não logado'})
    
    try:
        spotify_user = SpotifyUser.objects.get(spotify_id=spotify_user_id)
        payload = json.loads(request.body)
        new_bio = payload.get('bio', '').strip()
        
        if len(new_bio) > MAX_BIO_LENGTH:
            return JsonResponse({'success': False, 'error': 'Bio muito longa (máximo 500 caracteres)'})
        
        spotify_user.bio = new_bio
        spotify_user.save()
        
        return JsonResponse({'success': True, 'bio': new_bio})
        
    except SpotifyUser.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Usuário não encontrado'})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})

@require_http_methods(["POST"])
def update_rewind_items(request):
    """Substitua a curadoria personalizada do usuário atual (POST JSON).

    Aceita title e items com até quatro posições. Persiste campos conhecidos
    quando título e artista existem; apaga todos os itens antigos antes de
    criar os novos. A implementação legada não é atômica e uma falha pode
    deixar alterações parciais. Retorna JSON success ou error; requer CSRF.
    """
    spotify_user_id = request.session.get('spotify_user_id')
    
    if not spotify_user_id:
        return JsonResponse({'success': False, 'error': 'Usuário não logado'})
    
    try:
        spotify_user = SpotifyUser.objects.get(spotify_id=spotify_user_id)
        payload = json.loads(request.body)
        items = payload.get('items', [])
        rewind_title = payload.get('title', '').strip()
        
        if rewind_title and len(rewind_title) <= MAX_REWIND_TITLE_LENGTH:
            spotify_user.custom_rewind_title = rewind_title
            spotify_user.save()
        
        # A lista recebida substitui a seleção anterior, não acrescenta duplicatas.
        # Este endpoint legado ainda precisa de transaction.atomic em evolução futura.
        spotify_user.custom_rewind_items.all().delete()
        
        for position_index, item in enumerate(items[:MAX_CUSTOM_REWIND_ITEMS], 1):
            title = item.get('title', '').strip()
            artist = item.get('artist', '').strip()
            album = item.get('album', '').strip()
            duration = item.get('duration', '').strip()
            popularity = item.get('popularity', '')
            description = item.get('description', '').strip()
            image = item.get('image', '').strip()
            spotify_url = item.get('spotify_url', '').strip()
            
            if title and artist:
                CustomRewindItem.objects.create(
                    user=spotify_user,
                    title=title[:200],
                    artist=artist[:200],
                    album=album[:200] if album else None,
                    duration=duration[:10] if duration else None,
                    popularity=int(popularity) if popularity and popularity.isdigit() else None,
                    description=description[:300],
                    image=image[:500] if image else None,
                    spotify_url=spotify_url[:500] if spotify_url else None,
                    position=position_index
                )
        
        return JsonResponse({'success': True})
        
    except SpotifyUser.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Usuário não encontrado'})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})

@require_http_methods(["POST"])
def update_rewind_title(request):
    """Altere o título de Rewind da identidade Spotify atual (POST JSON).

    Aceita title, remove espaços externos e limita a 100 caracteres. Salva
    no banco e retorna success/title ou error; requer sessão e CSRF.
    """
    spotify_user_id = request.session.get('spotify_user_id')
    
    if not spotify_user_id:
        return JsonResponse({'success': False, 'error': 'Usuário não logado'})
    
    try:
        spotify_user = SpotifyUser.objects.get(spotify_id=spotify_user_id)
        payload = json.loads(request.body)
        new_title = payload.get('title', '').strip()
        
        if len(new_title) > MAX_REWIND_TITLE_LENGTH:
            return JsonResponse({'success': False, 'error': 'Título muito longo (máximo 100 caracteres)'})
        
        spotify_user.custom_rewind_title = new_title
        spotify_user.save()
        
        return JsonResponse({'success': True, 'title': new_title})
        
    except SpotifyUser.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Usuário não encontrado'})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})

@require_http_methods(["GET"])
def search_tracks(request):
    """Busque somente faixas no catálogo, pela rota JSON legada (GET).

    Espera q não vazio, sessão Spotify e token não expirado. Retorna até
    cinco resultados normalizados em tracks e success, ou JSON error.
    Não cria MusicItem/Review; a busca de reviews usa outro serviço.
    """
    spotify_user_id = request.session.get('spotify_user_id')
    
    if not spotify_user_id:
        return JsonResponse({'success': False, 'error': 'Usuário não logado'})
    
    query = request.GET.get('q', '').strip()
    if not query:
        return JsonResponse({'success': False, 'error': 'Consulta vazia'})
    
    try:
        spotify_user = SpotifyUser.objects.get(spotify_id=spotify_user_id)
        
        if spotify_user.is_token_expired():
            return JsonResponse({'success': False, 'error': 'Sessão expirada'})
        
        spotify_client = spotipy.Spotify(auth=spotify_user.access_token)
        
        results = spotify_client.search(q=query, type='track', limit=LEGACY_TRACK_SEARCH_LIMIT)
        
        tracks = []
        for item in results['tracks']['items']:
            duration_ms = item['duration_ms']
            minutes = duration_ms // 60000
            seconds = (duration_ms % 60000) // 1000
            duration = f"{minutes}:{seconds:02d}"
            
            track_info = {
                'id': item['id'],
                'name': item['name'],
                'artist': ', '.join([artist['name'] for artist in item['artists']]),
                'album': item['album']['name'],
                'duration': duration,
                'popularity': item.get('popularity'),
                'image': item['album']['images'][0]['url'] if item['album']['images'] else None,
                'preview_url': item.get('preview_url'),
                'external_url': item['external_urls']['spotify']
            }
            tracks.append(track_info)
        
        return JsonResponse({'success': True, 'tracks': tracks})
        
    except SpotifyUser.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Usuário não encontrado'})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})
