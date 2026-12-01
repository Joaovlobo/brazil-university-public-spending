"""Prepara o material do vídeo a partir dos snapshots locais, sem acessar a rede.

Executar na raiz: .venv/bin/python apresentacao/gerar_artefatos.py
"""

import csv
import hashlib
import html
import json
import shutil
from decimal import Decimal, localcontext
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pyarrow.parquet as pq  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

DEST = Path(__file__).resolve().parent
ROOT = DEST.parent
BASE = ROOT / "data/consolidated/7ddaf3a2a0f244e9aad3f8c6e09fc451"
DISP = ROOT / "data/disparities/6cdcca694e2e4aa4adcd453c770fcba9"
BLUE, ORANGE, INK = "#245b87", "#ba4d27", "#193449"
EXTERNAL = [
    ("1530450590007202500021", "Suporte para extintor", "unidade"),
    ("1530450600218202500307", "Mostarda", "embalagem de 200 g"),
]
HISTORY = [("463797", "Milho verde", "kg"), ("407584", "Acrilamida P.A.", "g")]
NAMES = {
    "UNIVERSIDADE FEDERAL DE ITAJUBA": "Unifei",
    "UNIVERSIDADE FEDERAL DO RIO GRANDE DO SUL": "UFRGS",
    "UNIVERSIDADE FEDERAL DE ALAGOAS": "UFAL",
    "FUNDACAO UNIVERSIDADE FEDERAL DO ACRE": "UFAC",
    "FUNDACAO UNIVERSIDADE FEDERAL DE PELOTAS": "UFPel",
}


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def br(value, places=2):
    return (
        f"{Decimal(str(value)):,.{places}f}".replace(",", "_")
        .replace(".", ",")
        .replace("_", ".")
    )


def csv_rows(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def table_csv(path, table):
    csv_rows(path, table.to_pylist())


# Confere os insumos antes de montar os exemplos usados na apresentação.
def verified_sources():
    sources = {}
    for folder, manifest_name, names in [
        (
            BASE,
            "consolidation_manifest.json",
            [
                "analysis_observations.parquet",
                "target_coverage.csv",
                "consolidation_summary.json",
            ],
        ),
        (
            DISP,
            "disparity_manifest.json",
            [
                "target_observations.parquet",
                "reference_observations.parquet",
                "university_disparities.parquet",
                "historical_disparities.parquet",
                "university_disparities.csv",
                "historical_disparities.csv",
                "summary.json",
            ],
        ),
    ]:
        manifest = json.loads((folder / manifest_name).read_text())
        for name in names:
            path = folder / name
            digest = sha(path)
            if digest != manifest["outputs_sha256"][name]:
                raise ValueError(f"Fonte diverge do manifesto: {path}")
            sources[str(path.relative_to(ROOT))] = digest
        sources[str((folder / manifest_name).relative_to(ROOT))] = sha(
            folder / manifest_name
        )
    return sources


def style(ax, maximum, unit):
    ax.set_xlim(0, maximum)
    ax.set_xlabel(f"Preço homologado (R$ por {unit})", fontsize=14, labelpad=12)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: br(x)))
    ax.tick_params(axis="both", labelsize=13, length=0, pad=9)
    ax.grid(axis="x", color="#dee5eb", linewidth=0.8)
    ax.set_axisbelow(True)
    for spine in ax.spines.values():
        spine.set_visible(False)


def save(fig, name, note):
    fig.text(0.03, 0.04, note, fontsize=12, color="#4d6070", va="bottom")
    fig.savefig(DEST / "figuras" / f"{name}.png", dpi=160, facecolor="white")
    fig.savefig(DEST / "figuras" / f"{name}.svg", facecolor="white")
    plt.close(fig)


