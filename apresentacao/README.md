# Materiais para o vídeo de andamento

Abra **[abrir.html](abrir.html)** no navegador. A apresentação funciona offline e tem quatro telas; avance com as setas do teclado ou os botões. Use o modo de tela cheia do navegador e deixe o [roteiro](roteiro_3_minutos.md) em outra janela para consulta.

O foco é mostrar a tabela obtida, duas visualizações de disparidades e as dificuldades até aqui. Os dados são dos snapshots de 22/11/2026, preparados para a apresentação de 23/11/2026. Os resultados atuais estão na [revisão documental do painel](../documentacao/revisao-documental-painel.md).

## Ordem de exibição

| Tempo | Tela | Ponto principal |
|---|---|---|
| 0:00–1:00 | Tabela e cobertura | Objetivo, 3.246 observações UFC retidas e seis linhas reais da base |
| 1:00–1:55 | UFC e outras universidades | Suporte de extintor e mostarda; preço, quantidade e mediana externa |
| 1:55–2:30 | UFC em anos diferentes | Milho verde e acrilamida; uma observação em cada ano |
| 2:30–3:00 | Dificuldades e próximos passos | Unidades, descrições e amostras; painel como próxima etapa |

Ensaie uma vez com cronômetro. Se faltar tempo, comente só o milho na terceira tela. O gráfico de cobertura é material de apoio; não é necessário abrir outra aba durante a gravação.

## Dados disponíveis

| Arquivo em `dados/` | Conteúdo |
|---|---|
| `base_consolidada_completa.parquet` (arquivo local) | **278.231 linhas e 51 colunas** da base consolidada, com 3.246 observações UFC e 274.985 referências externas. A base integral contém CPFs de fornecedores. |
| [ufc_consolidada.csv](dados/ufc_consolidada.csv) e [Parquet](dados/ufc_consolidada.parquet) | As 3.246 observações UFC, com todas as colunas; recorte da tabela completa |
| [tabela_para_exibir.csv](dados/tabela_para_exibir.csv) | Seis linhas reais com colunas reduzidas e nomes de produtos abreviados; a mesma amostra exibida na primeira tela |
| [comparacoes_entre_universidades.csv](dados/comparacoes_entre_universidades.csv) | Todas as 1.064 comparações externas da análise ampliada |
| [comparacoes_entre_anos.csv](dados/comparacoes_entre_anos.csv) | Todas as 337 comparações entre anos disponíveis da UFC |
| [observacoes_dos_exemplos.csv](dados/observacoes_dos_exemplos.csv) | As 11 observações dos exemplos: seis UFC e cinco referências externas, com campos originais, IDs e origem |
| [cobertura_ufc.csv](dados/cobertura_ufc.csv) | Todo o universo de 7.210 observações UFC, incluindo exclusões e motivos |

Para abrir os CSVs na planilha, escolha **UTF-8**, **vírgula como separador** e **ponto como separador decimal**. Importe CATMAT, IDs de compra/item e fornecedor como texto. Os Parquets preservam os tipos originais, inclusive decimais. A tabela na apresentação HTML usa formatação brasileira para facilitar a leitura.

## Figuras prontas para exibição

- [Cobertura](figuras/01_cobertura.png): figura existente, copiada como apoio para explicar lacunas e exclusões.
- [Comparação entre universidades](figuras/02_entre_universidades.png): preços por universidade e quantidade; linha tracejada indica a mediana externa. Disponível também em [SVG](figuras/02_entre_universidades.svg).
- [Comparação entre anos](figuras/03_entre_anos.png): medianas UFC e quantidades; cada produto tem sua escala e unidade. Disponível também em [SVG](figuras/03_entre_anos.svg).

Os dois gráficos de disparidade foram preparados com a análise ampliada mais recente. Os exemplos foram escolhidos para apresentação a partir do relatório de disparidades; não são uma amostra aleatória nem representam todos os preços da UFC.

## Como interpretar a base

Uma linha representa uma **observação de preço**, não necessariamente uma compra distinta. `price_original` é o preço por unidade de fornecimento de `unit_original`; `quantity` é a quantidade nessa unidade. `price_normalized_exact` é o preço convertido para `base_unit`, preservado como texto decimal. `price_type` distingue preço homologado e preço de pesquisa; nenhum deles informa pagamento.

`role=target` identifica a UFC; `role=reference`, referências externas. `scope` distingue universidades candidatas, hospitais e outros órgãos. **As 274.985 referências da base consolidada não são todas universitárias nem todas homologadas.** A análise ampliada recuperou resultados oficiais do cache em um conjunto separado; suas comparações usam universidades candidatas, mesmo conceito de preço e mesma chave de produto. Por isso, não se deve tentar reproduzir os dois gráficos apenas filtrando a base consolidada. As observações exatas dos exemplos estão copiadas nesta pasta.

`comparison_eligible=true` permite comparação exploratória; não certifica equivalência documental. `quality_flags`, `documentary_status` e `comparison_exclusion_reasons` preservam as limitações. Entre as 3.246 observações UFC retidas, 48 são apenas descritivas e 3.198 podem entrar nos grupos exploratórios. Após exigir descrição utilizável, a análise ampliada parte de 2.748 observações UFC e encontra referências externas para 1.064 delas.

Os 91,26% de retenção usam como denominador as **3.557 observações com preço**. Sobre todo o universo de 7.210 observações, a retenção é de 45,02%. Os valores ausentes não foram preenchidos com zero.

## Origem e reprodução

Os arquivos de entrada permanecem nas pastas originais. A base completa foi recompactada em Parquet com Zstandard, preservando valores, tipos, colunas e ordem. Os CSVs comparativos e de cobertura são cópias idênticas aos snapshots.

[origem_e_verificacao.json](origem_e_verificacao.json) registra caminhos das fontes, hashes SHA-256, contagens e verificações. Para gerar novamente, na raiz do repositório:

```sh
.venv/bin/python apresentacao/gerar_artefatos.py
```

O comando precisa dos snapshots locais e das dependências já instaladas no projeto. A apresentação pronta pode ser copiada com esta pasta e aberta sem servidor, credenciais ou rede. O gerador atualiza os artefatos derivados desta pasta.

Para detalhes do método, consulte [consolidação](../docs/data_consolidation.md) e [disparidades](../docs/price_disparities.md) no repositório. O roteiro desta pasta concentra a gravação nos dados e resultados.
