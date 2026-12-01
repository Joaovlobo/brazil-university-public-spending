"""Exploração reproduzível: cobertura, seleção por disponibilidade e gráficos."""

import json
import re
import shutil
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import pyarrow.parquet as pq

from public_spending.analysis.consolidation import (
    FIELDS,
    classify,
    event_key,
    signature,
    verify_consolidation,
)
from public_spending.analysis.enrichment import check_reference
from public_spending.analysis.mart import (
    GROUP_KEYS,
    export_csv,
    observation_record,
    percentile,
    rounded,
)
from public_spending.analysis.rules import search_text
from public_spending.analysis.run import source_inventory
from public_spending.analysis.snapshots import verified_artifact
from public_spending.analysis.tables import digest, identifier, write_rows
from public_spending.clients.compras import BASE, ROUTES
from public_spending.pipeline.prepare import records
from public_spending.storage import now

VERSION = "exploration-v1"
POLICY = {
    "version": VERSION,
    "selection": "Classes ordenadas por alvos com descrição utilizável, compras e observações; um grupo por classe, com prioridade à cobertura universitária e compras distintas, nunca pela diferença de preço",
    "matching": "Mesmo CATMAT/ano/dimensão/unidade/apresentação/conteúdo/conceito/moeda e descrição normalizada idêntica; condições contratuais não certificadas",
    "description": "Maiúsculas, acentos e espaços normalizados; separadores textuais normalizados, sem remover pontuação entre dígitos, números ou qualificadores",
    "official_results": "Nova observação homologada a partir de resultado, item e cadastro oficiais; não renomeia preço da pesquisa nem usa total/quantidade",
    "institutions": "Nome do órgão preservado da pesquisa quando o código é confirmado pelo cadastro oficial; nome da UASG preservado separadamente; indicadores hospitalares do órgão ou da UASG têm precedência",
    "statistics": "Descritivas por observação e escopo; quartis interpolados linearmente em Decimal, sem referência validada ou sinal de anomalia",
    "prices": "Nominais em BRL, conceitos separados; todos os valores retidos, sem poda por preço; floats somente na renderização",
    "limitations": "Amostra dirigida e pequena, aquisições podem se concentrar em instituições/fornecedores; equivalência documental e conformidade de entrega não demonstradas",
}
SCOPE_LABELS = {
    "target_institution": "UFC",
    "other_university_candidate": "Outras universidades (candidatas)",
    "other_federal_institution": "Demais órgãos federais",
    "hospital_or_ebserh": "Hospitais / EBSERH",
}
PLOT_FIELDS = (
    *FIELDS,
    "exploratory_group_id",
    "description_key",
    "observation_origin",
    "parent_reference_observation_id",
    "source_raw_root",
    "official_uasg_name",
)
AUDIT_FIELDS = ("reference_observation_id", "observation_id", "status", "reasons")
SELECTION_FIELDS = (
    "exploratory_group_id",
    "candidate_group_id",
    "catmat",
    "catalog_class",
    "analysis_year",
    "price_type",
    "description_original",
    "description_key",
    "unit_original",
    "base_unit",
    "packaging",
    "packaging_content_key",
    "target_count",
    "reference_count",
    "university_count",
    "university_institutions",
    "distinct_purchases",
    "selected",
    "selection_reason",
)
STAT_FIELDS = (
    "exploratory_group_id",
    "scope",
    "observation_count",
    "distinct_items",
    "distinct_purchases",
    "distinct_institutions",
    "distinct_suppliers",
    "missing_supplier_count",
    "price_min",
    "price_q1",
    "price_median",
    "price_q3",
    "price_max",
    "quantity_min_exact",
    "quantity_max_exact",
    "benchmark_validated",
)


# Normaliza o texto usado na chave, preservando detalhes da descrição relevantes para distinguir
# produtos.
def description_key(text: str | None) -> str:
    normalized = search_text(text)
    # Preserve 1,5 / 15, ranges and every qualifier. No semantic synonym inference.
    normalized = re.sub(r"(?<!\d)[,;:]|[,;:](?!\d)", " ", normalized)
    return " ".join(normalized.split())


def usable_description(text: str | None) -> bool:
    value = description_key(text)
    return bool(value and not re.match(r"^(OBJETO\b|AQUISICAO\b|CONTRATACAO\b)", value))


