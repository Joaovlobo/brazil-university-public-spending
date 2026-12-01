"""Cobertura documental por observação; triagem não vira revisão realizada."""

import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from public_spending.analysis.mart import export_csv
from public_spending.analysis.tables import write_rows
from public_spending.pipeline.prepare import records


def write_review_coverage(
    source: Path,
    dest: Path,
    pairs: list[dict[str, Any]],
    active: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    by_target: dict[str, list[dict[str, Any]]] = defaultdict(list)
    # Agrupa os pares por observação alvo para relacionar a revisão documental ao universo da
    # análise.
    for pair in pairs:
        by_target[pair["target_observation_id"]].append(pair)
    selected = {
        r["target_observation_id"] for r in records(source / "pilot_selection.parquet")
    }
    selected.update(by_target)
    rows = []
    # Percorre toda a tabela de elegibilidade. Assim, o relatório inclui observações de fora do
    # piloto.
    for target in records(source / "eligibility.parquet"):
        target_pairs = by_target[target["observation_id"]]
        reviews = [active[p["pair_id"]] for p in target_pairs if p["pair_id"] in active]
        decisions = Counter(r["review_decision"] for r in reviews)
        # O estado de cobertura depende da elegibilidade, da seleção no piloto e das decisões
        # ativas.
        status = "outside_pilot"
        if not target["eligible"]:
            status = "ineligible"
        elif decisions["accepted"]:
            status = "accepted"
        elif target["observation_id"] in selected:
            if not target_pairs:
                status = "selected_without_pair"
            elif len(reviews) < len(target_pairs):
                status = "pending_documentary_review"
            elif decisions["needs_review"]:
                status = "needs_review"
            else:
                status = "rejected"
        rows.append(
            {
                "target_observation_id": target["observation_id"],
                "item_id": target["item_id"],
                "catmat": target["catmat"],
                "analysis_year": target["price_date"][:4]
                if target["price_date"]
                else "unknown",
                "price_type": target["price_type"],
                "eligible": target["eligible"],
                "comparability_status": status,
                "eligibility_reasons": target["reasons"],
                "pair_ids": [p["pair_id"] for p in target_pairs],
                "review_ids": [r["review_id"] for r in reviews],
                "review_decisions": dict(decisions),
            }
        )
    write_rows(
        dest / "comparability_coverage.parquet",
        rows,
        (
            "target_observation_id",
            "item_id",
            "catmat",
            "analysis_year",
            "price_type",
            "eligible",
            "comparability_status",
            "eligibility_reasons",
            "pair_ids",
            "review_ids",
            "review_decisions",
        ),
    )
    export_csv(dest / "comparability_coverage.parquet")
    # Resume os denominadores por observação e por par para permitir conferir o tamanho da
    # revisão.
    summary = {
        "target_observations": len(rows),
        "status_counts": dict(Counter(r["comparability_status"] for r in rows)),
        "by_year_and_status": dict(
            Counter(r["analysis_year"] + ":" + r["comparability_status"] for r in rows)
        ),
        "active_review_decisions": dict(
            Counter(r["review_decision"] for r in active.values())
        ),
        "review_methods": dict(Counter(r["review_method"] for r in active.values())),
        "false_acceptance_rate": None,
        "false_rejection_rate": None,
        "quality_policy": "pending",
        "independent_evaluation": "pending",
        "statistical_analysis_ready": False,
        "limitation": "Cobertura não mede acurácia. Taxas exigem revisão independente e política de qualidade; amostra dirigida não estima erro populacional.",
    }
    (dest / "matching_quality.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False)
    )
    return summary
