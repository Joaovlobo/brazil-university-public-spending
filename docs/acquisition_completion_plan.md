# Plano de encerramento da aquisição — 11/11/2026

Objetivo: entregar tabelas rastreáveis para explorar disparidades de preços em compras da UASG 153045, de 2023 a 2025, mantendo explícita a diferença entre candidatura e equivalência comprovada.

1. Verificar o snapshot `90370d170cad49e5830ff1867a45ab37`, sem refazer a extração nacional nem sobrescrever seus Parquets.
2. Ampliar unidades a partir das ocorrências reais de `unit_unknown`: par e teste na própria unidade; folha e comprimento em dimensões próprias; embalagens com conteúdo explícito, incluindo saco, seringa, tubete, rolo, lata e botijão. Conflitos, kits e conteúdo desconhecido continuam pendentes.
3. Entregar um mart offline de todas as observações, grupos exploratórios por CATMAT/ano/unidade/apresentação/tipo de preço/escopo institucional, cobertura por alvo e fila de lacunas, em Parquet e CSV. Preservar preços originais e convertidos, datas, fornecedores e fontes. Estatísticas desses grupos descrevem candidatos, não são benchmarks de produtos aprovados.
4. Investigar e integrar os downloads mensais oficiais de compras do Portal da Transparência, sem exigir chave de API. Preservar arquivos, hashes, campos originais, cobertura mensal e vínculos exatos. Separar ausência no Portal, conflito e vínculo demonstrado; não usar número de processo ou descrição aproximada para preencher preço.
5. Executar testes, análise e mart no snapshot; comparar cobertura antes/depois e registrar limitações, comandos e dicionário das tabelas.

Critério de saída da aquisição: snapshot íntegro, unidade e motivo de exclusão para cada observação, tabelas completas e documentadas, fontes complementares com execução/cobertura explícitas e pendências enumeradas. Aprovação documental de produto e validação de benchmark pertencem às etapas analíticas seguintes. Falha de acesso ou lacuna na fonte complementar deve permanecer identificada no relatório, nunca ser apresentada como integração concluída.

## Resultado da execução

Etapas 1, 2, 3 e 5 concluídas. Etapa 4 implementada e executada com cobertura parcial da fonte: 33 ZIPs processados, 814 itens distintos vinculados, 19 arquivos anunciados sem download concluído e 20 meses de licitações não anunciados. A exigência de verificação humana impede concluir os downloads automáticos restantes nesta execução. Consulte [entregas, evidências e retomada](acquisition_completion.md). A aquisição principal está encerrada no recorte original; o complemento do Portal permanece explicitamente parcial.
