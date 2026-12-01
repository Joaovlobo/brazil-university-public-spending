"""Verifica snapshots de enriquecimento, documentos ou revisão, sem rede."""

import argparse
import json
from collections import Counter
from pathlib import Path

from public_spending.analysis.consolidation import verify_consolidation
from public_spending.analysis.exploration import verify_exploration
from public_spending.analysis.legacy import checked_inputs, proposed_identity
from public_spending.analysis.reviews import validate_reviews
from public_spending.analysis.snapshots import verified_analysis, verified_artifact
from public_spending.analysis.stage2 import verify_stage2
from public_spending.analysis.tables import digest
from public_spending.analysis.triage import MANIFEST as TRIAGE_MANIFEST
from public_spending.analysis.triage import verify_triage
from public_spending.pipeline.prepare import records


def verify(directory: Path) -> dict:
    # Seleciona a conferência conforme o tipo de manifesto presente na pasta.
    if (directory / TRIAGE_MANIFEST).is_file():
        return verify_triage(directory)
    if (directory / "exploration_manifest.json").is_file():
        return verify_exploration(directory)
    if (directory / "consolidation_manifest.json").is_file():
        return verify_consolidation(directory)
    if (directory / "stage2_manifest.json").is_file():
        return verify_stage2(directory)
    manifests = [
        directory / name
        for name in (
            "comparability_manifest.json",
            "enrichment_manifest.json",
            "document_manifest.json",
            "document_content_manifest.json",
            "legacy_manifest.json",
        )
        if (directory / name).is_file()
    ]
    if len(manifests) != 1:
        raise ValueError(
            "Esperado um manifesto de revisão, enriquecimento ou documentos"
        )
    # Algumas etapas admitem cobertura parcial, desde que o conteúdo publicado seja verificável.
    manifest = json.loads(manifests[0].read_text())
    if manifest["state"] not in {"complete", "partial"}:
        raise ValueError("Snapshot incompleto ou falho")
    if manifests[0].name == "legacy_manifest.json":
        return verify_legacy(directory, manifest)
    if manifests[0].name == "document_manifest.json":
        return verify_documents(directory, manifest)
    if manifests[0].name == "document_content_manifest.json":
        return verify_document_content(directory, manifest)
    # Para enriquecimentos e revisões, confere primeiro a filiação à análise e a integridade dos
    # arquivos.
    source = Path(manifest["source_directory"])
    analysis = verified_analysis(source)
    if (
        digest(source / "analysis_manifest.json")
        != manifest["analysis_manifest_sha256"]
    ):
        raise ValueError("Manifesto da análise alterado")
    if analysis["analysis_run_id"] != manifest["analysis_run_id"]:
        raise ValueError("Identidade da análise divergente")
    for name, checksum in manifest["outputs_sha256"].items():
        if digest(directory / name) != checksum:
            raise ValueError(f"Saída alterada: {name}")
    cache = Path(manifest.get("cache_directory", "/"))
    for name, checksum in manifest["documents_sha256"].items():
        if digest(cache / name) != checksum:
            raise ValueError(f"Documento alterado: {name}")
    if manifests[0].name == "comparability_manifest.json":
        # Refaz a revisão ativa a partir do histórico e verifica a decisão e a cobertura
        # registradas na saída.
        history_path = Path(manifest["review_file"])
        if digest(history_path) != manifest["review_file_sha256"]:
            raise ValueError("Histórico de entrada alterado")
        history = json.loads(history_path.read_text())
        pairs = list(records(source / "comparison_pairs.parquet"))
        active, _ = validate_reviews(pairs, history, analysis, history_path.parent)
        if (
            len(history) != manifest["review_count"]
            or len(active) != manifest["reviewed_pairs"]
        ):
            raise ValueError("Contagens de revisões divergentes")
        expected = {r["pair_id"]: r for r in pairs}
        reviewed = list(records(directory / "reviewed_comparison_pairs.parquet"))
        if len(reviewed) != len(expected) or {r["pair_id"] for r in reviewed} != set(
            expected
        ):
            raise ValueError("Universo de pares divergente")
        for row in reviewed:
            original = expected[row["pair_id"]]
            review = active.get(row["pair_id"])
            if row["automatic_decision"] != original["decision"] or row[
                "final_decision"
            ] != (review["review_decision"] if review else original["decision"]):
                raise ValueError("Decisão final inconsistente")
        coverage = list(records(directory / "comparability_coverage.parquet"))
        expected_ids = {
            r["observation_id"] for r in records(source / "eligibility.parquet")
        }
        if (
            len(coverage) != len(expected_ids)
            or {r["target_observation_id"] for r in coverage} != expected_ids
        ):
            raise ValueError("Cobertura documental não preserva o universo-alvo")
        if (
            dict(Counter(r["comparability_status"] for r in coverage))
            != manifest["coverage"]["status_counts"]
        ):
            raise ValueError("Estados de cobertura divergentes")
        counts = {
            "pairs": len(reviewed),
            "target_observations": len(coverage),
            "reviewed_pairs": len(active),
        }
    else:
        # A fila representa o universo planejado. As checagens precisam corresponder à parte
        # efetivamente executada.
        checks = list(records(directory / "price_semantics_checks.parquet"))
        queue = list(records(directory / "enrichment_queue.parquet"))
        ids = {r["reference_observation_id"] for r in checks}
        queue_ids = {r["reference_observation_id"] for r in queue}
        expected_ids = {
            r["reference_observation_id"]
            for r in records(source / "comparison_pairs.parquet")
            if r["scope"] not in {"target_institution", "unknown"}
        }
        if (
            len(checks) != len(ids)
            or len(queue) != len(queue_ids)
            or not ids <= queue_ids
            or queue_ids != expected_ids
        ):
            raise ValueError("Identidades de referências inconsistentes")
        if (
            len(checks) != manifest["references_checked"]
            or len(queue) != manifest["references_planned"]
        ):
            raise ValueError("Denominadores do enriquecimento divergentes")
        if dict(Counter(r["status"] for r in checks)) != manifest["status_counts"]:
            raise ValueError("Estados de conferência divergentes")
        if any(
            r["price_semantics_decision"] != "pending_documentary_review"
            for r in checks
        ):
            raise ValueError(
                "Semântica indevidamente aprovada por conferência automática"
            )
        counts = {"references_checked": len(checks), "references_planned": len(queue)}
    return {
        "status": "verified",
        "snapshot_state": manifest["state"],
        "analysis_run_id": analysis["analysis_run_id"],
        "outputs_verified": len(manifest["outputs_sha256"]),
        "documents_verified": len(manifest["documents_sha256"]),
        "counts": counts,
        "stage_2_exit_gate": manifest["stage_2_exit_gate"],
    }


