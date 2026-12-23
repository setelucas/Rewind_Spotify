# Guia de desenvolvimento e manutenção do Rewind

Este guia complementa a [documentação técnica](ARQUITETURA.md). Ele explica os comandos, o fluxo de teste e os cuidados ao publicar uma alteração no GitHub.

## 1. Preparação inicial

Você precisa de Python compatível com Django 5.2 (o projeto declara Python 3.10+; a cópia técnica foi validada com Python 3.12), Git, acesso ao Spotify for Developers e um aplicativo Spotify com as permissões necessárias.

O código principal está em [setelucas/Rewind_Spotify](https://github.com/setelucas/Rewind_Spotify). Para iniciar em outro computador, clone somente se ainda não tiver uma cópia:

```powershell
git clone https://github.com/setelucas/Rewind_Spotify.git
cd Rewind_Spotify
```

`git clone` cria uma cópia de trabalho com histórico Git. `cd` muda o diretório. Se já possui o projeto, abra a pasta que contém `requirements.txt` e `Meu_proj_Django` em vez de clonar novamente.

## 2. Configurar o aplicativo Spotify

1. Acesse o [Spotify for Developers Dashboard](https://developer.spotify.com/dashboard).
2. Crie ou abra seu aplicativo de desenvolvimento.
3. Confirme o redirect URI exatamente como definido no projeto: `http://127.0.0.1:8000/spotify/callback/`.
4. Confirme o acesso à Web API e as contas autorizadas para o modo do aplicativo.
5. Anote suas credenciais somente no arquivo local .env. Não publique o client secret.

Em **User Management**, confirme a conta que usará para testar se essa opção está disponível para seu modo de acesso. Consulte [as regras e documentação vigentes](https://developer.spotify.com/documentation/web-api). Não tente contornar limites de reprodução ou autorização do provedor.

## 3. Instalar o ambiente virtual

Na raiz do projeto, com Windows PowerShell:

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

| Comando | O que faz |
|---|---|
| `python --version` | Confirma que o Python está disponível |
| `python -m venv .venv` | Cria um ambiente isolado de dependências |
| `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` | Instala as dependências nesse ambiente especificamente |

Usar diretamente `python.exe` do ambiente virtual evita problemas com scripts de ativação do PowerShell e evita instalar bibliotecas no Python errado.

Se desejar ativar:

```powershell
.\.venv\Scripts\Activate.ps1
```

Após ativar, o prompt costuma exibir `(.venv)`. Use `python` normalmente. Se a política do PowerShell impedir o script, use o executável direto acima; não é preciso desativar proteções do sistema.

## 4. Preparar o arquivo .env

Na raiz, confira:

```powershell
Test-Path Meu_proj_Django\.env
```

Se retornar `False`, crie o arquivo a partir do modelo:

```powershell
Copy-Item Meu_proj_Django\.env.example Meu_proj_Django\.env
```

Não sobrescreva um .env que já contenha suas configurações reais. Edite o arquivo local e preencha os valores. Exemplo ilustrativo:

```dotenv
SECRET_KEY=<gere-uma-chave>
DEBUG=True
ALLOWED_HOSTS=127.0.0.1,localhost
SPOTIFY_CLIENT_ID=<client-id-real>
SPOTIFY_CLIENT_SECRET=<client-secret-real>
SPOTIFY_REDIRECT_URI=http://127.0.0.1:8000/spotify/callback/
USE_POSTGRES=False
```

Gere uma chave Django localmente:

```powershell
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(50))"
```

Copie o resultado apenas para o .env. Não coloque suas chaves em mensagens, screenshots, README, comentários do Git ou ZIPs que distribuir.

## 5. Preparar banco e executar

Partindo da raiz:

```powershell
cd Meu_proj_Django
..\.venv\Scripts\python.exe manage.py check
..\.venv\Scripts\python.exe manage.py migrate
..\.venv\Scripts\python.exe manage.py runserver
```

Se o ambiente já foi ativado, você pode substituir `..\.venv\Scripts\python.exe` por `python`.

- `check` valida configurações, apps, modelos e rotas que o Django consegue verificar.
- `migrate` aplica migrations pendentes e prepara o banco.
- `runserver` inicia o servidor de desenvolvimento. Mantenha o terminal aberto.
- Abra [http://127.0.0.1:8000/](http://127.0.0.1:8000/) e conecte uma conta Spotify autorizada.
- Use Ctrl+C para encerrar o servidor.

O endereço `127.0.0.1` representa o próprio computador. Pressionar Ctrl+F5 na página força a recarga de CSS/JS se os arquivos foram atualizados.

## 6. Caminhos no terminal: evitando o erro de cd

Sua pasta raiz original pode ser:

```text
C:\Users\lucas\Rewind_Spotify
```

A pasta que contém manage.py é:

```text
C:\Users\lucas\Rewind_Spotify\Meu_proj_Django
```

A configuração settings.py fica um nível abaixo, em `Proj_Django`.

```powershell
Get-Location
Get-ChildItem
cd ..
cd "$HOME\Rewind_Spotify"
```

`Get-Location` mostra onde você está; `Get-ChildItem` lista arquivos; `cd ..` sobe um nível; usar o caminho completo permite chegar independente do diretório atual. Não tente entrar em `Meu_proj_Django` se já estiver dentro dele.

A sua cópia de testes extraída de um ZIP foi criada sem .git. É normal `git status` informar que não há repositório nessa pasta. Use o Git na pasta original, e teste o código na cópia separada com seu próprio .env e banco de testes. Não precisa executar `git init` na cópia.

## 7. Testes automatizados e validação manual

Dentro de `Meu_proj_Django`:

```powershell
..\.venv\Scripts\python.exe manage.py check
..\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
..\.venv\Scripts\python.exe manage.py test
```

O segundo comando verifica se os modelos mudaram sem migration, sem gravar arquivo. `test` cria banco isolado e roda as classes de teste. A V1 de avaliações tem nove testes; na V2/V3, o esperado é onze, sem falhas.

### 7.1 Testes sem credenciais reais

Se estiver numa cópia Git que não possui .env e a intenção for apenas testar com mocks, use **um terminal separado**, sem iniciar o site real:

```powershell
$env:SECRET_KEY = 'development-test-only'
$env:SPOTIFY_CLIENT_ID = 'test'
$env:SPOTIFY_CLIENT_SECRET = 'test'
$env:USE_POSTGRES = 'False'
python manage.py test
```

Esses valores existem somente no processo atual. A execução dos mocks não exige uma conta Spotify real. Ao terminar, feche o terminal para descartar as variáveis. Não use esses valores para fazer login real ou executar produção. Se o banco PostgreSQL estiver configurado, verifique que os testes usam um banco isolado e autorizado; não rode testes contra um ambiente de produção.

### 7.2 Checklist de teste manual

| Verificação | Resultado esperado |
|---|---|
| Login | Abre autorização Spotify, usa a conta escolhida e chega ao perfil |
| Perfil | Bio/título que salvar persistem após recarregar; stats refletem avaliações existentes |
| Rewind | Top Tracks, capa e ranking não se sobrepõem; links abrem avaliações |
| Busca | Testar uma faixa, álbum e artista; pesquisar nome inexistente; navegar página anterior/próxima se disponível |
| Criar avaliação | Eleger 1–5 estrelas, escrever comentário e enviar; aparece no detalhe |
| Editar | Alterar a nota e conferir que não houve avaliação duplicada |
| Ranking | Nota e quantidade da comunidade mudam de acordo com o banco |
| Ouvir | Abre player incorporado; botão Terminei abre o formulário; quando eventos do player permitirem, observar o convite automático |
| Logout | Volta ao login; tentar abrir a rota de avaliações sem sessão |
| Responsividade | Reduzir largura até o tamanho de celular; não deve haver rolagem horizontal inesperada |
| Cache | Atualizar CSS com Ctrl+F5 depois de copiar uma atualização visual |

Os testes com mocks e o navegador de desenvolvimento validam fluxo de interface e regras, mas não garantem reprodução Spotify para todos os usuários.

## 8. Diagnóstico de erros comuns

| Sintoma | Causa possível | Passo recomendado |
|---|---|---|
| `Set the SECRET_KEY environment variable` | .env ausente ou incompleto | Verifique `Test-Path .env` na pasta manage.py, crie a partir do exemplo se necessário |
| `client_id: Invalid` | Variável fictícia de teste ainda ativa ou ID inválido da aplicação | Feche o terminal de testes e abra outro; confira somente localmente o client ID do painel |
| Erro no redirect URI | Endereço registrado não coincide com o .env | Conferir o callback, porta, 127.0.0.1 e barra final |
| 401/403 na API | Token expirado, conta não autorizada ou acesso indisponível | Reconectar Spotify, verificar a conta e o Developer Dashboard |
| 429 | Limitação de requisições do Spotify | Esperar e reduzir frequência de consultas |
| `no such table` | Migrations não aplicadas no banco atual | Execute `python manage.py migrate` depois de confirmar o banco de teste |
| `ModuleNotFoundError` | Python de outro ambiente ou bibliotecas ausentes | Reinstale requirements usando o executável da .venv correta |
| `fatal: not a git repository` | Terminal na pasta TESTE sem .git | Abra a cópia de trabalho original |
| `cd: caminho não encontrado` | Tentativa de entrar em pasta que está acima ou em outro lugar | Use `Get-Location`, `cd ..` ou o caminho absoluto |
| 9 testes em vez de 11 | Arquivos da V2 não foram mesclados na cópia validada | Verifique o diretório e o arquivo `reviews/tests.py` |
| HTML novo com layout torto | CSS antigo em cache ou arquivo incorreto | Ctrl+F5, conferir CSS no disco e descoberta de estáticos |

Para verificar CSS:

```powershell
python manage.py findstatic reviews/reviews.css --verbosity 2
Select-String -Path .\reviews\static\reviews\reviews.css -Pattern "review-dashboard"
```

O primeiro informa onde o Django encontrou o arquivo; o segundo procura uma classe da V3. Se não estiver lá, a atualização visual não foi aplicada no diretório correto. O navegador poderá usar CSS anterior mesmo que os templates estejam novos; recarregue e, antes de produção, configure arquivos estáticos com hash.

## 9. Como desenvolver sem quebrar o que já está publicado

### 9.1 Ciclo local

1. Escolha uma funcionalidade e escreva seus critérios de aceitação.
2. Aplique mudanças apenas na cópia de testes (ou numa branch isolada).
3. Rode check, migrations check e testes.
4. Teste manualmente com a conta Spotify.
5. Revise os arquivos alterados; copie apenas alterações de código/documentação para a branch de publicação.
6. Faça o commit específico, envie o branch e abra Pull Request.
7. Depois de integrar ao GitHub, sincronize a main local.

### 9.2 Git: comandos e explicações

Na pasta original que possui .git:

```powershell
git status
git switch main
git pull --ff-only origin main
git switch -c feature/nome-da-funcionalidade
```

| Comando | O que faz |
|---|---|
| `git status` | Confere branch e alterações locais antes de mudar |
| `git switch main` | Seleciona a branch principal |
| `git pull --ff-only origin main` | Atualiza main a partir do GitHub sem criar merge inesperado |
| `git switch -c feature/...` | Cria nova branch a partir da versão atual |

Aplique somente os arquivos de código já testados e revise:

```powershell
git status --short
git diff
```

`M` marca alteração em arquivo existente; `??` identifica arquivo novo. `git diff` mostra alterações ainda não selecionadas. Os arquivos novos aparecem no status, não necessariamente no diff até serem adicionados.

Exemplo de commit exclusivamente da documentação:

```powershell
git add README.md README.en.md docs/ scripts/generate_api_docs.py
git diff --cached --name-only
git commit -m "docs: document architecture and development workflow"
git push -u origin feature/nome-da-funcionalidade
```

`git add` seleciona o conteúdo para o próximo commit; `--cached --name-only` lista o que entrará no commit; `commit -m` cria um registro local com mensagem; `push -u` publica a branch remota e estabelece seu rastreamento.

Abra um Pull Request com base main e compare sua branch, descreva as mudanças e os testes, e mescle quando estiver tudo conferido. Em seguida:

```powershell
git switch main
git pull --ff-only origin main
git log --oneline -5
```

O log resume os últimos cinco commits. O repositório já registrou o PR #1 das avaliações com esse fluxo. A documentação que descreve V2/V3 deve ser publicada junto ou após a integração do código correspondente, ou manter claramente explícito que documenta a cópia de testes em evolução.

### 9.3 Segurança ao versionar

Nunca use Git para publicar `.env`, `.cache`, `db.sqlite3`, `.venv`, dumps ou backups de sessões. Apesar de estarem no gitignore, não force a adição. Antes de cada commit, examine os caminhos selecionados. Não inclua segredos reais em mensagens, exemplos ou screenshots. Se um segredo tiver sido publicado por engano, trate a credencial como comprometida, rotacione-a no provedor e revise o histórico; simplesmente apagar em um commit posterior não remove o conteúdo anterior.

## 10. Checklist para futuras entregas

- [ ] Funcionalidade implementada e testada na cópia local.
- [ ] Sem credenciais reais em código, imagens ou artefatos versionados.
- [ ] Testes atualizados quando uma regra de negócio mudar.
- [ ] README PT/EN alinhados à realidade da versão.
- [ ] Arquitetura atualizada quando houver novos modelos, serviços ou endpoints.
- [ ] PR com alterações específicas, descrição e evidências de teste.
- [ ] Main sincronizada antes de começar outra alteração.
- [ ] Limites do Spotify, segurança e dados tratados antes de hospedar publicamente.

Para estudar as funções, os modelos, as queries e a navegação, volte à [documentação técnica](ARQUITETURA.md). Para atualizar a referência após mudanças nas docstrings, execute `python scripts/generate_api_docs.py` a partir da raiz e confira o diff em `docs/REFERENCIA_API.md`.
