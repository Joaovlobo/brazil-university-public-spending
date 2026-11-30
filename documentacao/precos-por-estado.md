# Viabilidade de comparar preços por estado

O mapa atual mostra **a cobertura geográfica** das referências. Ele vincula cada referência à UF da unidade compradora e conta as comparações que usam pelo menos uma referência daquela UF. Assim, uma mesma comparação pode aparecer em mais de um estado. Estão localizados os **2.083 vínculos de referência**, distribuídos em **25 UFs**. [Mapa entregue e metodologia](../docs/next_steps.md#painel-entregue-para-a-disciplina)

## Amostra disponível por produto

A avaliação usou **989 grupos** da comparação externa, mantendo CATMAT, descrição normalizada, ano, dimensão, unidade, embalagem, moeda e tipo de preço. Dentro de cada UF, múltiplos resultados da mesma compra foram resumidos pela mediana. Cada compra teve o mesmo peso na mediana estadual e na mediana geral da amostra.

| Condição em pelo menos duas UFs | Grupos |
|---|---:|
| Pelo menos uma compra por UF | 394 |
| Pelo menos duas compras distintas por UF | 1 |
| Pelo menos três compras distintas por UF | 0 |

O exemplo com duas compras por UF foi **álcool etílico 70% por litro em 2025** (CATMAT 269941). A mediana geral da amostra foi **R$ 5,69/L**. O valor de cada UF continua sensível a qualquer uma das duas compras.

| UF | Compras | Mediana por litro | Diferença da mediana geral |
|---|---:|---:|---:|
| Minas Gerais | 2 | R$ 7,00 | +22,9% |
| Rio Grande do Sul | 2 | R$ 5,16 | −9,4% |

## Uso no painel

Uma visão de preços por UF pode usar a **mediana como padrão** e oferecer a média como opção. A diferença percentual é calculada em relação à mesma estatística na amostra inteira, com uma cor para valores acima e outra para valores abaixo. Para cada UF, mostrar o valor unitário, a diferença, a contagem de compras distintas e as referências utilizadas. Estados com poucos dados recebem indicação de amostra pequena.

Três compras em duas UFs foi um filtro exploratório para avaliar a cobertura. O limiar de exibição ainda precisa ser definido e testado. A [recuperação de comparáveis pela descrição](comparacao-semantica.md) tem como objetivo ampliar a análise geral. O mapa de preços se beneficia dessa expansão quando houver compras comparáveis em mais de uma UF.
