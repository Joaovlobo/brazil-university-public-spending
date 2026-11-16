# Próximos passos — da exploração de preços às comparações validadas

**Atualização:** 16/11/2026, após a execução do diagnóstico integral, do piloto ampliado dos três anos e dos fluxos de obtenção dirigida e validação. Os procedimentos estão em [obtenção e validação dos dados](data_validation.md), na [política de semântica](price_semantics_policy.md) e no [fluxo de revisões documentais](documentary_reviews.md). O histórico da aquisição está no [relatório de posição](report_11_nov.md), no [plano executado](acquisition_completion_plan.md) e no [resultado da aquisição](acquisition_completion.md).

## 1. Objetivo final e foco da próxima fase

O objetivo final é identificar **disparidades atípicas de preço unitário em compras de produtos efetivamente equivalentes**, comparando a UFC com outras universidades e, em conjunto separado, outras instituições federais. A entrega deverá permitir explorar os preços, entender cada sinal, consultar seus comparadores e acessar as evidências que justificam a comparação.

O recorte permanece **2023–2025, UASG 153045, órgão cadastral 26233**. A descoberta original usa publicação da compra e, em recursos diretos legados, ano do aviso. Não corresponde a todas as UASGs da UFC nem a um censo de todas as homologações desses anos. O ano analítico usa a data pertinente ao preço, separada da publicação e do pagamento.

**O trabalho em curso é concluir a obtenção e validação dos dados da etapa 2B antes de iniciar as análises estatísticas.** Já existem diagnóstico integral, piloto ampliado, obtenção dirigida de resultados e documentos oficiais e incorporação versionada de revisões com cobertura por alvo. Duas rejeições de controles foram conferidas nas fontes estruturadas e registradas como revisões automatizadas. Nenhum par foi aceito e ainda falta avaliação documental independente.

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
| Observações-alvo selecionadas no piloto ampliado | 354 |
| Alvos do piloto por ano: 2023 / 2024 / 2025 | 110 / 117 / 127 |
| Pares do piloto ampliado: em revisão / rejeitados / aprovados pela triagem | 631 / 109 / 0 |
| Revisões incorporadas / pares efetivamente revisados | 2 / 2 |
| Referências do piloto: conferência estruturada concluída / pendente | 535 / 205 |
| Anexos preservados / contratações com controle oficial consultadas | 652 / 563 |
| Observações do piloto vinculadas a contratações com anexos / sem controle inequívoco | 832 / 262 |

As contagens de candidatos do mesmo e do outro tipo de preço podem se sobrepor. Referências elegíveis incluem registros da própria instituição-alvo; os grupos externos já os excluem. Linhas, itens, compras e instituições são denominadores diferentes.

Os estados dos 740 pares acima são os da triagem automática. As duas revisões automatizadas rejeitam controles com unidades incompatíveis e não alteram esses totais. O piloto anterior de informática (475 pares) continua preservado em sua análise de origem.

Na validação desta fase, a nova análise preservou 290.294 IDs únicos, com 16 entradas e 23 saídas verificadas. A suíte passou a 97 testes aprovados e um teste live ignorado, com Ruff e mypy aprovados. Essas verificações sustentam o funcionamento técnico. As duas revisões automatizadas não medem acurácia independente nem autorizam extrapolar aprovação para outros pares.

Fontes: [evidência consolidada desta fase](evidence/data-validation-20261116.json), [registro da validação](data_validation.md), [evidência da aquisição](evidence/acquisition-completion.json) e [verificação do mart anterior](evidence/analysis-completion-integrity.json).

## 3. Entradas e reprodução

| Camada | Diretório de partida |
|---|---|
| Aquisição principal | `data/ufc-2023-2025/processed/90370d170cad49e5830ff1867a45ab37/` |
| Análise com diagnóstico e piloto ampliado | `data/analysis/9ebe8c97ed2a43029f05a6296c313b13/` |
| Análise anterior, preservada | `data/analysis/15a331a4accc4334890c9f07ba477367/` |
| Complemento do Portal | `data/portal/7689fbeb52ca4fde90b8ba19fbbb28e3/` |
| Histórico das duas revisões de controles | `data/reviews/structured-unit-controls-20261116.json` |
| Revisões e cobertura atuais | `data/comparability/fc5258671742407f8e5768df9ef10930/` |
| Resultados oficiais e cadastros dos comparadores | `data/enrichment/0a1c9550d1b7451a968f95d21f628e38/` |
| Anexos oficiais e fila de cobertura documental | `data/documents/22181a9883134615828d6c680355315d/` |
| Conferência de integridade dos anexos e índice dos pacotes | `data/document-validation/a73f9de815ed407fa88f0ae90597504c/` |

