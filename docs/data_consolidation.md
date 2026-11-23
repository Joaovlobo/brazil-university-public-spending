# Consolidação acadêmica dos dados

**Concluída em 22/11/2026.** Snapshot: `data/consolidated/7ddaf3a2a0f244e9aad3f8c6e09fc451/`. Política: `academic-consolidation-v1`. O [roteiro](next_steps.md) segue agora para exploração e visualização.

A base reúne **3.246 observações da UFC e 274.985 referências externas**. Conserva 91,26% das 3.557 observações-alvo com preço e 45,02% do universo de 7.210 observações. A cobertura integral e as exclusões explicitam essa diferença. Não se preencheram preços ausentes, unidades desconhecidas ou informações de pagamento por suposição.

## Critérios proporcionais ao projeto

Conservam-se as verificações que afetam os gráficos: identidade e origem, preço e quantidade positivos, unidade/conversão conhecida, moeda BRL, data de preço no período, cancelamentos e ausência de duplicação conflitante. Referências da própria UFC ou sem identidade institucional suficiente ficam fora da base externa.

Ausência de descrição ou marca e falta de revisão documental não bloqueiam toda a base: produzem indicadores. Descrição insuficiente pode inviabilizar uma comparação particular e deve ser filtrada na categoria que será analisada. Não há validação automática da configuração efetivamente ofertada nem das condições contratuais.

As observações envolvidas em pareceres inconclusivos, divergentes, rejeitados ou com liberação bloqueada ficam fora dos grupos comparativos. São **48 alvos e 76 referências**. Seus preços permanecem na base descritiva se passam pelos controles básicos. Isso inclui as pendências de papel e cadeados; não é necessário resolver esses casos para prosseguir com o restante. A suspensão da observação inteira é conservadora: o problema original pode pertencer apenas a um de seus pares.

As demais **3.198 observações-alvo e 274.909 referências** compõem 27.647 grupos estruturados. CATMAT, ano, dimensão, unidade-base, apresentação, conteúdo, tipo de preço e moeda definem o grupo; papel e escopo institucional definem suas linhas. A mesma chave não certifica especificações ou condições equivalentes. Os 337 alvos com candidatos universitários do mesmo conceito de preço e os 2.002 com candidatos de outro conceito não são denominadores de comparações aprovadas.

## Arquivos de saída

Cada tabela tem `.parquet` e `.csv` (UTF-8 com BOM, decimais com ponto).

| Tabela | Granularidade e uso |
|---|---|
| `analysis_observations` | Uma observação retida de preço, UFC ou referência externa; valores e atributos originais, unidades normalizadas e indicadores |
| `excluded_observations` | Uma observação excluída da base limpa, com todos os motivos; 3.964 alvos e 8.099 referências nesta execução |
| `target_coverage` | Todas as 7.210 observações-alvo, inclusive sem preço; elegibilidade, restrições documentais e contagens de candidatos universitários/federais/hospitalares, separando mesmo/outro tipo de preço |
| `comparison_groups` | Um grupo estruturado por papel e escopo; contagem de observações, itens, compras, instituições e fornecedores distintos; `benchmark_validated=false` |
| `category_summary` | Ano/classe/tipo de preço/papel/escopo, com os mesmos denominadores; serve para selecionar categorias e desenhar os gráficos de cobertura |

`consolidation_summary.json` registra contagens e retenção. `policy.json` preserva a política aplicada. `consolidation_manifest.json` fixa entradas, parâmetros, hashes e código; `code/` contém cópia do código efetivo. Os motivos se sobrepõem e não devem ser somados como número de observações excluídas.

## Campos e filtros

`analysis_observations` e `excluded_observations` preservam os [campos da preparação](price_tables.md): IDs, catálogo, descrição, instituição, fornecedor, datas, valores decimais, unidade original e normalizada e origem. Acrescentam:

