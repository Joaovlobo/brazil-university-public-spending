# Obtenção dirigida e validação dos dados — 16/11/2026

O desenvolvimento desta fase amplia o piloto para os três anos e cria um fluxo reproduzível de recuperação de resultados oficiais dos comparadores. A finalidade é preparar dados verificáveis antes das análises estatísticas. O fechamento documental da etapa 2B continua condicionado à revisão de equivalência e à avaliação de qualidade.

## Diagnóstico e piloto ampliado

```sh
OUTPUT_DIR=data/ufc-2023-2025 uv run public-spending analyze \
  --run-id 90370d170cad49e5830ff1867a45ab37 \
  --pilot-strategy stratified --pilot-per-stratum 1 --references-per-target 2
```

O comando continua offline e cria um diretório novo. A estratégia padrão `informatics` permanece disponível para reproduzir o piloto anterior; `--pilot-limit` controla apenas essa estratégia. A estratégia `stratified` usa limites próprios, registrados no manifesto.

O diagnóstico integral `coverage_diagnostic.parquet` / `.csv` / `.json` conta observações e itens, compras, instituições e fornecedores distintos por papel, ano, classe, tipo de preço, estado da unidade, unidade-base, apresentação, escopo institucional e elegibilidade. Contagens distintas por estrato não devem ser somadas para obter contagens globais: uma mesma compra pode aparecer em mais de um estrato.

O piloto escolhe observações elegíveis por ano, classe e tipo de preço. Prioriza candidatos universitários do mesmo tipo, depois de outro tipo e de outras instituições, presença de proveniência e compras distintas. Desempata pelo hash da compra e ID da observação, sem usar o preço. A seleção é dirigida, não uma amostra probabilística para estimar erro populacional.

Cada compra recebe uma partição determinística: aproximadamente 20% dos hashes são destinados a `evaluation` e o restante a `development`. A mesma compra conserva a partição em ambos os papéis. Os comparadores são selecionados dentro da partição do alvo; isso reduz cobertura e pode deixar alvos sem par, condição registrada em `pilot_selection`. Ainda é necessário decidir e avaliar os pares reservados: a partição não constitui avaliação independente já realizada.

Para cada alvo, são selecionadas até duas referências de compras distintas com as mesmas chaves básicas de CATMAT, ano, dimensão, unidade-base, apresentação, conteúdo e moeda; o tipo de preço original permanece explícito. Quando disponível, acrescenta-se um controle com dimensão ou apresentação diferente. Referências UFC e de instituição desconhecida são excluídas; universidades, demais instituições federais e hospitais/EBSERH permanecem identificados separadamente.

Saídas novas: `pilot_selection.parquet` / `.csv` e `coverage_diagnostic.*`. As demais tabelas completas continuam disponíveis; `comparison_pairs`, atributos de referência e a amostra de revisão passam a refletir o piloto escolhido. O piloto ampliado não se obtém apenas aumentando `--pilot-limit`.

## Obtenção dirigida dos comparadores

```sh
RATE_LIMIT_PER_MINUTE=120 uv run public-spending enrich-pilot \
  --analysis-directory data/analysis/9ebe8c97ed2a43029f05a6296c313b13
```

O comando verifica os hashes da análise e consulta apenas as referências externas de seus pares. Preserva itens, resultados e cadastros em `data/enrichment/cache/`, com bytes originais, hashes, parâmetros e vínculos por execução. Reutiliza consultas idênticas por compra ou UASG; não repete a pesquisa nacional de preços e não modifica aquisição ou análise.

Cada execução gera `data/enrichment/<ID>/` com:

| Artefato | Conteúdo |
|---|---|
| `price_semantics_checks.parquet` / `.csv` | Identidade, resultado, item e cadastro recuperados, conflitos e diagnósticos de igualdade, com semântica ainda pendente |
| `enrichment_queue.parquet` / `.csv` | Todas as referências planejadas, ano, estado da recuperação e próxima ação |
| `enrichment_manifest.json` | Análise de origem, parâmetros, código, hashes das respostas e saídas, falhas e condição de saída |

`--enrichment-limit N` restringe o número de referências, alternando entre os anos disponíveis; zero, o padrão, consulta todas. Referências não processadas recebem `deferred_limit`. `--offline` proíbe rede e usa apenas respostas preservadas. Respostas ausentes no cache são falhas explícitas; ausência de resultado oficial ou conflito não se transforma em aprovação. A execução pode concluir tecnicamente com casos ainda em revisão.

A [política de semântica](price_semantics_policy.md) descreve as conferências e os limites. O resultado oficial recuperado é evidência para revisão; não substitui automaticamente o preço da pesquisa nem comprova produto ou condições equivalentes.

