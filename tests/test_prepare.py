# Constrói tabelas pequenas para conferir as junções dos valores e a classificação das
# instituições.
import json
from datetime import date
from decimal import Decimal

import pyarrow.parquet as pq

from public_spending.config import Config
from public_spending.pipeline.normalize import normalize
from public_spending.pipeline.prepare import prepare, university_name
from public_spending.storage import Store


# Usa compras, itens e resultados controlados para testar a precisão da junção e o recorte
# institucional.
def test_precise_price_join_and_other_university_scope(tmp_path):
    store = Store(tmp_path)
    effective = {
        "start": "2023-01-01",
        "end": "2025-12-31",
        "keywords": [],
        "uasg": "153045",
    }
    store.db.execute(
        "INSERT INTO runs VALUES (?,?,?,?,?,?)",
        ("test", "start", "end", "complete", json.dumps(effective), "[]"),
    )
    resources = {
        "purchases": [{"idCompra": "p", "dataPublicacaoPncp": "2025-01-01"}],
        "items": [
            {
                "idCompra": "p",
                "idCompraItem": "i",
                "materialOuServico": "M",
                "codItemCatalogo": 42,
                "quantidade": 5,
                "unidadeMedida": "UNIDADE",
                "valorUnitarioEstimado": 10,
            }
        ],
        "results": [
            {
                "idCompra": "p",
                "idCompraItem": "i",
                "sequencialResultado": 1,
                "niFornecedor": "supplier",
                "quantidadeHomologada": 5,
                "valorUnitarioHomologado": 9,
                "situacaoCompraItemResultadoId": 1,
                "dataResultadoPncp": "2025-02-01",
            }
        ],
        "references": [
            {
                "idCompraItem": "i",
                "idCompra": "p",
                "niFornecedor": "supplier",
                "codigoUasg": "153045",
                "codigoOrgao": 26233,
                "nomeOrgao": "UNIVERSIDADE FEDERAL DO CEARA",
            },
            {
                "idCompraItem": "other",
                "idCompra": "other-p",
                "niFornecedor": "other-supplier",
                "codigoUasg": "150247",
                "codigoOrgao": 26232,
                "nomeOrgao": "UNIVERSIDADE FEDERAL DA BAHIA",
            },
            {
                "idCompraItem": "other-ufc",
                "idCompra": "other-ufc-p",
                "niFornecedor": "supplier",
                "codigoUasg": "999999",
                "codigoOrgao": 26233,
                "nomeOrgao": "UNIVERSIDADE FEDERAL DO CEARA",
            },
        ],
    }
    for r in resources["references"]:
        r.update(
            esfera="F",
            codigoItemCatalogo=42,
            quantidade=5,
            precoUnitario=9,
            nomeUnidadeFornecimento="UNIDADE",
            capacidadeUnidadeFornecimento=1,
            dataCompra="2025-02-01",
            dataResultado="2025-02-01",
        )
    for resource, rows in resources.items():
        _, path = store.save(
            resource,
            1,
            "https://official.test/" + resource,
            {},
            json.dumps({"resultado": rows, "totalPaginas": 1}).encode(),
        )
        store.pin("test", resource, 1, resource, path)
    config = Config(output=tmp_path, end=date(2025, 12, 31))
    report = normalize(config, "test")
    ready = prepare(config, report)
    assert report["counts"]["references"] == 3
    assert ready["material_items_with_positive_observed_price_in_period"] == 1
    assert ready["other_university_candidate_observations"] == 1
    assert ready["priced_items_with_other_university_candidates_same_catmat_year"] == 1
    assert ready["other_institution_candidate_observations"] == 1
    row = pq.read_table(
        tmp_path / "processed/test/target_price_observations.parquet"
    ).to_pylist()[0]
    assert row["observed_unit_price"] == Decimal(9)
    assert row["estimated_unit_price"] == Decimal(10)
    assert row["structured_unit_capacity"] == Decimal(1)
    assert row["other_university_candidates_same_catmat_year"] == 1
    assert row["price_raw_path"] != row["item_raw_path"]
    store.db.close()


def test_university_indicator_uses_official_organ_name():
    assert university_name("UNIVERSIDADE FEDERAL DO CEARA")
    assert not university_name("EMPRESA BRASILEIRA DE SERVIÇOS HOSPITALARES")