# Gera as figuras a partir das tabelas preparadas para cada tipo de comparação.
def charts(external, histories, refs, targets):
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "text.color": INK,
            "axes.labelcolor": INK,
            "xtick.color": INK,
            "ytick.color": INK,
        }
    )
    fig, axes = plt.subplots(1, 2, figsize=(16, 8))
    fig.subplots_adjust(left=0.15, right=0.94, top=0.72, bottom=0.23, wspace=0.63)
    fig.suptitle("A UFC e outras universidades", fontsize=27, weight="bold", y=0.96)
    fig.text(
        0.5,
        0.89,
        "Dois exemplos selecionados para conferência • preços de 2025",
        ha="center",
        fontsize=16,
    )
    # Expressa preço e quantidade das referências na unidade de fornecimento usada pela UFC.
    for ax, row, (_, name, unit) in zip(axes, external, EXTERNAL):
        members = [refs[oid] for oid in json.loads(row["reference_ids"])]
        members.sort(key=lambda r: Decimal(r["price_normalized_exact"]))
        factor = Decimal(targets[row["item_id"]]["conversion_factor"])
        prices = [Decimal(row["target_price_original_exact"])] + [
            Decimal(r["price_normalized_exact"]) * factor for r in members
        ]
        quantities = [Decimal(row["target_quantity_original_exact"])] + [
            Decimal(r["quantity_normalized_exact"]) / factor for r in members
        ]
        labels = ["UFC"] + [NAMES[r["institution_name"]] for r in members]
        ax.barh(
            range(len(prices)),
            [float(p) for p in prices],
            color=[ORANGE] + [BLUE] * len(members),
            height=0.48,
        )
        ax.set_yticks(range(len(prices)), labels)
        ax.invert_yaxis()
        for i, (price, quantity) in enumerate(zip(prices, quantities)):
            ax.text(
                float(price) + float(max(prices)) * 0.025,
                i,
                f"R$ {br(price)}\nqtd. {br(quantity, 0)}",
                va="center",
                fontsize=13,
                bbox={"facecolor": "white", "edgecolor": "none", "pad": 1.2},
            )
        median = Decimal(row["reference_median_in_target_unit_exact"])
        ax.axvline(float(median), color=BLUE, ls="--", lw=1.5)
        ax.set_title(
            f"{name} · {unit}\n+{br(row['above_median_pct_exact'])}% sobre a mediana",
            fontsize=17,
            weight="bold",
            pad=30,
            loc="left",
        )
        style(ax, float(max(prices)) * 1.44, unit)
        ax.text(
            0,
            -0.21,
            f"Mediana externa: R$ {br(median)} · "
            f"{row['reference_count']} registros / {row['reference_institutions']} universidades",
            transform=ax.transAxes,
            fontsize=12,
        )
    save(
        fig,
        "02_entre_universidades",
        "Laranja: UFC. Azul: referências externas. Linha: mediana externa, sem ponderação por quantidade.\n"
        "Amostras pequenas; marca, modelo e condições de entrega ainda exigem conferência. Não comprova superfaturamento.",
    )

    fig, axes = plt.subplots(1, 2, figsize=(16, 8))
    fig.subplots_adjust(left=0.10, right=0.94, top=0.70, bottom=0.26, wspace=0.38)
    fig.suptitle(
        "O mesmo produto na UFC em anos diferentes", fontsize=26, weight="bold", y=0.96
    )
    fig.text(
        0.5,
        0.88,
        "Variação nominal das medianas nos anos disponíveis",
        ha="center",
        fontsize=16,
    )
    # Usa a mediana de cada ano expressa na unidade de fornecimento do período mais recente.
    for ax, row, (_, name, unit) in zip(axes, histories, HISTORY):
        prices = [
            Decimal(row[k])
            for k in (
                "older_median_in_newer_unit_exact",
                "newer_median_in_newer_unit_exact",
            )
        ]
        labels = [str(row["older_year"]), str(row["newer_year"])]
        ax.barh([0, 1], [float(p) for p in prices], color=[BLUE, ORANGE], height=0.45)
        ax.set_yticks([0, 1], labels)
        ax.invert_yaxis()
        for i, price in enumerate(prices):
            ax.text(
                float(price) + float(max(prices)) * 0.025,
                i,
                f"R$ {br(price)}",
                va="center",
                fontsize=17,
                weight="bold",
            )
        ax.set_title(
            f"{name} · por {unit}\n+{br(row['change_pct_exact'])}%",
            fontsize=20,
            weight="bold",
            loc="left",
            pad=30,
        )
        style(ax, float(max(prices)) * 1.4, unit)
        quantities = [
            json.loads(row[k])[0] for k in ("older_quantities", "newer_quantities")
        ]
        ax.text(
            0,
            -0.30,
            f"{row['older_count']} observação em {labels[0]} e "
            f"{row['newer_count']} em {labels[1]}\nQuantidades: "
            f"{br(quantities[0], 0)} → {br(quantities[1], 0)} {unit}",
            transform=ax.transAxes,
            fontsize=13,
        )
    save(
        fig,
        "03_entre_anos",
        "Comparação de observações específicas, sem ajuste por inflação, marca, sazonalidade ou frete.\n"
        "Cada painel tem escala própria; o comprimento das barras compara anos dentro do mesmo produto.",
    )


