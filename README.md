# Public Spending Intelligence — aquisição e comparabilidade

Pipeline Python para compras da UFC de **2023, 2024 e 2025**, voltada à preparação de comparações de preços entre itens equivalentes e outras universidades. [Objetivo e recorte](docs/analysis_scope.md). Escopo: coleta, qualidade, elegibilidade e piloto de comparabilidade; sem dashboard ou classificação de irregularidades. UASG 153045 e órgão cadastral 26233 confirmados em 09/11/2026 na API oficial. [Inventário técnico](docs/api_inventory.md) contém parâmetros, campos, paginação e limitações.

## Próxima etapa

A ampliação de unidades e as tabelas completas para exploração foram entregues: veja o [encerramento da aquisição e suas ressalvas](docs/acquisition_completion.md) e o [dicionário e exemplos de consulta](docs/price_tables.md). `analyze` agora gera observações, grupos exploratórios, cobertura por alvo e lacunas em CSV e Parquet, além do piloto. Downloads públicos do Portal podem ser incorporados com `portal`, sem chave de API.

O [guia de próximos passos](docs/next_steps.md) define o fluxo de elegibilidade, comparação de produtos/unidades, referência estatística, sinais de anomalia, revisão documental e dashboard. A preparação e a triagem do piloto já podem ser executadas sobre o snapshot auditado. [Resultado e limitações do piloto](docs/matching_2023_2025.md). A próxima etapa é revisar os documentos dos pares e definir a política de qualidade antes de aprovar comparações.

```sh
# Offline: lê o snapshot existente e escreve em data/analysis/<ID próprio>/.
OUTPUT_DIR=data/ufc-2023-2025 uv run public-spending analyze \
  --run-id 90370d170cad49e5830ff1867a45ab37
```

`analyze` exige um ID explícito, extração completa e relatório de integridade verificado. Não executa `normalize`, não coleta dados e recusa escrever dentro da aquisição. `--analysis-output` muda a raiz dos derivados; `--pilot-limit` limita a quantidade de CATMATs, escolhidos pela cobertura real de equipamentos de informática. Cada execução gera um ID novo e registra hashes dos arquivos de entrada, código efetivo, regras, parâmetros e saídas. O manifesto registra o commit disponível em `git_head`; nas execuções anteriores ao primeiro commit, esse campo é nulo e os hashes do código identificam a versão.

Os derivados incluem `eligibility.parquet` para todo o universo-alvo, `reference_eligibility.parquet` para todas as referências, `normalized_attributes.parquet`, `unit_conversions.parquet`, `comparison_pairs.parquet`, `target_coverage.parquet`, `coverage.json`, `matching_quality.md` e `review_sample.csv`. A normalização cobre todos os alvos e as referências do piloto. As colunas de evidência, motivos e origens usam JSON textual dentro dos Parquets. Preços/quantidades originais continuam decimais; derivados de conversão são texto decimal com política de precisão explícita.

Nesta versão, incompatibilidades conhecidas são rejeitadas e os demais pares precisam de revisão documental. Não há aprovação automática por CATMAT, descrição ou proximidade de preços. O relatório distingue falta de elegibilidade, itens fora do piloto e pares pendentes; a amostra de revisão é entregue sem decisões humanas preenchidas. Tipos de preço diferentes continuam separados. Unidades ausentes, ainda não suportadas ou contraditórias impedem a elegibilidade inicial; isso não comprova um erro na fonte.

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

Python >=3.12, ambiente `.venv` criado por uv; `uv.lock` fixa as versões. Dependências de execução: httpx (HTTP) e PyArrow (Parquet). SQLite é da biblioteca padrão. Não requer banco servidor, pandas ou DuckDB. O `.env` não é carregado automaticamente: exporte-o no shell conforme acima.

