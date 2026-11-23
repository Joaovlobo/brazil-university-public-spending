# Próximos passos — da exploração de preços às comparações validadas

**Arquivo histórico de 16/11/2026.** O [roteiro atual](next_steps.md) aplica o escopo acadêmico definido em 22/11/2026 e encerra a consolidação para exploração. As exigências documentais abaixo descrevem a política anterior de certificação de pares.

**Atualização:** 16/11/2026, após avaliação independente automatizada, complementos documentais dirigidos e consolidação offline. O [relatório da etapa 2](stage2_validation.md) e a [evidência consolidada](evidence/stage2-validation-20261116.json) registram método, decisões, limitações e verificações.

**A etapa 2B permanece aberta: nenhum par recebeu a dupla confirmação necessária à liberação.** A execução da avaliação terminou; isso não representa prontidão dos dados para estatística. O próximo trabalho é obter evidência específica dos produtos ofertados, sem repetir a coleta integral nem ler indiscriminadamente os anexos.

## 1. Objetivo final e recorte

Identificar disparidades atípicas de preço unitário em compras de produtos efetivamente equivalentes, comparando a UFC com outras universidades e, separadamente, outras instituições federais. Cada comparação deverá permitir consultar seus registros, condições e evidências.

O recorte permanece **2023–2025, UASG 153045, órgão cadastral 26233**. A descoberta usa publicação da compra e, nos recursos diretos legados, ano do aviso. Não corresponde a todas as UASGs da UFC nem a um censo de homologações. O ano analítico decorre da data pertinente ao preço, separada de publicação e pagamento.

A revisão atual avalia especificações e condições documentalmente contratadas; não certifica a conformidade física dos produtos entregues. Benchmark, sinais e dashboard continuam posteriores à validação.

## 2. Situação confirmada

| Indicador | Resultado |
|---|---:|
| Itens distintos / observações-alvo preservadas | 7.194 / 7.210 |
| Itens / observações-alvo com elegibilidade básica | 3.233 / 3.246 |
| Referências preservadas / com elegibilidade básica | 283.084 / 277.969 |
| Observações totais / grupos exploratórios | 290.294 / 27.696 |
| Alvos com candidatos universitários do mesmo / outro tipo de preço | 349 / 2.033 |
| Alvos selecionados no piloto | 354 |
| Alvos por ano: 2023 / 2024 / 2025 | 110 / 117 / 127 |
| Pares do piloto | 740 |
| Referências: conferência moderna concluída / pendente | 535 / 205 |
| Anexos preservados / contratações consultadas | 652 / 563 |
| Observações do piloto com anexos / sem controle PNCP inequívoco | 832 / 262 |
| Observações tratadas no legado: alvos / referências | 74 / 192 |
| Itens / registros de pregão recuperados no legado | 254 / 217 |
| Representações alternativas de ID confirmadas / não confirmadas | 7 / 6 |
| Pares reservados avaliados por ambos os agentes | 68 |
| Pares adicionais de desenvolvimento avaliados por ambos | 6 |
| Alvos distintos avaliados pelos dois agentes | 46 |
| Pares liberados por dupla confirmação | **0** |

Linhas, observações, itens, compras, fornecedores e instituições são denominadores distintos. Os conjuntos de candidatos do mesmo e de outro conceito de preço podem se sobrepor. A elegibilidade básica e o CATMAT não demonstram equivalência documental.

A partição reservada contém 48 alvos, dos quais 42 possuem os 68 pares avaliados. Os seis casos adicionais de cadeado e papel abrangem quatro outros alvos e ficaram fora das métricas dessa partição. Somadas as duas rejeições históricas de controles, há alguma revisão para 48 alvos; isso não transforma os demais em revisados.

### Decisão atual dos 740 pares

| Estado consolidado | Pares |
|---|---:|
| Evidência insuficiente, com concordância | 57 |
| Divergência entre revisores, bloqueados | 15 |
| Rejeição com concordância dos dois agentes | 2 |
| Rejeições históricas preservadas | 2 |
| Ainda sem revisão documental concluída | 664 |
| Aceitos e liberados | **0** |

As decisões automáticas anteriores — 631 encaminhamentos à revisão e 109 rejeições — permanecem preservadas separadamente. Não foram convertidas em decisões documentais.

