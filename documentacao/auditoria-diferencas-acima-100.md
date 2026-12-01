# Auditoria de diferenças de preço acima de +100%

O resultado mais recente está na [revisão documental da fila do painel](revisao-documental-painel.md). As contagens abaixo registram a etapa anterior.

Foram rastreadas **259 comparações** do painel, das quais 231 são entre universidades e 28 são do histórico da UFC. O recorte inclui os casos com aumento estritamente maior que +100% no cálculo original ou no exibido. Na versão anterior do Git, 233 desses casos ainda tinham um percentual visível. O cálculo histórico usa a mediana posterior frente à mediana anterior. A comparação externa usa o preço da UFC frente à mediana das referências.

## Resultado

| Verificação | Resultado |
|---|---:|
| Comparações acima de +100% em algum estágio | 259 |
| Observações oficiais distintas na composição | 796 |
| Arquivos brutos conferidos | 225 |
| Divergências de preço, quantidade, unidade, descrição, vínculo ou data entre a cópia oficial e o tratamento | 0 |
| Divergências no recálculo das medianas e percentuais originais | 0 |
| Comparações com conflito documental de unidade, embalagem ou especificação ligado ao item | 23 |
| Comparações sem conclusão documental sobre equivalência ou causa | 236 |

Assim, os campos auditados reproduzem as cópias oficiais e as conversões seguem as unidades publicadas. A decisão de comparar apresentações e objetos pertence à análise. Os editais revelaram situações em que a unidade publicada está em conflito com a unidade de cotação e em que a mesma descrição de catálogo representa objetos diferentes. Nos 236 casos pendentes, a causa da diferença continua aberta. Uma referência externa sozinha aparecia em 136 comparações da versão do Git, o que torna especialmente importante conferir a referência que determina a mediana.

O painel deixa os 259 casos em **Em revisão**. As comparações novas acima de +100% passam pelo mesmo procedimento. O detalhe e a exportação CSV preservam o percentual originalmente calculado. Os indicadores usam as comparações com mediana após a revisão. Os casos documentados ficam associados ao item e, quando o conflito é técnico, à combinação específica de itens. O painel conserva os valores publicados para consulta no registro de origem. [Painel atualizado](../docs/painel/index.html) · [Registro dos conflitos documentais](../dashboard/assets/price-unit-reviews.json)

## Exemplos com documentos oficiais

