"""Preserva anexos do PNCP por controles oficiais, sem aprovar equivalência."""

import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict
from itertools import zip_longest
from pathlib import Path

from verify_validation import verify

from public_spending.analysis.mart import export_csv
from public_spending.analysis.snapshots import verified_analysis
from public_spending.analysis.tables import digest, identifier, write_rows
from public_spending.clients.http import FetchError, HttpClient
from public_spending.config import Config
from public_spending.pipeline.prepare import records
from public_spending.storage import now

BASE = "https://pncp.gov.br/api/pncp/v1"
CONTROL = re.compile(r"(\d{14})-1-(\d{6})/(\d{4})")


# Decompõe o número de controle PNCP nos campos usados pela rota de documentos.
def document_url(control: str) -> str:
    match = CONTROL.fullmatch(control)
    if not match or int(match[2]) < 1:
        raise ValueError("Controle oficial PNCP inválido")
    return f"{BASE}/orgaos/{match[1]}/compras/{match[3]}/{int(match[2])}/arquivos"


# Centraliza a recuperação de respostas preservadas e o acesso à rede quando habilitado.
class Archive:
    def __init__(self, root: Path, http: HttpClient, offline: bool):
        self.root, self.http, self.offline = root, http, offline
        self.hashes: dict[str, str] = {}

    # Retorna o conteúdo com os metadados necessários para verificar sua origem e reutilizá-lo
    # em outra execução.
    def get(self, url: str) -> tuple[bytes, dict]:
        pointer = self.root / "requests" / (identifier(url) + ".json")
        if pointer.exists():
            entry = json.loads(pointer.read_text())
            path = self.root / entry["path"]
            if entry["source_url"] != url or digest(path) != entry["sha256"]:
                raise ValueError("Cache documental divergente")
            body = path.read_bytes()
        else:
            if self.offline:
                raise FetchError("Documento ausente no cache offline")
            body = self.http.get(url, {})
            checksum = hashlib.sha256(body).hexdigest()
            path = self.root / "objects" / (checksum + ".bin")
            path.parent.mkdir(parents=True, exist_ok=True)
            if not path.exists():
                path.write_bytes(body)
            entry = {
                "source_url": url,
                "path": str(path.relative_to(self.root)),
                "sha256": checksum,
                "collected_at": now(),
            }
            pointer.parent.mkdir(parents=True, exist_ok=True)
            pointer.write_text(json.dumps(entry, indent=2))
        self.hashes[str(path.resolve())] = entry["sha256"]
        self.hashes[str(pointer.resolve())] = digest(pointer)
        return body, entry


