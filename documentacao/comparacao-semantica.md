# Recuperação de comparáveis pela descrição dos itens

O objetivo é **aumentar o número de observações da UFC que têm pelo menos uma compra comparável**. A busca pode encontrar descrições semelhantes sob CATMATs diferentes. A decisão de usar os preços depende da compatibilidade das especificações.

## Cobertura da comparação atual

| Etapa | Observações da UFC |
|---|---:|
| Elegíveis para grupos exploratórios na consolidação | 3.198 |
| Com descrição utilizável no recorte da avaliação externa | 2.748 |
| Com pelo menos uma referência pelo método atual | 1.064 |
| Com descrição utilizável e sem referência pelo método atual | 1.684 |
| Dessas 1.684, com preço homologado comparável ao conceito das referências disponíveis | 1.666 |

A diferença de **450 observações** entre elegibilidade e descrição utilizável é uma lacuna de texto. Entre as 1.684 com descrição utilizável e sem referência, **18** têm preço da pesquisa de preços. As **21.953 observações universitárias externas** disponíveis para este teste têm preço homologado. As **1.666 observações homologadas sem referência** são o ponto de partida para ampliar a busca por descrição nesse conjunto. [Consolidação](../docs/data_consolidation.md) · [Avaliação de disparidades](../docs/price_disparities.md#universo-método-e-resultados)

## Testes com os dados locais

| Método de busca | Alvos antes sem referência que ganharam candidatos | Alvos já comparados que ganharam candidatos |
|---|---:|---:|
| Descrição normalizada idêntica, permitindo CATMAT diferente | 0 | 0 |
| Descrição semelhante, mantendo classe, ano, moeda, tipo de preço, dimensão, unidade-base, apresentação e conteúdo | 119 | 162 |

A segunda busca gerou **305 pares distintos de descrições e códigos**. Entre as **119 observações que passaram a ter candidatos**, 37 são de saúde e odontologia, 36 de laboratório, 29 de produtos químicos, 13 de alimentos e bebidas e quatro de outros grupos. As 119 observações correspondem a **7,1%** das 1.666 com preço homologado que estavam sem referência. A avaliação de equivalência dos pares permanece pendente.

### Como conferir o teste

O snapshot `data/disparities/6cdcca694e2e4aa4adcd453c770fcba9/` contém `target_observations.parquet`, `reference_observations.parquet` e `university_disparities.parquet`. O teste usa a mesma normalização de descrição da análise atual, as referências com escopo `other_university_candidate` e as chaves físicas e temporais do agrupamento. O teste exato exclui só o CATMAT da chave. [Chaves de agrupamento](../src/public_spending/analysis/mart.py) · [Normalização da descrição](../src/public_spending/analysis/exploration.py)

No teste de similaridade textual, os pares têm CATMATs distintos, a mesma classe e a mesma sequência de números na descrição normalizada. A interseção dividida pela união dos termos deve ser pelo menos **0,75**, e a similaridade da sequência de caracteres calculada por `SequenceMatcher` deve ser pelo menos **0,88**. São parâmetros exploratórios do teste, sujeitos a ajuste após revisar uma amostra. O teste foi lexical. A busca por significado com embeddings ainda precisa ser avaliada nos dados do projeto.

### Caso para testar os filtros de equivalência

| Item | CATMAT | Diâmetro do tubo | Capacidade da estante |
|---|---|---|---|
| UFC, item `1530450590016202500145` | 419963 | Até 15 mm | Até 25 tubos |
| Referência, item `1530460590017202500080` | 419962 | Até 25 mm | Até 15 tubos |

Uma busca preliminar que ignorou a ordem dos termos sugeriu o par, porque as descrições têm as mesmas palavras e números. A capacidade e o diâmetro pertencem a atributos diferentes. Esse par serve como controle para verificar se novas regras reconhecem a diferença.

## Piloto para recuperar itens

1. Gerar candidatos por busca textual e semântica, priorizando alvos com preço homologado e descrição suficiente que ficaram sem referência. Manter os CATMATs originais nos registros de evidência. A busca semântica pode ajudar com abreviações, sinônimos e redações diferentes. [Documentação do Sentence Transformers](https://sbert.net/examples/sentence_transformer/applications/semantic-search/README.html)
2. Conferir os atributos que mudam o preço, como capacidade, massa, volume, embalagem, modelo e escopo de fornecimento. Comparar preços do mesmo conceito e aplicar critérios compatíveis de período e quantidade. Usar os preços após a decisão de equivalência para evitar que um valor extremo influencie a seleção.
3. Registrar a decisão por par, com os IDs das compras e dos itens, as descrições, os atributos equivalentes ou divergentes e os documentos consultados. Priorizar a avaliação inicial de materiais de laboratório e alimentos com especificações explícitas. Para serviços, usar escopo, unidade e CATSER quando disponível. [Cobertura dos itens sem CATMAT](cobertura-e-itens-sem-catmat.md#resultado-da-triagem)
4. Medir o ganho em **alvos com comparáveis aprovados**, **compras de referência distintas por alvo** e **taxa de aprovação dos pares revisados**. A contagem de candidatos é uma medida intermediária. O ganho principal é recuperar comparações para a análise geral.