## Documentos das contratações

```sh
RATE_LIMIT_PER_MINUTE=60 uv run python scripts/collect_pilot_documents.py \
  data/analysis/9ebe8c97ed2a43029f05a6296c313b13 \
  data/enrichment/ID_DA_EXECUCAO
```

O coletor usa o controle PNCP explicitamente presente nos resultados oficiais. Não fabrica controle a partir de CATMAT, descrição ou semelhança de preço. Os serviços de [listagem](https://pncp.gov.br/manual/pt-br/2.5/contratacao/consultar_todos_documentos_de_uma_contratacao.html) e [download de anexos](https://pncp.gov.br/manual/pt-br/2.5/contratacao/baixar_documento_de_uma_contratacao.html) constam do manual oficial. Os arquivos são acessados pela rota correspondente ao controle da contratação e ao sequencial do documento retornado na listagem.

Cada execução cria `data/documents/<ID>/` com `document_inventory.parquet` / `.csv`, `document_acquisition_queue.parquet` / `.csv`, `document_manifest.json` e uma cópia do script executado. O cache conserva bytes, hashes, origem e horário de obtenção de listagens e anexos. O inventário não contém avaliação do conteúdo: `review_status=not_reviewed`.

A fila inclui todos os alvos selecionados e referências externas do piloto, inclusive referências ainda não processadas por um enriquecimento limitado. Distingue `pending_official_result_recovery`, ausência de controle inequívoco, limite de execução, falha de obtenção, listagem sem arquivos e documentos preservados. Não presume ausência documental quando falta um controle oficial.

`--purchase-limit N` limita contratações distintas e alterna os anos do controle; zero consulta todas. `--offline` reutiliza exclusivamente o cache. Após três falhas consecutivas, o restante fica explicitamente adiado para evitar insistência sobre uma fonte indisponível. Uma retomada cria novo snapshot e reutiliza arquivos íntegros, conservando o registro das falhas anteriores.

### Integridade dos anexos e índice dos pacotes

```sh
uv run python scripts/check_document_archives.py data/documents/ID_DA_EXECUCAO
```

O comando cria `data/document-validation/<ID>/` com `document_content_checks.parquet` / `.csv`, manifesto e cópia do verificador executado. Confere CRC dos ZIPs e lista os nomes e tamanhos dos arquivos internos para localizar editais, termos de referência e propostas, sem extraí-los. O limite padrão de descompressão por pacote é 1.024 MB, configurável com `--max-uncompressed-mb`; arquivos acima do limite permanecem pendentes de conferência.

Para PDFs, verifica apenas cabeçalho e marcador final. Essa checagem parcial não garante leitura integral, autenticidade ou equivalência. Arquivos corrompidos, marcadores ausentes e formatos não verificados ficam identificados no resultado. O manifesto conserva `documentary_equivalence=not_evaluated` e `statistical_analysis_ready=false`.

## Cobertura documental e integridade

O comando [`review`](documentary_reviews.md) agora gera também `comparability_coverage.parquet` / `.csv` e `matching_quality.json`, com todas as observações-alvo e seus estados documentais: inelegível, fora do piloto, selecionada sem par, pendente de revisão, inconclusiva, rejeitada ou aceita. Rejeição automática sem revisão continua pendente de revisão documental. Evidências ficam no histórico completo, preservando autoria e método.

As taxas de erro, a avaliação independente e a política de qualidade permanecem pendentes; o relatório conserva `statistical_analysis_ready=false`. Quantidade de pares, sucesso de consultas ou testes de software não bastam para liberar análises estatísticas.

```sh
uv run python scripts/verify_analysis.py data/analysis/9ebe8c97ed2a43029f05a6296c313b13
uv run python scripts/verify_validation.py data/enrichment/ID_DA_EXECUCAO
uv run python scripts/verify_validation.py data/comparability/ID_DA_EXECUCAO
uv run python scripts/verify_validation.py data/documents/ID_DA_EXECUCAO
uv run python scripts/verify_validation.py data/document-validation/ID_DA_EXECUCAO
```

Os verificadores são somente de leitura, sem rede. Conferem hashes, identidade da análise, documentos preservados, universos e denominadores. O de revisões também revalida o histórico e a consistência das decisões finais. Preservar dados, cache e JSON de revisões junto aos manifestos; as saídas locais não entram automaticamente no Git.

## Resultados da execução

Análise ampliada: `9ebe8c97ed2a43029f05a6296c313b13`. Mantém as 290.294 observações e as contagens de elegibilidade da base anterior. O diagnóstico tem 4.756 estratos. O piloto selecionou 354 alvos (110 de 2023, 117 de 2024 e 127 de 2025), de 175 classes e 322 CATMATs, com 740 pares: 631 encaminhados à revisão e 109 rejeitados pela triagem, sem aprovação automática.

Foram reservados 48 alvos para avaliação e 306 para desenvolvimento. Incluindo as referências, há 91 compras na partição de avaliação e 669 na de desenvolvimento, sem compras compartilhadas. Essas quantidades refletem a seleção dirigida; o critério de partição não garante 20% dos alvos ou compras selecionados em avaliação. Ainda não houve avaliação independente desses casos.

Enriquecimento final: `0a1c9550d1b7451a968f95d21f628e38`. Todas as 740 referências foram processadas, sem falhas de consulta após a retomada que reutilizou o cache. A execução anterior `d8b06b52159b494a9dea8ca54934334c` conserva as falhas transitórias encontradas.

| Ano do candidato | Conferências estruturadas aprovadas | Casos ainda em revisão | Total |
|---|---:|---:|---:|
| 2023 | 75 | 159 | 234 |
| 2024 | 204 | 30 | 234 |
| 2025 | 256 | 16 | 272 |
| Total | 535 | 205 | 740 |

Aqui, aprovação das conferências estruturadas significa `official_result_recovered`; a equivalência documental continua pendente em todos os casos. Os motivos dos 205 casos se sobrepõem: 192 itens e 188 resultados ausentes/ambíguos na rota consultada; 192 unidades oficiais ausentes; 11 datas fora do estrato; três resultados cancelados/inativos; uma divergência cadastral. Ausência nessas rotas não comprova inexistência da compra ou do resultado no legado.

Foram identificados 552 resultados oficiais, com igualdade de quantidade em todos e de preço em 544. Os oito valores diferentes permanecem preservados; nenhum valor foi substituído. O código de órgão coincidiu no cadastro em 739 referências. A divergência é da UASG 160098, compra `16009805900032025`, observação `49f5323d120f1df5b676d949e3999223848e84ade67128ac851f1cae0cec86e5`; exige esclarecer o domínio/estado cadastral antes de decidir o par.

Snapshot atual das revisões: `fc5258671742407f8e5768df9ef10930`. Incorpora duas rejeições automatizadas com evidência de ambos os lados. A cobertura mantém 3.964 observações inelegíveis, 2.892 elegíveis fora do piloto, 17 selecionadas sem par e 337 selecionadas com revisão ainda pendente. Nenhum par foi aceito; taxas de erro e avaliação independente permanecem indisponíveis.

Aquisição documental atual: `22181a9883134615828d6c680355315d`. Todas as 563 contratações com controle oficial identificado foram consultadas e 652 anexos foram preservados. A retomada resolveu as 17 falhas transitórias registradas em `0205a71dc05d4ceab91838d084aa8a2c`; a execução atual não tem erros de consulta. A fila conserva todas as 1.094 observações do piloto: 354 alvos e 740 referências. Dessas, 832 estão vinculadas a contratações com anexos preservados; 262 não têm controle inequívoco (74 alvos e 188 referências). Por isso, o estado global continua `partial`, mesmo sem falhas de transporte. Um anexo da contratação não comprova, por si, a especificação de cada item associado.

Conferência dos anexos: `a73f9de815ed407fa88f0ae90597504c`. Os 449 ZIPs passaram pela verificação de CRC e seus arquivos internos foram indexados. Os 201 PDFs têm cabeçalho e marcador final presentes, com a limitação de leitura parcial descrita acima. Dois arquivos permanecem com conferência de formato pendente: `Aviso.7z`, controle `00394502000144-1-012559/2025`, documento 2; e `D.E 163_2025.rar`, controle `18641263000145-1-000053/2025`, documento 1. Nenhum arquivo foi aprovado como evidência de equivalência apenas por passar nesses testes.

Validação de software: 97 testes aprovados, um teste live ignorado, Ruff e mypy aprovados. Testes incluem preservação de entradas, seleção independente do preço, partição por compra, falhas de identidade/data/situação/moeda, reprodução offline, detecção de adulteração, recusa de resposta sem documento como anexo válido e identificação de ZIPs corrompidos.

Os resultados e verificações estão reunidos na [evidência consolidada](evidence/data-validation-20261116.json). A obtenção dirigida terminou sem falhas de consulta para os identificadores conhecidos; a etapa 2B continua aberta por cobertura documental insuficiente, decisões de equivalência pendentes e ausência de avaliação independente/política de qualidade.
