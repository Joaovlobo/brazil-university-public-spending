# Relatório de posição do projeto — 11 de novembro

> **Prosseguimento executado após este relatório:** consulte [aquisição e novas tabelas](acquisition_completion.md) para a ampliação de unidades, cobertura atualizada e integração complementar do Portal. Os números abaixo preservam a posição anterior, identificada pelos IDs e regras informados neste documento.

**Recorte analisado:** aquisições de 2023 a 2025, UASG 153045 da Universidade Federal do Ceará, órgão cadastral 26233.

**Base deste relatório:** extração `90370d170cad49e5830ff1867a45ab37` e análise `d82a373884804e19820b0249d43f048d`, concluída em **11/11/2026, às 02:37:10 UTC**, com regras `comparability-0.1.0`. As contagens anuais abaixo foram conferidas diretamente nos Parquets dessa execução. Os hashes dos 16 arquivos de entrada e dos nove derivados registrados no manifesto foram conferidos novamente para elaborar este documento, sem repetir a coleta.

## 1. Onde estamos em relação ao objetivo final

O objetivo final é identificar **diferenças atípicas de preço unitário entre produtos efetivamente comparáveis**, confrontando compras da UFC com outras universidades e instituições federais. O resultado esperado é uma seleção explicável de casos para investigação documental, acompanhada de referências de preço, dispersão, cobertura, limitações e evidências.

**Hoje temos uma aquisição auditada e uma primeira camada analítica reproduzível. Ainda não temos comparadores documentalmente aprovados nem um método estatístico validado de detecção de anomalias.** A principal pendência passou da obtenção de dados para a comprovação da comparabilidade e a definição do método.

| Etapa | Situação atual | O que falta para avançar |
|---|---|---|
| Aquisição e integridade | Concluídas no recorte definido | Preservar o snapshot; enriquecer apenas lacunas identificadas |
| 2A — universo e preparação | Implementação inicial executada | Ampliar suporte a unidades, categorias e atributos conforme evidências |
| 2B — comparabilidade | Triagem de um piloto executada | Revisar documentos, registrar decisões e medir a qualidade do pareamento |
| 3 — referência estatística | Pendente | Definir amostra independente suficiente e estimar referências sobre pares aprovados |
| 4 — anomalias de preço | Pendente | Escolher critérios, validar sinais e testar sensibilidade |
| 5 — investigação dos sinais | Pendente | Conferir explicações e evidências dos casos que forem priorizados |
| 6 — dashboard | Pendente | Apresentar resultados estabilizados, inclusive casos não avaliáveis |

A revisão documental necessária agora é a validação da equivalência dos produtos. Ela antecede a investigação dos futuros sinais de anomalia. Não há base para atribuir uma porcentagem única de conclusão ao projeto: a coleta terminou, mas ainda falta validar sua transformação em evidência comparativa.

## 2. O que já foi entregue e qual a qualidade da aquisição

A coleta reúne **618 compras distintas, 7.194 itens distintos e 283.084 observações de referência**, após deduplicação. Foram auditadas 4.174 respostas brutas por SHA-256 e 3.997 consultas concluídas, sem divergências nos filtros de identidade, CATMAT, esfera ou data verificados. Os arquivos brutos, as tabelas normalizadas e os metadados de origem foram preservados. [Resultado da extração](extraction_2023_2025.md), [evidência de integridade](evidence/integrity-2023-2025.json).

O comando offline `analyze` acrescentou manifesto próprio, elegibilidade de todo o universo-alvo, elegibilidade das referências, atributos com evidências, conversões de unidades, pares do piloto, cobertura por item e amostra para revisão. Seus arquivos ficam separados da aquisição. A validação técnica registrada nessa entrega foi de **47 testes aprovados, um teste de rede opt-in desabilitado, Ruff e mypy aprovados**. Esses testes verificam regras e funcionamento; não medem a acurácia do pareamento em compras reais. [Resultado da preparação](matching_2023_2025.md).

