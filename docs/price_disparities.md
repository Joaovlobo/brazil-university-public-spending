# Relatório inicial — análise das disparidades de preço

**22/11/2026.** Snapshot: `data/disparities/6cdcca694e2e4aa4adcd453c770fcba9/`. Esta entrega responde à comparação entre anos da UFC e entre a UFC e outras universidades. Os percentuais são diferenças nominais observadas, não percentuais de superfaturamento comprovado.

**Revisado para publicação em 23/11/2026.** Este é o relatório inicial das análises exploratórias, com resultados, método, limites e comandos de reprodução. As tabelas deste documento e a evidência JSON são versionadas e podem ser consultadas no GitHub; os snapshots completos em `data/` permanecem locais.

Os números abaixo descrevem o snapshot inicial de 2023 a 2025. Os resultados do painel ampliado após a revisão documental de unidade e a triagem de escala estão no relatório posterior. [Auditoria de unidade e escala](../documentacao/auditoria-escala-precos.md)

## Síntese inicial

A avaliação encontrou diferenças expressivas em preços cadastrados, mas também extremos associados a possíveis conflitos de unidade, embalagem ou modelo. Para uma primeira conferência, destacam-se o suporte para extintor (**652,04% acima da mediana externa**), a mostarda de 200 g (**302,96%**) e o açúcar demerara de 1 kg em 2023 (**214,14%**), com comparadores de quantidade próxima à da UFC.

Na própria UFC, os exemplos descritos incluem aumentos nominais de **887,65% no milho verde**, **450,79% no café solúvel** e **347,37% na acrilamida**, entre os anos indicados nas tabelas. São observações específicas, sem controle de inflação, marca, sazonalidade ou entrega. Os resultados orientam investigação e visualização; não comprovam superfaturamento.

## Universo, método e resultados

O relatório visual anterior escolhia produtos por cobertura, não pelo maior desvio de preço. Esta avaliação ordena as diferenças, sem limitar a análise aos seis produtos das figuras.

Foram examinados todos os **37.528 resultados oficiais já preservados no cache**, com seus itens e cadastros, sem consultas à rede. Restaram 35.603 observações oficiais com controles básicos satisfeitos; **21.953** são de instituições universitárias candidatas, separadas de hospitais e demais órgãos. As pendências documentais conhecidas continuam excluídas. Não se renomearam preços da pesquisa como homologados.

| Resultado | Contagem |
|---|---:|
| Observações UFC descritas e elegíveis para a análise | 2.748 |
| Alvos com comparadores universitários de mesma descrição/chave | 1.064 |
| Alvos acima da mediana externa | 481 |
| Alvos mais de 100% acima da mediana externa | 120 |
| Alvos com ao menos três referências e duas instituições | 216 |
| Comparações entre anos disponíveis da própria UFC | 337 |
| Comparações entre anos com aumento da mediana UFC | 133 |

Os números contam observações ou comparações, não produtos únicos nem compras únicas. O cache tem seleção dirigida pelo piloto anterior; não é um censo de compras universitárias. Três referências e duas instituições são um filtro descritivo de apresentação, sem garantia de suficiência estatística ou equivalência contratual.

Para comparação externa, foram mantidos CATMAT, descrição normalizada, ano do preço, dimensão, unidade-base, apresentação/conteúdo, conceito de preço e moeda. Média e mediana usam preços por observação, sem ponderar pela quantidade; os arquivos informam compras, instituições e fornecedores distintos. Os preços de referência são apresentados na mesma unidade de fornecimento da observação UFC.

Entre anos, mantém-se a mesma chave de produto, exceto pelo ano. Comparam-se medianas de anos consecutivos disponíveis: por exemplo, 2023–2025 quando não há 2024. Os valores de cada ano podem ter uma única observação. Não há correção monetária; sazonalidade, quantidade, marca e entrega não foram controladas como causas do preço.

**Fórmula:** `diferença (%) = 100 × (preço UFC / referência − 1)`. Para a evolução interna, substituir o numerador pela mediana do ano posterior e a referência pela mediana do ano anterior. Cálculo com Decimal e precisão 50; arredondamento apenas na apresentação.

