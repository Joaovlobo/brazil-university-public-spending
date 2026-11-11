# Arquitetura de Dados — Public Spending Intelligence

Este documento descreve a arquitetura de dados do projeto, cobrindo o fluxo de ingestão, a organização das camadas em disco, os esquemas tabulares, o arquivo principal de dados para análises e os dicionários completos de campos.

**Atualização de 11/11/2026:** para exploração completa de disparidades, usar `price_observations.parquet` e as tabelas de grupos, cobertura e lacunas, em `data/analysis/<ID>/`. O dicionário atualizado está em [price_tables.md](price_tables.md). `target_price_observations.parquet` permanece entrada preservada, enquanto `comparison_pairs.parquet` continua sendo o piloto. A aquisição complementar do Portal fica em `data/portal/<ID>/`, com registros, vínculos e cobertura por item, separados dos preços observados.

---

## 1. Visão Geral da Arquitetura

O pipeline foi projetado para assegurar **rastreabilidade estrita, reprodutibilidade e integridade de auditoria** sobre os dados de compras públicas da Universidade Federal do Ceará (UFC — UASG 153045, órgão 26233) no período de **2023 a 2025**, além de observações de referência em outras instituições federais e universidades.

```mermaid
flowchart TD
    subgraph S1["1. Ingestão (Coleta e Estado)"]
        API1["Compras.gov.br API"] --> Raw["data/.../raw/<br/>JSONs brutos imutáveis (SHA-256)"]
        API2["PNCP"] --> Raw
        Raw <--> SQLite["data/.../state.sqlite<br/>Controle de páginas e checkpoints"]
    end

    subgraph S2["2. Processamento e Normalização"]
        Raw --> Norm["public-spending normalize"]
        Norm --> ProcTables["data/.../processed/<run_id>/<br/>Tabelas Parquet Canônicas"]
        ProcTables --> Prep["public-spending prepare"]
        Prep --> TargetObs["target_price_observations.parquet<br/>(Arquivo principal do universo UFC)"]
        Prep --> RefObs["references.parquet<br/>(Observações de referência nacional)"]
    end

    subgraph S3["3. Camada Analítica de Comparabilidade"]
        TargetObs --> Analyze["public-spending analyze"]
        RefObs --> Analyze
        Analyze --> Elig["eligibility.parquet / reference_eligibility.parquet"]
        Analyze --> Attr["normalized_attributes.parquet"]
        Analyze --> Conv["unit_conversions.parquet"]
        Analyze --> Pairs["comparison_pairs.parquet<br/>(Pares para detecção de anomalias)"]
        Analyze --> Sample["review_sample.csv<br/>(Amostra para auditoria documental)"]
    end
```

---

## 2. Estrutura de Diretórios e Camadas de Dados

O diretório de dados (`data/`) é estruturado em quatro níveis de maturação:

| Diretório | Formato | Papel e Características |
|---|---|---|
| `data/<instancia>/raw/` | JSON | **Camada Bruta Imutável:** Contém a resposta exata de cada requisição HTTP/API, particionada por pasta de consulta e nomeada pelo hash SHA-256 do conteúdo. Nenhuma resposta é sobrescrita. |
| `data/<instancia>/state.sqlite` | SQLite | **Controle de Estado:** Registra o progresso das coletas paginadas, URLs chamadas, parâmetros, carimbos de data/hora, status de conclusão e checkpoints para permitir retormadas seguras sem requisições redundantes. |
| `data/<instancia>/processed/<run_id>/` | Apache Parquet | **Camada Normalizada:** Dados transformados em modelo canônico tipado. Valores monetários e quantitativos usam `decimal128(38, 8)`; datas usam strings em formato ISO 8601; dados complexos e de auditoria usam JSON textual. |
| `data/analysis/<analysis_id>/` | Parquet, JSON, CSV | **Camada Analítica de Derivados:** Contém os conjuntos gerados para a análise de elegibilidade, normalização de atributos textuais, conversões de unidades e formação de pares comparativos. |
| `data/<instancia>/reports/` | JSON | **Relatórios de Execução:** Relatórios de cobertura, estatísticas de páginas, contagens temporais, links entre fontes e arquivos de quarentena (`*-quarantine.json`). |

---

## 3. O Arquivo Principal para Análises da UFC

### `target_price_observations.parquet`

Localização na execução consolidada de 2023–2025:
`data/ufc-2023-2025/processed/90370d170cad49e5830ff1867a45ab37/target_price_observations.parquet`

#### Finalidade
É a tabela analítica central das aquisições da UFC. Ela consolida em uma única visão cada item de material adquirido, o preço unitário efetivamente observado (homologado ou praticado), a identificação do fornecedor vencedor, atributos de catálogo, dados de embalagem e unidade, e a **contagem de candidatos de referência concorrentes disponíveis no governo federal e em outras universidades federais no mesmo CATMAT e ano**.