# Define o grupo de comparação a partir do produto, do ano, do tipo de preço e da apresentação.
def product_key(row: dict) -> tuple:
    # Recompute from actual fields, rather than trusting a stale candidate hash.
    return (
        *tuple(row.get(k) for k in GROUP_KEYS),
        description_key(row["description_original"]),
    )


# Cria uma observação de resultado oficial com os próprios valor, unidade e origem, vinculada à
# referência que motivou a busca.
def official_observation(
    check: dict, parameters: dict, cache: Path, parent_record: dict | None = None
) -> tuple[dict | None, list[str]]:
    """Um resultado próprio, com identidade e unidade oficiais, nunca um alias da pesquisa."""
    item, result, institution = (
        json.loads(check[k])
        for k in ("official_item", "official_result", "official_institution")
    )
    if check["status"] != "official_result_recovered":
        return None, ["official_check_not_recovered"]
    parent = {
        "observation_id": check["reference_observation_id"],
        **{
            k: check[k]
            for k in ("purchase_id", "item_id", "supplier_id", "analysis_year")
        },
        "catmat": str(item.get("codItemCatalogo") or ""),
        "uasg": str(institution.get("codigoUasg") or ""),
        "institution_code": str(institution.get("codigoOrgao") or ""),
        "price_original": check["reference_price"],
        "quantity": check["reference_quantity"],
        "price_date": result.get("dataResultadoPncp") or "",
        "unit_original": item.get("unidadeMedida"),
    }
    if parent_record is not None:
        for key in ("purchase_id", "item_id", "supplier_id"):
            if check[key] != parent_record[key]:
                return None, ["parent_identity_conflict"]
        parent = {**parent, **parent_record}
    # Recheck raw identities/statuses, not just the cached label or numerical equality.
    rechecked = check_reference(
        parent, [item], [result], [institution], parameters["start"], parameters["end"]
    )
    if rechecked["status"] != "official_result_recovered":
        return None, rechecked["issues"]
    if item.get("materialOuServico") != "M":
        return None, ["not_material"]
    if not result.get("_raw_path") or not item.get("_raw_path"):
        return None, ["official_provenance_missing"]
    raw = {
        "purchase_id": check["purchase_id"],
        "item_id": check["item_id"],
        "supplier_id": check["supplier_id"],
        "catmat": str(item["codItemCatalogo"]),
        "catalog_class": str(item["codigoClasse"])
        if item.get("codigoClasse")
        else None,
        "catalog_group": str(item["codigoGrupo"]) if item.get("codigoGrupo") else None,
        "pdm": str(item["codigoPdm"]) if item.get("codigoPdm") else None,
        "material_or_service": "M",
        "description_original": item.get("descricaodetalhada"),
        "unit_original": item["unidadeMedida"],
        "quantity": Decimal(str(result["quantidadeHomologada"])),
        "reference_unit_price": Decimal(str(result["valorUnitarioHomologado"])),
        "price_type": "homologado",
        "currency": "BRL",
        "purchase_date": result["dataResultadoPncp"],
        "uasg": parent["uasg"],
        "institution_code": parent["institution_code"],
        "institution_name": parent_record.get("institution_name")
        if parent_record and parent_record.get("institution_name")
        else institution.get("nomeUasg"),
        "original_fields": json.dumps({**result, "esfera": "F"}),
        "raw_path": result["_raw_path"],
        "item_raw_path": item["_raw_path"],
        "source_url": BASE + ROUTES["results"],
        "source_key": json.dumps(
            [check["item_id"], check["supplier_id"], result.get("sequencialResultado")]
        ),
        "observation_id": identifier(
            "official_homologated",
            check["purchase_id"],
            check["item_id"],
            check["supplier_id"],
            result.get("sequencialResultado"),
        ),
    }
    row = observation_record(
        raw,
        "reference",
        parameters["start"],
        parameters["end"],
        parameters["uasg"],
        parameters["cadastro_orgao"],
    )
    row["reasons"] = json.dumps(row["reasons"])
    row = classify(row, parameters, {}, set())
    if not row["eligible"]:
        return None, row["reasons"]
    unit_name = search_text(institution.get("nomeUasg"))
    if any(
        word in unit_name
        for word in ("HOSPITAL", "HOSPITALAR", "EBSERH", "MATERNIDADE")
    ):
        row.update(
            scope="hospital_or_ebserh",
            institution_criterion="official_uasg_hospital_name_indicator",
        )
    row.update(
        observation_origin="official_homologated_result",
        parent_reference_observation_id=check["reference_observation_id"],
        source_raw_root=str(cache),
        official_uasg_name=institution.get("nomeUasg"),
    )
    return row, []


