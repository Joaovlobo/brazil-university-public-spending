# Próximos passos — análise e visualização

**Base ampliada em 30/11/2026.** A coleta de 2022 e 2026 acrescentou 3.125 observações da UFC e 18.121 referências de outras universidades. A base ampliada tem 6.371 observações da UFC e 2.247 comparações externas. O recorte de 2026 termina em 30/11. [Resultados, arquivos e reprodução](../documentacao/incremento-2022-2026.md)

**Atualização de 30/11/2026.** O painel interativo em D3 cobre 2022 a 30/11/2026. A navegação usa nomes de categorias e classes do catálogo, e o mapa mostra a distribuição das referências por estado. O HTML funciona offline e permite consultar as evidências e exportar a seleção em CSV. [Painel em HTML](painel/index.html)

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

As análises de [cobertura, recuperação por descrição e preços por estado](../documentacao/README.md) estão reunidas em `documentacao/`. A prioridade é [recuperar comparáveis para a análise geral](../documentacao/comparacao-semantica.md) e medir o ganho em alvos com pares aprovados. O mapa de preços por UF é uma aplicação dessa base ampliada.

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

Para a visualização, usar a fila para apresentar valores altos a conferir, com quantidade, conceito do preço e documento de origem. O registro de uma anuidade ou de um serviço de apoio administrativo pode ter uma descrição resumida compartilhada mesmo quando o escopo varia. Os grupos por descrição servem para selecionar possíveis referências, com revisão do escopo, da unidade de fornecimento e das condições antes de calcular diferenças.

```sh
uv run public-spending triage \
  --consolidated-directory data/consolidated/7ddaf3a2a0f244e9aad3f8c6e09fc451 \
  --portal-directory data/portal/7689fbeb52ca4fde90b8ba19fbbb28e3

uv run python scripts/verify_validation.py data/triage/496135512e3246e3a693b569ebbd3114
```

Cada execução é offline e gera CSV e Parquet em `data/triage/<ID>/`. O verificador confere hashes dos arquivos de entrada, brutos e saídas, além de cobertura, identidade e ordenação da fila.

## Painel entregue para a disciplina

O painel local cobre **2022 a 30/11/2026**. A visão entre universidades tem **2.247 comparações exploratórias**. Após a revisão, 1.893 entram nos indicadores e gráficos, com 296 em 2022, 66 em 2023, 230 em 2024, 637 em 2025 e 664 em 2026. Entre as comparações com mediana, a mediana das diferenças é **−7,92%**. Com pelo menos três referências e duas universidades, a amostra passa a **564 comparações**. O filtro **Tipo de preço** permite examinar homologações e registros da Pesquisa de Preços. Cada comparação usa observações do mesmo tipo. [Ampliação da coleta](../documentacao/incremento-2022-2026.md) · [Auditoria de diferenças acima de +100%](../documentacao/auditoria-diferencas-acima-100.md)

| Gráfico | Pergunta respondida | Seleção aplicada |
|---|---|---|
| Barras por classe | Em quais classes há mais comparações? | Classe |
| Linha mensal | Em que meses as diferenças medianas mudam? | Mês |
| Dispersão | Como a quantidade se relaciona com a diferença de preço? | Produto descrito, com CATMAT e unidade |
| Mapa de calor | Quais combinações de classe e ano concentram diferenças de preço? | Classe e ano |
| Mapa do Brasil | Em quais estados estão as unidades compradoras que sustentam as comparações? | Estado da unidade compradora de referência |
| Rede bipartida | Quais universidades sustentam as comparações de cada classe? | Classe, universidade ou o vínculo entre ambas |

Todas as marcas selecionáveis na visão entre universidades atuam sobre os mesmos filtros. Os seis gráficos, os indicadores e a tabela são atualizados juntos. O mapa de calor mostra a mediana de cada célula e a quantidade de comparações no detalhe. A rede mostra as classes e universidades com mais comparações na seleção, com espessura proporcional às contagens dos vínculos. Os filtros de estado e universidade selecionam comparações que incluem uma referência compatível. A mediana continua usando a amostra completa disponível após a revisão de unidade e escala.

