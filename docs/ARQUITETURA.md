# Rewind: documentação técnica e estudo do código

**Projeto:** Rewind Spotify · Aplicação web Django  
**Autor do projeto:** Lucas Sete (@setelucas)  
**Escopo documentado:** versão de avaliações integrada no PR #1, mais redesign V2 e atualização visual das avaliações V3 entregues à cópia de testes.

> Esta documentação descreve o código da versão de testes conhecida, não promete que V2/V3 já estejam na branch principal. O PR #1 foi integrado à main no commit de merge `1922a73` (funcionalidade `a4bb4bb`). As mudanças visuais posteriores ainda precisam passar pelo seu fluxo de publicação. As imagens, músicas e usuários de testes são fictícios.

## 1. Visão geral

Rewind é um diário musical e uma plataforma de avaliações pessoais. O projeto começou como uma retrospectiva musical: após autorizar a conta Spotify, o usuário consulta suas faixas mais relevantes de um determinado período. A evolução incluiu um catálogo pesquisável e avaliações de músicas, álbuns e artistas, com nota de uma a cinco estrelas e comentário opcional. A interface usa uma identidade visual própria inspirada em capas de discos, vinil e design editorial.

O sistema tem três responsabilidades principais:

1. **Integração Spotify:** autenticar a conta, consultar perfil e conteúdo musical através da API; não hospedar nem baixar arquivos de áudio.
2. **Rewind:** organizar as faixas retornadas pelo Spotify, apresentá-las na ordem original do ranking, permitir acessar a crítica de cada faixa e mostrar o perfil pessoal.
3. **Avaliações:** receber opiniões, validar as notas, salvar no banco, calcular médias e exibir o ranking da comunidade e o histórico do usuário.

É um projeto de portfólio e uso pessoal. Não é uma reprodução independente do Spotify, não mede minutos ou número exato de músicas ouvidas, não usa IA para avaliar músicas e não possui atualmente um sistema completo de críticos profissionais. A nota média resulta das avaliações escritas no próprio Rewind.

### 1.1 O que já funciona e o que ainda é uma base para evolução

| Funcionalidade | Situação e alcance |
|---|---|
| Login com Spotify | Fluxo OAuth 2.0; identidade por sessão e perfil persistido |
| Rewind | Top Tracks de aproximadamente seis meses, até 50 resultados; posições, capas e duração |
| Perfil | Perfil obtido do Spotify, bio e título editáveis, top 5 e diário de avaliações |
| Busca | Catálogo Spotify, filtros faixa/álbum/artista e paginação |
| Página de conteúdo | Dados do Spotify, média, nota individual e comentários |
| Avaliar/editar | Formulário, nota inteira de 1 a 5, comentário opcional, uma avaliação por usuário e item |
| Ouvir antes de avaliar | Embed oficial; convite ao final quando os eventos permitem identificar a faixa esperada; botão manual sempre disponível |
| Seleção personalizada | Modelo, endpoint de atualização e exibição de itens existentes; editor completo não está exposto na interface V2/V3 |
| Conta local | Cadastro implementado parcialmente; não há ligação com a identidade Spotify nem fluxo alternativo completo |
| Segurança de produção | Projeto local: tokens sem criptografia adicional, OAuth e endpoints legados precisam de revisão |
| Testes | 11 testes automatizados na V2/V3, usando mocks; não substituem a validação real do Spotify |

## 2. Arquitetura: como os componentes conversam

A aplicação é um **monólito modular**. Monólito significa que o back-end roda como uma aplicação Django; modular significa que responsabilidades diferentes estão separadas em apps internos. Não há microserviços nem uma API interna separada que o front-end precise consumir para cada página. O Django renderiza o HTML no servidor; JavaScript acrescenta interações onde necessário.

O padrão usado pelo Django é conhecido como **MTV (Model, Template, View)**:

- **Model:** representa os dados e as regras de armazenamento.
- **Template:** representa o HTML dinâmico recebido pelo navegador.
- **View:** recebe a requisição, valida a sessão e os parâmetros, coordena API/banco e escolhe a resposta.
- **URLconf:** liga o caminho HTTP à view correta. Embora não faça parte da sigla, é o ponto de entrada de cada ação.

```mermaid
flowchart LR
    U[Navegador] -->|HTTP GET ou POST| R[URLconf Django]
    R --> A[spotify_app: login, perfil e Rewind]
    R --> V[reviews: busca, detalhe e avaliação]
    A --> O[Spotipy e OAuth]
    V --> S[reviews/spotify.py]
    S --> O
    O --> P[Spotify Web API]
    A --> M[Django ORM]
    V --> M
    M --> DB[(SQLite ou PostgreSQL)]
    A --> T[Templates HTML]
    V --> T
    T --> U
    U -->|iframe de reprodução| E[Spotify Embed]
```

**A regra importante:** tudo que precisa de um segredo, validação de identidade ou persistência acontece no servidor. O navegador envia consultas e formulários. O navegador não precisa conhecer o `SPOTIFY_CLIENT_SECRET` nem receber o token de acesso do usuário para renderizar o player incorporado.

### 2.1 Tecnologias e decisões

| Tecnologia | Onde entra | Por que foi escolhida |
|---|---|---|
| Python | Views, modelos, serviços, testes | Linguagem do back-end, legível e adequada ao Django |
| Django 5.2 | Rotas, ORM, formulários, segurança, sessão, templates | Reduz infraestrutura manual; oferece camadas integradas |
| Spotipy | Autenticação e Spotify Web API | Cliente Python que abstrai as chamadas HTTP do Spotify |
| django-environ | `settings.py` | Separa a configuração do código e lê variáveis de ambiente |
| SQLite | Banco local padrão | Arquivo simples, sem servidor separado; adequado ao uso pessoal |
| PostgreSQL | Alternativa de banco configurável | Possibilidade de migrar para ambiente com acesso concorrente; exige driver e servidor |
| HTML + Django Template Language | Telas renderizadas | Exibe informações sem exigir SPA ou framework JavaScript |
| CSS | Identidade Rewind e avaliações | Grid, Flexbox, media queries, variáveis de tema e contraste |
| JavaScript | `profile_edit.js`, `player.js` | Edição sem recarregar a página e interação com player/estrelas |
| Bootstrap / Font Awesome | Referenciados em `Spotify/base.html` | Componentes e ícones legados; a identidade principal usa CSS local |
| Spotify Embed / iFrame API | Página de avaliação | Reprodução controlada por um serviço oficial, sem armazenar música |
| Git e GitHub | Versionamento | Branches, commits e Pull Requests para evoluções isoladas |

As versões são definidas em `requirements.txt`: `Django>=5.2,<5.3`, `spotipy>=2.24` e `django-environ>=0.11`. O driver `psycopg2-binary` é comentado e opcional.

### 2.2 O que é cliente e o que é servidor?

| Exemplo | Cliente (navegador) | Servidor (Django) |
|---|---|---|
| Login | Exibe o botão e segue o link de autorização | Gera URL, recebe código e troca por tokens |
| Rewind | Renderiza lista e links | Consulta as faixas, transforma campos e renderiza template |
| Busca | Envia texto, tipo e paginação por GET | Valida parâmetros e consulta catálogo |
| Dar nota | Seleciona estrelas, envia POST com CSRF | Valida valores e identifica usuário pela sessão |
| Ranking | Exibe o número médio | Consulta e calcula a média com o ORM/banco |
| Perfil | Abre modal e envia JSON | Verifica sessão e grava bio/título |
| Player | Carrega iFrame, recebe eventos do player | Prepara URI e duração esperada; não transmite áudio |

## 3. Estrutura de pastas

A nomenclatura original `Meu_proj_Django` e `Proj_Django` foi mantida. O primeiro é o diretório de trabalho que contém `manage.py`; o segundo é o pacote de configuração. O Django distingue o projeto (conjunto de configurações) dos apps (`spotify_app` e `reviews`).

```text
Rewind_Spotify/
├── .gitignore
├── README.md
├── README.en.md
├── requirements.txt
├── docs/
│   ├── banner.svg
│   ├── avaliacoes.md
│   ├── ARQUITETURA.md               # este documento
│   ├── GUIA_DESENVOLVIMENTO.md      # instalação, testes, Git
│   ├── MANUAL_USUARIO.md            # instruções para ouvintes
│   ├── VISAO_TECNICA.md              # visão de alto nível
│   ├── REFERENCIA_API.md            # docstrings e contratos
│   ├── DECISOES_E_ESTILO.md          # comentários e legibilidade
│   ├── imagens/                     # capturas de demonstração
│   └── README.md                    # índice
├── scripts/
│   └── generate_api_docs.py         # gera referência a partir da AST
└── Meu_proj_Django/
    ├── .env.example
    ├── .gitignore
    ├── manage.py
    ├── Proj_Django/
    │   ├── __init__.py
    │   ├── settings.py
    │   ├── urls.py
    │   ├── asgi.py
    │   └── wsgi.py
    ├── spotify_app/
    │   ├── __init__.py
    │   ├── apps.py
    │   ├── models.py
    │   ├── admin.py
    │   ├── urls.py
    │   ├── views.py
    │   ├── tests.py
    │   ├── migrations/
    │   ├── template/Spotify/
    │   │   ├── base.html
    │   │   ├── login.html
    │   │   ├── callback.html
    │   │   ├── error.html
    │   │   ├── profile.html
    │   │   ├── rewind.html
    │   │   ├── search.html
    │   │   └── auth/register.html
    │   └── static/Spotify_app/
    │       ├── css/
    │       │   ├── rewind_identity.css
    │       │   ├── rewind_style.css
    │       │   ├── profile_style.css
    │       │   └── style.css
    │       └── js/
    │           ├── profile_edit.js
    │           └── main.js
    └── reviews/
        ├── __init__.py
        ├── admin.py
        ├── forms.py
        ├── models.py
        ├── spotify.py
        ├── urls.py
        ├── views.py
        ├── tests.py
        ├── migrations/
        │   ├── __init__.py
        │   └── 0001_initial.py
        ├── templates/reviews/
        │   ├── base.html
        │   ├── index.html
        │   └── detail.html
        └── static/reviews/
            ├── reviews.css
            └── player.js
```