# Vincula os alvos do piloto às compras oficiais e salva o índice dos documentos encontrados.
def collect(
    analysis: Path, enrichment: Path, output: Path, limit: int, offline: bool
) -> dict:
    if limit < 0:
        raise ValueError("Limite deve ser não negativo")
    analysis, enrichment, output = (
        analysis.resolve(),
        enrichment.resolve(),
        output.resolve(),
    )
    for source in (analysis, enrichment):
        if source == output or source in output.parents:
            raise ValueError(
                "Saída documental deve ficar fora dos snapshots de entrada"
            )
    manifest = verified_analysis(analysis)
    verify(enrichment)
    extra = json.loads((enrichment / "enrichment_manifest.json").read_text())
    if extra["analysis_run_id"] != manifest["analysis_run_id"]:
        raise ValueError("Enriquecimento pertence a outra análise")
    inputs = {
        str(p): digest(p)
        for p in (
            analysis / "analysis_manifest.json",
            enrichment / "enrichment_manifest.json",
        )
    }
    script_path = Path(__file__).resolve()
    script_hash = digest(script_path)
    targets = {
        r["target_observation_id"]
        for r in records(analysis / "pilot_selection.parquet")
    }
    if not targets:
        targets = {
            r["target_observation_id"]
            for r in records(analysis / "comparison_pairs.parquet")
        }
    reference_ids = {
        r["reference_observation_id"]
        for r in records(analysis / "comparison_pairs.parquet")
        if r["scope"] not in {"target_institution", "unknown"}
    }
    observations = [
        r
        for r in records(analysis / "price_observations.parquet")
        if (r["role"] == "target" and r["observation_id"] in targets)
        or (r["role"] == "reference" and r["observation_id"] in reference_ids)
    ]
    item_controls: dict[tuple, set[str]] = defaultdict(set)
    directory = (
        Path(manifest["source_directory"]) / "processed" / manifest["extraction_run_id"]
    )
    for result in records(directory / "results.parquet"):
        if result.get("pncp_control"):
            item_controls[(result["purchase_id"], result["item_id"])].add(
                result["pncp_control"]
            )
    queue = []
    checked = {
        r["reference_observation_id"]: r
        for r in records(enrichment / "price_semantics_checks.parquet")
    }
    for row in observations:
        controls = (
            item_controls[(row["purchase_id"], row["item_id"])].copy()
            if row["role"] == "target"
            else set()
        )
        control_status = "no_unambiguous_official_control"
        if row["role"] == "reference":
            check = checked.get(row["observation_id"])
            if check is None:
                control_status = "pending_official_result_recovery"
            else:
                result = json.loads(check["official_result"])
                controls = {
                    result[k]
                    for k in ("idContratacaoPNCP", "numeroControlePNCPCompra")
                    if result.get(k)
                }
        queue.append(
            {
                "observation_id": row["observation_id"],
                "role": row["role"],
                "purchase_id": row["purchase_id"],
                "item_id": row["item_id"],
                "pncp_control": next(iter(controls)) if len(controls) == 1 else None,
                "control_status": "linked" if len(controls) == 1 else control_status,
            }
        )
    controls_by_year: dict[str, list[str]] = defaultdict(list)
    for control in sorted({r["pncp_control"] for r in queue if r["pncp_control"]}):
        document_url(control)  # Recusa identidade inválida antes de consultar rede.
        controls_by_year[control[-4:]].append(control)
    ordered = [
        c
        for group in zip_longest(
            *(controls_by_year[y] for y in sorted(controls_by_year))
        )
        for c in group
        if c
    ]
    selected = ordered[:limit] if limit else ordered
    from uuid import uuid4

    dest = output / uuid4().hex
    dest.mkdir(parents=True, exist_ok=False)
    (dest / "collector_source.py").write_bytes(script_path.read_bytes())
    http = HttpClient(Config.from_env())
    archive = Archive(output / "cache", http, offline)
    inventory, errors, states = [], [], {}
    result_manifest = {
        "state": "running",
        "started_at": now(),
        "analysis_run_id": manifest["analysis_run_id"],
        "analysis_directory": str(analysis),
        "enrichment_directory": str(enrichment),
        "inputs_sha256": inputs,
        "collector_sha256": script_hash,
        "document_policy_version": "pilot-document-acquisition-v2",
        "directory": str(dest),
        "parameters": {"purchase_limit": limit, "offline": offline},
        "stage_2_exit_gate": "pending_documentary_review_and_quality_policy",
        "statistical_analysis_ready": False,
    }
    consecutive_errors = 0
    try:
        for control in selected:
            if consecutive_errors >= 3 and not offline:
                states[control] = "deferred_after_source_failures"
                continue
            url = document_url(control)
            try:
                body, _ = archive.get(url)
                listing = json.loads(body)
                if not isinstance(listing, list) or any(
                    not isinstance(r, dict) for r in listing
                ):
                    raise ValueError(
                        "Listagem de arquivos não é uma lista de metadados"
                    )
                states[control] = (
                    "documents_preserved" if listing else "no_files_listed"
                )
                for entry in listing:
                    sequence = entry.get("sequencialDocumento")
                    if not isinstance(sequence, int) or sequence < 1:
                        raise ValueError("Sequencial de documento ausente ou inválido")
                    file_url = url + f"/{sequence}"
                    body, archived = archive.get(file_url)
                    if not body or body.lstrip().lower().startswith(
                        (b"<!doctype html", b"<html", b"{", b"[")
                    ):
                        raise ValueError(
                            "Resposta documental vazia, HTML ou JSON inesperado"
                        )
                    inventory.append(
                        {
                            "pncp_control": control,
                            "document_sequence": sequence,
                            "title": entry.get("titulo"),
                            "document_type": entry.get("tipoDocumentoNome"),
                            "metadata": entry,
                            **archived,
                            "path": str((archive.root / archived["path"]).resolve()),
                            "review_status": "not_reviewed",
                        }
                    )
                consecutive_errors = 0
            except (FetchError, ValueError, TypeError) as exc:
                consecutive_errors += 1
                states[control] = (
                    "not_cached_offline"
                    if offline and isinstance(exc, FetchError)
                    else "request_or_document_failed"
                )
                errors.append(
                    {"pncp_control": control, "source_url": url, "error": str(exc)}
                )
        for row in queue:
            control = row["pncp_control"]
            row["status"] = states.get(
                control,
                "deferred_limit" if control else row["control_status"],
            )
        write_rows(
            dest / "document_inventory.parquet",
            inventory,
            (
                "pncp_control",
                "document_sequence",
                "title",
                "document_type",
                "metadata",
                "source_url",
                "path",
                "sha256",
                "collected_at",
                "review_status",
            ),
        )
        write_rows(
            dest / "document_acquisition_queue.parquet",
            queue,
            (
                "observation_id",
                "role",
                "purchase_id",
                "item_id",
                "pncp_control",
                "control_status",
                "status",
            ),
        )
        for name in ("document_inventory", "document_acquisition_queue"):
            export_csv(dest / (name + ".parquet"))
        verified_analysis(analysis)
        verify(enrichment)
        if digest(script_path) != script_hash or any(
            digest(Path(p)) != h for p, h in inputs.items()
        ):
            raise ValueError(
                "Entradas ou script alterados durante a aquisição documental"
            )
        result_manifest.update(
            state="partial"
            if errors
            or len(selected) < len(ordered)
            or any(not r["pncp_control"] for r in queue)
            else "complete",
            purchases_planned=len(ordered),
            purchases_selected=len(selected),
            documents_preserved=len(inventory),
            observations_queued=len(queue),
            status_counts=dict(Counter(r["status"] for r in queue)),
            documents_sha256=archive.hashes,
            errors=errors,
            outputs_sha256={p.name: digest(p) for p in dest.iterdir()},
        )
    except Exception as exc:
        result_manifest.update(state="failed", error=str(exc))
        raise
    finally:
        http.close()
        result_manifest["finished_at"] = now()
        (dest / "document_manifest.json").write_text(
            json.dumps(result_manifest, indent=2, ensure_ascii=False)
        )
    return result_manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("analysis_directory", type=Path)
    parser.add_argument("enrichment_directory", type=Path)
    parser.add_argument("--output", type=Path, default=Path("data/documents"))
    parser.add_argument("--purchase-limit", type=int, default=0)
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    print(
        json.dumps(
            collect(
                args.analysis_directory,
                args.enrichment_directory,
                args.output,
                args.purchase_limit,
                args.offline,
            ),
            indent=2,
            ensure_ascii=False,
        )
    )
