"""Verifica hashes, identidades e denominadores do mart de preços, sem rede."""

import argparse
import json
from collections import Counter
from pathlib import Path

from public_spending.analysis.tables import digest
from public_spending.pipeline.prepare import records


def verify(directory: Path) -> dict:
    # Confere se a análise foi concluída e se os arquivos de entrada e saída ainda correspondem ao
    # manifesto.
    manifest = json.loads((directory / "analysis_manifest.json").read_text())
    if manifest["state"] != "complete" or not manifest["inputs_unchanged"]:
        raise ValueError("Análise incompleta ou entradas alteradas")
    for name, checksum in manifest["outputs_sha256"].items():
        if digest(directory / name) != checksum:
            raise ValueError(f"Hash de saída divergente: {name}")
    source = Path(manifest["source_directory"])
    for name, checksum in manifest["inputs_sha256"].items():
        if digest(source / name) != checksum:
            raise ValueError(f"Hash de entrada divergente: {name}")
    # Reconta as observações a partir do Parquet e confere a relação entre elegibilidade e motivos
    # de exclusão.
    counts: Counter[str] = Counter()
    ids = set()
    for row in records(directory / "price_observations.parquet"):
        if row["observation_id"] in ids:
            raise ValueError("Identidade de observação duplicada no mart")
        ids.add(row["observation_id"])
        counts[row["role"]] += 1
        if row["eligible"]:
            if row["role"] == "target" or row["scope"] not in (
                "target_institution",
                "unknown",
            ):
                counts["grouped_observations"] += 1
        if bool(json.loads(row["reasons"])) == row["eligible"]:
            raise ValueError("Motivos de elegibilidade inconsistentes")
    group_ids = set()
    # Um grupo é identificado pelo candidato, pelo papel e pelo escopo. A tabela representa
    # candidatos, ainda sem benchmark validado.
    group_observations = 0
    for row in records(directory / "price_candidate_groups.parquet"):
        key = (row["candidate_group_id"], row["role"], row["scope"])
        if key in group_ids or row["benchmark_validated"]:
            raise ValueError("Grupo duplicado ou benchmark indevidamente aprovado")
        group_ids.add(key)
        if row["role"] == "reference" and row["scope"] in (
            "target_institution",
            "unknown",
        ):
            raise ValueError("Autocontaminação no conjunto de referências externas")
        group_observations += row["observation_count"]
    # Compara o denominador agregado com o das observações e coteja os totais com o sumário.
    if group_observations != counts["grouped_observations"]:
        raise ValueError(
            "Denominador dos grupos diverge das observações elegíveis externas"
        )
    summary = json.loads((directory / "mart_summary.json").read_text())
    if any(
        counts[role] != summary[role + "_observations"]
        for role in ("target", "reference")
    ):
        raise ValueError("Contagens do mart divergem do sumário")
    return {
        "status": "verified",
        "analysis_run_id": manifest["analysis_run_id"],
        "inputs_verified": len(manifest["inputs_sha256"]),
        "outputs_verified": len(manifest["outputs_sha256"]),
        "unique_observation_ids": len(ids),
        "candidate_groups": len(group_ids),
        "counts": dict(counts),
        "external_groups_exclude_target_institution": True,
        "validated_benchmarks": 0,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.directory), ensure_ascii=False, indent=2))