### 3.1 Arquivos gerados ou locais que não entram no repositório

| Arquivo/pasta | O que significa | Por que não publicar |
|---|---|---|
| `.git/` | Metadados e histórico local do repositório | É administrado pelo Git, não por edição manual |
| `.venv/` | Ambiente virtual com Python e bibliotecas | Recriável com `requirements.txt` e específico do computador |
| `Meu_proj_Django/.env` | Configuração e credenciais reais | Contém chaves privadas; é ignorado |
| `.cache` e `.cache-*` | Cache do Spotipy, potencialmente tokens | Dados sensíveis; não distribuir |
| `db.sqlite3` | Banco de dados local | Contém sessões, usuários, avaliações e tokens |
| `__pycache__/`, `*.pyc` | Bytecode gerado pelo Python | Gerados automaticamente |
| `staticfiles/` | Arquivos reunidos por `collectstatic` | Resultado de build, não fonte |
| `media/` | Diretório convencional de uploads locais | Não é parte da implementação de avaliações |
| `rewind-avaliacoes.patch`, ZIPs de atualização, `LEIA-ME-TESTE.md` | Artefatos de transferência da cópia de testes | Não necessários para o runtime; manter fora do commit |
| `Rewind_Spotify.git` (separado) | Repositório Git bare, sem árvore de trabalho | Não é um segundo projeto executável; usar a cópia de trabalho |

## 4. Configuração e inicialização do Django: arquivo por arquivo

### 4.1 Arquivos da raiz

| Arquivo | Responsabilidade |
|---|---|
| `README.md` | Apresentação em português, funcionalidades, arquitetura resumida e instalação |
| `README.en.md` | A mesma apresentação em inglês |
| `requirements.txt` | Declara as bibliotecas instaláveis via pip |
| `.gitignore` | Exclui segredos, banco local, ambiente virtual, bytecode e dados gerados do versionamento |
| `Meu_proj_Django/.gitignore` | Reforça exclusão de .env, .cache, banco/journals, logs, bytecode, ambientes e configurações de IDE no diretório Django |
| `Meu_proj_Django/.env.example` | Modelo com nomes de variáveis e valores de desenvolvimento, sem credenciais reais; copiar localmente para .env e preencher |
| `docs/banner.svg` | Banner vetorial mostrado no README, não uma dependência da aplicação |
| `docs/avaliacoes.md` | Guia funcional do módulo de avaliações |
| `docs/ARQUITETURA.md` | Referência técnica detalhada |
| `docs/GUIA_DESENVOLVIMENTO.md` | Como instalar, testar, depurar e manter o projeto |
| `docs/MANUAL_USUARIO.md`, `docs/VISAO_TECNICA.md` | Documentação por público: usuário final e desenvolvedores |
| `docs/REFERENCIA_API.md`, `docs/DECISOES_E_ESTILO.md`, `docs/README.md` | Referência de baixo nível, decisões/nomes e índice dos cinco níveis |
| `docs/imagens/` | Capturas fictícias da V3 usadas no manual |
| `scripts/generate_api_docs.py` | Extrai docstrings de arquivos Python, sem importar a aplicação |

### 4.2 `Meu_proj_Django/manage.py`

É o ponto de entrada da linha de comando. Define `DJANGO_SETTINGS_MODULE = "Proj_Django.settings"` se não houver outra configuração e encaminha os argumentos para `execute_from_command_line(sys.argv)`.

Exemplos: `python manage.py runserver` inicia o servidor de desenvolvimento; `migrate` aplica migrations; `test` descobre e roda os testes. O arquivo não implementa uma rota HTTP: ele inicializa o Django para executar comandos administrativos.

### 4.3 `Proj_Django/settings.py`

É a configuração central. Define:

- `BASE_DIR`: caminho absoluto de `Meu_proj_Django` calculado a partir do arquivo; evita depender do caminho de uma máquina específica.
- `environ.Env`: interpreta booleanos, listas e outros valores.
- `read_env(BASE_DIR / ".env")`: lê o arquivo local sem versioná-lo.
- `required(name)`: interrompe a inicialização quando uma variável obrigatória não existe ou está vazia. Isso explica o erro `Set the SECRET_KEY environment variable`.
- `INSTALLED_APPS`: registra o Django Admin, autenticação, sessões, mensagens, estáticos, `spotify_app` e `reviews`. Sem registrar `reviews`, o Django não consegue descobrir suas tabelas, migrations e templates.
- `MIDDLEWARE`: camadas que executam antes/depois das views, incluindo sessões, proteção CSRF, autenticação Django, mensagens e proteção contra clickjacking.
- `ROOT_URLCONF`: indica `Proj_Django.urls` como o roteador principal.
- `TEMPLATES`: inclui explicitamente `spotify_app/template` (singular) e habilita a descoberta de `templates/` nos apps. Os processadores disponibilizam `request`, `messages` e autenticação.
- `DATABASES`: escolhe SQLite ou PostgreSQL. No modo padrão, o arquivo fica em `BASE_DIR / "db.sqlite3"`.
- `STATIC_URL = "static/"`, `STATIC_ROOT = BASE_DIR / "staticfiles"` e `STATICFILES_DIRS`: o Django encontra CSS e JS local; `collectstatic` é usado para reunir os estáticos em um deployment. Os estáticos de `reviews` são encontrados pela estrutura padrão de app.
- `USE_TZ = True` e `TIME_ZONE = "UTC"`: datas devem ser conscientes de fuso para comparar validade dos tokens.
- `CACHES` com `LocMemCache`: cache em memória por processo. É diferente do arquivo de cache OAuth da biblioteca Spotipy.
- `SESSION_COOKIE_AGE = 86400` e `SESSION_SAVE_EVERY_REQUEST = True`: sessão com prazo de 24 horas regravada a cada requisição. Isso não significa que o token Spotify dure 24 horas; os dois prazos são independentes.

#### Variáveis de ambiente

| Nome no .env | Finalidade | Regra |
|---|---|---|
| `SECRET_KEY` | Assinaturas e mecanismos de segurança do Django | Obrigatória; gere uma chave própria |
| `DEBUG` | Páginas de depuração e suporte local | Padrão false; true só em desenvolvimento |
| `ALLOWED_HOSTS` | Hosts aceitos no cabeçalho HTTP | Configure `127.0.0.1,localhost` em teste local |
| `SPOTIFY_CLIENT_ID` | Identificação do aplicativo Spotify | Obrigatória |
| `SPOTIFY_CLIENT_SECRET` | Credencial do aplicativo usada na troca do código | Obrigatória; nunca divulgar |
| `SPOTIFY_REDIRECT_URI` | Endereço do callback que recebe o código | Padrão `http://127.0.0.1:8000/spotify/callback/`; deve coincidir com o painel do Spotify |
| `USE_POSTGRES` | Escolha do banco | False por padrão |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | Configuração PostgreSQL | Só quando ativado; usuário e senha obrigatórios |

O Django expõe os nomes `SPOTIPY_CLIENT_ID`, `SPOTIPY_CLIENT_SECRET` e `SPOTIPY_REDIRECT_URI` internamente, mantendo compatibilidade com as views. Os nomes de entrada do arquivo .env começam com `SPOTIFY_`.

Variáveis já presentes no ambiente do terminal têm prioridade sobre os valores do .env pelo padrão de leitura adotado. Se foram definidos valores fictícios para teste, e não foram descartados, o navegador pode mostrar `client_id: Invalid` ao tentar o login real.

### 4.4 `Proj_Django/urls.py`

O roteador global distribui requisições para o app certo usando `path()` e `include()`:

```python
urlpatterns = [
    path('admin/', admin.site.urls),
    path('avaliacoes/', include('reviews.urls')),
    path('spotify/', include('spotify_app.urls')),
    path('', include('spotify_app.urls')),
    path('clear-all-cache/', clear_all_cache, name='clear_all_cache'),
]
```

A mesma tabela de `spotify_app.urls` aparece na raiz e sob `/spotify/`. Por isso, URLs como `/profile/` e `/spotify/profile/` podem alcançar a mesma view. O callback utilizado no painel do Spotify é o caminho com prefixo `/spotify/`.

`clear_all_cache(request)` chama `cache.clear()` e retorna um texto simples; não limpa o banco de dados nem necessariamente o cache de arquivos do Spotipy. É uma rota de desenvolvimento e está sem autorização no código atual: deve ser protegida ou removida antes de um deploy público. Não é a solução para CSS armazenado no cache do navegador.

### 4.5 `Proj_Django/wsgi.py` e `asgi.py`

Ambos expõem o objeto `application` depois de configurar `DJANGO_SETTINGS_MODULE`.