def verify_documents(directory: Path, manifest: dict) -> dict:
    # Confere se a aquisição documental pertence à mesma análise e ao enriquecimento declarado.
    analysis = verified_analysis(Path(manifest["analysis_directory"]))
    extra = verify(Path(manifest["enrichment_directory"]))
    if (
        manifest["analysis_run_id"] != analysis["analysis_run_id"]
        or extra["analysis_run_id"] != analysis["analysis_run_id"]
    ):
        raise ValueError("Identidade da análise documental divergente")
    for name, checksum in manifest["inputs_sha256"].items():
        if digest(Path(name)) != checksum:
            raise ValueError(f"Entrada documental alterada: {name}")
    for name, checksum in manifest["outputs_sha256"].items():
        if digest(directory / name) != checksum:
            raise ValueError(f"Saída documental alterada: {name}")
    for name, checksum in manifest["documents_sha256"].items():
        if digest(Path(name)) != checksum:
            raise ValueError(f"Documento ou cache alterado: {name}")
    # Reconstitui a fila esperada a partir dos alvos do piloto e das referências externas.
    inventory = list(records(directory / "document_inventory.parquet"))
    queue = list(records(directory / "document_acquisition_queue.parquet"))
    source = Path(manifest["analysis_directory"])
    pairs = list(records(source / "comparison_pairs.parquet"))
    targets = {
        r["target_observation_id"] for r in records(source / "pilot_selection.parquet")
    }
    if not targets:
        targets = {r["target_observation_id"] for r in pairs}
    expected_ids = {("target", oid) for oid in targets} | {
        ("reference", r["reference_observation_id"])
        for r in pairs
        if r["scope"] not in {"target_institution", "unknown"}
    }
    queue_ids = {(r["role"], r["observation_id"]) for r in queue}
    full_coverage = (
        manifest.get("document_policy_version") == "pilot-document-acquisition-v2"
    )
    if (
        len(queue) != len(queue_ids)
        or not queue_ids <= expected_ids
        or (full_coverage and queue_ids != expected_ids)
    ):
        raise ValueError("Fila documental não preserva o universo do piloto")
    if (
        len(inventory) != manifest["documents_preserved"]
        or len(queue) != manifest["observations_queued"]
    ):
        raise ValueError("Denominadores documentais divergentes")
    # Cada sequência de documento é única dentro do controle PNCP e precisa apontar para o arquivo
    # preservado.
    if len({(r["pncp_control"], r["document_sequence"]) for r in inventory}) != len(
        inventory
    ):
        raise ValueError("Documento duplicado no inventário")
    for row in inventory:
        if (
            digest(Path(row["path"])) != row["sha256"]
            or row["review_status"] != "not_reviewed"
        ):
            raise ValueError("Documento alterado ou indevidamente aprovado")
    if dict(Counter(r["status"] for r in queue)) != manifest["status_counts"]:
        raise ValueError("Estados documentais divergentes")
    return {
        "status": "verified",
        "snapshot_state": manifest["state"],
        "analysis_run_id": analysis["analysis_run_id"],
        "outputs_verified": len(manifest["outputs_sha256"]),
        "documents_verified": len(manifest["documents_sha256"]),
        "counts": {
            "documents_preserved": len(inventory),
            "observations_queued": len(queue),
        },
        "queue_covers_full_pilot": queue_ids == expected_ids,
        "stage_2_exit_gate": manifest["stage_2_exit_gate"],
    }


