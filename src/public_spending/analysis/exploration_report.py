"""Figuras Matplotlib exportáveis e relatório HTML autônomo, sem recursos externos."""

import html
import math
import os
import tempfile
import textwrap
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

# Rendering must also work on headless machines with a read-only home directory.
os.environ.setdefault(
    "MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "public-spending-matplotlib")
)

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

from public_spending.analysis.exploration import SCOPE_LABELS  # noqa: E402
from public_spending.analysis.tables import identifier  # noqa: E402
from public_spending.pipeline.prepare import records  # noqa: E402

INK, BLUE, TEAL, AMBER, GRAY = "#20364b", "#285a9d", "#087f75", "#bd7918", "#d8dee4"
COLORS = dict(zip(SCOPE_LABELS, (BLUE, TEAL, AMBER, "#8764ad"), strict=True))
plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.titlesize": 12,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK,
        "ytick.color": INK,
        "axes.edgecolor": "#aab6c1",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.titleweight": "bold",
        "svg.fonttype": "none",
        "svg.hashsalt": "exploration-v1",
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "savefig.facecolor": "white",
    }
)


def integer(value) -> str:
    return f"{value:,.0f}".replace(",", ".")


def number(value) -> str:
    return f"{value:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")


# Salva a figura com sua nota de leitura e libera o objeto do Matplotlib.
def finish(fig, dest: Path, name: str, note: str) -> None:
    # Reserve a physical margin so footnotes never share tick/axis labels.
    bottom = 0.55 / fig.get_figheight()
    engine = fig.get_layout_engine()
    if engine is not None:
        engine.set(rect=(0, bottom, 1, 1 - bottom))
    fig.text(0.02, 0.015, note, fontsize=9, color="#546574", va="bottom")
    fig.savefig(dest / f"{name}.svg", bbox_inches="tight", metadata={"Date": None})
    fig.savefig(dest / f"{name}.png", bbox_inches="tight", dpi=150)
    plt.close(fig)


def unit_label(code: str) -> str:
    return {
        "unit": "unidade",
        "sheet": "folha",
        "pair": "par",
        "test": "teste",
        "dose": "dose",
    }.get(code, code)


# Mostra a composição da base entre observações incluídas, excluídas e sem preço.
def coverage_plot(dest: Path, rows: list[dict]) -> None:
    years = sorted({r["analysis_year"] for r in rows})
    statuses = (
        "Exploração comparativa",
        "Apenas descritivo",
        "Outras exclusões",
        "Fora do período",
        "Sem preço",
    )
    lookup = {(r["analysis_year"], r["status"]): r["observation_count"] for r in rows}
    fig, ax = plt.subplots(figsize=(12, 5.2), layout="constrained")
    left = [0] * len(years)
    for status, color in zip(
        statuses, (BLUE, TEAL, AMBER, "#a6b1bd", "#e5e9ed"), strict=True
    ):
        values = [lookup.get((year, status), 0) for year in years]
        ax.barh(years, values, left=left, label=status, color=color, height=0.6)
        for index, value in enumerate(values):
            if value >= 100:
                ax.text(
                    left[index] + value / 2,
                    index,
                    integer(value),
                    ha="center",
                    va="center",
                    color="white" if color in (BLUE, TEAL) else INK,
                    fontsize=9,
                )
        left = [a + b for a, b in zip(left, values, strict=True)]
    ax.invert_yaxis()
    ax.set(
        title="Quanto do universo possui preço utilizável?",
        xlabel="Observações-alvo da UFC",
    )
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: integer(v)))
    ax.legend(loc="upper right", fontsize=8, frameon=False)
    ax.grid(axis="x", alpha=0.12)
    finish(
        fig,
        dest,
        "01_coverage",
        "Universo completo: inclui datas ausentes e resultados fora de 2023–2025. Observações não são compras únicas.",
    )


