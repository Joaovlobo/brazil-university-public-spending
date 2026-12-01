"""Relatório de cobertura e amostra determinística, sem alegar revisão humana."""

import csv
import json
from pathlib import Path
from typing import Any


# Resume o universo analisado, a amostra selecionada e os motivos registrados pelas regras de
# qualidade.
def write_quality(
    dest: Path, summary: dict[str, Any], pairs: list[dict[str, Any]]
) -> None:
    # Sample each decision/reason/scope, independent of the observed price.
    selected: dict[str, dict[str, Any]] = {}
    strata: dict[tuple[str, str, str, str], list[dict[str, Any]]] = {}
    for pair in sorted(pairs, key=lambda p: p["pair_id"]):
        for reason in pair["reasons"]:
            key = pair["catmat"], pair["decision"], pair["scope"], reason
            strata.setdefault(key, []).append(pair)
    for group in strata.values():
        for pair in group[:2]:
            selected[pair["pair_id"]] = pair
    sample_fields = (
        "pair_id",
        "catmat",
        "scope",
        "decision",
        "reasons",
        "target_item_id",
        "reference_item_id",
        "target_attributes",
        "reference_attributes",
        "target_unit",
        "reference_unit",
        "target_origins",
        "reference_origins",
        "reviewer",
        "reviewed_at",
        "review_decision",
        "review_justification",
        "document_urls",
    )
    with (dest / "review_sample.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, sample_fields, extrasaction="ignore")
        writer.writeheader()
        for pair in selected.values():
            writer.writerow(
                {
                    k: json.dumps(v, ensure_ascii=False, default=str)
                    if isinstance(v, (dict, list))
                    else v
                    for k, v in pair.items()
                }
            )
    summary["review_sample_pairs"] = len(selected)
    lines = [
        "# Preparação e piloto de comparabilidade",
        "",
        f"Regras `{summary['rule_version']}`. Desenho retrospectivo por ano civil. Execução offline.",
        "",
        "## Cobertura",
        "",
        f"Universo: {summary['target_items']} itens e {summary['target_observations']} observações-alvo. "
        f"Elegibilidade básica: {summary['eligible_target_items']} itens, "
        f"{summary['eligible_target_observations']} observações. Elegibilidade não comprova equivalência.",
        "",
        "CATMATs do piloto: "
        + (", ".join(summary["pilot_catmats"]) or "nenhum com cobertura suficiente"),
        "",
        summary.get("pilot_selection_description")
        or "Seleção: classes 7010/7025, descrição iniciada por computador/notebook/monitor, "
        "ordenadas por itens elegíveis com candidatos universitários, contagens de candidatos e CATMAT. "
        "Os demais itens permanecem no universo; fora do piloto não significa rejeitado.",
        "",
        f"Destino dos {summary['baseline_university_candidate_items']} itens com candidatos universitários "
        "identificados na preparação da extração:",
        "",
        "| Estado | Itens |",
        "|---|---:|",
    ]
    lines += [
        f"| {key} | {value} |"
        for key, value in sorted(summary["baseline_university_candidate_fate"].items())
    ]
    lines += ["", "## Decisões por par", "", "| Estado | Pares |", "|---|---:|"]
    lines += [
        f"| {key} | {summary['pair_decisions'].get(key, 0)} |"
        for key in ("accepted", "rejected", "needs_review")
    ]
    lines += ["", "| Motivo | Pares (motivos se sobrepõem) |", "|---|---:|"]
    lines += [
        f"| {key} | {value} |" for key, value in sorted(summary["pair_reasons"].items())
    ]
    lines += [
        "",
        "## Regras e rastreabilidade",
        "",
        (
            "O piloto estratificado usa o mesmo ano e referências externas; inclui controles de "
            "unidade/apresentação quando disponíveis. "
            if summary.get("pilot_strategy") == "stratified"
            else "Pares incluem controles da própria instituição e de outros anos, sempre rejeitados. "
        )
        + "O conjunto externo exige esfera F e identidade cadastral; nome de universidade é um indicador "
        "sujeito a revisão. Hospitais/EBSERH ficam separados. Códigos PNCP não são usados como códigos cadastrais.",
        "",
        "CATMAT exato é candidatura. Tipos de preço distintos, descrições genéricas, campo marca ambíguo "
        "e condições de fornecimento sem comprovação ficam em needs_review. "
        "Nesta versão nenhum par é aprovado automaticamente. As decisões não usam proximidade de preço.",
        "",
        "Observações da mesma compra/item/fornecedor/tipo são deduplicadas no piloto com origens preservadas; "
        "conflitos são rejeitados. reference_purchase_id identifica dependência entre linhas da mesma compra.",
        "",
        "Conversões usam somente unidades explícitas ou conteúdo de embalagem documentado em campo. "
        "Capacidade zero/ausente continua desconhecida. A identidade UNIDADE→unit não afirma conteúdo de embalagem. "
        "Preços e quantidades derivados usam Decimal com precisão 50, serializados como texto; "
        "embalagens diferentes não são equiparadas pela conversão.",
        "",
        "As observações fora do universo material/CATMAT são preservadas com preço analítico indisponível; "
        "seus resultados continuam nas tabelas de aquisição. Não se usa preço estimado como observado.",
        "",
        "## Validação pendente",
        "",
        f"review_sample.csv contém {len(selected)} pares para revisão, até dois por CATMAT/decisão/"
        "escopo/motivo, escolhidos pelo hash do par. Pode haver sobreposição entre estratos. "
        "Não é uma amostra probabilística para estimar erro populacional.",
        "",
        "Nenhuma revisão humana ou documental foi realizada por este comando. "
        "Taxas de falsa aceitação/rejeição e limite mínimo de qualidade permanecem indisponíveis. "
        "Preencher revisor, decisão, justificativa e documentos na amostra, inclusive para rejeições. "
        "Os testes automatizados validam casos controlados e não substituem essa revisão.",
        "",
        "A condição de saída da etapa 2 permanece pendente de revisão documental e política de qualidade. "
        "Benchmarks, sinais de anomalia e expansão dependem dessa validação.",
        "",
        "coverage.json e target_coverage.parquet preservam os denominadores, lacunas e estratos "
        "por ano, classe, tipo de preço e situação. analysis_manifest.json fixa entrada, código, regras e hashes.",
        "",
    ]
    (dest / "matching_quality.md").write_text("\n".join(lines))
