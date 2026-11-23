# Avaliação independente e condição de saída da etapa 2

**Relatório histórico.** Em 22/11/2026, a orientação do usuário definiu prioridade à disciplina de Visualização de Dados. A [consolidação acadêmica](data_consolidation.md) concluiu a base exploratória, conservando os pareceres e excluindo os casos problemáticos dos grupos. O bloqueio documental deste relatório permanece verdadeiro para a certificação de pares da política `stage2-quality-v1`; não impede a exploração acadêmica atual.

**Execução: 16/11/2026. Resultado: avaliação concluída, etapa 2B ainda bloqueada.** Nenhum par recebeu aceitação dos dois revisores. A aquisição e os pareceres continuam disponíveis; não foi iniciada análise estatística.

A [evidência consolidada](evidence/stage2-validation-20261116.json) fixa o snapshot, hashes, denominadores e verificações. O roteiro operacional atualizado está em [next_steps.md](next_steps.md).

## Método e política

O usuário autorizou expressamente a avaliação por um segundo agente automatizado, com método e limitações registrados. A [política `stage2-quality-v1`](stage2_quality_policy.json) foi preservada antes da comparação dos pareceres. Ela exige prova substantiva de identidade, produto, unidade/apresentação, condições e semântica do preço para ambos os membros de cada par aceito.

A revisão considera a especificação e as condições contratadas, vinculadas a item e fornecedor. Não é inspeção física, comprovação de entrega ou análise de pagamento. CATMAT, descrição de catálogo, marca ou igualdade numérica isolados não demonstram equivalência.

O pacote cego mantém IDs, valores originais e fontes, mas remove decisões/razões automáticas, vereditos primários e razões entre preços. Os valores são necessários para conferir o evento; não foram usados para escolher disparidades. A separação por compra foi conferida também para as referências, sem compras compartilhadas entre desenvolvimento e avaliação.

O segundo agente recebeu contexto próprio e não leu os vereditos primários. Os dois agentes preservaram seus pareceres e hashes antes da comparação. A identidade operacional é `primary-automated-stage2` / `independent-automated-stage2`, método `automated`. Não houve revisão humana. Não há versão/seed de modelo registrada nos pareceres; reexecutar agentes não garante reproduzir o julgamento. A consolidação dos pareceres congelados é reproduzível.

Uma aceitação só pode ser liberada com concordância dos dois agentes, cobertura integral das dimensões, instituição externa confirmada e ausência de conflito de duplicação. Esses limites são de liberação individual, sem garantia de acurácia populacional ou suficiência de amostra estatística. Divergências ficam bloqueadas; complemento exige evidência identificada e novas versões preservadas.

## Escopo efetivamente avaliado

| Conjunto | Pares | Finalidade |
|---|---:|---|
| Partição reservada | 68 | Avaliação independente dos pares existentes de 42 alvos; seis outros alvos reservados não tinham par |
| Complemento de hipoclorito | 1, já contado nos 68 | Localização de cláusulas e reavaliação versionada; não é uma nova amostra |
| Cadeados de desenvolvimento | 3 | Conferência dirigida de especificações objetivas e condições |
| Papel A4 de desenvolvimento | 3 | Conferência de dimensões, gramatura, embalagem e requisito alcalino |
| Total distinto avaliado pelos dois agentes | **74** | 46 observações-alvo distintas |

Os seis casos adicionais foram selecionados após a avaliação reservada, por atributos verificáveis e fontes disponíveis, sem diferença de preço. Estão separados das métricas dos 68 pares; não constituem teste independente de uma nova regra nem justificam extrapolação.

Os estruturados foram usados primeiro. Na revisão primária, três planos selecionaram 21 anexos distintos para lacunas capazes de alterar a comparação. Eles contêm 78 PDFs únicos: 74 tiveram texto extraível e quatro não. A extração preserva original, membro do contêiner, SHA-256 e número da página. Indexação não representa leitura integral de cada página.

Nos documentos relevantes sem texto extraível, páginas necessárias foram lidas visualmente. Algumas eram vetoriais, com glifos convertidos em contornos; outra continha imagem embutida. Renderizações/extrações auxiliares e scripts foram preservados com hashes, mantendo o PDF como fonte. Não foi aplicado OCR geral ou declarada inexistência de documento por ausência de texto.

## Resultado e interpretação

Na avaliação reservada, o agente independente encontrou **14 rejeições e 54 casos insuficientes**. Os pareceres iniciais concordaram em 54/68 pares e divergiram em 14. Concordância não é acurácia: os agentes podem compartilhar vieses e não há padrão-ouro humano.

A matriz entre triagem automática e parecer independente inicial foi:

| Triagem automática | Parecer independente | Pares |
|---|---|---:|
| Encaminhado à revisão | Insuficiente | 48 |
| Encaminhado à revisão | Rejeitado | 14 |
| Rejeitado | Insuficiente | 6 |

Não houve aceitação automática ou positiva independente nessa partição. Por isso, as taxas de falsa aceitação e falsa rejeição relativas ao parecer independente ficaram indisponíveis nos denominadores adotados. Os seis inconclusivos anteriormente rejeitados não foram tratados como falsas rejeições comprovadas. Nenhuma taxa foi extrapolada para a população.

A revisão primária chegou a aceitar um par de hipoclorito; a independente permaneceu inconclusiva. O complemento localizou entrega, encargos e garantia, mas manteve diferenças relevantes de prazo e validade residual sem equivalência demonstrada. A tentativa de aceitação e os dois pareceres continuam no histórico; **o par não foi liberado**.

Os cadeados mostraram que a descrição de catálogo com haste inox pode divergir do TR UFC com aço cementado/cromado. As referências exigem inox ou descrevem apenas cromado; não se presumiu equivalência desses materiais/tratamentos nem se rejeitou por marca.