# Visualiza a distribuição das observações por categoria.
def category_plot(dest: Path, rows: list[dict]) -> None:
    shown = rows[:10]
    labels = [r["catalog_class"] for r in shown]
    fig, ax = plt.subplots(figsize=(12, 5.7), layout="constrained")
    included = [r["included_count"] for r in shown]
    excluded = [r["observation_count"] - r["included_count"] for r in shown]
    ax.barh(labels, included, color=BLUE, label="Incluídas")
    ax.barh(labels, excluded, left=included, color=GRAY, label="Excluídas")
    for index, count in enumerate(included):
        ax.text(
            count + excluded[index] + 5,
            index,
            f"{integer(count)} incluídas",
            va="center",
            fontsize=9,
        )
    ax.invert_yaxis()
    ax.set(
        title="Quais classes concentram os dados disponíveis?",
        xlabel="Observações-alvo",
        ylabel="Classe CATMAT",
    )
    ax.margins(x=0.24)
    ax.legend(frameon=False, loc="lower right")
    ax.grid(axis="x", alpha=0.12)
    finish(
        fig,
        dest,
        "02_categories",
        "Dez classes com mais observações incluídas; exclusões da mesma classe aparecem em cinza. Não representa gasto.",
    )


# Mostra onde há dados para exploração segundo os grupos e o recorte.
def availability_plot(dest: Path, rows: list[dict]) -> None:
    keys = sorted({(r["analysis_year"], r["price_type"]) for r in rows})
    statuses = (
        "Mesmo conceito",
        "Somente outro conceito",
        "Sem candidato universitário",
        "Restrição documental",
    )
    lookup = {
        (r["analysis_year"], r["price_type"], r["status"]): r["observation_count"]
        for r in rows
    }
    labels = [
        f"{year} · {'homologado' if kind == 'homologado' else 'praticado'}"
        for year, kind in keys
    ]
    fig, ax = plt.subplots(figsize=(12, 5.6), layout="constrained")
    left = [0] * len(keys)
    for status, color in zip(statuses, (TEAL, AMBER, GRAY, "#9a719a"), strict=True):
        values = [lookup.get((*key, status), 0) for key in keys]
        ax.barh(labels, values, left=left, label=status, color=color)
        left = [a + b for a, b in zip(left, values, strict=True)]
    ax.invert_yaxis()
    ax.set(
        title="A disponibilidade de comparadores depende do conceito de preço",
        xlabel="Observações UFC incluídas na base consolidada",
    )
    ax.legend(frameon=False, fontsize=8, loc="lower right")
    ax.grid(axis="x", alpha=0.12)
    finish(
        fig,
        dest,
        "03_availability",
        "Categorias mutuamente exclusivas. Candidatos estruturados da consolidação, antes do complemento homologado e do filtro de descrição.",
    )


def panel_title(group: dict) -> str:
    name = group["description_original"].split(",")[0]
    return (
        textwrap.fill(name[:70], 35)
        + f"\nCATMAT {group['catmat']} · {group['analysis_year']} · {group['price_type']}"
    )


