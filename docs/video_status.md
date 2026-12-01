# Roteiro do vídeo de status — aproximadamente 3 minutos

**Situação em 23/11/2026.** Apresentação para a disciplina de Visualização de Dados. A coleta, a consolidação e a primeira análise exploratória estão entregues; o painel interativo é a próxima etapa.

As falas em citação formam o roteiro principal. Os demais trechos são orientações para preparar a gravação. Reserve as trocas de tela dentro dos tempos indicados e faça um ensaio com cronômetro.

## Sequência de gravação

| Tempo | Assunto | Tela sugerida |
|---|---|---|
| 0:00–0:20 | Objetivo e recorte | Início do [README](../README.md) |
| 0:20–0:50 | O que já foi entregue | [Gráfico de cobertura](figures/exploration-20261122/01_coverage.png) |
| 0:50–1:25 | Dificuldades e decisões | Manter a cobertura; opcionalmente trocar para o [gráfico de comparadores](figures/exploration-20261122/03_availability.png) |
| 1:25–1:50 | Um trecho de código | Função `percent`, em [disparities.py](../src/public_spending/analysis/disparities.py) |
| 1:50–2:40 | Resultados iniciais | Tabelas de casos e de evolução anual do [relatório inicial](price_disparities.md) |
| 2:40–3:00 | Próximos passos | Seção “Dashboard e apresentação” de [next_steps.md](next_steps.md) |

## Falas sugeridas

### 0:00–0:20 — Objetivo

> O projeto analisa preços unitários de compras da UFC entre 2023 e 2025, começando por uma unidade administrativa. Quero visualizar diferenças entre compras da própria universidade em anos distintos e comparar com outras universidades, identificando casos que merecem investigação.

### 0:20–0:50 — Andamento atual

> A coleta e a consolidação estão concluídas para o recorte definido. O universo tem 7.210 observações da UFC, e 3.246 passaram pelos critérios básicos para análise. Isso corresponde a cerca de 91% das observações que tinham preço. Já gerei seis gráficos, tabelas e um relatório inicial. O código, os relatórios e as figuras estão publicados no GitHub.

**Ao mostrar a cobertura:** a barra “Sem data” mantém visíveis os casos sem preço; os resultados em 2026 ficam fora do recorte analítico. Cada observação representa um registro de preço, não necessariamente uma compra distinta.

### 0:50–1:25 — Dificuldades e decisões

> A principal dificuldade foi tornar os preços comparáveis. As fontes têm formatos diferentes, descrições incompletas e unidades como grama, quilograma ou caixa. Um mesmo código de catálogo também pode reunir modelos diferentes. Além disso, preço homologado e preço de pesquisa precisam ficar separados. Para manter o foco da disciplina, preservei as limitações e excluí os casos problemáticos localmente, sem bloquear o restante. Também reutilizei respostas já armazenadas, reduzindo a dependência de novas consultas às APIs.

### 1:25–1:50 — Código

> No código, a comparação agrupa registros pelo produto, unidade, apresentação e conceito de preço. Esta função calcula quanto o preço está acima ou abaixo da referência, usando números decimais. Em outras funções calculo média e mediana e preservo a quantidade de comparadores e instituições. A versão atual passou em 168 testes automatizados.

### 1:50–2:40 — Resultados iniciais

> A análise ampliada conseguiu comparar 1.064 observações da UFC com outras universidades e fazer 337 comparações entre anos. Um exemplo é o suporte para extintor: R$ 36,85 na UFC contra mediana de R$ 4,90, diferença de aproximadamente 652%. Há uma referência com a mesma quantidade comprada. Na mostarda, a diferença é de aproximadamente 303%. Dentro da UFC, uma observação de milho verde passa de R$ 1,70 para R$ 16,79 por quilo entre 2023 e 2025. São diferenças exploratórias: amostras pequenas, modelos e embalagens ainda exigem atenção antes de interpretar as causas.

### 2:40–3:00 — Próximos passos

> Agora o foco é transformar esses resultados em um painel interativo, com filtros de ano, produto e instituição. Quero mostrar preços junto com quantidades, tamanho da amostra e fontes, permitindo entender as diferenças. Também vou selecionar os casos mais consistentes para a narrativa e as visualizações finais da disciplina.

## Código para deixar aberto no editor

**Trecho principal: `percent`, em [analysis/disparities.py](../src/public_spending/analysis/disparities.py), próximo à linha 40.** Use a busca por `def percent` e aumente o zoom. Este é o único trecho que precisa aparecer no roteiro de três minutos:

```python
def percent(price: Decimal, baseline: Decimal) -> Decimal:
    if not price.is_finite() or not baseline.is_finite() or baseline <= 0:
        raise ValueError("Base da comparação deve ser positiva e finita")
    with localcontext() as context:
        context.prec = 50
        return (price / baseline - 1) * 100
```

Explique em uma frase: “Divido o preço da UFC pela referência, subtraio um e multiplico por cem; uma referência de R$ 100 e um preço de R$ 150 resultam em 50% de diferença.”

Se preferir demonstrar a formação dos grupos, substitua esse trecho por `product_key`, em [analysis/exploration.py](../src/public_spending/analysis/exploration.py), próximo à linha 117. As chaves estão em `GROUP_KEYS`, em [analysis/mart.py](../src/public_spending/analysis/mart.py): CATMAT, ano, dimensão, unidade-base, apresentação, conteúdo, tipo de preço e moeda; a função acrescenta a descrição normalizada.

Para responder a perguntas depois do vídeo, os outros pontos úteis são:

| Função | O que demonstra |
|---|---|
| `classify`, em [consolidation.py](../src/public_spending/analysis/consolidation.py) | Critérios de inclusão e motivos de exclusão registrados por observação |
| `compare_universities`, em [disparities.py](../src/public_spending/analysis/disparities.py) | Média, mediana, diferenças e tamanho da amostra externa |
| `compare_years`, em [disparities.py](../src/public_spending/analysis/disparities.py) | Comparação de medianas entre anos disponíveis, mantendo produto e unidade |

## Imagens e resultados para mostrar

**Imagem principal: cobertura da base.** Mostra o andamento e deixa as lacunas visíveis.

![Cobertura das observações UFC por ano e estado de inclusão](figures/exploration-20261122/01_coverage.png)

**Imagem opcional: disponibilidade de comparadores.** Ajuda a explicar por que encontrar o mesmo código de produto não resolve diferenças entre conceitos de preço. Esta figura pertence à exploração inicial, anterior à ampliação das referências usada no ranking de disparidades.

![Disponibilidade de candidatos universitários por ano e conceito de preço](figures/exploration-20261122/03_availability.png)

**Tela de resultados: use o [relatório inicial](price_disparities.md), com zoom na tabela “Casos que merecem investigação prioritária”.** Deixe estes dois exemplos visíveis:

| Exemplo | UFC | Mediana externa | Diferença | Amostra externa |
|---|---:|---:|---:|---|
| Suporte de extintor, unidade, 2025 | R$ 36,85 | R$ 4,90 | +652,04% | 2 registros de 2 universidades |
| Mostarda, embalagem de 200 g, 2025 | R$ 14,99 | R$ 3,72 | +302,96% | 3 registros de 3 universidades |

Para a comparação interna, localize a tabela “A própria UFC em anos diferentes”: milho verde, R$ 1,70/kg em 2023 e R$ 16,79/kg em 2025, **+887,65%**, com uma observação em cada ano. Os valores são nominais e não foram ajustados pela inflação.

As seis figuras anteriores estão em [docs/figures/exploration-20261122](figures/exploration-20261122/). Os painéis de preços em `04_prices.png` usam uma seleção inicial por cobertura, não o ranking completo. O exemplo de hidróxido de cálcio mudou de interpretação após a ampliação da amostra; para os maiores desvios atuais, use as tabelas do relatório de disparidades.

## Preparação rápida

- Deixe quatro abas abertas: README, gráfico de cobertura, código e relatório de disparidades. Abra o roteiro de próximos passos para o fechamento, se houver tempo.
- Use zoom que permita ler o código e os valores; enquadre somente o gráfico ou a tabela que está comentando.
- Selecione uma imagem principal e os dois exemplos. A explicação dos resultados ocupa mais tempo que a navegação pelo repositório.
- Use as expressões “disparidade de preço”, “resultado exploratório” e “caso para investigação”. A apresentação registra andamento e hipóteses, sem afirmar superfaturamento comprovado.
- Ao mencionar 91%, mantenha o denominador: observações **com preço**, não todo o universo coletado.
- Apresente o dashboard como próxima entrega: o que já existe é o relatório HTML offline, as figuras e as tabelas.
- Ensaie uma vez. Se ultrapassar três minutos, retire a imagem opcional e encurte a explicação do código; preserve objetivo, andamento, uma dificuldade, um resultado e próximo passo.
