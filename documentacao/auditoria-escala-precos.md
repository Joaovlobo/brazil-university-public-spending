# Auditoria de unidade e escala nos preços da UFC

Esta etapa registra a primeira revisão do painel. A [auditoria posterior de diferenças acima de +100%](auditoria-diferencas-acima-100.md) amplia o recorte e documenta as regras e contagens atuais.

Nos dois casos reportados, o painel reproduziu a aritmética definida no tratamento. O problema foi aceitar a unidade cadastrada como unidade do preço sem confrontá-la com a apresentação descrita no documento da compra. Os registros oficiais trazem o preço na escala original. O tratamento converte esse preço para a unidade da UFC e pode ampliar uma incompatibilidade de origem em até mil vezes nesses casos.

## Ácido cítrico, CATMAT 351610

| Registro homologado | ID do item | Unidade e quantidade na base | Preço unitário original | Total homologado |
|---|---|---|---:|---:|
| UFC, pregão 90029/2025, item 14 | `1530450590029202500014` | 16 kg | R$ 26,00 | R$ 416,00 |
| UFVJM, pregão 90014/2025, item 12 | `1530360590014202500012` | 1 g | R$ 27,02 | R$ 27,02 |

O resultado do Compras.gov.br e a ata de registro de preços da UFC confirmam os R$ 26,00 por kg. O resultado da UFVJM confirma o valor de R$ 27,02, com quantidade 1 e unidade “Grama” na lista de itens. O termo de referência retificado, página 2, especifica **frasco de 500 g** e indica que o preço de referência de R$ 45,10 era por frasco. O campo de preço estimado no cadastro também traz R$ 45,10 para quantidade 1. [Ata da UFC, item 14](https://proplad.ufc.br/wp-content/uploads/2025/11/sei-5966499-ata-de-registro-de-precos-171.pdf#page=2) · [Edital e termo de referência da UFVJM no PNCP](https://pncp.gov.br/api/pncp/v1/orgaos/16888315000157/compras/2025/34/arquivos/3)

O painel aplicou R$ 27,02 ÷ 0,001 kg = **R$ 27.020,00/kg**. Se a proposta vencedora tiver seguido a apresentação de 500 g do termo de referência, os R$ 27,02 equivalem a **R$ 54,04/kg** e a diferença da UFC seria de **−51,89%**. Esse cálculo é um cenário documentado. A confirmação do valor homologado por frasco exige a proposta vencedora ou a ata do item da UFVJM. Como essa é a única referência da comparação de 2025, sinalizá-la deixa a comparação sem uma mediana de referência utilizável até a revisão.

## Mercaptoetanol, CATMAT 412799

| Registro na Pesquisa de Preços | ID do item | Unidade e quantidade no CSV | Preço unitário original | Conversão usada |
|---|---|---|---:|---:|
| UFC, item 157 | `1530450590029202500157` | 4 L | R$ 195,00 | R$ 195,00/L |
| UFLA, item 52 | `1530320590025202500052` | 5.000 mL | R$ 0,20 | R$ 200,00/L |
| UFSJ, item 3 | `1540690590014202600003` | 2 mL | R$ 346,12 | R$ 346.120,00/L |

O painel calculou a mediana de **R$ 200,00/L** e **R$ 346.120,00/L**, chegando a **R$ 173.160,00/L**. O resultado homologado da UFLA confirma 5.000 mL por R$ 1.000,00. O da UFSJ confirma R$ 692,24 para quantidade 2 e traz “Mililitro” na lista de itens. O termo de referência da UFSJ, item 3, página 23 do PDF do edital, especifica **duas unidades de 100 mL** e estima R$ 349,91 por unidade. O CSV identifica a marca ou modelo como `M3148-100ML`. [Pregão 90014/2026 no site da UFSJ](https://ufsj.edu.br/dimap/secol-pregoeseletronicos.php) · [Edital da UFSJ com termo de referência](https://ufsj.edu.br/portal2-repositorio/File/dimap/Divulgacao%20PE%2090014_2026.zip) · [Compra da UFLA no PNCP](https://pncp.gov.br/app/editais/22078679000174/2025/59)

Se a proposta vencedora seguiu a apresentação de 100 mL, R$ 346,12 por unidade equivalem a **R$ 3.461,20/L**. Mantendo as duas referências, a mediana nesse cenário é R$ 1.830,60/L. Usando apenas o registro da UFLA, a referência é R$ 200,00/L e a diferença da UFC é **−2,50%**, com apenas uma referência externa. São duas análises de sensibilidade.

Os R$ 195,00/L e a quantidade 4 aparecem no resultado homologado da UFC em 07/10/2025. O CSV da Pesquisa de Preços traz a mesma compra, item, quantidade e preço em 21/01/2026. O ano de 2026 na tabela vem da data do CSV. O caso também ilustra por que registros das duas fontes podem representar a mesma compra em datas diferentes. [Compra da UFC no PNCP, item 157](https://pncp.gov.br/app/editais/07272636000131/2025/109)

## Auditoria das medianas antes da correção

Recalculamos com `Decimal` as conversões de preço e quantidade, as medianas e as diferenças de todas as comparações. Os valores coincidiram com os do painel original. Para priorizar a investigação, a auditoria dividiu o maior pelo menor valor **entre o preço da UFC e a mediana externa**, ou entre as duas medianas anuais no histórico. A razão de 100 ou mais identificou 56 casos.

| Visão | Comparações verificadas | Com fatores de conversão diferentes | Com razão de pelo menos 100 | Com razão de pelo menos 100 e fatores diferentes |
|---|---:|---:|---:|---:|
| Entre universidades | 2.247 | 165 | 51 | 16 |
| Histórico da UFC | 404 | 8 | 5 | 1 |

Entre as 16 comparações externas extremas com fatores diferentes, seis ficaram sem referência ao restringir a amostra ao fator da UFC, sete deixaram de superar o limiar e três continuaram extremas. Outros **35 casos externos extremos** tinham o mesmo fator. No **cloreto de magnésio, CATMAT 360537**, a fonte registra “Grama” tanto para a UFC quanto para as referências. O termo de referência da UFVJM, item 66, página 7, especifica dois frascos de 1.000 g com estimativa por frasco. A fonte oficial lista R$ 34,15 para cada uma das duas unidades cadastradas como grama. A outra referência, que entra na mesma mediana, registra 500 g a R$ 0,04/g. Detectar apenas diferenças de unidade deixaria esse caso passar. [Termo de referência da UFVJM no PNCP](https://pncp.gov.br/api/pncp/v1/orgaos/16888315000157/compras/2025/34/arquivos/3)

## Correção aplicada à análise

1. O gerador consulta o registro de conflitos por ID oficial do item. A referência com divergência documental é retirada da amostra. Se a divergência for no item da UFC, a comparação externa fica em revisão. Os dados de origem e o documento que motivou a retirada ficam nos detalhes. [Registro de conflitos de unidade](../dashboard/assets/price-unit-reviews.json)
2. Após as retiradas, o gerador verifica a razão entre o maior e o menor preço convertido da **amostra inteira**, incluindo a UFC ou os dois períodos do histórico. Uma razão de **100 ou mais** mantém a comparação em revisão. Isso vale também quando todos os registros têm o mesmo fator de conversão ou quando a mediana é pouco afetada por uma referência extrema.
3. Com os registros restantes, o gerador recalcula as medianas, a diferença e o tamanho da amostra. Se faltar uma referência externa ou se um dos períodos históricos ficar vazio, a comparação fica em revisão. Os gráficos e os indicadores usam apenas casos com mediana. Em **Mais filtros → Revisão de preços**, a opção **Em revisão** mostra as pendências na tabela e no CSV. [Código da revisão](../src/public_spending/analysis/price_review.py) · [Painel em HTML](../docs/painel/index.html)

| CATMAT e ano | Referência retirada e evidência | Mediana externa anterior | Resultado exibido |
|---|---|---:|---|
| Ácido cítrico, 351610, 2025 | UFVJM, item 12. O termo indica preço de referência por frasco de 500 g, cadastrado em gramas. | R$ 27.020,00/kg | **Em revisão**. Zero referências restantes. |
| Mercaptoetanol, 412799, 2026 | UFSJ, item 3. O edital especifica duas unidades de 100 mL, cadastradas em mililitros. | R$ 173.160,00/L | **R$ 200,00/L**, −2,50%, uma referência da UFLA. |
| Cloreto de magnésio, 360537, 2025 | UFVJM, item 66. O termo indica preço de referência por frasco de 1.000 g, cadastrado em gramas. | R$ 17,095/g | **R$ 0,04/g**, −50,00%, uma referência. |
| EDTA, 366502, 2025 | UFVJM, item 16. O termo indica preço de referência por frasco de 500 g, cadastrado em gramas. | R$ 18.865,00/kg | **R$ 80,00/kg**, −57,50%, uma referência. |

O termo da UFVJM detalha o EDTA nas páginas 2–3 e o cloreto de magnésio na página 7. Os preços alternativos por embalagem dos itens excluídos continuam como cenários para revisão documental. [Termo de referência da UFVJM](https://pncp.gov.br/api/pncp/v1/orgaos/16888315000157/compras/2025/34/arquivos/3)

| Visão | Comparações de origem | Com mediana após a triagem | Em revisão por dispersão | Em revisão por falta de referência |
|---|---:|---:|---:|---:|
| Entre universidades | 2.247 | 2.086 | 160 | 1 |
| Histórico da UFC | 404 | 398 | 6 | 0 |

Das 56 comparações sinalizadas no levantamento inicial, 53 continuam em revisão e três foram recalculadas com a referência restante. O teste de dispersão entre preços individuais acrescentou outras 114 pendências. A diferença entre as contagens vem da mudança de critério, de comparar medianas para examinar toda a amostra. O limite de 100 é uma regra de triagem. Diferenças menores também podem exigir conferência da apresentação. Uma única referência oferece um ponto de comparação exploratório.

## Reprodução e evidências

Gere e confira o painel pelos comandos do roteiro. O manifesto do painel inclui em `price_review` a contagem de comparações com mediana, pendentes e com referências retiradas. No JSON do painel, `qualityReasons` registra os motivos da pendência, `excludedMembers` preserva as referências retiradas e `originalComparison` preserva os valores anteriores ao filtro. Os Parquets dos snapshots guardam as comparações de origem. [Como gerar e verificar o painel](../docs/next_steps.md#painel-entregue-para-a-disciplina)

```sh
uv run python scripts/audit_dashboard_prices.py \
  --dashboard data/dashboard/dashboard_data.json \
  --disparities data/disparities/6cdcca694e2e4aa4adcd453c770fcba9 \
  --increment data/period-increment/71c2937bfffc48ad893b7e39da91f91c \
  --output data/check/auditoria-escala-precos.csv
```

O CSV reproduz as 56 diferenças extremas da auditoria inicial das medianas, com IDs, unidades de origem, valores e localizadores de cada referência. A triagem do painel verifica também a dispersão entre os preços individuais e, por isso, identifica mais casos.

| Evidência local | Localizador |
|---|---|
| `compra_item_2025_08.csv.zip` e `item_resultado_2025_08.csv.zip` | Itens UFC 14 e 157, e UFVJM 12, na pasta `data/ufc-2022-2026/archives/`. |
| `material_2026_01.csv.zip` | Registros 8.728 da UFC e 103.515 da UFLA, contados sem o cabeçalho. |
| `material_2026_06.csv.zip` | Registro 41.591 da UFSJ, contado sem o cabeçalho. |
| `compra_item_2025_12.csv.zip` e `item_resultado_2025_12.csv.zip` | Item 52 da UFLA. |
| `compra_item_2026_05.csv.zip` e `item_resultado_2026_05.csv.zip` | Item 3 da UFSJ, registros 92.140 e 50.460, respectivamente. |
| Termo de referência retificado da UFVJM | Arquivo dentro de `PR 90.014.2025 (3).zip`, no objeto `data/documents/cache/objects/a051615705ef75b277dc89b28dd8aff4db116c6ee6b4b1bb32f1329bb2d8ca57.bin`. |
| Edital da UFSJ, pregão 90014/2026 | `data/check/evidencias-unidades/ufsj-pe-90014-2026.zip`, SHA-256 `393362d9e8b967fa93ff4c00479dcfe4668d8f20a164da460211112b1d9282ba`. |