# Detalha preços e quantidades dos produtos selecionados a partir dos membros de cada grupo.
def product_plots(dest: Path, selection: list[dict], observations: list[dict]) -> None:
    selected = [r for r in selection if r["selected"]]
    by_group: dict[str, list[dict]] = defaultdict(list)
    for row in observations:
        by_group[row["exploratory_group_id"]].append(row)
    count = len(selected)
    if not count:
        return
    cols = min(count, 2)
    for quantity, name in ((False, "04_prices"), (True, "05_quantities")):
        fig, axes = plt.subplots(
            math.ceil(count / cols),
            cols,
            figsize=(14, 3.9 * math.ceil(count / cols)),
            squeeze=False,
            layout="constrained",
        )
        for ax, group in zip(axes.flat, selected, strict=False):
            members = by_group[group["exploratory_group_id"]]
            scopes = [s for s in SCOPE_LABELS if any(r["scope"] == s for r in members)]
            for index, scope in enumerate(scopes):
                subset = sorted(
                    (r for r in members if r["scope"] == scope),
                    key=lambda r: r["observation_id"],
                )
                prices = [float(Decimal(r["price_normalized_exact"])) for r in subset]
                if quantity:
                    quantities = [
                        float(Decimal(r["quantity_normalized_exact"])) for r in subset
                    ]
                    ax.scatter(
                        quantities,
                        prices,
                        color=COLORS[scope],
                        s=55,
                        alpha=0.8,
                        label=SCOPE_LABELS[scope],
                        edgecolors="white",
                        linewidth=0.5,
                    )
                else:
                    jitter = [
                        index
                        + (
                            (int(identifier(r["observation_id"])[:8], 16) % 101) / 100
                            - 0.5
                        )
                        * 0.2
                        for r in subset
                    ]
                    ax.scatter(
                        prices,
                        jitter,
                        color=COLORS[scope],
                        s=60,
                        alpha=0.85,
                        edgecolors="white",
                        linewidth=0.5,
                    )
            all_prices = [float(Decimal(r["price_normalized_exact"])) for r in members]
            if quantity:
                all_qty = [
                    float(Decimal(r["quantity_normalized_exact"])) for r in members
                ]
                if max(all_qty) / min(all_qty) >= 20:
                    ax.set_xscale("log")
                if max(all_prices) / min(all_prices) >= 50:
                    ax.set_yscale("log")
                ax.set(
                    xlabel=f"Quantidade na unidade-base ({unit_label(group['base_unit'])})",
                    ylabel=f"Preço nominal (R$ / {unit_label(group['base_unit'])})",
                )
                ax.legend(frameon=False, fontsize=7, loc="best")
            else:
                if max(all_prices) / min(all_prices) >= 50:
                    ax.set_xscale("log")
                ax.set_yticks(
                    range(len(scopes)),
                    [
                        f"{'UFC' if s == 'target_institution' else 'Universidades' if s == 'other_university_candidate' else SCOPE_LABELS[s]} (n={sum(r['scope'] == s for r in members)})"
                        for s in scopes
                    ],
                    fontsize=9,
                )
                ax.set_ylim(-0.5, len(scopes) - 0.5)
                ax.set_xlabel(
                    f"Preço nominal normalizado (R$ / {unit_label(group['base_unit'])})"
                )
                ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: number(v)))
            ax.set_title(panel_title(group), fontsize=10, pad=12)
            if ax.get_xscale() == "linear":
                ax.xaxis.set_major_locator(plt.MaxNLocator(nbins=5))
            if quantity and ax.get_yscale() == "linear":
                ax.yaxis.set_major_locator(plt.MaxNLocator(nbins=5))
            ax.grid(alpha=0.13)
        for ax in list(axes.flat)[count:]:
            ax.set_visible(False)
        finish(
            fig,
            dest,
            name,
            "Cada ponto é uma observação; sobreposições são possíveis. Mesma descrição, ano, unidade e conceito; condições não certificadas. Eixos log quando indicados.",
        )


# Mostra a distribuição institucional dos registros de referência.
def institution_plot(dest: Path, rows: list[dict]) -> None:
    fig, ax = plt.subplots(figsize=(12, 5.3), layout="constrained")
    shown = sorted(
        rows, key=lambda r: (-r["observation_count"], r["institution_code"])
    )[:10]
    if shown:
        labels = [textwrap.fill(r["institution_name"], 48) for r in shown]
        bars = ax.barh(
            labels,
            [r["observation_count"] for r in shown],
            color=[COLORS[r["scope"]] for r in shown],
        )
        ax.bar_label(bars, padding=4)
        ax.invert_yaxis()
        ax.margins(x=0.15)
    else:
        ax.text(
            0.5,
            0.5,
            "Nenhum comparador com descrição compatível nesta seleção",
            transform=ax.transAxes,
            ha="center",
        )
    ax.set(
        title="Quem compõe a amostra externa dos produtos selecionados?",
        xlabel="Observações de referência",
    )
    ax.xaxis.set_major_locator(plt.MaxNLocator(integer=True))
    finish(
        fig,
        dest,
        "06_institutions",
        "Até dez instituições, ordenadas por observações. Seleção dirigida; não representa participação nas compras federais.",
    )


