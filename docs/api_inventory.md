# Inventário técnico — 2026-11-09

Contrato oficial: https://dadosabertos.compras.gov.br/v3/api-docs (cópia em evidence/). Métodos abaixo: GET público, sem credencial. Não há limite de taxa explícito no contrato consultado; padrão local: 30/min. Timeouts, 429 e 5xx: retentativas limitadas, Retry-After e backoff; 4xx definitivos não são repetidos. JSON inesperado interrompe a operação.

Paginação Compras: `resultado`, `totalRegistros`, `totalPaginas`, `paginasRestantes`, primeira página 1. Rotas _Id não documentam paginação: exigimos resposta completa (não acrescentamos parâmetros fictícios). Janelas limitadas a 365 dias conforme HTTP 400 real. Cada página é salva antes de avançar.

UASG confirmada: 153045 / UNIVERSIDADE FEDERAL DO CEARA / órgão 26233 / CNPJ 07272636000131. A resposta de contratações traz codigoOrgao=57119: divergência de domínio; filtrar por UASG, sem exigir 26233 nessa rota.

## /modulo-uasg/1_consultarUasg

GET https://dadosabertos.compras.gov.br/modulo-uasg/1_consultarUasg

Recurso/operação: consultarUasg. Objetivo: 05 - UASG.

Parâmetros e filtros (obrigatórios marcados):

- `pagina`: {"type": "integer", "format": "int32", "default": 1}
- `codigoUasg`: {"type": "string"}
- `usoSisg`: {"type": "boolean"}
- `cnpjCpfOrgao`: {"type": "string"}
- `cnpjCpfOrgaoVinculado`: {"type": "string"}
- `cnpjCpfOrgaoSuperior`: {"type": "string"}
- `siglaUf`: {"type": "string"}
- `statusUasg`: {"type": "boolean"} **obrigatório**

Campos do contrato `DmCorpUasgDTO` (ausência real não será preenchida):

`codigoUasg`: string, `nomeUasg`: string, `usoSisg`: boolean, `adesaoSiasg`: boolean, `siglaUf`: string, `codigoMunicipio`: integer, `codigoMunicipioIbge`: integer, `nomeMunicipioIbge`: string, `codigoUnidadePolo`: integer, `nomeUnidadePolo`: string, `codigoUnidadeEspelho`: integer, `nomeUnidadeEspelho`: string, `uasgCadastradora`: boolean, `cnpjCpfUasg`: string, `codigoOrgao`: integer, `cnpjCpfOrgao`: string, `cnpjCpfOrgaoVinculado`: string, `cnpjCpfOrgaoSuperior`: string, `codigoSiorg`: string, `statusUasg`: boolean, `dataImplantacaoSidec`: string, `dataHoraMovimento`: string

## /modulo-contratacoes/1_consultarContratacoes_PNCP_14133

GET https://dadosabertos.compras.gov.br/modulo-contratacoes/1_consultarContratacoes_PNCP_14133

Recurso/operação: consultarContratacoes_PNCP_14133. Objetivo: 07 - CONTRATAÇÕES.

Parâmetros e filtros (obrigatórios marcados):

- `pagina`: {"type": "integer", "format": "int32", "default": 1, "minimum": 1}
- `tamanhoPagina`: {"type": "integer", "format": "int32", "default": 10, "maximum": 500, "minimum": 10}
- `unidadeOrgaoCodigoUnidade`: {"type": "string"}
- `codigoOrgao`: {"type": "integer", "format": "int32"}
- `orgaoEntidadeCnpj`: {"type": "string"}
- `dataPublicacaoPncpInicial`: {"type": "string", "description": "YYYY-MM-DD"} **obrigatório** — YYYY-MM-DD
- `dataPublicacaoPncpFinal`: {"type": "string", "description": "YYYY-MM-DD"} **obrigatório** — YYYY-MM-DD
- `codigoModalidade`: {"type": "integer", "format": "int32"} **obrigatório**
- `unidadeOrgaoCodigoIbge`: {"type": "integer"}
- `unidadeOrgaoUfSigla`: {"type": "string"}
- `dataAualizacaoPncp`: {"type": "string", "description": "YYYY-MM-DD"} — YYYY-MM-DD
- `amparoLegalCodigoPncp`: {"type": "integer", "format": "int32"}
- `contratacaoExcluida`: {"type": "boolean"}

Campos do contrato `VwFtPNCPCompraDTO` (ausência real não será preenchida):