Preservar também os brutos, `state.sqlite`, relatórios e ZIPs de `data/portal/cache/`. Usar os manifestos para fixar a entrada de cada nova execução. Revisões, enriquecimentos e análises devem gerar novos diretórios e registrar hashes dos dados, código, documentos, parâmetros e regras. Os dados locais são ignorados pelo Git e precisam ser preservados junto aos manifestos.

Não repetir a coleta integral, usar `--refresh` ou regenerar a camada normalizada para começar esta fase. A verificação somente de leitura da análise existente está disponível:

```sh
uv run python scripts/verify_analysis.py \
  data/analysis/9ebe8c97ed2a43029f05a6296c313b13
```

Esse comando confere as entradas e saídas registradas sem regravar o snapshot. O verificador da coleta pode ser usado diante de suspeita de alteração, mas regenera o relatório de integridade; nesse caso, uma nova análise será necessária para registrar o novo hash desse relatório.

O primeiro snapshot técnico de revisões, `bc642d5880094627a08a47135d1c93e4`, continua preservado com histórico vazio. A execução atual incorpora duas rejeições com método `automated`, evidência e autoria explícitas, e gera cobertura de todas as 7.210 observações-alvo. Seu manifesto mantém `stage_2_exit_gate=pending_quality_evaluation_and_documentary_coverage`: a conclusão da execução não é a conclusão da etapa 2B. Para acrescentar decisões, usar o histórico completo e o formato descritos na seção 5.4 e na [documentação do fluxo](documentary_reviews.md).

## 4. Tabelas disponíveis e seus limites

| Entrada existente | Uso na próxima fase |
|---|---|
| `price_observations.parquet` / `.csv` | Explorar todas as observações, preços originais e normalizados, datas, unidades e origem |
| `price_candidate_groups.parquet` / `.csv` | Localizar grupos com cobertura e inspecionar suas distribuições |
| `price_candidate_coverage.parquet` / `.csv` | Selecionar alvos, distinguindo candidatos do mesmo e de outro tipo de preço |
| `acquisition_gaps.parquet` / `.csv` | Priorizar lacunas de unidade e outros motivos de inelegibilidade |
| `comparison_pairs.parquet`, `review_sample.csv` | Retomar a triagem e a amostra do piloto selecionado |
| `review_decisions.parquet` / `.csv`, `reviewed_comparison_pairs.parquet` | Consultar o histórico, as evidências e as decisões automáticas, revisadas e finais; há duas rejeições automatizadas e nenhuma aceitação |
| `comparability_manifest.json` | Rastrear análise de origem, histórico JSON, documentos, código, saídas e pendência da condição de saída da etapa 2B |
| `coverage_diagnostic.*`, `pilot_selection.parquet` / `.csv` | Consultar os denominadores completos e a seleção reproduzível dos três anos, com partições por compra |
| `price_semantics_checks.parquet` / `.csv`, `enrichment_queue.parquet` / `.csv` | Consultar resultados oficiais recuperados, cadastro institucional, conflitos e pendências por referência |
| `document_inventory.parquet` / `.csv`, `document_acquisition_queue.parquet` / `.csv` | Localizar anexos preservados por controle PNCP e distinguir arquivos obtidos, falhas e ausência de controle oficial inequívoco |
| `document_content_checks.parquet` / `.csv` | Consultar CRC dos ZIPs, nomes dos arquivos internos e verificação parcial dos PDFs; formatos não verificados continuam explícitos |
| `comparability_coverage.parquet` / `.csv`, `matching_quality.json` | Consultar cobertura documental por observação e avaliação de qualidade ainda pendente |
| `eligibility.parquet`, `reference_eligibility.parquet` | Recuperar motivos de inclusão/exclusão de todo o universo |
| `normalized_attributes.parquet`, `unit_conversions.parquet` | Inspecionar atributos e conversões já produzidos; suas referências continuam restritas ao piloto |
| `portal_records`, `portal_item_links`, `portal_target_coverage` | Localizar registros complementares, vínculos exatos e ausência nos arquivos disponíveis |