Variáveis: `UASG_CODE`, `ORGAO_CODE`, `START_DATE`, `END_DATE` (padrão 2025-12-31), `CATEGORY_KEYWORDS`, `OUTPUT_DIR`, `REQUEST_TIMEOUT`, `MAX_RETRIES`, `RATE_LIMIT_PER_MINUTE`, `PAGE_SIZE`, `MODALITIES`, `PORTAL_TRANSPARENCIA_API_KEY`, `PNCP_ENABLED`. Valores padrão e validações estão em `src/public_spending/config.py`. `.env` e `.env.example` são arquivos locais ignorados pelo Git. Intervalos inclusivos; datas ISO. Categorias apenas sinalizam `category_match`, nunca descartam dados. CATMAT/PDM e unidade permanecem disponíveis para seleção posterior; palavras-chave não estabelecem equivalência.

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

Amostras iniciais são apenas validação histórica. A extração ampliada foi concluída; os resultados e as lacunas estão em [extraction_2023_2025.md](docs/extraction_2023_2025.md).

```sh
START_DATE=2023-01-01 END_DATE=2025-12-31 OUTPUT_DIR=data/ufc-2023-2025 \
  PAGE_SIZE=500 REQUEST_TIMEOUT=90 MAX_RETRIES=3 RATE_LIMIT_PER_MINUTE=120 \
  PNCP_ENABLED=false uv run public-spending collect
OUTPUT_DIR=data/ufc-2023-2025 uv run public-spending report
```

PNCP retornou HTTP 429 na execução ampliada; `PNCP_ENABLED=false` suspende novas consultas complementares e reutiliza as já armazenadas. O cliente Compras reduz a taxa após 429, respeita Retry-After e recupera gradualmente o limite configurado após sucessos. O padrão permanece conservador (30/min); 120/min é o teto local desta execução, não um limite oficial publicado.

`extraction_plan.json` registra todos os CATMAT recuperados, os códigos selecionados para referências e cada operação. Comparadores são recuperados pelo CATMAT exato, esfera federal e período completo; PDM não prova equivalência. Materiais sem resultado de aquisição continuam preservados em `items`; não exigem a mesma extração de comparadores que materiais com homologação ativa e preço positivo. Materiais legados são incluídos na pesquisa para tentar recuperar o preço efetivo.

Após normalizar, `target_price_observations.parquet` reúne itens, resultados e observações da UFC por identificadores oficiais, sem substituir preço ausente por estimativa. O relatório `*-readiness.json` mede preços disponíveis e candidatos de outras instituições/universidades por CATMAT/ano. Classes, grupos de catálogo e dados originais permitem restringir categorias posteriormente. Referências são normalizadas em lotes com deduplicação temporária SQLite para limitar memória; Parquet é gravado em lotes de mil registros.

A análise de anomalias ainda exige validar equivalência de descrição, unidade/capacidade, quantidade e época. Os arquivos não atribuem um preço padrão nem uma irregularidade automaticamente.

## Revisões documentais versionadas

O comando offline `review` incorpora um histórico JSON de decisões sobre pares existentes e gera um novo snapshot de comparabilidade, preservando a análise original, documentos com hash e decisões automáticas. Consulte o [formato, validações e limites](docs/documentary_reviews.md). A condição de saída documental da etapa 2B permanece pendente.

## Obtenção dirigida e validação dos dados

O piloto ampliado usa `analyze --pilot-strategy stratified` para selecionar alvos dos três anos, com diagnóstico integral e partições por compra. `enrich-pilot --analysis-directory ...` recupera resultados oficiais e cadastros dos comparadores, preservando conflitos e respostas em novos snapshots. O coletor `scripts/collect_pilot_documents.py` preserva anexos PNCP por controle oficial; os fluxos permitem reprodução offline. `scripts/check_document_archives.py` confere CRC dos ZIPs, indexa seus arquivos internos e verifica parcialmente os marcadores dos PDFs. `review` também produz cobertura documental de todo o universo-alvo. Consulte [procedimentos, resultados e limites](docs/data_validation.md) e a [política de semântica](docs/price_semantics_policy.md). A equivalência documental e a avaliação independente continuam sendo requisitos para iniciar as análises estatísticas.