- **WSGI:** interface de servidor HTTP para aplicações Python síncronas; `settings.py` aponta para `Proj_Django.wsgi.application`.
- **ASGI:** interface que também pode suportar comunicação assíncrona. A presença desse arquivo não significa que WebSockets, tarefas assíncronas ou streaming próprio tenham sido implementados.

### 4.6 `__init__.py` dos pacotes e apps

Os arquivos vazios identificam pacotes Python: `Proj_Django/`, `spotify_app/`, `reviews/` e os dois subdiretórios `migrations/`. Permitem que módulos sejam importados como `spotify_app.models` e que o Django localize as migrations. Não contêm lógica de negócio.

## 5. Modelagem do banco: as quatro tabelas de negócio

O Django ORM (Object-Relational Mapping) transforma classes Python em tabelas e chamadas de objetos em comandos SQL. Existem quatro modelos próprios, além das tabelas internas do Django (sessões, autenticação, permissões, migrations etc.).

```mermaid
erDiagram
    SPOTIFY_USER ||--o{ CUSTOM_REWIND_ITEM : seleciona
    SPOTIFY_USER ||--o{ REVIEW : escreve
    MUSIC_ITEM ||--o{ REVIEW : recebe
    SPOTIFY_USER {
        string spotify_id PK
        string display_name
        string email
        string profile_image
        text access_token
        text refresh_token
        datetime token_expires_at
        text bio
        string custom_rewind_title
        datetime created_at
        datetime updated_at
    }
    CUSTOM_REWIND_ITEM {
        bigint id PK
        string user_id FK
        string title
        string artist
        string album
        string duration
        int popularity
        text description
        int position
        string image
        string spotify_url
    }
    MUSIC_ITEM {
        bigint id PK
        string kind
        string spotify_id
        string title
    }
    REVIEW {
        bigint id PK
        string user_id FK
        bigint item_id FK
        int rating
        text comment
        datetime created_at
        datetime updated_at
    }
```

O usuário e o conteúdo guardam identificadores Spotify independentes. O relacionamento entre um usuário e um conteúdo é representado pela avaliação, que tem dados próprios (nota, comentário e datas). Essa abordagem evita uma coluna de nota por usuário e permite calcular agregações.

### 5.1 `spotify_app/models.py`: SpotifyUser

Tabela: `spotify_app_spotifyuser`.

| Campo | Tipo e significado |
|---|---|
| `spotify_id` | CharField(100), chave primária. Identificador Spotify do titular |
| `display_name` | CharField(200), opcional; nome exibido |
| `email` | EmailField opcional, retornado pelo provedor |
| `profile_image` | URLField opcional; endereço de imagem |
| `access_token` | TextField; credencial temporária para consultar a API |
| `refresh_token` | TextField opcional; usado para solicitar novo access token |
| `token_expires_at` | DateTimeField; instante de expiração calculado no callback/refresh |
| `created_at` | DateTimeField com auto_now_add; registro inicial |
| `updated_at` | DateTimeField com auto_now; atualização normal do registro |
| `bio` | TextField(500), com valor inicial e aceita vazio |
| `custom_rewind_title` | CharField(100), título editável |

`__str__()` retorna o nome exibido ou o ID se o nome estiver vazio. É útil na administração e no shell.

```python
def is_token_expired(self):
    return self.token_expires_at <= timezone.now()
```

Compara dois instantes; assim, o código decide se deve usar a credencial ou pedir sua renovação.

**Importante:** esse modelo não herda do `AbstractUser` e não substitui `django.contrib.auth.models.User`. A autenticação Spotify efetiva usa `SpotifyUser` e o ID na sessão. O cadastro local antigo usa o modelo User do Django, mas não está ligado ao mesmo fluxo.

### 5.2 `spotify_app/models.py`: CustomRewindItem

Tabela: `spotify_app_customrewinditem`. Guarda informações de uma curadoria que pode ficar associada à conta, separada do Top Tracks retornado pela API.

| Campo | Tipo ou finalidade |
|---|---|
| `id` | BigAutoField implícito; chave primária |
| `user` | FK para SpotifyUser, CASCADE, acesso reverso `custom_rewind_items` |
| `title`, `artist` | CharField(200) obrigatórios |
| `album` | CharField(200) opcional |
| `duration` | CharField(10) opcional; formato m:ss |
| `popularity` | IntegerField opcional; valor legado, não equivale a uma avaliação |
| `description` | TextField(300), permite branco |
| `position` | PositiveSmallIntegerField; ordenação |
| `image`, `spotify_url` | URLField(500), opcionais |

`Meta.ordering = ["position"]`: a consulta padrão retorna itens na ordem escolhida. `__str__()` imprime posição, título e artista. A view de atualização limita a seleção a quatro itens. O modelo atual **não** tem restrição de unicidade de posição por usuário, pois a migration 0004 a removeu. O endpoint de seleção está implementado, mas o editor correspondente não foi concluído no front-end V2/V3.

### 5.3 `reviews/models.py`: MusicItem

Tabela: `reviews_musicitem`. Representa um objeto do catálogo que efetivamente recebeu uma avaliação. Não copia todo o catálogo Spotify para o banco, nem guarda áudio ou capa nesse modelo.

- `id`: chave primária interna automática.
- `kind`: tipo do item, limitado pelas choices `track` (música), `album` (álbum), `artist` (artista).
- `spotify_id`: ID do conteúdo no provedor, CharField(64).
- `title`: nome conhecido, CharField(300).
- `UniqueConstraint(fields=["kind", "spotify_id"])`: garante que dois registros não representem o mesmo tipo/ID.

O mesmo título pode existir em músicas ou artistas diferentes. O nome não é uma chave confiável; por isso a identidade é o par tipo + ID Spotify.

### 5.4 `reviews/models.py`: Review

Tabela: `reviews_review`.

| Campo | Regra |
|---|---|
| `id` | Identificador primário interno |
| `user` | FK para SpotifyUser; autor da avaliação |
| `item` | FK para MusicItem; conteúdo avaliado |
| `rating` | PositiveSmallIntegerField; validadores mínimo 1 e máximo 5 |
| `comment` | TextField até 3.000 caracteres no formulário; pode estar vazio |
| `created_at` | Data da primeira avaliação |
| `updated_at` | Data de criação ou última edição |

Duas restrições são fundamentais:

```python
models.UniqueConstraint(
    fields=["user", "item"], name="one_review_per_user_item"
)
models.CheckConstraint(
    condition=models.Q(rating__gte=1, rating__lte=5),
    name="review_rating_range",
)
```

A primeira impede avaliações duplicadas do mesmo usuário para o mesmo conteúdo. A segunda impede valores fora de 1 a 5 mesmo que uma operação tente contornar o formulário. Os validadores do Django e o limite do formulário complementam as restrições de banco; `save()` sozinho não executa automaticamente toda a validação de modelo.

`Meta.ordering = ["-updated_at"]`: avaliações mais recentemente editadas aparecem primeiro.

O `on_delete=models.CASCADE` em ambas as relações significa que a exclusão de uma conta Spotify ou de um MusicItem remove suas avaliações associadas. Não existe botão de excluir avaliação na interface atual. Essa regra é do modelo, não uma promessa de que exista uma interface de exclusão de usuário.

### 5.5 Exemplos de consultas ORM

```python
# Busca as avaliações de um ouvinte
Review.objects.filter(user=spotify_user).select_related("item")

# Média e quantidade de notas para um item
item.reviews.aggregate(average=Avg("rating"), count=Count("id"))
```

`filter()` adiciona um critério à consulta. `select_related("item")` reúne os dados da FK na mesma consulta (evita uma busca por item para cada registro). `aggregate()` retorna um resumo único. `annotate()`, usado no ranking, agrega um valor para cada item.

Exemplo fictício: três ouvintes deram notas 5, 4 e 3.

```text
Média = (5 + 4 + 3) / 3 = 4,0
Quantidade de avaliações = 3
```

A média exibida não é a popularidade Spotify. As avaliações são inteiras, mas a média pode ter decimal. Não existe uma nota artificial quando ainda não houve avaliações.

## 6. Migrations: como o banco evoluiu

Migrations registram mudanças no esquema para reproduzir a estrutura do banco em diferentes máquinas. Alterar `models.py` não modifica automaticamente um banco já criado; é necessário gerar/aplicar uma migration.

| Arquivo | Mudança registrada |
|---|---|
| `spotify_app/migrations/0001_initial.py` | Cria SpotifyUser, originalmente com ID numérico e spotify_id único |
| `0002_remove_spotifyuser_id_alter_spotifyuser_display_name_and_more.py` | Remove ID numérico, transforma spotify_id em PK, altera nome e torna refresh_token opcional |
| `0003_spotifyuser_bio_spotifyuser_custom_rewind_title_and_more.py` | Inclui bio e título; cria CustomRewindItem com FK, descrição, posição e unicidade inicial |
| `0004_alter_customrewinditem_unique_together_and_more.py` | Remove unicidade de posição, acrescenta imagem, altera descrição/posição e remove data de criação |
| `0005_customrewinditem_album_customrewinditem_duration_and_more.py` | Inclui álbum, duração, popularidade e URL Spotify |
| `reviews/migrations/0001_initial.py` | Depende da migration 0005; cria MusicItem e Review e as três restrições de integridade |
| `migrations/__init__.py` | Identifica cada pacote de migrations |

```mermaid
flowchart LR
    A[spotify_app 0001] --> B[0002] --> C[0003] --> D[0004] --> E[0005]
    E --> F[reviews 0001]
```