O [dicionário e exemplo de consulta](price_tables.md) explica granularidade, campos e agrupamentos. `price_candidate_groups` possui medianas e quartis **exploratórios**, com `benchmark_validated=false`. Esses valores não devem ser promovidos diretamente a preço de referência validado.

`comparison_pairs` ainda cobre apenas o piloto. A nova estratégia `--pilot-strategy stratified` seleciona por ano/classe/tipo de preço e inclui 2025; `--pilot-per-stratum` e `--references-per-target` controlam seus limites. `--pilot-limit` continua restrito à estratégia anterior de informática. O piloto ampliado não representa todo o universo nem garante cobertura de todas as apresentações de cada categoria.

## 5. Ordem de execução da próxima fase

| Prioridade | Trabalho | Situação e entrega verificável |
|---|---|---|
| Implementado e executado | Fixar entradas e caracterizar cobertura | Diagnóstico integral, manifestos e verificação dos denominadores; 4.756 estratos de cobertura |
| P0 | Resolver a comparabilidade dos conceitos de preço | Política conservadora documentada e conferências oficiais implementadas; falta decisão documental sobre a relação entre eventos |
| Implementado e executado | Selecionar um piloto ampliado com os três anos | 354 alvos, 740 pares e partições por compra; avaliar suficiência da composição por categoria/apresentação |
| Implementado e executado | Registrar e incorporar revisões | Comando offline `review`, histórico versionado, validação de identidades/snapshots e evidências com hash; duas rejeições documentadas incorporadas |
| P0 | Realizar revisões documentais e medir erros do pareamento | Duas rejeições automatizadas e cobertura revisada entregues; faltam aceitações fundamentadas, avaliação independente e limites de qualidade |
| P0 | Resolver pendências dirigidas de resultados e documentos | Coletores e filas implementados e executados; completar evidência ausente e decidir conflitos, sem repetir a coleta nacional |
| Após a condição de saída | Estimar referências e validar sinais | Tabelas de benchmarks e sinais rastreáveis |
| Após estabilizar resultados | Construir a apresentação | Dashboard e casos documentados |

### 5.1. Caracterizar cobertura e escolher o piloto

O diagnóstico integral foi produzido em `coverage_diagnostic.*`, com observações e itens, compras, instituições e fornecedores distintos. O piloto ampliado está registrado em `pilot_selection`, incluindo os três anos, candidatos de conceitos distintos e controles de unidade/apresentação. A seleção é dirigida e não usa diferenças de preço; o método completo está em [obtenção e validação](data_validation.md).

O próximo trabalho é avaliar a composição alcançada e ajustar os grupos com atributos verificáveis e documentos recuperáveis. As 349 observações-alvo com candidatos universitários do mesmo tipo de preço continuam sendo um conjunto útil para priorização, sem presumir equivalência.

Ao avaliar ou ampliar a seleção, conferir:

- Os três anos, já presentes no piloto ampliado, com situação explícita dos estratos sem evidência.
- Produtos com especificações verificáveis e apresentações recuperadas pelas novas regras de unidade.
- Casos potencialmente equivalentes e controles semelhantes, mas incompatíveis por configuração, embalagem, unidade ou condição de fornecimento.
- Rejeições atuais, para examinar possíveis falsos negativos, além de pares encaminhados à revisão.

Não selecionar somente diferenças grandes de preço nem somente pares fáceis. Registrar a composição alcançada e os estratos sem exemplos suficientes. A seleção dirigida serve para desenvolver regras; estimar erro populacional exige desenho amostral apropriado.

### 5.2. Validar a semântica dos preços, especialmente para 2025

