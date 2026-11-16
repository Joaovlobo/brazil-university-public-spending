"""Conferência somente de leitura das entradas e saídas de uma análise."""

import json
from pathlib import Path
from typing import Any

from public_spending.analysis.tables import digest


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
