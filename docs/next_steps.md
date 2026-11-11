# Próximos passos — da exploração de preços às comparações validadas

**Atualização:** 11/11/2026, após a ampliação das unidades e a entrega das tabelas completas de preços. Este roteiro substitui o planejamento anterior à conclusão dessa entrega. O histórico está no [relatório de posição](report_11_nov.md), no [plano executado](acquisition_completion_plan.md) e no [resultado da aquisição](acquisition_completion.md).

## 1. Objetivo final e foco da próxima fase

O objetivo final é identificar **disparidades atípicas de preço unitário em compras de produtos efetivamente equivalentes**, comparando a UFC com outras universidades e, em conjunto separado, outras instituições federais. A entrega deverá permitir explorar os preços, entender cada sinal, consultar seus comparadores e acessar as evidências que justificam a comparação.

O recorte permanece **2023–2025, UASG 153045, órgão cadastral 26233**. A descoberta original usa publicação da compra e, em recursos diretos legados, ano do aviso. Não corresponde a todas as UASGs da UFC nem a um censo de todas as homologações desses anos. O ano analítico usa a data pertinente ao preço, separada da publicação e do pagamento.

**A próxima fase é concluir a comparabilidade — etapa 2B.** Sua entrega principal será um conjunto de comparações justificadas documentalmente, acompanhado de cobertura, pendências e avaliação da qualidade do pareamento. A elegibilidade básica e os grupos exploratórios já disponíveis são os insumos dessa fase.

Benchmark, sinais estatísticos e dashboard dependem dessa validação. A implementação imediata deve se concentrar na etapa 2B e no enriquecimento necessário aos grupos selecionados.

## 2. Ponto de partida confirmado

| Indicador | Situação atual |
|---|---:|
| Itens distintos preservados, de todas as categorias | 7.194 |
| Observações-alvo | 7.210 |
| Itens-alvo com elegibilidade básica | 3.233 |
| Observações-alvo elegíveis | 3.246 |
| Referências preservadas | 283.084 |
| Referências com elegibilidade básica | 277.969 |
| Observações totais nas tabelas para exploração | 290.294 |
| Grupos exploratórios de candidatos | 27.696 |
| Observações-alvo com candidatos universitários do mesmo tipo de preço | 349 |
| Observações-alvo com candidatos universitários do outro tipo de preço | 2.033 |
| Itens com preço positivo no período ainda barrados por unidade | 23 |
| Itens do snapshot com vínculo exato ao Portal | 814 |
| Pares do piloto: em revisão / rejeitados / aprovados | 132 / 343 / 0 |

As contagens de candidatos do mesmo e do outro tipo de preço podem se sobrepor. Referências elegíveis incluem registros da própria instituição-alvo; os grupos externos já os excluem. Linhas, itens, compras e instituições são denominadores diferentes.

Os 65 testes aprovados, Ruff, mypy e as verificações de integridade sustentam o funcionamento técnico. Ainda não há medida de acurácia documental do pareamento. Zero pares aprovados decorre também de a implementação atual não aprovar automaticamente comparações.

Fontes: [evidência da entrega](evidence/acquisition-completion.json) e [verificação do mart](evidence/analysis-completion-integrity.json).

## 3. Entradas e reprodução

| Camada | Diretório de partida |
|---|---|
| Aquisição principal | `data/ufc-2023-2025/processed/90370d170cad49e5830ff1867a45ab37/` |
| Análise | `data/analysis/15a331a4accc4334890c9f07ba477367/` |
| Complemento do Portal | `data/portal/7689fbeb52ca4fde90b8ba19fbbb28e3/` |

Preservar também os brutos, `state.sqlite`, relatórios e ZIPs de `data/portal/cache/`. Usar os manifestos para fixar a entrada de cada nova execução. Revisões, enriquecimentos e análises devem gerar novos diretórios e registrar hashes dos dados, código, documentos, parâmetros e regras. Os dados locais são ignorados pelo Git e precisam ser preservados junto aos manifestos.

Não repetir a coleta integral, usar `--refresh` ou regenerar a camada normalizada para começar esta fase. A verificação somente de leitura da análise existente está disponível:

```sh
uv run python scripts/verify_analysis.py \
  data/analysis/15a331a4accc4334890c9f07ba477367
```

Esse comando confere as entradas e saídas registradas sem regravar o snapshot. O verificador da coleta pode ser usado diante de suspeita de alteração, mas regenera o relatório de integridade; nesse caso, uma nova análise será necessária para registrar o novo hash desse relatório.

## 4. Tabelas disponíveis e seus limites

