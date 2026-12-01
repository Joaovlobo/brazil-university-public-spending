"""Importa um ZIP oficial baixado manualmente para o cache auditável do Portal."""

import argparse
import json
import re
import shutil
from pathlib import Path

from public_spending.analysis.tables import digest
from public_spending.pipeline.transparency import BASE, archive_rows
from public_spending.storage import now

# Recebe um arquivo local do Portal da Transparência para aproveitamento na coleta.
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--dataset", choices=("compras", "licitacoes"), required=True)
    parser.add_argument("--month", required=True)
    parser.add_argument("--uasg", default="153045")
    parser.add_argument("--output", type=Path, default=Path("data/portal"))
    args = parser.parse_args()
    if not re.fullmatch(r"\d{4}(?:0[1-9]|1[0-2])", args.month):
        parser.error("Mês deve ter formato AAAAMM")
    url = f"{BASE}/{args.dataset}/{args.month}"
    # Validate the actual layout before registering it as a usable cached archive.
    count = sum(
        1 for _ in archive_rows(args.archive, args.dataset, args.month, args.uasg, url)
    )
    # Usa o hash no nome do ZIP e grava um ponteiro por conjunto e mês para recuperar a cópia.
    checksum = digest(args.archive)
    cache = args.output / "cache"
    cache.mkdir(parents=True, exist_ok=True)
    dest = cache / f"{args.dataset}-{args.month}-{checksum}.zip"
    if args.archive.resolve() != dest.resolve():
        shutil.copyfile(args.archive, dest)
    pointer = cache / f"{args.dataset}-{args.month}.json"
    pointer.write_text(
        json.dumps(
            {
                "filename": dest.name,
                "sha256": checksum,
                "source_url": url,
                "imported_at": now(),
                "imported_from": str(args.archive.resolve()),
            },
            indent=2,
        )
    )
    print(
        json.dumps(
            {"cache_path": str(dest), "sha256": checksum, "selected_rows": count}
        )
    )