A cobertura conserva todas as 7.210 observações: 3.964 inelegíveis, 2.892 fora do piloto, 289 com revisão documental pendente, 30 com revisão inconclusiva, 17 selecionadas sem par, 13 com divergência e cinco parcialmente revisadas. Há 754 observações com ano de preço 2023, 751 com 2024 e 1.764 com 2025; outras 3.941 têm ano fora do recorte ou desconhecido e continuam explícitas. Os três anos têm zero par liberado.

Validação técnica: **135 testes aprovados, um teste live ignorado; Ruff e mypy aprovados**. A conferência do novo snapshot verificou 454 entradas/provas e 41 saídas. Sucesso técnico não substitui a comprovação documental.

## 3. Entradas preservadas e reprodução

| Camada | Diretório |
|---|---|
| Aquisição principal | `data/ufc-2023-2025/processed/90370d170cad49e5830ff1867a45ab37/` |
| Diagnóstico e piloto ampliado | `data/analysis/9ebe8c97ed2a43029f05a6296c313b13/` |
| Resultados oficiais e cadastros dos comparadores | `data/enrichment/0a1c9550d1b7451a968f95d21f628e38/` |
| Inventário de anexos e fila documental | `data/documents/22181a9883134615828d6c680355315d/` |
| Conferência inicial dos anexos | `data/document-validation/a73f9de815ed407fa88f0ae90597504c/` |
| Legado reproduzido offline | `data/legacy/f7199de8e48b4c89807dd09c17a2b989/` |
| Duas revisões históricas incorporadas | `data/comparability/fc5258671742407f8e5768df9ef10930/` |
| Pacote cego, pareceres e complementos congelados | `data/stage2-review/3053a31a18ad45b49aecd782391d3da4/` |
| Consolidação atual da etapa 2 | `data/stage2/4f0842ef235b481db7cdada4ae171862/` |
| Complemento parcial do Portal | `data/portal/7689fbeb52ca4fde90b8ba19fbbb28e3/` |

Os manifestos fixam entradas, evidências, versões e saídas. Os snapshots anteriores continuam preservados; o relatório descreve também os três índices de texto dirigidos. Dados locais são ignorados pelo Git: preservar os diretórios, brutos, caches, `state.sqlite`, documentos, pareceres e manifestos em conjunto.

Conferência somente de leitura, sem rede ou regravação:

```sh
uv run python scripts/verify_analysis.py \
  data/analysis/9ebe8c97ed2a43029f05a6296c313b13
uv run python scripts/verify_validation.py \
  data/stage2/4f0842ef235b481db7cdada4ae171862
```

A [reprodução da consolidação](stage2_validation.md) utiliza os pareceres congelados; não significa regenerar os mesmos julgamentos por uma nova execução de agentes. Não usar `--refresh` ou renormalizar a aquisição para retomar esta fase.

## 4. Artefatos atuais

| Artefato | Utilização e limite |
|---|---|
| `price_observations.*`, `price_candidate_groups.*` | Exploração integral; medianas/quartis permanecem com `benchmark_validated=false` |
| `pilot_selection.*`, `coverage_diagnostic.*` | Seleção por ano/classe/conceito de preço, independente da diferença de preço; partições por compra |
| `price_semantics_checks.*`, `legacy_checks.*`, `legacy_coverage.*` | Registros oficiais recuperados, identidades, valores originais e pendências; não aprovam pares automaticamente |
| `document_inventory.*`, `document_acquisition_queue.*` | Anexos por controle oficial; vínculo à contratação não comprova menção ao item |
| `document_reading_plan.json` e planos adicionais | Justificam lacunas, pares e documentos cuja leitura é necessária |
| `index.json`, `pdfs.json`, `pages/`, `search.sqlite` nos índices dirigidos | Texto e páginas com hashes, membros de arquivos e limitações; PDFs sem texto não são declarados inexistentes |
| `stage2_pairs.parquet` / `.csv` | Os 740 pares com triagem, pareceres, estado consolidado e bloqueios separados |
| `stage2_coverage.parquet` / `.csv` | As 7.210 observações; distingue pendência, revisão parcial, inconclusão, divergência, inelegibilidade e ausência de par |
| `document_evidence.parquet` / `.csv` | Provas de ambos os revisores com observação, dimensão, localização, origem e hash |
| `stage2_review_history.json` | Pareceres iniciais e atuais, sem apagar discordâncias ou tentativas de aceitação bloqueadas |
| `pending_evidence.json` | Motivos e próxima prova necessária nos casos avaliados ainda não resolvidos |
| `matching_quality.json` | Matrizes de decisões, denominadores, complementos e limites; não é acurácia populacional |
| `validated_pairs.parquet` / `.csv` | Tabela de liberação com esquema definido, atualmente vazia |
| `stage2_manifest.json` | Integridade, código preservado, cobertura por ano e condição de saída bloqueada |

