# Public Spending Intelligence — aquisição e exploração de preços

Pipeline Python e painel D3 para investigar como os preços unitários das compras da UFC variam ao longo do tempo e entre universidades federais. O recorte vai de **2022 a 30/11/2026** e cobre a UASG **153045** (órgão cadastral 26233). [Objetivo e recorte original](docs/analysis_scope.md) · [Ampliação para 2022–2026](documentacao/incremento-2022-2026.md)

## Painel interativo

Abra o [arquivo do painel](docs/painel/index.html) no GitHub, clique em **Download raw file** e abra o HTML no navegador. O painel funciona offline e permite filtrar os gráficos, consultar os registros de origem e exportar a seleção em CSV.

A versão atual reúne **6.371 observações de preço da UFC**, **2.247 comparações com outras universidades** e **404 comparações entre pares de anos**. [Resultados e reprodução](docs/next_steps.md#painel-entregue-para-a-disciplina)

![Mapa do painel com a contagem de comparações por UF da unidade compradora de referência](docs/figures/mapa-referencias-painel.png)

O mapa mostra a cobertura das referências nas **27 UFs**. Uma comparação pode aparecer em mais de um estado quando sua amostra inclui unidades compradoras de UFs diferentes.

## Exploração e primeiras visualizações concluídas

A exploração inicial, de **2023 a 2025**, aproveitou **481 observações homologadas** recuperadas de resultados oficiais. Encontrou **166 alvos** com candidatos universitários de mesma descrição normalizada, ano, unidade e tipo de preço. Seis grupos foram selecionados pela disponibilidade de dados. [Relatório da exploração](docs/exploration.md) · [Análise inicial de diferenças de preço](docs/price_disparities.md)

![Preços unitários homologados da UFC e das referências externas nos seis grupos selecionados](docs/figures/exploration-20261122/04_prices.png)

Cada ponto representa uma observação. No sal refinado, por exemplo, a UFC registrou **R$ 1,10/kg**, ante **R$ 1,75 a R$ 2,67/kg** nas duas referências. Diferenças assim orientam a conferência de documentos e condições da compra. [Preços dos produtos selecionados](docs/exploration.md#preços-dos-produtos-selecionados)

<details>
<summary>Ver mais gráficos da exploração de 2023–2025</summary>

**Cobertura por classe de material**

![Contagem de observações incluídas e excluídas por classe de material](docs/figures/exploration-20261122/02_categories.png)

**Disponibilidade de candidatos universitários**

![Disponibilidade de referências universitárias por ano e tipo de preço](docs/figures/exploration-20261122/03_availability.png)

**Preço e quantidade**

![Dispersão de preços unitários e quantidades nos seis grupos selecionados](docs/figures/exploration-20261122/05_quantities.png)

**Composição institucional**

![Contagem de referências por instituição nos grupos selecionados](docs/figures/exploration-20261122/06_institutions.png)

</details>

```sh
uv run public-spending explore \
  --consolidated-directory data/consolidated/7ddaf3a2a0f244e9aad3f8c6e09fc451 \
  --enrichment-directory data/enrichment/0a1c9550d1b7451a968f95d21f628e38

uv run python scripts/verify_validation.py \
  data/exploration/56a8ad04027344068de36773c6c1537e
```

A execução gera seis figuras em PNG/SVG, nove tabelas em CSV/Parquet e o relatório offline em `data/exploration/<ID>/report.html`. Os resultados são exploratórios. A equivalência dos itens depende de conferência documental.

## Triagem dos itens sem preço consolidado

O comando offline `triage` vinculou resultados homologados e itens de contrato aos registros da base original. **791 itens sem CATMAT** entraram na fila de revisão. O painel mostra quantidade, tipo de preço, situação e fonte de cada evidência. [Critérios e reprodução da triagem](docs/next_steps.md#triagem-dos-itens-sem-preço-na-base-consolidada)

## Consolidação concluída

Na base inicial, de **2023 a 2025**, a consolidação incluiu **3.246 das 3.557 observações da UFC com preço positivo** (91,26%) e **274.985 referências externas**. As **7.210 observações-alvo** continuam representadas na cobertura, incluindo **3.653 sem preço**. [Resultado e dicionário da consolidação](docs/data_consolidation.md)

![Cobertura anual da base inicial com observações incluídas, excluídas e sem preço](docs/figures/exploration-20261122/01_coverage.png)

O gráfico também mostra registros datados de 2026 que já estavam na coleta inicial. Eles ficaram fora do recorte analítico de 2023 a 2025. [Cobertura por ano](docs/exploration.md#cobertura-por-ano)

```sh
uv run public-spending consolidate \
  --analysis-directory data/analysis/9ebe8c97ed2a43029f05a6296c313b13 \
  --stage2-directory data/stage2/4f0842ef235b481db7cdada4ae171862

uv run python scripts/verify_validation.py \
  data/consolidated/7ddaf3a2a0f244e9aad3f8c6e09fc451
```

Cada execução grava um snapshot em `data/consolidated/<ID>/`, com tabelas, política, motivos de exclusão e hashes. Pendências documentais mantêm 48 alvos apenas na exploração descritiva. Preços homologados e preços da pesquisa são analisados separadamente.

## Aquisição e preparação anteriores

A ampliação de unidades e as tabelas completas para exploração foram entregues: veja o [encerramento da aquisição e suas ressalvas](docs/acquisition_completion.md) e o [dicionário e exemplos de consulta](docs/price_tables.md). `analyze` agora gera observações, grupos exploratórios, cobertura por alvo e lacunas em CSV e Parquet, além do piloto. Downloads públicos do Portal podem ser incorporados com `portal`, sem chave de API.

O piloto e sua triagem podem ser reproduzidos sobre o snapshot auditado. [Resultado e limitações do piloto](docs/matching_2023_2025.md) · [Roteiro de exploração](docs/next_steps.md)

```sh
# Offline: lê o snapshot existente e escreve em data/analysis/<ID próprio>/.
OUTPUT_DIR=data/ufc-2023-2025 uv run public-spending analyze \
  --run-id 90370d170cad49e5830ff1867a45ab37
```

`analyze` lê uma extração completa, identificada por `--run-id`, e salva os derivados em um novo snapshot. O manifesto guarda os parâmetros, as regras e os hashes usados na execução. `--analysis-output` escolhe o diretório de saída e `--pilot-limit` limita os CATMATs do piloto.

O resultado inclui tabelas de elegibilidade, atributos, conversões de unidade, pares e cobertura, além de `review_sample.csv`. [Tabelas e critérios de comparação](docs/matching_2023_2025.md)

As regras excluem incompatibilidades conhecidas e registram as pendências. CATMAT, descrição e proximidade de preços ajudam a selecionar candidatos para revisão.

## Instalação e configuração

```sh
uv sync
touch .env
# Edite .env, mantendo credenciais fora do Git, e exporte as variáveis:
set -a
. ./.env
set +a
uv run public-spending check
```

O projeto requer **Python 3.12 ou superior**. O `uv sync` usa as versões fixadas em `uv.lock`. O shell carrega o `.env` conforme o exemplo acima. A consolidação e a exploração funcionam offline.

As opções de recorte, UASG, diretório de saída e limites de requisições estão em [`src/public_spending/config.py`](src/public_spending/config.py).

## Operação

```sh
# Primeiro: validação pequena, primeira página por descoberta, itens completos das compras retornadas.
START_DATE=2025-01-01 END_DATE=2025-12-31 OUTPUT_DIR=data/sample uv run public-spending sample

# Coleta paginada de todo o intervalo configurado (padrão 2023-01-01 até 2025-12-31):
uv run public-spending collect

# Somente UFC, antes das referências:
uv run public-spending collect --stage target

# Retomar: repetir o MESMO comando/configuração. Páginas já concluídas são reutilizadas.
uv run public-spending collect

# Atualização explícita da fonte; preserva bytes anteriores e snapshots de cada execução:
uv run public-spending collect --refresh

# Reprocessar sem rede a última execução, inclusive se interrompida:
uv run public-spending normalize
uv run public-spending report
# Uma execução específica:
uv run public-spending normalize --run-id ID

uv run pytest -q
uv run ruff check src tests
uv run mypy src
```

`sample` é sempre parcial: consulta apenas primeira janela de até 365 dias, modalidade 5, primeira página das compras modernas/legadas/diretas e um código de material para referências. Inspecione brutos e relatório antes da coleta integral. `collect` percorre todas as páginas informadas e todas as modalidades configuradas, sem limite fixo de páginas. Não execute simultaneamente duas coletas no mesmo OUTPUT_DIR. O modo `check` confirma a identidade e acesso ao Compras; PNCP é testado por identidade concreta durante a coleta. Transparência informa disponibilidade de credencial, sem afirmar conectividade autenticada não testada.

## Arquitetura e arquivos

- `config.py`: configuração e limites; `clients/http.py`: conexões, timeout, taxa, Retry-After, backoff e jitter; `clients/compras.py`: paginação específica e respostas _Id.
- `pipeline/collect.py`: validação de identidade, descoberta moderna e legada, itens/resultados, vínculo PNCP e referências federais por CATMAT.
- `pipeline/normalize.py`, `validate.py`: esquema canônico, validação estrita e métricas; `storage.py`: checkpoint SQLite e arquivo bruto imutável; `cli.py`: comandos.
- `data/raw/<consulta>/<página>-<sha256>.json`: bytes exatos recebidos; não regravados quando mudam os dados. Consulta inclui filtros e escopo. Metadados de URL, parâmetros, horário e página estão em `state.sqlite`.
- `data/processed/<run_id>/<recurso>.parquet`: tabelas independentes `uasg`, `purchases`, `items`, `results`, `legacy_purchases`, `legacy_items`, `direct_purchases`, `direct_items`, `references`, `catalog`, `pncp` quando houver registros válidos. Recurso ausente não implica zero de cobertura.
- `data/reports/<run_id>.json`: estado, falhas, contagens por recurso/ano/fonte, cobertura por campo, duplicatas, ressalvas e limites. `*-quarantine.json`: rejeitados e localização do bruto.

Cada tabela preserva `source`, `resource`, `source_key`, `purchase_id`, `item_id`, `raw_path`, `source_url`, `query_id`, `collected_at`, `original_fields` e qualidade. Identificadores tratados como texto. `original_fields` permite distinguir campo ausente, nulo e zero; valores decimais são serializados como texto nesse campo, enquanto os bytes originais estão no bruto. Preços e quantidades no Parquet usam decimal128(38,8); valores fora da precisão são rejeitados, nunca arredondados silenciosamente. Datas normalizadas em ISO 8601 como texto preservam offset quando fornecido; ausência de offset significa fuso desconhecido.

Chaves são documentadas no inventário. Deduplicação ocorre dentro de cada recurso, sem fundir endpoints diferentes silenciosamente. O mesmo `purchase_id`/`item_id` pode aparecer em legado e moderno; contagens por recurso **não são somáveis como compras/itens únicos**. A descrição nunca define identidade. PNCP se relaciona por `pncp_control`; resultados se relacionam por `item_id`. Unidade e descrição do resultado devem ser buscadas em `items`, sem expandir resultados 1:N em preço único. O catálogo é ligado por CATMAT e contém PDM.

`estimated_unit_price`, `estimated_total`, `homologated_unit_price`, `homologated_total` e `reference_unit_price` são independentes. Não há divisão de total por quantidade. `price_type=praticado_pesquisa_preco` identifica o módulo oficial de preços praticados, sem equiparação a pagamento. Campos legados ambíguos ficam apenas no bruto/original_fields. Referências federais incluem a própria UFC quando retornada: para base comparativa externa filtre `uasg != UASG_CODE`, mesma unidade/capacidade e condições comparáveis; CATMAT sozinho não prova equivalência. Status de cancelamento permanecem no original e `status_source`.

## Cobertura, recuperação e limites

Compras usa `resultado/totalPaginas`, página inicial 1; respostas _Id não recebem paginação inventada e falham se indicarem truncamento. Respostas vazias 204 são registradas como vazias. Não se usa HTML scraping. A janela de 365 dias foi descoberta por erro HTTP 400 real. Compras modernas retornam código de órgão diferente do cadastro: o filtro é a UASG. Recursos legados diretos filtram ano do aviso; publicação fora do intervalo é preservada no bruto e excluída do processado, publicação desconhecida fica com ressalva. Isso não demonstra cobertura exata por data de publicação para esses registros.

`partial` significa amostra ou erros de recursos; `failed` significa interrupção; `target_complete` significa somente compras/itens/resultados; `complete` significa percurso concluído dos endpoints/filtros configurados, não garantia de completude dos sistemas oficiais. Checkpoints são gravados página a página; reexecuções reutilizam páginas e geram novas execuções, sem multiplicar registros na mesma tabela. Cada execução fixa as páginas usadas, inclusive após refresh posterior. Requisições de URL e parâmetros exatamente iguais podem ser reaproveitadas entre configurações, com o horário original preservado. `query_status` registra total esperado, recebido e conclusão por consulta. Mudanças na ordenação da fonte durante paginação podem causar lacunas: o servidor não oferece snapshot. Use refresh periódico; não há suposição de atualização por data sem validação da semântica da fonte.

O Portal da Transparência foi investigado via OpenAPI; a integração financeira permanece pendente de consulta autenticada e comprovação de vínculo (UG, modalidade, número e documento). Mesmo com chave presente, esta versão não consulta finanças. As fontes sem credencial prosseguem. Empenho, liquidação e pagamento não são inferidos de contratos. Documente uma execução autenticada antes de habilitar esse enriquecimento.

Compras e licitações do Portal também são obtidas por ZIPs públicos mensais. O comando abaixo preserva arquivos e hashes, filtra a UASG do snapshot e registra vínculos exatos de itens, sem substituir seus preços. Os meses anunciados são descobertos nas páginas oficiais; falhas de acesso e períodos não anunciados tornam a cobertura complementar parcial.

```sh
OUTPUT_DIR=data/ufc-2023-2025 uv run public-spending portal \
  --run-id 90370d170cad49e5830ff1867a45ab37
# Reprocessar somente as listagens e os ZIPs locais, sem rede:
OUTPUT_DIR=data/ufc-2023-2025 uv run public-spending portal \
  --run-id 90370d170cad49e5830ff1867a45ab37 --offline
```

[Resultado efetivo da validação](docs/validation_results.md) distingue amostra e período integral. Dados locais são ignorados pelo Git; preserve o diretório OUTPUT_DIR inteiro para manter rastreabilidade e retomada.


## Execução de 2023–2025

A extração inicial cobre 2023–2025. [Resultados e lacunas](docs/extraction_2023_2025.md).

```sh
START_DATE=2023-01-01 END_DATE=2025-12-31 OUTPUT_DIR=data/ufc-2023-2025 \
  PAGE_SIZE=500 REQUEST_TIMEOUT=90 MAX_RETRIES=3 RATE_LIMIT_PER_MINUTE=120 \
  PNCP_ENABLED=false uv run public-spending collect
OUTPUT_DIR=data/ufc-2023-2025 uv run public-spending report
```

Durante essa execução, o PNCP retornou HTTP 429. A opção `PNCP_ENABLED=false` suspende novas consultas ao PNCP e permite reutilizar as já preservadas.

O `extraction_plan.json` documenta os códigos CATMAT encontrados e os selecionados para consultas de referência. O relatório `*-readiness.json` descreve a disponibilidade de preços e referências por CATMAT e ano.

`target_price_observations.parquet` vincula itens, resultados e observações da UFC pelos identificadores oficiais. Estimativas ficam em campos próprios.

## Revisões documentais versionadas

O comando offline `review` incorpora um histórico JSON de decisões sobre pares existentes e gera um novo snapshot de comparabilidade, preservando a análise original, documentos com hash e decisões automáticas. Consulte o [formato, validações e limites](docs/documentary_reviews.md). A certificação documental da política anterior permanece pendente; a consolidação acadêmica usa esses resultados como indicadores e exclusões locais.

## Obtenção dirigida e validação dos dados

O piloto ampliado usa `analyze --pilot-strategy stratified` para selecionar alvos dos três anos, com diagnóstico integral e partições por compra. `enrich-pilot --analysis-directory ...` recupera resultados oficiais e cadastros dos comparadores, preservando conflitos e respostas em novos snapshots. O coletor `scripts/collect_pilot_documents.py` preserva anexos PNCP por controle oficial; os fluxos permitem reprodução offline. `scripts/check_document_archives.py` confere CRC dos ZIPs, indexa seus arquivos internos e verifica parcialmente os marcadores dos PDFs. `review` também produz cobertura documental de todo o universo-alvo. Consulte [procedimentos, resultados e limites](docs/data_validation.md) e a [política de semântica](docs/price_semantics_policy.md). No escopo acadêmico atual, a análise exploratória usa `consolidate`, mantendo explícitas as limitações de equivalência.

O comando `enrich-legacy` complementa os itens/resultados ausentes nas rotas modernas e os alvos selecionados sem controle PNCP. Recupera evidência de itens e pregões, trata representações de ID com zero inicial mediante confirmação oficial e preserva preço, unidade, quantidade e tipo originais. Consulte [execução, resultados e bloqueios do legado](docs/legacy_evidence.md). A coincidência numérica de valores não aprova equivalência nem demonstra sozinha semântica unitária.

A [avaliação independente automatizada de 16/11](docs/stage2_validation.md) foi executada sobre 68 pares reservados e seis casos dirigidos adicionais. `scripts/finalize_stage2.py` preserva os 740 pares e todos os 7.210 alvos; nenhum par foi certificado segundo aquela política. Em 22/11, o usuário priorizou o escopo da disciplina: a [consolidação acadêmica](docs/data_consolidation.md) foi concluída, preservando esses pareceres e retirando os casos problemáticos dos grupos exploratórios. O [roteiro atualizado](docs/next_steps.md) passa às análises e visualizações.
