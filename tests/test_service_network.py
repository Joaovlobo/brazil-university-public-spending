import json

from public_spending.analysis.service_network import build_rows, counts


def test_network_requires_contract_header_from_same_archive_and_valid_cnpj():
    items, records, links = [], [], []
    cnpj = "07.272.636/0001-31"
    for contract, supplier, header_archive in (
        ("1", cnpj, "202401.zip"),
        ("2", cnpj, "202402.zip"),
        ("3", "12345678901", "202401.zip"),
        ("4", "07.272.636/0001-30", "202401.zip"),
    ):
        key = {"purchase_id": "compra", "item_id": f"item{contract}"}
        common = {
            "dataset": "compras",
            "uasg": "153045",
            "contract_number": contract,
        }
        records.append(
            {
                **common,
                "resource": "COMPRAS",
                "raw_path": header_archive,
                "member": "202401_Compras.csv",
                "csv_line": 2,
                "supplier_id": supplier,
                "original_fields": json.dumps(
                    {
                        "Nome Contratado": "Fornecedor",
                        "Data Assinatura Contrato": "01/01/2024",
                        "Valor Final Compra": "1.234,5600",
                    }
                ),
            }
        )
        items.append(
            {
                **key,
                "uasg": "153045",
                "material_or_service": "S",
                "catalog_code": "100",
                "original_fields": '{"descricaoResumida": "Serviço"}',
            }
        )
        for line in (6, 4):
            record_id = f"{contract}-{line}"
            records.append(
                {
                    **common,
                    **key,
                    "portal_record_id": record_id,
                    "resource": "ITEMCOMPRA",
                    "raw_path": "202401.zip",
                    "description_original": "Serviço de manutenção",
                    "source_url": "https://portaldatransparencia.gov.br/download-de-dados/compras/202401",
                    "member": "202401_ItemCompra.csv",
                    "csv_line": line,
                }
            )
            links.append(
                {
                    **key,
                    "portal_record_id": record_id,
                    "dataset": "compras",
                    "link_status": "exact_item_and_purchase",
                }
            )
    rows = build_rows(
        items, records, links, uasg="153045", start="2024-01-01", end="2024-12-31"
    )
    assert [(row["contract"], row["itemLine"], row["cnpj"]) for row in rows] == [
        ("1", 4, "07272636000131"),
    ]
    assert rows[0]["contractValueCents"] == 123456
    assert counts(rows) == {
        "service_contracts": 1,
        "service_suppliers": 1,
        "service_groups": 1,
        "service_items": 1,
    }