As versões visuais V2 e V3 e a revisão de documentação/legibilidade não alteram os campos dos modelos e, consequentemente, não exigem novas migrations. O teste `makemigrations --check --dry-run` retornou que não existiam alterações pendentes na cópia analisada.

## 7. Autenticação e sessão: `spotify_app/views.py`

A autenticação depende do provedor Spotify e usa o fluxo **OAuth 2.0 Authorization Code**. O código não recebe a senha Spotify. O usuário autentica na página do próprio Spotify, que devolve um código temporário. O back-end troca esse código por credenciais de acesso autorizadas.

### 7.1 Da página inicial ao callback

```mermaid
sequenceDiagram
    actor N as Navegador
    participant D as Django / spotify_app
    participant S as Spotify Accounts
    participant A as Spotify Web API
    participant B as Banco de dados
    N->>D: GET /
    D-->>N: 302 para login
    N->>D: GET /login/
    D->>D: SpotifyOAuth.get_authorize_url()
    D-->>N: HTML login com auth_url
    N->>S: Clique em Conectar com Spotify
    S-->>N: Login e consentimento
    N->>S: Autoriza
    S-->>N: Redirecionamento para /spotify/callback/?code=...
    N->>D: GET callback com code
    D->>S: Troca code por tokens
    S-->>D: access_token, refresh_token, expires_in
    D->>A: current_user() com access token
    A-->>D: Perfil Spotify
    D->>B: SpotifyUser.update_or_create()
    D->>B: Guarda spotify_user_id na sessão
    D-->>N: 302 para perfil
    N->>D: GET /profile/
    D-->>N: HTML do perfil
```

### 7.2 Função por função

**`home(request)`**  
Página de entrada. Retorna `redirect('login')` mesmo sem conhecer dados do Spotify.

**`spotify_login(request)`**  
Cria `SpotifyOAuth` usando client ID, client secret, redirect URI e scopes. Chama `get_authorize_url()` e usa `render(request, 'Spotify/login.html', {'auth_url': auth_url})`. O template usa o link como destino do botão de entrada.

```python
oauth_client = SpotifyOAuth(
    client_id=settings.SPOTIPY_CLIENT_ID,
    client_secret=settings.SPOTIPY_CLIENT_SECRET,
    redirect_uri=settings.SPOTIPY_REDIRECT_URI,
    scope="user-top-read user-read-private user-read-email"
)
auth_url = oauth_client.get_authorize_url()
```

Scopes são permissões pedidas ao usuário:

- `user-top-read`: acesso às informações de Top Tracks/artistas suportadas pelo Spotify.
- `user-read-private`: dados privados básicos do perfil permitidos pela API.
- `user-read-email`: e-mail Spotify quando a API o disponibiliza.

O app não pede controle de dispositivos por esse fluxo e não usa Web Playback SDK para transmitir músicas diretamente. O player de avaliações é um Embed separado.

**`callback(request)`**

1. Lê `request.GET.get('code')` e `error`.
2. Se houve erro ou ausência de código, adiciona uma mensagem e redireciona para login.
3. Reconstrói o cliente OAuth com os mesmos parâmetros.
4. Troca o código com `get_access_token(code)`.
5. Cria `spotipy.Spotify(auth=token_info['access_token'])` e consulta `current_user()`.
6. Usa `SpotifyUser.objects.update_or_create(spotify_id=user_info['id'], defaults={...})`.
7. Calcula a expiração usando `timezone.now() + datetime.timedelta(seconds=token_info['expires_in'])`.
8. Grava na sessão `request.session['spotify_user_id'] = spotify_user.spotify_id`.
9. Exibe mensagem de boas-vindas e redireciona ao perfil.

`update_or_create()` procura um registro por sua chave. Se estiver presente, atualiza os campos indicados; se não existir, cria. Retorna o objeto e um booleano que informa se foi criado. A senha do Spotify não é consultada. O callback recebe tokens e os guarda no banco local; por isso esse banco não deve ser publicado.

**`logout(request)`**  
Remove o campo `spotify_user_id` da sessão se existir, adiciona mensagem e redireciona para login. Não revoga tokens do provedor nem remove o SpotifyUser ou suas notas. Também não usa `django.contrib.auth.logout` para encerrar a autenticação do cadastro local, uma diferença que precisará ser resolvida se aquela funcionalidade for concluída.

### 7.3 Os três elementos da identidade

| Elemento | Onde fica | Papel |
|---|---|---|
| Cookie de sessão | Navegador | Identifica a sessão Django |
| `spotify_user_id` | Sessão mantida pelo Django | Identifica a conta Spotify a que a requisição pertence |
| Access/refresh tokens | Registro SpotifyUser no banco | Credenciais do back-end para a API externa; não são notas nem histórico |

Uma view protegida normalmente recupera `spotify_user_id`, busca o SpotifyUser e redireciona para login se ele não existir. Não se deve confiar num ID de autor enviado no corpo de uma avaliação.

### 7.4 Expiração e renovação: diferenças entre apps

`spotify_app.rewind()`, `profile()` e a busca legada `search_tracks()` detectam token expirado e pedem reentrada. Já `reviews/spotify.py` tem uma função centralizada que tenta usar o refresh token e grava a nova validade. Essa diferença é importante: atualmente não existe um serviço de renovação único usado em todas as telas.

Antes de uma publicação ampla, é necessário registrar/verificar um parâmetro OAuth `state` por sessão, melhorar a proteção da sessão e revisar armazenamento de tokens/cache. No código atual não há validação de state própria visível nessas views.

## 8. Rewind, perfil e recursos legados

### 8.1 `rewind(request)`: linha de raciocínio da retrospectiva

A view verifica a sessão e consulta o usuário. Se a credencial não tiver expirado, cria o cliente Spotify e solicita:

```python
top_tracks = spotify_client.current_user_top_tracks(
    limit=REWIND_TRACK_LIMIT,
    time_range=REWIND_TIME_RANGE
)
```

O valor `medium_term` representa o período aproximado informado pela API (cerca de seis meses); não representa a música tocando agora nem contagem de reproduções. O comentário antigo da view fala em três meses, mas o parâmetro efetivamente utilizado é `medium_term`, e o template mostra "últimos 6 meses".

A resposta da API contém uma lista de dicionários `items`. A view itera na ordem recebida, descarta itens inválidos sem ID e constrói outro dicionário com os campos necessários para o template. Essa etapa é uma **transformação de dados**.

```python
album = track.get('album') or {}
images = album.get('images') or []
artists = [
    artist['name'] for artist in track.get('artists', [])
    if artist.get('name')
]
seconds = (track.get('duration_ms') or 0) // 1000
```

- `.get()` evita um KeyError quando um campo opcional não existe.
- A compreensão de lista extrai os nomes dos artistas.
- `', '.join(artists)` monta uma string para exibição; não é armazenamento separado de artistas no banco.
- `// 1000` converte milissegundos inteiros em segundos.
- `seconds // 60` e `seconds % 60` convertem em minutos e segundos. O formato `:02d` preenche com zero à esquerda. Exemplo: 193.000 ms → 193 segundos → 3:13.
- A URL canônica é montada com o ID da faixa.

O contexto enviado ao template contém `top_tracks`, `total_tracks`, `spotify_user` e `time_period`. O total é o número de faixas retornadas e aproveitadas, não o número de vezes que o usuário ouviu música.

Na V2, `Spotify/rewind.html` usa loops do Django para renderizar a capa em destaque e o ranking. O número da posição vem de `forloop.counter`, não de uma classificação criada pelo app. Cada faixa inclui link para `reviews:detail` e para o Spotify. O template não precisa de JavaScript para construir a lista.

O código anterior consultava `audio_features` e popularidade. A evolução de avaliações retirou aquela dependência da view Rewind, porque os metadados básicos bastam e a disponibilidade dos endpoints/campos depende do acesso ao Spotify.

### 8.2 `profile(request)`: central de informações pessoais

A view do perfil valida a sessão e expiração. Ela faz duas chamadas: `current_user()` para dados da conta e `current_user_top_tracks(limit=PROFILE_TRACK_LIMIT, time_range=REWIND_TIME_RANGE)` para as cinco faixas em destaque.

A V2 acrescentou as consultas ao banco:

```python
recent_reviews = spotify_user.reviews.select_related('item')
rating_summary = recent_reviews.aggregate(
    count=Count('id'), average=Avg('rating')
)
custom_rewind_items = spotify_user.custom_rewind_items.all()[:MAX_CUSTOM_REWIND_ITEMS]
```

Exibe até quatro avaliações recentes, até quatro itens da curadoria que existirem, quantidade total de avaliações e média das próprias notas, além do top 5. Esses números são calculados pelos dados reais, não por valores definidos no HTML.

O template recebe também `user_info` (imagem e nome), `spotify_user` (bio/título etc.), `top_tracks`, `recent_reviews`, `reviews_count`, `reviews_average` e `custom_rewind_items`. Uma imagem ausente recebe inicial do nome como fallback.

### 8.3 Edição da bio e do título

Os modais da V2 são elementos HTML `<dialog>`. O arquivo `profile_edit.js` controla contagem de caracteres, abertura, cancelamento e submissão da alteração.

```mermaid
sequenceDiagram
    actor U as Usuário
    participant J as profile_edit.js
    participant V as View Django
    participant B as Banco
    U->>J: Abre Editar bio e altera texto
    J->>V: POST JSON com X-CSRFToken
    V->>V: Valida sessão e limite
    V->>B: Atualiza SpotifyUser
    V-->>J: JSON success e bio atualizada
    J->>J: Atualiza textContent e fecha dialog
```