Essa rastreabilidade sustenta auditoria e reprodução da análise. Entretanto, hashes corretos e consultas completas não garantem que todos os campos da fonte estejam completos, que os produtos sejam equivalentes ou que o recorte represente todas as compras da UFC.

### Limites de cobertura que continuam valendo

- A descoberta usa publicação da compra e, em recursos diretos legados, ano do aviso. Não abrange automaticamente homologações de processos publicados antes de 2023.
- O alvo é a UASG 153045. Não foi realizado um censo de todas as UASGs da UFC.
- Publicação, resultado da compra e pagamento são datas e eventos diferentes. Há resultados em 2026 associados a compras descobertas no recorte; eles foram preservados e excluídos da elegibilidade temporal inicial.
- A paginação foi concluída conforme os totais informados pela API. A fonte não oferece um snapshot transacional que elimine a possibilidade de alterações durante a coleta.
- Há 77 registros do recurso de compras diretas sem data de publicação. No universo deduplicado de itens, 40 não têm ano de publicação conhecido. São unidades de contagem diferentes.

Portanto, a qualidade de integridade é bem sustentada dentro do escopo auditado; a completude institucional e temporal mais ampla permanece limitada pelo desenho da coleta.

## 3. Quanto da base já pode entrar na preparação de comparações

| Indicador | Quantidade | Interpretação |
|---|---:|---|
| Itens de todas as categorias | 7.194 | Universo preservado, incluindo serviços e situações sem aquisição |
| Itens de material com CATMAT | 6.161 | Universo inicial com identidade de catálogo disponível |
| Itens com preço positivo observado em 2023–2025 | 3.256 | 52,8% dos materiais com CATMAT; preço disponível ainda não significa equivalência |
| Itens com pelo menos uma observação elegível | 2.953 | 47,9% dos materiais com CATMAT; atendem às regras básicas atuais |
| Observações-alvo elegíveis | 2.966 | Podem existir várias observações para um mesmo item |
| Itens com candidatos universitários na preparação anterior | 2.548 | Mesmo CATMAT e ano, antes da validação de produto/unidade/condições |
| Pares com comparabilidade aprovada | 0 | A revisão documental e a política de aprovação ainda não foram implementadas/concluídas |

As 7.210 observações-alvo da análise correspondem às 6.177 linhas da tabela preparada com CATMAT mais 1.033 itens que não estavam nesse universo. Esses itens adicionais foram preservados com preço analítico indisponível; seus eventuais resultados permanecem nas tabelas de aquisição. Não se deve confundir 7.210 observações com 7.210 itens distintos.

Dos 3.256 itens com preço positivo no período, **303 não passaram pela elegibilidade atual por `unit_unknown`**. Esse motivo abrange tanto unidades ausentes/ambíguas quanto apresentações ainda não suportadas pelas regras. Os outros 2.953 itens passaram pela elegibilidade básica, não pela validação de comparabilidade.

Há também 2.905 materiais com CATMAT sem preço positivo observado no período. Eles não representam automaticamente 2.905 compras realizadas com informação perdida. O universo contém itens fracassados, desertos, sem resultado e com resultado fora do período. No conjunto de todas as categorias, a preparação registrou 1.479 itens com situação “Fracassado” e 657 com “Deserto”. A situação de cada registro precisa ser considerada antes de interpretar a ausência de preço. [Evidência de prontidão](evidence/readiness-2023-2025.json).

## 4. Situação específica de 2023, 2024 e 2025

### Cobertura dos preços da UFC

A tabela abaixo usa **o ano da data do preço observado**. Para homologações, trata-se da data de resultado; para preços recuperados no módulo de pesquisa, respeita-se a data preservada pela preparação. Não é uma divisão por ano de publicação.