Nos três pares de papel, ambos os agentes mantiveram insuficiência: o TR UFC exige **material alcalino**, atributo não demonstrado nas provas examinadas das referências. Formato A4, branco, 75 g/m² e embalagem de 500 folhas foram conferidos. Mesmo Report/Report não foi usado para completar composição ausente. A diferença de quantidade entre TR UFC de 2024 e resultado/relação do item também foi preservada, sem correção silenciosa do quantitativo homologado.

A consolidação dos 740 pares registra:

| Estado | Pares |
|---|---:|
| Insuficiência com concordância | 57 |
| Divergência bloqueada | 15 |
| Rejeição com concordância | 2 |
| Rejeição histórica preservada | 2 |
| Ainda sem revisão documental concluída | 664 |
| Liberado | **0** |

Todos os 7.210 alvos foram preservados na cobertura, com pendências, revisões parciais, inelegibilidade e ausência de par separados. Os três anos têm zero par liberado. As outras 3.941 observações com ano de preço fora do recorte ou desconhecido continuam explícitas, em vez de receber um ano inferido.

## Artefatos e reprodução

Pacote e pareceres: `data/stage2-review/3053a31a18ad45b49aecd782391d3da4/`. Os diretórios `primary/`, `independent/`, `primary-v2/`, `independent-v2/`, `primary-additional/`, `independent-additional/`, `primary-paper/` e `independent-paper/` preservam suas versões. `supplemental-evidence-v2.json` contém o complemento factual, sem veredito primário.

Índices dirigidos:

- `data/document-text/4cf63c7713b349a1ad695260df330494/`: oito pares iniciais, 13 anexos.
- `data/document-text/38d5b6746eea4fc89b23f25b1bb62cfc/`: três cadeados, cinco anexos, incluindo RAR aninhado.
- `data/document-text/a39db3e068404a5b9f1047f039018fcd/`: três pares de papel, cinco anexos; dois anexos já usados no lote de cadeados.

O pacote inicial foi preparado pelo script específico do snapshot [`prepare_stage2_review.py`](../scripts/prepare_stage2_review.py). [`assess_stage2_sources.py`](../scripts/assess_stage2_sources.py) apenas confere registros e produz pendências conservadoras; não gera aceitações por coincidência de campos. Decisões substantivas foram anotadas após leitura e preservadas junto aos pareceres.

[`extract_document_text.py`](../scripts/extract_document_text.py) exige plano com pares, dimensões faltantes e justificativa. Trata PDFs e membros de ZIPs/contêineres sem transformar nomes internos em caminhos de saída. `pypdf` extrai texto, sem OCR; o 7-Zip é opcional, com binário/origem/hash registrados. Os dois RAR/7z inicialmente pendentes também passaram por [conferência nativa de integridade](evidence/archive-formats-20261116.json), sem aprovação de conteúdo ou equivalência.

Para repetir a consolidação sobre os pareceres preservados, a partir da raiz do repositório:

```sh
stage2_packet=data/stage2-review/3053a31a18ad45b49aecd782391d3da4
uv run python scripts/finalize_stage2.py \
  --analysis data/analysis/9ebe8c97ed2a43029f05a6296c313b13 \
  --packet "$stage2_packet" \
  --primary-directory "$stage2_packet/primary" \
  --independent-directory "$stage2_packet/independent" \
  --primary-amendment "$stage2_packet/primary-v2" \
  --independent-amendment "$stage2_packet/independent-v2" \
  --primary-additional "$stage2_packet/primary-additional" \
  --independent-additional "$stage2_packet/independent-additional" \
  --additional-batches "$stage2_packet/additional_batches.json" \
  --text-directory data/document-text/4cf63c7713b349a1ad695260df330494 \
  --historical-directory data/comparability/fc5258671742407f8e5768df9ef10930
```

Cada execução gera outro diretório, preserva o código utilizado e verifica arquivos congelados, vínculo das observações ao mart, partições por compra, dimensões/evidências, autoria distinta e critérios de liberação. O programa verifica integridade e aplica decisões; não certifica a veracidade substantiva de um trecho apenas por ele ter campos preenchidos.

As saídas incluem `stage2_pairs.*`, `stage2_coverage.*`, `document_evidence.*`, `stage2_review_history.json`, `pending_evidence.json`, `matching_quality.json`, `validated_pairs.*` e `stage2_manifest.json`. A tabela de pares liberados está vazia, com esquema definido. Caminho atual e hashes estão na evidência consolidada e no roteiro.

Verificação final: 135 testes aprovados e um live ignorado; Ruff e mypy aprovados. O verificador somente de leitura conferiu 454 entradas/provas, 41 saídas, 740 pares, 7.210 alvos e zero liberações. Dados locais são ignorados pelo Git; preservar também caches, originais, índices e pareceres para reproduzir essa verificação.

## Bloqueio e próxima ação

O manifesto registra `validation_execution_complete=true`, `stage_2_complete=false`, `statistical_preparation_ready=false` e `blocked_no_independently_confirmed_pair`. Há infraestrutura e resultado de avaliação, mas ainda falta a comprovação que permita liberar comparações.

A prioridade é obter proposta vencedora ou ficha técnica ligada à compra/item/fornecedor dos três pares de papel, demonstrando o material alcalino. Atributo desconhecido não pode ser preenchido pela marca, pelo catálogo genérico ou por ficha atual sem vínculo ao produto ofertado. Nova evidência exige novos pareceres e confirmação independente, preservando os anteriores. Os demais casos conservam suas lacunas específicas; não é necessário retomar toda a coleta ou ler todos os PDFs para resolver esses itens.