# Classifica cada linha para contabilizar inclusão, exclusão e disponibilidade de preço.
def coverage_state(row: dict) -> str:
    reasons = json.loads(row["reasons"])
    if not row["eligible"]:
        if "missing_or_nonpositive_price" in reasons:
            return "Sem preço"
        if "outside_analysis_period" in reasons:
            return "Fora do período"
        return "Outras exclusões"
    return (
        "Exploração comparativa" if row["comparison_eligible"] else "Apenas descritivo"
    )


# Resume a cobertura por grupos de interesse mantendo os denominadores da base.
def aggregate_coverage(
    targets: list[dict], excluded: list[dict], coverage: list[dict]
) -> tuple[list[dict], list[dict], list[dict]]:
    by_year: Counter[tuple] = Counter()
    by_class: dict[str, dict] = {}
    by_id = {t["observation_id"]: t for t in targets + excluded}
    availability: Counter[tuple] = Counter()
    for row in coverage:
        oid = row["target_observation_id"]
        target = by_id[oid]
        by_year[(row["analysis_year"] or "Sem data", coverage_state(row))] += 1
        code = target["catalog_class"] or "Sem classe"
        if code not in by_class:
            by_class[code] = {
                "catalog_class": code,
                "observation_count": 0,
                "included_count": 0,
                "comparison_count": 0,
                "described_count": 0,
                "matched_university_count": 0,
                "items": set(),
                "purchases": set(),
            }
        category = by_class[code]
        category["observation_count"] += 1
        category["included_count"] += bool(row["eligible"])
        category["comparison_count"] += bool(row["comparison_eligible"])
        category["described_count"] += row[
            "comparison_eligible"
        ] and usable_description(target["description_original"])
        category["matched_university_count"] += (
            row["same_price_type_university_candidates"] > 0
        )
        category["items"].add(target["item_id"])
        category["purchases"].add(target["purchase_id"])
        if row["eligible"]:
            state = (
                "Restrição documental"
                if not row["comparison_eligible"]
                else (
                    "Mesmo conceito"
                    if row["same_price_type_university_candidates"]
                    else "Somente outro conceito"
                    if row["other_price_type_university_candidates"]
                    else "Sem candidato universitário"
                )
            )
            availability[(row["analysis_year"], row["price_type"], state)] += 1
    return (
        [
            {"analysis_year": year, "status": status, "observation_count": count}
            for (year, status), count in sorted(by_year.items())
        ],
        [
            {
                **{k: v for k, v in row.items() if k not in {"items", "purchases"}},
                "distinct_items": len(row["items"]),
                "distinct_purchases": len(row["purchases"]),
            }
            for row in sorted(
                by_class.values(),
                key=lambda r: (-r["included_count"], r["catalog_class"]),
            )
        ],
        [
            {
                "analysis_year": year,
                "price_type": kind,
                "status": status,
                "observation_count": count,
            }
            for (year, kind, status), count in sorted(availability.items())
        ],
    )


# Calcula estatísticas descritivas das observações de um grupo com os preços em precisão
# decimal.
def group_statistics(gid: str, rows: list[dict]) -> list[dict]:
    by_scope: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        by_scope[row["scope"]].append(row)
    result = []
    for scope, members in sorted(by_scope.items()):
        prices = sorted(Decimal(r["price_normalized_exact"]) for r in members)
        quantities = sorted(Decimal(r["quantity_normalized_exact"]) for r in members)
        result.append(
            {
                "exploratory_group_id": gid,
                "scope": scope,
                "observation_count": len(members),
                **{
                    "distinct_" + noun: len({r[field] for r in members if r[field]})
                    for noun, field in (
                        ("items", "item_id"),
                        ("purchases", "purchase_id"),
                        ("institutions", "institution_code"),
                        ("suppliers", "supplier_id"),
                    )
                },
                "missing_supplier_count": sum(not r["supplier_id"] for r in members),
                "price_min": rounded(prices[0]),
                "price_max": rounded(prices[-1]),
                "price_q1": percentile(prices, Decimal("0.25")),
                "price_median": percentile(prices, Decimal("0.5")),
                "price_q3": percentile(prices, Decimal("0.75")),
                "quantity_min_exact": str(quantities[0]),
                "quantity_max_exact": str(quantities[-1]),
                "benchmark_validated": False,
            }
        )
    return result