def table(headers: list[str], rows: list[list], *, searchable: bool = False) -> str:
    attrs = ' id="category-table"' if searchable else ""
    head = "".join(f"<th scope='col'>{html.escape(label)}</th>" for label in headers)
    body = "".join(
        "<tr>"
        + "".join(f"<td>{html.escape(str(value))}</td>" for value in row)
        + "</tr>"
        for row in rows
    )
    return f"<div class='table-wrap'><table{attrs}><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>"


# Expõe os membros dos grupos e suas informações de origem para conferência no relatório.
def observation_table(members: list[dict]) -> str:
    headers = (
        "Órgão",
        "Compra / item",
        "Fornecedor",
        "Preço original (R$)",
        "Quantidade original",
        "Unidade original",
        "Fonte",
    )
    body = []
    for row in sorted(members, key=lambda r: (r["role"], r["observation_id"])):
        cells = [
            row["institution_name"],
            row["purchase_id"] + " / " + row["item_id"],
            row["supplier_id"] or "Não informado",
            number(row["price_original"]),
            number(row["quantity"]),
            row["unit_original"],
        ]
        url = row.get("source_url") or ""
        link = (
            f'<a href="{html.escape(url, quote=True)}" rel="noopener noreferrer">Registro oficial</a>'
            if url.startswith("https://")
            else "Fonte não informada"
        )
        body.append(
            "<tr>"
            + "".join(f"<td>{html.escape(str(v))}</td>" for v in cells)
            + f"<td>{link}</td></tr>"
        )
    return (
        "<div class='table-wrap'><table><thead><tr>"
        + "".join(f"<th>{h}</th>" for h in headers)
        + "</tr></thead><tbody>"
        + "".join(body)
        + "</tbody></table></div>"
    )