## Casos que merecem investigação prioritária

Os casos abaixo não apresentam, nos campos examinados, os conflitos explícitos de embalagem/modelo dos extremos discutidos adiante. Continuam sendo candidatos, sem certificação documental geral.

| Produto / CATMAT | Ano do preço | Preço UFC | Média externa | Mediana externa | Acima da média | Acima da mediana | Registros / universidades |
|---|---:|---:|---:|---:|---:|---:|---:|
| Carbonato de sódio P.A., 414450, por grama | 2025 | R$ 0,60 | R$ 0,05 | R$ 0,05 | +1.100,00% | +1.100,00% | 1 / 1 |
| Kit de escovas para autoclave, 346433, por conjunto | 2024 | R$ 400,00 | R$ 52,55 | R$ 52,55 | +661,18% | +661,18% | 1 / 1 |
| Suporte de parede para extintor, 476678, por unidade | 2025 | R$ 36,85 | R$ 4,90 | R$ 4,90 | +652,04% | +652,04% | 2 / 2 |
| Seladora de embalagens, 369041, por unidade | 2025 | R$ 7.250,00 | R$ 1.115,00 | R$ 1.115,00 | +550,22% | +550,22% | 1 / 1 |
| Farinha de milho flocada, 459017, embalagem de 500 g | 2023 | R$ 7,99 | R$ 1,485 | R$ 1,485 | +438,05% | +438,05% | 2 / 2 |
| Mostarda, 459667, embalagem de 200 g | 2025 | R$ 14,99 | R$ 3,3533 | R$ 3,72 | +347,02% | +302,96% | 3 / 3 |
| Açúcar demerara, 463992, embalagem de 1 kg | 2023 | R$ 21,99 | R$ 6,70 | R$ 7,00 | +228,21% | +214,14% | 3 / 2 |
| Linguiça calabresa, 447702, por kg | 2023 | R$ 56,50 | R$ 18,7675 | R$ 18,09 | +201,05% | +212,33% | 4 / 3 |

Média e mediana coincidem quando há uma ou duas observações. Um único registro externo não estabelece preço de mercado. Para os equipamentos, conferir marca, modelo, conjunto de acessórios e condições antes de interpretar a diferença.

Os exemplos mais úteis para uma primeira conferência são:

- **Suporte para extintor:** a UFC comprou 50 unidades a R$ 36,85; a Unifei comprou 50 a R$ 4,80 e a UFRGS, 800 a R$ 5,00. Há um comparador com a mesma quantidade da UFC. A diferença contra a mediana é 652,04%, cerca de 7,52 vezes o preço de referência. Item UFC: `1530450590007202500021`.
- **Mostarda:** a UFC comprou três embalagens de 200 g a R$ 14,99. As referências são UFAL, R$ 2,14 (800 unidades); UFAC, R$ 4,20 (1.848 unidades); e UFPel, R$ 3,72 (**quatro unidades**). O comparador UFPel tem escala próxima; a diferença de 302,96% não decorre apenas de comparar três embalagens com um lote de milhares. Item UFC: `1530450600218202500307`.
- **Açúcar demerara em 2023:** a UFC comprou cinco embalagens de 1 kg. A amostra externa contém quantidades de 2, 6 e 30 embalagens. A diferença de 214,14% contra a mediana também merece conferência sem atribuir todo o resultado à escala. Item UFC: `1530450600026202300091`.
- **Farinha de milho:** a UFC comprou dez embalagens; UFAL e UFRN compraram 30.000 e 26.800. O salto de 438,05% precisa ser lido com essa diferença de escala. Item UFC: `1530450600026202300128`.

### Maiores diferenças com pelo menos três referências e duas universidades