# Seleciona os grupos pela disponibilidade de dados para evitar que os preços direcionem a
# escolha da amostra.
def select_groups(groups: dict, categories: list[dict], limit: int) -> list[dict]:
    """Cobertura e compras escolhem o exemplo; valores de preço não participam."""
    selected_classes = [
        r["catalog_class"]
        for r in sorted(
            categories,
            key=lambda r: (
                -r["described_count"],
                -r["distinct_purchases"],
                -r["included_count"],
                r["catalog_class"],
            ),
        )
        if r["described_count"]
    ][:limit]
    candidates = []
    for key, members in groups.items():
        targets = [r for r in members if r["role"] == "target"]
        refs = [r for r in members if r["role"] == "reference"]
        universities = [r for r in refs if r["scope"] == "other_university_candidate"]
        t = sorted(targets, key=lambda r: r["observation_id"])[0]
        candidates.append(
            {
                **{k: t.get(k) for k in SELECTION_FIELDS},
                "exploratory_group_id": identifier(*key),
                "description_key": key[-1],
                "target_count": len(targets),
                "reference_count": len(refs),
                "university_count": len(universities),
                "university_institutions": len(
                    {r["institution_code"] for r in universities}
                ),
                "distinct_purchases": len({r["purchase_id"] for r in targets}),
                "selected": False,
                "selection_reason": "class_outside_selection",
            }
        )
    for code in selected_classes:
        available = [
            r for r in candidates if (r["catalog_class"] or "Sem classe") == code
        ]
        if not available:
            continue
        ordered = sorted(
            available,
            key=lambda r: (
                -bool(r["university_count"]),
                -r["distinct_purchases"],
                -r["university_institutions"],
                -r["reference_count"],
                -r["target_count"],
                r["exploratory_group_id"],
            ),
        )
        for row in ordered:
            row["selection_reason"] = "other_group_in_selected_class"
        ordered[0].update(
            selected=True, selection_reason="coverage_and_distinct_purchases"
        )
    return sorted(
        candidates,
        key=lambda r: (
            not r["selected"],
            r["catalog_class"] or "",
            r["exploratory_group_id"],
        ),
    )


