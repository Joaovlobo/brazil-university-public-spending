# Aquisição principal encerrada; complemento do Portal parcial — 11/11/2026

O [plano de prosseguimento](acquisition_completion_plan.md) foi executado. A base principal auditada foi preservada e agora tem tabelas completas para explorar preços e lacunas, além do piloto. O enriquecimento do Portal foi implementado e executado, mas **não tem cobertura integral**: há meses não anunciados e downloads bloqueados por verificação humana. A comparabilidade documental e o benchmark continuam pendentes na fase analítica.

## Execuções e preservação

- Aquisição original: `90370d170cad49e5830ff1867a45ab37`, UASG 153045, 2023–2025.
- Análise final desta entrega: `15a331a4accc4334890c9f07ba477367`, regras `comparability-0.2.0`.
- Complemento do Portal reprocessado offline: `7689fbeb52ca4fde90b8ba19fbbb28e3`.
- Aquisição online do Portal, incluindo falhas HTTP: `9c87a3f17e4d455cac45fea9e900dc01`. O ZIP de compras de janeiro de 2025 foi obtido na validação inicial bem-sucedida e incorporado ao cache com SHA-256.

Os 13 Parquets da aquisição mantêm os hashes registrados na análise anterior. A nova verificação da coleta confirmou 4.174 respostas brutas, 3.997 consultas completas, nenhuma incompleta e nenhuma divergência nos filtros auditados. Apenas o relatório de integridade foi regenerado pelo verificador; não houve nova coleta integral nem substituição das tabelas originais.

As contagens e verificações estão em [acquisition-completion.json](evidence/acquisition-completion.json) e [analysis-completion-integrity.json](evidence/analysis-completion-integrity.json). Os manifestos locais preservam hashes de entradas, código e saídas. O repositório segue sem commit inicial; os hashes identificam o código efetivo.

## Ganho de cobertura das unidades

| Indicador | Antes | Agora | Ganho |
|---|---:|---:|---:|
| Itens-alvo com elegibilidade básica | 2.953 | 3.233 | 280 |
| Observações-alvo elegíveis | 2.966 | 3.246 | 280 |
| Referências elegíveis | 254.607 | 277.969 | 23.362 |
| Itens com preço positivo no período barrados por unidade | 303 | 23 | 280 recuperados |

Dos 3.256 itens com preço positivo em 2023–2025, 99,3% passam agora pela elegibilidade básica. Isso não significa equivalência aprovada de produtos ou condições de fornecimento.

| Ano da data do preço | Itens elegíveis | Observações elegíveis | Homologadas | Pesquisa de preços |
|---|---:|---:|---:|---:|
| 2023 | 739 | 750 | 340 | 410 |
| 2024 | 746 | 748 | 682 | 66 |
| 2025 | 1.748 | 1.748 | 1.748 | 0 |

Foram acrescentados par, teste, folha, comprimento e embalagens com conteúdo explícito: saco, seringa, tubete, rolo, lata, botijão, pote, tubo, bisnaga e outras apresentações controladas. Par permanece par; não vira duas unidades. Folha não vira unidade genérica. Embalagem sem conteúdo, kit/conjunto e conflito de capacidade continuam pendentes. As conversões preservam valor, quantidade e unidade originais, dimensão, fator e evidência.

Entre os 23 itens com preço ainda barrados, há 11 `Molho`, cinco `Conjunto`, três `Frasco-ampola` sem conteúdo suficiente, uma `Cápsula`, um `Copo 200 G` ainda sem regra, além de `Unidade 30 UN` e `Unidade 1 L`, que exigem revisão da relação entre unidade e conteúdo. Não são todos erros da fonte. Não se presumiu composição para elevar artificialmente a cobertura.

No universo inteiro, há 308 observações-alvo com unidade pendente e 5.114 referências com unidade desconhecida. Os 308 incluem itens sem preço e outros fora do subconjunto de preço positivo no período; não devem ser confundidos com os 23 itens acima. Uma referência adicional é inelegível por preço não positivo.

O complemento local por CATMAT exato preencheu metadados ausentes em 922 observações-alvo, usando apenas valores consensuais entre os dados locais. Nenhuma das observações-alvo elegíveis permaneceu sem classe. A origem do complemento está registrada; classificação não certifica produto equivalente.

