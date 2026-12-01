"""Conferência somente de leitura das entradas e saídas de uma análise."""

import json
from pathlib import Path
from typing import Any

from public_spending.analysis.tables import digest


# Confere as assinaturas dos artefatos analíticos antes de permitir seu consumo por outra etapa.
def verified_analysis(directory: Path) -> dict[str, Any]:
    manifest = json.loads((directory / "analysis_manifest.json").read_text())
    if manifest.get("state") != "complete" or not manifest.get("inputs_unchanged"):
        raise ValueError("Análise incompleta")
    for name, checksum in manifest["outputs_sha256"].items():
        if digest(directory / name) != checksum:
            raise ValueError(f"Saída da análise alterada: {name}")
    for name, checksum in manifest["inputs_sha256"].items():
        if digest(Path(manifest["source_directory"]) / name) != checksum:
            raise ValueError(f"Entrada da análise alterada: {name}")
    return manifest


# Lê o manifesto de uma etapa e confirma a integridade dos artefatos que ele identifica.
def verified_artifact(directory: Path, manifest_name: str) -> dict[str, Any]:
    """Confere os arquivos de um artefato; o chamador confere sua filiação."""
    manifest = json.loads((directory / manifest_name).read_text())
    if manifest.get("state") not in {"complete", "partial"}:
        raise ValueError("Artefato incompleto ou falho")
    for name, checksum in manifest["outputs_sha256"].items():
        if digest(directory / name) != checksum:
            raise ValueError(f"Saída do artefato alterada: {name}")
    cache = Path(manifest.get("cache_directory", "/"))
    for name, checksum in manifest.get("documents_sha256", {}).items():
        if digest(cache / name) != checksum:
            raise ValueError(f"Documento do artefato alterado: {name}")
    return manifest
