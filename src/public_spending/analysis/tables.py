"""Schémas, escrita em lotes e identificação dos artefatos analíticos."""

import hashlib
import json
from collections.abc import Iterable
from itertools import islice
from pathlib import Path
from typing import Any

import pyarrow as pa
import pyarrow.parquet as pq

# As listas abaixo definem os tipos das colunas compartilhados pelas tabelas analíticas.
DECIMALS = {
    "observed_unit_price",
    "reference_unit_price",
    "quantity",
    "target_price",
    "reference_price",
    "target_quantity",
    "reference_quantity",
    "price_original",
    "price_normalized",
    "quantity_normalized",
    "price_min",
    "price_q1",
    "price_median",
    "price_q3",
    "price_max",
    "total_original",
    "ranking_value",
}


BOOLEANS = {
    "selected",
    "eligible",
    "comparison_eligible",
    "baseline_university_candidate",
    "benchmark_validated",
    "numerical_price_equal",
    "item_detail_present",
    "quantity_equal",
    "date_equal",
    "unit_text_equal",
}
INTEGERS = {
    "included_count",
    "comparison_count",
    "described_count",
    "matched_university_count",
    "target_count",
    "reference_count",
    "university_count",
    "university_institutions",
    "pair_count",
    "released_pairs",
    "reviewed_pair_count",
    "observation_count",
    "distinct_items",
    "distinct_purchases",
    "distinct_institutions",
    "distinct_suppliers",
    "missing_supplier_count",
    "csv_line",
    "value_rank",
    "header_csv_line",
    "evidence_count",
    "ranked_evidence_count",
    "portal_linked_records",
    "same_price_type_university_candidates",
    "same_price_type_federal_candidates",
    "same_price_type_hospital_candidates",
    "other_price_type_university_candidates",
    "other_price_type_federal_candidates",
    "other_price_type_hospital_candidates",
}


ELIGIBILITY_FIELDS = (
    "observation_id",
    "role",
    "item_id",
    "purchase_id",
    "catmat",
    "catalog_class",
    "catalog_group",
    "price_type",
    "price_date",
    "currency",
    "observed_unit_price",
    "reference_unit_price",
    "quantity",
    "unit_original",
    "status_source",
    "eligible",
    "reasons",
    "scope",
    "institution_criterion",
    "institution_code",
    "institution_name",
    "uasg",
    "supplier_id",
    "item_raw_path",
    "price_raw_path",
    "source_url",
    "source_key",
    "origins",
    "rule_version",
)


ATTRIBUTE_FIELDS = (
    "observation_id",
    "role",
    "item_id",
    "catmat",
    "description_original",
    "search_text",
    "brand_field_original",
    "attribute_evidence",
    "unit_original",
    "normalized_unit",
    "origins",
    "rule_version",
)


CONVERSION_FIELDS = (
    "observation_id",
    "unit_original",
    "base_unit",
    "packaging",
    "evidence",
    "price_before",
    "quantity_before",
    "factor",
    "price_after",
    "quantity_after",
    "decimal_policy",
    "rule_version",
)


PAIR_FIELDS = (
    "pair_id",
    "target_observation_id",
    "reference_observation_id",
    "target_item_id",
    "reference_item_id",
    "target_purchase_id",
    "reference_purchase_id",
    "catmat",
    "scope",
    "institution_criterion",
    "institution_code",
    "institution_name",
    "reference_uasg",
    "target_supplier_id",
    "reference_supplier_id",
    "target_date",
    "reference_date",
    "target_price_type",
    "reference_price_type",
    "target_price",
    "reference_price",
    "target_quantity",
    "reference_quantity",
    "target_unit",
    "reference_unit",
    "target_attributes",
    "reference_attributes",
    "target_origins",
    "reference_origins",
    "decision",
    "reasons",
    "decision_method",
    "rule_version",
)


# Calcula a impressão digital do arquivo para conferência de integridade.
def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


# Gera um identificador estável a partir das partes da chave na ordem recebida.
def identifier(*parts: Any) -> str:
    return hashlib.sha256(
        json.dumps(parts, default=str, ensure_ascii=False).encode()
    ).hexdigest()


def write_rows(
    path: Path, rows: Iterable[dict[str, Any]], fields: tuple[str, ...]
) -> None:
    # O esquema explícito mantém os tipos corretos até quando a tabela fica vazia.
    schema = pa.schema(
        [
            (
                key,
                pa.decimal128(38, 8)
                if key in DECIMALS
                else pa.bool_()
                if key in BOOLEANS
                else pa.int64()
                if key in INTEGERS
                else pa.string(),
            )
            for key in fields
        ]
    )
    # Processa mil registros por vez e serializa as estruturas compostas em JSON.
    iterator = iter(rows)
    with pq.ParquetWriter(path, schema) as writer:
        while batch := list(islice(iterator, 1000)):
            clean = []
            for row in batch:
                record = {}
                for key in fields:
                    value = row.get(key)
                    if isinstance(value, (dict, list, tuple)):
                        value = json.dumps(
                            value, ensure_ascii=False, default=str, sort_keys=True
                        )
                    elif (
                        value is not None and key not in DECIMALS | BOOLEANS | INTEGERS
                    ):
                        value = str(value)
                    record[key] = value
                clean.append(record)
            writer.write_table(pa.Table.from_pylist(clean, schema=schema))


# Guarda os campos que permitem remontar o caminho da observação até a resposta original.
def provenance(row: dict[str, Any]) -> dict[str, Any]:
    return {
        key: row.get(key)
        for key in (
            "source",
            "resource",
            "source_key",
            "raw_path",
            "source_url",
            "query_id",
            "collected_at",
        )
    }