| Item | Preço e unidade no cadastro | Evidência e efeito sobre a comparação |
|---|---|---|
| **Caseína**, CATMAT 415455 | UFC, item 241, R$ 239,00, quantidade 4, “Grama”. UFV, item 21, R$ 0,43/g. | O termo da UFC especifica frasco de 500 g. A ata repete “Grama” e os R$ 239,00. O termo da UFV indica cotação por grama. O percentual de +55.481,40% perde sustentação. Considerar R$ 239,00 por frasco daria R$ 0,478/g, aproximadamente +11,16% frente à UFV, sujeito à confirmação da apresentação entregue e da equivalência da especificação. [Termo da UFC, página 28](https://pncp.gov.br/pncp-api/v1/orgaos/07272636000131/compras/2025/109/arquivos/1) · [Ata da UFC, página 14](https://proplad.ufc.br/wp-content/uploads/2025/11/sei-5966499-ata-de-registro-de-precos-171.pdf#page=14) · [Resultado da UFV](https://pncp.gov.br/api/pncp/v1/orgaos/25944455000196/compras/2025/128/itens/21/resultados) |
| **Manitol**, CATMAT 354211 | UFC 2024, item 87, R$ 0,12, quantidade 3.500, “Quilograma”. UFC 2025, item 156, R$ 0,11, quantidade 32.600, “Grama”. | O edital de 2024 trabalha com 3.500 g e estima R$ 0,21 por grama. A leitura literal do cadastro de 2024 gerou +91.566,67%. Usar R$ 0,12/g como cenário daria −8,33%. [Edital de 2024, página 21](https://pncp.gov.br/pncp-api/v1/orgaos/07272636000131/compras/2024/20/arquivos/1) · [Cadastro de 2024](https://pncp.gov.br/api/pncp/v1/orgaos/07272636000131/compras/2024/20/itens/87) · [Resultado de 2025](https://pncp.gov.br/api/pncp/v1/orgaos/07272636000131/compras/2025/109/itens/156/resultados) |
| **Galactose**, CATMAT 415143 | UFC 2026, item 62, R$ 189,00, quantidade 37, “Grama”. Pesquisa de Preços da UFC em 2022, R$ 2,40, “Grama”. | O termo retificado de 2026 especifica 37 frascos de 100 g e a unidade do preço estimado é o frasco. Levar R$ 189,00 como grama gerou +7.775%. O preço de 2022 ainda exige confirmação documental da unidade de cotação. [Termo retificado, página 11](https://pncp.gov.br/pncp-api/v1/orgaos/07272636000131/compras/2026/3/arquivos/2) · [Resultado de 2026](https://pncp.gov.br/api/pncp/v1/orgaos/07272636000131/compras/2026/3/itens/62/resultados) |
| **Fio de sutura**, CATMAT 487559 | UFC 2025, item 48, R$ 35,60. UFC 2024, item 49, R$ 1,63. Os dois itens constam como “Unidade”. | A cotação de 2025 usa caixa com 24 envelopes. O termo de 2024 usa envelope. A diferença de +2.084,05% compara bases comerciais distintas. [Termo de 2025, página 11](https://pncp.gov.br/pncp-api/v1/orgaos/07272636000131/compras/2025/142/arquivos/1) · [Termo de 2024, página 9](https://pncp.gov.br/pncp-api/v1/orgaos/07272636000131/compras/2024/22/arquivos/1) |
| **Ração bovina**, CATMAT 374182 | UFC, itens 13 e 22, R$ 91,00 e R$ 85,00 por saco de 25 kg. UFSM, item 237, R$ 3,14, “Saco 25,00 KG”. | O anexo da UFSM pede preço por quilograma e estima R$ 3,64/kg para 60.000 kg. As especificações também diferem no NDT. As duas comparações perdem a referência. [Termo da UFC, páginas 2–3](https://pncp.gov.br/pncp-api/v1/orgaos/07272636000131/compras/2025/3/arquivos/1) · [Anexo da UFSM, página 24](https://pncp.gov.br/pncp-api/v1/orgaos/95591764000105/compras/2025/385/arquivos/1) · [Resultado da UFSM](https://pncp.gov.br/api/pncp/v1/orgaos/95591764000105/compras/2025/385/itens/237/resultados) |
| **Manequim**, CATMAT 482417 | UFC, item 5, R$ 177.000,00. UFU, item 15, R$ 2.429,00. O PNCP confirma os dois valores por unidade. | A UFC exige simulador de corpo inteiro, respiração espontânea e controle por tablet. A UFU descreve manequim de RCP com feedback luminoso e alimentação por pilhas. O pareamento pelo catálogo gerou +7.186,95% para objetos de especificações distintas. [Termo da UFC, páginas 6–7](https://pncp.gov.br/pncp-api/v1/orgaos/07272636000131/compras/2024/173/arquivos/1) · [Edital da UFU, página 52](https://pncp.gov.br/pncp-api/v1/orgaos/25648387000118/compras/2025/87/arquivos/1) · [Resultado da UFC](https://pncp.gov.br/api/pncp/v1/orgaos/07272636000131/compras/2024/173/itens/5/resultados) · [Resultado da UFU](https://pncp.gov.br/api/pncp/v1/orgaos/25648387000118/compras/2025/87/itens/15/resultados) |

Na análise técnica, também foi retirada da comparação da fonte de bancada da UFC a referência à fonte de Raspberry Pi da UNIFEI. No histórico de equipamentos para ensaio, a descrição técnica confirma que a máquina de torção e a entalhadeira eram itens diferentes do mesmo edital, com o mesmo CATMAT. [Termo da UFC sobre a fonte, páginas 6–7](https://pncp.gov.br/pncp-api/v1/orgaos/07272636000131/compras/2024/145/arquivos/1) · [Edital da UNIFEI, página 25](https://pncp.gov.br/pncp-api/v1/orgaos/21040001000130/compras/2025/103/arquivos/2) · [Termo de ensaios, páginas 1 e 13](https://pncp.gov.br/pncp-api/v1/orgaos/07272636000131/compras/2024/30/arquivos/1)

## Rastreabilidade

O script confere o resultado pelo identificador de compra, item, UASG e fornecedor, com sequência de resultado quando aplicável. Nos arquivos mensais, o ordinal é a posição do registro CSV, contado sem o cabeçalho. O script lê o preço e a quantidade na fonte, reconstrói o fator a partir da unidade cadastrada e refaz as medianas e os percentuais com aritmética decimal. A API foi consultada ao vivo em dez itens dos exemplos para cruzar unidade, quantidade, preço e total com os documentos e as cópias locais. As verificações mecânicas distinguem preços homologados do módulo de Pesquisa de Preços. [API oficial do Compras.gov.br](https://dadosabertos.compras.gov.br/swagger-ui/index.html) · [Documentação do PNCP](https://pncp.gov.br/manual/pt-br/latest/singlehtml/) · [Pesquisa de Preços](https://www.gov.br/compras/pt-br/sistemas/conheca-o-compras/pesquisa-de-precos/pesquisa-de-precos/)

Depois de gerar o painel com os snapshots do projeto:

```sh
uv run python scripts/audit_large_price_differences.py \
  --dashboard data/dashboard/dashboard_data.json \
  --output data/check/auditoria-acima-100/final
```

- `comparacoes.csv` contém o universo auditado, as medianas, os percentuais e o estado de cada comparação.
- `composicao.csv` contém os vínculos a alvos e referências, os controles PNCP quando identificados e a evidência documental registrada.
- `observacoes.csv` contém o preço, a quantidade, a unidade, o fator de conversão, a descrição, a URL oficial, o arquivo bruto, o SHA-256 e o ordinal aplicável.
- `resumo.json` contém as contagens, os identificadores dos snapshots e o hash do JSON do painel.

Os resultados desta execução ficam em `data/check/auditoria-acima-100/`. A subpasta `pncp/` guarda as respostas consultadas, os editais e seus respectivos hashes. Os pareceres de unidade da revisão anterior continuam no [relatório de unidade e escala](auditoria-escala-precos.md).

[Planilhas e resumo publicados](evidencias/README.md#auditoria-de-diferenças-acima-de-100)