# Monta o universo exploratório e prepara as tabelas que alimentam o relatório e as figuras.
def build_exploration(
    consolidated: Path,
    enrichment: Path | None,
    dest: Path,
    manifest: dict,
    category_limit: int,
) -> dict:
    parameters = manifest["parameters"]
    data = consolidated / "analysis_observations.parquet"
    targets = pq.read_table(data, filters=[("role", "=", "target")]).to_pylist()
    excluded = pq.read_table(
        consolidated / "excluded_observations.parquet",
        filters=[("role", "=", "target")],
    ).to_pylist()
    coverage = list(records(consolidated / "target_coverage.parquet"))
    years, categories, availability = aggregate_coverage(targets, excluded, coverage)
    base = json.loads(
        (Path(manifest["analysis_directory"]) / "analysis_manifest.json").read_text()
    )
    groups: dict[tuple, list[dict]] = defaultdict(list)
    for row in targets:
        if row["comparison_eligible"] and usable_description(
            row["description_original"]
        ):
            row = {
                **row,
                "observation_origin": "consolidated_target",
                "source_raw_root": base["source_directory"],
            }
            groups[product_key(row)].append(row)
    checks = (
        list(records(enrichment / "price_semantics_checks.parquet"))
        if enrichment
        else []
    )
    check_ids = {r["reference_observation_id"] for r in checks}
    parents = {}
    blocked_parents = set()
    match_exclusions: Counter[str] = Counter()
    for table in ("analysis_observations", "excluded_observations"):
        for row in records(consolidated / f"{table}.parquet"):
            if row["role"] != "reference":
                continue
            if row["observation_id"] in check_ids:
                parents[row["observation_id"]] = row
                if any(
                    s != "not_reviewed" for s in json.loads(row["documentary_status"])
                ):
                    blocked_parents.add(row["observation_id"])
            if table != "analysis_observations" or not row["comparison_eligible"]:
                continue
            if not usable_description(row["description_original"]):
                match_exclusions["reference_description_unusable"] += 1
                continue
            if product_key(row) in groups:
                groups[product_key(row)].append(
                    {
                        **row,
                        "observation_origin": "consolidated_price_research",
                        "source_raw_root": base["source_directory"],
                    }
                )
            else:
                match_exclusions["no_described_target_with_same_key"] += 1
    official, audit = [], []
    cache = (
        Path(
            json.loads((enrichment / "enrichment_manifest.json").read_text())[
                "cache_directory"
            ]
        )
        if enrichment
        else Path(".")
    )
    for check in checks:
        oid = check["reference_observation_id"]
        if oid in blocked_parents:
            row, reasons = None, ["known_documentary_concern"]
        elif oid not in parents:
            row, reasons = None, ["parent_reference_missing"]
        else:
            row, reasons = official_observation(check, parameters, cache, parents[oid])
        audit.append(
            {
                "reference_observation_id": oid,
                "observation_id": row["observation_id"] if row else None,
                "status": "included" if row else "excluded",
                "reasons": reasons,
            }
        )
        if row:
            official.append(row)
    # Conflicting variants never get counted as independent observations.
    variants: dict[tuple, set[str]] = defaultdict(set)
    for row in official:
        variants[event_key(row)].add(signature(row))
    conflicts = {key for key, values in variants.items() if len(values) > 1}
    unique = {}
    for row in official:
        if event_key(row) not in conflicts:
            unique[row["observation_id"]] = row
        else:
            for entry in audit:
                if entry["observation_id"] == row["observation_id"]:
                    entry.update(
                        status="excluded", reasons=["conflicting_official_result"]
                    )
    official = sorted(unique.values(), key=lambda r: r["observation_id"])
    for row in official:
        key = product_key(row)
        row.update(exploratory_group_id=identifier(*key), description_key=key[-1])
        if usable_description(row["description_original"]) and key in groups:
            groups[key].append(row)
    selection = select_groups(groups, categories, category_limit)
    selected_ids = {r["exploratory_group_id"] for r in selection if r["selected"]}
    selected: list[dict] = []
    statistics: list[dict] = []
    institutions: list[dict] = []
    matched_targets: set[str] = set()
    matched_university_targets: set[str] = set()
    for key, members in groups.items():
        refs = [r for r in members if r["role"] == "reference"]
        if refs:
            matched_targets.update(
                r["observation_id"] for r in members if r["role"] == "target"
            )
        if any(r["scope"] == "other_university_candidate" for r in refs):
            matched_university_targets.update(
                r["observation_id"] for r in members if r["role"] == "target"
            )
        gid = identifier(*key)
        if gid not in selected_ids:
            continue
        selected.extend(
            {**r, "exploratory_group_id": gid, "description_key": key[-1]}
            for r in members
        )
        statistics.extend(group_statistics(gid, members))
    by_institution: dict[tuple, list[dict]] = defaultdict(list)
    for row in selected:
        if row["role"] == "reference":
            by_institution[
                (row["institution_code"], row["institution_name"], row["scope"])
            ].append(row)
    for key, members in sorted(by_institution.items()):
        institutions.append(
            {
                "institution_code": key[0],
                "institution_name": key[1],
                "scope": key[2],
                "observation_count": len(members),
                "distinct_purchases": len({r["purchase_id"] for r in members}),
                "distinct_items": len({r["item_id"] for r in members}),
            }
        )
    tables = {
        "coverage_by_year": (years, ("analysis_year", "status", "observation_count")),
        "category_coverage": (
            categories,
            (
                "catalog_class",
                "observation_count",
                "included_count",
                "comparison_count",
                "described_count",
                "matched_university_count",
                "distinct_items",
                "distinct_purchases",
            ),
        ),
        "comparator_availability": (
            availability,
            ("analysis_year", "price_type", "status", "observation_count"),
        ),
        "group_selection": (selection, SELECTION_FIELDS),
        "plot_observations": (selected, PLOT_FIELDS),
        "group_statistics": (statistics, STAT_FIELDS),
        "institution_composition": (
            institutions,
            (
                "institution_code",
                "institution_name",
                "scope",
                "observation_count",
                "distinct_purchases",
                "distinct_items",
            ),
        ),
        "official_observations": (official, PLOT_FIELDS),
        "official_result_audit": (audit, AUDIT_FIELDS),
    }
    for name, (rows, fields) in tables.items():
        write_rows(dest / f"{name}.parquet", rows, fields)
        export_csv(dest / f"{name}.parquet")
    described_ids = {
        r["observation_id"]
        for members in groups.values()
        for r in members
        if r["role"] == "target"
    }
    same_type_ids = {
        r["target_observation_id"]
        for r in coverage
        if r["same_price_type_university_candidates"]
    }
    return {
        "target_universe": len(coverage),
        "target_included": len(targets),
        "target_described_and_comparison_eligible": len(described_ids),
        "structured_same_type_university_targets": len(same_type_ids),
        "structured_same_type_university_targets_with_description": len(
            same_type_ids & described_ids
        ),
        "targets_with_described_matching_references": len(matched_targets),
        "targets_with_described_matching_universities": len(matched_university_targets),
        "official_checks": len(checks),
        "official_observations": len(official),
        "official_exclusion_reasons": dict(
            Counter(reason for r in audit for reason in r["reasons"])
        ),
        "reference_matching_exclusions": dict(match_exclusions),
        "candidate_described_groups": len(selection),
        "selected_groups": len(selected_ids),
        "selected_observations": len(selected),
        "selected_targets": sum(r["role"] == "target" for r in selected),
        "selected_references": sum(r["role"] == "reference" for r in selected),
        "selected_categories": [r["catalog_class"] for r in selection if r["selected"]],
        "policy_version": VERSION,
        "validated_benchmarks": 0,
    }