## Tabelas prontas para exploração

Diretório: `data/analysis/15a331a4accc4334890c9f07ba477367/`.

| Entrega | Cobertura |
|---|---|
| `price_observations.parquet` / `.csv` | 290.294 observações: 7.210 alvos e 283.084 referências, incluindo inelegíveis |
| `price_candidate_groups.parquet` / `.csv` | 27.696 grupos exploratórios, separados por unidade/apresentação, ano, tipo de preço e escopo institucional |
| `price_candidate_coverage.parquet` / `.csv` | Todas as 7.210 observações-alvo com contagem de candidatos compatíveis nas chaves básicas |
| `acquisition_gaps.parquet` / `.csv` | Motivos por observação para orientar revisão e enriquecimento dirigido |
| `mart_summary.json`, `analysis_manifest.json` | Métricas, parâmetros e hashes |

O [dicionário das tabelas e exemplo de consulta](price_tables.md) explica os campos, as conversões, a chave de agrupamento e o uso em visualizações. Parquet conserva tipos numéricos; CSV facilita abrir em ferramentas tabulares. Preços normalizados têm oito casas decimais para uso numérico, acompanhados de texto decimal anterior a esse arredondamento.

Há 349 observações-alvo com candidatos universitários do mesmo tipo de preço e 2.033 com candidatos do outro tipo de preço, sob as chaves de unidade/apresentação e ano. Essas contagens podem se sobrepor e não são pares aprovados. Em particular, todas as observações elegíveis de 2025 são homologadas, enquanto as referências vêm da pesquisa de preços.

Medianas e quartis dessas tabelas descrevem candidatos. Não constituem benchmark validado, ranking de anomalias, valor pago ou estimativa de prejuízo. O piloto anterior permanece com 475 pares, 132 em revisão e 343 rejeitados, sem aprovados. A nova cobertura completa para exploração não depende da expansão desse piloto.

## Por que o Portal não tinha sido usado e o que mudou

A implementação anterior restringia o Portal à execução financeira futura. Ela verificava a presença de `PORTAL_TRANSPARENCIA_API_KEY`, mas não tinha cliente/coletor de compras do Portal nem ingestão de seus arquivos públicos. Essa escolha deixava uma fonte complementar útil fora da aquisição. **A justificativa de falta de chave era insuficiente para os downloads públicos.**

