<div align="center">

<img src="docs/banner.svg" alt="Rewind Spotify" width="100%">

### Your listening recap, music discovery and review diary

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-5.2-092E20?logo=django&logoColor=white)
![Spotify](https://img.shields.io/badge/Spotify_Web_API-1DB954?logo=spotify&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-optional-4169E1?logo=postgresql&logoColor=white)
![Status](https://img.shields.io/badge/status-in_development-F4B400)

[🇧🇷 Português](README.md) · [🇺🇸 English](README.en.md)

</div>

---

## 🎧 About

**Rewind** is a Django web application that turns Spotify account data into a personal music diary. Explore your top tracks, search for tracks, albums and artists, and record your reviews.

> [!NOTE]
> A **back-end-focused** portfolio project: OAuth 2.0 authentication, REST API integration, relational data modeling, and automated testing.

## ✨ Features

|  | Feature | What it does |
|:---:|---|---|
| 🎵 | **Spotify sign-in** | OAuth 2.0 without handling the user's Spotify password |
| 👤 | **Profile** | Account information and access to reviews |
| ⏪ | **Rewind** | Up to 50 top tracks from recent months |
| 🔎 | **Music search** | Search for tracks, albums and artists |
| ⭐ | **Reviews** | 1–5 stars, comments and editing your own review |
| 🏆 | **Ranking** | Community rating averages and personal review history |
| ▶️ | **Listen and rate** | Official embedded player and rating after listening |

> Rewind follows the ranking provided by Spotify. Community ratings are calculated from reviews stored in this application.

## 📚 Documentation

Documentation is organized by audience and level:

| Level | Content |
|:---:|---|
| 1️⃣ | [User manual](docs/MANUAL_USUARIO.md): navigation, playback and ratings |
| 2️⃣ | [Technical overview](docs/VISAO_TECNICA.md), [detailed architecture](docs/ARQUITETURA.md), and [development guide](docs/GUIA_DESENVOLVIMENTO.md) |
| 3️⃣ | [API reference](docs/REFERENCIA_API.md) generated from Python docstrings |
| 4️⃣ | Rationale in inline code comments; [decisions and examples](docs/DECISOES_E_ESTILO.md) |
| 5️⃣ | Self-documenting code and [readability conventions](docs/DECISOES_E_ESTILO.md) |

[Documentation index](docs/README.md) · [Reviews guide](docs/avaliacoes.md). Guides are written in Portuguese.

To regenerate the Python reference after editing docstrings, run from the repository root:

```bash
python scripts/generate_api_docs.py
```

The generator statically analyzes source files without starting Django or contacting Spotify. Documentation includes the V3 test version; check the current branch for released changes.

## 📌 Technical highlights

| | |
|---|---|
| 🔐 **OAuth 2.0** | *Authorization code* flow with a real provider, using Spotipy |
| ⏱️ **Tokens** | Checks token expiration; the reviews service supports token refresh |
| 🗄️ **Data modeling** | Django ORM, migrations, relationships and rating/uniqueness constraints |
| 🧩 **Server-side** | Routes, views and server-rendered templates, with configurable session lifetime |
| 🔑 **Safe configuration** | Environment-based configuration and a versioned `.env.example` |
| 🐘 **Flexible database** | SQLite by default, optional PostgreSQL through configuration |

## 🔄 Authentication flow

```mermaid
sequenceDiagram
    autonumber
    actor U as User (browser)
    participant A as Rewind (Django)
    participant S as Spotify

    U->>A: Opens the login page
    A-->>U: Renders the button with the authorization URL
    U->>S: Opens the authorization page
    S-->>U: Shows the login and consent screen
    U->>S: Logs in and grants access
    S-->>U: Redirects the browser to /spotify/callback/ with a code
    U->>A: Requests the callback with the code
    A->>S: Exchanges the code (with Client ID and Client Secret) for access and refresh tokens
    S-->>A: Returns the tokens
    A->>S: Calls the API with the access token
    S-->>A: Returns the user data
    A->>A: Persists SpotifyUser and session
    A-->>U: Redirects to the profile
```

## 🧰 Stack

| Layer | Technology |
|---|---|
| Language | ![Python](https://img.shields.io/badge/-Python-3776AB?logo=python&logoColor=white) |
| Framework | ![Django](https://img.shields.io/badge/-Django_5.2-092E20?logo=django&logoColor=white) |
| Integration | ![Spotify](https://img.shields.io/badge/-Spotipy-1DB954?logo=spotify&logoColor=white) |
| Database | ![SQLite](https://img.shields.io/badge/-SQLite-003B57?logo=sqlite&logoColor=white) ![PostgreSQL](https://img.shields.io/badge/-PostgreSQL-4169E1?logo=postgresql&logoColor=white) |
| Configuration | `django-environ` with a `.env` file |
| Front end | ![HTML](https://img.shields.io/badge/-HTML5-E34F26?logo=html5&logoColor=white) ![CSS](https://img.shields.io/badge/-CSS3-1572B6?logo=css3&logoColor=white) ![JavaScript](https://img.shields.io/badge/-JavaScript-F7DF1E?logo=javascript&logoColor=black) |

## 🗂️ Structure

```
Rewind_Spotify/
├── Meu_proj_Django/
│   ├── Proj_Django/      # settings, urls, wsgi/asgi
│   ├── spotify_app/      # app: models, views, urls, templates, static
│   ├── reviews/          # search, ratings, player, tests
│   ├── manage.py
│   └── .env.example      # environment variable template
├── docs/
│   ├── banner.svg
│   ├── avaliacoes.md
│   ├── ARQUITETURA.md
│   └── GUIA_DESENVOLVIMENTO.md
├── requirements.txt
└── README.md
```

## 🚀 Running locally

### Prerequisites

- [Python](https://www.python.org/downloads/) 3.10 or later (3.12 recommended).
- [Git](https://git-scm.com/downloads).
- A **Spotify Premium** account to create/use a Personal developer app. See the [official access requirements](https://developer.spotify.com/personal/documentation/web-api/concepts/access-tiers).
- A terminal: PowerShell on Windows or a terminal on Linux/macOS.

PostgreSQL is not required for local testing. The application uses SQLite by default.

### 1️⃣ Create a Spotify developer app

Anyone running the project locally should configure their own credentials. Do not reuse another developer's credentials.

1. Sign in to the [Spotify for Developers Dashboard](https://developer.spotify.com/dashboard).
2. Select **Create app**.
3. Set a name (for example, `Rewind Local`) and description.
4. Add this exact **Redirect URI**:

   ```text
   http://127.0.0.1:8000/spotify/callback/
   ```

5. If asked to select APIs, choose **Web API**. Review the terms and save.
6. In the app settings, copy the **Client ID**, then select **View client secret** to retrieve the **Client Secret**.
7. If using a different Spotify account from the app owner, add that account's email in **User Management**, within Spotify's access limits.

The callback address must match exactly, including the port and trailing slash. Use `127.0.0.1`, not `localhost`. See Spotify's [app creation guide](https://developer.spotify.com/personal/documentation/web-api/concepts/apps) and [redirect URI requirements](https://developer.spotify.com/personal/documentation/web-api/concepts/redirect_uri).

### 2️⃣ Clone the repository

Open your terminal, choose a location for the project, and run:

```bash
git clone https://github.com/setelucas/Rewind_Spotify.git
cd Rewind_Spotify
```

`git clone` downloads the code and history. `cd` enters the new directory.

### 3️⃣ Create an environment and install dependencies

Choose the commands for your operating system. Run them from the repository root where `requirements.txt` is located.

**Windows (PowerShell)**

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item Meu_proj_Django\.env.example Meu_proj_Django\.env
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(50))"
```

**Linux/macOS**

```bash
python3 -m venv .venv
./.venv/bin/python -m pip install -r requirements.txt
cp Meu_proj_Django/.env.example Meu_proj_Django/.env
./.venv/bin/python -c "import secrets; print(secrets.token_urlsafe(50))"
```

The virtual environment isolates dependencies. The final command generates a new Django secret key to use in the next step. Copy .env.example only during initial setup; do not overwrite an existing configured .env.

### 4️⃣ Configure `.env`

Open the `Meu_proj_Django/.env` file created in the previous step and supply your own credentials:

```dotenv
SECRET_KEY=PASTE_THE_KEY_GENERATED_IN_STEP_4
DEBUG=True
ALLOWED_HOSTS=127.0.0.1,localhost
SPOTIFY_CLIENT_ID=YOUR_CLIENT_ID
SPOTIFY_CLIENT_SECRET=YOUR_CLIENT_SECRET
SPOTIFY_REDIRECT_URI=http://127.0.0.1:8000/spotify/callback/
USE_POSTGRES=False
```

- `SECRET_KEY`: the key generated by Python.
- `SPOTIFY_CLIENT_ID` and `SPOTIFY_CLIENT_SECRET`: your dashboard credentials.
- `SPOTIFY_REDIRECT_URI`: must match the registered callback exactly.
- `USE_POSTGRES=False`: use the local SQLite database.

> [!IMPORTANT]
> Never commit `.env`, authentication cache files, or `db.sqlite3`. They may contain credentials, tokens, and personal data. Keep only the secret-free `.env.example` template under version control.

### 5️⃣ Prepare the database and start the site

**Windows (PowerShell)**

```powershell
cd Meu_proj_Django
..\.venv\Scripts\python.exe manage.py migrate
..\.venv\Scripts\python.exe manage.py runserver
```

**Linux/macOS**

```bash
cd Meu_proj_Django
../.venv/bin/python manage.py migrate
../.venv/bin/python manage.py runserver
```

`migrate` creates the required database tables. `runserver` starts the local Django server.

Open **[http://127.0.0.1:8000/](http://127.0.0.1:8000/)**, connect with Spotify, and authorize your account. Press Ctrl+C in the terminal to stop the server.

### 6️⃣ Try the application

1. Check your profile and open Rewind.
2. Open **Avaliações** (Reviews) from the navigation or profile link.
3. Search for a track, album, or artist.
4. Open a result, choose a rating, and write an opinion.
5. View your history and community ranking.

## ✅ Tests

From `Meu_proj_Django`, with the virtual environment active:

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

The initial reviews module has nine automated tests; V2/V3 include eleven, verified with mocked API responses. Real OAuth and playback still require validation with your Spotify account.

## 🛠️ Troubleshooting

| Error | What to check |
|---|---|
| Missing `SECRET_KEY` | Is `.env` present and populated inside Meu_proj_Django? |
| `client_id: Invalid` | Check your Client ID; close terminals containing dummy test credentials. |
| Invalid redirect URI | Confirm the address, port 8000, and trailing slash in the dashboard and .env. |
| Spotify 401 or 403 | Reconnect and check the app/account authorization. |
| `no such table` | Run `manage.py migrate` against the correct local database. |
| Old CSS after an update | Refresh with Ctrl+F5. |

## ⚠️ Known limitations

> [!WARNING]
> **There is no public demo.** Spotify apps on the *Personal* tier only accept the owner and the accounts listed under *User Management*, up to a limited number of users. Spotify's rules (such as a Premium requirement and which endpoints are available) change often: check the [official documentation](https://developer.spotify.com/documentation/web-api).

- Tokens are stored as plain text in the database; protect the local copy. OAuth state, encryption, and token caching need a production security review.
- Alternate local sign-up/login and the complete custom curation editor are not finished workflows.
- Embedded playback depends on Spotify account and player event availability; the user can always open the review form manually.

## 🗺️ Roadmap

- [x] Automated reviews, model and route tests
- [ ] Centralize token refresh and expand OAuth tests
- [ ] Demo mode with fake data, independent of Spotify
- [ ] Dockerfile and Docker Compose
- [ ] CI with GitHub Actions
- [ ] Encryption of tokens at rest
- [ ] Deployment

---

<div align="center">

Built by [@setelucas](https://github.com/setelucas)

<sub>Independent project, not affiliated with Spotify.</sub>

</div>
