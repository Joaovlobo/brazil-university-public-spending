# Recuperação de evidência de itens e pregões legados

Este fluxo complementa a etapa 2B nos casos em que as rotas modernas não devolveram item ou resultado inequívoco e nos alvos selecionados sem controle PNCP. Preserva os snapshots anteriores e os tipos e valores originais; não cria comparadores aprovados.

## Execução

```sh
RATE_LIMIT_PER_MINUTE=30 uv run public-spending enrich-legacy \
  --analysis-directory data/analysis/9ebe8c97ed2a43029f05a6296c313b13 \
  --enrichment-directory data/enrichment/0a1c9550d1b7451a968f95d21f628e38 \
  --documents-directory data/documents/22181a9883134615828d6c680355315d
```

`--legacy-limit N` limita observações; zero processa todo o conjunto selecionado. `--offline` usa exclusivamente o cache. Cada execução cria um novo `data/legacy/<ID>/`, com hashes de entradas, respostas, código e saídas. O manifesto registra também taxa, timeout e tentativas efetivos. Uma retomada reutiliza respostas íntegras; falhas anteriores permanecem em seus snapshots.

O comando confere a filiação da análise, do enriquecimento e da aquisição documental. A fila de cobertura conserva todo o piloto, incluindo observações não selecionadas para esse complemento e as adiadas por limite.

## Fontes e campos

