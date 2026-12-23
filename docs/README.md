# Documentação do Rewind

Os documentos foram separados por público e profundidade. Este conjunto descreve a versão de testes V3 com a revisão de documentação/legibilidade, construída sobre a funcionalidade de avaliações já integrada no PR #1.

| Nível | Documento ou local | Leitor |
|---|---|---|
| 1 · Usuário final | [MANUAL_USUARIO.md](MANUAL_USUARIO.md) | Pessoa que quer usar o site |
| 2 · Técnico de alto nível | [VISAO_TECNICA.md](VISAO_TECNICA.md) | Desenvolvedores, avaliadores e mantenedores |
| 2 · Tutoriais e arquitetura completa | [GUIA_DESENVOLVIMENTO.md](GUIA_DESENVOLVIMENTO.md), [ARQUITETURA.md](ARQUITETURA.md) | Quem instala, estuda ou evolui o projeto |
| 3 · Referência granular | [REFERENCIA_API.md](REFERENCIA_API.md), docstrings no código | Quem integra ou modifica funções, modelos e rotas |
| 4 · Comentários inline | Código-fonte; [DECISOES_E_ESTILO.md](DECISOES_E_ESTILO.md) | Quem precisa compreender por que a implementação tomou determinada decisão |
| 5 · Código autodocumentado | Código-fonte; exemplos em [DECISOES_E_ESTILO.md](DECISOES_E_ESTILO.md) | Quem mantém o software e revisa mudanças |

## Como manter atualizado

Depois de uma alteração nas docstrings Python, execute na raiz:

```bash
python scripts/generate_api_docs.py
```

O comando recria `docs/REFERENCIA_API.md` a partir dos arquivos de código por análise estática. Não requer iniciar o Django ou acessar o Spotify. Atualize também os contratos de front-end no gerador se mudar suas interfaces.

Se mudar uma tela, revise o manual. Se mudar o fluxo, revise a visão técnica. Se mudar um modelo ou uma regra, revise os testes e a referência técnica correspondente. Os comentários inline e os nomes existem no código; não são documentos externos que precisam ser copiados à mão para cada implementação.

[Voltar ao README principal](../README.md) · [Guia específico de avaliações](avaliacoes.md)
