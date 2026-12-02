# Revalidação de diferenças de preço em itens não alimentícios

A rodada examinou **21 comparações externas** com alerta de aumento acima de 100% no painel do commit `c6822ca`. A seleção priorizou materiais de laboratório, ferramentas, equipamentos audiovisuais e itens médico-hospitalares com evidência documental disponível. Sete comparações voltaram ao painel. A proporção confirmada descreve a seleção examinada.

O recálculo em Decimal a partir de 64 arquivos brutos reproduziu os 21 percentuais originais. A nova consulta ao PNCP confirmou os registros ativos das 56 observações, com cruzamento de preço, quantidade, unidade e fornecedor. A revisão de capacidade, dimensão, componentes e apresentação comercial usou 34 anexos oficiais preservados, com SHA-256 conferido. A planilha inclui a localização no documento, o resultado consultado e a decisão por observação. [Evidências por observação](evidencias/revalidacao-itens-nao-alimenticios.csv)

## Comparações reincluídas

| Item (CATMAT) | Ano | UFC por peça | Mediana por peça | Diferença | Referências / universidades |
|---|---:|---:|---:|---:|---:|
| Béquer de 100 mL (408289) | 2025 | R$ 3,60 | R$ 1,20 | +200,00% | 2 / 2 |
| Barra magnética de 5 × 15 mm (419149) | 2025 | R$ 7,57 | R$ 2,89 | +161,94% | 1 / 1 |
| Béquer de 250 mL (408284) | 2025 | R$ 5,74 | R$ 2,205 | +160,32% | 2 / 2 |
| Apresentador multimídia (475604) | 2023 | R$ 43,50 | R$ 19,90 | +118,59% | 1 / 1 |
| Funil de vidro de 60 mL (410112) | 2025 | R$ 12,76 | R$ 6,00 | +112,67% | 3 / 3 |
| Punção de centro (289325) | 2026 | R$ 41,00 | R$ 20,455 | +100,44% | 2 / 2 |
| Vidro de relógio de 200 mm (408485) | 2025 | R$ 40,00 | R$ 24,00 | +66,67% | 1 / 1 |

O **funil de vidro** tem três referências de universidades distintas, da UFPR, UFSM e UFV. Os documentos descrevem a mesma configuração de vidro liso, haste curta e 60 mL. A ficha da Qualividros, marca registrada na UFC e na UFSM, indica diâmetro de 75 mm para essa configuração. Os resultados externos variam de R$ 5,78 a R$ 9,00 por peça. Os **béqueres** de cada capacidade têm referências de duas universidades, ambas com o mesmo código de modelo. Os valores observados são preços homologados da amostra. [Ficha do funil Qualividros](https://qualividros.com/uploads/produto_arquivos/2021071312114444_vqa1504.pdf) · [Catálogo dos béqueres BK100-COR e BK250-COR](https://www.ionlab.com.br/plasticos/plastico-geral/copos-de-beckeres)

O **vidro de relógio** aparecia com **+105,13%**, com mediana de R$ 19,50 calculada a partir de peças de 180 mm e 200 mm. A UFC pediu cerca de 20 cm. A referência de 200 mm tem a mesma marca registrada pela UFC. O painel mostra **+66,67%** com essa referência e preserva o percentual original e o motivo da retirada do item de 180 mm nos detalhes. A exclusão foi vinculada ao par de itens. [Termo da UFC, item 362, página 35](https://pncp.gov.br/pncp-api/v1/orgaos/07272636000131/compras/2025/47/arquivos/1) · [Anexo da UFSM, itens 652 e 840, páginas 64 e 82](https://pncp.gov.br/pncp-api/v1/orgaos/95591764000105/compras/2025/331/arquivos/1)

## Comparações que seguem em revisão

| Item | O que impede o uso da comparação |
|---|---|
| Tubos termorretráteis de 4 e 5 mm (2 comparações) | O preço é por metro nos dois editais. Falta confirmar o diâmetro na proposta da UFC e se o produto também tem razão de encolhimento de 2:1. |
| Protetor radiológico | A UFC pede avental com proteção de tireoide. O item da Unifal é somente o protetor de tireoide. |
| EDTA odontológico | Os frascos são de 20 mL. Falta confirmar a concentração do produto ofertado à UFSM para comparar com os 20% do termo da UFC. |
| Mangueira de hidrante | As dimensões e o tipo coincidem. A descrição da UFRGS deixa em aberto se o preço inclui as uniões Storz montadas, exigidas pela UFC. |
| Espectrofotômetro | A UFC exige lâmpadas de deutério e tungstênio. A UFES especifica lâmpada de tungstênio. |
| Seladora de embalagem | A UFC pede modelo automático contínuo com correias. A UFOB descreve uma barra seladora com cortador de bobina. |
| Caixa de som | Os termos e as marcas homologadas indicam configurações distintas, inclusive de conexão Bluetooth. |
| Máscara de solda | As máscaras têm exigências distintas de faixa de escurecimento e área de visão. |
| Indicador de esterilização | É preciso confirmar os componentes incluídos em cada unidade cotada. |
| Rebitadeira | A UFC descreve ferramenta manual. Uma referência inclui reversão e velocidade variável, e as outras três são do mesmo processo com locais de entrega distintos. |
| Autoclave | Falta confirmar capacidade, modelo e recursos de abastecimento e rastreabilidade da referência. |
| Headset | O termo da UFC descreve sistema de microfone sem fio. A referência é um headset USB com fio. |
| Alicate de bico | Uma das duas referências pertence a compra gerenciada pela UFRRJ e tem destinação ao Batalhão Escola de Comunicações. A amostra precisa de referências com destinação universitária comprovada. |

Este ciclo terminou com **34 validações documentais** e **369 comparações em revisão**. Os pareceres acumulados estão em **Mais filtros → Revisão de preços → Validação documental**. [Ciclo de componentes, ferramentas e materiais de laboratório](revalidacao-componentes-ferramentas.md) · [Painel offline](../docs/painel/index.html)
