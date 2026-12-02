# Revalidação de aumentos de preço acima de 100%

Sete diferenças de preço homologado foram confirmadas e reincluídas no painel. A rodada de 01/12/2026 examinou 14 comparações que tinham apenas o alerta de aumento acima de 100% no painel do commit `4139b7a`. A seleção foi dirigida a casos com itens localizados em documentos, incluindo duas comparações históricas. A proporção confirmada descreve essa seleção.

O recálculo em Decimal a partir de 34 arquivos brutos reproduziu os 14 percentuais. As 43 observações coincidiram com os resultados ativos consultados no PNCP pelo controle da compra, número do item e fornecedor, com conferência da sequência quando disponível. Preço, quantidade, unidade e demais campos aplicáveis foram cruzados com o snapshot. A conferência de especificação e unidade de cotação usou 16 anexos oficiais preservados, com SHA-256 conferido. Os registros incluem os preços, quantidades, links e páginas que fundamentam cada parecer. [Evidências por observação](evidencias/revalidacao-aumentos-acima-100.csv)

## Comparações reincluídas

| Item (CATMAT) | UFC | Mediana das referências | Aumento | Referências / universidades |
|---|---:|---:|---:|---:|
| Farinha de rosca (459152) | R$ 16,99/500 g | R$ 3,99/500 g | +325,81% | 1 / 1 |
| Açúcar demerara (463992) | R$ 21,99/kg | R$ 7,00/kg | +214,14% | 3 / 2 |
| Tomate salada (463806) | R$ 9,60/kg | R$ 3,95/kg | +143,04% | 3 / 2 |
| Abacaxi pérola (464374) | R$ 8,75/un. | R$ 3,78/un. | +131,48% | 3 / 2 |
| Frasco de reagente de 50 mL (409467) | R$ 28,68/un. | R$ 13,14/un. | +118,26% | 1 / 1 |
| Cebola branca (463781) | R$ 9,30/kg | R$ 4,50/kg | +106,67% | 5 / 3 |
| Balão volumétrico de 50 mL (409242) | R$ 20,00/un. | R$ 9,99/un. | +100,20% | 1 / 1 |

**Açúcar demerara.** As três referências da UFAL e da Unipampa custaram entre R$ 5,60 e R$ 7,50 por 1 kg. As quantidades vão de 2 a 30 kg. A UFC homologou 5 kg a R$ 21,99/kg. É o caso da rodada em que o aumento acima de 100% se mantém com mais de uma universidade e também quando cada universidade recebe o mesmo peso. [Documento da UFC, item 91, página 3](https://pncp.gov.br/pncp-api/v1/orgaos/07272636000131/compras/2023/14/arquivos/1) · [Resultado da UFC](https://pncp.gov.br/api/pncp/v1/orgaos/07272636000131/compras/2023/14/itens/91/resultados)

**Sensibilidade à composição.** O painel usa a mediana por observação. Usar primeiro a mediana de cada universidade e depois dar peso igual a cada universidade produziria +242,26% no açúcar, +42,75% no tomate, +47,49% no abacaxi e +69,40% na cebola. No tomate, os preços de duas cotas da UFAL, com 6.250 e 18.750 kg, reduzem a mediana da amostra. A UFES homologou R$ 9,98/kg para 8 kg, frente a R$ 9,60/kg para 31 kg na UFC. O detalhe do painel registra essas diferenças de volume. Farinha, frasco e balão têm uma única referência cada. [Resultado do tomate na UFC](https://pncp.gov.br/api/pncp/v1/orgaos/07272636000131/compras/2023/14/itens/85/resultados) · [Resultado do tomate na UFES](https://pncp.gov.br/api/pncp/v1/orgaos/32479123000143/compras/2023/21/itens/82/resultados)

Os percentuais descrevem preços homologados das amostras auditadas. Uma estimativa de preço de mercado exigiria maior cobertura e controle de fatores como região, data, volume, modalidade e condições de entrega. O valor pago exige documentação da execução.

## Comparações que seguem em revisão

| Item (CATMAT) | Comparações | Evidência ainda necessária |
|---|---:|---|
| Batata inglesa (463754) | 1 | O termo da UFVJM indica embalagem sem peso. Conferir a proposta ou outra evidência do preço por kg no item 29. |
| Capacitor de 2,2 µF (600837) | 2 | O termo da UFC exige tântalo de 35 V. A UFES especifica eletrolítico de 35 V ou mais. Confirmar a tecnologia ofertada. O mesmo par aparece nos preços homologados e na Pesquisa de Preços. |
| Erlenmeyer de 125 mL (409407) | 1 | A UFC exige rolha de vidro. Checar se o modelo homologado pela UFPR inclui a rolha. |
| Funil de plástico (429124) | 1 | A UFC indica capacidade de 30 mL e a UFES especifica diâmetro de 50 mm. A ficha do modelo ajudaria a confirmar a capacidade. |
| Tripé, histórico 2024–2026 (600392) | 1 | Os termos especificam faixas de altura diferentes. Buscar observações com requisitos equivalentes. |
| Iodopovidona, histórico 2024–2025 (398706) | 1 | Os editais pedem a mesma solução em frasco de 1 L. O campo de marca do resultado de 2024 menciona peróxido de hidrogênio. Conferir a proposta vencedora ou a ata assinada. |

Esta rodada terminou com 27 validações acumuladas e 376 comparações em revisão, das quais 347 externas e 29 históricas. A rodada seguinte priorizou materiais não alimentícios. Os pareceres acumulados estão em **Mais filtros → Revisão de preços → Validação documental**. [Revalidação de itens não alimentícios](revalidacao-itens-nao-alimenticios.md) · [Painel offline](../docs/painel/index.html) · [Pareceres vinculados às amostras](../dashboard/assets/price-validations.json)