**Todas as 1.748 observações-alvo elegíveis de 2025 são homologadas**, enquanto as referências atuais vêm da pesquisa de preços. Um cruzamento apenas entre tipos iguais não resolve a comparação de 2025 com essa entrada.

A [política conservadora de semântica](price_semantics_policy.md) já está documentada. O comando `enrich-pilot` recupera itens, resultados homologados e cadastros das referências selecionadas, confere identidades e preserva conflitos. `price_semantics_checks` mantém a decisão semântica pendente mesmo quando o resultado oficial é recuperado. Esse resultado não substitui automaticamente a observação da pesquisa; a relação entre eventos precisa ser demonstrada ou uma nova observação homologada deverá ser incorporada em análise futura.

As 740 referências do piloto foram processadas sem falhas de consulta na retomada final: 535 passaram pelas conferências estruturadas e 205 permanecem em revisão. Os motivos, que se sobrepõem, incluem 192 itens ausentes/ambíguos na rota consultada, 188 resultados ausentes/ambíguos, 11 datas fora do estrato, três resultados cancelados/inativos e uma divergência cadastral. Há 552 resultados oficiais identificados; em oito, o preço numérico difere do valor da pesquisa. Não generalizar equivalência a partir dos demais valores coincidentes.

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

### 5.4. Usar a incorporação versionada das revisões

O fluxo foi implementado e validado tecnicamente em 15/11/2026. O comando offline `review` recebe uma análise completa e um arquivo JSON com o histórico completo das revisões, valida as entradas e gera um novo diretório `data/comparability/<ID>/`. O CSV de amostra continua servindo à triagem; a incorporação usa o formato JSON descrito na [documentação das revisões](documentary_reviews.md).

```sh
uv run public-spending review \
  --analysis-directory data/analysis/9ebe8c97ed2a43029f05a6296c313b13 \
  --reviews caminho/reviews.json
```

O caminho de revisões deve apontar para um arquivo real, preenchido após a conferência documental. O comando não amplia o piloto nem recupera documentos pela rede.

O registro implementado contém:

| Campo | Finalidade |
|---|---|
| `review_id`, `pair_id` | Identidade da revisão e vínculo ao par |
| `target_observation_id`, `reference_observation_id` | Conferência de identidade além da versão do par |
| `analysis_run_id`, `extraction_run_id`, `rule_version` | Fixar dados e decisão automática examinada |
| `review_decision`, `review_justification`, `reason_codes` | Decisão `accepted`, `rejected` ou `needs_review`, com fundamento e motivos controlados |
| `reviewer`, `reviewed_at`, `review_method` | Autoria, data e distinção entre revisão humana, assistida ou automatizada |
| `evidence` | Arquivos com hash, origem, localização, trecho, dimensão e observação vinculada |
| `supersedes_review_id` | Preservar o histórico sem apagar decisões |

Decisões automáticas e revisadas ficam em campos separados (`automatic_decision`, `review_decision`, `final_decision`), preservando também `decision` e `reasons`. O fluxo recusa pares inexistentes, IDs repetidos, substituições inválidas, datas sem fuso ou anteriores à revisão substituída, documentos ausentes ou com hash divergente, contradições entre decisão e motivos e vínculos ao snapshot ou à versão errados. Uma revisão antiga não é reaplicada silenciosamente a pares de outra versão.

Cada execução exige o histórico completo em ordem de substituição; não importa automaticamente decisões de execuções anteriores. Preservar esse JSON e os documentos referenciados ao acrescentar revisões. A substituição deve apontar para a última revisão daquele par.

Aceitação exige evidência das cinco dimensões — produto, unidade, condições, semântica de preço e identidade — para ambas as observações, além do motivo `equivalence_demonstrated`. Rejeição exige ao menos uma evidência; pendência pode ser registrada sem documento. Referências classificadas como UFC ou instituição desconhecida não podem ser aceitas.

O programa valida a estrutura e os vínculos das evidências. Sua veracidade e suficiência dependem da revisão documental, assim como a confirmação institucional e de duplicações. Informação essencial não demonstrada mantém `needs_review`. Decisões assistidas ou automatizadas não devem ser registradas como revisão exclusivamente humana.

