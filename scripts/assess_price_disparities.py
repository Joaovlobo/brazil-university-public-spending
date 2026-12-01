"""Compara preços UFC entre anos e com universidades, usando somente dados locais."""

import argparse
import json
from pathlib import Path

from public_spending.analysis.disparities import assess

# A execução recebe os diretórios locais usados para formar as referências e gravar as
# comparações.
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--consolidated", required=True, type=Path)
    parser.add_argument("--enrichment", required=True, type=Path)
    parser.add_argument("--output", type=Path, default=Path("data/disparities"))
    args = parser.parse_args()
    print(json.dumps(assess(**vars(args)), ensure_ascii=False, indent=2))