`idCompra`: string, `numeroControlePNCP`: string, `anoCompraPncp`: integer, `sequencialCompraPncp`: integer, `orgaoEntidadeCnpj`: string, `orgaoSubrogadoCnpj`: string, `codigoOrgao`: integer, `orgaoEntidadeRazaoSocial`: string, `orgaoSubrogadoRazaoSocial`: string, `orgaoEntidadeEsferaId`: string, `orgaoSubrogadoEsferaId`: string, `orgaoEntidadePoderId`: string, `orgaoSubrogadoPoderId`: string, `unidadeOrgaoCodigoUnidade`: string, `unidadeSubrogadaCodigoUnidade`: string, `unidadeOrgaoNomeUnidade`: string, `unidadeSubrogadaNomeUnidade`: string, `unidadeOrgaoUfSigla`: string, `unidadeSubrogadaUfSigla`: string, `unidadeOrgaoMunicipioNome`: string, `unidadeSubrogadaMunicipioNome`: string, `unidadeOrgaoCodigoIbge`: integer, `unidadeSubrogadaCodigoIbge`: integer, `numeroCompra`: string, `modalidadeIdPncp`: integer, `codigoModalidade`: integer, `modalidadeNome`: string, `srp`: boolean, `modoDisputaIdPncp`: integer, `codigoModoDisputa`: integer, `amparoLegalCodigoPncp`: integer, `amparoLegalNome`: string, `amparoLegalDescricao`: string, `informacaoComplementar`: string, `processo`: string, `objetoCompra`: string, `existeResultado`: boolean, `orcamentoSigilosoCodigo`: integer, `orcamentoSigilosoDescricao`: string, `situacaoCompraIdPncp`: integer, `situacaoCompraNomePncp`: string, `tipoInstrumentoConvocatorioCodigoPncp`: integer, `tipoInstrumentoConvocatorioNome`: string, `modoDisputaNomePncp`: string, `valorTotalEstimado`: number, `valorTotalHomologado`: number, `dataInclusaoPncp`: string, `dataAtualizacaoPncp`: string, `dataPublicacaoPncp`: string, `dataAberturaPropostaPncp`: string, `dataEncerramentoPropostaPncp`: string, `contratacaoExcluida`: boolean

## /modulo-contratacoes/2.1_consultarItensContratacoes_PNCP_14133_Id

GET https://dadosabertos.compras.gov.br/modulo-contratacoes/2.1_consultarItensContratacoes_PNCP_14133_Id

Recurso/operação: consultarItensContratacoes_PNCP_14133_Id. Objetivo: 07 - CONTRATAÇÕES.

Parâmetros e filtros (obrigatórios marcados):

- `tipo`: {"type": "string", "enum": ["idCompra", "numeroControlePNCPCompra"]} **obrigatório**
- `codigo`: {"type": "string"} **obrigatório**
- `idCompraItem`: {"type": "string"}
- `dataAtualizacaoPncp`: {"type": "string", "description": "YYYY-MM-DD"} — YYYY-MM-DD

Campos do contrato `VwFtPNCPCompraItemDTO` (ausência real não será preenchida):

`idCompra`: string, `idCompraItem`: string, `idContratacaoPNCP`: string, `unidadeOrgaoCodigoUnidade`: string, `orgaoEntidadeCnpj`: string, `numeroItemPncp`: integer, `numeroItemCompra`: integer, `numeroGrupo`: integer, `descricaoResumida`: string, `materialOuServico`: string, `materialOuServicoNome`: string, `codigoClasse`: integer, `codigoGrupo`: integer, `codItemCatalogo`: integer, `descricaodetalhada`: string, `unidadeMedida`: string, `orcamentoSigiloso`: boolean, `itemCategoriaIdPncp`: integer, `itemCategoriaNome`: string, `criterioJulgamentoIdPncp`: integer, `criterioJulgamentoNome`: string, `situacaoCompraItem`: string, `situacaoCompraItemNome`: string, `tipoBeneficio`: string, `tipoBeneficioNome`: string, `incentivoProdutivoBasico`: boolean, `quantidade`: number, `valorUnitarioEstimado`: number, `valorTotal`: number, `temResultado`: boolean, `codFornecedor`: string, `nomeFornecedor`: string, `quantidadeResultado`: number, `valorUnitarioResultado`: number, `valorTotalResultado`: number, `dataInclusaoPncp`: string, `dataAtualizacaoPncp`: string, `dataResultado`: string, `margemPreferenciaNormal`: boolean, `percentualMargemPreferenciaNormal`: number, `margemPreferenciaAdicional`: boolean, `percentualMargemPreferenciaAdicional`: number, `codigoNCM`: string, `descricaoNCM`: string, `numeroControlePNCPCompra`: string, `codigoPdm`: string, `nomePdm`: string

