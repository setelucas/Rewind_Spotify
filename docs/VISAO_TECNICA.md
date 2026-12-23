# Rewind | Visão técnica

> Nível: documentação técnica de alto nível. Público: desenvolvedores, mantenedores e avaliadores do portfólio. Referência funcional: versão de teste V3.

Este documento explica o sistema como um conjunto de componentes e mostra onde começar a desenvolver. Para instruções de uso, consulte o [manual do usuário](MANUAL_USUARIO.md); para a análise de cada arquivo, consulte a [arquitetura detalhada](ARQUITETURA.md) e a [referência de funções e contratos](REFERENCIA_API.md).

## 1. Propósito e escopo

O Rewind combina dois aspectos da experiência musical: a retrospectiva de preferências de uma conta Spotify e um diário de avaliações de músicas, álbuns e artistas. A retrospectiva exibe na tela a ordem dos itens retornados pelo Spotify; as avaliações representam a opinião dos ouvintes que utilizam esta instalação do Rewind.

O projeto é uma aplicação web monolítica modular: um servidor Django entrega páginas HTML e coordena os acessos ao banco e ao Spotify. Os módulos são aplicações Django internas, não microsserviços com servidores independentes.

| Responsabilidade | Tecnologia | Motivo da separação |
| --- | --- | --- |
| Apresentação | Templates Django, HTML, CSS e JavaScript | Interface construída a partir de dados do servidor, sem exigir uma SPA. |
| Processamento HTTP | Python e Django | Rotas, sessão, validação, mensagens, renderização e persistência em uma mesma aplicação. |
| Integração musical | Spotipy e Spotify Web API | Autorização OAuth e consultas ao catálogo, ao perfil e às preferências. |
| Reprodução | Spotify Embed e iFrame API | A reprodução é responsabilidade do Spotify no navegador, não do servidor Rewind. |
| Persistência | Django ORM, SQLite (padrão), PostgreSQL (opcional) | Contas Spotify vinculadas, personalizações, itens e avaliações locais. |

## 2. Componentes e fronteiras

```mermaid
flowchart LR
    B["Navegador<br/>HTML, CSS, JS"]
    U["Proj_Django<br/>URLs e configurações"]
    S["spotify_app<br/>Login, perfil e Rewind"]
    R["reviews<br/>Busca, avaliações, ranking"]
    I["reviews/spotify.py<br/>Cliente do catálogo"]
    DB[("Banco local<br/>Django ORM")]
    A["Spotify Accounts<br/>OAuth"]
    W["Spotify Web API"]
    P["Spotify Embed<br/>Player oficial"]
    B <-->|HTTP| U
    U --> S
    U --> R
    S <-->|ORM| DB
    R <-->|ORM| DB
    S <-->|Spotipy| A
    S <-->|Spotipy| W
    R --> I
    I <-->|Renovação OAuth| A
    I <-->|Consulta| W
    B <-->|Autorização| A
    B <-->|iFrame e eventos| P
```

O navegador inicia requisições e renderiza as páginas. A camada de URLs encaminha as requisições para a view correspondente. A view reúne informações de modelos ou serviços externos e devolve uma resposta HTML, JSON ou um redirecionamento.

O navegador não precisa conhecer o segredo da aplicação Spotify. O acesso aos endpoints de catálogo ocorre no back-end. Já o player incorporado se comunica diretamente com a infraestrutura do Spotify.

| Componente | Responsabilidade principal | Localização |
| --- | --- | --- |
| Configuração do projeto | Dependências, banco, middleware, variáveis de ambiente, roteamento | `Meu_proj_Django/Proj_Django/` |
| Aplicação de conta e retrospectiva | OAuth, associação da identidade à sessão, Top Tracks, perfil e edição | `spotify_app/` |
| Aplicação de crítica musical | Catálogo, formulário, diário, estatísticas e ranking | `reviews/` |
| Identidade visual V2/V3 | Base de navegação e CSS compartilhado; estilos de avaliações específicos | `spotify_app/static/Spotify_app/css/rewind_identity.css`, `reviews/static/reviews/reviews.css` |
| Reprodução opcional | Incorporação do Spotify, eventos de reprodução e abertura do formulário | `reviews/static/reviews/player.js` |
| Testes automatizados | Isolamento da API externa, regras das avaliações, proteção e renderização | `reviews/tests.py` |

## 3. Fluxos principais

### 3.1 Identificação e login