# Monta o HTML local da apresentação com as figuras e a tabela de exemplo.
def presentation(preview):
    headers = ["Produto", "Ano", "Preço (R$)", "Unidade", "Quantidade", "CATMAT"]
    keys = ["produto", "ano", "preco_unitario_brl", "unidade", "quantidade", "catmat"]
    rows = "".join(
        "<tr>"
        + "".join(
            f"<td>{html.escape(br(row[key]) if key == 'preco_unitario_brl' else br(row[key], 0) if key == 'quantidade' else str(row[key]))}</td>"
            for key in keys
        )
        + "</tr>"
        for row in preview
    )
    # O modelo usa uma seção por tela. A navegação por botões ou teclas atualiza a classe ativa.
    page = """<!doctype html>
<html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Preços de compras da UFC • apresentação de andamento</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#eef2f4;color:#193449;font:18px system-ui,sans-serif}
/* Mostra somente a seção ativa durante a apresentação. */
main{max-width:1400px;margin:auto;padding:32px 48px 85px}section{display:none}section.active{display:block}
.eyebrow{font-size:15px;letter-spacing:.10em;text-transform:uppercase;color:#526c7d}h1{font-size:38px;line-height:1.12;margin:16px 0}h2{font-size:27px}
.sub{color:#526c7d;margin:0 0 22px}.stats{display:flex;gap:16px;margin:24px 0}.stat{background:white;border-radius:12px;padding:15px 24px;flex:1}
.stat strong{display:block;font-size:32px;color:#245b87}.stat span{font-size:16px}table{border-collapse:collapse;width:100%;background:white;font-size:19px}
th,td{text-align:left;padding:13px 16px;border-bottom:1px solid #dce5eb}th{background:#dfe9f0;font-size:15px}td:nth-child(3),td:nth-child(5){text-align:right;font-variant-numeric:tabular-nums}
.note{font-size:16px;color:#526c7d;line-height:1.5}a{color:#245b87}.chart{width:100%;max-height:72vh;object-fit:contain;background:white;border-radius:8px}
nav{position:fixed;bottom:0;left:0;right:0;background:#193449;color:white;padding:12px 30px;display:flex;align-items:center;justify-content:space-between;font-size:15px}
button{border:1px solid #66899f;border-radius:7px;padding:9px 17px;background:#284c63;color:white;cursor:pointer;font:inherit}button:focus-visible{outline:3px solid #ffca80}button:disabled{opacity:.4;cursor:default}
.columns{display:grid;grid-template-columns:1fr 1fr;gap:28px;margin-top:30px}.card{background:white;border-radius:12px;padding:24px 30px}.card p{line-height:1.55}.next{padding:20px;background:#dfe9f0;border-radius:12px;margin-top:24px;line-height:1.6}
@media(max-width:850px){main{padding:20px 20px 90px}h1{font-size:30px}.stats,.columns{display:block}.stat{margin-bottom:10px}table{font-size:14px}th,td{padding:9px}.chart{max-height:none}}
/* Na impressão, exibe todas as seções e oculta os botões de navegação. */
@media print{section{display:block!important;break-after:page}nav{display:none}main{padding:0}.chart{max-height:80vh}}
</style><main>
<!-- Cada seção representa uma tela e usa os dados ou figuras exportados para a apresentação. -->
<section class="active" aria-label="Tabela de dados">
<p class="eyebrow">01 / 04 · 0:00–1:00 · Dados obtidos</p>
<h1>Preços de compras da UFC entre 2023 e 2025</h1>
<p class="sub">Recorte inicial: UASG 153045 · Andamento em 23/11/2026 · Fonte: Compras.gov.br</p>
<div class="stats"><div class="stat"><strong>7.210</strong><span>observações no universo UFC</span></div>
<div class="stat"><strong>3.246</strong><span>observações UFC retidas</span></div>
<div class="stat"><strong>274.985</strong><span>referências externas na base</span></div></div>
<h2>Amostra da tabela consolidada</h2>
<table><thead><tr>HEADERS</tr></thead><tbody>ROWS</tbody></table>
<p class="note">Seis observações selecionadas para exibição. Preços homologados por unidade de fornecimento; não são valores pagos.<br>
Retenção: 91,26% das 3.557 observações com preço · 45,02% do universo. Observações não são compras únicas.</p>
<p class="note"><a href="dados/ufc_consolidada.csv" download>Tabela UFC completa · CSV</a> ·
<a href="figuras/01_cobertura.png" target="_blank" rel="noopener">Cobertura e exclusões</a></p>
</section>
<section aria-label="Comparação entre universidades"><p class="eyebrow">02 / 04 · 1:00–1:55 · Disparidades externas</p>
<img class="chart" src="figuras/02_entre_universidades.png" alt="Preços homologados por universidade e quantidades: suporte para extintor e mostarda em 2025.">
<p class="note">Análise ampliada: 1.064 observações UFC comparadas; 481 acima da mediana externa. Mesma descrição, CATMAT, ano, unidade, apresentação e conceito de preço.</p></section>
<section aria-label="Comparação entre anos"><p class="eyebrow">03 / 04 · 1:55–2:30 · Evolução na UFC</p>
<img class="chart" src="figuras/03_entre_anos.png" alt="Milho verde: R$ 1,70 em 2023 e R$ 16,79 em 2025 por kg. Acrilamida: R$ 0,19 em 2024 e R$ 0,85 em 2025 por grama.">
<p class="note">337 comparações entre anos disponíveis na análise; 133 com aumento. Exemplos selecionados, sem representar todos os produtos da UFC.</p></section>
<section aria-label="Dificuldades e próximos passos"><p class="eyebrow">04 / 04 · 2:30–3:00 · Dificuldades e próximos passos</p>
<h1>A comparação depende da qualidade dos registros</h1><div class="columns">
<div class="card"><h2>Dificuldades até aqui</h2><p>Unidades e embalagens diferentes: grama, quilo, caixa e frasco precisam de tratamento.</p>
<p>Descrições e modelos incompletos; o mesmo CATMAT pode reunir produtos distintos.</p>
<p>Preços ausentes e poucas referências em vários grupos. Preço de pesquisa e homologado exigem análises separadas.</p></div>
<div class="card"><h2>Artefatos obtidos</h2><p>Base consolidada, cobertura e motivos de exclusão.</p>
<p>Tabelas comparativas entre universidades e entre anos, com IDs, fontes e tamanho da amostra.</p>
<p>Gráficos exploratórios para selecionar casos de conferência.</p></div></div>
<div class="next"><strong>Próxima etapa:</strong> painel com filtros de ano, produto e instituição; preços junto de quantidades, fontes e tamanho da amostra.<br>
As diferenças observadas orientam investigação; não comprovam superfaturamento.</div></section>
</main><nav><button id="prev" type="button" aria-label="Tela anterior">← Anterior</button>
<span id="position" aria-live="polite">1 / 4 · Use as setas do teclado</span><button id="next" type="button" aria-label="Próxima tela">Próxima →</button></nav>
<script>
const slides=[...document.querySelectorAll('section')];let current=0;
// Limita a navegação à primeira e à última tela e atualiza o indicador de posição.
function show(n){current=Math.max(0,Math.min(slides.length-1,n));slides.forEach((s,i)=>s.classList.toggle('active',i===current));
document.getElementById('position').textContent=`${current+1} / ${slides.length} · Use as setas do teclado`;
document.getElementById('prev').disabled=current===0;document.getElementById('next').disabled=current===slides.length-1;window.scrollTo(0,0)}
document.getElementById('prev').onclick=()=>show(current-1);document.getElementById('next').onclick=()=>show(current+1);
// As teclas de direção, Page Up e Page Down usam a mesma navegação dos botões.
document.addEventListener('keydown',e=>{if(['ArrowRight','PageDown','ArrowLeft','PageUp'].includes(e.key)){e.preventDefault();show(current+(['ArrowRight','PageDown'].includes(e.key)?1:-1))}});show(0);
</script></html>"""
    (DEST / "abrir.html").write_text(
        page.replace("HEADERS", "".join(f"<th>{h}</th>" for h in headers)).replace(
            "ROWS", rows
        ),
        encoding="utf-8",
    )