## /modulo-contratacoes/3.1_consultarResultadoItensContratacoes_PNCP_14133_Id

GET https://dadosabertos.compras.gov.br/modulo-contratacoes/3.1_consultarResultadoItensContratacoes_PNCP_14133_Id

Recurso/operação: consultarResultadoItensContratacoes_PNCP_14133_Id. Objetivo: 07 - CONTRATAÇÕES.

Parâmetros e filtros (obrigatórios marcados):

- `tipo`: {"type": "string", "enum": ["idCompra", "numeroControlePNCPCompra"]} **obrigatório**
- `codigo`: {"type": "string"} **obrigatório**
- `idCompraItem`: {"type": "string"}
- `dataAtualizacaoPncp`: {"type": "string", "description": "YYYY-MM-DD"} — YYYY-MM-DD

Campos do contrato `VwDmPNCPItemResultadoDTO` (ausência real não será preenchida):

`idCompraItem`: string, `idCompra`: string, `idContratacaoPNCP`: string, `unidadeOrgaoCodigoUnidade`: string, `unidadeOrgaoUfSigla`: string, `numeroItemPncp`: integer, `sequencialResultado`: integer, `niFornecedor`: string, `tipoPessoa`: string, `nomeRazaoSocialFornecedor`: string, `codigoPais`: string, `indicadorSubcontratacao`: boolean, `ordemClassificacaoSrp`: integer, `quantidadeHomologada`: number, `valorUnitarioHomologado`: number, `valorTotalHomologado`: number, `percentualDesconto`: number, `situacaoCompraItemResultadoId`: integer, `situacaoCompraItemResultadoNome`: string, `motivoCancelamento`: string, `porteFornecedorId`: integer, `porteFornecedorNome`: string, `naturezaJuridicaNome`: string, `naturezaJuridicaId`: string, `dataInclusaoPncp`: string, `dataAtualizacaoPncp`: string, `dataCancelamentoPncp`: string, `dataResultadoPncp`: string, `numeroControlePNCPCompra`: string, `orgaoEntidadeCnpj`: string, `aplicacaoMargemPreferencia`: boolean, `amparoLegalMargemPreferenciaId`: integer, `amparoLegalMargemPreferenciaNome`: string, `aplicacaoBeneficioMeepp`: boolean, `aplicacaoCriterioDesempate`: boolean, `amparoLegalCriterioDesempateId`: integer, `amparoLegalCriterioDesempateNome`: string, `moedaEstrangeiraId`: integer, `dataCotacaoMoedaEstrangeira`: string, `valorNominalMoedaEstrangeira`: number, `paisOrigemProdutoServicoId`: string, `timezoneCotacaoMoedaEstrangeira`: string

## /modulo-legado/1_consultarLicitacao

GET https://dadosabertos.compras.gov.br/modulo-legado/1_consultarLicitacao

Recurso/operação: consultarLicitacao. Objetivo: 06 - LEGADO.

Parâmetros e filtros (obrigatórios marcados):

- `pagina`: {"type": "integer", "format": "int32", "default": 1, "minimum": 1}
- `tamanhoPagina`: {"type": "integer", "format": "int32", "default": 10, "maximum": 500, "minimum": 10}
- `uasg`: {"type": "integer", "format": "int32"}
- `numero_aviso`: {"type": "integer", "format": "int32"}
- `modalidade`: {"type": "integer", "format": "int32"}
- `data_publicacao_inicial`: {"type": "string", "description": "YYYY-MM-DD"} **obrigatório** — YYYY-MM-DD
- `data_publicacao_final`: {"type": "string", "description": "YYYY-MM-DD"} **obrigatório** — YYYY-MM-DD
- `pertence14133`: {"type": "boolean"}

Campos do contrato `TbVwLicitacaoDTO` (ausência real não será preenchida):

