"""CLI operacional; sample nunca declara período integral concluído."""

import argparse
import json
import logging
from pathlib import Path

from public_spending.analysis.run import analyze
from public_spending.clients.compras import Compras
from public_spending.clients.http import HttpClient
from public_spending.config import Config
from public_spending.pipeline.collect import collect, verify
from public_spending.pipeline.normalize import normalize
from public_spending.pipeline.prepare import prepare
from public_spending.pipeline.transparency import collect_transparency
from public_spending.storage import Store


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command",
        choices=[
            "check",
            "sample",
            "collect",
            "normalize",
            "report",
            "analyze",
            "portal",
        ],
    )
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="Reconsultar e preservar versões anteriores",
    )
    parser.add_argument("--run-id", help="Normalizar/reportar uma execução específica")
    parser.add_argument("--analysis-output", type=Path, default=Path("data/analysis"))
    parser.add_argument("--portal-output", type=Path, default=Path("data/portal"))
    parser.add_argument(
        "--offline",
        action="store_true",
        help="Reprocessar Portal usando apenas listagens e ZIPs preservados",
    )
    parser.add_argument(
        "--pilot-limit", type=int, default=5, help="Máximo de CATMATs no piloto"
    )
    parser.add_argument(
        "--stage",
        choices=["all", "target"],
        default="all",
        help="Coletar todas as fontes ou somente compras/itens/resultados UFC",
    )
    args = parser.parse_args()
    if args.offline and args.command != "portal":
        parser.error("--offline é uma opção do comando portal")
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    config = Config.from_env()
    if args.command == "portal":
        if not args.run_id or args.refresh:
            parser.error(
                "portal exige --run-id e reutiliza arquivos íntegros sem --refresh"
            )
        result = collect_transparency(
            config.output, args.run_id, args.portal_output, offline=args.offline
        )
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return
    if args.command == "analyze":
        if not args.run_id:
            parser.error("analyze exige --run-id para fixar o snapshot de entrada")
        if args.refresh:
            parser.error("analyze é offline e não aceita --refresh")
        try:
            result = analyze(
                config.output, args.run_id, args.analysis_output, args.pilot_limit
            )
        except (ValueError, FileNotFoundError) as exc:
            parser.error(str(exc))
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return
    if args.command == "check":
        store, http = Store(config.output), HttpClient(config)
        try:
            unit = verify(Compras(http, store, refresh=True), config)
            print(
                json.dumps(
                    {
                        "uasg": unit["codigoUasg"],
                        "name": unit["nomeUasg"],
                        "orgao": unit["codigoOrgao"],
                        "cnpj": unit["cnpjCpfOrgao"],
                        "compras": "connected",
                        "pncp": "checked during collection by official identity",
                        "transparency": "key_present_integration_pending"
                        if config.transparency_key
                        else "credential_missing_financial_stage_skipped",
                        "start": str(config.start),
                        "end": str(config.end),
                    },
                    ensure_ascii=False,
                )
            )
        finally:
            http.close()
            store.db.close()
        return
    if args.command in ("sample", "collect"):
        try:
            run_id = collect(config, args.command == "sample", args.refresh, args.stage)
        except (RuntimeError, ValueError):
            report = normalize(config)
            print(json.dumps(report, indent=2, ensure_ascii=False))
            raise SystemExit(1) from None
    else:
        run_id = args.run_id
    report = normalize(config, run_id)
    prepare(config, report)
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