| Campo | Significado |
|---|---|
| `eligible`, `reasons` | Inclusão na base limpa e todos os impedimentos básicos, respectivamente |
| `quality_flags` | Lista JSON de limitações; inclui `documentary_equivalence_unverified` e, quando aplicável, descrição, marca ou fornecedor ausente |
| `documentary_status` | Lista JSON dos estados problemáticos conhecidos ou `not_reviewed`; não substitui os pareceres originais |
| `comparison_eligible` | Autoriza inclusão em **grupos exploratórios estruturados**, sem certificar equivalência |
| `comparison_exclusion_reasons` | Impedimentos básicos e estados documentais que suspendem a observação nos grupos |
| `policy_version` | `academic-consolidation-v1` |
| `comparison_status` | `structured_candidate_only` ou `excluded_from_comparison` |

`target_coverage` mantém os indicadores acima e os campos `same_price_type_*_candidates` / `other_price_type_*_candidates`. Contam somente referências incluídas nos grupos atuais. Observações suspensas têm zero candidato utilizável nesta versão, sem afirmar inexistência de dados nas fontes. As contagens de universidades são de instituições candidatas pelo cadastro/nome; hospitais/EBSERH ficam separados.

As chaves de grupo não incluem a razão de preços: itens caros não são removidos como regra de qualidade. Tipos de preço diferentes permanecem em grupos diferentes. A mesma compra/item pode gerar observações de conceitos distintos; não somá-las como eventos financeiros independentes. Não há soma de preços unitários como gasto nem conversão de totais em preço unitário.

Duplicatas idênticas por papel/compra/item/fornecedor/tipo de preço mantêm uma observação. Havendo variantes conflitantes desse evento, nenhuma variante entra na base limpa. Um ID repetido fica representado uma vez nas exclusões, com motivo explícito; todas as linhas originais permanecem no snapshot de entrada. Não houve duplicatas removidas nesta execução.

## Uso inicial em Python

```python
from pathlib import Path
import pyarrow.parquet as pq

base = Path("data/consolidated/7ddaf3a2a0f244e9aad3f8c6e09fc451")

# Todos os preços UFC retidos, inclusive os 48 casos apenas descritivos.
ufc = pq.read_table(
    base / "analysis_observations.parquet",
    filters=[("role", "=", "target")],
)

# Candidatos para análises comparativas exploratórias por categoria.
candidatos = pq.read_table(
    base / "analysis_observations.parquet",
    filters=[("comparison_eligible", "=", True)],
)

# Tabela pequena para escolher categorias; não mistura conceitos de preço.
cobertura = pq.read_table(base / "category_summary.parquet")
```

Antes de comparar preços, selecionar a mesma chave de grupo e conferir as descrições na categoria escolhida. Filtrar `role` e `scope` ao separar UFC, universidades e demais órgãos. Exibir os tamanhos e a composição das amostras nos gráficos.

## Reprodução e integridade

```sh
uv run public-spending consolidate \
  --analysis-directory data/analysis/9ebe8c97ed2a43029f05a6296c313b13 \
  --stage2-directory data/stage2/4f0842ef235b481db7cdada4ae171862

uv run python scripts/verify_validation.py \
  data/consolidated/7ddaf3a2a0f244e9aad3f8c6e09fc451
```

`consolidate` é offline, não exige credenciais e aceita `--consolidation-output` para mudar a raiz de saída. Sempre escreve um ID novo e recusa escrever dentro da aquisição ou dos snapshots de entrada. Não modifica pareceres, fontes ou políticas históricas. `--refresh` é recusado.

A verificação desta execução conferiu **66 entradas e 41 saídas**, cobertura de 7.210 alvos e denominadores dos grupos. Validação de código: **149 testes aprovados, um live ignorado, Ruff e mypy aprovados**. A [evidência versionada](evidence/consolidation-20261122.json) registra o manifesto e o resultado; as tabelas locais são ignoradas pelo Git e devem ser preservadas com as entradas.

`consolidation_complete=true` e `exploratory_analysis_ready=true`. A certificação documental permanece separada: `validated_price_comparison_ready=false` e zero benchmarks validados. Esses estados permitem prosseguir com exploração e visualizações, mantendo os limites de interpretação visíveis.
