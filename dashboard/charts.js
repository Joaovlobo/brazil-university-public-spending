"use strict";

/**
 * ============================================================================
 * DashboardCharts — Módulo de visualizações em SVG usando D3.js (v7)
 * ============================================================================
 * Responsabilidade:
 *   Renderizar todos os gráficos do painel (barras, série temporal, dispersão,
 *   mapa de calor, mapa coroplético do Brasil, rede bipartida, barras
 *   empilhadas e gráfico de rosca) em SVG via D3.js e repassar seleções
 *   (cross-filtering) para o controlador de estado em `app.js`.
 *
 * Padrão geral adotado nos gráficos D3:
 *   1. Agregação dos dados com `d3.rollup` / `d3.rollups` / `d3.median`.
 *   2. Definição do container SVG responsivo (`frame()`) com `viewBox`.
 *   3. Criação das escalas (linear, band, point, log, symlog, sqrt, threshold).
 *   4. Vinculação de dados ao DOM via padrão `selectAll().data().join()`.
 *   5. Interação unificada (`marks()`) com tooltip, clique e navegação por teclado.
 */
const DashboardCharts = (() => {
  const m = DashboardModel;

  // Paleta baseada em variáveis CSS (adapta-se automaticamente aos temas claro e escuro)
  const seriesColor = "var(--data)";
  const connectionColor = "var(--data-connection)";
  const categoryColors = [seriesColor, "var(--above)", "var(--zero)"];

  // Faixas discretas da legenda do mapa coroplético por UF
  const mapLegend = [
    ["var(--map-0)", "Sem referência"],
    ["var(--map-1)", "1–9"],
    ["var(--map-2)", "10–49"],
    ["var(--map-3)", "50–99"],
    ["var(--map-4)", "100 ou mais"],
  ];

  // Tooltip HTML flutuante compartilhado por todas as visualizações
  const tip = document.getElementById("tooltip");
  let tipTimer;
  const hideTooltip = () => {
    clearTimeout(tipTimer);
    tip.hidden = true;
  };
  tip.addEventListener("pointerenter", () => clearTimeout(tipTimer));
  tip.addEventListener("pointerleave", hideTooltip);

  // Cache de geometrias GeoJSON já reorientadas para a projeção esférica do D3
  const orientedMaps = new WeakMap();

  // Utilitários de truncamento de rótulos e seleção D3 por ID
  const label = (value, max = 32) => value.length > max ? value.slice(0, max - 1) + "…" : value;
  const view = id => d3.select("#" + id);

  // --------------------------------------------------------------------------
  // Utilitários base de renderização SVG e acessibilidade
  // --------------------------------------------------------------------------

  // Limpa o container e exibe uma mensagem amigável quando a seleção fica vazia.
  function empty(id, message = "Sem dados para a seleção.") {
    view(id).selectAll("*").remove();
    view(id).append("p").attr("class", "empty").text(message);
  }

  // Cria o elemento <svg> responsivo usando `viewBox` e atributos ARIA.
  function frame(id, height, title, minWidth = 286) {
    const plot = view(id);
    plot.selectAll("*").remove();
    const width = Math.max(minWidth, plot.node().clientWidth);
    const svg = plot.append("svg")
      .attr("viewBox", [0, 0, width, height])
      .attr("height", height)
      .attr("role", "group")
      .attr("aria-label", title)
      .attr("aria-describedby", "chart-keyboard");
    return { svg, width, height };
  }

  /**
   * Centraliza toda a interatividade das marcas SVG (mouse, toque e teclado).
   * - Aplica roving tabindex (apenas 1 marca ativa no Tab, navegação por setas).
   * - Posiciona o tooltip sem deixá-lo vazar para fora da viewport.
   * - Dispara `select(row)` ao clicar ou pressionar Enter/Espaço (cross-filtering).
   */
  function marks(selection, tooltip, select) {
    const nodes = selection.nodes();
    let tabStop = nodes[0];

    const reveal = (text, x, y) => {
      clearTimeout(tipTimer);
      tip.textContent = text;
      tip.hidden = false;
      const left = Math.max(5, Math.min(x + 4, innerWidth - tip.offsetWidth - 8));
      const top = Math.max(5, y + 5 + tip.offsetHeight < innerHeight ? y + 5 : y - tip.offsetHeight - 5);
      tip.style.left = left + "px";
      tip.style.top = top + "px";
    };

    return selection
      .classed("mark", true)
      .attr("role", "button")
      .attr("tabindex", (_, i) => i === 0 ? 0 : -1)
      .attr("aria-label", tooltip)
      .on("pointerenter", (event, row) => {
        if (event.pointerType !== "touch") reveal(tooltip(row), event.clientX, event.clientY);
      })
      .on("pointerleave", () => {
        clearTimeout(tipTimer);
        tipTimer = setTimeout(hideTooltip, 250);
      })
      .on("blur", hideTooltip)
      .on("focus", function (_, row) {
        if (tabStop !== this) {
          tabStop.setAttribute("tabindex", "-1");
          this.setAttribute("tabindex", "0");
          tabStop = this;
        }
        if (this.matches(":focus-visible")) {
          const { left, top, width } = this.getBoundingClientRect();
          reveal(tooltip(row), left + width / 2, top);
        }
      })
      .on("click", (event, row) => {
        event.stopPropagation();
        hideTooltip();
        select(row);
      })
      .on("keydown", function (event, row) {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          hideTooltip();
          select(row);
          return;
        }
        const steps = { ArrowLeft: -1, ArrowUp: -1, ArrowRight: 1, ArrowDown: 1, PageUp: -10, PageDown: 10 };
        const index = nodes.indexOf(this);
        const next = event.key === "Home" ? 0 : event.key === "End" ? nodes.length - 1 : index + steps[event.key];
        if (!Number.isFinite(next)) return;
        event.preventDefault();
        nodes[Math.max(0, Math.min(next, nodes.length - 1))].focus();
      });
  }

  // Helper para desenhar eixos ou linhas de grade do D3 (`d3.axisLeft` / `d3.axisBottom`).
  function axis(svg, transform, drawing, css = "axis") {
    return svg.append("g")
      .attr("class", css)
      .attr("transform", transform)
      .call(drawing);
  }

  // Helper para inserir rótulos textuais no SVG.
  function text(svg, x, y, value, css = "axis-label") {
    return svg.append("text")
      .attr("class", css)
      .attr("x", x)
      .attr("y", y)
      .text(value);
  }

  // --------------------------------------------------------------------------
  // 1. Gráfico de Barras Horizontais — Comparações por classe CATMAT
  //    D3: `d3.rollups`, `d3.scaleLinear` (X), `d3.scaleBand` (Y), `d3.axisBottom`
  // --------------------------------------------------------------------------
  function classBars(id, rows, apply) {
    if (!rows.length) return empty(id);

    // Agrupa e ordena as 7 classes com maior volume de comparações
    const groups = d3.rollups(rows, group => group.length, r => r.classCode)
      .sort((a, b) => d3.descending(a[1], b[1]) || d3.ascending(a[0], b[0]))
      .slice(0, 7);

    const { svg, width, height } = frame(id, 235, "Barras de comparações por classe");
    const left = Math.min(190, Math.round(width * .40));

    // Escala quantitativa (comprimento das barras) e categórica (bandas verticais)
    const x = d3.scaleLinear()
      .domain([0, d3.max(groups, g => g[1])])
      .nice()
      .range([left, width - 38]);
    const y = d3.scaleBand()
      .domain(groups.map(g => g[0]))
      .range([8, height - 30])
      .padding(.28);

    // Eixo horizontal e rótulos das classes à esquerda
    axis(svg, "translate(0," + (height - 30) + ")", d3.axisBottom(x).ticks(4).tickFormat(m.number));
    groups.forEach(([code]) => {
      text(svg, left - 7, y(code) + y.bandwidth() / 2, label(m.classShort(code), left > 145 ? 23 : 16))
        .attr("text-anchor", "end")
        .attr("dominant-baseline", "middle");
    });

    // Data join dos grupos de barras + rótulos numéricos diretos
    const series = marks(
      svg.selectAll("g.class-mark")
        .data(groups)
        .join("g")
        .attr("class", "class-mark"),
      ([code, count]) => m.classLabel(code) + "\n" + m.number(count) + " comparações",
      ([code]) => apply({ classCode: code })
    );

    series.append("rect")
      .attr("class", "hit")
      .attr("x", left)
      .attr("y", ([code]) => y(code))
      .attr("height", y.bandwidth())
      .attr("rx", 4)
      .attr("width", ([, count]) => Math.max(x(count) - left, 1))
      .attr("fill", seriesColor);

    series.append("text")
      .attr("class", "mark-text")
      .attr("fill", "var(--ink)")
      .attr("x", ([, count]) => x(count) + 4)
      .attr("y", ([code]) => y(code) + y.bandwidth() / 2)
      .attr("dominant-baseline", "middle")
      .text(([, count]) => m.number(count));
  }

  // --------------------------------------------------------------------------
  // 2. Gráfico de Linha — Diferenças ao longo do tempo
  //    D3: `d3.rollup`, `d3.median`, `d3.scalePoint` (X), `d3.scaleLinear` (Y), `d3.line`
  // --------------------------------------------------------------------------
  function timeline(id, rows, history, apply, years) {
    if (!rows.length) return empty(id);

    const { svg, width, height } = frame(id, 235, "Linha de medianas das diferenças por período");
    const margin = { left: 64, right: 27, top: 12, bottom: 40 };

    // Na aba "Histórico" agrupa por ano; na aba "Entre universidades", por mês (AAAA-MM)
    const key = row => history ? row.year : row.date.slice(0, 7);
    const periods = history
      ? years
      : years.flatMap(year => d3.range(1, 13).map(month => year + "-" + String(month).padStart(2, "0")));

    // Calcula contagem e mediana das diferenças percentuais por período
    const data = d3.rollup(rows, group => ({ count: group.length, value: d3.median(group, r => r.delta) }), key);
    const points = periods.map(period => ({ period, ...data.get(period) }));
    const plotted = points.filter(point => point.count);
    if (!plotted.length) return empty(id, "Seleção sem datas disponíveis.");

    // Escalas: categórica pontual para períodos e linear para variação percentual
    const x = d3.scalePoint()
      .domain(periods)
      .range([margin.left, width - margin.right])
      .padding(.3);
    const min = Math.min(-10, d3.min(plotted, d => d.value));
    const max = Math.max(10, d3.max(plotted, d => d.value));
    const y = d3.scaleLinear()
      .domain([min, max])
      .nice()
      .range([height - margin.bottom, margin.top]);

    const ticks = history
      ? periods
      : periods.filter(period => period.endsWith("-01") || (width >= 450 && period.endsWith("-07")));

    // Grade horizontal, linha de referência em 0% e eixos
    axis(
      svg,
      "translate(" + margin.left + ",0)",
      d3.axisLeft(y).ticks(4).tickSize(-(width - margin.right - margin.left)).tickFormat(""),
      "grid"
    );
    svg.append("line")
      .attr("x1", margin.left)
      .attr("x2", width - margin.right)
      .attr("y1", y(0))
      .attr("y2", y(0))
      .attr("stroke", "var(--outline)")
      .attr("stroke-dasharray", "4 4");
    axis(svg, "translate(" + margin.left + ",0)", d3.axisLeft(y).ticks(4).tickFormat(d => m.compact.format(d) + "%"));
    axis(
      svg,
      "translate(0," + (height - margin.bottom) + ")",
      d3.axisBottom(x).tickValues(ticks).tickFormat(p => history ? p : (p.endsWith("-01") ? p.slice(0, 4) : "jul."))
    );

    // Gerador de linha com `.defined()` para interromper o traço em meses sem dados
    const line = d3.line()
      .defined(d => d.count)
      .x(d => x(d.period))
      .y(d => y(d.value));
    svg.append("path")
      .attr("d", line(points))
      .attr("fill", "none")
      .attr("stroke", seriesColor)
      .attr("stroke-width", 2);

    // Pontos interativos sobre cada período com dados
    const point = marks(
      svg.selectAll("circle.period-mark")
        .data(plotted)
        .join("circle")
        .attr("class", "period-mark hit"),
      d => d.period + "\nMediana: " + m.pct(d.value) + " · " + m.number(d.count) + " comparações",
      d => apply(history ? { year: d.period } : { period: d.period, year: d.period.slice(0, 4) })
    );
    point
      .attr("cx", d => x(d.period))
      .attr("cy", d => y(d.value))
      .attr("r", 6)
      .attr("fill", seriesColor)
      .attr("stroke", "var(--paper)")
      .attr("stroke-width", 1.5);
  }

  // --------------------------------------------------------------------------
  // 3. Gráfico de Dispersão — Quantidade (ou Mediana Anterior) × Diferença %
  //    D3: `d3.scaleLog` (X), `d3.scaleSymlog` (Y), `d3.symbol` (forma + cor)
  // --------------------------------------------------------------------------
  function scatter(id, rows, history, apply) {
    const basis = history ? "baseline" : "quantity";
    const points = rows.filter(r => r[basis] > 0 && Number.isFinite(r.delta));
    if (!points.length) return empty(id, "Seleção sem valores positivos no eixo horizontal.");

    const { svg, width, height } = frame(
      id,
      267,
      "Dispersão entre a diferença de preço e " + (history ? "a mediana anterior" : "a quantidade")
    );
    const margin = { left: 63, right: 18, top: 12, bottom: 51 };

    // Escala logarítmica no eixo X (ordens de grandeza de 1 a 100 mil)
    const xmin = d3.min(points, d => d[basis]);
    const xmax = d3.max(points, d => d[basis]);
    const x = d3.scaleLog()
      .domain([xmin / 1.14, xmax * 1.14])
      .range([margin.left, width - margin.right]);

    // Escala symlog no eixo Y: comporta valores negativos, zero e positivos extremos
    const y = d3.scaleSymlog()
      .constant(20)
      .domain([Math.min(-15, d3.min(points, d => d.delta)), Math.max(15, d3.max(points, d => d.delta))])
      .range([height - margin.bottom, margin.top]);

    // Seleção de ticks legíveis sem sobreposição vertical/horizontal
    const yticks = [-100, -50, -10, 0, 10, 50, 100, 500, 2000, 10000, 50000, 100000]
      .filter(value => d3.min(y.domain()) <= value && value <= d3.max(y.domain()))
      .filter((value, _, all) => !all.some(previous => previous < value && y(previous) - y(value) < 15));
    const xticks = x.ticks(5).filter(value => {
      const exponent = Math.log10(value);
      return Math.abs(exponent - Math.round(exponent)) < .000001;
    });

    // Grade, linha de 0% e eixos
    axis(
      svg,
      "translate(" + margin.left + ",0)",
      d3.axisLeft(y).tickValues(yticks).tickSize(-(width - margin.right - margin.left)).tickFormat(""),
      "grid"
    );
    svg.append("line")
      .attr("x1", margin.left)
      .attr("x2", width - margin.right)
      .attr("y1", y(0))
      .attr("y2", y(0))
      .attr("stroke", "var(--outline)")
      .attr("stroke-dasharray", "4 4");
    axis(
      svg,
      "translate(" + margin.left + ",0)",
      d3.axisLeft(y).tickValues(yticks).tickFormat(d => m.compact.format(d) + "%")
    );
    axis(
      svg,
      "translate(0," + (height - margin.bottom) + ")",
      d3.axisBottom(x).tickValues(xticks.length ? xticks : [xmin]).tickFormat(d => m.compact.format(d))
    );
    text(
      svg,
      (margin.left + width - margin.right) / 2,
      height - 8,
      history ? "Mediana anterior em R$ · escala log" : "Quantidade · escala log"
    ).attr("text-anchor", "middle");

    // Codificação dupla (forma + cor) para acessibilidade daltônica:
    // triângulo para cima (acima de 0%), círculo (0%), triângulo rotacionado 180° (abaixo de 0%)
    const series = marks(
      svg.selectAll("path.scatter-point")
        .data(points)
        .join("path")
        .attr("class", "scatter-point hit"),
      row => label(row.description || "Item", 88) + "\n" + m.pct(row.delta) + " · " +
        (history ? m.money(row.baseline) : m.number(row.quantity) + " " + (row.unit || "")),
      row => apply({ product: row.product })
    );
    const symbol = d3.symbol()
      .size(points.length > 120 ? 42 : 78)
      .type(d => d.delta === 0 ? d3.symbolCircle : d3.symbolTriangle);

    // Opacidade reduzida (0.48) em seleções densas (> 120 pontos) para revelar concentração
    series
      .attr("transform", d => "translate(" + x(d[basis]) + "," + y(d.delta) + ")" + (d.delta < 0 ? " rotate(180)" : ""))
      .attr("d", symbol)
      .attr("opacity", points.length > 120 ? .48 : .8)
      .attr("fill", d => d.delta === 0 ? "var(--zero)" : d.delta > 0 ? "var(--above)" : "var(--below)")
      .attr("stroke", "var(--paper)")
      .attr("stroke-width", .7);
  }

  // --------------------------------------------------------------------------
  // 4. Mapa de Calor — Classe × Ano (mediana das diferenças em cada célula)
  //    D3: `d3.rollups`, `d3.rollup`, `d3.scaleBand` (X e Y), `color-mix` divergente
  // --------------------------------------------------------------------------
  function heatmap(id, rows, apply, years) {
    if (!rows.length) return empty(id);

    // Seleciona as 6 classes mais frequentes e agrega a mediana por (classe, ano)
    const classes = d3.rollups(rows, subset => subset.length, r => r.classCode)
      .sort((a, b) => d3.descending(a[1], b[1]) || d3.ascending(a[0], b[0]))
      .slice(0, 6)
      .map(([code]) => code);
    const visibleYears = years.filter(year => rows.some(r => r.year === year));
    const aggregate = d3.rollup(
      rows,
      cell => ({ count: cell.length, median: d3.median(cell, r => r.delta) }),
      r => r.classCode,
      r => r.year
    );
    const cells = classes.flatMap(code =>
      visibleYears.map(year => ({ code, year, ...aggregate.get(code)?.get(year) }))
    );

    const { svg, width, height } = frame(id, 267, "Mapa de calor por classe e ano");
    const left = Math.min(186, Math.round(width * .39));

    // Grade matricial com `scaleBand` nos dois eixos
    const x = d3.scaleBand().domain(visibleYears).range([left, width - 8]).padding(.06);
    const y = d3.scaleBand().domain(classes).range([26, height - 38]).padding(.09);

    // Escala de cor divergente interpolada via CSS `color-mix` (saturada em ±100%)
    const fill = value => {
      const side = value < 0 ? "--heat-low" : "--heat-high";
      return "color-mix(in srgb, var(--heat-neutral), var(" + side + ") " + Math.min(Math.abs(value), 100) + "%)";
    };

    // Rótulos de linhas (classes) e colunas (anos)
    for (const code of classes) {
      text(svg, left - 7, y(code) + y.bandwidth() / 2, label(m.classShort(code), left > 145 ? 22 : 15))
        .attr("text-anchor", "end")
        .attr("dominant-baseline", "middle");
    }
    visibleYears.forEach(year =>
      text(svg, x(year) + x.bandwidth() / 2, 15, year).attr("text-anchor", "middle")
    );

    // Células retangulares com valor percentual escrito diretamente no centro
    const series = svg.selectAll("g.heat-cell")
      .data(cells)
      .join("g")
      .attr("class", "heat-cell")
      .attr("transform", d => "translate(" + x(d.year) + "," + y(d.code) + ")");

    series.append("rect")
      .attr("class", "hit")
      .attr("width", x.bandwidth())
      .attr("height", y.bandwidth())
      .attr("rx", 4)
      .attr("fill", d => d.count ? fill(d.median) : "var(--heat-empty)");

    series.append("text")
      .attr("class", "mark-text")
      .attr("fill", "var(--ink)")
      .attr("x", x.bandwidth() / 2)
      .attr("y", y.bandwidth() / 2)
      .attr("dominant-baseline", "middle")
      .attr("text-anchor", "middle")
      .text(d => d.count ? m.pct(d.median) : "—")
      .each(function () {
        // Comprime o texto caso o número ultrapasse a largura útil da célula
        const available = x.bandwidth() - 6;
        if (this.getComputedTextLength() > available) {
          d3.select(this).attr("textLength", available).attr("lengthAdjust", "spacingAndGlyphs");
        }
      });

    // Apenas células com dados recebem interação de clique/filtro
    marks(
      series.filter(d => d.count),
      d => m.classLabel(d.code) + " · " + d.year + "\nMediana: " + m.pct(d.median) + " · " + m.number(d.count) + " comparações",
      d => apply({ classCode: d.code, year: d.year })
    );

    // Legenda inferior com posicionamento dinâmico pela largura real do texto
    const legends = [[-100, "Menor que a mediana"], [100, "Maior que a mediana"]];
    const guide = svg.append("g");
    let cursor = 0;
    legends.forEach(([value, title], i) => {
      if (i) cursor += 14;
      guide.append("rect")
        .attr("x", cursor)
        .attr("y", -10)
        .attr("width", 12)
        .attr("height", 12)
        .attr("rx", 2)
        .attr("fill", fill(value));
      const labelNode = text(guide, cursor + 16, 1, title, "chart-legend").node();
      cursor += 16 + labelNode.getComputedTextLength();
    });
    const available = width - 14;
    const scale = cursor > available ? available / cursor : 1;
    guide.attr(
      "transform",
      "translate(" + Math.max(7, width - cursor * scale - 8) + "," + (height - 16) + ")" +
        (scale < 1 ? " scale(" + scale + ")" : "")
    );
  }

  // --------------------------------------------------------------------------
  // 5. Mapa Coroplético do Brasil — Cobertura das referências por UF
  //    D3: `d3.geoArea`, `d3.geoMercator`, `d3.geoPath`, `d3.scaleThreshold`
  // --------------------------------------------------------------------------
  function geographicMap(id, geography, entries, target, apply) {
    if (!orientedMaps.has(geography)) {
      // A projeção esférica do D3 espera anéis externos no sentido horário e furos no oposto.
      const polygon = rings => rings.map((ring, index) => {
        const clockwise = d3.geoArea({ type: "Polygon", coordinates: [ring] }) < 2 * Math.PI;
        return clockwise === (index === 0) ? ring : [...ring].reverse();
      });
      orientedMaps.set(geography, {
        ...geography,
        features: geography.features.map(feature => ({
          ...feature,
          geometry: {
            ...feature.geometry,
            coordinates: feature.geometry.type === "Polygon"
              ? polygon(feature.geometry.coordinates)
              : feature.geometry.coordinates.map(polygon),
          },
        })),
      });
    }

    const map = orientedMaps.get(geography);
    const { svg, width } = frame(id, 380, "Mapa das referências por estado");
    const height = width < 420 ? 325 : 420;
    svg.attr("viewBox", [0, 0, width, height]);

    // Projeção Mercator ajustada automaticamente aos limites da malha do IBGE
    const projection = d3.geoMercator().fitExtent([[14, 12], [width - 14, height - 12]], map);
    const path = d3.geoPath(projection);

    // Escala de faixas discretas (`scaleThreshold`) para colorir cada UF
    const states = new Map(entries.map(entry => [entry.uf, entry]));
    const color = d3.scaleThreshold()
      .domain([1, 10, 50, 100])
      .range(mapLegend.map(([fill]) => fill));

    const name = ({ properties }) => properties.name + " · " + properties.uf;
    const tooltip = feature => {
      const stats = states.get(feature.properties.uf);
      return name(feature) + "\n" + m.number(stats.comparisons) + " comparações\n" +
        m.number(stats.universities) + " universidades · " + m.number(stats.references) + " referências distintas";
    };
    const choose = ({ properties }) => apply({ state: properties.uf });

    // Desenho dos polígonos estaduais
    const regions = svg.append("g")
      .selectAll("path")
      .data(map.features)
      .join("path")
      .attr("class", "map-state hit")
      .attr("data-uf", d => d.properties.uf)
      .attr("d", path)
      .attr("fill", d => color(states.get(d.properties.uf)?.comparisons || 0))
      .attr("stroke", "var(--map-edge)")
      .attr("stroke-width", 1.1);

    marks(regions.filter(d => states.has(d.properties.uf)), tooltip, choose);
    regions.filter(d => !states.has(d.properties.uf))
      .append("title")
      .text(d => name(d) + " · Sem referência na seleção");

    // Contorno tracejado de destaque na UF da instituição-alvo (Ceará)
    const home = map.features.find(feature => feature.properties.uf === target);
    if (home) {
      svg.append("path")
        .attr("d", path(home))
        .attr("fill", "none")
        .attr("stroke", "var(--focus)")
        .attr("stroke-width", 2.6)
        .attr("stroke-dasharray", "4 2")
        .attr("pointer-events", "none");
    }

    // Marcador circular auxiliar para o Distrito Federal (área reduzida na escala nacional)
    if (states.has("DF")) {
      const district = map.features.find(feature => feature.properties.uf === "DF");
      const [x, y] = projection(district.properties.centroide);
      svg.append("circle")
        .attr("class", "map-district")
        .attr("aria-hidden", "true")
        .attr("cx", x)
        .attr("cy", y)
        .attr("r", 5)
        .attr("fill", color(states.get("DF").comparisons))
        .attr("stroke", "var(--map-edge)")
        .attr("stroke-width", 1.25)
        .on("click", () => {
          hideTooltip();
          choose(district);
        });
    }

    // Siglas posicionadas nos centroides das UFs com área suficiente (ou UF-alvo)
    for (const feature of map.features) {
      const { uf, centroide } = feature.properties;
      const [x, y] = projection(centroide);
      if ((path.area(feature) > 420 && states.has(uf)) || uf === target) {
        text(svg, x, y + 4, uf, "state-name").attr("text-anchor", "middle");
      }
    }
  }

  // --------------------------------------------------------------------------
  // 6. Rede Bipartida — Quem sustenta as comparações? (Classes × Universidades)
  //    D3: `d3.scalePoint` (posições verticais), `d3.linkHorizontal` (curvas Bézier),
  //        `d3.scaleSqrt` (espessura proporcional ao volume de comparações)
  // --------------------------------------------------------------------------
  function network(id, rows, institutions, filters, apply) {
    if (!rows.length) return empty(id);

    const graph = m.network(rows, filters);
    if (!graph.links.length) return empty(id, "Seleção sem vínculos institucionais.");

    const { svg, width, height } = frame(
      id,
      Math.max(215, graph.universities.length * 29 + 49),
      "Rede entre classes de materiais e instituições de referência",
      590
    );

    // Coluna esquerda (classes) e coluna direita (universidades)
    const start = width * .28;
    const end = width * .66;
    const yClass = d3.scalePoint().domain(graph.classes.map(d => d[0])).range([41, height - 13]).padding(.22);
    const yUniversity = d3.scalePoint().domain(graph.universities.map(d => d[0])).range([41, height - 13]).padding(.22);

    // Gerador de curvas horizontais e escala de raiz quadrada para espessura das ligações
    const bend = d3.linkHorizontal().x(d => d[0]).y(d => d[1]);
    const scale = d3.scaleSqrt().domain([1, Math.max(2, d3.max(graph.links, d => d.count))]).range([1, 13]);
    const line = d => bend({ source: [start, yClass(d.classCode)], target: [end, yUniversity(d.institution)] });

    // Arestas com opacidade 0.42 (melhora legibilidade nos cruzamentos) e área de clique ampliada (.link-hit)
    const edge = marks(
      svg.selectAll("g.network-link")
        .data(graph.links)
        .join("g")
        .attr("class", "network-link"),
      d => m.classLabel(d.classCode) + " · " + institutions[d.institution] + "\n" + m.number(d.count) + " comparações",
      d => apply({ classCode: d.classCode, institution: d.institution })
    );
    edge.append("path")
      .attr("class", "hit")
      .attr("d", line)
      .attr("fill", "none")
      .attr("stroke", connectionColor)
      .attr("stroke-opacity", .42)
      .attr("stroke-width", d => scale(d.count));
    edge.append("path").attr("class", "link-hit").attr("d", line);

    // Cabeçalhos das duas colunas
    text(svg, start - 12, 18, "Classes").attr("text-anchor", "end").attr("font-weight", 700);
    text(svg, end + 12, 18, "Universidades").attr("font-weight", 700);

    // Função auxiliar para desenhar os nós (círculo + rótulo) de cada lado do grafo
    function nodes(key, list, x, y, read, anchor) {
      const left = anchor === "end";
      const series = marks(
        svg.selectAll("g." + key + "-node")
          .data(list)
          .join("g")
          .attr("class", key + "-node")
          .attr("transform", d => "translate(" + x + "," + y(d[0]) + ")"),
        d => read(d[0]) + "\n" + m.number(d[1]) + " comparações na seleção",
        d => apply({ [key]: d[0] })
      );
      series.append("circle").attr("class", "hit").attr("r", 6.4).attr("fill", seriesColor);
      series.append("text")
        .attr("class", "axis-label")
        .attr("x", left ? -11 : 11)
        .attr("text-anchor", anchor)
        .attr("dominant-baseline", "middle")
        .text(d => label(read(d[0]), left ? Math.floor(start / 7.4) - 2 : Math.floor((width - end) / 7.4) - 2));
    }

    nodes("classCode", graph.classes, start, yClass, m.classShort, "end");
    nodes("institution", graph.universities, end, yUniversity, code => institutions[code], "start");
  }

  // --------------------------------------------------------------------------
  // 7. Barras Empilhadas — Cobertura por ano do preço
  //    D3: `d3.rollup`, `d3.stack`, `d3.scaleLinear` (X), `d3.scaleBand` (Y)
  // --------------------------------------------------------------------------
  function coverageBars(id, rows, apply) {
    if (!rows.length) return empty(id);

    // Contagem bidimensional por ano e situação de cobertura (incluída, excluída, sem preço)
    const keys = Object.keys(m.coverageNames);
    const grouped = d3.rollup(rows, group => group.length, m.scopeYear, r => r.coverage);
    const counts = [...grouped.entries()]
      .sort(([a], [b]) => a.localeCompare(b))
      .map(([year, group]) => ({
        year,
        ...Object.fromEntries(keys.map(key => [key, group.get(key) || 0])),
      }));

    const { svg, width, height } = frame(id, 243, "Barras empilhadas de cobertura por ano");
    const fills = categoryColors;
    const left = width > 420 ? 92 : 73;
    const right = 12;
    const bottom = 49;

    const x = d3.scaleLinear()
      .domain([0, d3.max(counts, d => d3.sum(keys, key => d[key]))])
      .nice()
      .range([left, width - right]);
    const y = d3.scaleBand()
      .domain(counts.map(d => d.year))
      .range([6, height - bottom])
      .padding(.28);

    axis(svg, "translate(0," + (height - bottom) + ")", d3.axisBottom(x).ticks(4).tickFormat(m.number));
    counts.forEach(row =>
      text(svg, left - 8, y(row.year) + y.bandwidth() / 2, m.labelForYear(row.year))
        .attr("text-anchor", "end")
        .attr("dominant-baseline", "middle")
    );

    // `d3.stack()` calcula os intervalos [start, end] acumulados de cada segmento empilhado
    const pile = d3.stack().keys(keys)(counts);
    const segments = pile.flatMap((part, i) =>
      part.filter(d => d[1] > d[0])
        .map(d => ({ start: d[0], end: d[1], year: d.data.year, key: part.key, color: fills[i] }))
    );

    marks(
      svg.selectAll("rect.coverage-mark")
        .data(segments)
        .join("rect")
        .attr("class", "coverage-mark hit"),
      d => m.labelForYear(d.year) + " · " + m.coverageNames[d.key] + "\n" + m.number(d.end - d.start) + " observações",
      d => apply({ year: d.year, coverage: d.key })
    )
      .attr("x", d => x(d.start))
      .attr("y", d => y(d.year))
      .attr("height", y.bandwidth())
      .attr("width", d => Math.max(1, x(d.end) - x(d.start)))
      .attr("fill", d => d.color);

    text(svg, left, height - 6, "Observações da UFC");
  }

  // --------------------------------------------------------------------------
  // 8. Gráfico de Rosca (Donut) — Encaminhamento dos itens sem preço
  //    D3: `d3.rollup`, `d3.pie`, `d3.arc`
  // --------------------------------------------------------------------------
  function triageDonut(id, rows, apply) {
    const missing = rows.filter(r => r.triage);
    if (!missing.length) return empty(id, "Nenhum item da triagem nesta seleção.");

    const keys = Object.keys(m.triageNames);
    const data = d3.rollup(missing, group => group.length, r => r.triage);
    const { svg, width, height } = frame(id, 243, "Rosca de encaminhamento dos itens da triagem");
    const fills = categoryColors;

    // Geometria do anel: `d3.pie()` gera os ângulos e `d3.arc()` desenha as fatias com espaçamento
    const radius = Math.min(width * .26, 91);
    const center = [radius + 8, height / 2];
    const wedges = d3.pie()
      .sort(null)
      .value(d => d.count)(
        keys.map((key, i) => ({ key, count: data.get(key) || 0, color: fills[i] }))
          .filter(d => d.count)
      );
    const arc = d3.arc()
      .innerRadius(radius * .64)
      .outerRadius(radius)
      .padAngle(.016);

    marks(
      svg.append("g")
        .attr("transform", "translate(" + center.join(",") + ")")
        .selectAll("path")
        .data(wedges)
        .join("path")
        .attr("class", "triage-mark hit"),
      d => m.triageNames[d.data.key] + "\n" + m.number(d.data.count) + " itens",
      d => apply({ triage: d.data.key })
    )
      .attr("d", arc)
      .attr("fill", d => d.data.color);

    // Total central da rosca
    text(svg, center[0], center[1] + 6, m.number(missing.length), "mark-text")
      .attr("text-anchor", "middle")
      .attr("fill", "var(--ink)");

    // Legenda lateral alinhada à direita do anel
    keys.forEach((key, i) => {
      const x = center[0] + radius + 11;
      const y = 84 + i * 34;
      svg.append("rect")
        .attr("x", x)
        .attr("y", y - 11)
        .attr("width", 11)
        .attr("height", 11)
        .attr("rx", 2)
        .attr("fill", fills[i]);
      text(
        svg,
        x + 16,
        y - 1,
        label(m.triageNames[key], width > 395 ? 28 : 17) + " (" + m.number(data.get(key) || 0) + ")"
      );
    });
  }

  return {
    classBars,
    coverageBars,
    frame,
    geographicMap,
    heatmap,
    hideTooltip,
    label,
    mapLegend,
    marks,
    network,
    scatter,
    text,
    timeline,
    triageDonut,
  };
})();
