# Próximos passos — análise e visualização

**Atualização: 22/11/2026. Consolidação e primeira exploração visual concluídas para o escopo da disciplina de Visualização de Dados.** Há seis figuras em PNG/SVG, relatório HTML offline e tabelas rastreáveis. A próxima etapa é transformar a exploração em um painel navegável e definir a suficiência das comparações antes de sinalizar disparidades.

O usuário definiu que pendências pontuais não devem consumir o projeto nem bloquear os demais itens. A política `academic-consolidation-v1` aplica essa orientação: conserva os controles que afetam a análise e registra limitações documentais. A revisão dupla de todos os produtos deixou de ser pré-requisito da exploração. Os pareceres anteriores permanecem preservados e nenhum par foi promovido artificialmente a equivalência documental confirmada.

## Objetivo e recorte

Investigar disparidades de preços unitários nas compras da UFC e comparar candidatos de outras universidades e instituições federais, mostrando cobertura, composição da amostra e limitações. Os resultados são exploratórios e não demonstram irregularidade ou prejuízo.

Recorte: **2023–2025, UASG 153045, órgão cadastral 26233**. O ano analítico é o da observação de preço; publicação e pagamento são conceitos separados. A aquisição por publicação não representa todas as compras de todas as unidades da UFC.

## Resultado da consolidação

Snapshot: `data/consolidated/7ddaf3a2a0f244e9aad3f8c6e09fc451/`.

| Indicador | Resultado |
|---|---:|
| Observações-alvo com cobertura preservada | 7.210 |
| Observações-alvo com preço positivo | 3.557 |
| Observações-alvo incluídas na base limpa | **3.246** |
| Retenção entre observações com preço | **91,26%** |
| Retenção entre todas as observações-alvo | 45,02% |
| Alvos incluídos por ano: 2023 / 2024 / 2025 | 750 / 748 / 1.748 |
| Referências externas incluídas | **274.985** |
| Alvos / referências utilizáveis em grupos exploratórios | 3.198 / 274.909 |
| Alvos / referências preservados apenas na exploração descritiva por pendências documentais | 48 / 76 |
| Alvos com candidatos universitários do mesmo tipo de preço | 337 |
| Alvos com candidatos universitários de outro tipo de preço | 2.002 |
| Grupos estruturados por papel e escopo | 27.647 |

As contagens são de observações, não de compras ou produtos únicos. Os conjuntos de candidatos podem se sobrepor. Os 91,26% não representam cobertura de todo o universo: 3.653 observações não têm preço e outras têm impedimentos como data fora do período, cancelamento ou unidade desconhecida. Esses casos permanecem na cobertura e na tabela de exclusões.

As 48 observações-alvo envolvidas em revisões inconclusivas, divergentes ou negativas, incluindo os casos de papel e cadeados, não bloqueiam a base. Conservam-se seus preços para descrição, mas ficam fora dos grupos comparativos. Essa exclusão é conservadora: uma restrição encontrada em um par suspende a observação inteira nos grupos desta versão.

O [relatório da consolidação](data_consolidation.md) descreve os campos e a reprodução; a [evidência da execução](evidence/consolidation-20261122.json) registra os resultados e a integridade. O [roteiro anterior](next_steps_20261116.md), a [avaliação documental](stage2_validation.md) e seus snapshots continuam disponíveis como histórico.

## Reproduzir ou conferir

```sh
# Offline; escreve um novo snapshot, preservando aquisição e revisões.
uv run public-spending consolidate \
  --analysis-directory data/analysis/9ebe8c97ed2a43029f05a6296c313b13 \
  --stage2-directory data/stage2/4f0842ef235b481db7cdada4ae171862

# Somente leitura: confere hashes, cobertura e denominadores.
uv run python scripts/verify_validation.py \
  data/consolidated/7ddaf3a2a0f244e9aad3f8c6e09fc451
```

Não é necessário repetir coleta, `normalize`, enriquecimento ou leitura geral de PDFs. Os dados locais são ignorados pelo Git; preservar os diretórios de dados e os manifestos em conjunto.

## Etapa entregue: exploração e primeiras visualizações

Snapshot: `data/exploration/56a8ad04027344068de36773c6c1537e/`. Abrir `report.html` para figuras, descrições, denominadores e fontes. O [relatório da exploração](exploration.md) inclui cópias versionadas das figuras e a [evidência da execução](evidence/exploration-20261122.json).

O comando `explore` executou a seleção por cobertura e compras, o filtro local de descrições e a geração dos gráficos. Os 337 alvos com candidatos universitários estruturados do mesmo conceito não tinham descrição utilizável. Essa lacuna foi mostrada, sem usar CATMAT isolado como prova de produto. O complemento local dos resultados oficiais gerou **481 observações homologadas próprias**, mantendo a pesquisa de preços separada. No universo descrito, há **215 alvos com alguma referência compatível e 166 com candidatos universitários**; esses conjuntos continuam exploratórios.