`id_compra`: string, `identificador`: string, `numero_processo`: string, `uasg`: integer, `modalidade`: integer, `nome_modalidade`: string, `numero_aviso`: integer, `situacao_aviso`: string, `tipo_pregao`: string, `tipo_recurso`: string, `nome_responsavel`: string, `funcao_responsavel`: string, `numero_itens`: integer, `valor_estimado_total`: number, `valor_homologado_total`: number, `informacoes_gerais`: string, `objeto`: string, `endereco_entrega_edital`: string, `codigo_municipio_uasg`: integer, `data_abertura_proposta`: string, `data_entrega_edital`: string, `data_entrega_proposta`: string, `data_publicacao`: string, `dt_alteracao`: string, `pertence14133`: boolean

## /modulo-legado/2.1_consultarItemLicitacao_Id

GET https://dadosabertos.compras.gov.br/modulo-legado/2.1_consultarItemLicitacao_Id

Recurso/operação: consultarItemLicitacao_Id. Objetivo: 06 - LEGADO.

Parâmetros e filtros (obrigatórios marcados):

- `id_compra`: {"type": "string"} **obrigatório**
- `id_compra_item`: {"type": "string"}
- `dt_alteracao`: {"type": "string", "description": "YYYY-MM-DD"} — YYYY-MM-DD

Campos do contrato `TbVwItemLicitacaoDTO` (ausência real não será preenchida):

`numero_licitacao`: string, `uasg`: integer, `nome_uasg`: string, `modalidade`: integer, `nome_modalidade`: string, `numero_aviso`: integer, `numero_item_licitacao`: integer, `codigo_item_material`: integer, `nome_material`: string, `codigo_item_servico`: integer, `nome_servico`: string, `cnpj_fornecedor`: string, `nome_fornecedor`: string, `quantidade`: number, `unidade`: string, `descricao_item`: string, `beneficio`: string, `valor_estimado`: number, `decreto_7174`: string, `criterio_julgamento`: string, `cpf_vencedor`: string, `nome_vencedor_pf`: string, `sustentavel`: integer, `dt_alteracao`: string, `id_compra`: string, `id_compra_item`: string

## /modulo-legado/5_consultarComprasSemLicitacao

GET https://dadosabertos.compras.gov.br/modulo-legado/5_consultarComprasSemLicitacao

Recurso/operação: consultarComprasSemLicitacao. Objetivo: 06 - LEGADO.

Parâmetros e filtros (obrigatórios marcados):

- `pagina`: {"type": "integer", "format": "int32", "default": 1, "minimum": 1}
- `tamanhoPagina`: {"type": "integer", "format": "int32", "default": 10, "maximum": 500, "minimum": 10}
- `dt_ano_aviso`: {"type": "integer", "format": "int32"} **obrigatório**
- `nu_aviso_licitacao`: {"type": "integer", "format": "int64"}
- `co_modalidade_licitacao`: {"type": "integer", "format": "int32"}
- `co_orgao`: {"type": "string"}
- `co_orgao_superior`: {"type": "string"}
- `co_uasg`: {"type": "integer", "format": "int64"}
- `dtDeclaracaoDispensaInicial`: {"type": "string", "description": "YYYY-MM-DD"} — YYYY-MM-DD
- `dtDeclaracaoDispensaFinal`: {"type": "string", "description": "YYYY-MM-DD"} — YYYY-MM-DD
- `dtRatificacao`: {"type": "string", "description": "YYYY-MM-DD"} — YYYY-MM-DD
- `dtPublicacao`: {"type": "string", "description": "YYYY-MM-DD"} — YYYY-MM-DD
- `pertence14133`: {"type": "boolean"}

Campos do contrato `TbVwComprasSemLicitacaoDTO` (ausência real não será preenchida):

`id_compra`: string, `co_orgao`: string, `co_orgao_superior`: string, `co_uasg`: integer, `no_ausg`: string, `co_modalidade_licitacao`: integer, `ds_lei`: string, `nu_processo`: string, `qt_total_item`: integer, `vr_estimado`: number, `nu_aviso_licitacao`: integer, `ds_objeto_licitacao`: string, `ds_fundamento_legal`: string, `ds_justificativa`: string, `no_responsavel_decl_disp`: string, `no_cargo_resp_decl_disp`: string, `no_responsavel_ratificacao`: string, `no_cargo_resp_ratificacao`: string, `dt_declaracao_dispensa`: string, `dt_ratificacao`: string, `dt_publicacao`: string, `dt_ano_aviso`: integer, `dt_alteracao`: string, `pertence14133`: boolean

