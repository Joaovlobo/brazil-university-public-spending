"""Auditoria local de uma coleta completa, sem requisições à rede."""

import argparse
import collections
import hashlib
import json
import pathlib
import sqlite3

import pyarrow.parquet as pq

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("output_dir", type=pathlib.Path)
parser.add_argument("--run-id")
parser.add_argument(
    "--target-only",
    action="store_true",
    help="Verifica uma coleta concluída somente da UFC",
)
args = parser.parse_args()
root = args.output_dir
# Abre os metadados em modo de leitura para identificar a execução. Sem ID informado, usa a mais
# recente.
with sqlite3.connect(f"file:{root / 'state.sqlite'}?mode=ro", uri=True) as metadata:
    run = (
        args.run_id
        or metadata.execute(
            "SELECT id FROM runs ORDER BY started DESC LIMIT 1"
        ).fetchone()[0]
    )
report = json.loads((root / "reports" / f"{run}.json").read_text())
dest = root / "processed" / run
expected_state = "target_complete" if args.target_only else "complete"
assert report["state"] == expected_state and not report["errors"]
checks: collections.Counter[str] = collections.Counter()
seen = set()
# Confere o conteúdo bruto pelo hash gravado no nome do arquivo, uma vez por cópia.
for request in report["requests"]:
    path = root / request["raw_path"]
    if request["raw_path"] not in seen:
        body = path.read_bytes()
        assert hashlib.sha256(body).hexdigest() == path.stem.split("-", 1)[1], path
        seen.add(request["raw_path"])
        checks["raw_sha256_verified"] += 1
    else:
        body = path.read_bytes()
    envelope = json.loads(body)
    resource = request["resource"]
    params = request["parameters"]
    # A resposta da API é confrontada com os filtros efetivamente enviados na consulta.
    if resource == "references":
        assert not args.target_only, (
            "Uma coleta somente da UFC não deve conter referências"
        )
        for row in envelope["resultado"]:
            checks["references_checked"] += 1
            checks["reference_catmat_filter_mismatch"] += str(
                row.get("codigoItemCatalogo")
            ) != str(params["codigo"])
            checks["reference_sphere_filter_mismatch"] += row.get("esfera") != "F"
            date = row.get("dataCompra")
            checks["reference_purchase_date_missing"] += not bool(date)
            checks["reference_date_filter_mismatch"] += bool(
                date
                and not params["dataCompraInicio"]
                <= date[:10]
                <= params["dataCompraFim"]
            )
    elif resource not in ("catalog", "pncp"):
        for row in envelope["resultado"]:
            unit = row.get(
                "unidadeOrgaoCodigoUnidade",
                row.get("uasg", row.get("co_uasg", row.get("codigoUasg"))),
            )
            checks["target_unit_filter_mismatch"] += (
                unit is not None and str(unit) != "153045"
            )
    for row in envelope.get("resultado", []) if isinstance(envelope, dict) else []:
        if resource in ("items", "results"):
            checks["target_purchase_id_filter_mismatch"] += str(
                row.get("idCompra")
            ) != str(params["codigo"])
# Verifica as contagens dos arquivos Parquet usando os metadados, sem carregar todas as linhas.
for resource, count in report["counts"].items():
    assert pq.ParquetFile(dest / f"{resource}.parquet").metadata.num_rows == count, (
        resource
    )
    checks["parquet_row_counts_verified"] += 1
if report["source_links"]:
    assert (
        pq.ParquetFile(dest / "source_links.parquet").metadata.num_rows
        == report["source_links"]
    )
    checks["parquet_row_counts_verified"] += 1
# A tabela analítica precisa ter o mesmo total de observações de preço indicado no relatório de
# preparação.
ready = json.load(open(root / "reports" / f"{run}-readiness.json"))
assert (
    pq.ParquetFile(dest / "target_price_observations.parquet").metadata.num_rows
    == ready["target_price_observations"]
)
checks["parquet_row_counts_verified"] += 1
# Confere se a paginação terminou e se a quantidade recebida corresponde à esperada quando
# informada.
c = sqlite3.connect(root / "state.sqlite")
checks["complete_queries"] = c.execute(
    "select count(*) from query_status where run_id=? and state='complete'", (run,)
).fetchone()[0]
checks["incomplete_queries"] = c.execute(
    "select count(*) from query_status where run_id=? and state!='complete'", (run,)
).fetchone()[0]
checks["query_count_mismatches"] = c.execute(
    "select count(*) from query_status where run_id=? and expected is not null and expected!=received",
    (run,),
).fetchone()[0]
assert checks["incomplete_queries"] == 0 and checks["query_count_mismatches"] == 0
assert (
    checks["target_unit_filter_mismatch"] == 0
    and checks["target_purchase_id_filter_mismatch"] == 0
)
# Registra o resultado da auditoria junto aos relatórios da própria execução.
result = {"run_id": run, "checks": dict(checks), "status": "verified"}
(root / "reports" / f"{run}-integrity.json").write_text(json.dumps(result, indent=2))
print(json.dumps(result))
