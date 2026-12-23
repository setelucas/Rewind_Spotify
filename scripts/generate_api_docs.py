"""Gere a referência de API do Rewind a partir das docstrings, sem iniciar Django.

Execução: python scripts/generate_api_docs.py
O gerador lê apenas arquivos-fonte escolhidos e escreve docs/REFERENCIA_API.md.
Não importa modelos, não consulta Spotify, não lê .env e não modifica o banco.
"""
from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "Meu_proj_Django"
OUTPUT = ROOT / "docs" / "REFERENCIA_API.md"

MODULES = (
    "manage.py", "Proj_Django/settings.py", "Proj_Django/urls.py",
    "Proj_Django/asgi.py", "Proj_Django/wsgi.py",
    "spotify_app/apps.py", "spotify_app/models.py", "spotify_app/urls.py",
    "spotify_app/views.py", "spotify_app/admin.py", "spotify_app/tests.py",
    "reviews/models.py", "reviews/forms.py", "reviews/spotify.py",
    "reviews/urls.py", "reviews/views.py", "reviews/admin.py", "reviews/tests.py",
)

HEADER = """# Referência de API e contratos de código

> Nível de baixo nível: módulos, classes, métodos, propriedades e funções da V3.
> Este arquivo é produzido por `python scripts/generate_api_docs.py`, sem carregar
> credenciais nem executar a aplicação. A fonte principal é a docstring junto ao código.

- [Manual do usuário](MANUAL_USUARIO.md)
- [Visão técnica](VISAO_TECNICA.md)
- [Arquitetura detalhada](ARQUITETURA.md)
- [Guia de desenvolvimento](GUIA_DESENVOLVIMENTO.md)
- [Decisões e legibilidade](DECISOES_E_ESTILO.md)

**Como ler:** a assinatura informa os parâmetros; o contrato descreve resultados,
pré-condições, falhas e efeitos colaterais. O link aponta para a definição no
código. As classes de modelo/formulário também mostram seus atributos. As
migrations e os pacotes vazios são descritos em ARQUITETURA.md.

## Contratos HTTP principais

| Rota | Entrada | Resposta e efeito |
|---|---|---|
| `GET /login/` | Nenhuma | HTML com URL OAuth; autorização no Spotify |
| `GET /spotify/callback/` | `code` ou `error` | Atualiza credenciais/identidade local e redireciona; erros voltam ao login |
| `GET /rewind/` | Sessão Spotify | HTML de Top Tracks; token expirado redireciona ao login |
| `GET /profile/` | Sessão Spotify | HTML de perfil, top faixas e avaliações locais |
| `POST /update-bio/` | JSON `bio`, sessão, CSRF | JSON `success,bio` ou `success:false,error`; altera a bio |
| `POST /update-rewind-title/` | JSON `title`, sessão, CSRF | JSON `success,title` ou erro; altera o título |
| `POST /update-rewind-items/` | JSON `title,items`, sessão, CSRF | Substitui curadoria antiga; rota legada não atômica |
| `GET /api/search-tracks/?q=...` | Sessão, texto | JSON de busca legada só de faixas |
| `GET /avaliacoes/?q=...&type=track&offset=0` | Sessão; tipo e offset | HTML do catálogo, ranking e diário; não cria avaliações |
| `GET /avaliacoes/<kind>/<spotify_id>/` | Sessão, tipo e ID válidos | HTML com conteúdo, média, comentários e formulário |
| `POST /avaliacoes/<kind>/<spotify_id>/` | Sessão, CSRF, rating 1–5, comment opcional | Publica/edita avaliação e redireciona; erros de formulário são exibidos |
| `GET /logout/` | Sessão atual | Remove identidade Spotify da sessão; não apaga o banco |

As rotas de `spotify_app` também podem usar o prefixo `/spotify/`. Nas rotas
legadas, `success:false` nem sempre produz um status HTTP de erro distinto.
Os demais endpoints experimentais constam nas docstrings abaixo; não devem ser
considerados uma API pública estável.

## Referência extraída do Python
"""