## /modulo-legado/6.1_consultarItensComprasSemLicitacao_Id

GET https://dadosabertos.compras.gov.br/modulo-legado/6.1_consultarItensComprasSemLicitacao_Id

Recurso/operação: consultarItensComprasSemLicitacao_Id. Objetivo: 06 - LEGADO.

Parâmetros e filtros (obrigatórios marcados):

- `id_compra`: {"type": "string"} **obrigatório**
- `id_compra_item`: {"type": "string"}
- `dt_alteracao`: {"type": "string", "description": "YYYY-MM-DD"} — YYYY-MM-DD

Campos do contrato `TbVwCompraItensSemLicitacaoDTO` (ausência real não será preenchida):

`co_conjunto_materiais`: integer, `co_servico`: integer, `ds_detalhada`: string, `in_tipo_fornecedor_vencedor`: string, `no_fornecedor_vencedor`: string, `no_conjunto_materiais`: string, `no_marca_material`: string, `no_servico`: string, `no_unidade_medida`: string, `nu_cnpj_vencedor`: string, `nu_cpf_vencedor`: string, `qt_material_alt`: integer, `vr_estimado`: number, `in_material_servico`: string, `dt_publicacao`: string, `id_compra`: string, `id_compra_item`: string, `co_uasg`: integer, `co_modalidade_licitacao`: integer, `no_modalidade_licitacao`: string, `nu_aviso_licitacao`: integer, `dt_ano_aviso_licitacao`: integer, `nu_inciso`: string, `nu_processo`: string, `qt_total_item`: integer, `ds_objeto_licitacao`: string, `ds_fundamento_legal`: string, `ds_justificativa`: string, `nu_cpf_resp_decl_disp`: string, `nu_cpf_resp_ratificacao`: string, `nu_cpf_resp_publicacao`: string, `no_responsavel_decl_disp`: string, `no_cargo_resp_decl_disp`: string, `no_responsavel_ratificacao`: string, `no_cargo_resp_ratificacao`: string, `nu_item_material`: integer, `vr_estimado_item`: number, `ds_fabricante`: string, `dt_alteracao`: string, `co_orgao`: string

## /modulo-pesquisa-preco/1_consultarMaterial

GET https://dadosabertos.compras.gov.br/modulo-pesquisa-preco/1_consultarMaterial

Recurso/operação: consultarMaterial. Objetivo: 03 - PESQUISA DE PREÇO - PREÇOS PRATICADOS.

Parâmetros e filtros (obrigatórios marcados):

- `pagina`: {"type": "integer", "format": "int32", "default": 1, "minimum": 1}
- `tamanhoPagina`: {"type": "integer", "format": "int32", "default": 10, "maximum": 500, "minimum": 10}
- `tipo`: {"type": "string", "enum": ["codigoItemCatalogo", "codigoPdm"]} **obrigatório**
- `codigo`: {"type": "string"} **obrigatório**
- `codigoUasg`: {"type": "string"}
- `estado`: {"type": "string"}
- `codigoMunicipio`: {"type": "integer", "format": "int32"}
- `dataResultado`: {"type": "boolean", "default": false}
- `codigoClasse`: {"type": "integer", "format": "int32"}
- `poder`: {"type": "string"}
- `esfera`: {"type": "string"}
- `idCompra`: {"type": "string"}
- `dataCompraInicio`: {"type": "string", "description": "YYYY-MM-DD"} — YYYY-MM-DD
- `dataCompraFim`: {"type": "string", "description": "YYYY-MM-DD"} — YYYY-MM-DD

Campos do contrato `FtPesqPrecoCompraMaterialDTO` (ausência real não será preenchida):

`idCompra`: integer, `dataCompra`: string, `forma`: string, `modalidade`: integer, `dataHoraAtualizacaoCompra`: string, `idItemCompra`: integer, `numeroItemCompra`: integer, `niFornecedor`: string, `codigoItemCatalogo`: integer, `quantidade`: number, `precoUnitario`: number, `descricaoItem`: string, `siglaUnidadeFornecimento`: string, `nomeUnidadeFornecimento`: string, `capacidadeUnidadeFornecimento`: number, `siglaUnidadeMedida`: string, `nomeUnidadeMedida`: string, `criterioJulgamento`: string, `percentualMaiorDesconto`: number, `nomeFornecedor`: string, `marca`: string, `dataResultado`: string, `dataHoraAtualizacaoItem`: string, `codigoUasg`: string, `nomeUasg`: string, `codigoOrgao`: integer, `nomeOrgao`: string, `estado`: string, `codigoMunicipio`: integer, `municipio`: string, `poder`: string, `esfera`: string, `dataHoraAtualizacaoUasg`: string, `codigoClasse`: integer, `nomeClasse`: string, `idCompraItem`: string, `objetoCompra`: string, `descricaoDetalhadaItem`: string, `dataAtualizacaoFato`: string, `codigoPdm`: string, `nomePdm`: string