**`update_bio(request)`**: aceita somente POST pelo decorator `@require_http_methods(["POST"])`. Identifica a conta via sessão, usa `json.loads(request.body)`, obtém a bio com `.strip()`, valida limite de 500 caracteres, salva no campo `bio` e responde `JsonResponse({'success': True, 'bio': new_bio})`. Erros são retornados como JSON.

**`update_rewind_title(request)`**: segue o mesmo padrão, com campo `title` e limite de 100 caracteres. Atualiza `custom_rewind_title` no SpotifyUser.

**Por que `textContent`?** O JavaScript deve escrever comentários e textos como texto, não como HTML interpretado. `textContent` reduz riscos de injeção de markup. A interface também usa o escape padrão do Django.

### 8.4 Curadoria personalizada: `update_rewind_items(request)`

Esse endpoint legada aceita POST com JSON contendo `title` e lista `items`. A identidade vem da sessão. O código:

1. Atualiza o título se for fornecido e tiver até 100 caracteres.
2. Apaga os itens antigos da curadoria desse usuário.
3. Percorre no máximo quatro novos itens, usando `enumerate(items[:MAX_CUSTOM_REWIND_ITEMS], 1)` para preencher posições.
4. Valida título e artista não vazios; limita tamanho de texto e normaliza outros campos.
5. Cria os modelos CustomRewindItem e retorna sucesso.

A lista contém campos como título, artista, álbum, duração, imagem e URL Spotify. A popularidade recebida é tratada como um campo legado opcional. A operação de apagar e recriar não envolve `transaction.atomic()` no código atual; em uma evolução, deve ser validada antes de apagar e executada numa transação para impedir perda parcial. A V2 exibe itens já salvos; não implementa a seleção completa por essa interface.

### 8.5 Busca antiga: `search_tracks(request)`

Endpoint GET `/api/search-tracks/?q=...` (ou com prefixo /spotify). Verifica sessão, consulta não vazia e token ativo. Chama `spotify_client.search(q=query, type='track', limit=LEGACY_TRACK_SEARCH_LIMIT)`, transforma os resultados para JSON: ID, nome, artista, álbum, duração, popularidade opcional, imagem, preview_url e external_url. É uma API interna para buscar somente músicas; a busca das avaliações usa outro serviço e outro fluxo, explicado na seção 9.

### 8.6 Funções legadas restantes de `spotify_app/views.py`

| Função | O que faz | Estado atual |
|---|---|---|
| `test_view` | Responde texto simples para testar roteamento | Diagnóstico |
| `profile_test` | Monta contexto fictício do perfil | Não consta nas rotas; exemplo legado |
| `login_alt` | Tenta renderizar `Spotify/auth/login_alt.html` | Template não está presente na versão analisada |
| `register_user` | Recebe cadastro local, valida existência de campos, duplicidade, confirmação/senha mínima de seis caracteres e aceite; usa `User.objects.create_user` e `authenticate/login` | Base incompleta; não vincula SpotifyUser e redireciona para dashboard que requer Spotify |
| `dashboard` | Busca SpotifyUser pela sessão e tenta renderizar `Spotify/user/dashboard.html` | Template ausente nesta versão |
| `user_settings` | Busca SpotifyUser e tenta renderizar `Spotify/user/settings.html` | Template ausente nesta versão |

A presença da função e de uma URL não significa que a experiência completa esteja funcionando. Por isso o README atualizado não apresenta cadastro/login local ou dashboard alternativo como funcionalidades prontas. O login suportado é Spotify.

### 8.7 Arquivos auxiliares de `spotify_app`

- `apps.py`: define `SpotifyAppConfig`, nome do app e chave automática `BigAutoField`.
- `urls.py`: liga os caminhos às views, com nomes usados pelas tags `{% url %}`.
- `admin.py`: arquivo de registro do admin ainda vazio; SpotifyUser e CustomRewindItem não são registrados nele.
- `tests.py`: esqueleto criado pelo Django, sem testes implementados. Os 11 testes atuais estão em `reviews/tests.py` e incluem cobertura das telas Rewind, perfil e login.

## 9. App `reviews`: a integração com o catálogo

Este app novo concentra as funções de avaliações. Separá-lo do `spotify_app` ajuda a manter responsabilidades claras: a retrospectiva não precisa saber como se valida uma avaliação, e a lógica de avaliações pode ser testada isoladamente.

### 9.1 `reviews/spotify.py`: camada de serviço

Esse arquivo isola chamadas Spotipy e reduz a repetição de código na view. É um módulo de serviços, não uma tabela nem uma rota. Ele oferece:

**`ReconnectSpotify`**: exceção própria para informar que o token expirou e o refresh token não existe. A view pode capturá-la e apresentar uma mensagem adequada.

**`client(user)`**: retorna um cliente autenticado. Se `user.is_token_expired()` for verdadeiro, verifica o refresh token e instancia OAuth com `MemoryCacheHandler()`. Chama `refresh_access_token(user.refresh_token)`; atualiza access token, refresh token (preserva o anterior se o provedor não retornar outro) e validade. Persiste apenas esses campos com `save(update_fields=[...])`. Ao criar Spotipy, define `requests_timeout=8` e `retries=1` como limites de espera/tentativa.

```python
user.access_token = token_info["access_token"]
user.refresh_token = token_info.get("refresh_token") or user.refresh_token
user.token_expires_at = timezone.now() + timedelta(
    seconds=token_info["expires_in"]
)
```

O cache em memória usado aqui evita iniciar um novo cache de refresh em arquivo nesse fluxo. O código principal OAuth antigo usa as configurações padrão do Spotipy e pode criar `.cache`, motivo para ignorá-lo e tratar como sensível.

**`normalize(item, kind)`**: transforma respostas diferentes da API em um formato previsível:

| Chave | Significado |
|---|---|
| `kind` | track, album ou artist |
| `id` | Identificador externo |
| `title` | Campo name do Spotify |
| `artist` | Nomes concatenados; para artista, rotulagem "Artista" |
| `image` | Primeira imagem do item ou do álbum; vazio se indisponível |
| `spotify_url` | Link HTTPS para abrir no Spotify |
| `uri` | Referência `spotify:tipo:id` para o player |
| `duration_ms` | Duração em ms se fornecida; 0 quando não aplicável |

Essa normalização evita três templates separados com lógicas de metadados incompatíveis. Nenhum título, capa ou URL é confiado ao cliente para identificar a avaliação salva.

**`search(user, query, kind, offset=0)`**: chama `client(user).search(q=query, type=kind, limit=CATALOG_PAGE_SIZE, offset=offset)`. Escolhe a coleção `tracks`, `albums` ou `artists` pelo tipo, filtra entradas sem ID/nome e normaliza cada uma. Retorna a lista e um booleano de próxima página, baseado no campo `next` informado pela API.

**`detail(user, kind, spotify_id)`**: escolhe o método Spotipy correspondente ao tipo com um dicionário:

```python
get_catalog_item = {
    "track": spotify_client.track,
    "album": spotify_client.album,
    "artist": spotify_client.artist,
}[kind]
raw_item = get_catalog_item(spotify_id)
item = normalize(raw_item, kind)
```

O dicionário associa a string a uma função; `get_catalog_item(spotify_id)` chama essa função. Se o tipo for álbum, normaliza também as faixas retornadas e sinaliza `more_tracks`. Só define `last_track` quando a lista está completa nessa resposta, pois uma lista paginada não revela a última faixa real. Se faltar esse dado, o convite automático ao fim do álbum fica indisponível e o botão manual continua.

A página do artista permite avaliar o artista como um todo; a API consultada aqui traz metadados do artista, e o código atual não carrega toda sua discografia nem calcula duração total.

### 9.2 `reviews/views.py`: funções de apoio

- `current_user(request)`: lê `spotify_user_id` da sessão e busca o SpotifyUser com `filter(...).first()`. Retorna um registro ou None.
- `not_logged_in(request)`: informa que é preciso conectar o Spotify e redireciona para login.
- `_error(exc)`: converte problemas do provedor ou conexão em mensagens amigáveis. HTTP 401/403 ou ReconnectSpotify pedem reconexão, 429 pede tentar mais tarde e outros erros recebem mensagem genérica.
- `API_ERRORS`: tupla de erros conhecidos de Spotipy/Rede e renovação (SpotifyException, SpotifyOauthError, RequestException, ReconnectSpotify), usada nos blocos `except`.

A renovação e o acesso à API são delegados à camada de serviços. A view trabalha com representações normalizadas e regras de negócio.

## 10. Fluxo completo da busca: `reviews.views.index`

```mermaid
flowchart TD
    A["GET /avaliacoes/?q=...&type=..."] --> B{Sessão válida?}
    B -->|Não| C[Redireciona ao login]
    B -->|Sim| D[Valida texto, tipo, offset]
    D --> E{Texto preenchido?}
    E -->|Sim| F[spotify.search: API e normalização]
    E -->|Não| G[Sem resultados até buscar]
    F --> H[Resultado ou mensagem de erro]
    H --> I[Consulta ranking e avaliações próprias]
    G --> I
    I --> J[Renderiza reviews/index.html]
```

### 10.1 Entrada HTTP e validação

O decorator restringe a view a GET. Exemplo de URL:

