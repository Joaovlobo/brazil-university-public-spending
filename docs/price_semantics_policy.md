# Política de semântica de preços — separação conservadora v1

Atualização: 16/11/2026. Esta política orienta a obtenção e a validação documental da etapa 2B. Não autoriza equivalência geral entre fontes. O procedimento automatizado de conferência está versionado como `official-result-check-v1`.

## Eventos e datas

| Tipo original | Valor e data preservados | Uso permitido nesta etapa |
|---|---|---|
| `homologado` | Valor unitário e quantidade do resultado; data do resultado, fornecedor e situação originais | Candidato a comparação com outro resultado homologado, sujeito a produto, unidade, condições e independência |
| `praticado_pesquisa_preco` | `precoUnitario`, `quantidade` e data da pesquisa normalizados a partir da resposta preservada | Candidato exploratório; não é promovido a homologado por igualdade numérica |
| Estimado | Valor previsto pela fonte, quando disponível | Contexto da contratação; não preenche preço observado |
| Contrato, empenho, liquidação ou pagamento | Evento e data próprios da fonte | Conjunto separado; não substitui preço homologado nem demonstra valor pago por unidade comparável |

O desenho continua retrospectivo por ano civil do preço. Publicação da contratação, atualização do registro, homologação e pagamento são datas diferentes. Uma homologação recuperada fora do ano do candidato exige reavaliar sua alocação temporal; não se desloca o registro para conservar o grupo original.

## Conferência por identidade oficial

O comando `enrich-pilot` consulta as rotas de itens e resultados por `idCompra` e o cadastro pela UASG, usando o [contrato de rotas já preservado](api_inventory.md). Para cada referência do piloto:

1. Exige identidade exata de compra e item no detalhamento e de compra, item e fornecedor no resultado. Múltiplos resultados correspondentes permanecem ambíguos.
2. Confere CATMAT, presença da unidade, valor e quantidade positivos, moeda e data válida no ano e período analíticos.
3. Confere situação informada e ausência de cancelamento. O [manual oficial do PNCP](https://pncp.gov.br/manual/pt-br/latest/singlehtml/index.html) distingue os resultados informados dos cancelados; o bruto efetivamente consultado permanece como evidência de cada caso.
4. Confere o código cadastral do órgão pela UASG no domínio de cadastro. Divergência exige revisão, inclusive porque o cadastro atual pode ter mudado desde a compra. Código de órgão do domínio PNCP não substitui esse código.
5. Registra separadamente igualdade numérica de preço, quantidade e data e igualdade textual da unidade. Nenhuma dessas igualdades isoladas demonstra equivalência comercial ou de evento.

`official_result_recovered` significa que essas conferências estruturadas passaram. `needs_review` conserva conflitos, ausência e ambiguidade; `request_failed` identifica falha de consulta. Ausência na rota consultada não demonstra inexistência da compra ou do resultado em outro recurso oficial.

## Decisão sobre o uso conjunto

Todas as conferências automáticas mantêm `price_semantics_decision=pending_documentary_review`. Os valores recuperados são preservados em novos artefatos, sem substituir as observações da análise de origem e sem criar comparadores aprovados.

Para comparar pesquisa e homologação, a revisão deve demonstrar o evento efetivamente representado e suas condições, incluindo identidade, unidade/apresentação, quantidade, fornecedor, datas, situação e eventuais versões. Se a equivalência for demonstrada, a decisão registra seu alcance para o par e a evidência de ambas as observações no fluxo `review`. Isso não autoriza misturar todas as observações dessas fontes.

Se a equivalência não for demonstrada, manter os conceitos separados. O resultado homologado recuperado pode fundamentar uma futura observação de referência própria, com identidade, proveniência e nova análise; não se altera silenciosamente o tipo ou o identificador da referência existente. Se a evidência for insuficiente, conservar `needs_review` e suspender benchmark e sinal para o alvo afetado.

## O que ainda precisa ser validado

Esta entrega estabelece o procedimento conservador e recupera evidência estruturada. Faltam as decisões documentais sobre produto, condições de fornecimento e relação entre eventos, além da avaliação independente e dos limites de qualidade por categoria. A política não certifica equivalência de produtos nem encerra a etapa 2B.