# Verifica os insumos locais e registra as saídas da exploração em uma nova execução.
def explore(
    consolidated: Path,
    output: Path,
    *,
    enrichment: Path | None = None,
    category_limit: int = 6,
) -> dict:
    if category_limit < 1 or category_limit > 12:
        raise ValueError("Selecione de uma a doze categorias")
    consolidated, output = consolidated.resolve(), output.resolve()
    verify_consolidation(consolidated)
    parent_path = consolidated / "consolidation_manifest.json"
    parent = json.loads(parent_path.read_text())
    inputs = {
        str(parent_path): digest(parent_path),
        **{str(consolidated / k): v for k, v in parent["outputs_sha256"].items()},
    }
    sources = [
        consolidated,
        Path(parent["analysis_directory"]),
        Path(parent["stage2_directory"]),
    ]
    base_path = Path(parent["analysis_directory"]) / "analysis_manifest.json"
    base = json.loads(base_path.read_text())
    sources.append(Path(base["source_directory"]))
    inputs[str(base_path)] = digest(base_path)
    if enrichment is not None:
        enrichment = enrichment.resolve()
        enriched = verified_artifact(enrichment, "enrichment_manifest.json")
        if enriched["analysis_run_id"] != parent["analysis_run_id"] or enriched[
            "analysis_manifest_sha256"
        ] != digest(base_path):
            raise ValueError("Enriquecimento pertence a outra análise")
        sources.extend([enrichment, Path(enriched["cache_directory"])])
        inputs[str(enrichment / "enrichment_manifest.json")] = digest(
            enrichment / "enrichment_manifest.json"
        )
        inputs.update(
            {str(enrichment / k): v for k, v in enriched["outputs_sha256"].items()}
        )
        inputs.update(
            {
                str(Path(enriched["cache_directory"]) / k): v
                for k, v in enriched["documents_sha256"].items()
            }
        )
    if any(output == p or p in output.parents for p in sources):
        raise ValueError("A exploração deve ficar fora dos dados de entrada")
    run_id = uuid4().hex
    dest = output / run_id
    dest.mkdir(parents=True, exist_ok=False)
    code = source_inventory()
    manifest = {
        "exploration_run_id": run_id,
        "state": "running",
        "started_at": now(),
        "consolidation_run_id": parent["consolidation_run_id"],
        "consolidation_directory": str(consolidated),
        "inputs_sha256": inputs,
        "code": code,
        "parameters": {
            "category_limit": category_limit,
            "enrichment_directory": str(enrichment) if enrichment else None,
        },
    }
    path = dest / "exploration_manifest.json"
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    try:
        summary = build_exploration(
            consolidated, enrichment, dest, parent, category_limit
        )
        (dest / "exploration_summary.json").write_text(
            json.dumps(summary, ensure_ascii=False, indent=2) + "\n"
        )
        (dest / "policy.json").write_text(
            json.dumps(POLICY, ensure_ascii=False, indent=2) + "\n"
        )
        from public_spending.analysis.exploration_report import render

        render(dest, summary)
        root = Path(__file__).resolve().parents[3]
        for name in code["files_sha256"]:
            target = dest / "code" / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(root / name, target)
        if any(digest(Path(p)) != checksum for p, checksum in inputs.items()):
            raise ValueError("Entrada alterada durante a exploração")
        if source_inventory()["code_sha256"] != code["code_sha256"]:
            raise ValueError("Código alterado durante a exploração")
        manifest.update(
            state="complete",
            inputs_unchanged=True,
            summary=summary,
            outputs_sha256={
                str(p.relative_to(dest)): digest(p)
                for p in sorted(dest.rglob("*"))
                if p.is_file() and p != path
            },
        )
    except Exception as exc:
        manifest.update(state="failed", error=str(exc))
        raise
    finally:
        manifest["finished_at"] = now()
        path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    return {"directory": str(dest), "exploration_run_id": run_id, **summary}


