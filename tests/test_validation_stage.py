import json
import zipfile
from decimal import Decimal
from pathlib import Path

import httpx
import pyarrow as pa
import pyarrow.parquet as pq
import pytest
from test_analysis import END, START, observation, reference, snapshot

from public_spending.analysis.enrichment import check_reference, enrich_pilot
from public_spending.analysis.mart import build_mart, observation_record
from public_spending.analysis.preparation import diagnose, partition, select_pilot
from public_spending.analysis.review_coverage import write_review_coverage
from public_spending.analysis.reviews import incorporate
from public_spending.analysis.run import analyze
from public_spending.analysis.tables import digest
from public_spending.clients.compras import Compras
from public_spending.clients.http import FetchError, HttpClient
from public_spending.config import Config
from public_spending.pipeline.prepare import records
from public_spending.storage import Store


def same_partition(prefix, wanted="development"):
    return next(
        prefix + str(n) for n in range(100) if partition(prefix + str(n)) == wanted
    )


# Prepara as tabelas locais que representam uma execução do piloto.
def pilot_mart(tmp_path):
    source = tmp_path / "source"
    snapshot(source)
    directory = source / "processed/test"
    target_rows, refs = [], []
    for year in ("2023", "2024", "2025"):
        target_rows.append(
            observation(
                observation_id="t" + year,
                purchase_id=same_partition("t" + year),
                item_id="item" + year,
                result_date=year + "-03-01",
                catalog_class="9999",
            )
        )
        for suffix, unit, scope in (
            ("a", "UNIDADE", "other"),
            ("b", "PAR", "other"),
            ("own", "UNIDADE", "26233"),
        ):
            refs.append(
                reference(
                    item_id=year + suffix,
                    purchase_id=same_partition(year + suffix),
                    purchase_date=year + "-03-02",
                    unit_original=unit,
                    institution_code=scope,
                )
            )
    pq.write_table(pa.Table.from_pylist(refs), directory / "references.parquet")
    dest = tmp_path / "mart"
    dest.mkdir()
    build_mart(directory, dest, target_rows, START, END, "153045", "26233")
    return dest


# Confere o recorte por ano e a inclusão de controles na seleção dirigida.
def test_directed_pilot_has_three_years_controls_and_no_price_ranking(tmp_path):
    dest = pilot_mart(tmp_path)
    selection, pairs = select_pilot(dest)
    assert {r["analysis_year"] for r in selection} == {"2023", "2024", "2025"}
    assert len(pairs) == 6  # Uma referência compatível e um controle por ano.
    observations = {
        r["observation_id"]: r for r in records(dest / "price_observations.parquet")
    }
    assert all(observations[r]["scope"] != "target_institution" for _, r in pairs)
    assert all(
        partition(observations[t]["purchase_id"])
        == partition(observations[r]["purchase_id"])
        for t, r in pairs
    )
    table = pq.read_table(dest / "price_observations.parquet")
    rows = table.to_pylist()
    for row in rows:
        row["price_original"] = Decimal("999999")
    pq.write_table(
        pa.Table.from_pylist(rows, schema=table.schema),
        dest / "price_observations.parquet",
    )
    assert select_pilot(dest)[1] == pairs
    diagnostic = diagnose(dest)
    assert diagnostic["counts"]["target"] == 3
    assert diagnostic["counts"]["reference"] == 9
    assert (
        sum(
            r["observation_count"]
            for r in records(dest / "coverage_diagnostic.parquet")
        )
        == 12
    )


def test_analysis_and_review_cover_all_targets_without_claiming_review(tmp_path):
    root, output = tmp_path / "source", tmp_path / "analysis"
    snapshot(root)
    result = analyze(root, "test", output, pilot_strategy="stratified")
    dest = Path(result["directory"])
    assert result["selected_target_observations"] == 1
    assert result["pilot_by_year"] == {"2025": 1}
    assert list(records(dest / "pilot_selection.parquet"))
    reviews = tmp_path / "reviews.json"
    reviews.write_text("[]")
    reviewed = incorporate(dest, reviews, tmp_path / "comparability")
    assert reviewed["coverage"]["target_observations"] == 2
    assert not reviewed["coverage"]["statistical_analysis_ready"]
    assert not any(
        k.startswith("unkn:") for k in reviewed["coverage"]["by_year_and_status"]
    )
    assert reviewed["coverage"]["false_acceptance_rate"] is None
    rows = list(records(Path(reviewed["directory"]) / "comparability_coverage.parquet"))
    assert {r["comparability_status"] for r in rows} <= {
        "ineligible",
        "selected_without_pair",
        "pending_documentary_review",
    }
    assert all(not json.loads(r["review_ids"]) for r in rows)


