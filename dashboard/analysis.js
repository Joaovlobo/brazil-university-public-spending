"use strict";

/**
 * ============================================================================
 * DashboardModel — Camada de dados, formatação, filtros e agregações
 * ============================================================================
 * Responsabilidade:
 *   Fornecer funções puras de formatação (moeda, percentuais, datas, rótulos
 *   CATMAT), filtragem cruzada (`filter`), agregação geográfica por UF
 *   (`stateCoverage`), construção do grafo bipartido (`network`), links
 *   oficiais (`sourceLinks`) e exportação segura para CSV (`csv`).
 *
 *   Os gráficos em `charts.js` e o controlador em `app.js` consomem este módulo
 *   para manter a lógica de negócio separada da renderização SVG/DOM.
 */
const DashboardModel = (catalog => {
  // --------------------------------------------------------------------------
  // Formatadores numéricos em padrão brasileiro (pt-BR)
  // --------------------------------------------------------------------------
  const decimal = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 2 });
  const precise = new Intl.NumberFormat("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 8 });
  const compact = new Intl.NumberFormat("pt-BR", { notation: "compact", maximumFractionDigits: 1 });

  // --------------------------------------------------------------------------
  // Dicionários de rótulos amigáveis (grupos CATMAT, classes, tipos e motivos)
  // --------------------------------------------------------------------------
  const friendlyGroups = {
    "41": "Climatização e refrigeração",
    "58": "Comunicação",
    "61": "Energia e materiais elétricos",
    "64": "Medicamentos e produtos biológicos",
    "65": "Saúde, odontologia e veterinária",
    "66": "Laboratório e instrumentos",
    "68": "Produtos químicos",
    "70": "Informática",
    "71": "Mobiliário",
    "72": "Utensílios domésticos",
    "73": "Equipamentos de cozinha",
    "75": "Material de escritório",
    "78": "Esporte e lazer",
    "79": "Limpeza",
    "84": "Vestuário e equipamentos individuais",
    "85": "Higiene",
    "89": "Alimentos e bebidas",
  };

  const shortClasses = {
    "6515": "Suprimentos médicos",
    "6520": "Odontologia",
    "6550": "Diagnóstico in vitro",
    "6640": "Laboratório",
    "6810": "Produtos químicos",
    "7010": "Computadores",
    "7090": "Suprimentos de informática",
    "8915": "Frutas e vegetais",
    "8950": "Condimentos",
  };

  const types = {
    homologado: "Homologado",
    praticado_pesquisa_preco: "Pesquisa de preços",
    contratual_portal: "Contratual · Portal",
    total_item_licitado_portal: "Total licitado · Portal",
    unavailable: "Sem preço observado",
  };

  const coverageNames = {
    included: "Incluída",
    excluded_priced: "Excluída com preço",
    missing: "Sem preço",
  };

  const triageNames = {
    triage_ready: "Na fila de revisão",
    evidence_needs_review: "Evidência a conferir",
    no_linked_evidence: "Sem evidência vinculada",
  };

  const reasons = {
    missing_or_nonpositive_price: "Preço ausente ou não positivo",
    identity_or_provenance_missing: "Identidade ou origem insuficiente",
    price_provenance_missing: "Origem do preço ausente",
    price_semantics_unknown: "Tipo de preço desconhecido",
    price_date_unknown: "Data de preço desconhecida",
    outside_analysis_period: "Data fora do recorte",
    missing_catmat: "CATMAT ausente",
    not_material: "Registro de serviço",
    cancelled_or_inactive: "Cancelado ou inativo",
    unit_unknown: "Unidade desconhecida",
    unit_capacity_requires_review: "Capacidade da unidade a conferir",
    unit_or_conversion_unknown: "Unidade de fornecimento ou conversão desconhecida",
    description_needs_review: "Descrição técnica a conferir",
    unit_not_confirmed: "Unidade de fornecimento pendente",
    supplier_unknown: "Fornecedor ausente",
    unit_value_as_published_by_portal: "Valor unitário publicado pelo Portal",
    result_not_active: "Resultado inativo",
    result_cancelled: "Resultado cancelado",
    date_outside_scope: "Data fora do recorte",
    date_unknown: "Data não informada",
    unit_value_missing_or_nonpositive: "Sem valor unitário positivo",
    quantity_missing_or_nonpositive: "Sem quantidade positiva",
    contract_versions_differ: "Versões do contrato divergem",
    same_contract_item_in_another_archive: "Mesmo item em outro arquivo mensal",
    tender_total_context_only: "Total da licitação disponível para contexto",
    compras_item_status_conflict: "Situação do item diverge do resultado",
  };

  // --------------------------------------------------------------------------
  // Utilitários de formatação, normalização textual e acesso ao catálogo
  // --------------------------------------------------------------------------
  const number = value => value == null ? "—" : decimal.format(value);
  const money = value => value == null ? "—" : "R$ " + precise.format(value);
  const pct = value => value == null ? "—" : (value > 0 ? "+" : "") + number(value) + "%";
  const sign = value => value > 0 ? "up" : value < 0 ? "down" : "neutral";
  const norm = value => String(value ?? "").normalize("NFD").replace(/\p{M}/gu, "").toLocaleLowerCase("pt-BR").trim();
  const readable = value => value.toLocaleLowerCase("pt-BR")
    .replace(/^\p{L}/u, letter => letter.toLocaleUpperCase("pt-BR"))
    .replace(/\btic\b/gu, "TIC")
    .replace(/\s+/gu, " ");

  const categoryCode = code => catalog.classes[code]?.[0] || "unknown";
  const categoryName = code => friendlyGroups[code] ||
    (catalog.groups[code] ? readable(catalog.groups[code]) : "Sem categoria de material");
  const className = code => catalog.classes[code] ? readable(catalog.classes[code][1]) : "Sem classe de material";
  const classShort = code => shortClasses[code] || className(code);
  const classLabel = code => code && code !== "—" ? className(code) + " (" + code + ")" : className(code);
  const typeLabel = value => types[value] || value || "—";
  const sampleLarge = row => row.refCount >= 3 && row.refInstitutions >= 2;
  const displayYear = value => value || "Sem ano";
  const scopeYear = row => row.year || "unknown";
  const labelForYear = value => value === "unknown" ? "Sem ano" : value;

  // Endereços oficiais usados para montar links de auditoria nos detalhes do item
  const purchaseSearch = "https://www.gov.br/compras/pt-br/acesso-a-informacao/consulta-detalhada/consulta-detalhada";
  const priceSearch = "https://www.gov.br/compras/pt-br/sistemas/conheca-o-compras/pesquisa-de-precos/pesquisa-de-precos/";
  const catalogSearch = "https://catalogo.compras.gov.br/cnbs-web/busca";
  const transparency = "https://portaldatransparencia.gov.br";

  // --------------------------------------------------------------------------
  // Links públicos de rastreabilidade (PNCP, Compras.gov.br, Portal da Transparência)
  // --------------------------------------------------------------------------
  function sourceLinks(row) {
    const parts = /^(\d{6})\d{2}(\d{5})(\d{4})$/.exec(row.purchase || "");
    const item = parts && row.item?.startsWith(row.purchase) && /^\d{5}$/.test(row.item.slice(17))
      ? Number(row.item.slice(17))
      : null;
    const purchaseFilter = parts ? `UASG ${parts[1]} · compra ${parts[2]}/${parts[3]}` : null;
    const code = row.catmat || row.catalog;
    const catalogFilter = code ? (row.catmat ? "CATMAT " : "Código de catálogo ") + code : null;
    const archive = row.raw?.endsWith(".zip") || row.source?.startsWith(transparency + "/download-de-dados/");
    const links = [];

    if (row.type === "contratual_portal") {
      const contract = /^(\d{5})(\d{4})$/.exec(row.contract || "");
      const number = contract ? contract[1] + "/" + contract[2] : row.contract;
      links.push([
        transparency + "/contratos/consulta",
        "Consultar contrato no Portal da Transparência",
        number
          ? "Use o filtro Número contrato com " + number + " e selecione o órgão."
          : "Use os filtros Órgão e Período assinatura contrato.",
      ]);
    } else if (row.type === "total_item_licitado_portal") {
      links.push([
        transparency + "/licitacoes/consulta",
        "Consultar licitação no Portal da Transparência",
        parts
          ? `Use o filtro Número da Licitação com ${parts[2]}/${parts[3]} e selecione o órgão.`
          : "Use os filtros Órgão e Número da Licitação.",
      ]);
    }

    const control = /^(\d{14})-1-(\d{6,})\/(\d{4})$/.exec(row.pncp || "");
    if (control) {
      links.push([
        `https://pncp.gov.br/app/editais/${control[1]}/${control[3]}/${Number(control[2])}`,
        "Abrir compra no PNCP",
        row.pncpItem
          ? `Na seção Itens, procure o item nº ${row.pncpItem}.`
          : item
            ? `Na seção Itens, confira o item nº ${item} do Compras.gov.br pela descrição.`
            : "Na seção Itens, procure pela descrição.",
      ]);
    } else if (links.length === 0) {
      links.push([
        purchaseSearch,
        "Consultar compra no Compras.gov.br",
        [purchaseFilter, item ? "item nº " + item : null].filter(Boolean).join(" · "),
      ]);
    }

    if (row.type === "praticado_pesquisa_preco" || row.source?.includes("/pesquisa_precos/")) {
      links.push([
        priceSearch,
        "Consultar Pesquisa de Preços",
        catalogFilter
          ? "Em Pesquisa de Preços em Dados Abertos, busque " + catalogFilter + "."
          : "Em Pesquisa de Preços em Dados Abertos, busque pela descrição.",
      ]);
    }

    if (catalogFilter) {
      links.push([catalogSearch, "Buscar no catálogo do Compras.gov.br", "Pesquise por " + catalogFilter + "."]);
    }

    if (row.source) {
      const api = new URL(row.source);
      let label = archive ? "Baixar arquivo mensal da fonte (ZIP)" : "Abrir endereço da API de origem";
      if (api.hostname === "dadosabertos.compras.gov.br" && parts && api.pathname.startsWith("/modulo-contratacoes/")) {
        api.search = new URLSearchParams({
          tipo: "idCompra",
          codigo: row.purchase,
          ...(item ? { idCompraItem: row.item } : {}),
        });
        label = item ? "Consultar item na API (JSON)" : "Consultar compra na API (JSON)";
      } else if (
        api.hostname === "dadosabertos.compras.gov.br" &&
        api.pathname === "/modulo-pesquisa-preco/1_consultarMaterial" &&
        row.catmat
      ) {
        api.search = new URLSearchParams({
          tipo: "codigoItemCatalogo",
          codigo: row.catmat,
          ...(parts ? { idCompra: row.purchase } : {}),
        });
        label = "Consultar preços na API (JSON)";
      }
      const archiveHint = !archive
        ? null
        : api.hostname === "portaldatransparencia.gov.br"
          ? "Arquivo de dados do Portal da Transparência."
          : "Arquivo de dados abertos do Compras.gov.br.";
      links.push([api.href, label, archiveHint]);
    }

    return links;
  }

  // --------------------------------------------------------------------------
  // Filtragem cruzada (cross-filtering) compartilhada entre gráficos e tabela
  // --------------------------------------------------------------------------
  const searchText = row => norm([
    row.description, row.catmat, row.catalog, row.item, row.purchase, row.model, row.contract,
    classLabel(row.classCode), categoryName(categoryCode(row.classCode)),
  ].join(" "));

  const names = {
    year: "Ano",
    classCode: "Classe",
    institution: "Referência",
    type: "Tipo de preço",
    unit: "Unidade",
    category: "Categoria",
    state: "Estado da referência",
    period: "Mês",
    product: "Produto",
    coverage: "Cobertura",
    triage: "Triagem",
    strong: "Amostra",
    quality: "Revisão de preços",
  };

  const matchReference = (ref, { institution, state }) =>
    (!institution || ref.institution === institution) && (!state || ref.uf === state);

  // Aplica todos os filtros ativos preservando as medianas originais de cada comparação.
  function filter(rows, filters) {
    const query = norm(filters.query);
    return rows.filter(row =>
      (!filters.year || scopeYear(row) === filters.year) &&
      (!filters.category || categoryCode(row.classCode) === filters.category) &&
      (!filters.classCode || row.classCode === filters.classCode) &&
      (!filters.institution || row.institutions?.includes(filters.institution)) &&
      (!filters.state || row.members?.some(ref => matchReference(ref, filters))) &&
      (!filters.type || row.type === filters.type) &&
      (!filters.unit || row.unitGroup === filters.unit) &&
      (!filters.period || row.date?.slice(0, 7) === filters.period) &&
      (!filters.product || row.product === filters.product) &&
      (!filters.coverage || row.coverage === filters.coverage) &&
      (!filters.triage || row.triage === filters.triage) &&
      (!filters.quality || (
        filters.quality === "documented"
          ? Boolean(row.documentaryValidation)
          : (filters.quality === "pending") === (row.delta == null)
      )) &&
      (!filters.strong || sampleLarge(row)) &&
      (!query || searchText(row).includes(query))
    );
  }

  // --------------------------------------------------------------------------
  // Agregações para o Mapa do Brasil e para a Rede Bipartida (Classes × UFs/Universidades)
  // --------------------------------------------------------------------------

  // Conta comparações, referências distintas e universidades por UF para alimentar o mapa coroplético.
  function stateCoverage(rows, filters) {
    const states = new Map();
    let unlocated = 0;

    for (const row of rows) {
      for (const ref of row.members) {
        if (!matchReference(ref, filters)) continue;
        if (!ref.uf) {
          unlocated++;
          continue;
        }
        if (!states.has(ref.uf)) {
          states.set(ref.uf, {
            uf: ref.uf,
            comparisons: new Set(),
            references: new Set(),
            universities: new Set(),
          });
        }
        const entry = states.get(ref.uf);
        entry.comparisons.add(row.id);
        entry.references.add(ref.id);
        entry.universities.add(ref.institution);
      }
    }

    const entries = [...states.values()]
      .map(entry => ({
        uf: entry.uf,
        comparisons: entry.comparisons.size,
        references: entry.references.size,
        universities: entry.universities.size,
      }))
      .sort((a, b) => b.comparisons - a.comparisons || a.uf.localeCompare(b.uf));

    return { entries, unlocated };
  }

  // Constrói os nós (top 6 classes, top 8 universidades) e arestas para o grafo bipartido em `charts.network()`.
  function network(rows, filters) {
    const links = new Map();
    const universityCounts = new Map();
    const classCounts = new Map();

    rows.forEach(row => {
      classCounts.set(row.classCode, (classCounts.get(row.classCode) || 0) + 1);
      new Set(
        row.members.filter(ref => matchReference(ref, filters)).map(ref => ref.institution)
      ).forEach(institution => {
        const key = row.classCode + "/" + institution;
        universityCounts.set(institution, (universityCounts.get(institution) || 0) + 1);
        const link = links.get(key);
        if (link) link.count++;
        else links.set(key, { classCode: row.classCode, institution, count: 1 });
      });
    });

    const ordered = counts => [...counts.entries()].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
    const topClasses = ordered(classCounts).slice(0, 6);
    const topUniversities = ordered(universityCounts).slice(0, 8);
    const visible = [...links.values()].filter(link =>
      topClasses.some(([code]) => code === link.classCode) &&
      topUniversities.some(([code]) => code === link.institution)
    );

    return {
      classes: topClasses.filter(([code]) => visible.some(link => link.classCode === code)),
      universities: topUniversities.filter(([code]) => visible.some(link => link.institution === code)),
      links: visible,
    };
  }

  // --------------------------------------------------------------------------
  // Exportação CSV compatível com Excel/LibreOffice (UTF-8 BOM, separador ";")
  // --------------------------------------------------------------------------
  function csv(columns, rows) {
    const cell = value => {
      if (value == null) return "";
      if (typeof value === "number") return String(value).replace(".", ",");
      if (typeof value === "object" && Object.hasOwn(value, "exact")) {
        if (!/^-?\d+(?:\.\d+)?$/u.test(value.exact)) throw new Error("Decimal inválido no CSV");
        return value.exact.replace(".", ",");
      }
      const text = Array.isArray(value) ? value.join(" | ") : String(value);
      // Prefixa com apóstrofo valores iniciados por =, +, - ou @ para evitar injeção de fórmula
      return '"' + (/^[\s\u0000-\u001f]*[=+\-@]/u.test(text) ? "'" : "") + text.replaceAll('"', '""') + '"';
    };

    return "\uFEFF" + [
      columns.map(col => cell(col.label)).join(";"),
      ...rows.map(row => columns.map(col => cell(col.read(row))).join(";")),
    ].join("\r\n");
  }

  return {
    categoryCode,
    categoryName,
    classLabel,
    classShort,
    compact,
    coverageNames,
    csv,
    displayYear,
    filter,
    labelForYear,
    money,
    names,
    network,
    norm,
    number,
    pct,
    reasons,
    sampleLarge,
    scopeYear,
    sign,
    sourceLinks,
    stateCoverage,
    triageNames,
    typeLabel,
  };
})(typeof DASHBOARD_DATA === "undefined" ? { classes: {}, groups: {} } : DASHBOARD_DATA.catalog);

if (typeof module !== "undefined") module.exports = DashboardModel;