FRONTEND = """
## Contratos de JavaScript e templates (complemento manual)

Esses módulos não exportam uma API JavaScript pública. Os elementos HTML e os
atributos são o contrato entre templates e scripts; preserve-os caso redesenhe
as páginas.

### `spotify_app/static/Spotify_app/js/profile_edit.js`

| Símbolo ou contrato | Entrada, retorno e efeitos |
|---|---|
| IIFE de inicialização | Busca os formulários `[data-edit-form]`; conecta eventos. |
| `data-endpoint`, `data-field`, `data-target` | URL de POST, nome do campo JSON e ID do elemento atualizado. Requer token CSRF no formulário. |
| `updateCount()` | Usa valor e maxlength do campo, atualiza contador, não faz rede. |
| Abertura do dialog | Reaplica o último valor confirmado, limpa erros, abre e foca o campo. |
| Submit do form | POST JSON com CSRF; lê `success` e campo retornado, atualiza textContent e fecha dialog. Falhas mantêm a edição e exibem erro. |
| Cancelamento | Fecha sem requisição; ao reabrir, o valor não salvo é descartado. |
| `STATUS_MESSAGE_TIMEOUT_MS` | 3.500 ms para limpar aviso de sucesso. |

### `reviews/static/reviews/player.js`

| Símbolo ou contrato | Entrada, retorno e efeitos |
|---|---|
| `#listening-panel` e `#review-panel` | Painéis de escuta e formulário; se não existirem, a inicialização termina. |
| `data-uri, data-kind, data-id` | URI, tipo e ID do conteúdo para carregar Embed. |
| `data-end-uri, data-end-duration` | URI e duração esperadas em ms; ausência impede convite automático. |
| `showReview()` | Revela formulário e coloca foco no título. Não grava nota. |
| `showFallbackEmbed()` | Substitui o wrapper por iframe oficial, desde que o controller não esteja pronto. |
| `#listen-now` | Revela player, carrega o script uma vez, registra listeners; usa fallback em falha ou timeout. |
| `playback_update` | Só convida quando URI e duração conferem, posição perto do fim e está em playback sem buffering. Não prova escuta completa. |
| `#already-listened, #finish-listening` | Acesso manual ao formulário. |
| `updateSelectedStars()` | Pinta as opções até o valor de radio escolhido; não salva a avaliação. |
| `EMBED_READY_TIMEOUT_MS` | 8.000 ms de espera antes do fallback. |
| `DURATION_TOLERANCE_MS` | 3.000 ms de tolerância (comparação estritamente menor) entre duração reportada e esperada. |
| `END_PROMPT_WINDOW_MS` | 1.200 ms de janela final para apresentação do convite. |

Os detalhes de cada template, CSS, migrations, fluxo de sessão e banco ficam
na [arquitetura detalhada](ARQUITETURA.md). Os testes de navegador com dados
simulados verificam o fluxo de interface; a reprodução real continua sujeita
às permissões e aos eventos do serviço Spotify.
"""


def signature(node):
    """Formate uma assinatura Python a partir da AST sem executar o módulo."""
    if isinstance(node, ast.ClassDef):
        bases = ", ".join(ast.unparse(base) for base in node.bases)
        return f"class {node.name}({bases})" if bases else f"class {node.name}"
    return f"{node.name}({ast.unparse(node.args)})"


def class_members(node):
    """Liste atributos declarados diretamente, sem avaliar defaults ou campos."""
    for statement in node.body:
        if isinstance(statement, ast.Assign):
            if all(isinstance(target, ast.Name) for target in statement.targets):
                yield ast.unparse(statement)
        elif isinstance(statement, ast.AnnAssign) and isinstance(statement.target, ast.Name):
            yield ast.unparse(statement)


def append_definitions(lines, nodes, relpath, prefix="", level=3):
    """Extraia símbolos de módulo/classe com assinatura, docstring e membro."""
    for node in nodes:
        if not isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        name = prefix + node.name
        lines.extend([f'{"#" * level} `{name}`', "",
                      f"[Definição no código]({relpath}#L{node.lineno})", "",
                      "```python", signature(node), "```", ""])
        text = ast.get_docstring(node)
        if text:
            lines.extend([text, ""])
        elif name.endswith(".Meta"):
            lines.extend(["Configuração declarativa do Django para a classe externa.", ""])
        else:
            lines.extend(["Sem contrato adicional (ver definição no código).", ""])
        if isinstance(node, ast.ClassDef):
            members = list(class_members(node))
            if members:
                lines += ["**Membros declarados:**", "", "```python", *members, "```", ""]
            append_definitions(lines, node.body, relpath, name + ".", min(level + 1, 6))


def generate():
    """Gere o Markdown da referência; não leia configurações locais ou dados."""
    lines = [HEADER]
    for module in MODULES:
        source = SOURCE / module
        tree = ast.parse(source.read_text(encoding="utf-8"), filename=str(source))
        relative_link = "../Meu_proj_Django/" + module
        lines += [f"## `{module}`", "", f"[Arquivo-fonte]({relative_link})", ""]
        module_doc = ast.get_docstring(tree)
        if module_doc:
            lines += [module_doc, ""]
        # Apenas constantes de domínio simples; não expandir settings ou
        # variáveis de ambiente, mesmo que apareçam como declarações.
        constants = []
        if module in {"spotify_app/views.py", "reviews/views.py", "reviews/spotify.py"}:
            for stmt in tree.body:
                if isinstance(stmt, ast.Assign) and isinstance(stmt.value, ast.Constant):
                    if all(isinstance(t, ast.Name) and t.id.isupper() for t in stmt.targets):
                        constants.append(ast.unparse(stmt))
        if constants:
            lines += ["**Constantes de domínio:**", "", "```python", *constants, "```", ""]
        append_definitions(lines, tree.body, relative_link)
    lines += [FRONTEND]
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    print(f"Referência atualizada: {OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    generate()
