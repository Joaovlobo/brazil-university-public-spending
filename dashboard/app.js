"use strict";

(() => {
  const $ = id => document.getElementById(id);
  // O HTML aplica o tema antes da primeira pintura. Aqui, o seletor passa a acompanhar as mudanças do sistema
  // e do usuário.
  const theme = $("theme-select");
  const systemTheme = matchMedia("(prefers-color-scheme: dark)");
  const applyTheme = () => {
    const root = document.documentElement;
    root.dataset.theme = theme.value === "system" ? (systemTheme.matches ? "dark" : "light") : theme.value;
  };
  theme.value = document.documentElement.dataset.themeChoice || "system";
  systemTheme.addEventListener("change", applyTheme);
  theme.addEventListener("change", () => {
    applyTheme();
    try { localStorage.setItem("ufc-color-theme", theme.value); } catch {}
  });
  $("theme-control").hidden = false;
  if (typeof DASHBOARD_DATA === "undefined" || typeof d3 === "undefined") {
    $("loading").textContent = "Gere o painel com scripts/build_dashboard.py e abra o HTML produzido em data/dashboard.";
    return;
  }

  // Os dados e as bibliotecas vêm incorporados ao HTML gerado, o que permite abrir o painel offline.
  const data = DASHBOARD_DATA, m = DashboardModel, charts = DashboardCharts;
  const years = d3.range(+data.metadata.start.slice(0, 4), +data.metadata.end.slice(0, 4) + 1).map(String);
  // Cada visão guarda seus próprios filtros para restaurá-los ao voltar a ela.
  const states = { external: {}, history: {}, coverage: {} };
  const itemKind = { service: "Serviço", material: "Material", unknown: "Categoria a conferir" };
  const formatDate = value => value ? value.slice(0, 10).split("-").reverse().join("/") : "—";
  const DASH = "—";
  const pageSize = 12;
  const controlFields = {
    "year-filter": "year", "class-filter": "classCode", "institution-filter": "institution",
    "type-filter": "type", "coverage-filter": "coverage", "unit-filter": "unit",
    "category-filter": "category", "state-filter": "state", "quality-filter": "quality",
  };
  const sortOptions = {
    comparison: [["up", "Maior diferença acima"], ["absolute", "Maior diferença absoluta"], ["down", "Maior diferença abaixo"], ["sample", "Mais referências"]],
    coverage: [["year", "Ano mais recente"], ["name", "Descrição do item"], ["unit", "Maior valor unitário"]],
    triage: [["unit", "Maior valor unitário"], ["total", "Maior valor total"], ["year", "Ano mais recente"]],
  };
  const sorting = {
    up: (a, b) => b.delta - a.delta, down: (a, b) => a.delta - b.delta,
    absolute: (a, b) => Math.abs(b.delta) - Math.abs(a.delta),
    sample: (a, b) => b.refCount - a.refCount || (b.refInstitutions || 0) - (a.refInstitutions || 0),
    unit: (a, b) => (b.price ?? -Infinity) - (a.price ?? -Infinity),
    total: (a, b) => (b.total ?? -Infinity) - (a.total ?? -Infinity),
    year: (a, b) => (b.date || b.year || "").localeCompare(a.date || a.year || ""),
    name: (a, b) => (a.description || "").localeCompare(b.description || "", "pt-BR"),
  };
  let mode = "external", page = 0, sort = "up", recordsView = "coverage", renderedRows = [];
  let lastDialogFocus = null;

  // Cria índices usados nos rótulos e no vínculo entre observações de cobertura e evidências de triagem.
  const productLabels = new Map([...data.external, ...data.history].map(row => [row.product, row.description]));
  const stateNames = Object.fromEntries(data.geography.features.map(({ properties }) =>
    [properties.uf, properties.name]));
  const stateLabel = code => stateNames[code] + " (" + code + ")";
  const institutionOptions = Object.entries(data.institutions).sort(([, a], [, b]) => a.localeCompare(b, "pt-BR"));
  const coverageId = row => row.coverageObservation || row.observation;
  const evidenceByItem = d3.group(data.evidence, coverageId);
  const coverageItems = new Map(data.coverage.map(r => [r.id, r]));
  const materialClass = row => (coverageItems.get(coverageId(row)) || row).classCode;
  const triageRows = data.evidence.filter(row => row.status === "triage_ready");
  const state = () => states[mode];
  const sourceRows = () => mode === "coverage" ? data.coverage : data[mode];
  const modelType = () => mode === "coverage" ? recordsView : "comparison";

  function el(tag, text, css) {
    const node = document.createElement(tag);
    if (text != null) node.textContent = text;
    if (css) node.className = css;
    return node;
  }

  function optionList(id, values, all) {
    const select = $(id);
    select.replaceChildren(...(all ? [new Option(all, "")] : []),
      ...values.map(([key, value]) => new Option(value, key)));
  }

  // Restringe as classes à categoria selecionada ou agrupa todas por categoria no seletor.
  function classOptions() {
    const category = state().category;
    const select = $("class-filter");
    const codes = [...new Set(sourceRows().map(row => row.classCode))]
      .filter(code => !category || m.categoryCode(code) === category)
      .sort((a, b) => m.classLabel(a).localeCompare(m.classLabel(b), "pt-BR"));
    if (category) {
      optionList("class-filter", codes.map(code => [code, m.classLabel(code)]), "Todas da categoria");
      return;
    }
    const groups = d3.group(codes, m.categoryCode);
    const options = [...groups].sort(([a], [b]) => m.categoryName(a).localeCompare(m.categoryName(b), "pt-BR"));
    select.replaceChildren(new Option("Todas as classes", ""), ...options.map(([group, classes]) => {
      const section = el("optgroup");
      section.label = m.categoryName(group);
      section.append(...classes.map(code => new Option(m.classLabel(code), code)));
      return section;
    }));
  }

  // Troca os controles, os gráficos e os textos conforme o recorte da visão.
  function configureMode() {
    const coverageMode = mode === "coverage";
    const history = mode === "history";
    const rows = sourceRows();
    const availableYears = [...new Set(rows.map(m.scopeYear))].sort();
    optionList("year-filter", availableYears.map(key => [key, m.labelForYear(key)]), "Todos");
    const categories = [...new Set(rows.map(row => m.categoryCode(row.classCode)))]
      .map(code => [code, m.categoryName(code)]).sort(([, a], [, b]) => a.localeCompare(b, "pt-BR"));
    optionList("category-filter", categories, "Todas as categorias");
    optionList("institution-filter", institutionOptions, "Todas");
    optionList("state-filter", [...new Set(data.external.flatMap(row => row.states))]
      .sort((a, b) => stateNames[a].localeCompare(stateNames[b], "pt-BR")).map(code => [code, stateLabel(code)]), "Todos");
    optionList("type-filter", [...new Set(rows.map(r => r.type))].filter(Boolean)
      .map(type => [type, m.typeLabel(type)]), "Todos");
    optionList("coverage-filter", Object.entries(m.coverageNames), "Todas");
    optionList("unit-filter", [...new Set(rows.map(r => r.unitGroup))].filter(Boolean)
      .sort((a, b) => a.localeCompare(b, "pt-BR", { numeric: true })).map(unit => [unit, unit]), "Todas");
    $("institution-field").hidden = mode !== "external";
    $("state-field").hidden = mode !== "external";
    $("type-field").hidden = coverageMode || $("type-filter").options.length < 3;
    $("unit-field").hidden = coverageMode;
    $("coverage-field").hidden = !coverageMode;
    $("quality-field").hidden = coverageMode;
    $("strength-field").hidden = mode !== "external";
    $("external-charts").hidden = coverageMode;
    $("coverage-charts").hidden = !coverageMode;
    $("network-card").hidden = mode !== "external";
    $("map-card").hidden = mode !== "external";
    $("records-field").hidden = !coverageMode;
    $("time-card").querySelector("p").textContent = history ?
      "Mediana da variação por ano posterior de cada par." : "Mediana das diferenças percentuais por mês.";
    $("scatter-card").querySelector("h2").textContent = history ?
      "Preço anterior e variação" : "Quantidade e diferença de preço";
    $("scatter-card").querySelector("p").textContent = history ?
      "Cada ponto é um par de anos. A mediana anterior usa escala logarítmica." :
      "Cada ponto é uma comparação. A quantidade usa escala logarítmica.";
    $("heat-card").querySelector("p").textContent = history ?
      "Mapa de calor da mediana das variações por classe e ano posterior." :
      "Mapa de calor da mediana das diferenças em cada célula.";
    document.querySelectorAll("[data-mode]").forEach(button => {
      button.setAttribute("aria-pressed", String(button.dataset.mode === mode));
    });
    $("search-filter").value = state().query || "";
    $("records-view").value = recordsView;
    configureSort();
  }

  // Cada tipo de registro tem opções de ordenação próprias e uma opção inicial válida.
  function configureSort() {
    const options = sortOptions[modelType()];
    if (!options.some(([value]) => value === sort)) sort = options[0][0];
    optionList("sort-filter", options);
    $("sort-filter").value = sort;
  }

  // Mantém os controles e a lista de filtros aplicados sincronizados com a seleção.
  function syncFilters() {
    const filters = state();
    if ($("class-filter").dataset.category !== String(filters.category || "") ||
        $("class-filter").dataset.mode !== mode) {
      classOptions();
      $("class-filter").dataset.category = filters.category || "";
      $("class-filter").dataset.mode = mode;
    }
    for (const [id, key] of Object.entries(controlFields)) $(id).value = filters[key] || "";
    $("strength-filter").checked = Boolean(filters.strong);
    const list = $("active-filters");
    list.replaceChildren();
    const chips = {
      year: m.labelForYear, classCode: m.classLabel, institution: key => data.institutions[key],
      category: m.categoryName, state: stateLabel,
      type: m.typeLabel, period: value => value, unit: value => value,
      product: key => (productLabels.get(key) || key).slice(0, 52),
      coverage: key => m.coverageNames[key],
      triage: key => m.triageNames[key], strong: () => "3 referências / 2 universidades",
      quality: key => key === "pending" ? "Em revisão" : "Com mediana",
    };
    for (const [key, read] of Object.entries(chips)) {
      if (!filters[key]) continue;
      const label = m.names[key] + " · " + read(filters[key]);
      const button = el("button", label + " ×");
      button.type = "button";
      button.dataset.filter = key;
      button.setAttribute("aria-label", "Remover filtro " + label);
      button.addEventListener("click", () => {
        delete filters[key];
        if (key === "year") delete filters.period;
        refresh();
        (list.querySelector("button") || $("search-filter")).focus();
      });
      list.append(button);
    }
    list.hidden = !list.children.length;
    $("reset-filters").disabled = !Object.values(filters).some(Boolean);
  }

  // Clique na mesma marca novamente para remover o filtro. Campos dependentes são limpos quando perdem o
  // contexto.
  function apply(patch, fromChart = true) {
    const filters = state();
    const entries = Object.entries(patch);
    const toggle = fromChart && entries.every(([key, value]) => filters[key] === value);
    if ("year" in patch && !("period" in patch)) delete filters.period;
    if ("coverage" in patch && patch.coverage !== "missing") delete filters.triage;
    if (patch.category && filters.classCode && m.categoryCode(filters.classCode) !== patch.category) {
      delete filters.classCode;
    }
    for (const [key, value] of entries) {
      if (toggle || !value) delete filters[key];
      else filters[key] = value;
    }
    // Selecionar itens prontos para triagem também abre a fila na tabela.
    if (patch.triage === "triage_ready" && !toggle) {
      recordsView = "triage";
      $("records-view").value = recordsView;
      configureSort();
    }
    refresh();
    if (fromChart) {
      const button = $("active-filters").querySelector("[data-filter='" + entries[0][0] + "']");
      (button || $("search-filter")).focus();
    }
  }

  // Os indicadores contam observações, pares de anos ou comparações, conforme a visão.
  function metrics(rows) {
    let values;
    if (mode === "coverage") {
      values = [
        ["Observações na seleção", rows.length],
        ["Incluídas na base limpa", rows.filter(r => r.coverage === "included").length],
        ["Sem preço na base", rows.filter(r => r.coverage === "missing").length],
        ["Com entrada na fila", rows.filter(r => r.triage === "triage_ready").length],
      ];
    } else if (mode === "history") {
      values = [
        ["Pares de anos com mediana", rows.length],
        ["Mediana posterior maior", rows.filter(r => r.delta > 0).length],
        ["Mediana posterior menor", rows.filter(r => r.delta < 0).length],
        ["Mediana das variações", m.pct(d3.median(rows, r => r.delta))],
      ];
    } else {
      values = [
        ["Comparações com mediana", rows.length],
        ["Acima da mediana externa", rows.filter(r => r.delta > 0).length],
        ["Mais que o dobro da referência", rows.filter(r => r.delta > 100).length],
        ["Com ≥3 referências e ≥2 universidades", rows.filter(m.sampleLarge).length],
      ];
    }
    $("metrics").replaceChildren(...values.map(([label, value]) => {
      const card = el("div", null, "metric");
      card.append(el("span", label), el("strong", typeof value === "number" ? m.number(value) : value));
      return card;
    }));
  }

  // Os gráficos de preços usam somente comparações com diferença calculada. A cobertura usa todas as
  // observações filtradas.
  function draw(rows) {
    if (mode === "coverage") {
      charts.coverageBars("coverage-chart", rows, apply);
      charts.triageDonut("triage-chart", rows, apply);
      return;
    }
    rows = rows.filter(row => row.delta != null);
    const history = mode === "history";
    charts.classBars("class-chart", rows, apply);
    charts.timeline("time-chart", rows, history, apply, years);
    charts.scatter("scatter-chart", rows, history, apply);
    charts.heatmap("heat-chart", rows, apply, years);
    if (!history) {
      const geography = m.stateCoverage(rows, state());
      charts.geographicMap("map-chart", data.geography, geography.entries, data.metadata.targetUF, apply);
      mapSummary(geography);
      charts.network("network-chart", rows, data.institutions, state(), apply);
    }
  }

  // A lista oferece o mesmo filtro por UF sem depender de enxergar as regiões ou distinguir as cores do mapa.
  function mapSummary({ entries, unlocated }) {
    const summary = $("map-summary");
    const legend = el("div", null, "legend");
    legend.setAttribute("role", "group");
    legend.setAttribute("aria-label", "Comparações por estado");
    legend.append(...charts.mapLegend.map(([color, label]) => {
      const swatch = el("i");
      swatch.style.setProperty("--swatch", color);
      swatch.setAttribute("aria-hidden", "true");
      const group = el("span");
      group.append(swatch, document.createTextNode(label));
      return group;
    }));
    const title = entries.length ? "Estados com mais comparações" : "Nenhum estado com referências nesta seleção";
    summary.replaceChildren(el("h3", title), legend);
    if (entries.length) {
      const list = el("ol");
      const addStates = (list, entries) => {
        for (const entry of entries) {
          const item = el("li"), button = el("button", null, "state-button");
          button.type = "button";
          button.dataset.uf = entry.uf;
          button.append(el("span", stateLabel(entry.uf)), el("strong", m.number(entry.comparisons)));
          button.setAttribute("aria-label", stateLabel(entry.uf) + " · " + m.number(entry.comparisons) + " comparações · " +
            m.number(entry.references) + " referências distintas · " + m.number(entry.universities) + " universidades");
          button.addEventListener("click", () => apply({ state: entry.uf }));
          item.append(button);
          list.append(item);
        }
      };
      addStates(list, entries.slice(0, 6));
      summary.append(list);
      if (entries.length > 6) {
        const details = el("details");
        const rest = el("ol");
        rest.start = 7;
        addStates(rest, entries.slice(6));
        details.append(el("summary", "Ver mais " + m.number(entries.length - 6) + " UFs"), rest);
        summary.append(details);
      }
      summary.append(el("p", m.number(entries.length) + " UFs com referências na seleção. Uma comparação pode aparecer em mais de uma UF."));
    }
    if (unlocated) summary.append(el("p", m.number(unlocated) + " vínculos sem UF confirmada."));
    if (data.metadata.targetUF) summary.append(el("p", "O contorno destaca a UF da UFC (" +
      stateNames[data.metadata.targetUF] + ")."));
  }

  function tableColumn(key, label, format = value => value) {
    return { key, label, read: row => format(row[key], row) };
  }

  // As colunas mudam conforme a tabela mostra comparações, observações de cobertura ou evidências de triagem.
  function tableColumns() {
    if (modelType() === "triage") return [
      tableColumn("description", "Item"), tableColumn("year", "Ano da evidência"),
      tableColumn("type", "Tipo", m.typeLabel), tableColumn("price", "Valor unitário"),
      tableColumn("total", "Valor total"), tableColumn("quantity", "Quantidade"),
    ];
    if (mode === "coverage") return [
      tableColumn("description", "Item"), tableColumn("year", "Ano do preço", m.displayYear),
      tableColumn("catmat", "CATMAT"), tableColumn("coverage", "Situação", key => m.coverageNames[key]),
      tableColumn("price", "Preço observado"), tableColumn("triage", "Triagem", key => m.triageNames[key]),
    ];
    return [
      tableColumn("description", "Item"),
      mode === "history" ? tableColumn("year", "Períodos", (v, row) => row.olderYear + "–" + v) : tableColumn("year", "Ano"),
      tableColumn("type", "Tipo de preço", m.typeLabel),
      tableColumn("price", mode === "history" ? "Mediana posterior" : "Preço UFC"),
      tableColumn("baseline", mode === "history" ? "Mediana anterior" : "Mediana externa"),
      tableColumn("delta", "Diferença"),
      mode === "history" ? tableColumn("refCount", "Registros por ano", (value, row) => value + " / " + row.newerCount) :
        tableColumn("refCount", "Referências / universidades", (value, row) => value + " / " + row.refInstitutions),
    ];
  }

  function displayCell(col, row) {
    const value = col.read(row);
    if (col.key === "delta" && row.qualityReasons) return "Em revisão";
    if (col.key === "delta") return m.pct(value);
    if (["price", "baseline", "total"].includes(col.key)) return m.money(value);
    if (col.key === "quantity") return m.number(value);
    return value || DASH;
  }

  // Mostra apenas a página atual e atualiza a disponibilidade dos botões de navegação.
  function renderTable() {
    const columns = tableColumns();
    const heading = $("table-head");
    const headRow = el("tr");
    headRow.append(...columns.map(column => {
      const field = el("th", column.label);
      field.scope = "col";
      return field;
    }));
    heading.replaceChildren(headRow);
    $("results-title").textContent = mode !== "coverage" ? "Comparações da seleção" :
      modelType() === "triage" ? "Fila de revisão por valor" : "Cobertura e exclusões";
    $("record-count").textContent = m.number(renderedRows.length) + (mode === "coverage" ? " registros" : " comparações");
    const body = $("table-body");
    const maxPage = Math.max(0, Math.ceil(renderedRows.length / pageSize) - 1);
    page = Math.min(page, maxPage);
    body.replaceChildren();
    for (const row of renderedRows.slice(page * pageSize, (page + 1) * pageSize)) {
      const tr = el("tr");
      for (const col of columns) {
        const td = el("td");
        if (col.key === "description") {
          const button = el("button", row.description || "Item " + row.item, "row-link");
          button.type = "button";
          button.addEventListener("click", () => details(row));
          td.append(button, el("small", row.catmat ? "CATMAT " + row.catmat :
            row.catalog ? "Código de catálogo " + row.catalog : "Item " + row.item));
          const classCode = materialClass(row);
          if (classCode && classCode !== "—") td.append(el("small", m.categoryName(m.categoryCode(classCode))));
          if (modelType() === "comparison" && row.unit) td.append(el("small", "Preços por " + row.unit.toLocaleLowerCase("pt-BR")));
          if (row.excludedMembers?.length && !row.qualityReasons) td.append(el("small", "Amostra revisada"));
        } else {
          td.textContent = displayCell(col, row);
          if (col.key === "delta") td.className = "delta-" + m.sign(row.delta);
        }
        tr.append(td);
      }
      body.append(tr);
    }
    if (!renderedRows.length) {
      const row = el("tr"), cell = el("td", "Nenhum registro nesta seleção.", "empty");
      cell.colSpan = columns.length;
      row.append(cell);
      body.append(row);
    }
    $("page-label").textContent = renderedRows.length ? "Página " + (page + 1) + " de " + (maxPage + 1) : "Sem páginas";
    $("previous-page").disabled = page === 0;
    $("next-page").disabled = page >= maxPage;
    $("download").disabled = !renderedRows.length;
  }

  // Reaplica os filtros aos dados e redesenha indicadores, gráficos e tabela a partir da mesma seleção.
  function refresh(resetPage = true) {
    if (resetPage) page = 0;
    syncFilters();
    $("chart-note").textContent = mode === "coverage" ?
      "Selecione um segmento para atualizar a cobertura, a triagem e a tabela." : mode === "history" ?
      "Selecione uma classe, um ano, um ponto ou uma célula para filtrar as visões." : (state().institution || state().state) ?
      "A seleção inclui comparações com referências que correspondem aos filtros de universidade e estado. Cada mediana usa a amostra completa disponível após a revisão." :
      "Selecione uma marca em qualquer gráfico para filtrar as demais visões e a tabela.";
    const rows = m.filter(sourceRows(), state());
    // Os registros ainda em revisão continuam consultáveis na tabela, mesmo sem mediana para os indicadores.
    const available = mode === "coverage" ? rows : rows.filter(row => row.delta != null);
    const pending = rows.length - available.length;
    const reviewNote = $("price-review-note");
    reviewNote.hidden = !pending;
    reviewNote.textContent = pending ? m.number(pending) +
      (pending === 1 ? " comparação em revisão. Consulte a tabela para ver a evidência." :
        " comparações em revisão. Consulte a tabela para ver as evidências.") : "";
    if (pending && state().quality !== "pending") {
      const show = el("button", "Ver em revisão", "secondary-button");
      show.type = "button";
      show.addEventListener("click", () => {
        apply({ quality: "pending" }, false);
        $("registros").focus();
      });
      reviewNote.append(" ", show);
    }
    metrics(available);
    draw(rows);
    // A fila da triagem acompanha os filtros da cobertura pelo identificador da observação vinculada.
    const allowed = new Set(rows.map(row => row.id));
    const tableRows = modelType() === "triage" ? triageRows.filter(row => allowed.has(coverageId(row))) : rows;
    renderedRows = [...tableRows].sort((a, b) => Number(Boolean(a.qualityReasons)) - Number(Boolean(b.qualityReasons)) ||
      sorting[sort](a, b) || a.id.localeCompare(b.id));
    renderTable();
  }

  // Restringe os links externos a HTTP e HTTPS e isola a aba aberta da página do painel.
  function auditLink(target, url, label) {
    if (!url) return;
    let address;
    try { address = new URL(url); } catch { return; }
    if (!["http:", "https:"].includes(address.protocol)) return;
    const link = el("a", label);
    link.href = address.href;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    target.append(link);
  }

  function renderSourceLinks(target, row) {
    const list = el("ul", null, "source-links");
    list.setAttribute("aria-label", "Consultas e dados de origem");
    for (const [url, label, hint] of m.sourceLinks(row)) {
      const entry = el("li");
      auditLink(entry, url, label);
      if (hint) entry.append(el("span", hint));
      list.append(entry);
    }
    target.append(list);
  }

  // O diálogo apresenta os valores, as razões de revisão e o caminho até os dados de origem do registro.
  function details(row) {
    const dialog = $("detail-dialog"), body = $("detail-body");
    const kind = modelType();
    const history = mode === "history";
    $("detail-title").textContent = kind === "comparison" ? "Evidência da comparação" : "Evidência do item";
    body.replaceChildren(el("p", row.description || "Descrição não disponível na fonte exibida."));
    renderSourceLinks(body, row);
    const definition = el("dl");
    const evidenceItems = kind === "coverage" ? (evidenceByItem.get(row.id) || []) : [];
    const add = (label, value, parent = definition) => {
      if (value == null || value === "" || value === DASH) return;
      parent.append(el("dt", label), el("dd", value));
    };
    if (kind === "comparison") {
      if (row.qualityReasons) {
        const reasons = {
          documented_target_unit: "A unidade do preço da UFC precisa de confirmação documental.",
          missing_comparable_sample: "Faltam registros comparáveis para calcular a mediana.",
          price_scale_review: "Os valores na mesma unidade diferem em pelo menos " + data.metadata.priceScaleReviewLimit + " vezes.",
        };
        add("Situação", "Em revisão");
        add("Motivos", row.qualityReasons.map(reason => reasons[reason]).join(" "));
      }
      if (row.excludedMembers?.length) add("Registros retirados do cálculo", m.number(row.excludedMembers.length));
      if (row.unitReview) {
        add("Conflito na unidade do preço", row.unitReview.note);
        auditLink(body, row.unitReview.source, "Abrir documento da revisão");
      }
      add(history ? "Mediana posterior" : "Preço da UFC", m.money(row.price));
      add(history ? "Mediana anterior" : "Mediana externa", m.money(row.baseline));
      if (!history) add("Média externa", m.money(row.mean));
      add("Diferença", m.pct(row.delta));
      if (!history) add("Amostra", m.number(row.refCount) + " registros · " +
        m.number(row.refPurchases) + " compras · " + m.number(row.refInstitutions) + " universidades · " +
        m.number(row.refSuppliers) + " fornecedores distintos");
      if (history) add("Períodos", row.olderYear + " / " + row.year + " · " + row.refCount + " / " + row.newerCount + " registros");
      if (row.unitChanged) add("Unidade no histórico", "A unidade de fornecimento variou entre os períodos. Consulte as observações de cada ano.");
      add("ID da comparação", row.id);
      add("Observação UFC", row.observation);
      if (row.originalComparison) {
        add("Mediana calculada antes da revisão", m.money(Number(row.originalComparison.baselineExact)) + " / " + row.unit);
      }
    } else {
      // Observações e evidências têm campos próprios, incluindo o valor publicado e a localização no arquivo
      // de origem.
      add("Preço unitário", m.money(row.price));
      add("Valor total", m.money(row.total));
      if (row.totalOrigin === "unit_price_times_quantity") add("Origem do total", "Preço unitário × quantidade");
      add("Situação", m.coverageNames[row.coverage]);
      add("Triagem", m.triageNames[row.triage]);
      add("Categoria", itemKind[row.kind]);
      add("Contrato", row.contract);
      add("Código de catálogo", row.catalog);
      if (kind === "triage") add("ID da evidência", row.id);
      add("Registro da fonte", row.sourceId);
      add("Localização no ZIP", row.member ? row.member + " · linha " + row.line : null);
      if (row.reasons?.length) add("Motivos", row.reasons.map(reason => m.reasons[reason] || reason).join(" · "));
      if (row.flags?.length) add("Alertas", row.flags.map(flag => m.reasons[flag] || flag).join(" · "));
    }
    add("Tipo de preço", m.typeLabel(row.type));
    add("Quantidade", m.number(row.quantity));
    add("Unidade de fornecimento", row.unit);
    add("Unidade na fonte", row.unitOriginal);
    add("Marca ou modelo", row.model);
    add(row.dateOrigin === "contract_signature" ? "Assinatura do contrato" : "Data do preço", formatDate(row.date));
    add("Data de publicação", formatDate(row.publicationDate));
    add("Compra", row.purchase);
    add("Item", row.item);
    add("Controle PNCP", row.pncp);
    add("CATMAT", row.catmat);
    const classCode = materialClass(row);
    if (classCode && classCode !== "—") {
      add("Categoria", m.categoryName(m.categoryCode(classCode)));
      add("Classe de material", m.classLabel(classCode));
    }
    add("Cópia local usada no painel", row.raw);
    add("Registro no CSV de origem", row.csvRecord);
    body.append(definition);
    if (kind === "comparison") renderMembers(body, row, history);
    // Na visão de cobertura, uma observação pode reunir vários registros da coleta e do Portal.
    if (evidenceItems.length) {
      body.append(el("h3", "Registros vinculados"));
      for (const evidence of evidenceItems) {
        const sub = el("details");
        const readiness = {
          triage_ready: "Na fila", duplicate_archive: "Repetição de arquivo", review_required: "A conferir",
        };
        sub.append(el("summary", m.typeLabel(evidence.type) + " · " + readiness[evidence.status] +
          " · " + m.money(evidence.price ?? evidence.total)));
        const list = el("dl");
        add("Valor unitário", m.money(evidence.price), list);
        add("Valor total", m.money(evidence.total), list);
        add("Quantidade", m.number(evidence.quantity), list);
        add("Origem do valor total", evidence.totalOrigin === "unit_price_times_quantity" ?
          "Preço unitário × quantidade" : evidence.totalOrigin === "published_tender_item_total" ?
          "Total do item de licitação" : "Total homologado publicado", list);
        add("Contrato", evidence.contract, list);
        add("ID da evidência", evidence.id, list);
        add("Registro da fonte", evidence.sourceId, list);
        add("Cópia local usada no painel", evidence.raw, list);
        add("Localização no ZIP", evidence.member ? evidence.member + " · linha " + evidence.line : null, list);
        if (evidence.reasons.length) add("Motivos", evidence.reasons.map(reason => m.reasons[reason] || reason).join(" · "), list);
        sub.append(list);
        renderSourceLinks(sub, evidence);
        body.append(sub);
      }
    }
    lastDialogFocus = document.activeElement;
    dialog.showModal();
    $("close-dialog").focus();
  }

  // A lista de referências mantém visíveis inclusive os registros retirados do cálculo, com a justificativa
  // quando disponível.
  function renderMembers(body, row, history) {
    body.append(el("h3", history ? "Observações dos dois períodos" : "Referências da comparação"));
    for (const ref of [...row.members, ...(row.excludedMembers || [])]) {
      const item = el("details");
      const name = history ? (ref.periodRole === "older" ? row.olderYear : row.year) :
        data.institutions[ref.institution] + (ref.uf ? " · " + ref.uf : "");
      item.append(el("summary", name + " · " + m.money(ref.price) + (ref.unit ? " / " + ref.unit : "") +
        (ref.unitReview ? " · Fora do cálculo" : "")));
      if (ref.unitReview) {
        item.append(el("p", ref.unitReview.note));
        auditLink(item, ref.unitReview.source, "Abrir documento da revisão");
      } else if (ref.unit !== row.unit && ref.convertedPrice != null) {
        item.append(el("p", "Equivalente na unidade da comparação: " + m.money(ref.convertedPrice) + " / " + row.unit));
      }
      item.append(el("p", "Compra " + ref.purchase + " · item " + ref.item + " · quantidade " + m.number(ref.quantity)));
      if (ref.date) item.append(el("p", "Data do preço: " + formatDate(ref.date)));
      if (ref.publicationDate) item.append(el("p", "Data de publicação: " + formatDate(ref.publicationDate)));
      item.append(el("p", "Observação: " + ref.id));
      if (ref.model) item.append(el("p", "Marca ou modelo: " + ref.model));
      if (ref.unitOriginal) item.append(el("p", "Unidade na fonte: " + ref.unitOriginal));
      if (ref.raw) item.append(el("p", "Cópia local usada no painel · " + ref.raw));
      if (ref.csvRecord) item.append(el("p", "Registro no CSV de origem: " + ref.csvRecord));
      renderSourceLinks(item, ref);
      body.append(item);
    }
  }

  // A exportação usa toda a seleção ordenada e acrescenta campos de auditoria além das colunas visíveis.
  function download() {
    const info = [
      ["id", "ID do registro"], ["item", "ID do item"], ["purchase", "ID da compra"],
      ["catmat", "CATMAT"], ["type", "Tipo de preço"], ["date", "Data da fonte"],
      ["unit", "Unidade de fornecimento"], ["unitOriginal", "Unidade na fonte"],
      ["unitGroup", "Grupo do filtro de unidade"], ["source", "URL de origem"], ["raw", "Arquivo bruto"],
      ["publicationDate", "Data de publicação"], ["csvRecord", "Registro no CSV de origem"],
      ["pncp", "Controle PNCP"], ["pncpItem", "Número do item no PNCP"],
    ];
    const more = mode === "external" ? [
      ["refPurchases", "Compras de referência"], ["refSuppliers", "Fornecedores de referência"],
      ["refCount", "Número de referências"], ["refInstitutions", "Universidades distintas"],
      ["institutions", "Códigos das universidades da amostra"],
      ["states", "UFs das unidades compradoras de referência"],
    ] : mode === "history" ? [["olderYear", "Ano anterior"], ["refCount", "Registros anteriores"],
      ["newerCount", "Registros posteriores"]] : modelType() === "triage" ?
      [["contract", "Contrato"], ["member", "CSV no ZIP"], ["line", "Linha"], ["flags", "Alertas"]] :
      [["reasons", "Motivos de exclusão"]];
    if (modelType() === "comparison") {
      more.push(["qualityReasons", "Motivos de revisão da comparação"]);
    }
    // Usa o decimal exato do arquivo de dados quando disponível, para evitar arredondamento no CSV.
    const columns = tableColumns().map(col =>
      ["price", "baseline", "delta", "total", "quantity"].includes(col.key) ?
        { ...col, read: row => row[col.key + "Exact"] ? { exact: row[col.key + "Exact"] } : row[col.key] } : col);
    const extra = [...info, ...more].filter(([key]) => !columns.some(col => col.key === key));
    const catalogColumns = [
      { label: "Categoria de material", read: row => m.categoryName(m.categoryCode(materialClass(row))) },
      { label: "Classe de material", read: row => m.classLabel(materialClass(row)) },
    ];
    const content = m.csv([...columns, ...catalogColumns, ...extra.map(([key, title]) => tableColumn(key, title))], renderedRows);
    const url = URL.createObjectURL(new Blob([content], { type: "text/csv;charset=utf-8" }));
    const link = el("a");
    link.download = "compras-ufc-" + mode + ".csv";
    link.href = url;
    link.click();
    window.setTimeout(() => URL.revokeObjectURL(url), 2000);
  }

  // Liga os controles a uma atualização da visão, dos filtros ou somente da página da tabela.
  document.querySelectorAll("[data-mode]").forEach(button => {
    button.addEventListener("click", () => {
      mode = button.dataset.mode;
      configureMode();
      refresh();
    });
  });
  for (const [id, key] of Object.entries(controlFields)) {
    $(id).addEventListener("change", event => apply({ [key]: event.target.value }, false));
  }
  $("search-filter").addEventListener("input", event => apply({ query: event.target.value }, false));
  $("strength-filter").addEventListener("change", event => apply({ strong: event.target.checked }, false));
  $("reset-filters").addEventListener("click", () => {
    states[mode] = {};
    $("search-filter").value = "";
    refresh();
  });
  $("toggle-filters").addEventListener("click", event => {
    const form = $("extra-filters");
    form.hidden = !form.hidden;
    event.currentTarget.setAttribute("aria-expanded", String(!form.hidden));
  });
  $("records-view").addEventListener("change", event => {
    recordsView = event.target.value;
    configureSort();
    refresh();
  });
  $("sort-filter").addEventListener("change", event => { sort = event.target.value; refresh(); });
  for (const [id, step] of [["previous-page", -1], ["next-page", 1]]) {
    $(id).addEventListener("click", event => {
      page += step;
      renderTable();
      if (event.currentTarget.disabled) $("table-body").querySelector("button")?.focus();
    });
  }
  $("download").addEventListener("click", download);
  // Ao fechar a evidência, devolve o foco ao controle que a abriu quando ele ainda estiver na página.
  $("detail-dialog").addEventListener("close", () => {
    if (lastDialogFocus?.isConnected) lastDialogFocus.focus({ preventScroll: true });
  });
  document.addEventListener("keydown", event => {
    if (event.key === "Escape") charts.hideTooltip();
  });
  // Exibe os identificadores dos conjuntos de dados e o período efetivo informado na geração do painel.
  const snapshotLabels = {
    consolidated: "Consolidação", disparities: "Disparidades", triage: "Triagem",
    increment: "Ampliação do período",
  };
  for (const [key, id] of Object.entries(data.metadata.snapshots)) {
    $("audit-sources").append(el("p", snapshotLabels[key] + " · " + id));
  }
  $("scope-years").textContent = years[0] + "–" + years.at(-1);
  $("scope-cutoff").textContent = "Até " + formatDate(data.metadata.end);
  $("scope-uasg").textContent = "UASG " + data.metadata.uasg;
  $("scope").hidden = false;
  if (data.metadata.snapshots.increment) {
    const triagePeriod = data.metadata.triageStart.slice(0, 4) + "–" + data.metadata.triageEnd.slice(0, 4);
    $("coverage-scope").textContent = "A cobertura reúne a base e a triagem de " + triagePeriod +
      " e os registros de preço avaliados na ampliação. A fila e o levantamento de itens sem preço partem da coleta original.";
    $("coverage-scope").hidden = false;
  }
  let resizeTimer;
  // Aguarda o fim do redimensionamento para redesenhar os gráficos e tenta restaurar a marca que estava em
  // foco.
  window.addEventListener("resize", () => {
    window.clearTimeout(resizeTimer);
    resizeTimer = window.setTimeout(() => {
      const focused = document.activeElement;
      const plot = focused.closest(".plot");
      const label = focused.getAttribute("aria-label");
      draw(m.filter(sourceRows(), state()));
      if (plot && label && !focused.isConnected) {
        const marks = [...plot.querySelectorAll(".mark")];
        (marks.find(mark => mark.getAttribute("aria-label") === label) || marks[0])?.focus({ preventScroll: true });
      }
    }, 120);
  });
  $("loading").hidden = true;
  $("dashboard").hidden = false;
  configureMode();
  refresh();
})();