| Produto | Ano | UFC | Média externa | Mediana externa | Δ média | Δ mediana | Registros / universidades |
|---|---:|---:|---:|---:|---:|---:|---:|
| Mostarda, 200 g | 2025 | R$ 14,99 | R$ 3,3533 | R$ 3,72 | +347,02% | +302,96% | 3 / 3 |
| Açúcar demerara, 1 kg | 2023 | R$ 21,99 | R$ 6,70 | R$ 7,00 | +228,21% | +214,14% | 3 / 2 |
| Linguiça calabresa, kg | 2023 | R$ 56,50 | R$ 18,7675 | R$ 18,09 | +201,05% | +212,33% | 4 / 3 |
| Tomate salada, kg | 2023 | R$ 9,60 | R$ 5,64 | R$ 3,95 | +70,21% | +143,04% | 3 / 2 |
| Mangueira de hidrante, 15 m | 2025 | R$ 804,20 | R$ 326,5867 | R$ 345,00 | +146,24% | +133,10% | 3 / 2 |
| Orégano desidratado, kg | 2025 | R$ 63,48 | R$ 848,9667 | R$ 27,40 | −92,52% | +131,68% | 3 / 3 |

O orégano ilustra a sensibilidade à medida: um comparador extremo eleva a média; a UFC aparece abaixo dela e acima da mediana. Nenhum desses preços foi apagado por ser alto. A composição e a qualidade das referências precisam acompanhar a porcentagem.

## A própria UFC em anos diferentes

Excluindo os extremos com alertas de apresentação discutidos na seção seguinte, destacam-se estes aumentos nominais:

| Produto / CATMAT | Unidade de comparação | Período | Mediana anterior | Mediana posterior | Aumento |
|---|---|---|---:|---:|---:|
| Milho verde in natura, 463797 | kg | 2023 → 2025 | R$ 1,70 | R$ 16,79 | +887,65% |
| Café solúvel granulado, 463568 | sachê de 50 g | 2023 → 2025 | R$ 16,99 | R$ 93,58 | +450,79% |
| Acrilamida P.A. para eletroforese, 407584 | grama | 2024 → 2025 | R$ 0,19 | R$ 0,85 | +347,37% |
| Amendoim torrado sem casca/sem sal, 389763 | pacote de 1 kg | 2023 → 2025 | R$ 29,90 | R$ 127,68 | +327,02% |
| Pimenta de cheiro, 463923 | kg | 2023 → 2025 | R$ 9,40 | R$ 37,08 | +294,47% |
| Cogumelo shiitake, 463786 | kg | 2023 → 2025 | R$ 18,20 | R$ 70,44 | +287,03% |

Cada linha tem uma observação em cada ano. Não são médias de todas as compras anuais da UFC. Quantidades anteriores/posteriores: milho, 12/19 kg; café, 2/12 sachês; acrilamida, 2.500/4.500 g; amendoim, 1/5 pacotes; pimenta, 2/3 kg; shiitake, 15/16 kg. As variações não foram ajustadas por inflação, marca, sazonalidade ou frete.

Também há reduções: entre 2023 e 2025, a mostarda caiu 28,59%, o açúcar demerara 62,85% e a linguiça calabresa 47,96% na UFC. Um preço ainda acima da amostra externa não significa necessariamente que ele tenha aumentado dentro da universidade.

## Extremos numéricos que não devem ser tratados diretamente como superfaturamento

### Entre universidades

| Produto | Ano | Preço UFC registrado | Mediana externa registrada | Diferença bruta | Alerta |
|---|---:|---:|---:|---:|---|
| Caseína, 415455 | 2025 | R$ 239,00/g | R$ 0,43/g | +55.481,40% | A UFC registra apenas 4 g; suspeita de preço de frasco informado por grama, sem confirmação documental |
| Alginato tipo I, 428490 | 2025 | R$ 32,00/g | R$ 0,09/g | +35.455,56% | UFC: quantidade 178; referência: 75.000 g. Forte alerta de pacote versus grama |
| Potenciostato, 246219 | 2025 | R$ 54.000,00/un | R$ 257,15/un | +20.899,42% | Campo de marca/modelo UFC: `µStat-i 400s`; referência: `FOR-3508`; equivalência não demonstrada |
| Manequim didático para RCP, 482417 | 2025 | R$ 177.000,00/un | R$ 2.429,00/un | +7.186,95% | UFC: `RESUSCI ANNE SIMULAT`; referência: `Laerdal`, sem o mesmo modelo demonstrado |
| Fonte de alimentação, 617031 | 2025 | R$ 650,00/un | R$ 17,985/un | +3.514,12% | O catálogo diz ATX 300 W; uma referência está identificada como `Fonte raspberry pi4` |