def test_coverage_does_not_call_automatic_rejection_documentary_rejection(tmp_path):
    source, dest = tmp_path / "source", tmp_path / "review"
    source.mkdir()
    dest.mkdir()
    rows = [
        {
            "observation_id": "t",
            "item_id": "i",
            "catmat": "1",
            "price_date": "2025-01-01",
            "price_type": "homologado",
            "eligible": True,
            "reasons": "[]",
        }
    ]
    pq.write_table(pa.Table.from_pylist(rows), source / "eligibility.parquet")
    pairs = [{"target_observation_id": "t", "pair_id": "p", "decision": "rejected"}]
    summary = write_review_coverage(source, dest, pairs, {})
    assert summary["status_counts"] == {"pending_documentary_review": 1}
    summary = write_review_coverage(
        source,
        dest,
        pairs,
        {
            "p": {
                "review_id": "review",
                "review_decision": "rejected",
                "review_method": "assisted",
            },
        },
    )
    assert summary["status_counts"] == {"rejected": 1}


# Prepara respostas oficiais de exemplo para verificar o enriquecimento da referência.
@pytest.fixture
def official_case():
    ref = observation_record(reference(), "reference", START, END, "153045", "26233")
    ref["observation_id"] = "r"
    item = {
        "idCompra": "ref-p",
        "idCompraItem": "ref",
        "codItemCatalogo": "42",
        "unidadeMedida": "UNIDADE",
    }
    result = {
        "idCompra": "ref-p",
        "idCompraItem": "ref",
        "niFornecedor": "other-supplier",
        "valorUnitarioHomologado": "90.000",
        "quantidadeHomologada": "5",
        "situacaoCompraItemResultadoId": 1,
        "dataResultadoPncp": "2025-03-02",
    }
    institution = {"codigoUasg": "other-uasg", "codigoOrgao": "other-code"}
    return ref, item, result, institution


# Confere até onde o resultado oficial sustenta a interpretação do preço.
def test_official_result_does_not_certify_price_semantics(official_case):
    ref, item, result, institution = official_case
    check = check_reference(ref, [item], [result], [institution], START, END)
    assert check["status"] == "official_result_recovered"
    assert check["numerical_price_equal"] and check["quantity_equal"]
    assert check["price_semantics_decision"] == "pending_documentary_review"
    result["valorUnitarioHomologado"] = "95"
    check = check_reference(ref, [item], [result], [institution], START, END)
    assert not check["numerical_price_equal"]
    assert check["status"] == "official_result_recovered"


@pytest.mark.parametrize(
    "field,value,issue",
    [
        ("niFornecedor", "other", "result_missing_or_ambiguous"),
        ("idCompra", "other", "result_missing_or_ambiguous"),
        ("situacaoCompraItemResultadoId", 2, "cancelled_or_inactive_result"),
        ("dataCancelamentoPncp", "2025-01-01", "cancelled_or_inactive_result"),
        ("dataResultadoPncp", "2025-99-99", "official_date_outside_stratum"),
        ("dataResultadoPncp", "2024-03-02", "official_date_outside_stratum"),
        ("valorUnitarioHomologado", "NaN", "invalid_price_or_quantity"),
        ("moedaEstrangeiraId", 1, "foreign_currency_result"),
    ],
)
def test_official_identity_status_currency_and_date_conflicts(
    official_case, field, value, issue
):
    ref, item, result, institution = official_case
    result[field] = value
    check = check_reference(ref, [item], [result], [institution], START, END)
    assert check["status"] == "needs_review" and issue in check["issues"]


def test_official_ambiguity_and_institution_conflict(official_case):
    ref, item, result, institution = official_case
    institution["codigoOrgao"] = "26233"
    check = check_reference(
        ref, [item], [result, dict(result)], [institution], START, END
    )
    assert "result_missing_or_ambiguous" in check["issues"]
    assert "institution_code_conflict" in check["issues"]


