"use strict";

/**
 * ============================================================================
 * DashboardServiceNetwork — Grafo bipartido de Contratos de Serviços (D3.js)
 * ============================================================================
 * Responsabilidade:
 *   Renderizar a aba "Contratos de serviços", conectando grupos de serviços
 *   (CATSER / descrição normalizada) aos fornecedores (CNPJ) contratados pela
 *   UFC no Portal da Transparência, junto com filtros, totalizadores e tabela.
 *
 * Primitivas D3.js utilizadas:
 *   - `d3.rollups`, `d3.greatest`, `d3.sum` (agregação de contratos e valores)
 *   - `d3.scalePoint` (posicionamento vertical de serviços e fornecedores)
 *   - `d3.linkHorizontal` (curvas Bézier ligando serviço → fornecedor)
 *   - `d3.scaleSqrt` (espessura proporcional ao número de contratos)
 *   - `d3.select().selectAll().data().join()` (renderização do grafo e da tabela)
 */
const DashboardServiceNetwork = (() => {
  const m = DashboardModel;
  const charts = DashboardCharts;
  const chartId = "service-chart";

  // Utilitários de formatação (CNPJ, datas, contagem de contratos e rótulo CATSER)
  const formatCnpj = value => value.replace(/^(..)(...)(...)(....)(..)$/, "$1.$2.$3/$4-$5");
  const formatDate = value => value.split("-").reverse().join("/");
  const contractCount = rows => new Set(rows.map(row => row.contract)).size;
  const contractLabel = count => m.number(count) + (count === 1 ? " contrato" : " contratos");
  const codeLabel = row => row.serviceCode ? "CATSER " + row.serviceCode : "Sem código CATSER";

  // Monta o link público do contrato (ficha direta no Contratos.gov.br ou busca no Portal)
  function contractSource(row) {
    if (row.contractDetailId) {
      return {
        url: "https://contratos.comprasnet.gov.br/transparencia/contratos/" + row.contractDetailId,
        label: "Ver contrato no Contratos.gov.br",
      };
    }
    const filters = new URLSearchParams({
      assinaturaDe: formatDate(row.signed),
      assinaturaAte: formatDate(row.signed),
    });
    const number = /^(\d{5})(\d{4})$/.exec(row.contract);
    if (number) {
      filters.set("numeroContrato", number[1]);
      filters.set("anoContrato", number[2]);
    }
    if (row.purchase.startsWith("153045")) filters.set("orgaos", "OR26233");
    return {
      url: "https://portaldatransparencia.gov.br/contratos/consulta?" + filters,
      label: "Buscar contrato no Portal da Transparência",
    };
  }

  // Soma o valor final dos contratos distintos de um grupo de serviço (sem duplicar itens do mesmo contrato)
  function summarizeContracts(group) {
    const amounts = d3.rollups(
      group,
      items => {
        const published = items.filter(item => Number.isFinite(item.contractValueCents));
        return d3.greatest(published, item => item.contractMember)?.contractValueCents;
      },
      row => row.contract
    );
    const known = amounts.filter(([, cents]) => cents !== undefined);
    const total = known.length ? m.money(d3.sum(known, ([, cents]) => cents) / 100) : "Valor indisponível";
    return {
      count: amounts.length,
      amountLabel: total + (known.length && known.length < amounts.length ? " · parcial" : ""),
    };
  }

  // Atualiza a tabela "Itens por contrato" usando data join do D3 (`selectAll("tr").data().join()`)
  function showTable(rows) {
    const lines = d3.select("#service-records").selectAll("tr").data(rows).join("tr");
    lines.selectAll("*").remove();

    const service = lines.append("td").text(row => row.serviceLabel);
    service.append("small").text(row => codeLabel(row) + " · item " + row.item);
    service.filter(row => row.description && row.serviceLabel !== row.description)
      .append("small")
      .text(row => row.description);

    const supplier = lines.append("td").text(row => row.supplier);
    supplier.append("small").text(row => formatCnpj(row.cnpj));

    lines.append("td").text(row => row.contract);
    lines.append("td").text(row => formatDate(row.signed));

    const sources = lines.append("td");
    sources.append("a")
      .datum(row => ({ contract: row.contract, ...contractSource(row) }))
      .attr("href", source => source.url)
      .attr("aria-label", source => source.label + " (" + source.contract + ")")
      .text(source => source.label);

    const details = sources.append("details");
    details.append("summary").text("Localizar no CSV");
    details.append("small").text(row => row.contractMember + " · linha " + row.contractLine);
    details.append("small").text(row => row.itemMember + " · linha " + row.itemLine);
    details.append("small").text(row => "Compra " + row.purchase);
  }

  // --------------------------------------------------------------------------
  // Renderização do Grafo Bipartido em SVG (Serviços × Fornecedores)
  // --------------------------------------------------------------------------
  function draw(rows, select) {
    if (!rows.length) {
      const plot = d3.select("#" + chartId);
      plot.selectAll("*").remove();
      plot.append("p").attr("class", "empty").text("Nenhum contrato no recorte selecionado.");
      return;
    }

    // 1. Agrega nós da esquerda (serviços), nós da direita (fornecedores) e arestas (serviço ↔ CNPJ)
    const byName = (a, b) => a.name.localeCompare(b.name, "pt-BR");
    const services = d3.rollups(
      rows,
      group => ({
        filters: { service: group[0].service },
        name: group[0].serviceLabel,
        id: codeLabel(group[0]),
        ...summarizeContracts(group),
      }),
      row => row.service
    ).map(([, node]) => node).sort(byName);

    const suppliers = d3.rollups(
      rows,
      group => ({
        filters: { cnpj: group[0].cnpj },
        name: group[0].supplier,
        id: formatCnpj(group[0].cnpj),
        count: contractCount(group),
      }),
      row => row.cnpj
    ).map(([, node]) => node).sort(byName);

    const connections = d3.rollups(rows, contractCount, row => row.service, row => row.cnpj)
      .flatMap(([service, suppliers]) =>
        suppliers.map(([cnpj, count]) => ({ filters: { service, cnpj }, count }))
      );

    // 2. Dimensões e escalas espaciais (`scalePoint` para Y e `scaleSqrt` para espessura das arestas)
    const height = Math.max(150, 66 + Math.max(services.length * 44, suppliers.length * 35));
    const { svg, width } = charts.frame(chartId, height, "Rede de serviços e fornecedores da UFC", 710);
    svg.attr("aria-describedby", "service-chart-help");

    const left = Math.round(width * .33);
    const right = Math.round(width * .67);
    const serviceY = d3.scalePoint(services.map(node => node.filters.service), [44, height - 28]);
    const supplierY = d3.scalePoint(suppliers.map(node => node.filters.cnpj), [44, height - 20]);

    const serviceById = new Map(services.map(node => [node.filters.service, node]));
    const supplierById = new Map(suppliers.map(node => [node.filters.cnpj, node]));

    // Gerador de curvas Bézier horizontais e escala de espessura das ligações
    const curve = d3.linkHorizontal();
    const path = ({ filters: { service, cnpj } }) => curve({
      source: [left, serviceY(service)],
      target: [right, supplierY(cnpj)],
    });
    const stroke = d3.scaleSqrt([1, Math.max(2, d3.max(connections, edge => edge.count))], [2, 13]);

    // 3. Desenho das arestas interativas (curva visível + faixa transparente .link-hit para clique fácil)
    const edge = charts.marks(
      svg.selectAll(".service-edge")
        .data(connections)
        .join("g")
        .attr("class", "service-edge network-link"),
      ({ filters: { service, cnpj }, count }) =>
        serviceById.get(service).name + "\n" + supplierById.get(cnpj).name + "\n" + contractLabel(count),
      select
    );
    edge.append("path")
      .attr("class", "hit")
      .attr("d", path)
      .attr("fill", "none")
      .attr("stroke", "var(--data-connection)")
      .attr("stroke-opacity", .55)
      .attr("stroke-width", d => stroke(d.count));
    edge.append("path").attr("class", "link-hit").attr("d", path);

    // 4. Cabeçalhos e nós das duas colunas (serviços à esquerda com valor somado; fornecedores à direita)
    charts.text(svg, left - 13, 16, "Serviços", "axis-label service-heading").attr("text-anchor", "end");
    charts.text(svg, right + 13, 16, "Fornecedores", "axis-label service-heading");

    function addNodes(nodes, x, position, key, anchor) {
      const offset = anchor === "end" ? -13 : 13;
      const showAmount = key === "service";
      const group = charts.marks(
        svg.append("g")
          .selectAll(".service-node")
          .data(nodes)
          .join("g")
          .attr("class", "service-node")
          .attr("transform", node => "translate(" + x + "," + position(node.filters[key]) + ")"),
        node => [node.name, node.id, contractLabel(node.count), node.amountLabel].filter(Boolean).join("\n"),
        select
      );
      group.append("circle").attr("class", "hit").attr("r", 6).attr("fill", "var(--data)");

      // Ajusta dinamicamente o comprimento do nome para caber na margem lateral sem invadir as arestas
      const available = (anchor === "end" ? left : width - right) - 20;
      group.append("text")
        .attr("class", "axis-label")
        .attr("x", offset)
        .attr("y", showAmount ? -10 : -2)
        .attr("text-anchor", anchor)
        .text(node => node.name)
        .each(function (node) {
          let length = node.name.length;
          let measured = this.getComputedTextLength();
          while (measured > available && length > 1) {
            length = Math.max(1, Math.floor(length * available / measured));
            this.textContent = charts.label(node.name, length);
            measured = this.getComputedTextLength();
          }
        });

      group.append("text")
        .attr("class", "axis-label service-id")
        .attr("x", offset)
        .attr("y", showAmount ? 4 : 12)
        .attr("text-anchor", anchor)
        .text(node => node.id);

      if (showAmount) {
        group.append("text")
          .attr("class", "axis-label service-amount")
          .attr("x", offset)
          .attr("y", 18)
          .attr("text-anchor", anchor)
          .text(node => node.amountLabel);
      }
    }

    addNodes(services, left, serviceY, "service", "end");
    addNodes(suppliers, right, supplierY, "cnpj", "start");
  }

  // --------------------------------------------------------------------------
  // Inicialização da aba, filtros de busca/ano e destaque visual de seleção
  // --------------------------------------------------------------------------
  function mount(rows, uasg) {
    if (!Array.isArray(rows)) return null;

    const $ = id => document.getElementById(id);
    const year = $("service-year");
    const search = $("service-search");
    const reset = $("service-reset");

    const years = [...new Set(rows.map(row => row.signed.slice(0, 4)))].sort();
    for (const value of years) year.add(new Option(value, value));

    $("service-scope").textContent = years.length
      ? "Assinaturas de " + (years.length === 1 ? years[0] : years[0] + " a " + years.at(-1)) + " na UASG " + uasg + "."
      : "Nenhuma assinatura documentada na UASG " + uasg + " para este recorte.";

    // Índice pré-normalizado para busca instantânea por texto/CNPJ/CATSER
    const searchIndex = new Map(rows.map(row => [
      row,
      m.norm([
        row.serviceLabel, codeLabel(row), row.description, row.supplier, row.cnpj,
        formatCnpj(row.cnpj), row.contract, row.item, row.purchase,
      ].join(" ")),
    ]));

    let visible = rows;
    let selection = null;

    const isSelected = filters => selection && filters.service === selection.service && filters.cnpj === selection.cnpj;

    // Atualiza contadores, estado visual (atenuando nós/arestas fora da seleção) e tabela
    function update() {
      const filtered = visible.filter(row =>
        !selection || Object.entries(selection).every(([key, value]) => row[key] === value)
      );
      $("service-contract-count").textContent = m.number(contractCount(filtered));
      $("service-supplier-count").textContent = m.number(new Set(filtered.map(row => row.cnpj)).size);
      $("service-group-count").textContent = m.number(new Set(filtered.map(row => row.service)).size);
      $("service-record-count").textContent = m.number(filtered.length) +
        (filtered.length === 1 ? " item por contrato" : " itens por contrato");
      reset.disabled = !search.value && !year.value && !selection;

      d3.select("#" + chartId).selectAll(".mark")
        .attr("aria-pressed", node => String(Boolean(isSelected(node.filters))))
        .classed("service-dimmed", node => selection && Object.entries(selection)
          .some(([key, value]) => node.filters[key] && node.filters[key] !== value));

      showTable(filtered);
    }

    function select(node) {
      selection = isSelected(node.filters) ? null : node.filters;
      update();
    }

    function refresh() {
      const query = m.norm(search.value);
      visible = rows.filter(row =>
        (!year.value || row.signed.startsWith(year.value)) && searchIndex.get(row).includes(query)
      );
      draw(visible, select);
      update();
    }

    for (const [field, event] of [[search, "input"], [year, "change"]]) {
      field.addEventListener(event, () => {
        selection = null;
        refresh();
      });
    }

    reset.addEventListener("click", () => {
      search.value = year.value = "";
      selection = null;
      refresh();
      search.focus();
    });

    return { refresh };
  }

  return { mount };
})();