As operações constam do [contrato oficial do Compras.gov.br](https://dadosabertos.compras.gov.br/swagger-ui/index.html), preservado com hash e copiado para o novo snapshot:

| Recurso | Seleção e evidência |
|---|---|
| `/modulo-legado/2.1_consultarItemLicitacao_Id` | Identidade do item, CATMAT, UASG, unidade e campos de fornecedor quando presentes |
| `/modulo-legado/4.1_consultarItensPregoes_Id` | Descrição detalhada, unidade, quantidade, situação e data de homologação e valores originais do pregão |
| `/modulo-legado/6.1_consultarItensComprasSemLicitacao_Id` | Item, quantidade, unidade e fornecedor de compra direta; valores estimados permanecem estimados |

A modalidade vem do campo oficial da pesquisa preservada, não de posições presumidas dentro do número da compra. Cada consulta usa compra e item exatos. As rotas `_Id` não recebem paginação fictícia: uma resposta anunciada como truncada é recusada e registrada como falha.

## Identificadores com zero inicial

A política `legacy-evidence-v2` distingue o ID original da observação de `official_purchase_id`, usado na consulta. Uma representação alternativa só é proposta quando a pesquisa preservada contém `idCompra` como inteiro, `idCompraItem` textual idêntico ao da observação, número de item explícito e UASG correspondente. O prefixo do item, removido seu sufixo de cinco dígitos confirmado pelo número oficial, precisa corresponder numericamente ao ID original e conservar a UASG com seus zeros iniciais.

Isso produz uma hipótese de consulta, não uma identidade aprovada. Ela só recebe `confirmed_source_alias` se a API devolver compra e item exatos nessa representação; caso contrário permanece `unconfirmed_source_alias`. A evidência de origem fica em `purchase_identity_evidence`. Não há preenchimento genérico de zeros, alteração dos IDs do snapshot ou transferência das revisões para novos pares. A representação numérica da UASG no legado é comparada no domínio de seis dígitos, preservando o valor bruto.

Os identificadores permanecem texto no Parquet. Ao importar CSV, manter essas colunas como texto evita perder zeros iniciais ou precisão numérica.

## Limites da conferência

O fluxo confere identidades de compra/item, CATMAT, UASG, identificação do fornecedor quando demonstrada, situação e data do pregão. Nomes de empresas não substituem CPF/CNPJ; identificador ausente continua desconhecido. Itens ou resultados múltiplos permanecem ambíguos.

`valor_homologado_item` é preservado literalmente. A coincidência com o preço unitário da pesquisa, com preço × quantidade ou com ambos é registrada apenas como diagnóstico. Não se divide o valor por quantidade nem se promove seu conceito a preço unitário homologado sem evidência suficiente. Quantidade um torna essas duas hipóteses numericamente indistinguíveis.

A interpretação numérica aceita apenas o formato decimal com ponto observado na fonte. Separadores ambíguos, valores não finitos, zero e valores negativos ficam pendentes, com o texto original preservado. Quantidade, preço, unidade e tipo da observação de partida não são sobrescritos.

Todos os registros conservam `price_semantics_decision=pending_documentary_review`; a execução mantém `statistical_analysis_ready=false`. Recuperar o registro é diferente de demonstrar a equivalência do produto ou das condições de fornecimento.

## Artefatos

| Artefato | Conteúdo |
|---|---|
| `legacy_checks.parquet` / `.csv` | Observações selecionadas, dados originais, registros recuperados, diagnósticos e bloqueios restantes |
| `legacy_coverage.parquet` / `.csv` | Todo o piloto com recuperação, pendência, estado fora deste complemento ou adiamento por limite |
| `api_contract.json` | Cópia do contrato utilizado, com hash no manifesto |
| `legacy_manifest.json` | Filiação, parâmetros efetivos, código, respostas, saídas, contagens e condição de saída pendente |

```sh
uv run python scripts/verify_validation.py data/legacy/ID_DA_EXECUCAO
```

O verificador confere os hashes, o universo do piloto, os valores originais e a ausência de promoção indevida da semântica. As revisões documentais continuam usando o [histórico versionado](documentary_reviews.md); este complemento não altera nem transfere essas decisões automaticamente.

A coluna `control_status` do coletor documental passou a ser gravada na fila de aquisição, corrigindo sua gravação como coluna nula no inventário. O fluxo de legado permanece compatível com os snapshots já publicados: a ausência de controle é determinada pelo campo `pncp_control` preservado, sem exigir regenerar os anexos.

## Resultado do ciclo de 16/11/2026

Execução online: `10e2e11d701d4b4e9007bf51799b5ab8`. Consolidação reproduzida offline: `f7199de8e48b4c89807dd09c17a2b989`. Foram tratadas 266 observações: 192 referências com item/resultado ausente ou ambíguo na checagem moderna e 74 alvos sem controle PNCP. O recorte por ano do preço contém 213 observações de 2023, 48 de 2024 e cinco de 2025.

| Recuperação | Alvos | Referências | Total |
|---|---:|---:|---:|
| Item e registro de pregão | 73 | 142 | 215 |
| Somente item | 1 | 38 | 39 |
| Somente registro de pregão | 0 | 2 | 2 |
| Nenhum registro inequívoco | 0 | 10 | 10 |
| Total | 74 | 192 | 266 |

São 254 itens recuperados e 217 registros de itens de pregão, com sobreposição entre essas contagens. Os dois casos com registro de pregão, mas sem item inequívoco, têm ambiguidade de item na resposta. A fila conserva também as 828 observações do piloto que não precisavam desse complemento, totalizando 1.094.

Foram demonstrados identificadores de fornecedor em 56 observações; em 209 ficaram desconhecidos e em uma houve conflito. Entre os bloqueios sobrepostos há 217 valores de pregão com semântica unitária não demonstrada, seis registros sem situação homologada, seis valores/quantidades inválidos ou ausentes, nove datas fora do estrato e quatro datas desconhecidas. Dez casos continuam sem registro inequívoco nas rotas consultadas; isso não demonstra inexistência da compra.

Na comparação numérica, 139 valores coincidem com o preço unitário da pesquisa, 11 coincidem tanto com o preço unitário quanto com o total porque a quantidade é um, 61 diferem de ambos e 55 não são avaliáveis. Essa classificação não altera o preço original nem decide a relação entre eventos.

Treze observações exigiram investigar perda de zero inicial: sete representações alternativas foram confirmadas pela API e seis continuam sem confirmação. As demais 253 usaram o identificador original. A execução final preservou 495 respostas e terminou sem falhas de consulta. A primeira execução, `8565577377f84b62b3cbd4112737cbd4`, conserva três falhas transitórias e os resultados anteriores à confirmação das representações alternativas.

A reprodução offline confirmou igualdade de todos os 266 registros, desconsiderando apenas `checked_at`, e dos hashes das respostas e entradas. Os dois snapshots foram verificados sem alteração dos pais. Validação de software: 120 testes aprovados, um live ignorado, Ruff e mypy aprovados. Os detalhes estão na [evidência consolidada](evidence/legacy-recovery-20261116.json).

Nenhum par foi aceito por este fluxo. A checagem moderna continua preservada com suas 205 pendências; a nova evidência deve fundamentar decisões documentais, não reclassificá-las automaticamente. Os próximos trabalhos são demonstrar fornecedor e semântica dos valores, conferir especificações/condições e realizar a avaliação independente prevista no [roteiro](next_steps.md).