## /modulo-material/4_consultarItemMaterial

GET https://dadosabertos.compras.gov.br/modulo-material/4_consultarItemMaterial

Recurso/operação: consultarItemMaterial. Objetivo: 01 - CATÁLOGO - MATERIAL.

Parâmetros e filtros (obrigatórios marcados):

- `pagina`: {"type": "integer", "format": "int32", "default": 1, "minimum": 1}
- `tamanhoPagina`: {"type": "integer", "format": "int32", "default": 10, "maximum": 500, "minimum": 10}
- `codigoItem`: {"type": "integer", "format": "int64"}
- `codigoGrupo`: {"type": "integer", "format": "int64"}
- `codigoClasse`: {"type": "integer", "format": "int64"}
- `codigoPdm`: {"type": "integer", "format": "int64"}
- `descricaoItem`: {"type": "string"}
- `statusItem`: {"type": "boolean"}
- `bps`: {"type": "boolean", "default": false}
- `codigo_ncm`: {"type": "string"}

Campos do contrato `DmMaterialItemDTO` (ausência real não será preenchida):

`codigoItem`: integer, `codigoGrupo`: integer, `nomeGrupo`: string, `codigoClasse`: integer, `nomeClasse`: string, `codigoPdm`: integer, `nomePdm`: string, `descricaoItem`: string, `statusItem`: boolean, `itemSustentavel`: boolean, `codigo_ncm`: string, `descricao_ncm`: string, `aplica_margem_preferencia`: boolean, `dataHoraAtualizacao`: string

## Identidade e relacionamentos

Compras modernas: idCompra; itens: idCompraItem; resultados: idCompraItem + sequencialResultado + niFornecedor. Legado: id_compra; itens: id_compra_item. Catálogo: codigoItem; preços: idCompraItem + niFornecedor (confirmar campos reais). CATMAT só para material, nunca código CATSER. PNCP: numeroControlePNCP, CNPJ + anoCompraPncp + sequencialCompraPncp; associação apenas se o controle retornado coincide. Recursos sem identidade são mantidos em quarentena.

## PNCP complementar

GET https://pncp.gov.br/api/consulta/v1/orgaos/{cnpj}/compras/{ano}/{sequencial}. Obrigatórios: cnpj string, ano integer, sequencial integer. Sem paginação, autenticação ou limite explícito no OpenAPI. Chave numeroControlePNCP. Resposta objeto de contratação. Usa os identificadores oficiais retornados pelo Compras; não realiza manutenção. Contrato salvo em evidence/pncp-openapi.json. Itens e resultados serão obtidos do Compras, não de rotas PNCP presumidas.

## Portal da Transparência — investigado, execução condicionada

**Atualização 11/11/2026:** a condição abaixo refere-se à integração financeira autenticada. Compras/licitações passaram a ser adquiridas também por downloads públicos mensais sem chave, descritos em [acquisition_completion.md](acquisition_completion.md). Páginas de descoberta: `https://portaldatransparencia.gov.br/download-de-dados/licitacoes` e `/download-de-dados/compras`; links mensais acrescentam `/AAAAMM` e redirecionam ao arquivo oficial da CGU. O catálogo de licitações anuncia até abril de 2024; não inferir cobertura posterior. Alguns links de compras responderam HTTP 405 com página de verificação humana na execução, registrada como parcial.

Além das rotas financeiras, o OpenAPI oficial contém `GET /api-de-dados/licitacoes/por-ug-modalidade-numero` (codigoUG, numero e codigoModalidade), `/licitacoes/itens-licitados` (id e pagina) e `/licitacoes` (codigoOrgao e pagina, datas opcionais). Isso confirma que o Portal também oferece dados de compras por UG; a ausência de chave não impede a alternativa dos ZIPs. A API de dados não foi executada com autenticação nesta entrega.

