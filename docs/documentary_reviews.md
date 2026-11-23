# Incorporação de revisões documentais — etapa 2B

O comando `review` incorpora decisões sobre os pares já existentes em uma análise completa. Não amplia o piloto, não recupera documentos pela rede e não estabelece equivalência entre conceitos de preço. A presença dos campos de evidência é validada pelo programa; a veracidade e suficiência de seu conteúdo dependem da revisão documental.

```sh
uv run public-spending review \
  --analysis-directory data/analysis/15a331a4accc4334890c9f07ba477367 \
  --reviews caminho/reviews.json
```

Cada execução escreve em um novo `data/comparability/<ID>/`, sem modificar a aquisição ou análise. Gera `review_decisions.parquet`, `review_decisions.csv`, `reviewed_comparison_pairs.parquet` e `comparability_manifest.json`, com hashes das entradas, documentos, código e saídas. As decisões automáticas (`decision`, `reasons`, `automatic_decision`) permanecem disponíveis; `review_decision` e `final_decision` distinguem a revisão do resultado efetivo. Sem revisão, o resultado continua sendo o da triagem original.

O arquivo de entrada é uma lista JSON com o histórico **completo**, em ordem de substituição. A execução não importa automaticamente revisões de execuções anteriores. Para acrescentar uma decisão, preservar a lista e incluir a nova revisão com `supersedes_review_id` apontando à última revisão daquele par. IDs não podem se repetir; ramificações e datas anteriores à decisão substituída são recusadas. A revisão continua vinculada à análise, extração, observações e versão da regra original.

Exemplo de pendência (substituir identificadores e autoria por valores reais):

```json
[
  {
    "review_id": "revisao-001",
    "pair_id": "ID_DO_PAR",
    "target_observation_id": "ID_ALVO",
    "reference_observation_id": "ID_REFERENCIA",
    "analysis_run_id": "ID_ANALISE",
    "extraction_run_id": "ID_EXTRACAO",
    "rule_version": "VERSAO_DO_PAR",
    "review_decision": "needs_review",
    "review_justification": "Proposta vencedora ainda não localizada.",
    "reason_codes": ["insufficient_evidence"],
    "reviewer": "IDENTIDADE_DO_REVISOR",
    "reviewed_at": "2026-11-15T18:00:00-03:00",
    "review_method": "assisted",
    "evidence": [],
    "supersedes_review_id": null
  }
]
```

Decisões: `accepted`, `rejected`, `needs_review`. Métodos: `human`, `assisted`, `automated`; assistência não deve ser declarada como revisão exclusivamente humana. Datas exigem fuso explícito.

Motivos controlados: `equivalence_demonstrated`, `incompatible_product`, `incompatible_unit`, `incompatible_conditions`, `incompatible_price_semantics`, `insufficient_evidence`, `identity_conflict`, `duplicate_observation`, `institution_scope`. Aceitação exige exclusivamente `equivalence_demonstrated`; as demais decisões não podem usar esse motivo.

Cada evidência contém `path` (arquivo preservado, relativo ao JSON ou absoluto), `sha256`, `source_url` (origem documental), `locator` (página/campo), `excerpt`, `dimension` e `observation_id`. O arquivo precisa existir e coincidir com o hash declarado. Dimensões: `product`, `unit`, `conditions`, `price_semantics`, `identity`. Aceitar exige cobertura das cinco dimensões para **ambas** as observações; rejeitar exige pelo menos uma evidência. Pendências podem ser registradas sem documento. Referências classificadas como UFC ou instituição desconhecida não podem ser aceitas.

`price_semantics` deve registrar o evento e as condições efetivamente demonstrados, inclusive quando os tipos originais divergem. A exigência de evidência não equivale à implementação da política geral de semântica, ainda pendente. Este fluxo também não certifica automaticamente instituição, duplicação, autenticidade documental ou qualidade do pareamento.

Validação em 15/11/2026: análise de partida verificada (16 entradas, 18 saídas, 290.294 IDs únicos); incorporação com histórico vazio executada sobre seus 475 pares, sem criar aprovações. Suíte: 76 testes aprovados, um teste live ignorado; Ruff e mypy aprovados. Essa validação é técnica, não avaliação de acurácia documental.

Pendências registradas em 15/11/2026: diagnóstico e seleção ampliada dos três anos; política de semântica e conferências oficiais; revisões documentais efetivas; cobertura por alvo, avaliação independente e política de qualidade. O manifesto conserva a condição de saída da etapa 2B pendente. O incremento abaixo atualiza essa posição.

## Incremento de 16/11/2026

O diagnóstico integral e o piloto ampliado foram executados, com 354 observações-alvo e 740 pares dos três anos. O fluxo [`enrich-pilot` e de recuperação de anexos](data_validation.md) preserva evidências oficiais para revisão, seguindo a [política conservadora de semântica](price_semantics_policy.md).

O comando `review` agora gera também `comparability_coverage.parquet` / `.csv` e `matching_quality.json`. A cobertura conserva todas as observações-alvo e distingue inelegibilidade, estado fora do piloto, seleção sem par, revisão pendente, decisão inconclusiva, rejeição e aceitação. Uma rejeição automática sem revisão continua pendente de revisão documental.

Foram incorporadas duas rejeições de controles após conferência dos campos originais de unidade, registradas com `review_method=automated`, revisor `codex:structured-source-review` e evidência de ambos os lados. Os casos são pacote de 100 UN versus embalagem de 500 G e quilograma versus litro, sem conversão demonstrada nas fontes examinadas. Essas decisões não representam revisão humana ou avaliação independente, e nenhum par foi aceito. O histórico preservado está em `data/reviews/structured-unit-controls-20261116.json` e pertence à análise ampliada `9ebe8c97ed2a43029f05a6296c313b13`.

`scripts/verify_validation.py` confere hashes, documentos, histórico, universo de pares e cobertura, sem rede ou alteração de dados. A cobertura e o relatório de qualidade mantêm a condição de saída da etapa 2B pendente; o plano atualizado está em [next_steps.md](next_steps.md).

## Avaliação independente e consolidação posterior — 16/11/2026

O usuário autorizou um segundo agente automatizado. A [nova avaliação](stage2_validation.md) preservou pareceres cegos e congelados para 68 pares reservados e seis casos dirigidos de desenvolvimento, com método e limitações explícitos. A [política de qualidade](stage2_quality_policy.json) exige prova de todas as dimensões de ambos os membros e dupla aceitação para liberar um par. Não houve revisão humana ou extrapolação de acurácia populacional.

`scripts/finalize_stage2.py` consolida esses pareceres, complementos e o histórico anterior em um novo `data/stage2/<ID>/`. O formato dos pareceres congelados inclui avaliação por membro/dimensão e difere do histórico de entrada do comando `review` descrito acima. O novo fluxo preserva as duas decisões históricas e acrescenta tabelas de cobertura, evidências, discordâncias e liberação restrita; não altera a aquisição, os preços ou os snapshots anteriores.

O verificador aceita também `stage2_manifest.json` e confere entradas/provas, saídas, denominadores e coerência da condição de saída. Resultado atual: 74 pares avaliados pelos dois agentes, zero liberações, etapa 2B bloqueada. Os caminhos, critérios, comandos e próximas provas necessárias estão no [relatório](stage2_validation.md) e no [roteiro](next_steps.md). A conclusão técnica de `review` ou da consolidação não representa conclusão da etapa 2B.