| Indicador | 2023 | 2024 | 2025 |
|---|---:|---:|---:|
| Itens distintos com preço positivo observado | 743 | 749 | 1.764 |
| Observações com preço positivo | 754 | 751 | 1.764 |
| Itens com elegibilidade básica | 647 | 633 | 1.673 |
| Observações elegíveis | 658 | 635 | 1.673 |
| Observações elegíveis de preço homologado | 331 | 581 | 1.673 |
| Observações elegíveis do módulo de pesquisa de preços | 327 | 54 | 0 |
| Itens com candidatos de outras universidades, antes da elegibilidade atual | 593 | 564 | 1.391 |
| Itens efetivamente incluídos no piloto atual | 2 | 6 | 0 |

Separadamente, os itens por **ano de publicação da compra** são 1.638 em 2023, 1.808 em 2024 e 3.708 em 2025, além de 40 sem ano conhecido. Esses totais incluem todas as categorias e situações; não são os denominadores das linhas de preço observado acima. As 288 observações datadas em 2026 não entram nas comparações de 2023–2025.

**2023:** possui base para exploração e seleção de comparadores, mas a origem dos preços é mais heterogênea: 327 das 658 observações elegíveis vêm do módulo de pesquisa. Isso exige separar tipos de preço e conferir as ligações com os registros originais.

**2024:** tem 635 observações elegíveis, majoritariamente homologadas, e seis itens no piloto. Ainda falta comprovar configuração, unidade, quantidade e condições das referências.

**2025:** concentra o maior número de itens com preço positivo e elegibilidade básica. Apesar disso, **não há item de 2025 no piloto atual**. A coleta de 2025 existe; o que falta é sua representação na validação do pareamento. Não se pode afirmar que o método de comparação já tenha sido validado para os três anos.

As diferenças de volume e composição entre os anos também impedem interpretar uma média agregada como evolução do preço de um mesmo produto. Uma análise temporal precisará controlar identidade do produto, unidade, composição das compras e tipo de preço.

### Cobertura das referências

| Indicador de observações de referência | 2023 | 2024 | 2025 | Total |
|---|---:|---:|---:|---:|
| Referências preservadas | 99.278 | 87.411 | 96.395 | 283.084 |
| Referências com elegibilidade básica | 89.756 | 78.221 | 86.630 | 254.607 |
| Elegíveis classificadas como candidatas de outras universidades | 14.343 | 10.602 | 12.550 | 37.495 |

Aqui o ano é o de `purchase_date` da referência. As 254.607 observações elegíveis incluem **2.684 da própria instituição-alvo**, que precisam ser excluídas do conjunto externo. As demais se dividem em 37.495 candidatas de outras universidades, 202.798 de outras instituições federais e 11.630 de hospitais/EBSERH. A classificação por nome ainda requer confirmação institucional.

Há referências nos três anos, mas o total nacional não informa quantas pertencem ao CATMAT, unidade, especificação e escala de cada item da UFC. Linhas da mesma compra, instituição ou fornecedor também não equivalem a observações independentes. A quantidade suficiente precisa ser medida por item/grupo depois do pareamento.

## 5. O que o piloto demonstra — e o que ainda não demonstra

O piloto selecionou cinco CATMATs de computadores/notebooks: **469791, 469792, 469793, 471901 e 485857**. São oito itens-alvo e 298 observações de referência, que geraram 475 pares, incluindo controles de outros anos e da própria UFC.

| Resultado da triagem | Pares |
|---|---:|
| Rejeitados pelas regras | 343 |
| Encaminhados à revisão | 132 |
| Aprovados | 0 |

As rejeições são dominadas por controles temporais e institucionais: 329 pares têm motivo de ano diferente e 14 são da própria instituição/compra/item. Portanto, **343 rejeições não significam 343 incompatibilidades de produto comprovadas**.

