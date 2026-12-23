# Rewind — avaliações musicais (MVP)

O módulo `reviews` é uma extensão do projeto existente, voltada a portfólio e uso pessoal. O PR #1 contém a primeira implementação; a V3 aplica a identidade visual da V2 à busca, ranking, detalhe e formulário, sem alterar modelos ou player. Este guia descreve a versão de testes V3.

## Executar

Siga as instruções do README principal para criar o ambiente virtual, instalar as dependências e configurar `Meu_proj_Django/.env`. Não publique o arquivo com suas credenciais.

```bash
cd Meu_proj_Django
python manage.py migrate
python manage.py runserver
```

Abra http://127.0.0.1:8000/, entre com a conta Spotify autorizada e use **Avaliações** no menu ou no perfil. Também é possível abrir diretamente http://127.0.0.1:8000/avaliacoes/ após o login.

- Buscar música, álbum ou artista selecionando o filtro visual. Resultados paginados e links para o Spotify.
- Ver a página individual, nota média, quantidade de avaliações e comentários.
- Avaliar diretamente de 1 a 5 estrelas, com comentário opcional de até 3.000 caracteres.
- Ouvir com o player oficial incorporado, ou abrir no Spotify e voltar. O formulário também pode ser aberto por **Terminei · Avaliar**.
- Quando o player reporta a posição final de uma faixa completa esperada (ou última faixa de um álbum, quando disponível), o formulário é aberto automaticamente. A integração depende dos eventos que o Spotify disponibiliza para o conteúdo; não garante detecção do fim de uma música/álbum em todos os dispositivos. Um artista não tem duração única.
- Editar avaliação existente, ver histórico recente e ranking da comunidade. Uma avaliação por usuário e item; notas limitadas no banco e no formulário.
- Abrir a avaliação diretamente do Top Tracks em Rewind.

## Como está organizado

- `reviews/models.py`: referências de catálogo e avaliações; não armazena áudio.
- `reviews/spotify.py`: cliente, renovação do token, busca e detalhes.
- `reviews/forms.py`: validação de notas/comentários.
- `reviews/views.py`: páginas, persistência e agregação.
- `reviews/templates/reviews/` e `reviews/static/reviews/`: interface, estilos e player.
- `reviews/tests.py`: testes de rotas, segurança e integridade, usando respostas simuladas.

## Testes

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

A V1 contém nove testes e as versões V2/V3 contêm onze. Os testes usam um banco isolado e mocks da API. É necessário testar o login e o player com uma conta Spotify real e credenciais próprias para confirmar o comportamento de ponta a ponta.

## Limites do MVP

- As avaliações usam a identidade Spotify existente no Rewind. O cadastro local precisa ser integrado à autenticação caso você queira avaliações para quem não vincula Spotify.
- No modo de desenvolvimento do Spotify, a conta do desenvolvedor precisa de Premium e o limite atual é de cinco usuários autorizados. O app não é uma plataforma pública pronta.
- O Spotify decide a disponibilidade de reprodução; o player pode oferecer prévias ou pedir autenticação. Não há download/armazenamento de músicas nem garantia de reprodução completa.
- Não se grava histórico de reprodução, só a avaliação escrita pelo usuário. O prompt automático é local ao navegador.
- Antes de publicar, revisar OAuth (state, tokens e cache), segurança e política de dados do projeto. Para uma comunidade pública, separar o catálogo (por exemplo MusicBrainz) da integração com o Spotify.

Fontes: [Spotify Developer Access](https://developer.spotify.com/personal/blog/2026-02-06-update-on-developer-access-and-platform-security), [Spotify Embeds](https://developer.spotify.com/personal/documentation/embeds), [Spotify iFrame API](https://developer.spotify.com/personal/documentation/embeds/references/iframe-api).

Consulte também a [documentação de arquitetura](ARQUITETURA.md) e o [guia de desenvolvimento](GUIA_DESENVOLVIMENTO.md).
