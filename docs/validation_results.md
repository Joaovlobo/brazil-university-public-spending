> Histórico da validação inicial. A extração ampliada de 2023–2025 foi posteriormente concluída; veja [resultado final](extraction_2023_2025.md).

# Validação efetiva — 2026-11-09

Implementação e duas amostras reais concluídas. **A coleta integral de 2023 até 2026-11-09 não foi executada e não é declarada concluída.** As duas execuções abaixo são `partial` por desenho (`sample`), mesmo sem erro HTTP final. Sem dados financeiros autenticados.

## Fontes oficiais

- Compras: https://dadosabertos.compras.gov.br/v3/api-docs e https://dadosabertos.compras.gov.br/swagger-ui/index.html.
- PNCP: https://pncp.gov.br/api/consulta/v3/api-docs.
- Transparência (somente contrato da API): https://api.portaldatransparencia.gov.br/v3/api-docs.

Os contratos e respostas exploratórias estão em `docs/evidence/`; inventário em `docs/api_inventory.md`. As respostas exploratórias não se somam às contagens da pipeline.

## Contagens após deduplicação por recurso

| Recurso | Amostra 2023 | Amostra 2025 |
|---|---:|---:|
| uasg | 1 | 1 |
| purchases | 10 | 10 |
| legacy_purchases | 10 | 10 |
| direct_purchases | 10 | 3 |
| items | 79 | 1049 |
| legacy_items | 72 | 0 |
| direct_items | 10 | 0 |
| results | 65 | 129 |
| references | 10 | 10 |
| catalog | 1 | 1 |
| pncp | 10 | 10 |

**Não somar as linhas de compras:** legado e moderno podem representar a mesma compra. Em 2025 são 13 IDs de compra distintos (10 compartilhados entre moderno/legado + 3 diretas); em 2023 são 30. Resultados representam homologações/fornecedores, não novos itens. Referências incluem a própria UASG quando retornada.

## Execução 2023

- ID: `92ca8e39909840fa8b2a8937d5bae54a`; início 2026-11-09T21:56:59.559660+00:00; fim 2026-11-09T21:57:00.262688+00:00.
- Janela configurada: 2023-01-01 a 2023-12-31; UASG 153045; modalidade moderna efetiva 5; primeira página por descoberta; um CATMAT para referências.
- 56 respostas/páginas registradas; 10 vínculos exatos de controle PNCP; 0 rejeitados.
- Ressalvas: `{"publication_missing_year_filter_only": 8, "legacy_price_semantics_unverified": 82}`.
- Duplicatas: `{}`; versões conflitantes: `{}`.
- 10 referências da amostra pertencem a UASGs diferentes da UFC.
- Relatório completo versionado: [quality-2023.json](evidence/quality-2023.json); brutos/Parquet locais: `data/sample-2023/`.

- items: quantity 79/79, unit_original 79/79, estimated_unit_price 79/79, catmat 33/79, pdm 33/79.
- results: quantity 65/65, homologated_unit_price 65/65.
- references: quantity 10/10, unit_original 10/10, reference_unit_price 10/10.

## Execução 2025

- ID: `8e730e855df84d0e9336dd17021b1cc9`; início 2026-11-09T21:55:01.840031+00:00; fim 2026-11-09T21:55:02.459804+00:00.
- Janela configurada: 2025-01-01 a 2025-12-31; UASG 153045; modalidade moderna efetiva 5; primeira página por descoberta; um CATMAT para referências.
- 49 respostas/páginas registradas; 10 vínculos exatos de controle PNCP; 0 rejeitados.
- Ressalvas: `{"publication_missing_year_filter_only": 3}`.
- Duplicatas: `{"items": 1}`; versões conflitantes: `{}`.
- 9 referências da amostra pertencem a UASGs diferentes da UFC.
- Relatório completo versionado: [quality-2025.json](evidence/quality-2025.json); brutos/Parquet locais: `data/sample/`.

- items: quantity 1049/1049, unit_original 1049/1049, estimated_unit_price 1049/1049, catmat 1040/1049, pdm 1040/1049.
- results: quantity 129/129, homologated_unit_price 129/129.
- references: quantity 10/10, unit_original 10/10, reference_unit_price 10/10.

## Testes executados

- `.venv/bin/pytest -q` (equivalente a `uv run pytest -q`): 18 passaram; um teste de rede desabilitado por padrão.
- `RUN_LIVE_TESTS=1 .venv/bin/pytest tests/test_live.py -q -s --basetemp=data/live-test`: 1 passou, API real, 25 observações do CATMAT 17302, 3 páginas, retomada idêntica sem novas chamadas. Esse teste é separado e sobrepõe referências da amostra; não somar contagens.
- `.venv/bin/ruff check src tests` e `.venv/bin/mypy src`: passaram.
- Reexecução das amostras com a mesma configuração: respostas reaproveitadas integralmente; contagens mantidas. Testes automatizados também cobrem refresh com preservação histórica, interrupção após primeira página, 429/503/400, paginação repetida/truncada, quarentena e associação PNCP.

## Problemas e campos indisponíveis

Uma duplicata idêntica em itens modernos de 2025, preservada no bruto e contada no relatório. Nenhum registro inválido foi rejeitado nessas amostras. Preços legados `valor_estimado`, `vr_estimado` e `vr_estimado_item` têm semântica unitário/total insuficiente no contrato: preservados sem mapeamento financeiro presumido. Em 2025 os endpoints legados de itens retornaram listas vazias para compras modernas; isso não comprova ausência de itens, recuperados pela rota moderna.

Datas de publicação ausentes em compras diretas: filtro por ano do aviso é conhecido, mas não permite afirmar pertinência exata ao período de publicação. A API usa código de órgão diferente entre cadastro UASG e contratações. Foi observado item odontológico com categoria Informática (TIC). Esses campos permanecem fiéis à fonte e não determinam exclusão por categoria.

Marca/modelo, especificações estruturadas, pagamentos, notas fiscais e ligação financeira não estão disponíveis uniformemente. Dados contratuais e execução financeira não foram coletados: nenhuma métrica financeira é apresentada como zero observado. Unidade dos resultados pertence ao recurso de itens; não é inferida do valor homologado.

## Pendências para a próxima execução

Executar `collect` para todo o período configurado e todos os CATMAT descobertos, acompanhar os logs e revisar o relatório; a validação reduzida e a paginação real já foram verificadas. Ainda falta medir cobertura integral por modalidade e atualização das fontes. As referências exigem análise posterior de descrição, unidade/capacidade, quantidade, data e condições comerciais para estabelecer comparabilidade. Não há conclusão sobre irregularidades.
