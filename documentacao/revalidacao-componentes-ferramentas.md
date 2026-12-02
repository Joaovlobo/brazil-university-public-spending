# Ciclo 3 — Componentes, ferramentas e materiais de laboratório

Este ciclo examinou **17 comparações externas** de preços homologados no painel do commit `62e6a1a`. Treze tinham alerta de aumento acima de 100% e quatro tinham alerta de dispersão de pelo menos 100 vezes na amostra. A seleção priorizou itens não alimentícios com documentos disponíveis. **Cinco comparações voltaram ao painel e 12 seguem em revisão.**

O recálculo em Decimal reproduziu os 17 percentuais originais a partir de 44 arquivos brutos. A nova consulta ao PNCP confirmou preço, quantidade, unidade e vínculo com resultados ativos para as 56 observações. A análise de especificações e apresentação comercial usou 26 anexos oficiais preservados, com SHA-256 conferido. A planilha registra os preços, o número do item, a página do documento e a decisão. [Evidências por observação](evidencias/revalidacao-componentes-ferramentas.csv)

## Comparações reincluídas

| Item (CATMAT) | Ano | Preço UFC por peça | Referência por peça | Diferença original | Diferença no painel |
|---|---:|---:|---:|---:|---:|
| Lâmina de serra manual (236585) | 2026 | R$ 9,16 | R$ 1,92 | +447,55% | **+377,08%** |
| Alicate de corte diagonal (278665) | 2026 | R$ 77,95 | R$ 22,77 | +242,34% | **+242,34%** |
| Alicate universal de 8 pol. (445372) | 2024 | R$ 88,66 | R$ 30,59 | +135,23% | **+189,83%** |
| Diodo retificador 1N4007 (387051) | 2026 | R$ 0,13 | R$ 0,06 | +116,67% | **+116,67%** |
| Tubo de vidro para bloco digestor (254510) | 2025 | R$ 8,00 | R$ 7,90 | −98,28% | **+1,27%** |

Cada comparação reincluída tem **uma referência homologada**. A diferença descreve o preço naquela amostra. Compras com quantidades diferentes, como as 1.250 peças do diodo na UFC e as 50 na UFABC, exigem contexto adicional para estimar preços de mercado. O painel conserva os preços, as quantidades e os documentos para consulta.

- **Lâmina de serra.** O termo da UFRRJ registra largura de 1,2 pol. A UFC e a UFMS registram 1/2 pol., 12 pol. de comprimento e 18 dentes por polegada. A referência da UFRRJ saiu desta amostra até a divergência ser esclarecida. [Termo da UFRRJ, item 97, página 32](https://pncp.gov.br/pncp-api/v1/orgaos/29427465000105/compras/2025/55/arquivos/1) · [Edital da UFMS, item 183, página 60](https://pncp.gov.br/pncp-api/v1/orgaos/15461510000133/compras/2026/5/arquivos/1)
- **Alicate universal.** A Unifal e a UFC especificam 8 pol. e isolamento de 1.000 V. A UFRGS descreve 8½ pol. A retirada da referência de R$ 44,79 reduziu a mediana de R$ 37,69 para R$ 30,59. [Termo da UFRGS, item 20, página 3](https://pncp.gov.br/pncp-api/v1/orgaos/92969856000198/compras/2024/486/arquivos/1) · [Edital da Unifal, item 15, página 43](https://pncp.gov.br/pncp-api/v1/orgaos/17879859000115/compras/2023/92/arquivos/1)
- **Tubo para bloco digestor.** O item da UFES de R$ 922,52 era um viscosímetro Cannon-Fenske. A referência da UFV de R$ 7,90 tem as mesmas dimensões de 25 × 250 mm, vidro borossilicato e orla para bloco digestor. A mediana original de R$ 465,21 passou a R$ 7,90. [Termo da UFES, item 94, página 7](https://pncp.gov.br/pncp-api/v1/orgaos/32479123000143/compras/2025/152/arquivos/1) · [Anexo da UFV, item 177, página 23](https://pncp.gov.br/pncp-api/v1/orgaos/25944455000196/compras/2025/9/arquivos/1)

## Comparações que seguem em revisão

| Item | Evidência necessária ou motivo para recompor a amostra |
|---|---|
| Botão de potenciômetro | As dimensões descritas diferem. Buscar referência de 16 × 14,5 mm com a mesma fixação. |
| Resistor de 1 kΩ | A UFSC reutiliza o CATMAT em 16 itens de outras resistências. Buscar resistores de 1 kΩ e 0,5 W. |
| Sensor de corrente | Os documentos mencionam modelos e faixas diferentes. Verificar uma referência compatível com a especificação da UFC. |
| Placa controladora | O termo da UFC indica ARM Cortex-M4. A UFFS descreve um kit micro:bit Go V2 com acessórios. Confirmar o modelo e o escopo do fornecimento. |
| Apresentador multimídia de 2026 | A UFC exige botões programáveis e mapeáveis. Conferir essa função no modelo da UFRN. |
| Módulo eletrônico ESP32/LoRa | A UFC pede módulo de rádio LoRa. A UFSC descreve placa de expansão para ESP32. Buscar referência de módulo de rádio equivalente. |
| Sugador cirúrgico | A UFC cotou caixa de 40. A relação da UFMG descreve embalagem individual sem indicar a quantidade por preço informado. |
| Mesa digitalizadora | A UFC exige tela interativa de 10 pol. A referência da UTFPR descreve um tablet com caneta e área ativa de 152 × 95 mm. |
| Mesa de iluminação cênica | Os termos descrevem configurações diferentes de tela, saídas e controles. Buscar referência com os mesmos requisitos. |
| Tubo capilar | Há preços por peça, frasco e pacote de 100. Confirmar quantas peças estão incluídas no preço da UFC. |
| Pipeta Pasteur de 3 mL | O pacote de 500 da UFV foi cadastrado como unidade. O cenário documentado compara R$ 0,09 da UFC com R$ 0,07182 por peça da UFV e dá +25,31%. A reinclusão depende de registrar essa conversão no tratamento dos dados. |
| Pérola de vidro de 3 mm | A UFSM especifica pacote de 1.000 g. O termo da UFC registra unidade e o resultado quilograma. Confirmar a apresentação ofertada pela UFC. |

Os três recálculos publicados usam exclusões vinculadas ao par de itens. Os percentuais originais seguem disponíveis nos detalhes. Este ciclo terminou com **39 validações documentais** e **364 comparações em revisão**. [Ciclo de unidades e equipamentos de laboratório](revalidacao-unidades-laboratorio.md) · [Histórico dos ciclos](README.md#ciclos-de-revalidação)