```text
/avaliacoes/?q=Daft+Punk&type=artist&offset=0
```

- `q`: texto, `.strip()[:200]` apara espaços e limita tamanho.
- `type`: valida contra MusicItem.Kind.values. Tipo inválido vira `track`.
- `offset`: converte para inteiro, limita entre 0 e 990 e usa zero se a conversão falhar.

O offset é o número de itens pulados. Com limite 10, as páginas usuais solicitam offset 0, 10, 20 etc. O código fornece `next_offset` e `prev_offset` para os links do template. Isso limita o volume da resposta e mantém a busca num único fluxo de navegação.

### 10.2 Consulta ao ranking e ao diário

Mesmo sem consulta ao catálogo, o índice carrega o histórico e ranking do banco, por isso a tela inicial tem seções independentes da busca:

```python
own_reviews = Review.objects.filter(user=user).select_related("item")[:PERSONAL_HISTORY_LIMIT]
top_items = MusicItem.objects.annotate(
    average=Avg("reviews__rating"),
    count=Count("reviews")
).filter(count__gt=0).order_by("-average", "-count", "title")[:RANKING_LIMIT]
```

O ranking usa média decrescente, depois quantidade decrescente para desempate e título como último critério. Sem avaliações, o item não entra no ranking. São exibidos até 12 registros do ranking e até 12 avaliações pessoais. Esse ranking é combinado entre tipos; o filtro no topo da tela só altera a busca do catálogo. Não existe classificação por gênero nem ponderação bayesiana.

A view envia ao template `query`, `kinds`, `kind`, resultados, estado de erro/offset, `own_reviews`, `top_items` e `spotify_user`. Não salva os resultados brutos da busca; um MusicItem é salvo quando se publica uma avaliação.

## 11. Fluxo de detalhe e publicação de avaliação: `reviews.views.item_detail`

### 11.1 Entrada e recuperação de metadados

Rota: `/avaliacoes/<kind>/<spotify_id>/`. A sessão é obrigatória. A view valida o tipo; o ID deve corresponder à expressão regular `[A-Za-z0-9]{1,64}`. Se não corresponder, retorna 404.

- Primeiro procura um `MusicItem` pelo par tipo/ID já salvo.
- Depois consulta os detalhes atuais no Spotify.
- Se o item normalizado trouxer um ID diferente do solicitado (por exemplo, relinking), interrompe em vez de associar nota a conteúdo diferente.
- Se a consulta falhar e não houver objeto salvo, apresenta erro/redireciona. Um 404 do Spotify também pode resultar em 404 local.
- Se o objeto existe no banco, usa seu título e links locais derivados do identificador, sem capa/duração quando indisponíveis. Permite visualizar e editar avaliações já armazenadas mesmo com falha de catálogo.

### 11.2 `reviews/forms.py`: validando a nota

`ReviewForm` é um ModelForm baseado em Review. O formulário expõe apenas `rating` e `comment`, não `user` nem `item`. Esses dois vínculos são decididos pelo servidor.

```python
rating = forms.TypedChoiceField(
    label="Sua nota",
    choices=[(i, f"{i} {'estrela' if i == 1 else 'estrelas'}")
             for i in range(1, 6)],
    coerce=int,
    widget=forms.RadioSelect,
)
```

O RadioSelect garante uma escolha no HTML, e `TypedChoiceField` valida se a escolha está na lista e converte seu valor em inteiro. O Django trata os dados de POST como strings inicialmente. A validação é no servidor, não depende de CSS ou JavaScript.

O campo `comment` usa um Textarea com cinco linhas, placeholder e `maxlength=3000`. O ModelForm valida o comprimento com base no modelo e permite vazios. Se o formulário for inválido, seus erros são apresentados sem gravar alterações.

### 11.3 POST: criar ou editar de forma atômica

```mermaid
sequenceDiagram
    actor U as Usuário
    participant V as item_detail
    participant F as ReviewForm
    participant B as Banco
    U->>V: POST rating + comment + CSRF
    V->>V: Identifica autor pela sessão e destino pela URL
    V->>F: Instancia formulário com POST e avaliação existente
    F-->>V: is_valid() / cleaned_data
    alt Formulário válido
        V->>B: transaction.atomic()
        V->>B: MusicItem.update_or_create(tipo, ID)
        V->>B: Review.update_or_create(usuário, item)
        B-->>V: Commit das duas operações
        V-->>U: Redireciona ao detalhe com mensagem
    else Formulário inválido
        V-->>U: Renderiza página com erros
    end
```

Trecho central do código:

```python
if request.method == "POST" and form.is_valid():
    with transaction.atomic():
        saved_item, _ = MusicItem.objects.update_or_create(
            kind=kind, spotify_id=spotify_id,
            defaults={"title": item["title"][:300]},
        )
        Review.objects.update_or_create(
            user=user, item=saved_item,
            defaults={
                "rating": form.cleaned_data["rating"],
                "comment": form.cleaned_data["comment"],
            },
        )
    return redirect("reviews:detail", kind=kind, spotify_id=spotify_id)
```

Por que `transaction.atomic()`? O item e a avaliação fazem parte da mesma ação. Se uma operação de banco falhar, a transação permite desfazer as alterações dessa unidade em vez de deixar a publicação incompleta.

Por que `update_or_create` duas vezes? A primeira busca o conteúdo musical por sua identificação externa. A segunda busca a avaliação do usuário atual para esse conteúdo. Se houver, edita; se não houver, cria. As constraints do banco reforçam a unicidade e a faixa válida.

O padrão **POST-Redirect-GET** evita que atualizar a página reenvie o formulário anterior. Após gravar, retorna um redirecionamento para o detalhe, que consulta novas médias. O framework de mensagens mostra "Sua avaliação foi salva!".

### 11.4 GET: renderização do detalhe e edição

Se existe avaliação daquele usuário, `ReviewForm(instance=existing_review)` carrega valores iniciais; caso contrário, há formulário novo. `show_form` é verdadeiro se houve POST (inclusive inválido) ou se a avaliação já existe.

As avaliações da comunidade são consultadas por `saved_item.reviews.select_related("user")`, agregadas em média/quantidade e limitadas a 50 para exibição. Sem item salvo, usa um queryset vazio. O usuário vê a nota global e a própria nota, e pode alterar a sua avaliação. Não há endpoint que permita escolher o autor pelo corpo da solicitação.

### 11.5 Exemplo de payload

```text
POST /avaliacoes/track/IDENTIFICADOR_EXEMPLO/
Content-Type: application/x-www-form-urlencoded

rating=5&comment=Gostei+da+produção&csrfmiddlewaretoken=...
```

Esse token CSRF é gerado pelo Django e não é um access token Spotify. A nota e comentário são dados do usuário; não deve haver senha, access token, refresh token ou client secret nesse payload.

## 12. Reprodução antes da avaliação: `reviews/static/reviews/player.js`

O áudio vem do Spotify Embed, não do servidor Django. Ao carregar um detalhe com um item de catálogo, o template inicializa a página com atributos `data-*`, por exemplo:

```html
<section id="listening-panel"
         data-uri="spotify:track:ID"
         data-kind="track"
         data-id="ID"
         data-end-uri="spotify:track:ID"
         data-end-duration="193000" hidden>
  ...
</section>
```

O JavaScript lê os atributos através de `panel.dataset`. Não é necessário buscar a senha do usuário, inserir o client secret no navegador nem transferir o arquivo musical.

### 12.1 Interações

- `showReview()`: remove `hidden` do formulário e coloca foco no título "O que você achou?".
- O botão `#already-listened` chama diretamente essa função: o usuário que já ouviu não é obrigado a reproduzir de novo.
- O botão `#listen-now` revela o painel, desloca a tela até ele e carrega o script `https://open.spotify.com/embed/iframe-api/v1` apenas uma vez por página (variável `loaded`).
- `window.onSpotifyIframeApiReady` recebe a API, cria um controller para a URI do item e registra listeners `ready` e `playback_update`.
- Se o controller falhar, o script não carregar ou não ficar pronto em oito segundos, `showFallbackEmbed()` cria um iframe padrão `https://open.spotify.com/embed/{kind}/{id}`.
- O botão `#finish-listening` permanece disponível como forma manual de concluir e abrir o formulário.
- `updateSelectedStars()` percorre os inputs de nota, lê qual está selecionado e aplica a classe `filled` às opções com valor menor ou igual ao selecionado.

### 12.2 Regra de convite automático

O listener de playback usa os seguintes critérios:

```javascript
if (prompted || !expectedEndUri || expectedDurationMs <= 0 ||
    data.playingURI !== expectedEndUri) return;

if (!data.isPaused && !data.isBuffering &&
    Math.abs(data.duration - expectedDurationMs) < DURATION_TOLERANCE_MS &&
    data.position >= expectedDurationMs - END_PROMPT_WINDOW_MS) {
    prompted = true;
    showReview();
}
```

- `prompted` impede convites repetidos na mesma página por essa condição.
- `expectedEndUri` precisa ser conhecida. Para faixa, é a própria URI. Para álbum, é a última faixa quando a lista foi obtida completa.
- A posição/duração são tratadas em milissegundos.
- A duração reportada deve estar próxima da duração esperada (diferença inferior a três segundos).
- A reprodução deve estar ativa e não em buffering; a posição deve chegar aos últimos 1.200 ms.