```mermaid
sequenceDiagram
    actor U as Ouvinte
    participant B as Navegador
    participant D as Django
    participant A as Spotify Accounts
    participant API as Spotify Web API
    participant DB as Banco
    U->>B: Escolhe Conectar
    B->>D: GET /spotify/login/
    D-->>B: HTML com URL de autorização
    B->>A: Solicita autorização
    U->>A: Autentica e autoriza
    A-->>B: Redireciona com código
    B->>D: GET /spotify/callback/?code=...
    D->>A: Troca código por tokens
    A-->>D: Access token e refresh token
    D->>API: Consulta perfil autenticado
    API-->>D: Identidade
    D->>DB: Cria/atualiza SpotifyUser
    D-->>B: Sessão local e redirecionamento
    B->>D: GET Perfil
    D-->>B: Página autenticada
```

O identificador `spotify_user_id` na sessão é a referência local ao ouvinte. O **access token** autoriza chamadas externas; o **refresh token** permite renová-lo. A validade desses tokens é independente da duração da sessão Django (24 horas, renovada a cada requisição).

A integração de avaliações tenta renovar o access token expirado. Na implementação atual, Rewind e perfil possuem verificações próprias e podem pedir novo login. O login alternativo e cadastro local são caminhos legados: não são a experiência principal de autenticação nem uma alternativa finalizada ao Spotify.

### 3.2 Retrospectiva e perfil

1. A aplicação resolve o usuário a partir da sessão.
2. O Rewind consulta até 50 faixas pelo Top Tracks do Spotify, usando `medium_term` (aproximadamente seis meses).
3. A view mantém a ordem recebida, extrai nomes, artistas, capa, duração e links, e converte esses dados em um contexto para o template.
4. O perfil consulta as cinco principais faixas e combina dados do Spotify com dados locais: bio, título e estatísticas de avaliações do usuário.

O ranking de Top Tracks não mede reproduções em tempo real, não fornece necessariamente 50 resultados e não contém uma contagem exata de vezes que cada música foi ouvida. Não depende dos antigos campos de popularidade ou características de áudio.

### 3.3 Busca, reprodução e avaliação

```mermaid
flowchart TD
    A["GET /avaliacoes/<br/>Consulta e tipo"] --> B["reviews.index<br/>Valida e consulta catálogo"]
    B --> C["Resultados normalizados<br/>+ diário e ranking locais"]
    C --> D["GET detalhe do item"]
    D --> E{"Como avaliar?"}
    E -->|Já ouvi| F["Exibe formulário"]
    E -->|Ouvir agora| G["Spotify Embed"]
    G -->|Fim reconhecido ou ação manual| F
    F --> H["POST<br/>Nota 1–5 e comentário"]
    H --> I{"Dados válidos?"}
    I -->|Sim| J["Transação: MusicItem + Review"]
    I -->|Não| K["Exibe erros do formulário"]
    J --> L["Redireciona para detalhe"]
    L --> M["Média, quantidade e opiniões atualizadas"]
    K --> F
```

A página inicial combina pesquisa de catálogo externo por tipo (`track`, `album`, `artist`) e dados de avaliações do banco. A consulta tem paginação de dez resultados. Cada detalhe identifica um item por tipo e ID Spotify; o usuário avaliador vem exclusivamente da sessão.

O sistema não impõe reprodução como condição para atribuir uma nota. O convite automático depende de eventos do player oficial compatíveis com a URI e a duração esperada do item, próximos do final da faixa. Para álbuns, a regra só dispõe de uma última faixa conhecida quando a lista trazida pela API está completa; para artistas, não existe uma duração final única. Se não houver sinal confiável, o botão manual continua disponível. Isso não comprova que a pessoa ouviu a obra inteira.

A gravação válida usa transação atômica, seguida de redirecionamento, para evitar deixar uma avaliação parcialmente persistida ou reenviar o POST por uma simples atualização da página.

## 4. Modelo conceitual dos dados

```mermaid
erDiagram
    SpotifyUser ||--o{ CustomRewindItem : personaliza
    SpotifyUser ||--o{ Review : escreve
    MusicItem ||--o{ Review : recebe
```

- **SpotifyUser:** identidade externa vinculada ao banco, credenciais de acesso à API e preferências locais.
- **CustomRewindItem:** até quatro itens de curadoria no fluxo de edição existente; não representa automaticamente o Top Tracks. A funcionalidade ainda tem partes legadas de interface.
- **MusicItem:** referência a música, álbum ou artista. O par tipo e ID Spotify é único.
- **Review:** nota inteira de uma a cinco estrelas e opinião opcional de até 3.000 caracteres. Existe no máximo uma avaliação por usuário e item; uma nova nota do mesmo usuário atualiza a anterior.

