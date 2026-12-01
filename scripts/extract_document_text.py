"""Indexa textos preservando originais, páginas e membros de arquivos compactados.

O índice auxilia a revisão; não certifica conteúdo, autenticidade ou equivalência.
PDF sem texto continua pendente de leitura/OCR. Nenhum nome interno vira caminho.
"""

import argparse
import hashlib
import io
import json
import sqlite3
import subprocess
import tempfile
import zipfile
from collections import Counter
from pathlib import Path
from uuid import uuid4

import pypdf

from public_spending.analysis.tables import digest
from public_spending.storage import now

LIMIT = 128 * 1024**2


def zip_pdfs(
    archive: zipfile.ZipFile,
    depth: int = 0,
    tool: Path | None = None,
    checks: list | None = None,
) -> list[tuple[str, bytes]]:
    # Verifica tamanho declarado e integridade do ZIP antes de abrir os membros.
    entries = [i for i in archive.infolist() if not i.is_dir()]
    if sum(i.file_size for i in entries) > 1024**3 or any(
        i.file_size > LIMIT for i in entries
    ):
        raise ValueError("Conteúdo ZIP excede limite de descompressão")
    if archive.testzip():
        raise ValueError("CRC inválido")
    pdfs = []
    # Lê os membros em memória e preserva a localização de cada PDF, inclusive em arquivos
    # aninhados.
    for entry in entries:
        if entry.filename.lower().endswith(".pdf"):
            pdfs.append((entry.filename, archive.read(entry)))
        elif entry.filename.lower().endswith(".zip") and depth < 2:
            with zipfile.ZipFile(io.BytesIO(archive.read(entry))) as nested:
                pdfs.extend(
                    (entry.filename + "!" + name, content)
                    for name, content in zip_pdfs(nested, depth + 1, tool, checks)
                )
        elif (
            entry.filename.lower().endswith((".rar", ".7z"))
            and tool is not None
            and depth < 2
        ):
            content = archive.read(entry)
            with tempfile.TemporaryDirectory(prefix="stage2-archive-") as temporary:
                child = Path(temporary) / "archive.bin"
                child.write_bytes(content)
                check, contained = members(child, tool)
            if checks is not None:
                checks.append(
                    {
                        "member": entry.filename,
                        "sha256": hashlib.sha256(content).hexdigest(),
                        **check,
                    }
                )
            pdfs.extend((entry.filename + "!" + name, data) for name, data in contained)
    if sum(len(content) for _, content in pdfs) > 1024**3:
        raise ValueError("PDFs extraídos excedem limite acumulado")
    return pdfs


def pdf_text(job: tuple[str, str]) -> dict:
    source, destination = map(Path, job)
    # Associa a extração ao PDF pelo hash e mantém a numeração original das páginas.
    result = {"pdf_path": str(source), "pdf_sha256": digest(source)}
    pages = []
    try:
        reader = pypdf.PdfReader(source, strict=False)
        if len(reader.pages) > 2000:
            raise ValueError("PDF excede 2000 páginas; requer revisão específica")
        for number, page in enumerate(reader.pages, 1):
            try:
                pages.append({"page": number, "text": page.extract_text() or ""})
            except Exception as exc:
                pages.append({"page": number, "text": "", "error": str(exc)})
        result["state"] = (
            "text_extracted"
            if any(p["text"].strip() for p in pages)
            else "no_extractable_text"
        )
    except Exception as exc:
        result.update(state="pdf_read_failed", error=str(exc))
    destination.write_text(json.dumps(pages, ensure_ascii=False))
    result.update(
        pages=len(pages),
        pages_path=str(destination),
        pages_sha256=digest(destination),
        pages_without_text=sum(not p["text"].strip() for p in pages),
    )
    return result


