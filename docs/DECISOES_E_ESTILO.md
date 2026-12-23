# Decisões de implementação e legibilidade

> Níveis 4 e 5 da documentação do Rewind: comentários inline e código autodocumentado.
> Este arquivo serve como índice das mudanças reais no código, não como substituto dos comentários e nomes presentes na implementação.

## O que distingue os cinco níveis

| Nível | Onde vive | Para que serve |
|---|---|---|
| Usuário final | [MANUAL_USUARIO.md](MANUAL_USUARIO.md) | Como usar a aplicação sem conhecer código |
| Técnico de alto nível | [VISAO_TECNICA.md](VISAO_TECNICA.md), [ARQUITETURA.md](ARQUITETURA.md) e [GUIA_DESENVOLVIMENTO.md](GUIA_DESENVOLVIMENTO.md) | Componentes, fluxos, arquitetura, instalação e manutenção |
| Referência granular | Docstrings junto a módulos, funções, classes e métodos; [REFERENCIA_API.md](REFERENCIA_API.md) | Contrato de uso, entradas, saídas, pré-condições, erros e efeitos colaterais |
| Comentários inline | Nas decisões relevantes dentro de `views.py`, `models.py`, serviços, JavaScript e templates | Explicar por que determinado comportamento existe |
| Código autodocumentado | Nomes, constantes, organização e idiomatismo do próprio código | Tornar a lógica legível sem precisar ler um comentário linha a linha |

Rodar `python scripts/generate_api_docs.py` a partir da raiz do projeto atualiza a referência Python usando a AST, sem importar o Django, acessar o Spotify ou ler arquivos de credenciais. A seção de contratos de front-end é mantida no gerador.

## 1. Comentários inline: decisões, não narração de código

A revisão removeu comentários que apenas repetiam a linha seguinte, como `# Criar cliente Spotify` antes de instanciar a classe. Preservou ou adicionou comentários em pontos que têm uma justificativa não óbvia. Exemplos presentes no código:

| Arquivo | Decisão explicada no comentário |
|---|---|
| [reviews/spotify.py](../Meu_proj_Django/reviews/spotify.py) | Usar cache OAuth em memória durante refresh para não duplicar um arquivo com credenciais; identificar a última faixa de álbum apenas quando a lista chegou completa. |
| [reviews/views.py](../Meu_proj_Django/reviews/views.py) | Desempatar média pelo número de avaliações; impedir associação a outra gravação em caso de relinking; preservar nota local se a API falhar; transação atômica porque item e opinião fazem parte da mesma publicação; redirecionar depois de POST para reduzir reenvio. |
| [reviews/models.py](../Meu_proj_Django/reviews/models.py) | Não usar títulos como identidade; proteger a faixa da nota mesmo se uma operação não passar pelo formulário. |
| [reviews/forms.py](../Meu_proj_Django/reviews/forms.py) | Omitir autor e item do formulário para que o navegador não escolha a identidade da avaliação. |
| [spotify_app/views.py](../Meu_proj_Django/spotify_app/views.py) | Identificar o ouvinte pela sessão; manter Top Tracks sem depender de campos opcionais; explicitar que a seleção personalizada substitui a anterior e que seu fluxo legado ainda precisa de transação. |
| [reviews/static/reviews/player.js](../Meu_proj_Django/reviews/static/reviews/player.js) | Não interpretar uma prévia ou outra gravação como fim esperado; manter fallback manual em falhas. |
| [spotify_app/static/Spotify_app/js/profile_edit.js](../Meu_proj_Django/spotify_app/static/Spotify_app/js/profile_edit.js) | Restaurar o último texto confirmado ao reabrir modal; usar textContent por segurança; reabilitar o botão mesmo quando há falha. |
| Templates/CSS | Registrar que identificadores e atributos HTML são usados pelo JavaScript; usar classes com prefixo e tokens visuais para evitar os conflitos de layout que motivaram o redesign. |

**Exemplo do motivo no próprio código:**

```python
# Item e avaliação representam a mesma publicação: ambas as gravações
# precisam ser concluídas juntas, ou ambas revertidas.
with transaction.atomic():
    saved_item, _ = MusicItem.objects.update_or_create(
        kind=kind, spotify_id=spotify_id,
        defaults={"title": item["title"][:300]},
    )
    # ...
```

Uma frase como “iniciar uma transação” não ajuda muito: isso já está escrito no código. O comentário explica que os dois registros precisam ser consistentes e por que não devem ser gravados separadamente.

## 2. Código autodocumentado: melhorias realmente aplicadas

O objetivo é legibilidade sem mudança de regra de negócio. A revisão preserva assinatura pública de funções, nomes de rotas, campos dos modelos, textos de resposta e o comportamento da UI.

### 2.1 Nomes que comunicam a responsabilidade