Dos 132 pares pendentes, 16 envolvem candidatos universitários, 106 outras instituições federais e dez hospitais/EBSERH. Os 16 pares universitários correspondem a sete compras de referência e sete códigos institucionais distintos, sem constituir 16 compras independentes.

Todos os 132 pares pendentes compartilham descrição normalizada, mas as descrições contêm faixas genéricas de configuração. Todos contrapõem preço homologado da UFC a preço do módulo de pesquisa. Em 127 pares, o campo de marca difere; em 127, a quantidade difere. Descrição comum, CATMAT exato ou preço próximo não resolvem essas diferenças.

Por exemplo, no CATMAT 469791 há um alvo com campo marca `DC5A-U` e quantidade 3.432, confrontado com referência da UFMA com campo `Positivo Master C640` e quantidade 525. A descrição comum informa RAM “4 a 8 GB” e SSD “110 a 300”. Não se conhece, apenas por esses campos, a configuração efetivamente fornecida nem a equivalência das condições comerciais. [Exemplos com identificadores](matching_2023_2025.md).

**O zero de aprovados também decorre de uma decisão de implementação:** a versão atual não aprova automaticamente nenhum par. Isso não demonstra que nenhum produto seja comparável; demonstra que a aprovação ainda depende de um fluxo documental que falta concluir. Tampouco demonstra ausência de anomalias.

Dos 2.548 itens com candidatos universitários anteriores, oito entraram no piloto, 227 ficaram sem elegibilidade pelas regras de unidade e 2.313 permaneceram fora do piloto. A cobertura do piloto é de aproximadamente **0,3% desse universo candidato**, sem pretensão de representatividade das categorias ou dos três anos.

## 6. Qualidade dos dados para as análises possíveis hoje

| Uso pretendido | Avaliação atual | Limite prático |
|---|---|---|
| Auditar origem, contagens, datas e filtros | Sustentado pelas evidências existentes | Restrito ao snapshot e ao escopo auditado |
| Descrever cobertura e lacunas por ano/categoria | Viável | Separar publicação, data do preço, itens e observações |
| Explorar distribuições para diagnosticar a base | Viável com estratificação explícita | Dispersão entre produtos diferentes não identifica anomalia de preço |
| Buscar candidatos para comparação | Viável | CATMAT/ano apenas localizam possíveis comparadores |
| Comparar preços de itens individualmente com evidência validada | Ainda pendente | Faltam aprovação documental e equivalência semântica dos preços |
| Produzir benchmark e ranking confiável de anomalias | Ainda pendente | Faltam pares aprovados, política amostral e validação estatística |
| Estimar prejuízo ou comprovar irregularidade | Não sustentado pelos dados e método atuais | Diferença de preço não comprova pagamento, dano ou desvio |

O principal diagnóstico é: **a base tem rastreabilidade e volume para começar a análise; a qualidade analítica ainda precisa ser validada produto a produto.** O gargalo atual é a equivalência e a composição da amostra, não a quantidade total de linhas coletadas.

## 7. Ajustes necessários antes do benchmark

### 7.1. Confirmar produto e condições de fornecimento

Conferir termo de referência, proposta vencedora, modelo e configuração fornecidos, garantia, licença, acessórios, entrega, frete e eventual composição de lote. O campo chamado “marca” por vezes contém modelo ou texto genérico; não deve ser convertido automaticamente em identidade do produto. Atributos essenciais ausentes devem gerar pendência ou busca documental direcionada.

A extração atual de atributos usa regras literais e preserva os trechos de origem. Ainda precisa de validação de cobertura e erros, incluindo variações de escrita, números decimais, faixas, múltiplas especificações e descrições incompletas. Testes controlados de regex não substituem essa validação nos documentos reais.

### 7.2. Resolver a semântica dos preços

Há **2.585 observações-alvo elegíveis homologadas e 381 do módulo de pesquisa**. As referências utilizadas vêm desse módulo. É necessário documentar em quais circunstâncias suas observações representam o mesmo evento e conceito de preço das homologações.