def members(path: Path, tool: Path | None) -> tuple[dict, list[tuple[str, bytes]]]:
    with path.open("rb") as stream:
        header = stream.read(16)
    # Escolhe o leitor pela assinatura do arquivo, independentemente da extensão.
    if header.startswith(b"%PDF"):
        if path.stat().st_size > LIMIT:
            return {"format": "pdf", "state": "size_limit"}, []
        return {"format": "pdf", "state": "pdf_queued"}, [("", path.read_bytes())]
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as archive:
            entries = [i for i in archive.infolist() if not i.is_dir()]
            if sum(i.file_size for i in entries) > 1024**3 or any(
                i.file_size > LIMIT for i in entries
            ):
                return {"format": "zip", "state": "size_limit"}, []
            bad = archive.testzip()
            if bad:
                return {"format": "zip", "state": "crc_failed", "bad_member": bad}, []
            nested_checks: list = []
            pdfs = zip_pdfs(archive, tool=tool, checks=nested_checks)
            return {
                "format": "zip",
                "state": "crc_verified",
                "member_names": [i.filename for i in entries],
                "nested_archive_checks": nested_checks,
            }, pdfs
    kind = (
        "7z"
        if header.startswith(b"7z")
        else "rar"
        if header.startswith(b"Rar!")
        else "other"
    )
    if tool is None or kind == "other":
        return {"format": kind, "state": "format_not_checked"}, []
    # Quando há um leitor auxiliar, testa o contêiner antes de listar e ler PDFs.
    checked = subprocess.run(
        [str(tool), "t", "-p", str(path)], capture_output=True, timeout=120
    )
    details = {
        "format": kind,
        "state": "archive_test_passed"
        if checked.returncode == 0
        else "archive_test_failed",
        "test_returncode": checked.returncode,
        "test_stdout": checked.stdout.decode(errors="replace"),
        "test_stderr": checked.stderr.decode(errors="replace"),
    }
    if checked.returncode:
        return details, []
    listing = subprocess.run(
        [str(tool), "l", "-slt", str(path)], capture_output=True, timeout=60, check=True
    ).stdout.decode(errors="replace")
    details["listing"] = listing
    entries = []
    for block in listing.split("----------\n")[-1].split("\n\n"):
        fields = dict(
            line.split(" = ", 1) for line in block.splitlines() if " = " in line
        )
        name = fields.get("Path", "")
        if name.lower().endswith(".pdf") and int(fields.get("Size", "0")) <= LIMIT:
            content = subprocess.run(
                [str(tool), "x", "-so", "-spd", "-p", str(path), name],
                capture_output=True,
                timeout=120,
                check=True,
            ).stdout
            if len(content) > LIMIT:
                raise ValueError("Membro excede limite")
            entries.append((name, content))
    return details, entries


