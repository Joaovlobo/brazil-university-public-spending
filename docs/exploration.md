# Exploração e primeiras visualizações

**Entrega concluída em 22/11/2026.** Snapshot: `data/exploration/56a8ad04027344068de36773c6c1537e/`. Política: `exploration-v1`.

O [relatório HTML local](../data/exploration/56a8ad04027344068de36773c6c1537e/report.html) funciona offline e reúne figuras, descrição dos produtos, preços/quantidades originais, denominadores, IDs e links das fontes. As figuras abaixo são cópias versionadas; os SVGs exportáveis, tabelas e código efetivo acompanham o snapshot. O [roteiro atualizado](next_steps.md) segue para um painel navegável e critérios de suficiência de amostra.

## Resultados e alcance

| Indicador | Resultado |
|---|---:|
| Universo UFC / observações incluídas na consolidação | 7.210 / 3.246 |
| Alvos com descrição utilizável e elegibilidade comparativa | 2.748 |
| Alvos com candidatos universitários estruturados do mesmo tipo de preço | 337 |
| Desses 337, alvos com descrição utilizável | **0** |
| Observações homologadas oficiais aproveitadas no complemento | **481** |
| Alvos com descrição/chave compatível com alguma referência | 215 |
| Alvos com descrição/chave compatível com candidatos universitários | **166** |
| Grupos descritos candidatos / grupos selecionados para figuras | 2.542 / 6 |
| Observações dos painéis: UFC / referências externas | 7 / 10 |

A disponibilidade por CATMAT, unidade e ano não bastava para comparar produtos: faltava descrição nos 337 alvos do mesmo conceito. A exploração mostrou a lacuna e aproveitou os resultados oficiais já recuperados, com seus próprios valores, unidades e descrições. Não transformou preços praticados em homologados por coincidência numérica e não realizou novas consultas às APIs.

As 481 observações oficiais são um complemento dirigido pelo piloto anterior, não uma amostra aleatória nem um censo de preços homologados. Entre as 740 referências conferidas, 76 foram suspensas por pareceres documentais problemáticos, 179 não tinham resultado recuperado apto e quatro tinham unidade ainda desconhecida. Os motivos ficam em `official_result_audit`; vários motivos podem coexistir na mesma linha.

## Seleção e comparabilidade exploratória

Primeiro foram ordenadas as classes pelo número de alvos comparativamente elegíveis com descrição utilizável; compras distintas, observações incluídas e código resolvem os demais critérios. As seis classes selecionadas foram **6515, 6520, 6640, 6810, 8915 e 8950**.

Em cada classe foi escolhido um grupo, priorizando presença de candidatos universitários, compras UFC distintas, instituições e referências disponíveis. A regra não consulta preços nem razões entre preços. Os valores altos e baixos foram preservados.

Cada grupo mantém o mesmo CATMAT, ano, dimensão, unidade-base, apresentação, conteúdo, conceito de preço, moeda e descrição normalizada. A normalização remove diferenças de caixa, acento, espaços e separadores textuais, preservando números, pontuação numérica, intervalos e qualificadores. Textos genéricos de aquisição e descrições vazias não entram nos gráficos de comparação. Igualdade de descrição não certifica a configuração ofertada, marca, entrega ou condições contratuais.

O complemento cria uma identidade própria para o resultado homologado, ligada à observação da pesquisa em `parent_reference_observation_id`. Confere compra, item, fornecedor, CATMAT, instituição, data, situação, moeda, preço e quantidade nos registros oficiais preservados. Usa `valorUnitarioHomologado`, `quantidadeHomologada` e `unidadeMedida`, sem dividir valor total. Não altera a observação da pesquisa.

O nome do órgão é mantido da pesquisa quando o código e a UASG são confirmados pelo cadastro. `official_uasg_name` preserva o nome da unidade, que pode ser apenas um campus ou setor. Indicadores hospitalares no órgão ou na unidade têm precedência; universidades continuam candidatas por nome/cadastro, sem validação institucional universal.

## Figuras

### Cobertura por ano

![Cobertura integral, incluindo observações sem preço ou fora do período](figures/exploration-20261122/01_coverage.png)

As 3.653 observações sem preço permanecem visíveis, sem serem preenchidas como zero. As 288 com resultado em 2026 ficam fora do recorte de preço 2023–2025. Os estados são mutuamente exclusivos e somam as 7.210 observações.

### Cobertura por classe

![Classes com mais observações incluídas e suas exclusões](figures/exploration-20261122/02_categories.png)

O gráfico apresenta as dez classes com mais observações incluídas; a tabela completa está no relatório. A classe 6520 reúne 534 observações retidas. São contagens de observações, sem soma de preços unitários ou inferência de gasto.

### Disponibilidade de candidatos universitários

![Disponibilidade por ano e conceito de preço](figures/exploration-20261122/03_availability.png)

A visão usa a cobertura estruturada da consolidação, antes do complemento homologado e da seleção por descrição. Categorias exclusivas distinguem mesmo conceito, somente outro conceito, ausência de candidato universitário e suspensão documental. Nenhum alvo é contado duas vezes na mesma barra.