O [dicionário das tabelas](price_tables.md) e o [fluxo anterior de incorporação](documentary_reviews.md) continuam válidos para seus snapshots. A consolidação atual acrescenta a exigência de concordância independente; o comando anterior `review` não a substitui.

## 5. Critérios e resultado da avaliação

A [política `stage2-quality-v1`](stage2_quality_policy.json) foi fixada antes da comparação dos pareceres. Cada aceitação exige evidência das cinco dimensões para ambos os membros: identidade, produto, unidade/apresentação, condições e semântica do preço. Exige também instituição externa confirmada, ausência de conflito de duplicação e aceitação dos dois revisores. Divergência impede liberação; nova evidência exige nova versão e confirmação independente.

O usuário autorizou um segundo agente automatizado. Ele recebeu casos reservados sem decisões automáticas, vereditos primários ou razões de preço. Ambos preservaram seus pareceres antes da comparação. **Não houve revisão humana nem padrão-ouro humano.** Erros dos agentes podem ser correlacionados.

Nos 68 pares reservados, o agente independente registrou 14 rejeições e 54 inconclusões. Os pareceres iniciais concordaram em 54 pares e divergiram em 14. Taxas de falsa aceitação e falsa rejeição ficaram indisponíveis por falta de aprovações/positivos nos denominadores pertinentes. Inconclusão não foi contada como erro confirmado; a seleção dirigida não autoriza extrapolação para toda a base.

O complemento de um par de hipoclorito localizou cláusulas de entrega/validade, mas não resolveu a divergência de comparabilidade. Os seis casos adicionais são de desenvolvimento, escolhidos por especificações objetivas e fontes disponíveis; não ampliam artificialmente a amostra reservada ou suas métricas.

### Consultas documentais somente quando necessárias

Usar os estruturados quando suficientes. Consultar edital/TR, proposta ou resultado documental apenas para uma lacuna que possa alterar a decisão. Registrar par, dimensão faltante e motivo; não indexar todo o acervo como pré-requisito de cada comparação.

Nesta revisão primária foram selecionados 21 anexos distintos em três planos dirigidos, que contêm 78 PDFs únicos: 74 com texto extraível e quatro sem texto extraível. Extração não equivale a leitura integral. Páginas específicas relevantes foram inspecionadas visualmente quando necessário, com originais e imagens auxiliares preservados; não houve OCR geral.

Achados que orientam o próximo trabalho:

- **Papel A4:** formato, cor, gramatura e embalagem coincidem, mas o TR UFC exige material alcalino. Nas provas examinadas das referências, esse atributo não ficou demonstrado. Marca igual, inclusive Report/Report, não preenche composição ausente.
- **Cadeados:** catálogo com haste inox diverge de TR UFC com haste cementada/cromada. Referências com inox ou apenas cromado não demonstram automaticamente a construção requerida. Não substituir a descrição original nem equiparar tratamentos por suposição.
- **Hipoclorito:** entrega de 30/15 dias e validade residual de 80%/dois terços permanecem documentadas como diferenças relevantes não resolvidas. Diferença de mínimos também não comprova incompatibilidade necessária.
- **Detergente:** cadastro em mililitro e anexo com fornecimento em frasco exigem vínculo ao conteúdo e à base do valor; não multiplicar/dividir por 1.000 por suposição.

## 6. Obtenção e lacunas que permanecem

A recuperação do [legado](legacy_evidence.md) terminou sem erros de consulta na retomada e foi reproduzida offline: 266 observações, 254 itens, 217 registros de pregão e 495 respostas preservadas. Fornecedor demonstrado em 56 observações, desconhecido em 209 e conflitante em uma; valor homologado legado continua sem promoção automática a unitário. Contagens se sobrepõem e não substituem revisão de produto/condições.

Os dois contêineres RAR/7z antes pendentes passaram pelo teste nativo de integridade, com ferramenta/origem/hash registrados na [evidência de formatos](evidence/archive-formats-20261116.json). Houve também leitura dirigida de um RAR aninhado. Integridade de arquivo não aprova produto ou semântica.

