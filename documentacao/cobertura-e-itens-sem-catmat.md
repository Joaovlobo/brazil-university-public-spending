# Cobertura e itens sem CATMAT

A consolidação reteve **3.246 observações da UFC** e **274.985 referências externas**. Das **7.210 observações da UFC** preservadas na cobertura, **3.557** tinham preço positivo e **3.653** estavam sem preço no campo usado na consolidação. As linhas excluídas continuam disponíveis com seus motivos. [Consolidação acadêmica](../docs/data_consolidation.md)

## Origem das 3.653 observações sem preço na consolidação

| Situação na origem | Itens |
|---|---:|
| Com CATMAT e licitação fracassada para o item | 1.470 |
| Com CATMAT e licitação deserta para o item | 657 |
| Com CATMAT, sem situação informada (444), em andamento (36) ou anulado, revogado ou cancelado (13) | 493 |
| Sem CATMAT, incluindo serviços | 1.033 |
| **Total** | **3.653** |

Nos **2.620 itens com CATMAT**, a preparação não encontrou um preço observado vinculável conforme suas regras. **2.173** tinham preço estimado preservado em campo próprio. Dos **1.033 sem CATMAT**, **781** tinham valor unitário positivo em um resultado marcado como ativo na tabela de resultados. Entre esses 781, **775** eram serviços, e **688** dos serviços tinham código de catálogo preservado. As verificações da triagem também consideram a situação do item da compra e a data e quantidade do resultado. [Preparação de preços](../src/public_spending/pipeline/prepare.py) · [Cobertura dos itens sem CATMAT](../src/public_spending/analysis/matching.py)

## Complemento do Portal da Transparência

O vínculo exato por compra e item identificou **209 itens sem preço consolidado** com algum valor no Portal. Todos estavam sem CATMAT. Desses, **95** tinham preço em resultado ativo do Compras.gov.br. Entre os outros **114**, **44** tinham valor unitário em um item de contrato. A cobertura dos arquivos do Portal é parcial.

O Portal publica valores em etapas distintas. `ItemLicitação` traz o **valor total do item licitado**, e `ItemCompra` traz o **valor unitário contratual**. O vínculo preserva o documento de origem. [Coleta do Portal](../docs/acquisition_completion.md) · [Dicionário de licitações](https://portaldatransparencia.gov.br/dicionario-de-dados/licitacoes) · [Dicionário de contratos](https://portaldatransparencia.gov.br/dicionario-de-dados/contratos)

## Resultado da triagem

| Encaminhamento | Itens |
|---|---:|
| Na fila de revisão por valor, com evidência utilizável | 791 |
| Evidência vinculada que exige conferência | 110 |
| Sem evidência vinculada nas entradas usadas | 2.752 |

Os 791 itens da fila incluem **758 serviços**, **32 de categoria a conferir** e **um material**. Seus **850 registros** aproveitáveis para triagem incluem 747 resultados homologados e 103 itens de contrato. A fila permite investigar valores altos e checar os documentos. Uma análise comparativa desses serviços depende de descrição de escopo, unidade e condições compatíveis, além do CATSER quando disponível. [Tabelas e reprodução da triagem](../docs/next_steps.md#triagem-dos-itens-sem-preço-na-base-consolidada)

## Avaliação da expansão para 2022 a 2026

A coleta adicional e seus resultados estão documentados no [relatório do incremento](incremento-2022-2026.md). Os números a seguir descrevem o diagnóstico da base anterior à coleta.

O snapshot da UFC de 2023 a 2025 preserva **288 preços homologados em 2026**, referentes a **13 compras publicadas em 2025** e a **104 CATMATs**. Os 288 registros ficaram fora da base limpa exclusivamente pelo ano do preço e têm descrição utilizável. Contá-los no recorte ampliado elevaria a base limpa de 3.246 para **3.534 observações**, um ganho potencial de **8,9%** antes de uma nova coleta.

O reprocessamento local do cache para o intervalo de 1º de janeiro de 2022 a 30 de novembro de 2026 recuperou duas referências válidas de 2026, uma universitária e outra de um órgão federal. Nenhum dos 288 alvos encontrou referência universitária pelo critério atual. A extração principal também não contém observações com preço datado de 2022.

Uma coleta incremental de 2022 e de 2026 precisa levantar os preços da UFC e as referências das outras universidades. O painel deve informar a data de corte de 2026. Comparações entre instituições conservam o ano do preço como critério. A análise histórica pode corrigir valores de anos distintos para uma data comum, com metodologia declarada. [Escopo temporal da extração](../docs/analysis_scope.md) · [Arquivos oficiais de compras públicas](https://www.gov.br/compras/pt-br/acesso-a-informacao/manuais/manual-dados-abertos/ManualdeAcessoaosArquivosdeComprasPblicasGovernoFederal.pdf) · [IPCA do IBGE](https://www.ibge.gov.br/estatisticas/economicas/precos-e-custos/9256-ipca.html)