# Gera as figuras e monta o relatório HTML com tabelas, resultados e notas metodológicas.
def render(directory: Path, summary: dict) -> None:
    figures = directory / "figures"
    figures.mkdir()
    years = list(records(directory / "coverage_by_year.parquet"))
    categories = list(records(directory / "category_coverage.parquet"))
    availability = list(records(directory / "comparator_availability.parquet"))
    selection = list(records(directory / "group_selection.parquet"))
    observations = list(records(directory / "plot_observations.parquet"))
    statistics = list(records(directory / "group_statistics.parquet"))
    institutions = list(records(directory / "institution_composition.parquet"))
    coverage_plot(figures, years)
    category_plot(figures, categories)
    availability_plot(figures, availability)
    product_plots(figures, selection, observations)
    institution_plot(figures, institutions)
    names = {
        "01_coverage": "A cobertura inclui os casos sem preço e fora do recorte, para que as ausências continuem visíveis.",
        "02_categories": "Classes ordenadas por disponibilidade, com as exclusões ao lado das observações retidas.",
        "03_availability": "Ter o mesmo CATMAT não resolve diferenças entre o preço homologado e o da pesquisa.",
        "04_prices": "Produtos selecionados por cobertura. Valores preservados; não houve seleção pela diferença de preço.",
        "05_quantities": "Preço e escala da compra vistos em conjunto. Não foi ajustado modelo causal ou estatístico.",
        "06_institutions": "A composição institucional ajuda a perceber a concentração e os limites da amostra.",
    }
    cards = "".join(
        f"<div class='card'><strong>{integer(summary[key])}</strong><span>{label}</span></div>"
        for key, label in (
            ("target_universe", "observações UFC no universo"),
            ("target_included", "observações UFC retidas"),
            (
                "targets_with_described_matching_universities",
                "alvos com candidatos universitários e descrição compatível",
            ),
        )
    )
    figure_html = []
    for name, caption in names.items():
        path = figures / f"{name}.svg"
        if path.exists():
            svg = path.read_text()
            svg = svg[svg.index("<svg") :]
            figure_html.append(
                f"<figure aria-label='{html.escape(caption)}'>{svg}<figcaption>{caption} <a href='figures/{name}.png'>PNG</a> · <a href='figures/{name}.svg'>SVG</a></figcaption></figure>"
            )
    details = []
    for group in (r for r in selection if r["selected"]):
        gid = group["exploratory_group_id"]
        stats = [r for r in statistics if r["exploratory_group_id"] == gid]
        stat_table = table(
            [
                "Escopo",
                "Observações",
                "Compras",
                "Instituições",
                "Fornecedores",
                "Mínimo",
                "Mediana",
                "Máximo",
            ],
            [
                [
                    SCOPE_LABELS[r["scope"]],
                    r["observation_count"],
                    r["distinct_purchases"],
                    r["distinct_institutions"],
                    r["distinct_suppliers"],
                    number(r["price_min"]),
                    number(r["price_median"]),
                    number(r["price_max"]),
                ]
                for r in stats
            ],
        )
        member_table = observation_table(
            [r for r in observations if r["exploratory_group_id"] == gid]
        )
        details.append(
            f"<details><summary>CATMAT {html.escape(group['catmat'])} · {group['analysis_year']} · {html.escape(group['description_original'].split(',')[0])}</summary><p>{html.escape(group['description_original'])}</p><p>Unidade original: {html.escape(group['unit_original'])}. Valores em R$/{html.escape(unit_label(group['base_unit']))}. Conceito: {group['price_type']}.</p>{stat_table}<p>A mediana é apenas descritiva, inclusive quando há uma única observação. Não constitui benchmark.</p>{member_table}<p>Grupo: <code>{gid}</code></p></details>"
        )
    category_table = table(
        [
            "Classe",
            "Universo",
            "Incluídas",
            "Descrição utilizável para comparação",
            "Itens",
            "Compras",
        ],
        [
            [
                r["catalog_class"],
                r["observation_count"],
                r["included_count"],
                r["described_count"],
                r["distinct_items"],
                r["distinct_purchases"],
            ]
            for r in categories
        ],
        searchable=True,
    )
    findings = (
        f"A base retém {integer(summary['target_included'])} das {integer(summary['target_universe'])} observações UFC. As ausências não são preenchidas como zero.",
        f"Dos {integer(summary['structured_same_type_university_targets'])} alvos com candidatos universitários estruturados do mesmo conceito, {integer(summary['structured_same_type_university_targets_with_description'])} têm descrição utilizável. A disponibilidade por CATMAT não basta para o gráfico comparativo.",
        f"O complemento oficial local preserva {integer(summary['official_observations'])} observações homologadas próprias. Com ele, {integer(summary['targets_with_described_matching_universities'])} alvos possuem candidatos universitários com a mesma descrição normalizada e a mesma chave de unidade, ano e preço.",
        f"Os gráficos detalham {summary['selected_groups']} grupos, com {summary['selected_targets']} observações UFC e {summary['selected_references']} referências. São exemplos dirigidos, com amostras pequenas, sem benchmark validado ou atribuição de irregularidade.",
    )
    findings_html = "".join(f"<li>{html.escape(text)}</li>" for text in findings)
    document = f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Compras da UFC — exploração de preços 2023–2025</title>
