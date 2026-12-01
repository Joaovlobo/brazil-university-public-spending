"use strict";

// Reúne os rótulos, as regras de filtro e as agregações que a interface usa para ler os dados
// do painel.
const DashboardModel = (catalog => {
  const decimal = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 2 });
  const precise = new Intl.NumberFormat("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 8 });
  const compact = new Intl.NumberFormat("pt-BR", { notation: "compact", maximumFractionDigits: 1 });
  // Fornece nomes curtos para alguns grupos do CATMAT e mantém o catálogo como fonte para os
  // demais.
  const friendlyGroups = {
    "41": "Climatização e refrigeração", "58": "Comunicação", "61": "Energia e materiais elétricos",
    "64": "Medicamentos e produtos biológicos", "65": "Saúde, odontologia e veterinária",
    "66": "Laboratório e instrumentos", "68": "Produtos químicos", "70": "Informática",
    "71": "Mobiliário", "72": "Utensílios domésticos", "73": "Equipamentos de cozinha",
    "75": "Material de escritório", "78": "Esporte e lazer", "79": "Limpeza",
    "84": "Vestuário e equipamentos individuais", "85": "Higiene", "89": "Alimentos e bebidas",
  };
  const shortClasses = {
    "6515": "Suprimentos médicos", "6520": "Odontologia", "6550": "Diagnóstico in vitro",
    "6640": "Laboratório", "6810": "Produtos químicos", "7010": "Computadores",
    "7090": "Suprimentos de informática", "8915": "Frutas e vegetais", "8950": "Condimentos",
  };
  const types = {
    homologado: "Homologado", praticado_pesquisa_preco: "Pesquisa de preços",
    contratual_portal: "Contratual · Portal", total_item_licitado_portal: "Total licitado · Portal",
    unavailable: "Sem preço observado",
  };
  const coverageNames = {
    included: "Incluída", excluded_priced: "Excluída com preço", missing: "Sem preço",
  };
  const triageNames = {
    triage_ready: "Na fila de revisão", evidence_needs_review: "Evidência a conferir",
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
  const number = value => value == null ? "—" : decimal.format(value);
  const money = value => value == null ? "—" : "R$ " + precise.format(value);
  const pct = value => value == null ? "—" : (value > 0 ? "+" : "") + number(value) + "%";
  const sign = value => value > 0 ? "up" : value < 0 ? "down" : "neutral";
  const norm = value => String(value ?? "").normalize("NFD").replace(/\p{M}/gu, "").toLocaleLowerCase("pt-BR").trim();
  const readable = value => value.toLocaleLowerCase("pt-BR").replace(/^\p{L}/u, letter =>
    letter.toLocaleUpperCase("pt-BR")).replace(/\btic\b/gu, "TIC").replace(/\s+/gu, " ");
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
  // Inclui identificadores, descrição e categorias na busca textual normalizada.
  const searchText = row => norm([
    row.description, row.catmat, row.catalog, row.item, row.purchase, row.model, row.contract,
    classLabel(row.classCode), categoryName(categoryCode(row.classCode)),
  ].join(" "));
  const names = {
    year: "Ano", classCode: "Classe", institution: "Referência", type: "Tipo de preço", unit: "Unidade",
    category: "Categoria", state: "Estado da referência",
    period: "Mês", product: "Produto", coverage: "Cobertura", triage: "Triagem", strong: "Amostra",
  };
  const matchReference = (ref, { institution, state }) =>
    (!institution || ref.institution === institution) && (!state || ref.uf === state);

  // Aplica os filtros em conjunto. O filtro geográfico verifica se a comparação possui uma
  // referência correspondente.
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
      (!filters.strong || sampleLarge(row)) &&
      (!query || searchText(row).includes(query)));
  }

  // Conta comparações, referências e universidades distintas por UF. As referências sem UF têm
  // uma contagem própria.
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
        if (!states.has(ref.uf)) states.set(ref.uf, {
          uf: ref.uf, comparisons: new Set(), references: new Set(), universities: new Set(),
        });
        const entry = states.get(ref.uf);
        entry.comparisons.add(row.id);
        entry.references.add(ref.id);
        entry.universities.add(ref.institution);
      }
    }
    const entries = [...states.values()].map(entry => ({
      uf: entry.uf, comparisons: entry.comparisons.size,
      references: entry.references.size, universities: entry.universities.size,
    })).sort((a, b) => b.comparisons - a.comparisons || a.uf.localeCompare(b.uf));
    return { entries, unlocated };
  }

  // Conta uma ligação por comparação e universidade e limita a rede às classes e instituições
  // com maior presença.
  function network(rows, filters) {
    const links = new Map();
    const universityCounts = new Map();
    const classCounts = new Map();
    rows.forEach(row => {
      classCounts.set(row.classCode, (classCounts.get(row.classCode) || 0) + 1);
      new Set(row.members.filter(ref => matchReference(ref, filters)).map(ref => ref.institution)).forEach(institution => {
        const key = row.classCode + "/" + institution;
        universityCounts.set(institution, (universityCounts.get(institution) || 0) + 1);
        const link = links.get(key);
        if (link) link.count++;
        else links.set(key, { classCode: row.classCode, institution, count: 1 });
      });
    });
    const ordered = counts => [...counts.entries()]
      .sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
    const topClasses = ordered(classCounts).slice(0, 6);
    const topUniversities = ordered(universityCounts).slice(0, 8);
    const visible = [...links.values()].filter(link =>
      topClasses.some(([code]) => code === link.classCode) &&
      topUniversities.some(([code]) => code === link.institution));
    return {
      classes: topClasses.filter(([code]) => visible.some(link => link.classCode === code)),
      universities: topUniversities.filter(([code]) => visible.some(link => link.institution === code)),
      links: visible,
    };
  }

  // Aplica a formatação e o escape de campos usados pelo arquivo exportado.
  function csv(columns, rows) {
    const cell = value => {
      if (value == null) return "";
      if (typeof value === "number") return String(value).replace(".", ",");
      if (typeof value === "object" && Object.hasOwn(value, "exact")) {
        if (!/^-?\d+(?:\.\d+)?$/u.test(value.exact)) throw new Error("Decimal inválido no CSV");
        return value.exact.replace(".", ",");
      }
      const text = Array.isArray(value) ? value.join(" | ") : String(value);
      return '"' + (/^[\s\u0000-\u001f]*[=+\-@]/u.test(text) ? "'" : "") + text.replaceAll('"', '""') + '"';
    };
    return "\uFEFF" + [columns.map(col => cell(col.label)).join(";"),
      ...rows.map(row => columns.map(col => cell(col.read(row))).join(";"))].join("\r\n");
  }

  return {
    categoryCode, categoryName, classLabel, classShort, compact, coverageNames, csv, displayYear, filter,
    labelForYear, money, names, network, norm, number, pct, reasons, sampleLarge, scopeYear,
    sign, stateCoverage, triageNames, typeLabel,
  };
})(typeof DASHBOARD_DATA === "undefined" ? { classes: {}, groups: {} } : DASHBOARD_DATA.catalog);
if (typeof module !== "undefined") module.exports = DashboardModel;