| Pendência | Ação necessária |
|---|---|
| Três pares de papel com requisito alcalino não demonstrado | Obter proposta/ficha do produto efetivamente ofertado, vinculada à compra/item/fornecedor; não usar apenas nome da marca ou catálogo genérico |
| Conflitos de especificação dos cadeados | Localizar esclarecimento/proposta aplicável e demonstrar material da haste, tratamento, chaves e trava; conservar rejeições e pendências |
| Divergências ou lacunas dos demais pares avaliados | Usar `pending_evidence.json`; recuperar somente a prova necessária e produzir nova versão de pareceres |
| 664 pares ainda sem revisão documental concluída | Priorizar por atributos verificáveis e disponibilidade de evidência, sem seleção por diferença de preço e sem chamar pendência de rejeição |
| 205 referências pendentes nas rotas modernas, 192 tratadas no legado | Usar os registros já recuperados; resolver casos necessários sem declarar os 205 aptos por recuperação técnica |
| 262 observações sem controle PNCP inequívoco | Buscar documentos apenas para os casos priorizados, pelos IDs originais; ausência de controle não implica inexistência de compra/documento |
| Legado com dois itens ambíguos, dez referências sem registro inequívoco e seis aliases não confirmados | Consulta dirigida quando necessária ao par, preservando hipóteses e IDs originais |
| 23 itens com preço positivo barrados por unidade e 5.114 referências com unidade desconhecida | Demonstrar unidade/apresentação nos grupos priorizados; não inventar conversões |
| Portal: 19 arquivos anunciados bloqueados e 20 meses não anunciados | Complemento parcial preservado; acesso/importação oficial quando relevante ao caso, respeitando a verificação humana da fonte |

As 32 coincidências numéricas/fornecedor do Portal continuam pistas, sem aprovação de evento. Pagamento, empenho, liquidação e valores totais não preenchem homologação ou preço unitário por suposição. Instruções do Portal estão no [resultado da aquisição](acquisition_completion.md).

## 7. Condição de saída da etapa 2B

A infraestrutura, recuperação e avaliação registradas foram executadas. A liberação dos dados **não** foi concluída: `stage_2_complete=false`, `statistical_preparation_ready=false` e `stage_2_exit_gate=blocked_no_independently_confirmed_pair`.

Para liberar um subconjunto, cada par deve satisfazer a política: provas substantivas e rastreáveis das cinco dimensões, ambos os revisores concordando em aceitar, identidade institucional externa confirmada e duplicações sem conflito. Os demais preservam estado e motivo; os três anos e a cobertura do universo continuam explícitos. Não há extrapolação para o restante do CATMAT, categoria ou período.

Sem par liberado, não iniciar benchmarks ou sinais. Havendo liberação futura, a etapa 3 ainda deverá definir e validar suficiência de comparadores, compras, instituições, fornecedores e condições; um par aprovado isolado não estabelece benchmark robusto.

## 8. Fases seguintes até o objetivo final

### 8.1. Etapa 3 — referência estatística por alvo ou grupo validado

Usar somente comparações aprovadas segundo a política versionada. Não presumir equivalência transitiva entre todos os produtos de um grupo exploratório; a referência de cada alvo deve apontar seus comparadores efetivamente aceitos.

Definir tamanho mínimo da amostra, número de compras/instituições, janela temporal, escala de quantidade e tratamento de concentração por compra/fornecedor. Avaliar mediana, quartis e medidas de dispersão no piloto. Os parâmetros precisam de justificativa e validação; não há limites universais definidos nesta entrega.

Manter o desenho retrospectivo por ano no primeiro ciclo. Se houver correção monetária ou análise com informações disponíveis na data da compra, versionar a mudança e sua metodologia. Preservar valores nominais e não aplicar automaticamente um índice geral a todas as categorias.

Entregas propostas: `price_benchmarks.parquet` e `benchmark_membership.parquet`, com unidade, tipo de preço, período, comparadores incluídos/excluídos, compras/instituições/fornecedores distintos e restrições. Casos insuficientes recebem `insufficient_evidence`, com motivo; não preencher referência por média nacional genérica ou preço estimado.

### 8.2. Etapa 4 — sinais de disparidade e sensibilidade

Com referência positiva e validada, calcular razão de preços e diferença relativa, usando valores decimais antes do arredondamento de apresentação. Só calcular diferença monetária projetada quando quantidade e unidade forem compatíveis e as hipóteses estiverem explícitas.

Validar o critério de sinalização por categoria. Tratar amostras pequenas, dispersão zero e preços repetidos; testar sensibilidade à janela temporal, escala de quantidade, instituição, compra e fornecedor. Comparadores não podem ser removidos apenas porque são caros.