O [OpenAPI oficial](https://api.portaldatransparencia.gov.br/v3/api-docs) também oferece licitações por UG/modalidade/número e seus itens. A [documentação de acesso](https://portaldatransparencia.gov.br/api-de-dados) distingue a API autenticada dos downloads recomendados para volume. Nesta entrega foi adotada a via pública de ZIPs mensais, sem exigir credencial.

Foram processados os arquivos anunciados nas páginas oficiais de [licitações](https://portaldatransparencia.gov.br/download-de-dados/licitacoes) e [compras/contratos](https://portaldatransparencia.gov.br/download-de-dados/compras), filtrando a UASG 153045. Os CSVs mostram que “compras” inclui contratos e seus itens; não se deve tratar automaticamente seu valor como o mesmo evento de uma homologação.

| Indicador do complemento | Resultado |
|---|---:|
| Arquivos mensais preservados e processados | 33 |
| Licitações recuperadas | 16 meses: janeiro/2023 a abril/2024 |
| Compras/contratos recuperados | 17 meses: janeiro/2023 a abril/2024, mais janeiro/2025 |
| Meses de licitações não anunciados pela fonte no recorte | 20: maio/2024 a dezembro/2025 |
| Meses de compras/contratos anunciados, mas sem download concluído | 19 |
| Linhas selecionadas da UASG, incluindo processos/contratos e itens | 1.529 |
| Ocorrências de itens com vínculo exato de item e compra | 986 |
| Itens distintos do snapshot com vínculo | 814 |
| Ocorrências de itens do Portal fora do snapshot | 240 |
| Conflitos de identidade de compra em itens identificados | 0 |

Há 32 ocorrências com mesmo fornecedor e igualdade numérica do valor do Portal e do preço observado. Isso é diagnóstico, não validação suficiente da semântica, da unidade ou da data. Nenhum valor do Portal foi usado para preencher ou substituir preço observado. Repetições entre meses ou contratos não viram aquisições independentes.

Diretório final do complemento: `data/portal/7689fbeb52ca4fde90b8ba19fbbb28e3/`. Contém `portal_records`, `portal_item_links` e `portal_target_coverage` em CSV/Parquet, além do manifesto e das listagens HTML preservadas. Os 6.380 itens sem vínculo são classificados como não encontrados **nos arquivos disponíveis**, sem afirmar ausência no Portal. Os 33 hashes de ZIPs, seis hashes de tabelas/CSVs e 14 hashes de entradas foram conferidos.

O acesso automático a vários links de compras passou a responder **HTTP 405 com página “Human Verification”**. A execução permanece `partial`. Os erros online foram preservados; o reprocessamento final foi offline. A API de dados com autenticação não foi executada, pois não há chave configurada. A disponibilidade de 2025 não pode ser inferida do catálogo de licitações encerrado em abril/2024.

## Reprodução e retomada

```sh
# Sem repetir coleta principal ou regravar o snapshot:
uv run python scripts/verify_collection.py data/ufc-2023-2025 \
  --run-id 90370d170cad49e5830ff1867a45ab37
OUTPUT_DIR=data/ufc-2023-2025 uv run public-spending analyze \
  --run-id 90370d170cad49e5830ff1867a45ab37
uv run python scripts/verify_analysis.py data/analysis/15a331a4accc4334890c9f07ba477367

# Reprocessar os dados do Portal já preservados:
OUTPUT_DIR=data/ufc-2023-2025 uv run public-spending portal \
  --run-id 90370d170cad49e5830ff1867a45ab37 --offline

# Quando o acesso da fonte estiver disponível, retomar apenas arquivos ausentes:
OUTPUT_DIR=data/ufc-2023-2025 uv run public-spending portal \
  --run-id 90370d170cad49e5830ff1867a45ab37

# Alternativa para um arquivo oficial obtido manualmente após a verificação humana:
uv run python scripts/import_portal_archive.py /caminho/202405_Compras.zip \
  --dataset compras --month 202405
# Depois, repetir portal --offline. Arquivos íntegros já obtidos são reutilizados.
```

Cada reexecução cria um ID novo. Os comandos acima que apontam para IDs finais conferem esta entrega; para uma execução nova, usar seu ID no verificador. O relatório de integridade registra o horário da verificação: executá-lo novamente muda esse relatório e exige uma nova análise para que seus hashes de entrada coincidam. As listagens preservadas permitem repetir o processamento offline; os ZIPs ficam em `data/portal/cache/`, com nome contendo o hash. Os dados continuam ignorados pelo Git e precisam ser preservados integralmente junto aos manifestos.

## Validação e condição de saída

**65 testes aprovados, um teste de rede opt-in desabilitado; Ruff e mypy aprovados.** Os novos testes cobrem dimensões discretas, conteúdo explícito, conflito de evidência, conversões físicas, separação de tipos de preço, exclusão da própria instituição, leiaute do Portal, vínculos exatos e replay offline. A verificação do mart confere hashes, unicidade das 290.294 identidades, denominadores e ausência da instituição-alvo nos grupos externos. Esses testes não medem acurácia documental dos produtos.

A aquisição principal e a entrega tabular estão encerradas **dentro do recorte original e com as lacunas enumeradas**. Não há motivo para repetir toda a coleta nacional. O complemento do Portal ainda depende de acesso externo para 19 arquivos anunciados e de outra via oficial para períodos de licitações não anunciados. Continuam fora do escopo fechado: todas as UASGs da UFC, um censo de resultados por data de homologação e a execução financeira.

A próxima fase é validar equivalência de produtos, condições e conceitos de preço, registrar decisões documentais e selecionar referências independentes. Os 23 itens com unidade pendente e os meses do Portal são filas dirigidas de enriquecimento; não devem impedir a exploração dos dados já entregues nem ser ocultados como se estivessem resolvidos.