Contrato https://api.portaldatransparencia.gov.br/v3/api-docs. GET /api-de-dados/licitacoes/empenhos: codigoUG, numero, codigoModalidade, pagina obrigatórios. GET /api-de-dados/despesas/itens-de-empenho: codigoDocumento, pagina obrigatórios. GET /api-de-dados/despesas/documentos: dataEmissao, fase, pagina obrigatórios; unidadeGestora, gestao opcionais. Autenticação chave-api-dados. Sem chave configurada, não consultar dados nem presumir vínculos. Empenho, liquidação e pagamento permanecem etapas distintas; integração financeira não habilitada nesta versão sem validar respostas autenticadas e identidade. Métricas financeiras indisponíveis, não zero.

## Escopo e limites

Compras diretas legadas exigem ano do aviso; filtro temporal local usa data de publicação quando disponível e mantém datas desconhecidas com ressalva. Preços praticados não significam pagamentos. Referências filtradas por CATMAT e esfera federal; sem equiparação automática de unidades, descrições ou condições. Marca/modelo não inferidos de texto. Datas locais sem timezone não são convertidas silenciosamente para UTC. Categorias apenas marcam seleção analítica, sem descartar registros.

## Validação real das rotas (09/11/2026)

| Recurso | Parâmetros de teste | Resposta observada |
|---|---|---|
| UASG | codigoUasg=153045, statusUasg=true, pagina=1 | Um cadastro, nome e órgão confirmados |
| Contratações | unidadeOrgaoCodigoUnidade=153045, codigoModalidade=5, datas 2025-01-01/2025-12-31, tamanhoPagina=10 | 56 registros anunciados, seis páginas; primeira página consultada na amostra |
| Itens modernos _Id | tipo=idCompra, codigo=15304506900012025 | Lista de materiais, CATMAT, PDM, quantidade e preços estimados |
| Resultados _Id | tipo=idCompra, codigo=15304506900012025 | Quantidade e valores homologados separados, sequencialResultado e fornecedor |
| Licitações legadas | uasg=153045, datas 2023-01-01/2023-12-31, pagina=1, tamanhoPagina=10 | Compras publicadas em 2023, inclusive compras cujo identificador termina em 2022 |
| Itens legados _Id | id_compra=15304505000012023 | Dois itens de serviço; valor_estimado sem semântica unitária explícita |
| Compras diretas | co_uasg=153045, dt_ano_aviso=2023, pagina=1, tamanhoPagina=10 | Dez registros da primeira página; datas de publicação frequentemente nulas |
| Itens diretos _Id | id_compra=15304507000032023 e demais compras da amostra 2023 | Itens recuperados; preços legados preservados sem reinterpretação |
| Referências | tipo=codigoItemCatalogo, codigo=273052, esfera=F, datas 2025-01-01/2025-12-31, pagina=1, tamanhoPagina=10 | Aquisições federais, preço, capacidade e unidade explícitos |
| Referências (paginação integral de validação) | codigo=17302, demais parâmetros acima | 25 registros em três páginas; repetição pelo cache com os mesmos registros |
| Catálogo | codigoItem=273052, pagina=1, tamanhoPagina=10 | Um material, PDM 4773, classe 6515 |
| PNCP | /v1/orgaos/07272636000131/compras/2025/5 | Controle 07272636000131-1-000005/2025 coincide com Compras |
| Transparência | Somente GET /v3/api-docs | Contrato consultado; nenhuma chamada de dados autenticada, chave ausente no diagnóstico |

Respostas ilustrativas acima são reais e preservadas em `evidence/*-sample.json`; os relatórios `quality-2023.json` e `quality-2025.json` registram os parâmetros e arquivos brutos efetivamente usados nas execuções. Não confundir essas consultas exploratórias com cobertura integral. O campo `codigoModalidade` é inteiro sem enum no OpenAPI: `MODALITIES` é uma lista configurável de consultas, não uma comprovação de exaustividade do domínio. A amostra moderna valida somente código 5 (exploração adicional validou código 6); demais modalidades precisam de avaliação na execução integral.

As rotas _Id retornaram `totalPaginas=1` inclusive com centenas de itens: não aplicar o limite padrão de tamanhoPagina dessas rotas a partir de outras operações. Foi detectada uma duplicata idêntica de idCompraItem na amostra 2025; nenhuma versão conflitante. Para versões diferentes na mesma extração, o processado seleciona a maior data de atualização da fonte quando comparável, contabiliza versões divergentes e preserva todas no bruto. Empate, ausência ou fusos incompatíveis usam a última observação; a ordem do array não constitui prova de atualização cronológica. Revisar conflitos antes de uso analítico.