Esses são os maiores percentuais brutos, mas não os indícios mais seguros. CATMAT e descrição de catálogo repetidos não eliminam conflitos de produto, modelo ou unidade efetivamente cotada. Os registros permanecem nos rankings brutos para rastreabilidade; não houve correção automática de preço ou embalagem.

### Entre anos da UFC

- **Manitol: +91.566,67% (2024–2025).** Em 2024, a unidade cadastrada é quilograma, com R$ 0,12/kg; em 2025, grama, com R$ 0,11/g. A conversão é matematicamente correta para os campos fornecidos, mas o resultado depende da confiabilidade dessa mudança de unidade. Não assumir que o cadastro anterior esteja correto ou corrigi-lo sem fonte.
- **Caseína: +46.762,75% (2024–2025).** R$ 0,51/g para R$ 239,00/g, com quantidade de 3.500 para 4. A apresentação efetiva precisa ser conferida.
- **Fio de sutura: +2.084,05% (2024–2025).** R$ 1,63 para R$ 35,60, ambos cadastrados por unidade. O campo de marca/modelo de 2025 contém `Fio Seda 3.0 c/24`; em 2024, `Fio Seda 3-0 Unidade`. **Se** R$ 35,60 for preço da caixa com 24, o preço por fio seria R$ 1,4833, aproximadamente **9,00% menor**, não 2.084% maior. É uma hipótese de apresentação, não uma conversão aplicada à base.

## Sensibilidade do exemplo anterior de hidróxido de cálcio

O gráfico inicial usava a UFC a R$ 2,95/g e uma referência UFFS a R$ 0,09/g: diferença de +3.177,78%. O cache completo acrescenta a UFAL a R$ 14,71/g; a mediana passa a R$ 7,40/g e a UFC fica **60,14% abaixo** dela. A amostra muda de uma para duas referências.

Isso não valida nenhum dos dois comparadores como equivalente em apresentação ou uso. Demonstra que uma conclusão apoiada em um único preço pode inverter com a ampliação do conjunto. O caso não sustenta, nesta etapa, afirmação de superfaturamento.

## Reprodução e arquivos

```sh
uv run python scripts/assess_price_disparities.py \
  --consolidated data/consolidated/7ddaf3a2a0f244e9aad3f8c6e09fc451 \
  --enrichment data/enrichment/0a1c9550d1b7451a968f95d21f628e38
```

O comando é offline e gera um novo snapshot em `data/disparities/`. As entradas originais permanecem intactas. A avaliação produz:

| Arquivo | Conteúdo |
|---|---|
| `university_disparities.csv` / `.parquet` | Todos os 1.064 alvos comparados, média, mediana, porcentagens, quantidades e composição da amostra |
| `historical_disparities.csv` / `.parquet` | As 337 comparações de medianas anuais e respectivas quantidades, marcas e unidades |
| `comparison_membership.csv` / `.parquet` | IDs de todos os membros das comparações |
| `reference_observations.parquet` | As 35.603 observações oficiais recuperadas do cache, com origem e unidade |
| `target_observations.parquet` | As 2.748 observações UFC descritas usadas na busca |
| `summary.json`, `disparity_manifest.json` | Contagens, política, hashes de entradas/saídas e código |

As colunas `*_exact` são texto decimal para preservar precisão, inclusive em médias e percentuais periódicos. O ano é o do resultado/preço; o identificador da compra pode conter outro ano. A [evidência versionada](evidence/price-disparities-20261122.json) registra a integridade e os casos examinados. Verificações de código: **168 testes aprovados e um live ignorado**, Ruff e mypy aprovados.