def test_compras_offline_never_sends_request_and_reuses_cache(tmp_path):
    config = Config(rate=1e12, retries=0)

    def handler(request):
        raise AssertionError("Offline não pode acessar rede")

    http = HttpClient(config, httpx.MockTransport(handler))
    store = Store(tmp_path)
    client = Compras(http, store, offline=True)
    with pytest.raises(FetchError, match="offline"):
        client.rows("items", {"codigo": "p"})
    from public_spending.clients.compras import BASE, ROUTES

    params = {"codigo": "p"}
    query = store.query_id("items", BASE + ROUTES["items"], params, "default")
    store.save(
        query,
        1,
        BASE + ROUTES["items"],
        params,
        b'{"resultado":[],"totalRegistros":0,"totalPaginas":1}',
    )
    assert client.rows("items", params) == []
    http.close()
    store.db.close()


def test_enrichment_preserves_source_and_replays_without_network(tmp_path, monkeypatch):
    root = tmp_path / "source"
    snapshot(root)
    analysis = analyze(root, "test", tmp_path / "analysis")
    source = Path(analysis["directory"])
    before = {p: digest(p) for p in source.iterdir()}
    calls = []

    def handler(request):
        calls.append(str(request.url))
        return httpx.Response(
            200, json={"resultado": [], "totalRegistros": 0, "totalPaginas": 1}
        )

    monkeypatch.setattr(
        "public_spending.analysis.enrichment.HttpClient",
        lambda config: HttpClient(config, httpx.MockTransport(handler)),
    )
    output = tmp_path / "enrichment"
    config = Config(rate=1e12, retries=0)
    online = enrich_pilot(source, output, config)
    assert len(calls) == 3
    assert online["references_checked"] == 1
    assert online["status_counts"] == {"needs_review": 1}
    offline = enrich_pilot(source, output, config, offline=True)
    assert len(calls) == 3
    assert offline["documents_sha256"] == online["documents_sha256"]
    assert {p: digest(p) for p in source.iterdir()} == before
    assert offline["statistical_analysis_ready"] is False
    (source / "comparison_pairs.parquet").write_bytes(b"alterado")
    with pytest.raises(ValueError, match="alterada"):
        enrich_pilot(source, output, config)


def test_document_archive_and_official_control_are_verified(tmp_path, monkeypatch):
    import importlib

    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    module = importlib.import_module("collect_pilot_documents")
    assert module.document_url("12345678000199-1-000001/2025").endswith(
        "/12345678000199/compras/2025/1/arquivos"
    )
    with pytest.raises(ValueError, match="inválido"):
        module.document_url("12345678000199-1-../../2025")
    calls = []

    def handler(request):
        calls.append(str(request.url))
        return httpx.Response(200, content=b"%PDF-fixture")

    http = HttpClient(Config(rate=1e12), httpx.MockTransport(handler))
    archive = module.Archive(tmp_path, http, False)
    body, entry = archive.get("https://pncp.gov.br/test")
    assert body == b"%PDF-fixture"
    offline = module.Archive(tmp_path, http, True)
    assert offline.get("https://pncp.gov.br/test")[0] == body
    assert len(calls) == 1
    with pytest.raises(FetchError, match="offline"):
        offline.get("https://pncp.gov.br/missing")
    (tmp_path / entry["path"]).write_bytes(b"changed")
    with pytest.raises(ValueError, match="divergente"):
        offline.get("https://pncp.gov.br/test")
    http.close()


