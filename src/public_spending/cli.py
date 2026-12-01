"""CLI operacional; sample nunca declara período integral concluído."""

import argparse
import json
import logging
from pathlib import Path

from public_spending.analysis.consolidation import consolidate
from public_spending.analysis.enrichment import enrich_pilot
from public_spending.analysis.exploration import explore
from public_spending.analysis.legacy import recover_legacy
from public_spending.analysis.reviews import incorporate
from public_spending.analysis.run import analyze
from public_spending.analysis.triage import run_triage
from public_spending.clients.compras import Compras
from public_spending.clients.http import HttpClient
from public_spending.config import Config
from public_spending.pipeline.collect import collect, verify
from public_spending.pipeline.normalize import normalize
from public_spending.pipeline.prepare import prepare
from public_spending.pipeline.transparency import collect_transparency
from public_spending.storage import Store


def main() -> None:
    # Configura o comando public-spending e as opções compartilhadas entre coleta, preparação e
    # análise.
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
            "review",
            "enrich-pilot",
            "enrich-legacy",
            "consolidate",
            "explore",
            "triage",
        ],
    )
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="Reconsultar e preservar versões anteriores",
    )
    parser.add_argument("--run-id", help="Normalizar/reportar uma execução específica")
    parser.add_argument("--analysis-output", type=Path, default=Path("data/analysis"))
    parser.add_argument("--analysis-directory", type=Path)
    parser.add_argument("--stage2-directory", type=Path)
    parser.add_argument("--consolidated-directory", type=Path)
    parser.add_argument("--portal-directory", type=Path)
    parser.add_argument("--triage-output", type=Path, default=Path("data/triage"))
    parser.add_argument(
        "--exploration-output", type=Path, default=Path("data/exploration")
    )
    parser.add_argument("--exploration-categories", type=int, default=6)
    parser.add_argument(
        "--consolidation-output", type=Path, default=Path("data/consolidated")
    )
    parser.add_argument("--reviews", type=Path)
    parser.add_argument("--enrichment-directory", type=Path)
    parser.add_argument("--documents-directory", type=Path)
    parser.add_argument("--legacy-output", type=Path, default=Path("data/legacy"))
    parser.add_argument("--legacy-limit", type=int, default=0)
    parser.add_argument(
        "--enrichment-output", type=Path, default=Path("data/enrichment")
    )
    parser.add_argument(
        "--enrichment-limit",
        type=int,
        default=0,
        help="Máximo de referências; zero consulta todas",
    )
    parser.add_argument(
        "--review-output", type=Path, default=Path("data/comparability")
    )
    parser.add_argument("--portal-output", type=Path, default=Path("data/portal"))
    parser.add_argument(
        "--offline",
        action="store_true",
        help="Usar somente cache de portal, enrich-pilot ou enrich-legacy",
    )
    parser.add_argument(
        "--pilot-limit", type=int, default=5, help="Máximo de CATMATs no piloto"
    )
    parser.add_argument(
        "--pilot-strategy", choices=["informatics", "stratified"], default="informatics"
    )
    parser.add_argument("--pilot-per-stratum", type=int, default=1)
    parser.add_argument("--references-per-target", type=int, default=2)
    parser.add_argument(
        "--stage",
        choices=["all", "target"],
        default="all",
        help="Coletar todas as fontes ou somente compras/itens/resultados UFC",
    )
    args = parser.parse_args()
    # Só as etapas com cache de fontes aceitam o modo offline explícito.
    if args.offline and args.command not in {
        "portal",
        "enrich-pilot",
        "enrich-legacy",
        "consolidate",
        "explore",
        "triage",
    }:
        parser.error(
            "--offline é uma opção de portal, enrich-pilot, enrich-legacy, consolidate, explore ou triage"
        )
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    # As etapas abaixo trabalham sobre conjuntos locais e gravam seus resultados em pastas
    # próprias.
    if args.command == "triage":
        if not args.consolidated_directory or not args.portal_directory or args.refresh:
            parser.error(
                "triage exige --consolidated-directory e --portal-directory, sem --refresh"
            )
        try:
            result = run_triage(
                args.consolidated_directory, args.portal_directory, args.triage_output
            )
        except (ValueError, FileNotFoundError, KeyError, TypeError) as exc:
            parser.error(str(exc))
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return
    if args.command == "explore":
        if not args.consolidated_directory or args.refresh:
            parser.error("explore exige --consolidated-directory, sem --refresh")
        try:
            result = explore(
                args.consolidated_directory,
                args.exploration_output,
                enrichment=args.enrichment_directory,
                category_limit=args.exploration_categories,
            )
        except (ValueError, FileNotFoundError, KeyError, TypeError) as exc:
            parser.error(str(exc))
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return
    if args.command == "consolidate":
        if not args.analysis_directory or not args.stage2_directory or args.refresh:
            parser.error(
                "consolidate exige --analysis-directory e --stage2-directory, sem --refresh"
            )
        try:
            result = consolidate(
                args.analysis_directory,
                args.stage2_directory,
                args.consolidation_output,
            )
        except (ValueError, FileNotFoundError, KeyError, TypeError) as exc:
            parser.error(str(exc))
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return
    if args.command == "review":
        if not args.analysis_directory or not args.reviews or args.refresh:
            parser.error("review exige --analysis-directory e --reviews, sem --refresh")
        try:
            result = incorporate(
                args.analysis_directory, args.reviews, args.review_output
            )
        except (ValueError, FileNotFoundError, KeyError, TypeError) as exc:
            parser.error(str(exc))
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return
    # Carrega as definições de ambiente para as etapas que dependem da configuração da coleta.
    config = Config.from_env()
    if args.command == "enrich-legacy":
        if (
            not all(
                (
                    args.analysis_directory,
                    args.enrichment_directory,
                    args.documents_directory,
                )
            )
            or args.refresh
        ):
            parser.error(
                "enrich-legacy exige --analysis-directory, --enrichment-directory e --documents-directory, sem --refresh"
            )
        try:
            result = recover_legacy(
                args.analysis_directory,
                args.enrichment_directory,
                args.documents_directory,
                args.legacy_output,
                config,
                limit=args.legacy_limit,
                offline=args.offline,
            )
        except (ValueError, FileNotFoundError, KeyError, TypeError) as exc:
            parser.error(str(exc))
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return
    if args.command == "enrich-pilot":
        if not args.analysis_directory or args.refresh:
            parser.error("enrich-pilot exige --analysis-directory, sem --refresh")
        try:
            result = enrich_pilot(
                args.analysis_directory,
                args.enrichment_output,
                config,
                limit=args.enrichment_limit,
                offline=args.offline,
            )
        except (ValueError, FileNotFoundError, KeyError, TypeError) as exc:
            parser.error(str(exc))
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return
    # A coleta complementar do Portal fica vinculada a uma execução já identificada da UFC.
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
    # A análise parte da extração indicada e usa os limites e a estratégia escolhidos para o
    # piloto.
    if args.command == "analyze":
        if not args.run_id:
            parser.error("analyze exige --run-id para fixar o snapshot de entrada")
        if args.refresh:
            parser.error("analyze é offline e não aceita --refresh")
        try:
            result = analyze(
                config.output,
                args.run_id,
                args.analysis_output,
                args.pilot_limit,
                pilot_strategy=args.pilot_strategy,
                pilot_per_stratum=args.pilot_per_stratum,
                references_per_target=args.references_per_target,
            )
        except (ValueError, FileNotFoundError) as exc:
            parser.error(str(exc))
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return
    # Confirma a identidade da unidade compradora antes de uma coleta real e encerra os recursos
    # abertos.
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
    # Coleta uma amostra ou toda a execução solicitada. Os demais comandos finais reaproveitam uma
    # coleta existente.
    if args.command in ("sample", "collect"):
        try:
            run_id = collect(config, args.command == "sample", args.refresh, args.stage)
        except (RuntimeError, ValueError):
            report = normalize(config)
            print(json.dumps(report, indent=2, ensure_ascii=False))
            raise SystemExit(1) from None
    else:
        run_id = args.run_id
    # Normaliza o bruto e prepara as junções e métricas de cobertura para as próximas etapas.
    report = normalize(config, run_id)
    prepare(config, report)
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
