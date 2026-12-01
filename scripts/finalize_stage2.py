"""Consolida pareceres congelados e aplica a condição de saída da etapa 2."""

import argparse
import json
from pathlib import Path

from public_spending.analysis.stage2 import finalize

# Encaminha os caminhos das análises e dos pareceres para a finalização da segunda etapa.
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--analysis", required=True, type=Path)
    parser.add_argument("--packet", required=True, type=Path)
    parser.add_argument("--primary-directory", required=True, type=Path)
    parser.add_argument("--independent-directory", required=True, type=Path)
    parser.add_argument("--text-directory", required=True, type=Path)
    parser.add_argument("--output", type=Path, default=Path("data/stage2"))
    parser.add_argument("--primary-amendment", type=Path)
    parser.add_argument("--independent-amendment", type=Path)
    parser.add_argument("--historical-directory", type=Path)
    parser.add_argument("--primary-additional", type=Path)
    parser.add_argument("--independent-additional", type=Path)
    parser.add_argument(
        "--additional-batches",
        type=Path,
        help="JSON de lotes dirigidos: cases, primary, independent",
    )
    args = parser.parse_args()
    print(json.dumps(finalize(**vars(args)), ensure_ascii=False, indent=2))