@pytest.mark.parametrize("document_status", [200, 204])
def test_document_collection_replays_and_verifier_detects_tampering(
    tmp_path, monkeypatch, document_status
):
    import importlib

    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    module = importlib.import_module("collect_pilot_documents")
    verifier = importlib.import_module("verify_validation")
    root = tmp_path / "source"
    snapshot(root)
    result_path = root / "processed/test/results.parquet"
    rows = list(records(result_path))
    rows[0]["pncp_control"] = "12345678000199-1-000001/2025"
    pq.write_table(pa.Table.from_pylist(rows), result_path)
    analysis = analyze(root, "test", tmp_path / "analysis")
    source = Path(analysis["directory"])
    empty = httpx.MockTransport(
        lambda request: httpx.Response(
            200, json={"resultado": [], "totalRegistros": 0, "totalPaginas": 1}
        )
    )
    config = Config(rate=1e12, retries=0)
    monkeypatch.setattr(
        "public_spending.analysis.enrichment.HttpClient",
        lambda config: HttpClient(config, empty),
    )
    enrichment = enrich_pilot(source, tmp_path / "enrichment", config)
    calls = []

    def handler(request):
        calls.append(str(request.url))
        if request.url.path.endswith("/arquivos"):
            return httpx.Response(
                200, json=[{"sequencialDocumento": 1, "titulo": "Documento de teste"}]
            )
        return httpx.Response(
            document_status,
            content=b"%PDF-synthetic-test" if document_status == 200 else b"",
        )

    monkeypatch.setattr(
        module,
        "HttpClient",
        lambda config: HttpClient(Config(rate=1e12), httpx.MockTransport(handler)),
    )
    output = tmp_path / "documents"
    online = module.collect(source, Path(enrichment["directory"]), output, 0, False)
    assert online["documents_preserved"] == (1 if document_status == 200 else 0)
    assert len(calls) == 2
    offline = module.collect(source, Path(enrichment["directory"]), output, 0, True)
    assert len(calls) == 2
    assert verifier.verify(Path(offline["directory"]))["status"] == "verified"
    inspector = importlib.import_module("check_document_archives")
    content = inspector.check(Path(offline["directory"]), tmp_path / "document-checks")
    assert content["documents_checked"] == online["documents_preserved"]
    assert not content["statistical_analysis_ready"]
    assert verifier.verify(Path(content["directory"]))["status"] == "verified"
    if document_status == 200:
        document = next(
            records(Path(offline["directory"]) / "document_inventory.parquet")
        )
        damaged = Path(document["path"])
    else:
        damaged = Path(next(iter(offline["documents_sha256"])))
    damaged.write_bytes(b"changed")
    with pytest.raises(ValueError, match="alterado"):
        verifier.verify(Path(offline["directory"]))


# Usa arquivos inválidos ou maiores que o limite para exercitar a inspeção de anexos.
def test_archive_crc_corruption_and_size_limit(tmp_path, monkeypatch):
    import importlib

    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    inspector = importlib.import_module("check_document_archives")
    path = tmp_path / "document.zip"
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_STORED) as archive:
        archive.writestr("../outside.txt", b"original-content")
    result = inspector.inspect(path, 1024)
    assert result["format_check"] == "zip_crc_verified"
    assert result["contained_files"][0]["name"] == "../outside.txt"
    assert not (tmp_path.parent / "outside.txt").exists()
    assert (
        inspector.inspect(path, 1)["format_check"] == "zip_size_limit_requires_review"
    )
    path.write_bytes(
        path.read_bytes().replace(b"original-content", b"modified-content")
    )
    assert inspector.inspect(path, 1024)["format_check"] == "zip_crc_failed"
    path.write_bytes(b"PK\x03\x04truncated")
    assert inspector.inspect(path, 1024)["format_check"] == "zip_unreadable"


def test_pdf_markers_and_unknown_formats_are_partial_checks(tmp_path, monkeypatch):
    import importlib

    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    inspector = importlib.import_module("check_document_archives")
    path = tmp_path / "document.bin"
    path.write_bytes(b"%PDF-1.7\ntruncated")
    assert inspector.inspect(path, 1024)["format_check"] == "pdf_end_marker_missing"
    path.write_bytes(b"%PDF-1.7\nsynthetic-test\n%%EOF")
    assert inspector.inspect(path, 1024)["format_check"] == "pdf_markers_present"
    path.write_bytes(b"other format")
    assert (
        inspector.inspect(path, 1024)["format_check"] == "manual_format_check_required"
    )
    for signature, kind in ((b"7z\xbc\xaf\x27\x1c", "7z"), (b"Rar!\x1a\x07", "rar")):
        path.write_bytes(signature)
        result = inspector.inspect(path, 1024)
        assert result["format"] == kind
        assert result["format_check"] == "manual_format_check_required"
