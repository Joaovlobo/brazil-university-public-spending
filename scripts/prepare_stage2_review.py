"""Prepara pacotes documentais sem decisões/regras automáticas para revisão cega."""

import json
from pathlib import Path
from uuid import uuid4

from public_spending.analysis.snapshots import verified_analysis
from public_spending.analysis.tables import digest, identifier
from public_spending.pipeline.prepare import records
from public_spending.storage import now

ROOT = Path(__file__).resolve().parents[1]
# Os caminhos identificam as versões da análise e dos enriquecimentos que alimentam a revisão.
ANALYSIS = ROOT / "data/analysis/9ebe8c97ed2a43029f05a6296c313b13"
ENRICHMENT = ROOT / "data/enrichment/0a1c9550d1b7451a968f95d21f628e38"
DOCUMENTS = ROOT / "data/documents/22181a9883134615828d6c680355315d"
LEGACY = ROOT / "data/legacy/f7199de8e48b4c89807dd09c17a2b989"
FIELDS = (
    "observation_id",
    "role",
    "purchase_id",
    "item_id",
    "catmat",
    "catalog_class",
    "description_original",
    "brand_original",
    "supplier_id",
    "institution_code",
    "institution_name",
    "uasg",
    "price_date",
    "analysis_year",
    "price_type",
    "currency",
    "price_original",
    "quantity",
    "unit_original",
    "price_raw_path",
    "item_raw_path",
    "source_url",
)


def prepare() -> dict:
    base = verified_analysis(ANALYSIS)
    policy = ROOT / "docs/stage2_quality_policy.json"
    selection = {
        r["target_observation_id"]: r
        for r in records(ANALYSIS / "pilot_selection.parquet")
    }
    original_pairs = list(records(ANALYSIS / "comparison_pairs.parquet"))
    # Seleciona apenas a identidade do par, a versão da regra e a partição, mantendo decisões e
    # razões fora do pacote.
    pair_fields = (
        "pair_id",
        "target_observation_id",
        "reference_observation_id",
        "rule_version",
    )
    pairs = [
        {
            **{k: p[k] for k in pair_fields},
            "partition": selection[p["target_observation_id"]]["evaluation_partition"],
        }
        for p in original_pairs
    ]
    ids = {
        p[k]
        for p in pairs
        for k in ("target_observation_id", "reference_observation_id")
    }
    observations = {
        r["observation_id"]: {k: r.get(k) for k in FIELDS}
        for r in records(ANALYSIS / "price_observations.parquet")
        if r["observation_id"] in ids
    }
    # Preserva também os alvos selecionados que ficaram sem par.
    for oid in selection:
        if oid not in observations:
            row = next(
                r
                for r in records(ANALYSIS / "price_observations.parquet")
                if r["observation_id"] == oid
            )
            observations[oid] = {k: row.get(k) for k in FIELDS}
    # Anexa os registros oficiais modernos e legados aos itens já representados no pacote.
    for r in records(ENRICHMENT / "price_semantics_checks.parquet"):
        if r["reference_observation_id"] in observations:
            observations[r["reference_observation_id"]]["modern_source_records"] = {
                k: json.loads(r[k])
                for k in ("official_item", "official_result", "official_institution")
            }
    for r in records(LEGACY / "legacy_checks.parquet"):
        if r["observation_id"] in observations:
            observations[r["observation_id"]]["legacy_source_records"] = {
                k: json.loads(r[k])
                for k in ("legacy_item", "legacy_award", "purchase_identity_evidence")
            }
    # Reconstitui o vínculo com o JSON bruto a partir dos identificadores das observações ou dos
    # itens.
    source = Path(base["source_directory"])
    processed = source / "processed" / base["extraction_run_id"]
    by_item = {}
    for resource in ("direct_items", "legacy_items", "items", "results", "references"):
        for r in records(processed / (resource + ".parquet")):
            if resource == "references":
                oid = identifier(
                    "reference",
                    r["purchase_id"],
                    r["item_id"],
                    r["supplier_id"],
                    r["price_type"],
                )
                if oid in observations:
                    observations[oid]["research_source_record"] = {
                        "record": json.loads(r["original_fields"]),
                        "path": str(source / r["raw_path"]),
                        "source_url": r["source_url"],
                    }
                continue
            by_item.setdefault(r["item_id"], []).append(
                {
                    "resource": resource,
                    "record": json.loads(r["original_fields"]),
                    "path": str(source / r["raw_path"]),
                    "source_url": r["source_url"],
                }
            )
    for obs in observations.values():
        if obs["role"] == "target":
            obs["target_source_records"] = by_item.get(obs["item_id"], [])
    # Associa o controle PNCP e relaciona os anexos que o revisor pode consultar.
    for r in records(DOCUMENTS / "document_acquisition_queue.parquet"):
        if r["observation_id"] in observations:
            observations[r["observation_id"]]["pncp_control"] = r["pncp_control"]
    inventory = [
        {
            k: r[k]
            for k in (
                "pncp_control",
                "document_sequence",
                "title",
                "document_type",
                "source_url",
                "path",
                "sha256",
            )
        }
        for r in records(DOCUMENTS / "document_inventory.parquet")
    ]
    dest = ROOT / "data/stage2-review" / uuid4().hex
    dest.mkdir(parents=True)
    (dest / "policy.json").write_bytes(policy.read_bytes())
    # Mantém os casos de desenvolvimento separados dos casos de avaliação.
    for filename, value in (
        ("observations.json", observations),
        ("documents.json", inventory),
        ("evaluation_cases.json", [p for p in pairs if p["partition"] == "evaluation"]),
        (
            "development_cases.json",
            [p for p in pairs if p["partition"] == "development"],
        ),
    ):
        (dest / filename).write_text(
            json.dumps(value, ensure_ascii=False, indent=2, default=str)
        )
    # Os hashes permitem conferir os arquivos do pacote antes da revisão.
    manifest = {
        "created_at": now(),
        "analysis_run_id": base["analysis_run_id"],
        "directory": str(dest),
        "policy_sha256": digest(policy),
        "case_count": len(pairs),
        "evaluation_pairs": sum(p["partition"] == "evaluation" for p in pairs),
        "outputs_sha256": {p.name: digest(p) for p in dest.iterdir()},
        "blinded_fields_removed": [
            "automatic_decision",
            "automatic_reasons",
            "primary_verdicts",
            "price_ratios",
        ],
    }
    (dest / "packet_manifest.json").write_text(json.dumps(manifest, indent=2))
    return manifest


if __name__ == "__main__":
    print(json.dumps(prepare(), indent=2))