Uma verificação possível é conferir amostras por identificadores oficiais de compra/item/fornecedor, valor e data. Se essa equivalência não puder ser demonstrada, manter análises separadas ou buscar resultados homologados das referências necessárias. Não basta renomear os campos para torná-los comparáveis. Esse ajuste é especialmente relevante para 2025, cujas 1.673 observações elegíveis são homologadas.

### 7.3. Ampliar unidades com evidência

Os 303 itens com preço positivo barrados por unidade e as 28.476 referências com `unit_unknown` exigem separar ausência real, ambiguidade e falta de suporte do código. Existem apresentações como `Par`, `Teste`, `Saco`, seringas e tubetes que precisam de regras próprias.

Algumas poderão ser comparadas na unidade de fornecimento original, sem decomposição; outras exigirão conteúdo de embalagem comprovado. Não assumir capacidade um, não transformar kit em componente nem massa em volume. Manter unidade original, fator, dimensão, evidência e valores derivados. Uma ampliação de suporte pode recuperar cobertura sem exigir nova coleta integral.

### 7.4. Corrigir lacunas de classificação e ampliar o piloto aos três anos

Há 381 observações-alvo elegíveis sem classe de catálogo preenchida: 327 de 2023 e 54 de 2024. O piloto exige classes 7010/7025, portanto observações sem classe podem ficar fora da seleção mesmo sendo elegíveis. É necessário avaliar complemento pelo catálogo disponível, por CATMAT exato e com origem registrada, e relatar o que continuar desconhecido.

O próximo piloto deve incluir **2025** e exemplos de outras unidades/categorias quando houver atributos verificáveis. Também precisa conter pares equivalentes comprovados e pares semelhantes, mas incompatíveis. A ampliação deve seguir a revisão das regras; quantidade maior de pares, por si só, não comprova melhoria de qualidade.

### 7.5. Implementar a revisão e sua validação

Foi entregue `review_sample.csv` com 55 pares selecionados por CATMAT, decisão, escopo e motivo. Os campos de revisor, data, decisão, justificativa e documentos estão vazios. A amostra é dirigida à inspeção e não é probabilística para estimar erro populacional.

Falta implementar a incorporação versionada das decisões, preservando a decisão automática e sua justificativa. Deve-se revisar também rejeições, definir amostras de validação apropriadas e estabelecer critérios mínimos de qualidade antes da expansão. Hoje não há taxas medidas de falsa aceitação/rejeição nem um limite mínimo aprovado. Revisões futuras devem distinguir avaliação técnica automatizada, avaliação assistida e revisão humana efetivamente realizada.

### 7.6. Confirmar instituições e independência

Validar o cadastro institucional, manter UFC excluída mesmo em outra UASG e separar outras universidades, demais instituições federais e hospitais/EBSERH. Contar compras, instituições e fornecedores distintos, além de linhas. Não ampliar silenciosamente a referência universitária para outros órgãos quando faltarem comparadores.

### 7.7. Tratar pendências de aquisição e reprodução de forma dirigida

Existe um resultado sem item correspondente, publicação incompleta em recursos legados e categorias que podem estar incorretas. Esses casos devem permanecer identificados e ser investigados conforme sua relevância para o subconjunto analítico. O PNCP complementar foi suspenso após HTTP 429; o Portal da Transparência não tem integração financeira validada. Retomar essas fontes apenas para lacunas concretas, com controle de taxa e vínculos comprovados.

O manifesto registra hashes do código, mas o repositório ainda não tem commit inicial. Criar uma versão revisada no Git e associá-la às próximas execuções melhorará a reprodução. Os dados locais são ignorados pelo Git: preservar também brutos, estado da coleta, Parquets e manifestos em armazenamento adequado; versionar apenas a documentação não preserva a base.

## 8. O que vem depois da comparabilidade