# Orquestra a exportação dos recortes, das figuras e do registro de origem dos dados.
def main():
    sources = verified_sources()
    for name in ("dados", "figuras"):
        (DEST / name).mkdir(exist_ok=True)
    full = pq.read_table(BASE / "analysis_observations.parquet")
    target = pq.read_table(
        BASE / "analysis_observations.parquet", filters=[("role", "=", "target")]
    )
    assert full.num_rows == 278231 and target.num_rows == 3246
    # Recompactação sem perda de colunas, tipos, valores ou ordem das linhas.
    pq.write_table(
        full, DEST / "dados/base_consolidada_completa.parquet", compression="zstd"
    )
    pq.write_table(target, DEST / "dados/ufc_consolidada.parquet", compression="zstd")
    table_csv(DEST / "dados/ufc_consolidada.csv", target)
    for source, output in [
        (BASE / "target_coverage.csv", "cobertura_ufc.csv"),
        (DISP / "university_disparities.csv", "comparacoes_entre_universidades.csv"),
        (DISP / "historical_disparities.csv", "comparacoes_entre_anos.csv"),
    ]:
        shutil.copyfile(source, DEST / "dados" / output)
        assert sha(source) == sha(DEST / "dados" / output)
    coverage = ROOT / "docs/figures/exploration-20261122/01_coverage.png"
    sources[str(coverage.relative_to(ROOT))] = sha(coverage)
    shutil.copyfile(coverage, DEST / "figuras/01_cobertura.png")
    all_external = pq.read_table(DISP / "university_disparities.parquet").to_pylist()
    all_history = pq.read_table(DISP / "historical_disparities.parquet").to_pylist()
    external = [
        next(r for r in all_external if r["item_id"] == item) for item, _, _ in EXTERNAL
    ]
    histories = [
        next(r for r in all_history if r["catmat"] == cat) for cat, _, _ in HISTORY
    ]
    refs = {
        r["observation_id"]: r
        for r in pq.read_table(DISP / "reference_observations.parquet").to_pylist()
    }
    targets = {r["item_id"]: r for r in target.to_pylist()}
    selected, preview = [], []
    cases = [(targets[item], name) for item, name, _ in EXTERNAL]
    for row, (_, name, _) in zip(histories, HISTORY):
        for key in ("older_items", "newer_items"):
            cases.extend((targets[item], name) for item in json.loads(row[key]))
    for row, name in cases:
        selected.append(row)
        preview.append(
            {
                "produto": name,
                "ano": row["analysis_year"],
                "preco_unitario_brl": str(row["price_original"]),
                "unidade": row["unit_original"].strip(),
                "quantidade": str(row["quantity"]),
                "catmat": row["catmat"],
                "tipo_preco": row["price_type"],
                "item_id": row["item_id"],
                "observation_id": row["observation_id"],
            }
        )
    csv_rows(DEST / "dados/tabela_para_exibir.csv", preview)
    # Campos de proveniência comuns à consolidação e ao complemento oficial.
    for row in external:
        selected.extend(
            {key: refs[oid].get(key) for key in target.column_names}
            for oid in json.loads(row["reference_ids"])
        )
    csv_rows(DEST / "dados/observacoes_dos_exemplos.csv", selected)
    with localcontext() as context:
        context.prec = 50
        for row in external:
            expected = (
                Decimal(row["target_price_original_exact"])
                / Decimal(row["reference_median_in_target_unit_exact"])
                - 1
            ) * 100
            assert abs(expected - Decimal(row["above_median_pct_exact"])) < Decimal(
                "1e-40"
            )
        charts(external, histories, refs, targets)
    presentation(preview)
    assert pq.read_table(DEST / "dados/base_consolidada_completa.parquet").equals(full)
    assert pq.read_table(DEST / "dados/ufc_consolidada.parquet").equals(target)
    for name, count in [
        ("ufc_consolidada.csv", 3246),
        ("cobertura_ufc.csv", 7210),
        ("comparacoes_entre_universidades.csv", 1064),
        ("comparacoes_entre_anos.csv", 337),
        ("tabela_para_exibir.csv", 6),
        ("observacoes_dos_exemplos.csv", 11),
    ]:
        with (DEST / "dados" / name).open(encoding="utf-8-sig", newline="") as stream:
            assert sum(1 for _ in csv.DictReader(stream)) == count, name
    outputs = {
        str(p.relative_to(DEST)): sha(p)
        for p in sorted(DEST.rglob("*"))
        if p.is_file()
        and p.name != "origem_e_verificacao.json"
        and "__pycache__" not in p.parts
    }
    (DEST / "origem_e_verificacao.json").write_text(
        json.dumps(
            {
                "data_dos_snapshots": "2026-11-22",
                "preparado_para": "2026-11-23",
                "fontes_sha256": sources,
                "artefatos_sha256": outputs,
                "linhas": {
                    "base_completa": full.num_rows,
                    "ufc": target.num_rows,
                    "comparacoes_externas": len(all_external),
                    "comparacoes_entre_anos": len(all_history),
                },
                "verificacao": "Fontes conferidas contra manifestos; Parquets iguais em valores, tipos, colunas e ordem; cópias CSV idênticas; contagens e percentuais externos conferidos.",
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print("Apresentação gerada e verificada:", DEST / "abrir.html")
    print("Base completa:", full.num_rows, "linhas; UFC:", target.num_rows)


if __name__ == "__main__":
    main()