## Ampliação para 2023–2025

Escopo solicitado: 2023-01-01 a 2025-12-31, inclusive. A rota de pesquisa de preços foi novamente validada com os três anos na mesma requisição, `tipo=codigoItemCatalogo,codigo=17302,tamanhoPagina=500,esfera=F`: HTTP 200, 64 registros, uma página. Também `tipo=codigoPdm,codigo=4773` aceitou os três anos e retornou 142 registros. O limite de 365 dias da descoberta de contratações **não deve ser aplicado indiscriminadamente à pesquisa de preços**. A rota de itens em lote por data de inclusão apresentou timeout >55s; não usada para substituir o detalhamento _Id. Detalhamento _Id evita perder itens incluídos fora da janela de publicação da compra. Rotas legadas são preservadas para compras sem contraparte moderna pelo mesmo idCompra.

A execução integral usa página de até 500 registros e limite local configurado de 120 requisições/minuto, sem paralelismo de requisições à mesma API, com backoff para 429. Não se encontrou limite oficial explícito no contrato; 120/min é configuração local da execução, não limite publicado pelo provedor.

### Operação final de comparação (2023–2025)

A extração comparativa usa `tipo=codigoItemCatalogo`, **CATMAT exato**, `esfera=F`, `dataCompraInicio=2023-01-01`, `dataCompraFim=2025-12-31`, `tamanhoPagina=500`, paginação integral. Consultas agrupadas por PDM foram investigadas, mas não substituem o CATMAT na pesquisa final: dados com PDM diferente ou ausente não devem desaparecer do universo de referências de um material. O inventário não assume equivalência entre produtos apenas porque pertencem ao mesmo PDM.

Metadados CATMAT/PDM/classe já disponíveis nos itens não exigem catálogo redundante; enriquecimento de catálogo prioriza códigos sem PDM. Consultas exploratórias por PDM, quando presentes no histórico bruto de execuções interrompidas, não significam que esses produtos foram adquiridos pela UFC.

Query_status registra a conclusão e confronta a quantidade recebida com `totalRegistros`. Uma resposta com divergência deixa a consulta incompleta, preserva o bruto e registra erro. A etapa `target` conclui compras/itens/resultados; a etapa completa acrescenta catálogo e referências dos materiais com aquisição identificada e dos materiais legados. O recorte por ano de publicação, com exceções explícitas para datas desconhecidas em avisos diretos, está descrito em `analysis_scope.md`.

## Complemento de itens de pregões legados — 16/11/2026

Foi incorporada a operação `GET /modulo-legado/4.1_consultarItensPregoes_Id`, existente no contrato oficial preservado e validada com respostas reais. Parâmetros: `id_compra` obrigatório; `id_compra_item` e `dt_alteracao` opcionais. O fluxo dirigido usa compra e item exatos e exige resposta `_Id` completa, sem acrescentar paginação não documentada.

O DTO `TbVwItensPregaoDTO` preserva `id_compra`, `id_compra_item`, `situacao_item`, `descricao_item`, `descricao_detalhada_item`, `quantidade_item`, `unidade_fornecimento`, `valor_estimado_item`, `menor_lance`, `valor_negociado`, `valor_homologado_item`, `fornecedor_vencedor`, `dt_adjudic`, `dt_hom`, `dt_encerramento` e `dt_alteracao`, entre outros campos. Quantidades e valores são textuais no contrato; o nome `valor_homologado_item` não demonstra sozinho se o valor é unitário. `fornecedor_vencedor` pode vir ausente e não deve ser completado por nome de empresa.

O complemento combina essa operação com os itens de licitação e de compra direta já inventariados. A modalidade vem do campo oficial da pesquisa. Os IDs numéricos da pesquisa podem perder zeros iniciais; uma representação textual alternativa é proposta apenas com evidência de `idCompraItem`, número de item e UASG, e só é confirmada quando a API devolve compra/item exatos. O identificador de partida permanece preservado.

Foram recuperados 254 itens e 217 registros de itens de pregão em 266 observações, sem promover valores estimados ou conceitos de preço. Fonte, código, contrato, valores originais, bloqueios e reprodução offline estão registrados em [legacy_evidence.md](legacy_evidence.md) e na [evidência da execução](evidence/legacy-recovery-20261116.json).