Foram selecionadas seis classes, pela cobertura descrita: **6515, 6520, 6640, 6810, 8915 e 8950**. As seis figuras mostram cobertura por ano, classes, disponibilidade de comparadores, preços por produto, preço/quantidade e composição institucional. Os painéis de produtos contêm **sete observações UFC e dez referências**, com uma ou duas referências por grupo. Não há suficiência demonstrada para benchmark robusto ou sinais automáticos.

```sh
uv run public-spending explore \
  --consolidated-directory data/consolidated/7ddaf3a2a0f244e9aad3f8c6e09fc451 \
  --enrichment-directory data/enrichment/0a1c9550d1b7451a968f95d21f628e38

uv run python scripts/verify_validation.py \
  data/exploration/56a8ad04027344068de36773c6c1537e
```

O complemento não consulta rede nem reabre a coleta. A classe vem do item; o nome do órgão é conservado quando seu código é confirmado pelo cadastro, com o nome da UASG separado. Indicadores hospitalares têm precedência. Grupos exigem a mesma descrição normalizada, CATMAT, ano, unidade/apresentação/conteúdo, tipo de preço e moeda. A seleção não usa diferenças de preço; condições contratuais e configuração ofertada continuam sem certificação documental geral.

Os critérios desta entrega eram:

1. Usar `category_summary` para escolher categorias pela cobertura, quantidade de compras e interesse da análise. Mostrar a distribuição por ano e classe, com os casos excluídos visíveis no contexto.
2. Explorar `analysis_observations` filtrando `role=target`. Mostrar disponibilidade de preço, quantidade de itens e distribuição de preços **dentro da mesma unidade/apresentação, produto e tipo de preço**. Não somar observações como se fossem pagamentos, nem somar preços unitários para estimar gasto.
3. Para comparação externa, usar somente observações com `comparison_eligible=true` e os mesmos componentes de `candidate_group_id`. Separar universidades, hospitais/EBSERH e demais órgãos; deixar claro que a classificação universitária ainda é candidata, baseada no cadastro/nome.
4. Inspecionar descrições e quantidades das categorias escolhidas. CATMAT e unidade estabelecem candidatos, não igualdade garantida de produto. Excluir localmente grupos heterogêneos ou descrições insuficientes para a comparação desejada, sem reabrir a validação integral.
5. Construir um notebook ou script reproduzível com gráficos iniciais: cobertura por ano/classe, disponibilidade de comparadores, distribuição em categorias selecionadas e composição por instituição. Escolher o conjunto final de gráficos a partir desses resultados.

**Resultado:** critérios atendidos, com gráficos e tabelas reproduzíveis. Verificação: 1.659 entradas, 65 saídas; 164 testes aprovados e um live ignorado, Ruff e mypy aprovados. Preservar o snapshot com as entradas; as figuras em `docs/figures/exploration-20261122/` podem acompanhar a apresentação e o repositório.

## Referência estatística e sinais exploratórios

**Avaliação dirigida por disparidade executada em 22/11/2026:** a [análise dos maiores percentuais](price_disparities.md) usa todos os resultados oficiais já no cache, com 1.064 alvos comparados a outras universidades e 337 comparações entre anos da UFC. Snapshot: `data/disparities/6cdcca694e2e4aa4adcd453c770fcba9/`. As tabelas incluem média, mediana, percentuais, composição e IDs, sem classificar superfaturamento.

O painel deve permitir alternar o ranking bruto e os casos com amostras maiores, mostrar quantidade/modelo/unidade e alertar sobre os extremos de apresentação. Priorizar a conferência de suporte de extintor, mostarda e açúcar demerara; há diferenças grandes com comparadores de escala próxima. Não usar os extremos de manitol, caseína, alginato, sutura ou equipamentos com modelos não demonstrados como prova automática. O exemplo de hidróxido de cálcio mudou de +3.177,78% para −60,14% ao ampliar o conjunto de uma para duas referências.

A etapa seguinte poderá calcular medianas/quartis e diferenças relativas nos grupos selecionados, identificados como referências exploratórias. Antes de sinalizar um alvo, informar observações, compras, instituições e fornecedores distintos; definir suficiência e verificar a sensibilidade a amostras pequenas, janela temporal e quantidade adquirida.

**Não misturar automaticamente homologado com praticado.** A exploração já produziu o complemento `official_observations` com preços homologados próprios. Ele é dirigido pelo piloto e não amplia a cobertura da pesquisa para toda a população. Os 2.002 alvos com candidatos estruturados de outro conceito continuam sendo oportunidades a examinar, não comparações prontas. Igualdade numérica não basta para renomear a pesquisa de preços.

