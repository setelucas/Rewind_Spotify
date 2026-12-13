<div align="center">

<img src="docs/banner.svg" alt="Rewind Spotify" width="100%">

### Seu resumo musical do Spotify, feito com Django

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-5.2-092E20?logo=django&logoColor=white)
![Spotify](https://img.shields.io/badge/Spotify_Web_API-1DB954?logo=spotify&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-opcional-4169E1?logo=postgresql&logoColor=white)
![Status](https://img.shields.io/badge/status-em_desenvolvimento-F4B400)

[🇧🇷 Português](README.md) · [🇺🇸 English](README.en.md)

</div>

---

## 🎧 Sobre

Aplicação web que autentica o usuário com a conta do Spotify (**OAuth 2.0**) e monta um resumo personalizado do que ele mais ouve, no estilo do *Spotify Wrapped*, com perfil editável e um Rewind customizável.

> [!NOTE]
> Projeto de portfólio com foco em **back end**: autenticação com provedor externo, consumo de API REST, sessões e persistência de dados.

<!--
## 📸 Screenshots

| Login | Perfil | Rewind |
|:---:|:---:|:---:|
| ![Login](docs/screenshots/login.png) | ![Perfil](docs/screenshots/perfil.png) | ![Rewind](docs/screenshots/rewind.png) |
-->

## ✨ Funcionalidades

|  | Funcionalidade | O que faz |
|:---:|---|---|
| 🎵 | **Login com Spotify** | Autenticação via OAuth 2.0, sem o app tocar na senha do usuário |
| 👤 | **Cadastro e login local** | Conta própria da aplicação, além do login com Spotify |
| 🖼️ | **Perfil** | Bio e imagem do usuário |
| ⏪ | **Rewind personalizável** | Título editável e itens escolhidos pelo usuário |
| 🔎 | **Busca** | Pesquisa de conteúdo na API do Spotify |

## 📌 Destaques técnicos

| | |
|---|---|
| 🔐 **OAuth 2.0** | Fluxo *authorization code* com um provedor real, usando Spotipy |
| ⏱️ **Tokens** | Armazenamento dos tokens do usuário e verificação de expiração antes de chamar a API |
| 🗄️ **Modelagem** | Django ORM e migrations (usuário Spotify, itens do Rewind personalizado) |
| 🧩 **Server-side** | Rotas, views e templates renderizados no servidor, com sessões de duração configurável |
| 🔑 **Configuração segura** | Variáveis de ambiente, nenhum segredo no código e `.env.example` versionado |
| 🐘 **Banco flexível** | SQLite por padrão, PostgreSQL opcional por configuração |

## 🔄 Fluxo de autenticação

```mermaid
sequenceDiagram
    autonumber
    actor U as Usuário (navegador)
    participant A as Rewind (Django)
    participant S as Spotify

    U->>A: Clica em "Entrar com Spotify"
    A-->>U: Redireciona o navegador para a página de autorização do Spotify
    U->>S: Abre a página de autorização
    S-->>U: Exibe a tela de login e consentimento
    U->>S: Faz login e autoriza o acesso
    S-->>U: Redireciona o navegador para /spotify/callback/ com um code
    U->>A: Acessa o callback com o code
    A->>S: Troca o code (com Client ID e Client Secret) por access token e refresh token
    S-->>A: Retorna os tokens
    A->>S: Chama a API com o access token
    S-->>A: Retorna os dados do usuário
    A-->>U: Renderiza as páginas
```

## 🧰 Stack

| Camada | Tecnologia |
|---|---|
| Linguagem | ![Python](https://img.shields.io/badge/-Python-3776AB?logo=python&logoColor=white) |
| Framework | ![Django](https://img.shields.io/badge/-Django_5.2-092E20?logo=django&logoColor=white) |
| Integração | ![Spotify](https://img.shields.io/badge/-Spotipy-1DB954?logo=spotify&logoColor=white) |
| Banco de dados | ![SQLite](https://img.shields.io/badge/-SQLite-003B57?logo=sqlite&logoColor=white) ![PostgreSQL](https://img.shields.io/badge/-PostgreSQL-4169E1?logo=postgresql&logoColor=white) |
| Configuração | `django-environ` com arquivo `.env` |
| Front end | ![HTML](https://img.shields.io/badge/-HTML5-E34F26?logo=html5&logoColor=white) ![CSS](https://img.shields.io/badge/-CSS3-1572B6?logo=css3&logoColor=white) ![JavaScript](https://img.shields.io/badge/-JavaScript-F7DF1E?logo=javascript&logoColor=black) |

## 🗂️ Estrutura

```
Rewind_Spotify/
├── Meu_proj_Django/
│   ├── Proj_Django/      # configurações (settings, urls, wsgi/asgi)
│   ├── spotify_app/      # app: models, views, urls, templates, static
│   ├── manage.py
│   └── .env.example      # modelo das variáveis de ambiente
├── docs/
│   └── banner.svg
├── requirements.txt
└── README.md
```

## 🚀 Como rodar localmente

**Pré-requisitos:** Python 3.10+, Git e uma conta no [Spotify for Developers](https://developer.spotify.com/dashboard).

### 1️⃣ Criar o app no Spotify

No dashboard, clique em **Create app** e configure:

- **Redirect URI:** `http://127.0.0.1:8000/spotify/callback/` (exatamente assim, com `127.0.0.1` e a barra final)
- **API:** marque *Web API*
- Em **User Management**, adicione o e-mail da conta Spotify que você vai usar para entrar

### 2️⃣ Clonar e instalar

```bash
git clone https://github.com/setelucas/Rewind_Spotify.git
cd Rewind_Spotify

python -m venv .venv
# Git Bash (Windows):  source .venv/Scripts/activate
# PowerShell:          .venv\Scripts\Activate.ps1
# Linux / macOS:       source .venv/bin/activate

pip install -r requirements.txt
```

### 3️⃣ Configurar as variáveis de ambiente

```bash
cp Meu_proj_Django/.env.example Meu_proj_Django/.env
```

Edite `Meu_proj_Django/.env` e preencha os valores.

<details>
<summary><b>📋 Ver todas as variáveis</b></summary>

<br>

| Variável | Descrição |
|---|---|
| `SECRET_KEY` | Chave secreta do Django. Gere uma com `python -c "import secrets; print(secrets.token_urlsafe(50))"` |
| `DEBUG` | `True` apenas em desenvolvimento |
| `ALLOWED_HOSTS` | Hosts permitidos, separados por vírgula |
| `SPOTIFY_CLIENT_ID` | Client ID do app no Spotify |
| `SPOTIFY_CLIENT_SECRET` | Client Secret do app no Spotify |
| `SPOTIFY_REDIRECT_URI` | Deve ser idêntico ao cadastrado no dashboard |
| `USE_POSTGRES` | `False` (padrão) usa SQLite. Com `True`, defina também `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST` e `DB_PORT` |

</details>

> [!IMPORTANT]
> O `.env` está no `.gitignore` e **nunca deve ser commitado**. Se `SECRET_KEY`, `SPOTIFY_CLIENT_ID` ou `SPOTIFY_CLIENT_SECRET` estiverem vazios, a aplicação para na inicialização com uma mensagem indicando qual falta.

### 4️⃣ Migrar o banco e iniciar

```bash
cd Meu_proj_Django
python manage.py migrate
python manage.py runserver
```

Acesse **http://127.0.0.1:8000/**.

> [!TIP]
> Use `127.0.0.1` (e não `localhost`) para coincidir com o redirect URI cadastrado no Spotify.

## ⚠️ Limitações conhecidas

> [!WARNING]
> **Não há demo pública.** Apps do Spotify no tier *Personal* só aceitam o dono e as contas listadas em *User Management*, com número limitado de usuários. As regras do Spotify (como exigência de conta Premium e endpoints disponíveis) mudam com frequência: consulte a [documentação oficial](https://developer.spotify.com/documentation/web-api).

- Os tokens ficam em texto no banco, o que serve para estudo e uso local. Em produção precisariam ser criptografados.
- Ainda não há testes automatizados.

## 🗺️ Roadmap

- [ ] Testes automatizados (views, models e renovação do token)
- [ ] Modo demo com dados fictícios, sem depender do Spotify
- [ ] Dockerfile e Docker Compose
- [ ] CI com GitHub Actions
- [ ] Criptografia dos tokens em repouso
- [ ] Deploy

---

<div align="center">

Feito por [@setelucas](https://github.com/setelucas)

<sub>Projeto independente, sem afiliação com o Spotify.</sub>

</div>
