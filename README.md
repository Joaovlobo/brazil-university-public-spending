# Observatório de Preços — Compras Públicas da UFC (2022–2026)

**Acesse o dashboard online:** [GitHub Pages](https://joaovlobo.github.io/brazil-university-public-spending/)

Pipeline aberto em Python e painel interativo em **D3.js** desenvolvidos para a disciplina de **Visualização de Dados** (Universidade Federal do Ceará — UFC). O projeto coleta, normaliza, audita e visualiza os preços registrados nas compras da **UFC (UASG `153045`, órgão cadastral `26233`)** entre **01/01/2022 e 30/11/2026**, comparando-os com compras de outras universidades federais brasileiras, com o histórico da própria instituição e com a rede de contratos de serviços assinados.

> **Nota metodológica:** Todas as diferenças percentuais e rankings exibidos têm caráter **exploratório**. Diferenças de preço não comprovam superfaturamento nem irregularidade: a interpretação conclusiva depende da conferência documental de especificações técnicas, embalagem comercial, escala da compra, região e execução contratual.

---

## Sumário

- [Visão geral e números do painel](#visão-geral-e-números-do-painel)
- [Objetivos e perguntas de análise](#objetivos-e-perguntas-de-análise)
- [Painel interativo (D3.js)](#painel-interativo-d3js)
- [Visualizações e exemplos do painel](#visualizações-e-exemplos-do-painel)
- [Fontes oficiais e coleta de dados](#fontes-oficiais-e-coleta-de-dados)
- [Auditorias, validação e revisão documental](#auditorias-validação-e-revisão-documental)
- [Como instalar e rodar os scripts (pipeline completo 2022–2026)](#como-instalar-e-rodar-os-scripts-pipeline-completo-20222026)
- [Estrutura do repositório e documentação](#estrutura-do-repositório-e-documentação)

---

## Visão geral e números do painel

| Indicador do snapshot atual | Quantidade |
|---|---:|
| Recorte temporal das observações | **01/01/2022 a 30/11/2026** |
| Observações da UFC na visão de cobertura | **10.434** (**6.371** incluídas na base limpa) |
| Comparações **Entre universidades** (total / utilizáveis / em revisão) | **2.247** (**1.916** utilizáveis · **331** em revisão) |
| Comparações **Histórico da UFC** (total / utilizáveis / em revisão) | **404** (**375** utilizáveis · **29** em revisão) |
| Estados (UFs) com universidades de referência | **27** (0 referências sem UF) |
| Itens sem preço consolidado na fila de triagem | **850** registros utilizáveis (**1.204** vínculos de evidência) |
| Piloto **Contratos de serviços** (Portal da Transparência) | **52** contratos · **14** fornecedores · **10** grupos · **60** itens |
| Revisão documental da fila original (402 comparações) | **20** confirmadas · **35** conflitos documentados · **347** pendentes |
| Revalidação de aumentos acima de 100% (14 comparações) | **7** confirmadas · **7** em revisão |
| Revalidação de itens não alimentícios (21 comparações) | **7** reincluídas · **14** em revisão |
| Revalidação de componentes, ferramentas e materiais de laboratório (17 comparações) | **5** reincluídas · **12** em revisão |
| Revalidação de unidades e equipamentos de laboratório (13 comparações) | **4** reincluídas · **9** em revisão |

---

## Objetivos e perguntas de análise

O projeto foi estruturado para responder a cinco perguntas centrais sobre compras públicas universitárias, combinando engenharia de dados reprodutível e visualização exploratória:

1. **Comparação externa (*Entre universidades*):** Como os preços unitários registrados pela UFC se comparam à mediana de outras universidades federais no mesmo ano, para o mesmo código CATMAT, descrição normalizada, unidade-base e conceito de preço?
2. **Evolução interna (*Histórico da UFC*):** Como variaram os preços pagos pela própria UFC em anos diferentes para os mesmos itens?
3. **Transparência de cobertura (*Cobertura e triagem*):** Qual parcela das compras da UFC possui preço utilizável nas bases abertas, por que determinados registros ficam de fora e quais evidências complementares existem para itens sem preço?
4. **Rede de fornecimento (*Contratos de serviços*):** Quais fornecedores (identificados por CNPJ) foram contratados pela UFC para cada grupo de serviços registrados no Portal da Transparência?
5. **Rastreabilidade e auditoria:** Até que ponto anomalias extremas vêm de diferenças reais de preço versus erros de unidade/embalagem nos cadastros oficiais (ex.: um frasco de 500 g cadastrado como 1 g)?

Documentos de escopo: [Objetivo e recorte original](docs/analysis_scope.md) · [Ampliação para 2022–2026](documentacao/incremento-2022-2026.md)

---

## Painel interativo (D3.js)

O painel principal está em **[docs/painel/index.html](docs/painel/index.html)** — um arquivo HTML autocontido com **D3.js** e os dados auditados embutidos, que funciona **100% offline** diretamente no navegador (sem servidor ou banco de dados).

### Como abrir

- **Pelo GitHub:** abra [docs/painel/index.html](docs/painel/index.html), clique em **Download raw file** e abra o arquivo baixado no navegador.
- **Localmente:** após clonar o repositório, abra `docs/painel/index.html` diretamente no navegador (ou `data/dashboard/index.html` após rodar o script de build).

### Recursos da interface (`dashboard/`)

- **Quatro visões coordenadas:** *Entre universidades*, *Histórico da UFC*, *Cobertura e triagem* e *Contratos de serviços*.
- **Filtros cruzados interativos:** busca por item/CATMAT, ano, categoria, classe CATMAT, universidade de referência, estado (UF), tipo de preço, unidade padronizada e status de revisão de preços (*Utilizáveis*, *Validação documental* e *Em revisão*). Clicar em qualquer barra, ponto, célula, estado ou aresta das redes filtra todo o painel.
- **Tema claro e escuro:** alternância rápida por ícone de sol/lua no cabeçalho, respeitando a preferência do sistema operacional.
- **Acessibilidade e transparência:** navegação por teclado nos gráficos (`Tab`, setas, `Enter`, `Esc`), modal de detalhes por item com links diretos para o PNCP e Compras.gov.br, e exportação da seleção atual em **CSV**.

---

## Visualizações e exemplos do painel

### Resumo das visualizações

| Visão | Gráfico | O que mostra |
|---|---|---|
| **Entre universidades** | **Diferenças ao longo do tempo** | Mediana mensal das diferenças percentuais frente às demais universidades federais. |
| **Entre universidades** | **Comparações por classe** | Classes CATMAT com maior volume de comparações na seleção. |
| **Entre universidades** | **Quantidade e diferença de preço** | Dispersão em escala logarítmica (quantidade) e symlog (diferença %), distinguindo itens abaixo, iguais ou acima da mediana externa. |
| **Entre universidades** | **Classe e ano (mapa de calor)** | Mediana das diferenças percentuais por classe e ano, destacando valores menores ou maiores que a mediana de referência. |
| **Entre universidades** | **De onde vêm as referências? (mapa do Brasil)** | Cobertura geográfica das universidades de referência nas 27 UFs, com destaque para o Ceará (UFC). |
| **Entre universidades** | **Quem sustenta as comparações? (rede bipartida)** | Ligações entre classes CATMAT e universidades federais de referência, com espessura proporcional ao número de comparações. |
| **Histórico da UFC** | **Série temporal, barras, dispersão e mapa de calor** | Mesmos recursos aplicados à variação interna entre anos da própria UFC (o eixo horizontal da dispersão exibe a mediana anterior em R$). |
| **Cobertura e triagem** | **Cobertura por ano do preço** | Barras empilhadas separando observações incluídas, excluídas com preço e sem preço por ano. |
| **Cobertura e triagem** | **Encaminhamento dos itens sem preço** | Gráfico de rosca detalhando itens na fila de revisão, evidências a conferir e itens sem evidência vinculada. |
| **Contratos de serviços** | **Quem a UFC contratou para cada serviço? (rede bipartida)** | Ligações entre grupos de serviços (CATSER/descrição) e fornecedores (CNPJ), com tabela detalhada dos contratos e links para os CSVs do Portal. |

### Capturas reais do painel interativo

As imagens abaixo foram capturadas diretamente do painel interativo ([docs/painel/index.html](docs/painel/index.html)):

#### 1. Visão geral — *Entre universidades* (série temporal e barras por classe)

![Visão geral do painel interativo na aba Entre universidades, com indicadores, filtros, diferenças ao longo do tempo e comparações por classe](docs/figures/painel/01_visao_geral_entre_universidades.png)

#### 2. Dispersão (*Quantidade e diferença de preço*) e mapa de calor (*Classe e ano*)

![Gráficos de dispersão em escala logarítmica e mapa de calor por classe e ano](docs/figures/painel/02_dispersao_e_mapa_calor.png)

#### 3. Mapa coroplético por UF (*De onde vêm as referências?*) e rede bipartida (*Quem sustenta as comparações?*)

![Mapa coroplético das referências por estado e rede bipartida entre classes CATMAT e universidades federais](docs/figures/painel/03_mapa_brasil_e_rede.png)

#### 4. Aba *Cobertura e triagem* (*Cobertura por ano do preço* e *Encaminhamento dos itens sem preço*)

![Aba Cobertura e triagem com gráfico de barras empilhadas por ano e gráfico de rosca da triagem](docs/figures/painel/04_cobertura_e_triagem.png)

#### 5. Aba *Contratos de serviços* (*Quem a UFC contratou para cada serviço?*)

![Aba Contratos de serviços com grafo bipartido ligando grupos de serviços e fornecedores por CNPJ](docs/figures/painel/05_contratos_de_servicos.png)

#### 6. Tema escuro e aba *Histórico da UFC*

![Painel interativo em tema escuro exibindo a aba Histórico da UFC](docs/figures/painel/06_tema_escuro_historico.png)

Consulte também os relatórios estáticos anteriores: [Exploração inicial e figuras](docs/exploration.md) · [Relatório inicial de disparidades](docs/price_disparities.md) · [Materiais da apresentação](apresentacao/README.md)

---

## Fontes oficiais e coleta de dados

Nenhuma etapa utiliza *HTML scraping*. Todos os dados provêm de APIs oficiais e repositórios públicos do governo federal:

| Fonte oficial | Uso no projeto | Tipo de acesso |
|---|---|---|
| **[API de Dados Abertos — Compras.gov.br](https://dadosabertos.compras.gov.br/)** | Compras modernas, legadas e diretas da UFC (`UASG 153045`), itens, resultados homologados, pesquisa de preços, cadastro de UASGs e catálogo CATMAT/PDM. | API JSON paginada (sem credencial) |
| **[Repositório PNCP (SEGES)](https://repositorio.dados.gov.br/seges/comprasgov/pncp/)** e **[API PNCP](https://pncp.gov.br/)** | Arquivos mensais oficiais de contratações/resultados homologados de universidades federais (2022–2026) e consulta a editais/termos de referência para auditoria documental. | Arquivos públicos + API REST (sem credencial) |
| **[Pesquisa de Preços (SEGES)](https://repositorio.dados.gov.br/seges/comprasgov/pesquisa_precos/)** | Arquivos mensais oficiais de preços praticados em compras públicas federais. | Arquivos CSV públicos (sem credencial) |
| **[Portal da Transparência (CGU)](https://portaldatransparencia.gov.br/download-de-dados)** | ZIPs públicos mensais de licitações e contratos para a triagem de itens sem preço e para a rede de contratos de serviços (empenho/pagamento não são inferidos de contratos). | Downloads ZIP públicos (sem credencial) |

### Como o pipeline trata os dados

1. **Coleta imutável e retomável:** cada página recebida da API é gravada com seus bytes originais em `data/raw/<consulta>/<página>-<sha256>.json`, com checkpoint página a página em SQLite (`state.sqlite`), controle de taxa (*rate limit*), *backoff* e respeito a `Retry-After`.
2. **Normalização estrita em Parquet:** preços e quantidades são armazenados em `decimal128(38,8)` (sem arredondamento silencioso). Todos os registros preservam `source`, `source_key`, `purchase_id`, `item_id`, `raw_path`, `source_url` e `original_fields` (JSON original para distinguir ausente, nulo e zero).
3. **Separação semântica de preços:** preços **homologados** (`homologado`) e preços da **Pesquisa de Preços** (`praticado_pesquisa_preco`) nunca são misturados na mesma comparação; tampouco se substitui preço ausente por estimativa ou divisão de valor total por quantidade.
4. **Pareamento conservador:** comparações exigem mesmo ano do preço, mesmo conceito de preço, mesmo CATMAT, mesma descrição normalizada, mesma dimensão/unidade-base, embalagem e moeda. Hospitais universitários e unidades EBSERH são mantidos fora da amostra de referência universitária.
5. **Composição da base integral 2022–2026:**
   - **Coleta base (2023–2025):** **3.246 observações da UFC** e **274.985 referências externas**, somadas aos ZIPs mensais do Portal da Transparência (triagem de itens sem preço e contratos de serviços).
   - **Coleta ampliada (01/01/2022 a 30/11/2026):** **1.729 consultas completas** da UFC (`data/ufc-2022-2026`) + **143 arquivos mensais oficiais** do PNCP e Pesquisa de Preços, acrescentando **3.125 observações da UFC** (529 em 2022 e 2.596 em 2026 até 30/11) e **18.121 referências externas**, totalizando **6.371 observações de preço da UFC**, **2.247 comparações externas** e **404 pares históricos**.

---

## Auditorias, validação e revisão documental

Para garantir rigor acadêmico e evitar conclusões apressadas a partir de dados brutos, o projeto aplica **três camadas de auditoria**:

### 1. Integridade criptográfica dos snapshots
Cada etapa (`collect`, `analyze`, `consolidate`, `explore`, `triage`, `build_period_increment.py`, `build_dashboard.py`) gera um manifesto JSON contendo hashes **SHA-256** de todos os arquivos de entrada, código-fonte, regras, parâmetros e saídas. Os verificadores (`--verify` / `verify_*.py`) validam ponta a ponta que nenhum dado ou tabela divergiu da origem.

### 2. Auditoria de unidade e escala de preços
Ao inspecionar valores extremos, a auditoria identificou casos em que a unidade cadastrada no sistema oficial divergia da embalagem descrita no termo de referência — por exemplo, um frasco de 500 g de ácido cítrico cadastrado como `1 g`, ou um frasco de 100 mL de mercaptoetanol cadastrado como `1 mL`, distorcendo a conversão por quilo ou litro em até **1.000×**.

A solução implementada em [`src/public_spending/analysis/price_review.py`](src/public_spending/analysis/price_review.py) aplica três verificações:
- **Registro explícito de conflitos (`dashboard/assets/price-unit-reviews.json`):** referências com divergência documental comprovada são retiradas da amostra por ID oficial do item, preservando a justificativa e o link do documento no painel.
- **Guarda de dispersão (razão ≥ 100×):** após as retiradas, qualquer comparação cuja amostra inteira apresente razão de 100× ou mais entre o maior e o menor preço convertido é colocada automaticamente em **Em revisão** (fora dos gráficos e indicadores principais, mas consultável na tabela e no CSV).
- **Aumento acima de 100%:** a comparação segue para revisão documental. Um parecer positivo para a mesma composição pode reincluir a diferença nos indicadores.

Detalhes completos: [Auditoria de unidade e escala](documentacao/auditoria-escala-precos.md) · [Auditoria de diferenças acima de +100%](documentacao/auditoria-diferencas-acima-100.md)

### 3. Revisão documental da fila de 402 comparações
A partir da fila de **402 comparações em revisão**, foram conferidos **251 arquivos brutos** (reproduzindo 1.774 observações distintas) e cruzadas **787 observações** com o PNCP (com correspondência exata em 785):

| Parecer documental | Entre universidades | Histórico da UFC | Total |
|---|---:|---:|---:|
| **Comparabilidade validada com documentos** | 18 | 2 | **20** |
| **Conflito documentado** (mantido fora dos indicadores) | 26 | 9 | **35** |
| **Equivalência ainda pendente** (mantido fora dos indicadores) | 328 | 19 | **347** |
| **Total revisado** | **372** | **30** | **402** |

As 20 comparações validadas na rodada original retornaram aos indicadores. Quatro ciclos adicionais reexaminaram **65 comparações** e reincluíram **23**. Em oito casos, a mediana foi recalculada após a retirada de referências com divergências documentadas. As **43 comparações validadas** podem ser isoladas no painel em **Mais filtros → Revisão de preços → Validação documental**. [Método e exemplos](documentacao/metodo-revalidacao-precos.md) · [Histórico dos ciclos](documentacao/README.md#ciclos-de-revalidação) · [Evidências em CSV](documentacao/evidencias/README.md)

---

## Como instalar e rodar os scripts (pipeline completo 2022–2026)

### Requisitos e instalação

- **Python >= 3.12** e **[uv](https://docs.astral.sh/uv/)** (dependências fixadas em `uv.lock`: `httpx`, `pyarrow`, `pypdf`, `matplotlib`; sem banco servidor ou pandas).

```sh
# 1. Instalar dependências no ambiente virtual .venv
uv sync

# 2. (Opcional, apenas para coleta na rede) configurar variáveis em .env
cp .env.example .env
set -a; . ./.env; set +a

# 3. Verificar acesso à API do Compras.gov.br e identidade da UASG 153045
uv run public-spending check
```

> As etapas de **normalização, análise, consolidação, triagem, integração 2022–2026, auditoria e build do painel são 100% offline** e não exigem credenciais.
>
> **Atenção aos períodos:** os valores padrão de `START_DATE`/`END_DATE` em `src/public_spending/config.py` permanecem `2023-01-01`..`2025-12-31` para manter compatibilidade com os testes e snapshots da primeira fase. Por isso, o pipeline abaixo informa explicitamente as datas de cada etapa até **30/11/2026**.

### Testes e verificação de código

```sh
uv run pytest -q
uv run ruff check src tests
uv run mypy src
```

### Etapa 1 — Coleta dos dados oficiais (2023–2025, Portal da Transparência e ampliação 2022–2026)

```sh
# 1a. (Opcional) Amostra rápida para validar conectividade e formato
START_DATE=2025-01-01 END_DATE=2025-12-31 OUTPUT_DIR=data/sample \
  uv run public-spending sample

# 1b. Coleta base 2023–2025 (UFC + referências federais por CATMAT)
START_DATE=2023-01-01 END_DATE=2025-12-31 OUTPUT_DIR=data/ufc-2023-2025 \
  PAGE_SIZE=500 REQUEST_TIMEOUT=90 MAX_RETRIES=3 RATE_LIMIT_PER_MINUTE=120 \
  PNCP_ENABLED=false uv run public-spending collect
OUTPUT_DIR=data/ufc-2023-2025 uv run public-spending report
uv run python scripts/verify_collection.py data/ufc-2023-2025 \
  --run-id 90370d170cad49e5830ff1867a45ab37

# 1c. Downloads públicos mensais do Portal da Transparência (triagem e contratos de serviços)
OUTPUT_DIR=data/ufc-2023-2025 uv run public-spending portal \
  --run-id 90370d170cad49e5830ff1867a45ab37

# 1d. Coleta ampliada da UFC para todo o recorte 01/01/2022 a 30/11/2026
START_DATE=2022-01-01 END_DATE=2026-11-30 OUTPUT_DIR=data/ufc-2022-2026 \
  PAGE_SIZE=500 REQUEST_TIMEOUT=50 MAX_RETRIES=3 RATE_LIMIT_PER_MINUTE=75 \
  PNCP_ENABLED=false uv run public-spending collect --stage target
OUTPUT_DIR=data/ufc-2022-2026 uv run public-spending report
uv run python scripts/verify_collection.py data/ufc-2022-2026 \
  --run-id faf4e34c4aca426bb4b4e39ee2a4e7db --target-only
```

> Para reprocessar uma coleta já baixada sem acessar a rede, execute `OUTPUT_DIR=<pasta> uv run public-spending normalize` seguido de `report`.

### Etapa 2 — Preparação, consolidação, disparidades e triagem (offline)

```sh
# 2a. Elegibilidade e grupos exploratórios sobre a coleta base
OUTPUT_DIR=data/ufc-2023-2025 uv run public-spending analyze \
  --run-id 90370d170cad49e5830ff1867a45ab37

# 2b. Consolidação acadêmica da base limpa (gera snapshot data/consolidated/<ID>)
uv run public-spending consolidate \
  --analysis-directory data/analysis/9ebe8c97ed2a43029f05a6296c313b13 \
  --stage2-directory data/stage2/4f0842ef235b481db7cdada4ae171862
uv run python scripts/verify_validation.py \
  data/consolidated/7ddaf3a2a0f244e9aad3f8c6e09fc451

# 2c. Cálculo das disparidades entre universidades e entre anos (gera data/disparities/<ID>)
uv run python scripts/assess_price_disparities.py \
  --consolidated data/consolidated/7ddaf3a2a0f244e9aad3f8c6e09fc451 \
  --enrichment data/enrichment/0a1c9550d1b7451a968f95d21f628e38

# 2d. Triagem dos itens sem preço consolidado (gera data/triage/<ID>)
uv run public-spending triage \
  --consolidated-directory data/consolidated/7ddaf3a2a0f244e9aad3f8c6e09fc451 \
  --portal-directory data/portal/7689fbeb52ca4fde90b8ba19fbbb28e3
uv run python scripts/verify_validation.py \
  data/triage/496135512e3246e3a693b569ebbd3114

# 2e. (Opcional) Figuras estáticas e relatório HTML da exploração inicial
uv run public-spending explore \
  --consolidated-directory data/consolidated/7ddaf3a2a0f244e9aad3f8c6e09fc451 \
  --enrichment-directory data/enrichment/0a1c9550d1b7451a968f95d21f628e38
```

### Etapa 3 — Integração do incremento 2022–2026 (offline)

Integra os anos de **2022** e **2026 (até 30/11)** à base consolidada e às disparidades, utilizando a coleta `data/ufc-2022-2026` e os **143 arquivos mensais oficiais** do PNCP e da Pesquisa de Preços em `data/ufc-2022-2026/archives/`:

```sh
uv run python scripts/build_period_increment.py \
  --acquisition data/ufc-2022-2026 \
  --run-id faf4e34c4aca426bb4b4e39ee2a4e7db \
  --consolidated data/consolidated/7ddaf3a2a0f244e9aad3f8c6e09fc451 \
  --disparities data/disparities/6cdcca694e2e4aa4adcd453c770fcba9

uv run python scripts/build_period_increment.py \
  --verify data/period-increment/b69b942203f34f209bbeb2ed72803c5b
```

### Etapa 4 — Reconstrução e verificação do painel interativo completo (2022–2026)

Reúne todos os snapshots (base consolidada, disparidades, triagem, incremento 2022–2026, contratos de serviços do Portal e pareceres documentais em `dashboard/assets/price-*.json`) no HTML autocontido:

```sh
# Gerar o painel em data/dashboard/index.html e data/dashboard/dashboard_data.json
uv run python scripts/build_dashboard.py \
  --consolidated data/consolidated/7ddaf3a2a0f244e9aad3f8c6e09fc451 \
  --disparities data/disparities/6cdcca694e2e4aa4adcd453c770fcba9 \
  --triage data/triage/496135512e3246e3a693b569ebbd3114 \
  --increment data/period-increment/b69b942203f34f209bbeb2ed72803c5b \
  --output data/dashboard

# Verificar hashes SHA-256, contagens e integridade do painel gerado
uv run python scripts/build_dashboard.py --verify --output data/dashboard

# Sincronizar a versão distribuída no repositório
cp data/dashboard/index.html docs/painel/index.html
```

### Etapa 5 — Auditorias de escala, valores extremos e cruzamento com o PNCP (2022–2026)

Todos os scripts de auditoria abaixo operam sobre o painel completo de **2022–2026** (`data/dashboard/dashboard_data.json`):

```sh
# 5a. Recálculo em Decimal das medianas do painel e exportação de razões >= 100x
uv run python scripts/audit_dashboard_prices.py \
  --dashboard data/dashboard/dashboard_data.json \
  --disparities data/disparities/6cdcca694e2e4aa4adcd453c770fcba9 \
  --increment data/period-increment/b69b942203f34f209bbeb2ed72803c5b \
  --output data/check/auditoria-escala.csv

# 5b. Conferência contra arquivos brutos das diferenças acima de +100%
uv run python scripts/audit_large_price_differences.py \
  --dashboard data/dashboard/dashboard_data.json \
  --output data/check/auditoria-acima-100

# 5c. Conferência contra arquivos brutos de toda a fila em revisão (revisão documental)
uv run python scripts/audit_large_price_differences.py --pending \
  --dashboard data/dashboard/dashboard_data.json \
  --output data/check/revisao-documental-painel/brutos

# 5d. Cruzamento das observações auditadas com as respostas consultadas no PNCP
uv run python scripts/check_review_pncp.py data/check/revisao-documental-painel
```

---

## Estrutura do repositório e documentação

```text
.
├── dashboard/                  # Código-fonte do painel interativo (HTML, CSS, D3.js, assets)
│   ├── index.html              # Estrutura semântica e acessibilidade (4 visões)
│   ├── styles.css              # Estilo editorial (tema claro e escuro)
│   ├── analysis.js             # Filtros, agregações e exportação CSV no navegador
│   ├── charts.js               # Gráficos D3.js (barras, linha, dispersão, heatmap, mapa, rede, rosca)
│   ├── services.js             # Grafo bipartido e tabela de contratos de serviços (Portal)
│   ├── app.js                  # Estado, interações coordenadas e modal de detalhes
│   └── assets/                 # GeoJSON das UFs, catálogo CATMAT, conflitos e validações documentais
├── docs/
│   ├── painel/index.html       # Painel interativo autocontido pronto para abrir offline
│   ├── figures/                # Capturas do painel interativo (painel/) e figuras da exploração inicial
│   └── *.md                    # Relatórios técnicos de arquitetura, validação, consolidação e disparidades
├── documentacao/               # Estudos analíticos, auditorias de escala/preços e evidências em CSV
├── apresentacao/               # Figuras, dados reduzidos e roteiro de apresentação da disciplina
├── scripts/                    # Scripts de incremento 2022–2026, build do painel, auditoria e verificação
├── src/public_spending/        # Pacote Python do pipeline (coleta, normalização, análise, rede de serviços e CLI)
├── tests/                      # Suíte de testes automatizados (pytest — 197 testes aprovados)
└── data/                       # Snapshots locais brutos e processados (ignorados pelo Git)
```

### Índice rápido de documentos

- **[Índice das análises e auditorias](documentacao/README.md)**
- **[Cobertura e itens sem CATMAT](documentacao/cobertura-e-itens-sem-catmat.md)**
- **[Ampliação da coleta para 2022–2026](documentacao/incremento-2022-2026.md)**
- **[Auditoria de unidade e escala nos preços](documentacao/auditoria-escala-precos.md)**
- **[Auditoria de diferenças acima de +100%](documentacao/auditoria-diferencas-acima-100.md)**
- **[Revisão documental da fila de 402 comparações](documentacao/revisao-documental-painel.md)**
- **[Próximos passos e piloto de contratos de serviços](docs/next_steps.md)**
- **[Consolidação técnica da base](docs/data_consolidation.md)** · **[Dicionário das tabelas](docs/price_tables.md)** · **[Inventário de APIs](docs/api_inventory.md)**