O fluxo agora também gera `comparability_coverage.parquet` / `.csv` para todas as observações-alvo e `matching_quality.json`. Rejeições automáticas sem revisão permanecem pendentes de revisão documental. Há 337 alvos selecionados com pares ainda pendentes e 17 selecionados sem par na partição; os 2.892 elegíveis fora do piloto e 3.964 inelegíveis continuam visíveis.

**Próximo trabalho:** ampliar a revisão para casos potencialmente equivalentes e controles adicionais, preservando documentos e autoria, e realizar avaliação independente. As duas rejeições registradas usam método `automated`, não representam revisão humana e não medem erro do pareamento. A política de qualidade continua pendente.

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
| 205 referências pendentes após a conferência oficial | Resolver ausências/ambiguidades, datas, situação e divergência cadastral; usar outra rota oficial quando necessário | Motivos sobrepostos por referência; ausência na rota não demonstra inexistência do resultado |
| 262 observações do piloto sem controle PNCP inequívoco: 74 alvos e 188 referências | Buscar documentos/resultados no legado e em outras vias oficiais pelos identificadores preservados | Vínculo exato; não fabricar controle PNCP nem interpretar ausência de vínculo como ausência de documento |
| Dois anexos em formatos não cobertos pela conferência ZIP/PDF | Conferir integridade e conteúdo do arquivo 7z e do RAR preservados | Resultado da conferência específica, ferramenta usada e hash do arquivo |
| Semântica de preço ou especificação insuficiente | Conferir documentos e resultados já preservados e recuperar evidência complementar | Vínculo exato, evidência e efeito na decisão do par |
| Anexos PNCP do piloto: recuperação concluída para os controles identificados | Reutilizar os 652 anexos; obter documentos adicionais conforme lacunas da revisão e dos 262 casos sem controle | Arquivo, origem, hash e vínculo às observações; consulta concluída não certifica equivalência |

O Portal já tem coleta por downloads públicos sem chave. A API autenticada e a execução financeira continuam separadas. Empenho, liquidação e pagamento exigem estágio e vínculo comprovados; não são pré-requisitos para começar a comparação de preços homologados.

As instruções de retomada e importação de arquivos estão no [relatório de aquisição](acquisition_completion.md). Todo enriquecimento deve gerar entrada identificável, sem sobrescrever o snapshot de partida nem apagar o histórico de falhas.

## 7. Entregáveis para concluir a etapa 2B

Os fluxos `analyze`, `enrich-pilot`, coleta documental e `review` já geram parte dos artefatos. Existem duas rejeições documentadas de controles, com método automatizado; as demais decisões e a avaliação independente permanecem pendentes.

| Artefato | Situação e conteúdo |
|---|---|
| `comparability_manifest.json` | Implementado: análise de origem, versão da política de revisão, histórico JSON, documentos, código e hashes das saídas; condição de saída ainda pendente |
| `pilot_selection.parquet` / `.csv` | Entregue: 354 alvos, ano/classe/tipo de preço, justificativa, partição por compra e referências planejadas |
| `price_semantics_policy.md` | Entregue como política conservadora; falta demonstrar documentalmente a relação entre eventos nos pares |
| `price_semantics_checks.parquet` / `.csv` | Implementado e executado: identidades, resultado, item, cadastro, data, unidade, valor e conflitos; não aprova equivalência |
| `document_inventory.parquet` / `.csv` | Entregue: 652 anexos de 563 contratações, com origem, hash e metadados; vínculo por controle oficial, sem certificar menção ao item no conteúdo |
| `document_content_checks.parquet` / `.csv` | Entregue: 449 ZIPs com CRC válido, 201 PDFs com marcadores presentes e dois arquivos RAR/7z com conferência específica pendente; não certifica equivalência |
| `document_evidence.parquet` | Proposto como tabela dedicada de trechos; as evidências das duas revisões já ficam no histórico e seus hashes no manifesto |
| `review_decisions.parquet` / `.csv` | Entregue: duas rejeições de controles com método automatizado, identidade e evidências originais |
| `reviewed_comparison_pairs.parquet` | Entregue: 740 pares com decisões automáticas, vínculo à revisão ativa e resultado final; nenhuma aceitação |
| `comparability_coverage.parquet` / `.csv` | Entregue: todas as 7.210 observações-alvo, incluindo pendência, inelegibilidade, ausência de par e estado fora do piloto |
| `matching_quality.json`, `matching_quality.md` e política de qualidade | Relatórios técnicos entregues; avaliação independente, erros medidos e limites de qualidade ainda pendentes |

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