| Entrada existente | Uso na próxima fase |
|---|---|
| `price_observations.parquet` / `.csv` | Explorar todas as observações, preços originais e normalizados, datas, unidades e origem |
| `price_candidate_groups.parquet` / `.csv` | Localizar grupos com cobertura e inspecionar suas distribuições |
| `price_candidate_coverage.parquet` / `.csv` | Selecionar alvos, distinguindo candidatos do mesmo e de outro tipo de preço |
| `acquisition_gaps.parquet` / `.csv` | Priorizar lacunas de unidade e outros motivos de inelegibilidade |
| `comparison_pairs.parquet`, `review_sample.csv` | Retomar a triagem e a amostra do piloto de informática |
| `eligibility.parquet`, `reference_eligibility.parquet` | Recuperar motivos de inclusão/exclusão de todo o universo |
| `normalized_attributes.parquet`, `unit_conversions.parquet` | Inspecionar atributos e conversões já produzidos; suas referências continuam restritas ao piloto |
| `portal_records`, `portal_item_links`, `portal_target_coverage` | Localizar registros complementares, vínculos exatos e ausência nos arquivos disponíveis |

O [dicionário e exemplo de consulta](price_tables.md) explica granularidade, campos e agrupamentos. `price_candidate_groups` possui medianas e quartis **exploratórios**, com `benchmark_validated=false`. Esses valores não devem ser promovidos diretamente a preço de referência validado.

`comparison_pairs` ainda cobre apenas o piloto. Aumentar `--pilot-limit` altera o limite de CATMATs dentro da seleção atual de informática; não cria uma expansão geral de categorias nem garante representação de 2025.

## 5. Ordem de execução da próxima fase

| Prioridade | Trabalho | Entrega verificável |
|---|---|---|
| P0 | Fixar entradas e caracterizar cobertura | Manifesto e diagnóstico por ano, categoria, unidade, tipo de preço e instituição |
| P0 | Resolver a comparabilidade dos conceitos de preço | Política explícita e casos verificados por identidade oficial |
| P0 | Selecionar um piloto ampliado com os três anos | Lista de alvos e critérios reproduzíveis de seleção |
| P0 | Implementar registro e incorporação de revisões | Histórico de decisões com documentos, autoria e versão |
| P0 | Revisar equivalência e medir erros do pareamento | Pares decididos e relatório de qualidade com limites explícitos |
| P1 | Enriquecer lacunas relevantes ao piloto | Novos dados/documentos vinculados às observações afetadas |
| Após a condição de saída | Estimar referências e validar sinais | Tabelas de benchmarks e sinais rastreáveis |
| Após estabilizar resultados | Construir a apresentação | Dashboard e casos documentados |

### 5.1. Caracterizar cobertura e escolher o piloto

Produzir diagnóstico por ano, classe/CATMAT, unidade, apresentação, tipo de preço e escopo institucional. Contar observações, compras, instituições e fornecedores distintos. Mostrar casos sem preço, sem candidato e fora do piloto, preservando os denominadores.

Selecionar grupos com atributos verificáveis e documentos recuperáveis. Usar as 349 observações-alvo com candidatos universitários do mesmo tipo de preço como ponto de partida para uma parte do piloto, sem presumir equivalência.

O piloto ampliado deve contemplar:

- Os três anos, incluindo 2025, ausente do piloto atual de informática.
- Produtos com especificações verificáveis e apresentações recuperadas pelas novas regras de unidade.
- Casos potencialmente equivalentes e controles semelhantes, mas incompatíveis por configuração, embalagem, unidade ou condição de fornecimento.
- Rejeições atuais, para examinar possíveis falsos negativos, além de pares encaminhados à revisão.

Não selecionar somente diferenças grandes de preço nem somente pares fáceis. Registrar a composição alcançada e os estratos sem exemplos suficientes. A seleção dirigida serve para desenvolver regras; estimar erro populacional exige desenho amostral apropriado.

### 5.2. Validar a semântica dos preços, especialmente para 2025

**Todas as 1.748 observações-alvo elegíveis de 2025 são homologadas**, enquanto as referências atuais vêm da pesquisa de preços. Um cruzamento apenas entre tipos iguais não resolve a comparação de 2025 com essa entrada.

Para uma amostra identificada por ano e origem, conferir:

1. Identidade oficial da compra, item e fornecedor.
2. Evento ao qual o valor se refere: homologação, observação da pesquisa, contrato ou outro.
3. Unidade, conteúdo da embalagem, quantidade e valor correspondente.
4. Significado das datas disponíveis, incluindo data da compra e do resultado.
5. Situação ativa, cancelamentos e versões conflitantes.

Registrar a evidência de cada conferência. Igualdade numérica ajuda a localizar o registro, mas não demonstra sozinha equivalência do evento ou das condições.

