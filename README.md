<div align="center">

<img src="docs/banner.svg" alt="Rewind Spotify" width="100%">

### Sua retrospectiva, descoberta musical e diário de avaliações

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

O **Rewind** é uma aplicação web feita com Django que transforma os dados da sua conta Spotify em um diário musical. Consulte suas faixas em destaque, pesquise músicas, álbuns e artistas e registre suas avaliações.

> [!NOTE]
> Projeto de portfólio com foco em **back-end**: autenticação OAuth 2.0, consumo de API REST, modelagem relacional e testes automatizados.

## ✨ Funcionalidades

|  | Funcionalidade | O que faz |
|:---:|---|---|
| 🎵 | **Login com Spotify** | Autenticação OAuth 2.0 sem receber a senha Spotify |
| 👤 | **Perfil** | Informações da conta e acesso às avaliações |
| ⏪ | **Rewind** | Até 50 faixas em destaque dos últimos meses |
| 🔎 | **Busca musical** | Pesquisa por músicas, álbuns e artistas |
| ⭐ | **Avaliações** | Notas de 1 a 5 estrelas, comentários e edição da própria avaliação |
| 🏆 | **Ranking** | Média das notas e histórico pessoal |
| ▶️ | **Ouvir e avaliar** | Player oficial incorporado e opção de avaliar após ouvir |

> A lista Rewind segue o ranking retornado pelo Spotify. As notas da comunidade são calculadas a partir das avaliações armazenadas no projeto.

## 📚 Documentação

A documentação é separada por público e profundidade:

| Nível | Conteúdo |
|:---:|---|
| 1️⃣ | [Manual do usuário](docs/MANUAL_USUARIO.md): como navegar, ouvir e avaliar |
| 2️⃣ | [Visão técnica](docs/VISAO_TECNICA.md), [arquitetura completa](docs/ARQUITETURA.md) e [guia de desenvolvimento](docs/GUIA_DESENVOLVIMENTO.md) |
| 3️⃣ | [Referência de API](docs/REFERENCIA_API.md) gerada a partir das docstrings |
| 4️⃣ | Comentários de decisão no código, com [exemplos e justificativas](docs/DECISOES_E_ESTILO.md) |
| 5️⃣ | Código autodocumentado e [convenções de legibilidade](docs/DECISOES_E_ESTILO.md) |

[Índice da documentação](docs/README.md) · [Guia das avaliações](docs/avaliacoes.md)

Para atualizar a referência Python após editar docstrings, execute na raiz:

```bash
python scripts/generate_api_docs.py
```

O gerador analisa os arquivos-fonte sem iniciar Django ou consultar o Spotify. A documentação inclui a V3 de testes; consulte a branch atual para verificar quais mudanças já foram publicadas.

## 📌 Destaques técnicos

| | |
|---|---|
| 🔐 **OAuth 2.0** | Fluxo *authorization code* com um provedor real, usando Spotipy |
| ⏱️ **Tokens** | Verificação de validade e renovação do token no serviço de avaliações |
| 🗄️ **Modelagem** | Django ORM, migrations, relações e restrições de unicidade e nota |
| 🧩 **Server-side** | Rotas, views e templates renderizados no servidor, com sessões de duração configurável |
| 🔑 **Configuração segura** | Separação da configuração e segredos com `.env.example` versionado |
| 🐘 **Banco flexível** | SQLite por padrão, PostgreSQL opcional por configuração |

## 🔄 Fluxo de autenticação

```mermaid
sequenceDiagram
    autonumber
    actor U as Usuário (navegador)
    participant A as Rewind (Django)
    participant S as Spotify

    U->>A: Abre a página de login
    A-->>U: Renderiza o botão com a URL de autorização
    U->>S: Abre a página de autorização
    S-->>U: Exibe a tela de login e consentimento
    U->>S: Faz login e autoriza o acesso
    S-->>U: Redireciona o navegador para /spotify/callback/ com um code
    U->>A: Acessa o callback com o code
    A->>S: Troca o code (com Client ID e Client Secret) por access token e refresh token
    S-->>A: Retorna os tokens
    A->>S: Chama a API com o access token
    S-->>A: Retorna os dados do usuário
    A->>A: Persiste SpotifyUser e sessão
    A-->>U: Redireciona ao perfil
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
│   ├── reviews/          # busca, avaliações, player, testes
│   ├── manage.py
│   └── .env.example      # modelo das variáveis de ambiente
├── docs/
│   ├── banner.svg
│   ├── avaliacoes.md
│   ├── ARQUITETURA.md
│   └── GUIA_DESENVOLVIMENTO.md
├── requirements.txt
└── README.md
```

## 🚀 Como rodar localmente

### Pré-requisitos

