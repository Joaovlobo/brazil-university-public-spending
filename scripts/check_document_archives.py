"""Confere anexos preservados, sem extrair ou executar arquivos dos pacotes."""

import argparse
import json
import zipfile
import zlib
from collections import Counter
from pathlib import Path
from uuid import uuid4

from verify_validation import verify

from public_spending.analysis.mart import export_csv
from public_spending.analysis.tables import digest, write_rows
from public_spending.pipeline.prepare import records
from public_spending.storage import now


def inspect(path: Path, max_uncompressed: int) -> dict:
    # Identifica o formato pela assinatura dos bytes. Para PDF, a presença de marcadores é uma
    # conferência preliminar.
    with path.open("rb") as stream:
        header = stream.read(16)
        if header.startswith(b"%PDF"):
            stream.seek(max(0, path.stat().st_size - 4096))
            eof = b"%%EOF" in stream.read()
            return {
                "format": "pdf",
                "format_check": "pdf_markers_present"
                if eof
                else "pdf_end_marker_missing",
                "contained_files": [],
                "limitation": "Cabeçalho e marcador final não certificam leitura integral do PDF.",
            }
    if header.startswith((b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08")):
        # O ZIP é conferido dentro do próprio contêiner, com limite para o tamanho descompactado.
        try:
            with zipfile.ZipFile(path) as archive:
                entries = [
                    {
                        "name": i.filename,
                        "uncompressed_size": i.file_size,
                        "crc32": i.CRC,
                    }
                    for i in archive.infolist()
                    if not i.is_dir()
                ]
                total = sum(i.file_size for i in archive.infolist() if not i.is_dir())
                if total > max_uncompressed:
                    return {
                        "format": "zip",
                        "format_check": "zip_size_limit_requires_review",
                        "contained_files": entries,
                        "limitation": "Conteúdo excede o limite de descompressão desta execução.",
                    }
                bad = archive.testzip()
                return {
                    "format": "zip",
                    "format_check": "zip_crc_verified"
                    if bad is None
                    else "zip_crc_failed",
                    "contained_files": entries,
                    "limitation": f"CRC divergente: {bad}"
                    if bad
                    else "CRC não certifica autenticidade ou equivalência do produto.",
                }
        except (
            zipfile.BadZipFile,
            RuntimeError,
            NotImplementedError,
            EOFError,
            OSError,
            zlib.error,
        ) as exc:
            return {
                "format": "zip",
                "format_check": "zip_unreadable",
                "contained_files": [],
                "limitation": str(exc),
            }
    # Os formatos RAR e 7z são reconhecidos pela assinatura e recebem uma indicação de conferência
    # pendente.
    other_format = (
        "7z"
        if header.startswith(b"7z\xbc\xaf\x27\x1c")
        else "rar"
        if header.startswith(b"Rar!\x1a\x07")
        else "other"
    )
    return {
        "format": other_format,
        "format_check": "manual_format_check_required",
        "contained_files": [],
        "limitation": "Formato não verificado por este comando; bytes preservados.",
    }


def check(source: Path, output: Path, max_uncompressed_mb: int = 1024) -> dict:
    source, output = source.resolve(), output.resolve()
    if output == source or source in output.parents or max_uncompressed_mb < 1:
        raise ValueError("Saída deve ficar fora do snapshot; limite deve ser positivo")
    # Confere a origem do inventário e gera a nova auditoria fora da pasta de aquisição.
    verified = verify(source)
    if not (source / "document_manifest.json").is_file():
        raise ValueError("Esperado snapshot de documentos")
    script = Path(__file__).resolve()
    inputs = {
        str(source / "document_manifest.json"): digest(
            source / "document_manifest.json"
        )
    }
    code_hash = digest(script)
    dest = output / uuid4().hex
    dest.mkdir(parents=True, exist_ok=False)
    (dest / "checker_source.py").write_bytes(script.read_bytes())
    manifest = {
        "state": "running",
        "started_at": now(),
        "analysis_run_id": verified["analysis_run_id"],
        "source_directory": str(source),
        "directory": str(dest),
        "inputs_sha256": inputs,
        "checker_sha256": code_hash,
        "parameters": {"max_uncompressed_mb": max_uncompressed_mb},
        "statistical_analysis_ready": False,
        "documentary_equivalence": "not_evaluated",
    }
    cache, rows = {}, []
    try:
        # Reaproveita o resultado por hash quando o mesmo conteúdo está vinculado a mais de um
        # registro documental.
        for document in records(source / "document_inventory.parquet"):
            checksum = document["sha256"]
            if checksum not in cache:
                cache[checksum] = inspect(
                    Path(document["path"]), max_uncompressed_mb * 1024**2
                )
            rows.append(
                {
                    **{
                        k: document[k]
                        for k in ("pncp_control", "document_sequence", "path", "sha256")
                    },
                    **cache[checksum],
                }
            )
        write_rows(
            dest / "document_content_checks.parquet",
            rows,
            (
                "pncp_control",
                "document_sequence",
                "path",
                "sha256",
                "format",
                "format_check",
                "contained_files",
                "limitation",
            ),
        )
        export_csv(dest / "document_content_checks.parquet")
        verify(source)
        # Confere novamente as entradas antes de declarar a verificação completa.
        if digest(script) != code_hash or any(
            digest(Path(p)) != h for p, h in inputs.items()
        ):
            raise ValueError("Entradas ou script alterados durante a verificação")
        manifest.update(
            state="complete",
            documents_checked=len(rows),
            unique_blobs_checked=len(cache),
            format_counts=dict(Counter(r["format"] for r in rows)),
            format_check_counts=dict(Counter(r["format_check"] for r in rows)),
            outputs_sha256={p.name: digest(p) for p in dest.iterdir()},
        )
    except Exception as exc:
        manifest.update(state="failed", error=str(exc))
        raise
    finally:
        manifest["finished_at"] = now()
        (dest / "document_content_manifest.json").write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False)
        )
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--output", type=Path, default=Path("data/document-validation"))
    parser.add_argument("--max-uncompressed-mb", type=int, default=1024)
    args = parser.parse_args()
    print(
        json.dumps(
            check(args.directory, args.output, args.max_uncompressed_mb),
            indent=2,
            ensure_ascii=False,
        )
    )