def verify_document_content(directory: Path, manifest: dict) -> dict:
    # Usa o inventário anterior para verificar se cada anexo recebeu exatamente uma conferência de
    # conteúdo.
    source = Path(manifest["source_directory"])
    upstream = verify(source)
    if upstream["analysis_run_id"] != manifest["analysis_run_id"]:
        raise ValueError("Análise da conferência de conteúdo divergente")
    for name, checksum in manifest["inputs_sha256"].items():
        if digest(Path(name)) != checksum:
            raise ValueError(f"Entrada de conteúdo alterada: {name}")
    for name, checksum in manifest["outputs_sha256"].items():
        if digest(directory / name) != checksum:
            raise ValueError(f"Saída de conteúdo alterada: {name}")
    inventory = list(records(source / "document_inventory.parquet"))
    rows = list(records(directory / "document_content_checks.parquet"))
    identity_fields = ("pncp_control", "document_sequence", "path", "sha256")
    expected = {tuple(r[k] for k in identity_fields) for r in inventory}
    actual = {tuple(r[k] for k in identity_fields) for r in rows}
    if (
        expected != actual
        or len(rows) != len(inventory)
        or len(rows) != manifest["documents_checked"]
    ):
        raise ValueError("Universo de anexos da conferência divergente")
    # Reconta os resultados de formato e confere se o manifesto registra as mesmas limitações da
    # tabela.
    if (
        dict(Counter(r["format_check"] for r in rows))
        != manifest["format_check_counts"]
    ):
        raise ValueError("Contagens da conferência de formato divergentes")
    if (
        manifest["statistical_analysis_ready"]
        or manifest["documentary_equivalence"] != "not_evaluated"
    ):
        raise ValueError(
            "Conferência de arquivo não pode aprovar equivalência documental"
        )
    return {
        "status": "verified",
        "snapshot_state": manifest["state"],
        "analysis_run_id": manifest["analysis_run_id"],
        "outputs_verified": len(manifest["outputs_sha256"]),
        "counts": {"documents_checked": len(rows)},
        "format_check_counts": manifest["format_check_counts"],
        "statistical_analysis_ready": False,
    }