Entrega proposta: `price_signals.parquet`, preservando alvos sinalizados, não sinalizados e não avaliáveis, com referência, medida, regra e evidências. O resultado é um sinal para investigação, sem inferir valor pago, prejuízo ou irregularidade comprovada.

### 8.3. Etapa 5 — revisão dos casos sinalizados

Conferir documentos dos casos priorizados e possíveis explicações: especificação, lote, garantia, logística, prazo, local de entrega e alterações contratuais. Distinguir hipótese estatística, explicação documentada e questão ainda aberta.

Entrega proposta: `review_cases.md` e tabela de casos com documentos, conclusões e pendências. Essa revisão dos sinais tem finalidade diferente da revisão prévia de equivalência dos produtos.

### 8.4. Etapa 6 — dashboard e entrega final

Construir o dashboard sobre tabelas estabilizadas. Permitir filtrar ano, categoria, produto, unidade/apresentação, tipo de preço, instituição e estado de comparabilidade. Mostrar preço da UFC, referência, distribuição dos comparadores, quantidade, tamanho e composição da amostra e justificativa do sinal.

Exibir cobertura, casos não avaliáveis e limitações do Portal, com acesso aos identificadores e documentos. A visão exploratória de candidatos deve ser distinguível da visão de comparações aprovadas. O usuário deve conseguir entender por que um caso foi sinalizado e quais evidências sustentam essa leitura.

**Condição de conclusão do projeto:** tabelas finais e visualizações permitem analisar disparidades entre compras comparáveis, reproduzir cálculos, rastrear comparadores e reconhecer os casos sem evidência suficiente, dentro do recorte declarado.

## 9. Próximo ciclo de trabalho

**Escopo imediato:** resolver a comprovação de material alcalino nos três pares abaixo. Usar os pareceres e documentos já preservados; buscar proposta vencedora ou ficha técnica ligada ao produto ofertado pelo fornecedor identificado.

| Item UFC | Comparador e item | CNPJ do fornecedor da referência |
|---|---|---|
| `1530450590021202400004` | UFCG — `1581990590008202400030` | `45264257000199` |
| `1530450590030202500013` | UFRJ — `1531610690030202500013` | `56904721000180` |
| `1530450590030202500013` | UFES — `1530500592007202500034` | `56210262000135` |

Os `pair_id` completos estão em `paper_cases.json` no pacote congelado e na [evidência consolidada](evidence/stage2-validation-20261116.json). Registrar origem, tentativa de obtenção, vínculo ao item/modelo e hash de cada nova prova. Se o atributo continuar não demonstrado, conservar a insuficiência e explicar a lacuna remanescente.

1. Retomar o snapshot atual e conferir os hashes com o verificador somente de leitura.
2. Priorizar as três pendências de papel A4 identificadas no relatório: procurar proposta vencedora/ficha técnica vinculada aos itens e fornecedores que demonstre material alcalino. O restante das cinco dimensões já foi conferido nesses casos; repetir apenas o que nova evidência puder alterar.
3. Para cadeados e outros casos necessários, resolver o conflito específico de especificação ou manter o par excluído da liberação; não fazer nova varredura geral de PDFs.
4. Acrescentar pareceres versionados com a evidência nova e nova confirmação do segundo agente, preservando as versões e os julgamentos anteriores. Não resolver divergência por preferência do coordenador.
5. Consolidar novamente os 740 pares e a cobertura das 7.210 observações, mantendo os casos adicionais separados das métricas reservadas. Conferir instituição e duplicações nos candidatos à liberação.
6. Avançar à etapa 3 somente nos pares efetivamente liberados. Se nenhum passar, manter o bloqueio e a necessidade documental explícitos.

**Próxima entrega:** comprovação do atributo pendente nos casos priorizados e eventual liberação restrita por dupla confirmação. Mais linhas coletadas ou testes aprovados, isoladamente, não encerram essa pendência.

## 10. Histórico preservado

A [incorporação de revisões](documentary_reviews.md) foi implementada em 15/11. Em 16/11 foram executados [diagnóstico, piloto e obtenção dirigida](data_validation.md), seguidos da [recuperação do legado](legacy_evidence.md) e desta [avaliação independente](stage2_validation.md). As evidências anteriores permanecem em [aquisição](evidence/acquisition-completion.json), [ciclo dirigido](evidence/data-validation-20261116.json) e [legado](evidence/legacy-recovery-20261116.json). Este roteiro incorpora a posição mais recente sem sobrescrever aqueles snapshots.