**Limite importante:** essa é uma heurística para convidar o usuário a avaliar, não uma prova de que ele ouviu o conteúdo inteiro. Pular para o final, eventos esparsos, prévias, dispositivos, conteúdo paginado e restrições do player podem mudar o comportamento. Um artista não tem uma última faixa determinada. O código não grava estatísticas de reprodução nem exige comprovação da escuta para salvar uma nota. O Embed pode oferecer apenas uma prévia ou exigir autenticação, conforme o serviço. O botão manual é o caminho de fallback essencial.

## 13. Front-end: arquivos e identidade visual

A renderização utiliza HTML, a linguagem de templates do Django e CSS. O template é processado no servidor, substituindo variáveis e loops; o navegador recebe HTML normal.

Principais tags de template:

| Sintaxe | Função |
|---|---|
| `{% extends "Spotify/base.html" %}` | Herda estrutura comum |
| `{% block content %}` | Define área que um template filho substitui |
| `{% load static %}` | Habilita resolução de URLs de arquivos estáticos |
| `{% static 'reviews/reviews.css' %}` | Gera URL pública do CSS |
| `{% url 'reviews:detail' 'track' track.id %}` | Resolve URL pelo nome da rota e parâmetros |
| `{{ item.title }}` | Insere variável de contexto com escape HTML padrão |
| `{% for track in top_tracks %}` | Percorre valores de uma lista |
| `{% if summary.count %}` | Condição para mostrar uma seção |
| `{% csrf_token %}` | Insere token para proteção de formulários POST |
| `{{ summary.average|floatformat:1 }}` | Formata a média com uma casa decimal |

### 13.1 Templates de `spotify_app/template/Spotify/`

| Arquivo | Conteúdo e lógica |
|---|---|
| `base.html` | HTML base, idioma pt-br, viewport, cabeçalho com wordmark Rewind, rotas de navegação e página ativa via request.resolver_match, mensagens Django, blocos extra_head/content/scripts e rodapé. Carrega CSS comum, Bootstrap e Font Awesome. |
| `login.html` | Herda base; exibe a proposta do app, botão com auth_url e ilustração CSS de disco. Não tem formulário que peça senha Spotify. |
| `profile.html` | Herda base; mostra nome/foto ou inicial, bio, notas, top 5, curadoria quando existente, lista de avaliações recentes; contém dialogs com CSRF e endpoints de edição. |
| `rewind.html` | Herda base; título/intervalo, primeira faixa em destaque, lista com loop, posição, capa, duração e links Spotify/avaliações; estado vazio. |
| `callback.html` | Template antigo que contém redirecionamento automático por meta/script; o callback ativo redireciona diretamente ao perfil, portanto não depende desse HTML. |
| `error.html` | Página de erro antiga; referencia rota login_new_account que não está no URLconf atual. Tratar como legado, não como fluxo concluído. |
| `search.html` | Página de busca antiga com mensagem de desenvolvimento; não é usada pela busca funcional de reviews. |
| `auth/register.html` | Formulário de cadastro local, campos pessoais/usuário/e-mail/senhas e aceite; JS de interface. A view de cadastro existe, mas a autenticação local independente ainda não é um fluxo completo. |

### 13.2 Templates de `reviews/templates/reviews/`

| Arquivo | Conteúdo e lógica |
|---|---|
| `base.html` | Herda Spotify/base.html, carrega o CSS de reviews no bloco extra_head e fornece wrapper rw-page/review-shell e bloco review_content. |
| `index.html` | Cabeçalho da crítica musical, form GET com os três tipos em rádio visual e campo de consulta; lista de resultados com links de detalhes e Spotify; links de paginação preservam q e type; ranking e diário. |
| `detail.html` | Metadados do item com capa, nota comunidade e nota pessoal; botões ouvir/avaliar; painel escondido, atributos data-* do player, formulário POST com CSRF, estrelas e comentário; lista de faixas do álbum e comentários da comunidade. Carrega player.js no bloco scripts. |

Todos os caminhos do detalhe são resolvidos pelo namespace `reviews`, evitando colisão com os nomes do app de Spotify.

### 13.3 CSS principal: design de V2/V3

**`spotify_app/static/Spotify_app/css/rewind_identity.css`**  
É o sistema visual comum da V2. Define tokens de tema no `:root`:

- `--rw-bg` (#151713): fundo escuro.
- `--rw-panel` (#20231d): superfícies.
- `--rw-line` (#363b31): contornos / divisores.
- `--rw-paper` (#f0eee5): texto principal.
- `--rw-muted` (#b2b6a8): texto secundário.
- `--rw-accent` (#c5ef75): verde-lima de destaque.
- `--rw-mono`: tipografia monoespaçada para rótulos editoriais.

Usa classes prefixadas `rw-` para evitar conflitos com componentes antigos. Grid organiza colunas de destaque/ranking e perfil, Flexbox alinha grupos de botões e navegação, `clamp()` ajusta títulos, media queries reorganizam telas pequenas, `object-fit: contain` preserva capas e `prefers-reduced-motion` reduz transições. O login constrói o vinil via CSS; não depende de uma imagem externa gerada.

**`reviews/static/reviews/reviews.css`**  
A V3 reutiliza os mesmos tokens e prefixos. Organiza filtros visuais do formulário GET, pesquisa e resultados, ranking/diário em duas colunas, notas, capa do detalhe, formulário de estrelas, comentários e player. Usa Grid e media queries; as opções de nota têm inputs reais e indicador de foco. Mantém classes `.star-option`, `.filled` e seletores dos painéis esperados pelo JavaScript.

**Arquivos CSS legados**:

- `profile_style.css`: arranjo antigo de quatro blocos em torno do avatar, gradientes/sombras e modais; já não é carregado na V2.
- `rewind_style.css`: antigo fundo com capa e centralização de body/overflow. O posicionamento global conflitava com o novo cabeçalho, motivo da substituição.
- `style.css`: estilo básico de família de fontes; arquivo residual.

A atualização V3 substitui o conteúdo de `reviews.css` mantendo o mesmo nome. Um navegador que conserva o CSS antigo junto do HTML novo pode deixar a página desalinhada; recarregar com Ctrl+F5 e conferir `findstatic`/o caminho do CSS corrige o diagnóstico. Em uma versão de produção, usar arquivos com hash de conteúdo em vez de depender de recarga manual.

### 13.4 `spotify_app/static/Spotify_app/js/profile_edit.js`

A função imediatamente invocada (IIFE) mantém as variáveis privadas. Encontra formulários com `data-edit-form`, obtém o dialog, campo, token CSRF, contador e botão. Guarda o último valor salvo.

- Quando o botão de edição é acionado, repõe o valor salvo, limpa erros, atualiza contador, abre `dialog.showModal()` e coloca foco no campo.
- `input` atualiza contador; cancelar fecha sem enviar mudança.
- `submit` previne submissão padrão, desativa botão, chama `fetch()` com JSON, credenciais same-origin e cabeçalho `X-CSRFToken`.
- Verifica resposta HTTP e `data.success`. Se falhar, mantém o modal e mostra erro.
- Em sucesso, atualiza o elemento de texto com `textContent`, fecha o modal e mostra indicação de estado temporária.
- `finally` reabilita o botão para não ficar bloqueado em caso de falha.

`main.js` está vazio na versão analisada. O JavaScript da reprodução/estrelas reside em `reviews/static/reviews/player.js` (descrito antes). Não há framework React, Vue ou Node como dependência de execução.

## 14. Rotas e contratos HTTP (referência)

A primeira coluna mostra caminhos canônicos na raiz; as rotas do `spotify_app` também existem sob `/spotify/` devido à inclusão dupla pelo roteador principal.

| Caminho | Nome da rota / view | Método no fluxo | Entrada e resposta |
|---|---|---|---|
| `/` | home / home | GET | 302 login |
| `/login/` | login / spotify_login | GET | HTML com auth_url |
| `/spotify/callback/` | callback / callback | GET | code/error; grava sessão, 302 |
| `/rewind/` | rewind / rewind | GET | HTML Top Tracks; sessão requerida |
| `/profile/` | profile / profile | GET | HTML de perfil; sessão requerida |
| `/logout/` | logout / logout | GET no link atual | Remove ID Spotify na sessão, 302 |
| `/test/` | test / test_view | GET | Texto de diagnóstico |
| `/update-bio/` | update_bio | POST JSON | bio; JsonResponse com success/bio ou error |
| `/update-rewind-title/` | update_rewind_title | POST JSON | title; JsonResponse com success/title ou error |
| `/update-rewind-items/` | update_rewind_items | POST JSON | title/items; substitui curadoria do usuário |
| `/api/search-tracks/?q=...` | search_tracks | GET | Busca legada track-only; JSON |
| `/login-alt/` | login_alt | GET | Template alternativo ausente |
| `/register/` | register / register_user | GET/POST | Cadastro Django local parcial |
| `/dashboard/` | dashboard | GET | Requer SpotifyUser, template ausente |
| `/settings/` | settings / user_settings | GET | Requer SpotifyUser, template ausente |
| `/avaliacoes/` | reviews:index / index | GET | q/type/offset; HTML busca/ranking/diário |
| `/avaliacoes/<kind>/<spotify_id>/` | reviews:detail / item_detail | GET/POST | HTML detalhe ou formulário; POST válido redireciona |
| `/admin/` | Django admin | Fluxo admin | Administração, autenticação Django própria |
| `/clear-all-cache/` | clear_all_cache | GET no uso atual | Limpa cache em memória; legado a proteger |

Os métodos indicados como "no fluxo" nem sempre são impostos por decorators nas rotas legadas. As views de reviews e os endpoints de escrita/busca têm restrições explícitas. Respostas legadas que retornam `success: False` nem sempre usam códigos HTTP de erro específicos; é oportunidade de padronização.

## 15. Administração e testes: arquivos finais do app reviews

### 15.1 `reviews/admin.py`

Registra MusicItem e Review no Django Admin com `@admin.register(...)`.

- MusicItemAdmin exibe título, tipo e ID, permite busca por título/ID e filtro por tipo.
- ReviewAdmin exibe item, usuário, rating e data de atualização, com filtros de rating/tipo e busca por título/comentário.

A interface admin usa permissões de usuários Django; login Spotify não concede acesso administrativo automaticamente. O app não cria superusuário por conta própria.

### 15.2 `reviews/tests.py`

Cria dados fictícios para SpotifyUser/Review, usa Django TestCase/Client, `unittest.mock.patch` para evitar chamadas reais e um banco de testes separado. O Client foi configurado com `enforce_csrf_checks=True` para incluir teste de proteção CSRF.

A função `sample()` monta metadados fictícios normalizados. `setUp()` cria dois usuários de teste, grava a sessão de um usuário e configura a URL de detalhe. `token()` faz uma requisição GET e recupera o cookie CSRF. A classe `ReviewTests` contém os 11 casos:

| Método | O que garante |
|---|---|
| `test_logged_out_redirect` | Visitante sem sessão é redirecionado para login |
| `test_search_three_types` | Busca envia tipo track, album e artist corretamente ao serviço e apresenta o resultado |
| `test_rating_create_edit_average` | Publica nota, altera a própria avaliação, não altera a de outro usuário e calcula média |
| `test_invalid_rating_and_csrf` | POST sem CSRF recebe 403; nota acima de 5 e comentário de 3001 caracteres são rejeitados |
| `test_album_and_artist_rating` | É possível avaliar álbuns e artistas, não apenas faixas |
| `test_database_constraints` | O banco rejeita uma avaliação duplicada e rating fora da faixa |
| `test_invalid_item_kind` | Tipo inválido retorna 404 sem consultar o Spotify |
| `test_search_error` | Falha de reconexão gera mensagem amigável |
| `test_rewind_without_deprecated_fields` | Rewind não depende de audio_features ou popularity; exibe a lista e botão Avaliar |
| `test_login_identity_and_oauth` | Tela contém o login e a URL OAuth fornecida pelo mock; carrega o CSS comum |
| `test_profile_shows_real_reviews_and_edit_forms` | Perfil mostra valor real do banco de testes, inclui CSRF e persiste bio/título |

O PR #1 possuía os nove primeiros testes. V2 acrescentou os dois últimos. V3 preserva os onze. A execução na cópia de testes retornou OK, system check sem problemas e migrations sem alterações pendentes. Os testes de navegador usando fixtures fictícias também navegaram pelo desktop/celular, filtros, criação/edição e painel da reprodução.

Isso **não comprova** a autenticação real, a disponibilidade das APIs para qualquer conta, reprodução completa ou eventos do Spotify em todos os navegadores. Esses pontos precisam de teste manual com a conta Spotify devidamente autorizada.

## 16. Segurança, privacidade, integridade e limitações

### 16.1 O que já foi implementado

- Configuração sensível fora do código e arquivos locais no gitignore.
- Sessão identifica o SpotifyUser utilizado pela view.
- Proteção CSRF do middleware em operações POST e envio de token nos formulários.
- Validação do tipo/ID, escolhas de nota, comentário e limites de bio/título.
- Restrições de unicidade e nota no banco.
- Transação atômica de publicação da avaliação.
- ORM para consultas parametrizadas e escape padrão do template.
- Texto no DOM atualizado via textContent para bio/título.
- Dados de capa e áudio mantidos no serviço externo; não há armazenamento dos arquivos musicais.
- Links Spotify em metadata; a reprodução usa Embed oficial.

### 16.2 Pontos técnicos a melhorar antes de produção

| Prioridade | Ponto | Próximo passo |
|---|---|---|
| Alta | OAuth state / sessão | Gerar e vincular state à sessão e validar no callback; rotacionar sessão no login |
| Alta | Tokens armazenados em texto no banco | Proteger/criptografar em repouso; revisar cache e permissões; evitar exportar logs/banco com tokens |
| Alta | Expiração diferente entre apps | Reutilizar serviço de refresh e tratar revogação com fluxo consistente |
| Alta | Rota de cache acessível | Remover ou exigir autenticação administrativa, método apropriado e CSRF |
| Alta | Logout via GET e sem revogação/limpeza completa | Usar POST protegido e definir política de desconexão e dados |
| Média | Curadoria apaga e recria sem transação | Validar toda a lista antes e gravar atomicamente |
| Média | Login local e páginas incompletas | Remover rotas não suportadas ou implementar a ligação com Spotify de forma segura |
| Média | Erros da API legada | Padronizar status HTTP e mensagens sem expor detalhes internos |
| Média | Ausência de moderação, exclusão e gerenciamento de avaliações | Definir política e controles antes de abrir à comunidade |
| Média | Testes específicos de OAuth e refresh | Acrescentar testes de state, token expirado, revogação, concorrência e falhas de rede |
| Média | Dependência de APIs e recursos externos | Tratar limites, timeouts, cache apropriado, backups; adicionar modo demo reproduzível |
| Média | Assets estáticos | Versionar cache por hash, usar pipeline de estáticos e revisar dependências CDN |
| Média | Deployment | HTTPS, hosts permitidos, cookies seguros, DEBUG=False, logging seguro, banco e monitoramento |

O acesso do Spotify depende do modo do aplicativo, contas autorizadas, requisitos e disponibilidade dos endpoints. Consulte as regras e termos vigentes no [Spotify for Developers](https://developer.spotify.com/documentation/web-api) antes de publicar uma plataforma pública. O projeto atualmente não foi desenhado para operar como um serviço comercial de reprodução independente.

## 17. Perguntas que ajudam a entender e apresentar o projeto

**Onde está o back-end?** Em `Meu_proj_Django/spotify_app/` (login, retrospectiva, perfil) e `Meu_proj_Django/reviews/` (catálogo, avaliações). A configuração do servidor está em `Proj_Django/`.

**Onde está o banco?** No arquivo local `Meu_proj_Django/db.sqlite3` quando SQLite está habilitado. O modelo Python define a estrutura; a migration aplica mudanças; o ORM executa consultas.

**Onde está o front-end?** Nos templates HTML e arquivos CSS/JS dos apps. O HTML recebe as variáveis das views; CSS define a identidade; JS controla ações pontuais.

**Como uma música é encontrada?** Um GET envia q e type, a view valida, a camada Spotify chama a API, normaliza os metadados e o Django renderiza cartões. Não há um catálogo musical completo salvo na máquina.

**Como se calcula a nota?** O usuário envia um inteiro e comentário; o Django valida/grava a avaliação associada ao item e autor. `Avg` e `Count` calculam a média e a quantidade de avaliações.

**Por que dois apps em vez de uma pasta enorme?** Separando retrospectiva/autenticação e avaliações fica mais fácil manter, testar e evoluir cada responsabilidade sem misturar consultas, formulários e dados.

**O que diferencia o projeto de um simples CRUD?** Além de criação e atualização de avaliações, integra um provedor externo por OAuth, manipula sessão, consulta uma API REST, normaliza dados de três tipos, calcula agregações, aproveita restrições do banco e incorpora um player com eventos de interface.

**Que limitações reconhecer em uma entrevista?** Hoje o login Spotify é o fluxo suportado; não há deployment público, o refresh ainda é parcial, os tokens exigem proteção adicional para produção e a reprodução pode ser restrita pelo Spotify.

## 18. Referências técnicas

A [referência de API gerada das docstrings](REFERENCIA_API.md) complementa os detalhes abaixo. As [decisões de comentários e legibilidade](DECISOES_E_ESTILO.md) registram as mudanças não funcionais desta revisão.

- [Django 5.2: documentação oficial](https://docs.djangoproject.com/en/5.2/)
- [Django: models](https://docs.djangoproject.com/en/5.2/topics/db/models/)
- [Django: queries e agregações](https://docs.djangoproject.com/en/5.2/topics/db/aggregation/)
- [Django: ModelForms](https://docs.djangoproject.com/en/5.2/topics/forms/modelforms/)
- [Django: sessões](https://docs.djangoproject.com/en/5.2/topics/http/sessions/)
- [Django: proteção CSRF](https://docs.djangoproject.com/en/5.2/ref/csrf/)
- [Django: testes](https://docs.djangoproject.com/en/5.2/topics/testing/)
- [Spotipy: documentação](https://spotipy.readthedocs.io/)
- [Spotify Web API](https://developer.spotify.com/documentation/web-api)
- [Spotify: Authorization Code Flow](https://developer.spotify.com/documentation/web-api/tutorials/code-flow)
- [Spotify: Search](https://developer.spotify.com/documentation/web-api/reference/search)
- [Spotify: Embeds / iFrame API](https://developer.spotify.com/documentation/embeds)
- [Git: documentação](https://git-scm.com/doc)

Veja o [Guia de desenvolvimento](GUIA_DESENVOLVIMENTO.md) para instalação, comandos, testes e publicação. A documentação deve acompanhar o código a cada nova versão, especialmente quando módulos, URLs, modelos e limites do provedor mudarem.