<style>
:root{{color-scheme:light;--ink:{INK};--blue:{BLUE}}}*{{box-sizing:border-box}}body{{margin:0;background:#f4f6f8;color:var(--ink);font:16px/1.6 system-ui,sans-serif}}main{{max-width:1180px;margin:auto;padding:36px 24px}}header{{border-top:6px solid var(--blue);padding:22px 0}}h1{{font-size:clamp(2rem,4vw,3rem);line-height:1.12;margin:10px 0}}h2{{margin-top:36px}}.eyebrow{{color:#526c83;letter-spacing:.12em;font-size:.8rem;text-transform:uppercase}}.cards{{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}}.card,figure,details{{background:white;border:1px solid #dbe2e8;border-radius:10px;padding:20px}}.card strong{{display:block;font-size:2rem}}.card span{{font-size:.9rem}}figure{{margin:24px 0}}figure svg{{width:100%;height:auto}}figcaption{{font-size:.85rem;color:#526574}}a{{color:#205b9a}}li{{margin-bottom:12px}}details{{margin:12px 0}}summary{{cursor:pointer;font-weight:650}}.table-wrap{{overflow:auto}}table{{width:100%;border-collapse:collapse;font-size:.88rem}}th,td{{padding:9px 12px;border-bottom:1px solid #dbe2e8;text-align:left;vertical-align:top}}th{{background:#edf2f6}}code{{overflow-wrap:anywhere;font-size:.8rem}}input{{padding:10px;border:1px solid #9aafbf;border-radius:5px;font:inherit}}footer{{font-size:.85rem;border-top:1px solid #cbd7e0;margin-top:30px;padding-top:20px}}@media(max-width:650px){{.cards{{grid-template-columns:1fr}}main{{padding:16px}}}}@media print{{body{{background:white}}main{{max-width:none}}figure{{break-inside:avoid}}details{{display:block}}input{{display:none}}}}
</style></head><body><main>
<header><div class="eyebrow">Visualização de Dados · UFC · 2023–2025</div><h1>Compras da UFC em perspectiva</h1><p>Cobertura, preços observados e composição dos candidatos à comparação. UASG 153045; valores nominais em reais.</p></header>
<div class="cards">{cards}</div><h2>O que os dados permitem observar</h2><ul>{findings_html}</ul>
{"".join(figure_html)}<h2>Produtos e denominadores</h2><p>Mesma descrição normalizada e chave de comparação; condições de entrega, marca e especificações efetivamente ofertadas não foram certificadas. Os IDs permitem retomar a fonte.</p>{"".join(details)}
<h2>Cobertura por classe</h2><label for="category-search">Filtrar classe: </label><input id="category-search" type="search" placeholder="Ex.: 6520">{category_table}
<h2>Reprodução e dados</h2><p>As nove tabelas em CSV e Parquet, o manifesto e a política acompanham este relatório. <a href="plot_observations.csv">Observações dos gráficos</a> · <a href="group_selection.csv">Seleção de grupos</a> · <a href="group_statistics.csv">Estatísticas descritivas</a> · <a href="official_result_audit.csv">Complemento oficial e exclusões</a> · <a href="exploration_manifest.json">Manifesto</a>.</p>
<footer>Estudo acadêmico exploratório. Observações não são pagamentos ou compras únicas. A amostra externa recuperada é dirigida pelo piloto e não representa todas as instituições. Preços homologados e praticados permanecem separados; não se estimou prejuízo nem se comprovou irregularidade.</footer>
</main><script>document.getElementById('category-search').addEventListener('input',function(){{const q=this.value.toLowerCase();document.querySelectorAll('#category-table tbody tr').forEach(row=>row.hidden=!row.textContent.toLowerCase().includes(q));}});</script></body></html>"""
    (directory / "report.html").write_text(document)
    (directory / "report.md").write_text(
        "# Exploração de preços UFC 2023–2025\n\n"
        + "\n\n".join(findings)
        + "\n\n"
        + "\n\n".join(
            f"![{caption}](figures/{name}.png)"
            for name, caption in names.items()
            if (figures / f"{name}.png").exists()
        )
        + "\n\nVeja [o relatório completo](report.html) e as tabelas de membros/estatísticas para descrições, unidades e denominadores.\n"
    )