Definir uma saída explícita para cada combinação de fontes:

- **Equivalência demonstrada:** permitir uso conjunto somente sob a regra documentada e seu alcance, preservando o tipo original.
- **Equivalência não demonstrada:** manter os conjuntos separados e buscar, de forma dirigida, resultados homologados das referências necessárias.
- **Evidência insuficiente:** conservar a pendência sem calcular benchmark ou sinal para o alvo afetado.

As 32 ocorrências do Portal com mesmo fornecedor e igualdade numérica podem ajudar nessa investigação, sem constituir validação pronta. Valores de contratos e execução financeira não devem preencher preço homologado por suposição.

### 5.3. Confirmar produto, unidade e condições

Para cada par selecionado, localizar termo de referência, edital, proposta vencedora e documentos de resultado/contratação pertinentes. Conferir atributos essenciais à categoria: configuração/modelo, composição, concentração, esterilidade, capacidade, garantia, acessórios, frete e entrega, quando aplicáveis.

A descrição do catálogo pode ser genérica. Mesmo CATMAT, texto igual ou campo de marca parecido não comprovam a especificação fornecida. Atributos ausentes continuam desconhecidos; a revisão não pode completar configurações sem evidência.

Manter as regras de unidades entregues: par permanece par, folha tem dimensão própria e conteúdo de embalagem exige informação explícita. A conversão para unidade-base não autoriza comparar apresentações ou escalas comerciais diferentes automaticamente.

Registrar por categoria quais atributos são obrigatórios, quais diferenças são impeditivas e quais exigem revisão contextual. Diferença de marca ou quantidade não é incompatibilidade universal; sua relevância depende do produto e das condições documentadas.

### 5.4. Implementar a incorporação versionada das revisões

O CSV de amostra atual é um ponto de partida, mas falta um fluxo que valide e incorpore as decisões. Implementar essa capacidade antes de expandir o número de pares.

O registro de revisão deve conter, no mínimo:

| Campo proposto | Finalidade |
|---|---|
| `review_id`, `pair_id` | Identidade da revisão e vínculo ao par |
| IDs das observações-alvo e de referência | Conferência de identidade além da versão do par |
| IDs dos snapshots e versão da regra | Fixar dados e decisão automática examinada |
| `review_decision`, `review_justification`, motivos controlados | Decisão `accepted`, `rejected` ou `needs_review`, com fundamento |
| `reviewer`, `reviewed_at`, `review_method` | Autoria, data e distinção entre revisão humana, assistida ou automatizada |
| Documentos, campos e trechos comprobatórios | Sustentar produto, unidade, condições e semântica do preço |
| Revisão anterior substituída, quando houver | Preservar o histórico sem apagar decisões |

Manter decisão automática e revisada em campos separados. Validar pares inexistentes, duplicidades de decisão, documentos ausentes, contradições e revisão associada ao snapshot errado. Como a identidade do par depende da versão da regra, uma revisão antiga não pode ser reaplicada silenciosamente a pares de outra versão.

Pares aceitos precisam de evidência suficiente de produto, unidade/apresentação e conceito de preço. Informação essencial não demonstrada mantém `needs_review`. Decisões assistidas ou automatizadas não devem ser registradas como revisão humana efetivamente realizada.

### 5.5. Confirmar instituições e dependência entre registros

Validar códigos e nomes institucionais no domínio adequado. Excluir todas as observações da UFC da referência externa, inclusive em outra UASG. Manter outras universidades, demais instituições federais e hospitais/EBSERH como conjuntos distintos.

Revisar duplicação entre fontes e ocorrências da mesma compra/item/fornecedor. Uma linha do Portal repetida em meses ou contratos não vira uma compra independente. Contar fornecedores e compras distintos e examinar concentração antes de definir a amostra estatística.

Qualquer ampliação de referências universitárias para outras instituições precisa aparecer no método e no resultado. Quando faltar evidência no conjunto universitário, registrar insuficiência nesse conjunto.

### 5.6. Avaliar qualidade antes da expansão

Separar os casos usados para ajustar regras dos usados para avaliá-las, evitando que linhas da mesma compra contaminem os dois conjuntos. A revisão deve incluir aceitações, rejeições e pendências, com estratificação por ano, categoria e apresentação.

Medir falsa aceitação, falsa rejeição, proporção inconclusiva e cobertura nos casos efetivamente revisados. Documentar denominadores, desenho da amostra e incerteza; não extrapolar taxas de amostra dirigida para toda a base. Quando não houver classe ou quantidade suficiente de casos para uma métrica, registrá-la como indisponível.