- [Python](https://www.python.org/downloads/) 3.10 ou superior (3.12 recomendado).
- [Git](https://git-scm.com/downloads).
- Uma conta **Spotify Premium** para criar/utilizar seu aplicativo de desenvolvimento na modalidade Personal. Confira os [requisitos oficiais](https://developer.spotify.com/personal/documentation/web-api/concepts/access-tiers).
- Um terminal: PowerShell no Windows ou terminal no Linux/macOS.

Não é necessário instalar PostgreSQL para testar: o projeto usa SQLite por padrão.

### 1️⃣ Crie um aplicativo no Spotify

Cada pessoa que executar o projeto na própria máquina deve configurar suas próprias credenciais. Não use as credenciais de outro desenvolvedor.

1. Entre no [Spotify for Developers Dashboard](https://developer.spotify.com/dashboard) com sua conta Spotify.
2. Clique em **Create app**.
3. Preencha o nome (por exemplo, `Rewind Local`) e uma descrição.
4. Em **Redirect URIs**, adicione exatamente:

   ```text
   http://127.0.0.1:8000/spotify/callback/
   ```

5. Se houver seleção de APIs, escolha **Web API**. Leia os termos e salve.
6. Nas configurações do app, copie o **Client ID** e clique em **View client secret** para obter o **Client Secret**.
7. Se for conectar uma conta Spotify diferente da proprietária do app, cadastre o e-mail dessa conta em **User Management**, respeitando os limites de acesso.

O endereço de retorno deve corresponder caractere por caractere ao do projeto, incluindo a porta e a barra final. Use `127.0.0.1`, não `localhost`. Veja o [guia oficial de criação de apps](https://developer.spotify.com/personal/documentation/web-api/concepts/apps) e as [regras de redirect URI](https://developer.spotify.com/personal/documentation/web-api/concepts/redirect_uri).

### 2️⃣ Clone o repositório

Abra o terminal, escolha onde guardar o projeto e execute:

```bash
git clone https://github.com/setelucas/Rewind_Spotify.git
cd Rewind_Spotify
```

O `git clone` baixa o código e seu histórico. O `cd` entra na pasta recém-criada.

### 3️⃣ Crie o ambiente e instale as dependências

Escolha os comandos para o seu sistema. Execute na raiz do repositório, onde está o arquivo `requirements.txt`.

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

O ambiente virtual mantém as bibliotecas isoladas. O último comando gera uma chave secreta nova para o Django. Guarde o valor no próximo passo. Copie o arquivo .env.example apenas na primeira instalação; se já tiver um .env preenchido, não o sobrescreva.

### 4️⃣ Configure o arquivo `.env`

Abra o arquivo `Meu_proj_Django/.env` criado no passo anterior usando um editor de texto. Preencha com suas próprias credenciais:

```dotenv
SECRET_KEY=COLE_A_CHAVE_GERADA_NO_PASSO_4
DEBUG=True
ALLOWED_HOSTS=127.0.0.1,localhost
SPOTIFY_CLIENT_ID=SEU_CLIENT_ID
SPOTIFY_CLIENT_SECRET=SEU_CLIENT_SECRET
SPOTIFY_REDIRECT_URI=http://127.0.0.1:8000/spotify/callback/
USE_POSTGRES=False
```

- `SECRET_KEY`: valor gerado pelo Python.
- `SPOTIFY_CLIENT_ID` e `SPOTIFY_CLIENT_SECRET`: valores obtidos no dashboard.
- `SPOTIFY_REDIRECT_URI`: mantenha exatamente o endereço registrado.
- `USE_POSTGRES=False`: utiliza o banco SQLite local.

> [!IMPORTANT]
> Nunca envie o arquivo `.env`, o cache de autenticação ou o banco `db.sqlite3` ao GitHub. Eles podem conter credenciais, tokens e dados pessoais. O `.env.example` é o modelo sem segredos que deve permanecer versionado.

### 5️⃣ Prepare o banco e inicie o site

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

O `migrate` cria as tabelas necessárias no banco local. O `runserver` inicia o servidor Django.

Abra **[http://127.0.0.1:8000/](http://127.0.0.1:8000/)**, clique em conectar com Spotify e autorize sua conta. Para encerrar, pressione Ctrl+C no terminal.

### 6️⃣ Experimente a aplicação

1. Confira seu perfil e abra o Rewind.
2. Acesse **Avaliações** pelo menu ou pelo link no perfil.
3. Pesquise uma música, álbum ou artista.
4. Abra o resultado, escolha uma nota e escreva um comentário.
5. Confira seu histórico e o ranking.

## ✅ Testes

Dentro de `Meu_proj_Django` com o ambiente virtual ativo:

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

A V1 do módulo de avaliações tem nove testes automatizados; V2/V3 incluem onze, validados com respostas simuladas da API. O OAuth e o player reais precisam ser conferidos com sua conta Spotify.

## 🛠️ Se algo não funcionar

| Erro | O que conferir |
|---|---|
| `SECRET_KEY` ausente | O arquivo `.env` existe dentro de Meu_proj_Django e está preenchido? |
| `client_id: Invalid` | Confira o Client ID; feche terminais que tenham credenciais de teste fictícias. |
| Redirect URI inválido | Confira o endereço, a porta 8000 e a barra final no dashboard e no .env. |
| Spotify 401 ou 403 | Reconecte a conta e confira a autorização do app. |
| `no such table` | Execute `manage.py migrate` com o banco local correto. |
| CSS antigo após uma atualização | Recarregue a página com Ctrl+F5. |

## ⚠️ Limitações conhecidas

> [!WARNING]
> **Não há demo pública.** Apps do Spotify no tier *Personal* só aceitam o dono e as contas listadas em *User Management*, com número limitado de usuários. As regras do Spotify (como exigência de conta Premium e endpoints disponíveis) mudam com frequência: consulte a [documentação oficial](https://developer.spotify.com/documentation/web-api).

- Os tokens ficam em texto no banco; proteja a cópia local. Antes de produção, é preciso revisar o OAuth state, criptografia e cache/credenciais.
- O cadastro/login local alternativo e editor completo de curadoria ainda não são fluxos prontos.
- O player incorporado depende da conta e dos eventos disponíveis no Spotify; a avaliação pode ser aberta manualmente.

## 🗺️ Roadmap

- [x] Testes automatizados de avaliações, modelos e rotas
- [ ] Unificar renovação de token e ampliar testes OAuth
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