Com pares aprovados e qualidade documentada, será possível definir uma política configurável de amostra mínima, compras/instituições independentes, período, faixa de quantidade e concentração por fornecedor. Esses limites ainda precisam ser escolhidos e avaliados; não existe um número universal já estabelecido pelo projeto.

A mediana, acompanhada de quartis e dispersão, é uma alternativa inicial a avaliar como referência de preço. Cada referência deverá informar sua unidade, tipo de preço, amostra utilizada, exclusões e limitações. Sem evidência suficiente, o resultado deve ser `insufficient_evidence`, sem preencher a lacuna com estimativa da UFC ou média nacional genérica.

Depois será possível calcular razão de preço e variação relativa, avaliar critérios de dispersão e testar sensibilidade à janela temporal, quantidade, composição institucional e referências influentes. Amostras pequenas, preços repetidos e dispersão zero exigem tratamento explícito. Não há justificativa atual para aplicar um corte percentual universal.

O primeiro desenho é retrospectivo, com comparação dentro do mesmo ano. Uma análise disponível na data da compra precisaria impedir o uso de informações posteriores. Comparações entre 2023, 2024 e 2025 também exigirão avaliar mudanças de produto e condições; eventual correção monetária deverá registrar índice, período e adequação à categoria, sem aplicação geral automática.

Somente após estabilizar essas escolhas faz sentido construir o dashboard de anomalias. Ele deverá mostrar o denominador, casos não avaliáveis, comparadores, unidade, tipo de preço, evidências e incerteza. Uma diferença monetária calculada sob hipóteses do método deverá permanecer distinta de valor pago ou prejuízo comprovado.

## 9. Próxima entrega verificável

A próxima entrega deve ser **um piloto documentalmente validado, cobrindo 2023, 2024 e 2025, com decisões incorporadas de forma rastreável e uma política explícita de qualidade**. Seus critérios de conclusão são:

1. Cada par aceito possui evidência de equivalência de produto, unidade e condições essenciais, além de semântica de preço compatível.
2. Rejeições, pendências e itens fora do piloto permanecem identificados, sem reduzir artificialmente o denominador.
3. As lacunas de unidade e classe são separadas entre problema da fonte e falta de suporte das regras.
4. A revisão informa o que foi examinado, por quem, com quais documentos, quais erros foram encontrados e o que não pode ser estimado pela amostra.
5. A cobertura é relatada por ano, categoria e tipo de preço, com contagens de compras/instituições independentes.
6. Uma nova execução fixa as entradas, regras, decisões e versão do código sem sobrescrever os snapshots anteriores.

Esse conjunto permite iniciar a definição e validação do benchmark. Até lá, a interpretação correta é que **há dados suficientes para trabalhar na construção das comparações, mas ainda não há comparações validadas suficientes para apresentar um diagnóstico confiável de anomalias de preço da UFC em 2023–2025**.

## Fontes e localização dos artefatos

- [Escopo e objetivo](analysis_scope.md).
- [Resultado da extração de 2023–2025](extraction_2023_2025.md).
- [Resultado da preparação e do piloto](matching_2023_2025.md).
- [Roteiro de desenvolvimento](next_steps.md).
- [Evidência de integridade](evidence/integrity-2023-2025.json), [prontidão](evidence/readiness-2023-2025.json) e [execução analítica](evidence/matching-2023-2025.json).
- Aquisição local: `data/ufc-2023-2025/processed/90370d170cad49e5830ff1867a45ab37/`.
- Análise local: `data/analysis/d82a373884804e19820b0249d43f048d/`, especialmente `analysis_manifest.json`, `coverage.json`, `eligibility.parquet`, `reference_eligibility.parquet`, `target_coverage.parquet`, `comparison_pairs.parquet`, `matching_quality.md` e `review_sample.csv`.

Este relatório consolida o estado verificado do projeto. Não inclui nova extração, revisão documental dos pares ou execução de modelos estatísticos.