O filtro **Categoria** mostra grupos em linguagem direta, como Informática (grupo 70) e Alimentos e bebidas (grupo 89). O filtro **Classe dentro da categoria** lista os nomes oficiais e mantém o código entre parênteses. As buscas também reconhecem nomes e códigos. A versão offline usa 711 classes do catálogo oficial, obtidas nas duas páginas da API. [Catálogo de classes do Compras.gov.br](https://dadosabertos.compras.gov.br/modulo-material/2_consultarClasseMaterial)

O filtro **Unidade de fornecimento** passou de 124 rótulos de origem para 95 opções na visão entre universidades e de 74 para 59 no histórico. A padronização combina grafias, abreviações e medidas equivalentes do mesmo recipiente, incluindo a capacidade publicada em campo próprio. Embalagem e pacote de mesma medida declarada compartilham uma opção de navegação. Caixa, frasco e outras apresentações têm opções próprias. Os preços e a composição das amostras continuam vinculados à apresentação usada na análise. O detalhe e o CSV exibem a unidade original e o rótulo padronizado.

O seletor **Tema** oferece **Sistema**, **Claro** e **Escuro**, com preferência guardada no navegador quando o armazenamento está disponível. Os gráficos em D3 usam forma e cor na dispersão, padrões na cobertura e na rosca, e valores escritos no mapa de calor. A lista junto ao mapa oferece todos os estados da seleção como alternativa às regiões coloridas. Com o teclado, Tab entra nos gráficos, as setas percorrem as marcas, Enter aplica o filtro e Esc dispensa a dica. A revisão verificou os contrastes selecionados, a navegação no Chromium e os critérios automatizáveis do axe-core nas telas testadas, incluindo a largura de 320 px. Esses testes cobrem parte dos critérios de acessibilidade. [WCAG 2.2](https://www.w3.org/TR/WCAG22/)

O mapa usa a UF da unidade compradora registrada na fonte oficial. Para as referências originais, o vínculo usa compra, UASG, item, fornecedor e sequência do resultado. As comparações com mediana usam **5.409 vínculos de referência** nas **27 UFs**. Minas Gerais aparece em 727 comparações e o Rio Grande do Sul em 596. O mapa conta cada comparação uma vez por UF e informa referências e universidades distintas ao passar sobre o estado. Uma comparação pode aparecer em mais de uma UF. A cor mede cobertura da amostra. O contorno destacado indica o Ceará, UF da UFC. [Malha territorial do IBGE](https://www.ibge.gov.br/geociencias/organizacao-do-territorio/malhas-territoriais/15774-malhas.html)

A aba **Histórico da UFC** reúne **404 pares de anos**, dos quais 375 entram nos indicadores, com 126 aumentos da mediana posterior. A aba **Cobertura e triagem** mostra **10.434 observações**, com 6.371 preços incluídos, 421 excluídos com preço e 3.642 sem preço observado. Onze itens sem preço na base original ganharam um registro de preço no período ampliado. O levantamento de itens sem preço e a triagem documental partem da coleta original de 2023 a 2025. A fila mantém 850 evidências selecionáveis por valor, e o detalhe da cobertura preserva os 1.204 registros de evidência.

As tabelas permitem consultar IDs de compra, item e comparação, quantidades, composição da amostra e localizadores de origem. A exportação CSV respeita a seleção atual. O painel usa D3 7.9.0 distribuído com licença no HTML, com código em `dashboard/` e dados oriundos dos snapshots locais. [Documentação do D3](https://d3js.org/getting-started)

Os detalhes de cada registro trazem links para a compra no PNCP quando o controle foi identificado nos dados de origem, ou instruções com UASG, compra, item e código de catálogo para as buscas oficiais. As evidências do Portal da Transparência também apontam para os filtros de licitações ou contratos. O link de download aponta para o arquivo mensal no servidor do órgão. A análise usa a cópia armazenada em `data/`. [Consulta Detalhada do Compras.gov.br](https://www.gov.br/compras/pt-br/acesso-a-informacao/consulta-detalhada/consulta-detalhada)

```sh
uv run python scripts/build_dashboard.py \
  --consolidated data/consolidated/7ddaf3a2a0f244e9aad3f8c6e09fc451 \
  --disparities data/disparities/6cdcca694e2e4aa4adcd453c770fcba9 \
  --triage data/triage/496135512e3246e3a693b569ebbd3114 \
  --increment data/period-increment/b69b942203f34f209bbeb2ed72803c5b

uv run python scripts/build_dashboard.py --verify
```

Abra `data/dashboard/index.html` diretamente no navegador. A geração verifica a filiação e a integridade dos snapshots. O manifesto local permite conferir os arquivos do painel e `dashboard_data.json` contém os dados usados pelos gráficos. Para atualizar a versão distribuída pelo repositório, copie o HTML verificado para `docs/painel/index.html`. Os arquivos brutos de auditoria ficam em `data/`.

Se o snapshot do incremento estiver ausente ou registrar o hash de uma versão anterior do script, execute novamente a integração offline e use o diretório que ela informar em `--increment`. A regeneração após sincronizar a `main` reproduziu os 12 arquivos do incremento com hashes idênticos. [Comando para reproduzir o incremento](../documentacao/incremento-2022-2026.md#arquivos-e-reprodução)

## Revisão antes da apresentação

O painel recalcula as medianas após retirar referências com conflito documental de unidade ou especificação. O ácido cítrico de 2025 ficou sem mediana e o mercaptoetanol de 2026 passou a R$ 200,00/L, com uma referência. A revisão documental examinou a fila original de 402 comparações. Vinte foram validadas, 35 apresentaram conflito documentado e 347 ainda exigem confirmação de equivalência. Use **Mais filtros → Revisão de preços → Validação documental** para consultar os casos confirmados. O detalhe e o CSV preservam os percentuais originais. [Revisão documental da fila](../documentacao/revisao-documental-painel.md)

Usar a diferença de cobertura entre anos e o efeito do filtro de amostra para explicar os limites das comparações. Priorizar a conferência documental dos poucos itens em que unidade, embalagem ou modelo possam mudar a interpretação. A fila de valores altos sem CATMAT permanece disponível para revisão descritiva. Um benchmark comparativo para esses itens depende de descrições técnicas e referências compatíveis.

## Piloto da rede de contratos de serviços

A aba **Contratos de serviços** reúne **52 contratos assinados**, **60 itens**, **10 grupos de serviço** e **14 fornecedores identificados por CNPJ** na UASG 153045. Por ano de assinatura, são 23 contratos em 2023, 25 em 2024 e 4 em 2025. As contagens refletem a cobertura parcial do Portal da Transparência. Os 60 itens do grafo foram conferidos diretamente nos CSVs de 13 arquivos mensais, com verificação dos hashes dos ZIPs. [Painel offline](painel/index.html)

O grafo usa os identificadores oficiais de compra e item para localizar os serviços e o cabeçalho do contrato no mesmo ZIP para identificar a assinatura e o fornecedor. Cada ligação conta contratos distintos. Os nós de serviço usam o código CATSER quando disponível. Sem código, a descrição integral do item no Portal serve para agrupar textos coincidentes após normalização de espaços e maiúsculas. A tabela detalha os itens por contrato, com a data, o CNPJ e as linhas dos CSVs de origem. [Dicionário de contratos do Portal da Transparência](https://portaldatransparencia.gov.br/dicionario-de-dados/contratos)

### Possíveis atualizações

1. **Ampliar a cobertura.** Importar os contratos e seus itens do PNCP e do Compras.gov.br, recuperar os meses ausentes no Portal e conferir a identidade da unidade, do contrato, do item e do fornecedor entre fontes. Medir a cobertura por ano e UASG, preservando a origem de cada registro. [Dados abertos do Compras.gov.br](https://dadosabertos.compras.gov.br/swagger-ui/index.html)
2. **Documentar vínculos societários na época da assinatura.** Consultar o Quadro de Sócios e Administradores (QSA) pelo CNPJ e buscar registros históricos quando a situação cadastral atual for insuficiente. Registrar função, período, fonte e data da consulta. Um quadro cadastral atual deixa a situação histórica em aberto. [Consulta de CNPJ e QSA na Receita Federal](https://www.gov.br/pt-br/servicos/consultar-cadastro-nacional-de-pessoas-juridicas)
3. **Testar a hipótese de vínculo com agentes públicos.** Verificar, em atos oficiais ou registros públicos de nomeação e mandato, se a pessoa do quadro societário exercia função pública no período relevante. Usar o cadastro de Pessoas Politicamente Expostas (PEP) como uma das fontes. Exigir confirmação documental da identidade e da coincidência de datas. Tratar homônimos e lacunas como casos indeterminados. Se houver evidência, exibir o papel, o período e a fonte no painel, sem publicar CPFs. Um vínculo documentado, por si só, é insuficiente para inferir favorecimento ou conflito de interesses. [Cadastro PEP da CGU](https://portaldatransparencia.gov.br/download-de-dados/pep)
4. **Analisar execução financeira.** Vincular, quando houver chaves oficiais, os empenhos e pagamentos aos instrumentos assinados. Apresentar os valores por etapa e contabilizar os contratos cuja execução permanece sem cobertura. [Despesas públicas no Portal da Transparência](https://portaldatransparencia.gov.br/despesas)