# Confronta o manifesto com os arquivos e as contagens materializadas.
def verify_exploration(directory: Path) -> dict:
    manifest = verified_artifact(directory, "exploration_manifest.json")
    if manifest["state"] != "complete" or not manifest["inputs_unchanged"]:
        raise ValueError("Exploração incompleta")
    for path, checksum in manifest["inputs_sha256"].items():
        if digest(Path(path)) != checksum:
            raise ValueError(f"Entrada da exploração alterada: {path}")
    summary = json.loads((directory / "exploration_summary.json").read_text())
    rows = list(records(directory / "plot_observations.parquet"))
    selection = {
        r["exploratory_group_id"]: r
        for r in records(directory / "group_selection.parquet")
        if r["selected"]
    }
    grouped: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        if not row["comparison_eligible"] or not usable_description(
            row["description_original"]
        ):
            raise ValueError("Observação indevida no gráfico")
        if row["role"] == "reference" and row["scope"] in {
            "target_institution",
            "unknown",
        }:
            raise ValueError("Autocontaminação dos comparadores")
        if identifier(*product_key(row)) != row["exploratory_group_id"]:
            raise ValueError("Produto, unidade ou conceito misturado no grupo")
        grouped[row["exploratory_group_id"]].append(row)
    if set(grouped) != set(selection) or len(rows) != summary["selected_observations"]:
        raise ValueError("Seleção diverge dos gráficos")
    expected = [
        r for gid, members in grouped.items() for r in group_statistics(gid, members)
    ]
    actual = list(records(directory / "group_statistics.parquet"))
    if sorted(
        expected, key=lambda r: (r["exploratory_group_id"], r["scope"])
    ) != sorted(actual, key=lambda r: (r["exploratory_group_id"], r["scope"])):
        raise ValueError("Estatísticas divergem dos membros dos grupos")
    coverage_count = sum(
        r["observation_count"] for r in records(directory / "coverage_by_year.parquet")
    )
    if summary != manifest["summary"] or coverage_count != summary["target_universe"]:
        raise ValueError("Denominadores da exploração inconsistentes")
    return {
        "status": "verified",
        "exploration_run_id": manifest["exploration_run_id"],
        "inputs_verified": len(manifest["inputs_sha256"]),
        "outputs_verified": len(manifest["outputs_sha256"]),
        "target_universe": coverage_count,
        "selected_groups": len(selection),
        "plot_observations": len(rows),
    }
