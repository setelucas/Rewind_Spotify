<div align="center">

<img src="docs/banner.svg" alt="Rewind Spotify" width="100%">

### Your Spotify listening recap, built with Django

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

A web application that signs users in with their Spotify account (**OAuth 2.0**) and builds a personalized summary of what they listen to most, in the style of *Spotify Wrapped*, with an editable profile and a customizable Rewind.

> [!NOTE]
> A **back-end-focused** portfolio project: third-party authentication, REST API consumption, sessions and data persistence.

<!--
## 📸 Screenshots

| Login | Profile | Rewind |
|:---:|:---:|:---:|
| ![Login](docs/screenshots/login.png) | ![Profile](docs/screenshots/profile.png) | ![Rewind](docs/screenshots/rewind.png) |
-->

## ✨ Features

|  | Feature | What it does |
|:---:|---|---|
| 🎵 | **Sign in with Spotify** | OAuth 2.0 authentication, so the app never touches the user's password |
| 👤 | **Local sign-up and login** | The app's own accounts, alongside Spotify login |
| 🖼️ | **Profile** | User bio and image |
| ⏪ | **Customizable Rewind** | Editable title and user-selected items |
| 🔎 | **Search** | Content search through the Spotify API |

## 📌 Technical highlights

| | |
|---|---|
| 🔐 **OAuth 2.0** | *Authorization code* flow with a real provider, using Spotipy |
| ⏱️ **Tokens** | Stores the user's tokens and checks expiration before calling the API |
| 🗄️ **Data modeling** | Django ORM and migrations (Spotify user, custom Rewind items) |
| 🧩 **Server-side** | Routes, views and server-rendered templates, with configurable session lifetime |
| 🔑 **Safe configuration** | Environment variables, no secrets in the code and a versioned `.env.example` |
| 🐘 **Flexible database** | SQLite by default, optional PostgreSQL through configuration |

## 🔄 Authentication flow

```mermaid
sequenceDiagram
    autonumber
    actor U as User (browser)
    participant A as Rewind (Django)
    participant S as Spotify

    U->>A: Clicks "Sign in with Spotify"
    A-->>U: Redirects the browser to Spotify's authorization page
    U->>S: Opens the authorization page
    S-->>U: Shows the login and consent screen
    U->>S: Logs in and grants access
    S-->>U: Redirects the browser to /spotify/callback/ with a code
    U->>A: Requests the callback with the code
    A->>S: Exchanges the code (with Client ID and Client Secret) for access and refresh tokens
    S-->>A: Returns the tokens
    A->>S: Calls the API with the access token
    S-->>A: Returns the user data
    A-->>U: Renders the pages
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
│   ├── manage.py
│   └── .env.example      # environment variable template
├── docs/
│   └── banner.svg
├── requirements.txt
└── README.md
```

## 🚀 Running locally

**Prerequisites:** Python 3.10+, Git and an account on the [Spotify for Developers](https://developer.spotify.com/dashboard) dashboard.

### 1️⃣ Create the Spotify app

In the dashboard, click **Create app** and set:

- **Redirect URI:** `http://127.0.0.1:8000/spotify/callback/` (exactly as written, with `127.0.0.1` and the trailing slash)
- **API:** check *Web API*
- Under **User Management**, add the email of the Spotify account you will sign in with

### 2️⃣ Clone and install

```bash
git clone https://github.com/setelucas/Rewind_Spotify.git
cd Rewind_Spotify

python -m venv .venv
# Git Bash (Windows):  source .venv/Scripts/activate
# PowerShell:          .venv\Scripts\Activate.ps1
# Linux / macOS:       source .venv/bin/activate

pip install -r requirements.txt
```

### 3️⃣ Configure environment variables

```bash
cp Meu_proj_Django/.env.example Meu_proj_Django/.env
```

Edit `Meu_proj_Django/.env` and fill in the values.

<details>
<summary><b>📋 See all variables</b></summary>

<br>

| Variable | Description |
|---|---|
| `SECRET_KEY` | Django secret key. Generate one with `python -c "import secrets; print(secrets.token_urlsafe(50))"` |
| `DEBUG` | `True` for development only |
| `ALLOWED_HOSTS` | Allowed hosts, comma-separated |
| `SPOTIFY_CLIENT_ID` | Client ID of your Spotify app |
| `SPOTIFY_CLIENT_SECRET` | Client Secret of your Spotify app |
| `SPOTIFY_REDIRECT_URI` | Must be identical to the one registered in the dashboard |
| `USE_POSTGRES` | `False` (default) uses SQLite. With `True`, also set `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST` and `DB_PORT` |

</details>

> [!IMPORTANT]
> The `.env` file is in `.gitignore` and **must never be committed**. If `SECRET_KEY`, `SPOTIFY_CLIENT_ID` or `SPOTIFY_CLIENT_SECRET` are empty, the app stops at startup with a message naming the missing one.

### 4️⃣ Migrate the database and start the server

```bash
cd Meu_proj_Django
python manage.py migrate
python manage.py runserver
```

Open **http://127.0.0.1:8000/**.

> [!TIP]
> Use `127.0.0.1` (not `localhost`) so it matches the redirect URI registered with Spotify.

## ⚠️ Known limitations

> [!WARNING]
> **There is no public demo.** Spotify apps on the *Personal* tier only accept the owner and the accounts listed under *User Management*, up to a limited number of users. Spotify's rules (such as a Premium requirement and which endpoints are available) change often: check the [official documentation](https://developer.spotify.com/documentation/web-api).

- Tokens are stored as plain text in the database, which is fine for study and local use. In production they would need to be encrypted.
- There are no automated tests yet.

## 🗺️ Roadmap

- [ ] Automated tests (views, models and the token refresh flow)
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
