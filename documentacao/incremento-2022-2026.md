# Ampliação da coleta para 2022 a 2026

O snapshot ampliado reúne **6.371 observações de preço da UFC**, com 3.246 preservadas de 2023 a 2025 e **3.125 observações acrescentadas** em 2022 e 2026. O recorte inclui a UASG 153045 e vai de **01/01/2022 a 30/11/2026**. A data usada nas tabelas analíticas é a do preço. As datas de publicação são preservadas quando a fonte as fornece.

## Dados acrescentados

| Ano do preço | Observações da UFC | Itens distintos da UFC | Referências externas adicionadas | Comparações com universidades |
|---|---:|---:|---:|---:|
| 2022 | 529 | 529 | 10.195 | 396 |
| 2026 até 30/11 | 2.596 | 1.618 | 7.926 | 787 |
| **Total adicionado** | **3.125** | **2.147** | **18.121** | **1.183** |

Em 2022, as 529 observações da UFC vieram da Pesquisa de Preços. Em 2026, **1.024** são homologações e **1.572** vêm da Pesquisa de Preços. O mesmo item pode ter registro nas duas fontes. Os **288 resultados homologados em 2026** que estavam fora do período anterior foram recuperados no novo recorte.

As comparações externas passaram de 1.064 para **2.247**. As 396 novas comparações de 2022 usam preços da pesquisa. Em 2026, há **244 comparações com preços homologados** e **543 com preços da pesquisa**. Entre as novas comparações, 496 têm pelo menos três referências e duas universidades. O histórico da UFC passou a **404 pares de anos**.

Essas contagens descrevem as tabelas do snapshot ampliado. Na versão local do painel, a revisão posterior de unidade e escala reduziu a **2.086** as comparações externas com mediana e a **398** os pares históricos com mediana. [Auditoria e resultados revisados](auditoria-escala-precos.md)

## Fontes e critérios

O Compras.gov.br forneceu a coleta da UFC por publicação e ano do aviso. A auditoria verificou **1.729 consultas completas** e **1.735 respostas brutas**, com zero divergências de unidade ou identificador de compra.

As referências vieram de **143 arquivos mensais oficiais verificados**. Os arquivos PNCP se organizam pelo mês em que a compra foi publicada. Por isso foram usados também arquivos de 2021 e 2025 para encontrar resultados homologados nos anos adicionados. A cobertura PNCP anterior a agosto de 2021 depende da disponibilidade de arquivos da fonte. A Pesquisa de Preços usa o mês da data da compra. [Repositório PNCP](https://repositorio.dados.gov.br/seges/comprasgov/pncp/) · [Pesquisa de Preços](https://repositorio.dados.gov.br/seges/comprasgov/pesquisa_precos/)

As comparações mantêm o mesmo ano, conceito de preço, CATMAT, descrição normalizada, dimensão, unidade, embalagem e moeda. A classificação das universidades usa o nome institucional na fonte e mantém hospitais e EBSERH fora da amostra. Os registros incluem IDs e localizadores dos arquivos de origem. Os pares continuam exploratórios e sujeitos à conferência de equivalência.

## Arquivos e reprodução

Snapshot `data/period-increment/71c2937bfffc48ad893b7e39da91f91c/`.

| Arquivo | Conteúdo |
|---|---|
| `target_observations.csv` e `.parquet` | As 6.371 observações de preço da UFC. |
| `new_references.parquet` | As 18.121 referências acrescentadas em 2022 e 2026. |
| `university_disparities.csv` e `.parquet` | Comparações com outras universidades. |
| `historical_disparities.csv` e `.parquet` | Comparações entre anos da UFC. |
| `comparison_membership.csv` e `.parquet` | Identidades das observações de cada comparação. |
| `new_target_exclusions.csv` e `.parquet` | Registros de preço dos anos novos excluídos e seus motivos. |
| `period_manifest.json` | Hashes, entradas, saídas e contagens. |

Com os arquivos oficiais já disponíveis em `data/ufc-2022-2026/archives/`, a integração e a verificação são offline.

```sh
uv run python scripts/verify_collection.py data/ufc-2022-2026 \
  --run-id faf4e34c4aca426bb4b4e39ee2a4e7db --target-only

uv run python scripts/build_period_increment.py \
  --acquisition data/ufc-2022-2026 \
  --run-id faf4e34c4aca426bb4b4e39ee2a4e7db \
  --consolidated data/consolidated/7ddaf3a2a0f244e9aad3f8c6e09fc451 \
  --disparities data/disparities/6cdcca694e2e4aa4adcd453c770fcba9

uv run python scripts/build_period_increment.py \
  --verify data/period-increment/71c2937bfffc48ad893b7e39da91f91c
```