### Preços dos produtos selecionados

![Preços nominais normalizados dos seis grupos selecionados](figures/exploration-20261122/04_prices.png)

| Classe | CATMAT | Produto | Ano | Observações UFC | Referências |
|---|---|---|---|---:|---:|
| 6515 | 623108 | Coletor de resíduos de serviço de saúde | 2025 | 1 | 2 |
| 6520 | 427588 | Caneta de alta rotação | 2025 | 2 | 2 |
| 6640 | 411052 | Sistema de filtração a vácuo | 2024 | 1 | 2 |
| 6810 | 366501 | Hidróxido de cálcio | 2024 | 1 | 1 |
| 8915 | 464617 | Legume processado, ervilha manteiga | 2023 | 1 | 1 |
| 8950 | 291893 | Sal refinado | 2025 | 1 | 2 |

Cada ponto corresponde a uma observação. Nos seis grupos, o conceito é homologado. Os eixos usam preço por unidade-base; unidades e valores originais permanecem nas tabelas. Pontos repetidos podem se sobrepor, e duas observações podem pertencer à mesma compra: as duas canetas UFC pertencem a uma compra. O relatório mostra compras, instituições e fornecedores distintos por escopo.

Há exemplos de preços UFC dentro e abaixo do intervalo observado externamente: o coletor custa R$ 3,93/unidade, ante R$ 3,74–4,84 nas duas referências; o sal custa R$ 1,10/kg, ante R$ 1,75–2,67. No hidróxido de cálcio há uma diferença nominal grande, R$ 2.950/kg contra R$ 90/kg, mas com uma única referência. Essa amplitude orienta uma inspeção futura de condições e apresentação; não estabelece benchmark ou irregularidade.

### Preço e quantidade

![Preço normalizado e quantidade adquirida na mesma unidade-base](figures/exploration-20261122/05_quantities.png)

O gráfico coloca preço e escala da compra em conjunto, sem atribuir uma relação causal nem ajustar regressão. A escala logarítmica é usada apenas quando a amplitude exige e aparece indicada nos eixos. Não houve exclusão por valor elevado.

### Composição institucional

![Instituições das referências dos produtos selecionados](figures/exploration-20261122/06_institutions.png)

A figura descreve apenas os membros externos dos grupos escolhidos. A contagem não representa participação nas compras federais. O órgão e sua unidade são conceitos separados, e as referências hospitalares não são reunidas automaticamente às universidades.

## Tabelas e reprodução

| Tabela, em CSV e Parquet | Granularidade |
|---|---|
| `coverage_by_year` | Ano/estado mutuamente exclusivo, com todo o universo UFC |
| `category_coverage` | Classe, inclusão, descrição, itens e compras distintas |
| `comparator_availability` | Ano/conceito de preço/estado exclusivo de candidatos universitários |
| `group_selection` | Todos os 2.542 grupos descritos, contagens, escolha e motivo |
| `plot_observations` | As 17 observações das figuras, com origem, identidade e campos originais |
| `group_statistics` | Grupo/escopo, denominadores, mínimo, quartis, mediana, máximo e faixa de quantidade |
| `institution_composition` | Órgão/escopo dos comparadores selecionados |
| `official_observations` | As 481 observações homologadas próprias do complemento |
| `official_result_audit` | As 740 referências examinadas, inclusão/exclusão e motivos |

Medianas e quartis são descritivos por observação. Os quartis usam interpolação linear com Decimal; os valores exatos normalizados permanecem como texto decimal, e os números de apresentação usam oito casas. `benchmark_validated=false` em todas as estatísticas. Um ou dois comparadores não fornecem referência robusta para sinalização automática.

```sh
uv sync
uv run public-spending explore \
  --consolidated-directory data/consolidated/7ddaf3a2a0f244e9aad3f8c6e09fc451 \
  --enrichment-directory data/enrichment/0a1c9550d1b7451a968f95d21f628e38

uv run python scripts/verify_validation.py \
  data/exploration/56a8ad04027344068de36773c6c1537e
```

Cada execução escreve um ID novo em `data/exploration/`. `--exploration-output` muda essa raiz e `--exploration-categories` escolhe de uma a doze categorias (padrão seis). O enriquecimento é opcional; sem ele, a exploração mostra somente os comparadores do conceito original, mantendo grupos sem referências explícitos. O comando é offline, não usa credenciais e não aceita `--refresh`. Usa Matplotlib com backend sem interface gráfica; HTML, PNGs e SVGs não dependem de CDN ou servidor.

O manifesto fixa entradas, parâmetros, política, saídas e código preservado. A verificação conferiu **1.659 entradas e 65 saídas**, recompôs as estatísticas dos membros dos gráficos e conferiu o universo UFC. Foram aprovados **164 testes**, com um live ignorado, além de Ruff e mypy. A [evidência versionada](evidence/exploration-20261122.json) registra resultados e hashes das figuras; os dados locais continuam ignorados pelo Git e precisam ser preservados com as entradas.