## 9. Próximo ciclo de trabalho

1. Retomar a análise ampliada e os snapshots de enriquecimento, documentos e revisões; conferir seus hashes com os verificadores somente de leitura, preservando os snapshots anteriores.
2. Avaliar a composição dos 354 alvos e 740 pares, incluindo os 17 alvos sem par na partição e apresentações ainda sem exemplos suficientes. Expandir de forma justificada quando necessário.
3. Resolver conflitos e ausências da obtenção dirigida, reutilizando o cache. Conferir a integridade dos anexos e localizar os documentos dentro dos ZIPs pelo índice gerado. Distinguir dados ausentes, rota sem resultado, falha de acesso e documento não localizado.
4. Conferir produto, unidade, condições, identidade institucional e semântica nos documentos de ambos os lados. Incorporar decisões com autoria e método explícitos, preservando o histórico completo. Para novos pares ou referências homologadas próprias, gerar nova análise e manter a vinculação correta das revisões.
5. Definir a política de qualidade, revisar os casos reservados para avaliação independente e resolver divergências. As duas rejeições automatizadas não substituem esse trabalho.
6. Publicar pares revisados, cobertura, avaliação de erros e política de qualidade; conferir a condição de saída da etapa 2B.
7. Avançar para benchmark e sinais somente nos subconjuntos que satisfizerem essa condição.

**Próxima entrega esperada:** comparações documentalmente revisadas e rastreáveis, com cobertura e qualidade medidas. As tabelas exploratórias e a infraestrutura de incorporação já entregues continuam disponíveis durante esse trabalho.

## 10. Incremento de implementação — 15/11/2026

O [fluxo de incorporação de revisões](documentary_reviews.md) entregou a infraestrutura descrita na seção 5.4: comando offline `review`, histórico explícito de substituições, validação de identidades/snapshots, documentos com hash e decisões revisadas separadas da triagem automática. A análise de partida foi verificada sem alteração. A execução técnica com histórico vazio não representa revisão documental nem aprovação dos pares. Esse avanço está incorporado às prioridades, aos artefatos e ao próximo ciclo deste roteiro.

Na entrega de 15/11, ainda faltavam diagnóstico e seleção ampliada, política de semântica comprovada, revisão documental efetiva, cobertura revisada e avaliação/política de qualidade. O diagnóstico, a seleção ampliada e a cobertura revisada foram entregues em 16/11; as pendências atuais estão nas seções 5 a 7. A etapa 2B permanece aberta; benchmarks e sinais continuam dependentes de sua condição de saída.

## 11. Entrega de obtenção e validação — 16/11/2026

O incremento foi implementado e executado sobre os snapshots preservados: diagnóstico integral, piloto dos três anos, recuperação de itens/resultados/cadastros oficiais, anexos por controle PNCP, conferência dos arquivos e cobertura documental versionada. A [evidência consolidada](evidence/data-validation-20261116.json) registra as execuções, os verificadores e seus denominadores.

As consultas das 740 referências e das 563 contratações com controle identificado terminaram sem falhas na retomada final. Foram preservados 652 anexos, com 449 ZIPs conferidos por CRC, 201 PDFs com verificação parcial de marcadores e dois arquivos RAR/7z pendentes de conferência específica. As falhas transitórias anteriores permanecem nos manifestos históricos.

**A etapa 2B ainda não está concluída.** Restam resolver as 205 referências com pendências estruturadas, obter evidência para as 262 observações sem controle inequívoco, revisar equivalência nos casos selecionados e realizar avaliação independente com política de qualidade definida. As duas rejeições automatizadas não constituem essa avaliação. A próxima entrega deve fechar essas condições nos subconjuntos documentados, mantendo os demais casos explicitamente insuficientes, antes de iniciar benchmarks ou sinais estatísticos.