O Spotify é a fonte do catálogo e das preferências externas. O banco do Rewind é a fonte das avaliações e personalizações locais. A nota comunitária é a média das avaliações nesta instalação, não a popularidade no Spotify. O ranking ordena pela média, depois pela quantidade de avaliações e pelo título. Não existe média para item sem avaliação.

## 5. Receitas para estender e testar

### Adicionar um filtro à pesquisa de avaliações

1. Comece por `reviews/views.py`, na view `index`: identifique os parâmetros aceitos, valide o novo valor antes de usá-lo e preserve a paginação.
2. Se o filtro depender do Spotify, separe a comunicação com a API em `reviews/spotify.py`. Se depender das avaliações, use consultas pelo ORM.
3. Atualize `reviews/templates/reviews/index.html` e os estilos necessários.
4. Adicione testes de valor válido, inválido, retorno vazio e erro de serviço.

### Adicionar um atributo a uma avaliação

1. Defina sua regra de negócio e se o atributo precisa ser persistido.
2. Se for persistente, edite `reviews/models.py`, gere uma migration com `python manage.py makemigrations` e revise o arquivo gerado antes de aplicar `python manage.py migrate`.
3. Adapte `ReviewForm`, a gravação de `item_detail` e a página de detalhe.
4. Teste criação, atualização, valores inválidos e isolamento entre usuários.

### Validar uma alteração visual

Altere os templates e estilos apropriados, preservando a base de identidade e as regras de negócio. Teste com viewport larga e estreita, navegação por teclado, mensagem de erro, lista sem resultados e conteúdo com nomes longos. Mudança somente visual não exige migration.

### Executar verificações locais

Na pasta que contém `manage.py`, com ambiente virtual e variáveis de desenvolvimento configuradas:

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

O primeiro comando verifica problemas de configuração e modelos; o segundo detecta alterações nos modelos sem uma migration correspondente, sem gravar arquivos; o terceiro executa os testes em banco temporário.

A V3 contém 11 testes automatizados, usando mocks nas chamadas externas relevantes. Entre os cenários: redirecionamento sem login, busca dos três tipos de item, criação/edição de nota, restrições no banco, CSRF, tratamento de erro, login, perfil e Rewind. Os testes não substituem uma sessão real no Spotify: OAuth, permissões e reprodução precisam de validação manual com uma conta autorizada.

Para o passo a passo de instalação, troubleshooting, credenciais e Git, veja o [guia de desenvolvimento](GUIA_DESENVOLVIMENTO.md).

## 6. Estado das versões e limites de implantação

- **GitHub main:** a funcionalidade de avaliações foi integrada pelo PR #1 (merge `1922a73`, commit da funcionalidade `a4bb4bb`), com 9 testes aprovados no fluxo registrado.
- **V2/V3:** versões locais de teste, com revisão de login, perfil, Rewind e identidade das avaliações. Este documento descreve a V3, com 11 testes automatizados aprovados na preparação anterior; não pressupõe sua integração à main.
- **Execução local:** SQLite é suficiente para estudar e replicar. O PostgreSQL é uma opção de configuração; não é um serviço de produção provisionado. Converse com o Spotify usando credenciais próprias e o Redirect URI exatamente igual ao cadastrado: `http://127.0.0.1:8000/spotify/callback/` na configuração de exemplo. O acesso à Web API depende das condições e dos usuários autorizados no aplicativo do Spotify; o modo Personal pode exigir conta Premium.

Antes de oferecer o Rewind publicamente, é necessário endurecer a segurança: usar HTTPS, configurar cookies seguros, restringir `ALLOWED_HOSTS`, manter `DEBUG=False`, proteger tokens armazenados e revisar a validação de estado OAuth e troca de sessão após login. A rota legada de limpeza global de cache precisa ser removida ou restringida; o logout e as operações antigas de curadoria também merecem revisão. Planejar servidor WSGI/ASGI de produção, coleta de arquivos estáticos, banco persistente, backups e observabilidade, além de verificar permissões e termos da API Spotify.

Não commite `.env`, segredos, arquivos de cache OAuth, banco local ou ambiente virtual. As receitas acima são de desenvolvimento; não constituem evidência de implantação pública nem de reprodução real verificada.

## 7. Próximas leituras

- [Manual do usuário](MANUAL_USUARIO.md): como navegar e utilizar as funcionalidades.
- [Arquitetura detalhada](ARQUITETURA.md): estrutura de pastas e análise técnica arquivo por arquivo.
- [Guia de desenvolvimento](GUIA_DESENVOLVIMENTO.md): instalação, configuração, testes e fluxo Git.
- [Referência de API e símbolos](REFERENCIA_API.md): entradas, saídas, efeitos colaterais e contratos dos elementos de código.
