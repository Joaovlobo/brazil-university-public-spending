# Objetivo e recorte analítico

O projeto pretende identificar anomalias nos preços unitários de itens adquiridos pela UFC, em comparação com aquisições de produtos equivalentes e com uma referência estatística de preços, incluindo compras de outras universidades. Essas anomalias serão sinais para investigação, não constatação automática de desvio de verba.

Período solicitado: **2023-01-01 a 2025-12-31**, inclusive. Unidade inicial: UASG **153045**, Universidade Federal do Ceará, órgão cadastral 26233. Este recorte não é um censo de todas as UASGs que possam integrar a UFC.

## O que os dados anteriores permitiam

As amostras de 2023 e 2025 validavam transporte, mapeamentos e recuperação. Não eram suficientes para estimar preços de referência dos itens adquiridos em 2023, 2024 e 2025. Faltavam todas as páginas da descoberta, o detalhamento integral, mais códigos CATMAT, preços observados e cobertura temporal da base comparativa.

## Critérios desta extração

- Descoberta paginada por **data de publicação**, UASG e modalidades configuradas; recursos legados diretos também usam o ano do aviso. Data de publicação desconhecida é uma limitação explícita, nunca preenchida por outra data.
- Itens e resultados completos das compras descobertas por identificador oficial. Um ID compartilhado por legado e moderno é detalhado pela rota moderna, sem fundir registros apenas por descrição.
- Todas as categorias de itens são preservadas. A pesquisa de comparadores prioriza códigos de materiais com homologação ativa e preço positivo e materiais legados cujo preço ainda precisa ser recuperado; itens sem resultado não desaparecem da camada de compras/itens.
- Pesquisa de preços **pelo CATMAT exato** e esfera federal, com os três anos em uma requisição paginada até o final. PDM é preservado e auxilia classificação, mas não substitui CATMAT na identidade do material.
- Metadados CATMAT/PDM já presentes nos itens modernos não exigem uma consulta redundante de catálogo por código. O catálogo é consultado para os códigos cujo PDM não está disponível nos itens recuperados.
- Referências incluem a própria UFC quando retornada. Outra unidade da UFC não é rotulada como outra instituição; referências de outras universidades são sinalizadas a partir do nome oficial do órgão. Hospitais EBSERH não são automaticamente classificados como universidades.
- Preços homologados, praticados na pesquisa de preços e estimados continuam separados. Nenhum estimado é usado para preencher um preço de compra ausente.
- A tabela `target_price_observations.parquet` conecta resultados aos itens e identifica preço, fornecedor, data, origem e candidatos por CATMAT/ano. A correspondência de unidade estruturada exige o mesmo item, fornecedor e preço em uma observação da pesquisa de preços.

## O que ainda pertence à próxima etapa

**Atualização de 22/11/2026:** a [consolidação acadêmica](data_consolidation.md) está concluída. Conforme orientação do usuário, a próxima etapa prioriza exploração e visualização; falhas pontuais são registradas e excluídas localmente dos grupos, sem exigir auditoria documental universal. As exigências abaixo continuam relevantes para afirmar equivalência ou estimar disparidades comparáveis, mas não bloqueiam gráficos descritivos e análises explicitamente exploratórias. O [roteiro atual](next_steps.md) define a continuidade.

Não existe um preço padrão universal identificado pela API. A referência deverá ser estimada a partir de grupos comparáveis: especificações, unidade/capacidade, marca/modelo quando pertinente, quantidade adquirida, época, localização, condições de entrega e outros atributos disponíveis. Mediana, dispersão e critérios de anomalia só devem ser calculados depois dessa validação.

O relatório `*-readiness.json` mede a disponibilidade de preços e candidatos; contagens por CATMAT/ano não certificam equivalência. A extração por publicação também não é um censo de todas as homologações de compras publicadas antes de 2023. Homologações posteriores a 2025 permanecem preservadas e recebem indicação de que estão fora do período de resultado analisado.

O PNCP complementar apresentou HTTP 429 e suas consultas foram suspensas; respostas previamente armazenadas permanecem vinculadas. A fonte principal de itens/resultados segue sendo Compras.gov.br. A execução financeira depende de acesso autenticado e vínculos ainda não validados; preço homologado ou contratado não é tratado como pagamento.
