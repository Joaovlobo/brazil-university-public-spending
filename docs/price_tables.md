# Tabelas para explorar disparidades de preços

**Exploração visual de 22/11/2026:** o comando `explore` acrescenta seleção de grupos com descrição utilizável, complemento homologado, estatísticas descritivas e figuras. Consulte o [dicionário e as visualizações](exploration.md); o complemento não altera nem renomeia preços da pesquisa.

**Base atual, consolidada em 22/11/2026:** usar `analysis_observations`, `comparison_groups`, `category_summary`, `target_coverage` e `excluded_observations` em `data/consolidated/7ddaf3a2a0f244e9aad3f8c6e09fc451/`. O [dicionário da consolidação](data_consolidation.md) explica os indicadores de qualidade e a política acadêmica. As tabelas descritas abaixo pertencem à preparação anterior, preservada como entrada.

As tabelas são produzidas por `analyze` para **todo o universo**, independentemente da seleção do piloto. O arquivo principal para exploração passa a ser `price_observations.parquet`; `target_price_observations.parquet` continua sendo a entrada preservada da aquisição. A revisão documental de equivalência continua obrigatória antes de chamar uma distribuição de candidatos de benchmark.

## Arquivos e granularidade

Todos os arquivos abaixo têm versões `.parquet` e `.csv`. CSV usa UTF-8 com BOM, vírgula como separador e ponto decimal; campos compostos usam JSON. Parquet é preferível para ferramentas que precisem de tipos numéricos e filtragem eficiente.

| Tabela | Uma linha representa | Uso |
|---|---|---|
| `price_observations` | Uma observação-alvo ou de referência, inclusive inelegível | Distribuições, filtros, rastreio de descrição, preço, embalagem e origem |
| `price_candidate_groups` | Um grupo de CATMAT/ano/unidade/apresentação/tipo de preço, separado por papel e escopo institucional | Mínimo, quartis, mediana, máximo e composição de candidatos |
| `price_candidate_coverage` | Uma observação-alvo | Cobertura de candidatos, separando tipos de preço iguais e diferentes |
| `acquisition_gaps` | Um motivo de inelegibilidade por observação | Priorizar consultas e revisão de unidades; vários motivos podem pertencer à mesma observação |

As tabelas antigas de elegibilidade, atributos, conversões e pares continuam disponíveis. `comparison_pairs` continua restrita ao piloto; não é a tabela de todo o universo comparativo.

## Dicionário de `price_observations`

| Campos | Significado |
|---|---|
| `observation_id`, `role` | Identidade da observação e papel `target`/`reference`; a identidade-alvo difere da referência mesmo quando representam o mesmo item |
| `item_id`, `purchase_id`, `catmat`, `pdm` | Identificadores oficiais de item, compra e catálogo |
| `catalog_class`, `catalog_group`, `catalog_metadata_source` | Classificação e evidência do complemento por CATMAT exato; somente valores ausentes são preenchidos, se há consenso entre as fontes locais |
| `description_original`, `brand_original` | Texto preservado e campo de marca da fonte; não certificam modelo nem configuração fornecida |
| `supplier_id`, `institution_code`, `institution_name`, `uasg` | Fornecedor, órgão no domínio cadastral do Compras e unidade |
| `scope`, `institution_criterion` | UFC, candidata universitária, outra instituição federal, hospital/EBSERH ou desconhecida; classificação textual não é cadastro institucional validado |
| `price_date`, `analysis_year`, `publication_date` | Data do preço e seu ano, separados da publicação; não são datas de pagamento |
| `price_type`, `currency`, `price_original`, `quantity`, `unit_original` | Semântica do preço, moeda, valor por unidade de fornecimento, quantidade e unidade originais |
| `unit_status`, `dimension`, `base_unit`, `packaging` | Resultado da regra, dimensão, unidade-base e apresentação |
| `conversion_factor`, `unit_evidence` | Fator por unidade original e evidência; capacidade ausente não vira conteúdo um |
| `packaging_content_key` | Conteúdo convertido para a unidade-base nas embalagens; vazio nas unidades físicas simples ou discretas |
| `price_normalized`, `quantity_normalized` | Preço dividido pelo fator e quantidade multiplicada pelo fator, em decimal128(38,8), com arredondamento HALF_EVEN |
| `price_normalized_exact`, `quantity_normalized_exact` | Valores anteriores ao arredondamento para oito casas, como texto decimal, calculados com precisão 50; uma divisão periódica é aproximada nessa precisão |
| `eligible`, `reasons` | Elegibilidade básica e lista de motivos; não representam equivalência de produto aprovada |
| `candidate_group_id`, `comparison_status` | Chave para exploração de candidatos e estado explícito de comparabilidade não validada; inelegíveis não recebem grupo |
| `price_raw_path`, `item_raw_path`, `unit_reference_raw_path`, `source_url`, `source_key` | Caminhos e identificadores para auditoria; caminhos relativos de brutos são resolvidos a partir da aquisição, não da pasta analítica |
| `rule_version` | Versão das regras |