Não remover comparadores pelo fato de serem caros. Preservar valores nominais; correção monetária, se usada, precisa de metodologia explícita. Examinar documentos apenas nos poucos casos em que uma lacuna relevante possa alterar a interpretação de um gráfico ou sinal.

## Triagem dos itens sem preço na base consolidada

A triagem conserva os **3.653 itens** da UFC com preço ausente na consolidação. Entre eles, **1.033** estavam sem CATMAT. O vínculo usa o ID da compra e o ID do item para recuperar os resultados do Compras.gov.br e as linhas de itens do Portal da Transparência. O campo de catálogo nativo continua disponível para serviços. O Portal tem cobertura parcial no recorte.

Dos 3.653 itens, **791** entraram na fila de revisão com pelo menos uma evidência utilizável, **110** têm evidências que exigem revisão e **2.752** ficaram sem evidência vinculada nas entradas usadas. A fila contém **850 registros utilizáveis** referentes aos 791 itens, com 747 resultados homologados e 103 itens de contrato. O mesmo item pode ter mais de um registro de resultado ou contrato. A execução preservou **268 evidências para revisão** e identificou **86 repetições de um mesmo item de contrato em arquivos mensais**.

| Tabela | Uso |
|---|---|
| `item_coverage` | Cobertura por item, descrição, código de catálogo nativo, motivos da exclusão original e contagem das evidências recuperadas. |
| `price_evidence` | Registros da fonte com preço, quantidade, tipo de valor, data, situação e alertas. Cada registro tem chave de origem, URL, arquivo bruto e, para o Portal, nome e linha do CSV no ZIP. |
| `review_queue` | Fila decrescente por valor, dentro de cada combinação de `price_type` e `value_basis` (unitário ou total). `value_rank` ordena a revisão. Um mesmo registro pode aparecer em ambas as faixas de valor. |
| `comparison_candidates` | Tabela de candidatos por descrição detalhada, unidade, ano e tipo de preço, com pelo menos duas compras distintas. Esta execução ficou com **zero grupos** após exigir detalhe além da descrição resumida. |

O valor unitário de `ItemCompra` segue o [dicionário de contratos](https://portaldatransparencia.gov.br/dicionario-de-dados/contratos). Para o recorte temporal, a triagem usa a assinatura do contrato, vinculada ao cabeçalho no mesmo arquivo. A fila informa quando o total foi calculado por preço unitário × quantidade. A unidade de fornecimento dos registros contratuais permanece pendente de confirmação. O valor de `ItemLicitação` é total e fica na tabela de evidências como contexto. [Dicionário de licitações](https://portaldatransparencia.gov.br/dicionario-de-dados/licitacoes)

```sh
uv run public-spending triage \
  --consolidated-directory data/consolidated/7ddaf3a2a0f244e9aad3f8c6e09fc451 \
  --portal-directory data/portal/7689fbeb52ca4fde90b8ba19fbbb28e3

uv run python scripts/verify_validation.py data/triage/496135512e3246e3a693b569ebbd3114
```

Cada execução é offline e gera CSV e Parquet em `data/triage/<ID>/`. O verificador confere hashes dos arquivos de entrada, brutos e saídas, além de cobertura, identidade e ordenação da fila.

## Dashboard e apresentação

**Próxima entrega prioritária:** um painel sobre os dados existentes, sem nova rodada geral de coleta ou auditoria. Partir de `category_coverage`, `group_selection`, `plot_observations` e `group_statistics`, além da cobertura consolidada.

1. Permitir navegar por ano, classe, CATMAT, conceito de preço e instituição, com preços, quantidades, descrições e fontes visíveis.
2. Exibir as ausências e exclusões junto à cobertura. Mostrar os demais grupos descritos quando tiverem membros recuperáveis; as seis classes desta entrega são exemplos dirigidos, não o limite definitivo do painel.
3. Identificar amostras pequenas como insuficientes para referência. Definir e testar suficiência por compras/instituições/fornecedores antes de habilitar sinalização; o painel descritivo pode funcionar enquanto isso.
4. Preparar a narrativa e as figuras finais para a disciplina. Revisar documentos somente em casos cuja lacuna possa mudar uma conclusão apresentada.

Construir o dashboard sobre as tabelas consolidadas e os resultados exploratórios reproduzidos. Incluir filtros de ano, classe, produto, unidade, conceito de preço e instituição. Exibir cobertura e exclusões junto aos resultados, permitir consultar IDs/fontes e distinguir distribuição exploratória de equivalência documental confirmada.

O projeto termina quando as visualizações explicarem as disparidades observadas e as limitações da comparação no recorte escolhido, com metodologia e dados rastreáveis. Não exige auditar individualmente todos os materiais comprados.