| Antes | Depois | Por quê |
|---|---|---|
| `sp` em spotify_app/views.py | `spotify_client` | Explicita que é um cliente da Web API |
| `sp_oauth` | `oauth_client` | Diferencia autorização do cliente de catálogo |
| `data` | `payload` | Deixa claro que é o corpo JSON de um POST |
| `ratings` | `rating_summary` | Indica uma agregação de avaliações, não a lista |
| `i` na curadoria | `position_index` | Mostra que o índice representa a posição |
| `result`, `page`, `owner` no serviço Spotify | `catalog_response`, `result_page`, `artist_names` | Identifica a etapa de transformação e a informação exibida |
| `saved`, `existing`, `reviews` no detalhe | `saved_item`, `existing_review`, `community_reviews` | Separa o item do catálogo, a avaliação própria e as avaliações dos outros |
| `expected`, `expectedUri` no player | `expectedDurationMs`, `expectedEndUri` | Expressa unidade e o tipo de conteúdo esperado |
| `paint()`, `fallback()` | `updateSelectedStars()`, `showFallbackEmbed()` | Explicita o efeito visual e a alternativa de player |
| `saved`, `field`, `error`, `submit` no modal | `lastSavedValue`, `editableField`, `errorMessage`, `saveButton` | Deixa o fluxo de edição mais natural de ler |

Os nomes novos são internos; chaves públicas do contexto HTML, como `existing`, `reviews` e `item`, continuam iguais. Não renomeamos modelos, campos de banco, URLs ou endpoints.

### 2.2 Constantes que substituem números soltos

Antes, a função de busca recebia uma página com `limit=10`, enquanto a composição da próxima página usava `offset + 10`. Embora os valores coincidissem, uma alteração futura em apenas um deles poderia quebrar a paginação.

Depois:

```python
# reviews/spotify.py
CATALOG_PAGE_SIZE = 10

# reviews/views.py
"next_offset": offset + spotify.CATALOG_PAGE_SIZE,
"prev_offset": max(0, offset - spotify.CATALOG_PAGE_SIZE),
```

Outras constantes nomeadas: limites de consulta, deslocamento, ranking, diário, quantidade do Rewind e perfil, bio/título e seleção personalizada. Os valores e cálculos permaneceram os mesmos.

O player usa nomes que explicitam a unidade de medida:

```javascript
const EMBED_READY_TIMEOUT_MS = 8000;
const DURATION_TOLERANCE_MS = 3000;
const END_PROMPT_WINDOW_MS = 1200;
```

Isso é melhor que um comentário “espera 8 segundos”, porque a semântica aparece em cada uso e reduz a chance de confundir segundos com milissegundos.

### 2.3 Contratos próximos do código

As docstrings seguem um padrão breve, em português: responsabilidade, entradas esperadas, resultado, efeitos colaterais e falhas relevantes. Exemplo: `reviews.spotify.client(user)` informa que retorna um cliente autenticado, pode renovar e persistir tokens e propaga falhas conhecidas. A referência não exige que o leitor procure detalhes em um PDF desatualizado.

A docstring não substitui validação. A regra de nota inteira, unicidade e transação continua implementada no código e banco; a docstring permite que outra pessoa saiba como utilizá-la corretamente.

## 3. Convenções para evoluir o projeto

- Use nomes de domínio (review, music_item, spotify_client) em vez de siglas ou variáveis vagas.
- Preserve nomes de rotas e contratos JSON ao refatorar internamente; alterações públicas precisam de testes, documentação e eventual migration.
- Parâmetros em tempo devem indicar a unidade: `_MS` ou `_SECONDS`.
- Só comente motivos, restrições e decisões de segurança que não forem imediatamente visíveis. Remova comentário que ficar obsoleto.
- Não documente segredo real, token, e-mail pessoal ou arquivo local em exemplos.
- Ao acrescentar função pública ou alterar contrato, atualize a docstring e regenere a referência.
- Ao alterar comportamento, atualize o manual e testes. Ao alterar arquitetura, atualize a visão técnica.
- Preserve os testes e confirme o comportamento antes de publicar uma refatoração.

## 4. Escopo e riscos que não foram corrigidos nesta revisão

Não foi adicionada funcionalidade de login local, nova API pública, moderação, autenticação de produção, player independente ou catálogo persistido por busca. Os tokens continuam armazenados como antes. A revisão explicita os pontos legados e os riscos de OAuth/cache, mas não os modifica, pois o objetivo é documentar e melhorar legibilidade sem introduzir alterações funcionais.

Não há novas migrations nem dependências. As mudanças de nomes são locais; constantes preservam valores. Os 11 testes da V3 são a referência automatizada para regressão. O login e a reprodução no Spotify real permanecem sujeitos à validação local.