## Unidades e agrupamentos

`Par` permanece preço por **par**, sem virar duas peças; `Teste`, `Folha` e `Dose` têm dimensões discretas próprias. Embalagens como saco, seringa, tubete, lata, botijão, pote, tubo e rolo exigem conteúdo explícito no texto da unidade ou em campos estruturados. `FL` identifica folha; `M` identifica comprimento. Por exemplo, saco de 25 kg com preço 100 resulta em 4 por kg, preservando o preço 100 por saco. Embalagens de 25 e 50 kg ficam em grupos distintos para manter a escala da apresentação visível.

Unidades simples fisicamente conversíveis podem compartilhar grupo após conversão, como grama e quilograma. Pares não compartilham grupo com unidades avulsas; folhas não viram unidades genéricas; massa não vira volume. Kits, conjuntos e molhos sem composição continuam pendentes. Conflitos entre texto e capacidade estruturada geram `unit_capacity_requires_review`.

As chaves de agrupamento são CATMAT, ano da data do preço, dimensão, unidade-base, apresentação, conteúdo da embalagem, tipo de preço e moeda. O sumário separa ainda `role` e `scope`. Referências da UFC e instituições desconhecidas não entram nos grupos externos. Não juntar scopes diferentes sem declarar a ampliação do universo.

`price_candidate_groups` informa `observation_count`, itens, compras, instituições e fornecedores distintos, fornecedores ausentes e intervalo de datas, além dos cinco valores descritivos. Quartis usam interpolação linear sobre observações ordenadas, sem ponderação por quantidade. Compras/instituições distintas são diagnósticos de concentração; não comprovam independência estatística. Todas as linhas têm `benchmark_validated=false`.

Em `price_candidate_coverage`, `same_price_type_*` conta referências com as mesmas chaves do alvo, enquanto `other_price_type_*` conta o outro conceito de preço preservado. Os sufixos `university`, `federal` e `hospital` mantêm os conjuntos separados. Zero significa nenhum candidato elegível naquele recorte, não ausência de compra ou preço no mundo real.

## Consulta de exemplo sem novas dependências

Escolher um alvo com candidatos do mesmo tipo de preço e visualizar suas observações:

```python
from pathlib import Path
import pyarrow.dataset as ds
import pyarrow.parquet as pq

root = Path("data/analysis/15a331a4accc4334890c9f07ba477367")
coverage = pq.read_table(root / "price_candidate_coverage.parquet").to_pylist()
target = next(r for r in coverage if r["same_price_type_university_candidates"] > 0)
observations = ds.dataset(root / "price_observations.parquet")
selected = observations.to_table(filter=(
    (ds.field("candidate_group_id") == target["candidate_group_id"])
    & ((ds.field("role") == "target")
       | (ds.field("scope") == "other_university_candidate"))
))
print(selected.select([
    "role", "item_id", "institution_name", "description_original", "price_date",
    "price_type", "price_original", "unit_original", "price_normalized", "base_unit",
    "comparison_status",
]).to_pylist())
```

Para gráficos, usar `price_normalized` no eixo de preço e manter facetas por `candidate_group_id`, `price_type` e `scope`. Exibir descrição e capacidade no detalhamento. Dispersão entre candidatos localiza casos para revisão; não demonstra preço atípico entre produtos comprovadamente equivalentes.

## Tabelas complementares do Portal

O comando `portal` escreve em `data/portal/<ID próprio>/`, fora da aquisição e da análise:

| Tabela | Granularidade e finalidade |
|---|---|
| `portal_records` | Uma linha selecionada dos CSVs de compras, itens de contrato, licitações ou itens licitados, da UASG-alvo; conserva mês, arquivo, linha, campos originais e valor literal |
| `portal_item_links` | Uma linha de item do Portal e seu vínculo exato ao snapshot, ausência no snapshot ou conflito de identidade; repetições entre meses/contratos permanecem explícitas |
| `portal_target_coverage` | Todos os itens do snapshot e quantidade de registros vinculados; ausência é `not_found_in_available_portal_archives`, sem alegar inexistência no Portal |

`portal_records.raw_path` é absoluto e aponta para o ZIP preservado. `member` e `csv_line` localizam a linha no ZIP. `portal_record_id` identifica a ocorrência, não uma aquisição independente. `quantity_original`, `value_original` e `value_semantics` preservam a semântica ainda não validada. Igualdade numérica com mesmo fornecedor é apenas diagnóstico em `value_comparison_status`; não preenche preço, data, unidade ou pagamento.

`portal_manifest.json` registra mês esperado, anunciado, recuperado ou com falha, hashes dos ZIPs e tabelas, código e entradas. `state=partial` é necessário quando meses não estão disponíveis ou falham. O download não usa `PORTAL_TRANSPARENCIA_API_KEY`; a API autenticada e a execução financeira continuam separadas.