#### Dicionário de Campos

| Campo | Tipo Parquet / Armazenamento | Descrição |
|---|---|---|
| `item_id` | `string` | Identificador único e oficial do item na contratação (`idCompraItem` ou `id_compra_item`). Chave do item. |
| `purchase_id` | `string` | Identificador oficial da contratação/compra (`idCompra` ou `id_compra`). |
| `catmat` | `string` | Código do item no Catálogo de Materiais do Governo Federal (SIASG/Compras.gov.br). |
| `pdm` | `string` | Código do Padrão Descritivo de Material (agrupamento do catálogo superior ao CATMAT). |
| `catalog_class` | `string` | Código numérico da classe do material no catálogo Siafisico (ex: informática, reagentes). |
| `catalog_group` | `string` | Código numérico do grupo do material no catálogo. |
| `category_match` | `string` (`"True"`, `"False"` ou `null`) | Indica se o item atende às palavras-chave configuradas para monitoramento temático. |
| `description_original` | `string` | Descrição textual integral do item conforme especificado no processo de compra da UFC. |
| `unit_original` | `string` | Unidade de medida textual original do item (ex: `UNIDADE`, `CAIXA`, `PACOTE`, `FRASCO`). |
| `brand_original` | `string` | Marca informada na especificação do processo original da UFC (quando disponível). |
| `brand_from_exact_reference` | `string` | Marca recuperada via cruzamento exato com observação de preço do mesmo item, fornecedor e valor. |
| `publication_date` | `string` | Data de publicação do aviso ou edital da contratação (formato ISO 8601). |
| `result_date` | `string` | Data em que o resultado do item foi registrado ou homologado (formato ISO 8601). |
| `analysis_year` | `string` | Ano analítico extraído da data do resultado (`2023`, `2024` ou `2025`). |
| `result_in_period` | `bool` | `true` se a data do resultado está dentro do intervalo de interesse (2023-01-01 a 2025-12-31); `false` para resultados fora do período (ex: homologações de 2026). |
| `supplier_id` | `string` | Identificador fiscal do fornecedor vencedor (CNPJ com 14 dígitos ou CPF). |
| `quantity` | `decimal128(38, 8)` | Quantidade total homologada ou contratada do item. |
| `estimated_unit_price` | `decimal128(38, 8)` | Preço unitário estimado pela UFC na fase de planejamento da licitação (valor de referência do edital). |
| `observed_unit_price` | `decimal128(38, 8)` | **Preço unitário efetivo da compra** (valor homologado no resultado ou valor registrado no módulo de preços praticados). |
| `price_type` | `string` | Tipo de preço observado: `"homologado"` (resultado formal de licitação), `"praticado_pesquisa_preco"` (registro do módulo de pesquisa de preços) ou `"unavailable"`. |
| `currency` | `string` | Código da moeda da transação (padrão `"BRL"`). |
| `status_source` | `string` | Situação do item na base oficial de origem (ex: `"Homologado"`, `"Adjudicado"`). |
| `item_raw_path` | `string` | Caminho relativo do JSON bruto original onde reside o payload do item. |
| `price_raw_path` | `string` | Caminho relativo do JSON bruto original de onde o preço foi extraído. |
| `unit_reference_raw_path` | `string` | Caminho relativo do JSON bruto da observação de unidade estruturada correspondente. |
| `structured_unit_name` | `string` | Nome padronizado da unidade de fornecimento (ex: `"UNIDADE"`, `"FRASCO"`). |
| `structured_unit_symbol` | `string` | Sigla oficial da unidade de fornecimento (ex: `"UN"`, `"CX"`). |
| `structured_unit_capacity` | `decimal128(38, 8)` | Conteúdo numérico da embalagem (ex: `500` para frasco com 500 ml ou pacote de 500 folhas). |
| `structured_capacity_unit` | `string` | Unidade de medida da capacidade da embalagem (ex: `"ML"`, `"G"`, `"FL"`). |
| `federal_candidates_same_catmat_year` | `int64` | Quantidade de observações de referência federais disponíveis com o **mesmo CATMAT e mesmo ano**. |
| `other_institution_candidates_same_catmat_year` | `int64` | Quantidade de observações de referência disponíveis em outros órgãos federais (excluída a própria UFC). |
| `other_university_candidates_same_catmat_year` | `int64` | Quantidade de observações de referência disponíveis especificamente em **outras universidades federais**. |
| `comparability_status` | `string` | Status metodológico de comparabilidade do item (`"requires_description_quantity_unit_and_date_review"`). |

