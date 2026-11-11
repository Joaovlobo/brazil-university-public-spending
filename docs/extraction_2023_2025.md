# Extração 2023–2025 — resultado final

Execução `90370d170cad49e5830ff1867a45ab37`; estado **complete**. Início 2026-11-10T00:07:40.444180+00:00; fim da coleta HTTP 2026-11-10T01:09:59.929959+00:00; relatório verificado 2026-11-10T01:11:39.779338+00:00. Os horários incluem fuso UTC. Reprocessamento final usa a maior data de atualização da fonte para selecionar versões.

Objetivo: preparar a identificação de anomalias de preços de itens adquiridos pela UFC, incluindo comparação com outras universidades. A extração está concluída **no recorte de publicação/ano do aviso e UASG definidos**, não é um censo de todas as homologações ou UASGs da UFC. Nenhuma conclusão sobre desvio de verba foi produzida.

## Escopo e execução

- UASG 153045, órgão cadastral 26233, datas inclusivas 2023-01-01 a 2025-12-31. Todas as categorias preservadas.
- Descoberta paginada moderna e legada; itens/resultados por identificador oficial.
- 3.002 CATMATs identificados; 2.533 selecionados para referências: materiais com preço homologado ativo e materiais legados cujo preço precisava de recuperação. Códigos de itens não adquiridos continuam preservados no conjunto de itens.
- Referências: CATMAT exato, esfera federal e os três anos completos. Sem varejo e sem equiparar produtos por PDM.
- 3.997 consultas concluídas e confrontadas com totalRegistros. 4.174 respostas/páginas brutas com SHA-256 conferido. Nenhuma divergência de UASG, identificador da compra, filtro CATMAT, esfera ou data de referência.
- 23 testes passaram; um teste de rede opt-in ficou desabilitado na suíte padrão. Ruff e mypy passaram. A própria extração valida as rotas com dados reais.

## Quantidades após deduplicação

| Recurso | Registros |
|---|---:|
| uasg | 1 |
| purchases | 494 |
| legacy_purchases | 159 |
| direct_purchases | 94 |
| items | 6.067 |
| results | 3.961 |
| pncp | 6 |
| legacy_items | 1.070 |
| direct_items | 57 |
| catalog | 276 |
| references | 283.084 |

São **618 IDs de compra distintos** e 7.194 itens distintos entre as rotas de itens; compras modernas, legadas e diretas se sobrepõem e não devem ser somadas. Resultados representam homologações/fornecedores, não novos itens.

Os 283.120 registros de referência recebidos em 2.704 páginas deram origem a **283.084 observações distintas**. Dentre os candidatos com campos básicos válidos, há **41.459 observações de outras universidades**, identificadas pelo nome oficial do órgão (66 órgãos). Outra unidade da UFC não é classificada como outra instituição. O indicador textual de universidade não reclassifica EBSERH automaticamente.

## Cobertura da próxima etapa

- 6.161 itens de material possuem CATMAT; outros 15 itens marcados como material não possuem esse código.
- 3.256 itens possuem preço unitário positivo observado com data dentro de 2023–2025.
- 3.161 itens com preço/quantidade/unidade disponíveis possuem candidatos de outras instituições do mesmo CATMAT e ano.
- **2.548 itens** possuem candidatos de outras universidades do mesmo CATMAT e ano.
- 6 códigos consultados não tiveram candidato federal com os campos básicos válidos; 314 não tiveram candidato de outra universidade. As listas estão no relatório de prontidão.
- Esses números demonstram disponibilidade para iniciar pareamento e validação; não certificam equivalência de marca/modelo, especificações, unidade/capacidade, escala, frete ou condição de fornecimento. Não foi calculado preço padrão nem classificada anomalia.

### Itens por ano de publicação da compra

| Ano | Itens de todas as categorias |
|---|---:|
| 2023 | 1638 |
| 2024 | 1808 |
| 2025 | 3708 |
| unknown | 40 |

Datas de resultado são independentes: há 754 observações datadas em 2023, 751 em 2024, 1.764 em 2025 e 288 em 2026. As últimas permanecem preservadas e marcadas fora do período de resultado. Também existem observações sem data de resultado; nenhuma data de publicação foi reutilizada como homologação.

## Qualidade e limitações efetivas

- Nenhum registro rejeitado pelas validações nesta execução. Registros incompletos foram mantidos e sinalizados.
- Duplicações: 97 em itens modernos, 202 em itens legados, 13 em itens diretos e 36 em referências. Versões distintas: 202 ocorrências legadas e duas referências; os brutos estão preservados e a seleção usa atualização da fonte quando comparável.
- 77 registros do recurso de compras diretas não possuem data de publicação; o ano do aviso permanece conhecido. Isso não prova pertinência exata por publicação.
- 152 registros brutos de referência não informam unidade; foram preservados e não entram nos candidatos com campos básicos completos.
- Um resultado não possui item correspondente nas respostas de itens. Foi preservado em results e não associado a produto por descrição ou aproximação.
- Preços legados estimados têm semântica unitário/total ambígua: não foram convertidos em preços de compra. Preço praticado recuperado pelo mesmo ID de item/compra/CATMAT tem origem explícita.
- Itens sem preço positivo dentro do intervalo incluem ausência de resultado, situações sem aquisição e resultados fora do período; não são automaticamente compras realizadas com preço faltante.
- Categorias de origem podem estar incorretas e não foram usadas para excluir ingestão. Marca/modelo e especificações estruturadas não são uniformes.
- PNCP respondeu HTTP 429: novas consultas complementares suspensas; seis respostas previamente obtidas foram preservadas e vinculadas. Compras.gov.br permaneceu a fonte principal de compras/itens/resultados.
- Portal da Transparência: credencial não configurada e vínculo financeiro não validado. Nenhum empenho, pagamento ou desvio foi inferido dos preços.

## Arquivos e comandos

- Dados locais: `data/ufc-2023-2025/`; respostas em `raw/`, estado/checkpoints em `state.sqlite`.
- Tabelas: `processed/90370d170cad49e5830ff1867a45ab37/`; a tabela para a próxima etapa é `target_price_observations.parquet` (6.177 linhas, incluindo registros sem preço ou fora do intervalo, devidamente indicados).
- Relatórios: `reports/90370d170cad49e5830ff1867a45ab37.json`, `*-readiness.json`, `*-integrity.json`, `*-quarantine.json` e `*-plan.json`.
- Evidências versionadas: [qualidade](evidence/quality-2023-2025.json), [prontidão](evidence/readiness-2023-2025.json), [integridade](evidence/integrity-2023-2025.json).

```sh
uv sync
OUTPUT_DIR=data/ufc-2023-2025 uv run public-spending report --run-id 90370d170cad49e5830ff1867a45ab37
uv run python scripts/verify_collection.py data/ufc-2023-2025 --run-id 90370d170cad49e5830ff1867a45ab37
uv run pytest -q
```

As amostras de 2023/2025 descritas em validation_results.md são histórico da validação inicial. Este relatório substitui a declaração anterior de que a extração integral do recorte ainda estava pendente. A próxima etapa é validar equivalência e definir a referência estatística para o subconjunto com cobertura.