def verify_legacy(directory: Path, manifest: dict) -> dict:
    # Confere que a recuperação do legado deriva da mesma análise, do enriquecimento e da fila
    # documental.
    analysis = Path(manifest["analysis_directory"])
    enrichment = Path(manifest["enrichment_directory"])
    documents = Path(manifest["documents_directory"])
    base = checked_inputs(analysis, enrichment, documents)
    verify(documents)
    verified_artifact(directory, "legacy_manifest.json")
    if base["analysis_run_id"] != manifest["analysis_run_id"]:
        raise ValueError("Identidade da análise de legado divergente")
    for path, checksum in manifest["inputs_sha256"].items():
        if digest(Path(path)) != checksum:
            raise ValueError("Entrada do legado alterada")
    if digest(directory / "api_contract.json") != manifest["contract_sha256"]:
        raise ValueError("Contrato de API preservado divergente")
    # A cobertura precisa manter todos os membros da fila, inclusive os que ficaram sem checagem.
    checks = list(records(directory / "legacy_checks.parquet"))
    coverage = list(records(directory / "legacy_coverage.parquet"))
    queue = list(records(documents / "document_acquisition_queue.parquet"))
    expected = {(r["role"], r["observation_id"]) for r in queue}
    actual = {(r["role"], r["observation_id"]) for r in coverage}
    checked_ids = {(r["role"], r["observation_id"]) for r in checks}
    if (
        actual != expected
        or len(coverage) != len(expected)
        or len(checks) != len(checked_ids)
        or not checked_ids <= actual
    ):
        raise ValueError("Universo do legado divergente do piloto")
    if (
        len(checks) != manifest["observations_checked"]
        or len(coverage) != manifest["pilot_observations"]
    ):
        raise ValueError("Denominadores do legado divergentes")
    if (
        dict(Counter(r["recovery_status"] for r in checks))
        != manifest["recovery_counts"]
    ):
        raise ValueError("Estados de recuperação divergentes")
    # Compara os registros legados com as observações originais para verificar preservação de
    # identidade e valores.
    originals = {
        r["observation_id"]: r
        for r in records(analysis / "price_observations.parquet")
        if (r["role"], r["observation_id"]) in checked_ids
    }
    for row in checks:
        original = originals[row["observation_id"]]
        for field, key in (
            ("purchase_id", "purchase_id"),
            ("item_id", "item_id"),
            ("supplier_id", "supplier_id"),
            ("catmat", "catmat"),
            ("original_price_type", "price_type"),
            ("original_price", "price_original"),
            ("original_quantity", "quantity"),
            ("original_unit", "unit_original"),
        ):
            if str(row[field]) != str(original[key]):
                raise ValueError(
                    "Identidade, preço, quantidade, unidade ou tipo original alterado no legado"
                )
        if "official_purchase_id" in row:
            official = row["official_purchase_id"]
            if official != original["purchase_id"]:
                proof = json.loads(row["purchase_identity_evidence"])
                candidate, expected_proof = proposed_identity(original, proof)
                if candidate != official or expected_proof != proof:
                    raise ValueError("Representação alternativa sem prova de origem")
                if row["purchase_identity_rule"] == "confirmed_source_alias":
                    returned = [
                        json.loads(row[k]) for k in ("legacy_item", "legacy_award")
                    ]
                    if not any(
                        r.get("id_compra") == official
                        and r.get("id_compra_item") == original["item_id"]
                        for r in returned
                    ):
                        raise ValueError(
                            "Representação alternativa sem confirmação oficial"
                        )
                elif row["purchase_identity_rule"] != "unconfirmed_source_alias":
                    raise ValueError("Regra de identidade alternativa inválida")
            elif row["purchase_identity_rule"] != "original_identifier":
                raise ValueError("Regra de identidade original inválida")
        # A recuperação registra evidência para a revisão posterior e mantém pendente a semântica
        # dos preços.
        if row["price_semantics_decision"] != "pending_documentary_review":
            raise ValueError("Legado não pode promover semântica sem revisão")
    if manifest["statistical_analysis_ready"]:
        raise ValueError("Recuperação do legado não encerra a validação documental")
    return {
        "status": "verified",
        "snapshot_state": manifest["state"],
        "analysis_run_id": base["analysis_run_id"],
        "outputs_verified": len(manifest["outputs_sha256"]),
        "documents_verified": len(manifest["documents_sha256"]),
        "counts": {
            "observations_checked": len(checks),
            "pilot_observations": len(coverage),
        },
        "stage_2_exit_gate": manifest["stage_2_exit_gate"],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.directory), indent=2, ensure_ascii=False))