Definir e versionar limites mínimos de qualidade e a política para resolver divergências de revisão. Esses limites ainda não estão estabelecidos. A quantidade de pares aceitos ou o sucesso dos testes de código não substituem a validação do pareamento.

## 6. Enriquecimento dirigido e pendências de aquisição

Essas atividades podem acompanhar o piloto conforme a necessidade de cada grupo. A cobertura parcial de uma fonte deve continuar visível sem impedir trabalho sobre casos suficientemente documentados.

| Pendência | Próxima ação | Registro esperado |
|---|---|---|
| 23 itens com preço positivo barrados por unidade | Conferir composição/capacidade e avaliar novas regras com evidência | Unidade original, conteúdo demonstrado, regra e motivo dos casos não resolvidos |
| 5.114 referências com unidade desconhecida | Priorizar as que possam ampliar a cobertura dos grupos selecionados | Ganho de cobertura por grupo, sem refazer a extração nacional |
| 19 arquivos anunciados do Portal sem download concluído | Retomar com acesso disponível ou importar ZIP oficial obtido manualmente | Mês, origem, hash e estado; respeitar a verificação humana da fonte |
| 20 meses de licitações não anunciados no catálogo do Portal | Investigar outra via oficial se necessária aos casos selecionados | Distinguir indisponibilidade do arquivo de ausência de compra |
| Semântica de preço ou especificação insuficiente | Recuperar documentos/resultados por identificadores oficiais | Vínculo exato, evidência e efeito na decisão do par |
| Complemento PNCP suspenso após HTTP 429 | Retomar consultas pontuais quando necessárias à comprovação | Controle de taxa, resposta e vínculo oficial preservados |

O Portal já tem coleta por downloads públicos sem chave. A API autenticada e a execução financeira continuam separadas. Empenho, liquidação e pagamento exigem estágio e vínculo comprovados; não são pré-requisitos para começar a comparação de preços homologados.

As instruções de retomada e importação de arquivos estão no [relatório de aquisição](acquisition_completion.md). Todo enriquecimento deve gerar entrada identificável, sem sobrescrever o snapshot de partida nem apagar o histórico de falhas.

## 7. Entregáveis para concluir a etapa 2B

Os nomes abaixo são **propostas de novos artefatos**. Não representam tabelas ou comandos já implementados.

| Artefato proposto | Conteúdo mínimo |
|---|---|
| `comparability_manifest.json` | Entradas, código, parâmetros, regras, documentos e hashes |
| `pilot_selection.parquet` / `.csv` | Alvos selecionados, ano, categoria e justificativa de inclusão |
| `price_semantics_policy.md` | Relação entre fontes, conceitos de preço e alcance da evidência |
| `price_semantics_checks.parquet` | Conferências de identidade, evento, data, unidade e valor |
| `document_evidence.parquet` | Documentos e trechos vinculados a observações, atributos e revisões |
| `review_decisions.parquet` / `.csv` | Histórico versionado das decisões de revisão |
| `reviewed_comparison_pairs.parquet` | Decisões automáticas e revisadas, evidências e resultado final por par |
| `comparability_coverage.parquet` / `.csv` | Todo o universo-alvo com aceitação, rejeição, pendência ou estado fora do piloto |
| `matching_quality.md` e política de qualidade | Cobertura, casos avaliados, erros medidos, limites definidos e condição de saída |

**Condição de saída da etapa 2B:** cada par aceito tem justificativa rastreável de equivalência e semântica de preço; os demais conservam motivo e estado; os três anos têm sua situação explicitada; instituições e duplicações foram verificadas; a avaliação do piloto e a política de qualidade estão registradas. Estratos sem evidência suficiente permanecem pendentes, sem aprovação generalizada por extrapolação.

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

## 9. Primeiro ciclo de desenvolvimento recomendado

1. Verificar a análise de partida com o comando existente e registrar o manifesto da nova fase.
2. Produzir o diagnóstico de cobertura e selecionar um piloto documentado com situação explícita dos três anos.
3. Estabelecer e verificar a política de semântica dos preços, incluindo a estratégia de comparação para 2025.
4. Implementar registro e incorporação das revisões, preservando decisões automáticas e histórico.
5. Conferir documentos dos pares e enriquecer apenas as lacunas que impedem sua decisão.
6. Publicar pares revisados, cobertura, avaliação de erros e política de qualidade; conferir a condição de saída da etapa 2B.
7. Avançar para benchmark e sinais somente nos subconjuntos que satisfizerem essa condição.

**Primeira entrega esperada:** comparações defensáveis e rastreáveis, com cobertura e qualidade medidas. As tabelas exploratórias já entregues continuam disponíveis durante esse trabalho.