---

## 4. Tabelas Complementares da Camada Processada

Dentro de `data/ufc-2023-2025/processed/<run_id>/`, existem tabelas que alimentam a consolidação e guardam as referências externas:

1. **`references.parquet`**:
   - Contém **283.084 observações de compras federais** extraídas via API de Preços Praticados para todos os CATMATs de interesse da UFC.
   - Fornece os comparadores com campos de `reference_unit_price`, `institution_code`, `institution_name`, `uasg`, `purchase_date`, `quantity`, `unit_original`, `capacity_unit` e `unit_capacity`.
2. **`purchases.parquet` / `legacy_purchases.parquet` / `direct_purchases.parquet`**:
   - Dados no nível do processo de compra: modalidade da licitação, número do processo, objeto, data de publicação e valores totais estimados/homologados.
3. **`items.parquet` / `legacy_items.parquet` / `direct_items.parquet`**:
   - Todos os 7.194 itens de compras descobertos para a UFC (incluindo serviços e itens sem preço homologado).
4. **`results.parquet`**:
   - Detalhamento de resultados homologados por item, contendo sequencial de resultado, CNPJ/CPF do vencedor e valores totais/unitários homologados.
5. **`catalog.parquet`**:
   - Enriquecimento dos códigos CATMAT com descrições de catálogo, PDM, classe e grupo Siafisico.
6. **`source_links.parquet` e `pncp.parquet`**:
   - Mapeamento cruzado exato entre o identificador do Compras.gov.br e o controle do PNCP (`numeroControlePNCP`).

---

## 5. Camada Analítica de Comparabilidade (`data/analysis/`)

Executada pelo comando `public-spending analyze`, esta camada implementa a triagem de elegibilidade e o pareamento para detecção de anomalias:

```
data/analysis/<analysis_id>/
├── eligibility.parquet             # Elegibilidade de cada observação da UFC
├── reference_eligibility.parquet   # Elegibilidade de cada observação de referência
├── normalized_attributes.parquet   # Atributos técnicos extraídos com evidência textual
├── unit_conversions.parquet        # Conversões dimensionais de embalagem e fatores
├── comparison_pairs.parquet        # Pares formados (UFC vs. Referência)
├── target_coverage.parquet         # Cobertura e motivos de exclusão por item
├── coverage.json                   # Métricas agregadas de cobertura
├── review_sample.csv               # Amostra para auditoria documental
└── analysis_manifest.json          # Hashes de entrada, código e regras utilizadas
```

### `comparison_pairs.parquet` (Tabela de Pares Comparativos)

É o arquivo principal para a fase de **análise comparativa e cálculo de anomalias de preço**.

#### Campos Principais:
- **Identificação do Par:** `pair_id`, `target_observation_id`, `reference_observation_id`, `target_item_id`, `reference_item_id`, `catmat`.
- **Instituição de Comparação:** `institution_name`, `institution_code`, `reference_uasg`, `institution_criterion` (`"university"`, `"federal"`, `"hospital"`).
- **Datas:** `target_date`, `reference_date`.
- **Preços e Quantidades:** `target_price`, `reference_price`, `target_price_type`, `reference_price_type`, `target_quantity`, `reference_quantity`.
- **Unidades e Atributos:** `target_unit`, `reference_unit`, `target_attributes`, `reference_attributes`.
- **Decisão e Auditoria:** 
  - `decision`: Decisão de comparabilidade (`"needs_review"`, `"rejected"`, `"accepted"`).
  - `reasons`: Motivos em JSON (ex: `outside_time_window`, `different_brand`, `different_quantity_scale`, `same_institution`).
  - `decision_method`, `rule_version`.

### `eligibility.parquet` (Regras de Elegibilidade)

Avalia se uma observação atende aos critérios para entrar em comparações:
- Preço unitário positivo e moeda BRL.
- Quantidade positiva e unidade reconhecida pelas regras (motivo `unit_unknown` exclui unidades não suportadas).
- Data de preço situada estritamente entre 2023 e 2025.
- Resultado ativo e sem cancelamento na fonte original.

---

## 6. Padrões de Qualidade e Rastreabilidade

- **Precisão Numérica:** Nenhum cálculo monetário ou de quantidade é feito com float IEEE 754; os dados utilizam tipos de precisão arbitrária (`Decimal` / `decimal128`).
- **Não Destrutividade:** A normalização nunca descarta itens sem preço ou itens legados; eles são mantidos com status explícito (`incomplete`, `unavailable` ou preservados em arquivos de quarentena com motivo).
- **Isolamento de Execuções:** As análises geram IDs próprios e diretórios isolados, registrando manifestos com hashes SHA-256 de entradas, código e regras.