def extract(
    packet: Path, output: Path, plan: Path, archive_tool: Path | None = None
) -> dict:
    packet, output = packet.resolve(), output.resolve()
    # Fixa o pacote, o plano e os documentos usados para que a extração possa ser auditada.
    manifest_path = packet / "packet_manifest.json"
    parent = json.loads(manifest_path.read_text())
    for name, checksum in parent["outputs_sha256"].items():
        if digest(packet / name) != checksum:
            raise ValueError(f"Pacote alterado: {name}")
    inventory = json.loads((packet / "documents.json").read_text())
    requested = json.loads(plan.read_text())
    if not requested or any(
        not r.get("reason") or not r.get("missing_dimensions") or not r.get("pair_ids")
        for r in requested
    ):
        raise ValueError(
            "Plano dirigido exige pares, lacunas e justificativa de cada documento"
        )
    # Confere que cada documento pedido pertence ao pacote e se relaciona ao controle PNCP de um
    # dos membros do par.
    known_pairs = {
        p["pair_id"]: p
        for name in ("evaluation_cases.json", "development_cases.json")
        for p in json.loads((packet / name).read_text())
    }
    observations = json.loads((packet / "observations.json").read_text())
    wanted = {r["sha256"] for r in requested}
    docs = [d for d in inventory if d["sha256"] in wanted]
    if wanted != {d["sha256"] for d in docs}:
        raise ValueError("Documento fora do pacote")
    for request in requested:
        controls = {d["pncp_control"] for d in docs if d["sha256"] == request["sha256"]}
        for pair_id in request["pair_ids"]:
            pair = known_pairs[pair_id]
            if not controls.intersection(
                observations[pair[k]].get("pncp_control")
                for k in ("target_observation_id", "reference_observation_id")
            ):
                raise ValueError("Documento sem vínculo com o par declarado")
    dest = output / uuid4().hex
    dest.mkdir(parents=True, exist_ok=False)
    objects, texts = dest / "objects", dest / "pages"
    objects.mkdir()
    texts.mkdir()
    inputs = {
        str(manifest_path): digest(manifest_path),
        str(packet / "documents.json"): digest(packet / "documents.json"),
    }
    inputs[str(plan.resolve())] = digest(plan)
    (dest / "document_reading_plan.json").write_bytes(plan.read_bytes())
    script = Path(__file__).resolve()
    (dest / "extractor_source.py").write_bytes(script.read_bytes())
    inputs[str(script)] = digest(script)
    if archive_tool:
        archive_tool = archive_tool.resolve()
        inputs[str(archive_tool)] = digest(archive_tool)
    index, jobs, cache = [], {}, {}
    # Usa o hash para conferir os originais e reaproveitar a leitura do mesmo anexo.
    for doc in docs:
        path = Path(doc["path"])
        if digest(path) != doc["sha256"]:
            raise ValueError(f"Original alterado: {path}")
        inputs[str(path)] = doc["sha256"]
        if doc["sha256"] not in cache:
            try:
                check, contents = members(path, archive_tool)
                linked = []
                for member, content in contents:
                    checksum = hashlib.sha256(content).hexdigest()
                    if not content.startswith(b"%PDF"):
                        linked.append({"member": member, "state": "pdf_header_missing"})
                        continue
                    child = objects / (checksum + ".pdf")
                    if not child.exists():
                        child.write_bytes(content)
                    jobs[checksum] = (str(child), str(texts / (checksum + ".json")))
                    linked.append({"member": member, "pdf_sha256": checksum})
                cache[doc["sha256"]] = {**check, "pdfs": linked}
            except Exception as exc:
                cache[doc["sha256"]] = {
                    "state": "archive_read_failed",
                    "error": str(exc),
                    "pdfs": [],
                }
        index.append({**doc, **cache[doc["sha256"]]})
    # Indexa o texto por página no SQLite e preserva os vínculos de origem em um registro
    # separado.
    results = [pdf_text(job) for job in jobs.values()]
    db = sqlite3.connect(dest / "search.sqlite")
    db.execute(
        "CREATE VIRTUAL TABLE pages USING fts5(pdf_sha256 UNINDEXED, page UNINDEXED, text)"
    )
    for result in results:
        for page in json.loads(Path(result["pages_path"]).read_text()):
            db.execute(
                "INSERT INTO pages VALUES (?, ?, ?)",
                (result["pdf_sha256"], page["page"], page["text"]),
            )
    db.commit()
    db.close()
    (dest / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=2))
    (dest / "pdfs.json").write_text(json.dumps(results, ensure_ascii=False, indent=2))
    # Volta a conferir as entradas para detectar alterações ocorridas durante a extração.
    if any(digest(Path(p)) != checksum for p, checksum in inputs.items()):
        raise ValueError("Entrada alterada durante extração")
    manifest = {
        "state": "complete",
        "created_at": now(),
        "directory": str(dest),
        "packet_directory": str(packet),
        "inputs_sha256": inputs,
        "extractor": f"pypdf {pypdf.__version__}",
        "documents": len(index),
        "pdfs": len(results),
        "pages": sum(r["pages"] for r in results),
        "archive_states": dict(Counter(r["state"] for r in index)),
        "pdf_states": dict(Counter(r["state"] for r in results)),
        "limitation": "Extração de texto não é OCR nem comprovação de equivalência; páginas vazias/ilegíveis requerem leitura específica.",
        "outputs_sha256": {
            str(p.relative_to(dest)): digest(p) for p in dest.rglob("*") if p.is_file()
        },
    }
    (dest / "text_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False)
    )
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packet", type=Path)
    parser.add_argument(
        "--plan",
        type=Path,
        required=True,
        help="JSON com sha256, pair_ids, missing_dimensions e reason",
    )
    parser.add_argument("--output", type=Path, default=Path("data/document-text"))
    parser.add_argument("--archive-tool", type=Path)
    args = parser.parse_args()
    print(
        json.dumps(
            extract(args.packet, args.output, args.plan, args.archive_tool),
            ensure_ascii=False,
            indent=2,
        )
    )
