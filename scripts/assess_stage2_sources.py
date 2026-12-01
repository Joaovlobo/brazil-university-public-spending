"""Conferência conservadora de fontes estruturadas para uma revisão primária.

Produz pendências, nunca aceitações automáticas. Decisões documentais requerem
anotações separadas após leitura das fontes. Congelar antes de comparar revisores.
"""

import argparse
import json
from decimal import Decimal, InvalidOperation
from pathlib import Path

from public_spending.analysis.tables import digest
from public_spending.clients.compras import BASE, ROUTES
from public_spending.storage import now

DIMENSIONS = ("identity", "product", "unit", "conditions", "price_semantics")


def evidence(obs: dict, root: Path) -> list[dict]:
    # Reúne o registro do alvo, a pesquisa de preços e as cópias oficiais recuperadas pelos
    # enriquecimentos.
    sources = list(obs.get("target_source_records", []))
    research = obs.get("research_source_record")
    if research:
        sources.append({**research, "resource": "references"})
    for family, cache in (
        ("modern_source_records", "enrichment"),
        ("legacy_source_records", "legacy"),
    ):
        for record in obs.get(family, {}).values():
            if record.get("_raw_path"):
                sources.append(
                    {
                        "record": record,
                        "resource": record["_resource"],
                        "path": str(
                            root / "data" / cache / "cache" / record["_raw_path"]
                        ),
                        "source_url": BASE + ROUTES[record["_resource"]],
                    }
                )
    results = []
    # Agrupa campos que o revisor pode localizar na resposta original para cada dimensão.
    fields = {
        "identity": (
            "idCompra",
            "idCompraItem",
            "id_compra",
            "id_compra_item",
            "niFornecedor",
            "codFornecedor",
            "cnpj_fornecedor",
            "codigoUasg",
            "codigoOrgao",
        ),
        "product": (
            "descricaodetalhada",
            "descricaoDetalhadaItem",
            "descricao_item",
            "nome_material",
            "marca",
        ),
        "unit": (
            "unidadeMedida",
            "unidade",
            "nomeUnidadeFornecimento",
            "capacidadeUnidadeFornecimento",
        ),
        "price_semantics": (
            "valorUnitarioHomologado",
            "quantidadeHomologada",
            "dataResultadoPncp",
            "situacaoCompraItemResultadoId",
            "dataCancelamentoPncp",
            "precoUnitario",
            "quantidade",
            "dataResultado",
            "valor_homologado_item",
        ),
    }
    # Confere que o recorte do pacote corresponde a um registro no JSON preservado antes de
    # citá-lo.
    for source in sources:
        path = Path(source["path"])
        document = json.loads(path.read_text(), parse_float=Decimal)
        rows = document.get("resultado", [])
        record = source["record"]
        clean = {k: v for k, v in record.items() if not k.startswith("_")}

        # O pacote pode guardar decimais como texto. A igualdade é verificada sem converter para
        # ponto flutuante.
        def same(original: object, normalized: object) -> bool:
            if isinstance(original, Decimal) and isinstance(normalized, str):
                try:
                    return original == Decimal(normalized)
                except InvalidOperation:
                    return False
            return original == normalized

        if not any(all(same(row.get(k), v) for k, v in clean.items()) for row in rows):
            raise ValueError(f"Registro do pacote difere do original: {path}")
        # Registra a localização dos campos e o hash do arquivo que sustenta o trecho citado.
        for dimension, keys in fields.items():
            selected = {k: record[k] for k in keys if k in record}
            if selected:
                results.append(
                    {
                        "observation_id": obs["observation_id"],
                        "dimension": dimension,
                        "path": str(path.resolve()),
                        "sha256": digest(path),
                        "source_url": source["source_url"],
                        "locator": f"resultado: item {obs['item_id']}; campos {', '.join(selected)}",
                        "excerpt": json.dumps(selected, ensure_ascii=False),
                    }
                )
    return results


def assess(packet: Path, cases_path: Path | None = None) -> list[dict]:
    # Verifica a integridade dos arquivos do pacote antes de montar os pareceres.
    manifest = json.loads((packet / "packet_manifest.json").read_text())
    for name, checksum in manifest["outputs_sha256"].items():
        if digest(packet / name) != checksum:
            raise ValueError("Pacote alterado")
    observations = json.loads((packet / "observations.json").read_text())
    cases = json.loads((cases_path or packet / "evaluation_cases.json").read_text())
    root = Path(__file__).resolve().parents[1]
    proofs = {
        oid: evidence(observations[oid], root)
        for pair in cases
        for oid in (pair["target_observation_id"], pair["reference_observation_id"])
    }
    reviews = []
    # Para cada par, registra o que foi localizado nos dois lados e o que ainda exige conferência
    # documental.
    for pair in cases:
        assessments = {}
        for side in ("target", "reference"):
            obs = observations[pair[side + "_observation_id"]]
            assessments[side] = {
                dimension: {
                    "status": "insufficient",
                    "justification": {
                        "identity": "Identificadores preservados; suficiência depende da conferência conjunta de compra, item, fornecedor e cadastro.",
                        "product": "Descrição estruturada preservada; especificação efetivamente contratada e atributos essenciais não demonstrados nesta conferência.",
                        "unit": f"Unidade original: {obs['unit_original']}; apresentação e correspondência entre as duas fontes ainda precisam ser demonstradas.",
                        "conditions": "Condições relevantes ao fornecimento não demonstradas nesta conferência estruturada.",
                        "price_semantics": "Valor e tipo originais preservados; conferir evento, resultado ativo, quantidade e data sem inferir equivalência apenas de valores coincidentes.",
                    }[dimension],
                    "missing_criteria": [dimension],
                    "evidence": [
                        e
                        for e in proofs[obs["observation_id"]]
                        if e["dimension"] == dimension
                    ],
                }
                for dimension in DIMENSIONS
            }
        reviews.append(
            {
                **pair,
                "decision": "insufficient_evidence",
                "reason_codes": ["insufficient_evidence"],
                "justification": "A conferência estruturada não demonstra todas as dimensões obrigatórias. Não implica inexistência de documentação adicional.",
                "reviewer_id": "primary-automated-stage2",
                "method": "automated",
                "reviewed_at": now(),
                "dimension_assessments": assessments,
                "evidence": proofs[pair["target_observation_id"]]
                + proofs[pair["reference_observation_id"]],
                "next_evidence": "Especificação/proposta vinculada ao item e fornecedor, apresentação, condições e prova do evento de preço para ambos os membros.",
            }
        )
    return reviews


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packet", type=Path)
    parser.add_argument("--cases", type=Path)
    args = parser.parse_args()
    print(
        json.dumps(
            assess(args.packet.resolve(), args.cases), ensure_ascii=False, indent=2
        )
    )
