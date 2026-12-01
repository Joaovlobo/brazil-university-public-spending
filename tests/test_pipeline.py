# Testa a coleta com respostas controladas para reproduzir paginação, falhas e retomadas em
# disco.
import json
from datetime import date
from decimal import Decimal

import httpx
import pytest

from public_spending.clients.compras import Compras
from public_spending.clients.http import FetchError, HttpClient, retry_after
from public_spending.config import Config
from public_spending.pipeline.collect import windows
from public_spending.pipeline.normalize import canonical
from public_spending.pipeline.validate import decimal_value, iso_date
from public_spending.storage import Store


@pytest.mark.parametrize(
    "value", ["broken", "", "1,23", "-1", "NaN", "Infinity", True, "0.000000001"]
)
def test_invalid_decimal(value):
    with pytest.raises(ValueError):
        decimal_value(value)


def test_zero_null_and_precision():
    assert decimal_value(None) is None
    assert decimal_value("0") == Decimal(0)
    assert decimal_value("12.12345678") == Decimal("12.12345678")
    assert iso_date("2025-01-01T10:00:00") == "2025-01-01T10:00:00"
    assert iso_date("2025-01-01T10:00:00Z").endswith("+00:00")


def test_windows_cover_leap_year():
    spans = list(windows(date(2023, 1, 1), date(2026, 11, 9)))
    assert spans[0][0] == "2023-01-01"
    assert spans[-1][1] == "2026-11-09"
    for i, (start, end) in enumerate(spans):
        assert (date.fromisoformat(end) - date.fromisoformat(start)).days <= 364
        if i:
            assert (
                date.fromisoformat(start) - date.fromisoformat(spans[i - 1][1])
            ).days == 1


# Compara uma leitura inicial, uma retomada pelo cache e uma atualização que busca páginas
# novamente.
def test_checkpoint_resume_and_refresh(tmp_path):
    config = Config(output=tmp_path, rate=1e12, retries=0)
    calls = []
    fail_second = True
    version = "old"

    def handler(request):
        page = int(request.url.params["pagina"])
        calls.append(page)
        if page == 2 and fail_second:
            return httpx.Response(503)
        return httpx.Response(
            200,
            json={
                "resultado": [{"idCompra": str(page), "v": version}],
                "totalPaginas": 2,
            },
        )

    http = HttpClient(config, httpx.MockTransport(handler))
    store = Store(tmp_path)
    client = Compras(http, store)
    with pytest.raises(FetchError):
        client.rows("purchases", {})
    fail_second = False
    rows = client.rows("purchases", {})
    assert len(rows) == 2
    assert calls == [1, 2, 2]
    assert client.rows("purchases", {}) == rows
    assert calls == [1, 2, 2]
    version = "new"
    Compras(http, store, refresh=True).rows("purchases", {})
    assert store.db.execute("SELECT count(*) FROM versions").fetchone()[0] == 4
    http.close()
    store.db.close()


def test_retry_and_definitive_error(tmp_path, monkeypatch):
    monkeypatch.setattr("public_spending.clients.http.time.sleep", lambda _: None)
    statuses = [429, 503, 200]

    def handler(request):
        return httpx.Response(
            statuses.pop(0), headers={"Retry-After": "1"}, json={"ok": True}
        )

    client = HttpClient(Config(output=tmp_path), httpx.MockTransport(handler))
    assert json.loads(client.get("https://example.test", {})) == {"ok": True}
    statuses[:] = [400, 200]
    with pytest.raises(FetchError):
        client.get("https://example.test", {})
    assert statuses == [200]
    assert retry_after("2") == 2
    assert retry_after("bad") == 0
    client.close()


def test_ambiguous_legacy_prices_and_services():
    r = canonical(
        "legacy_items",
        {"valor_estimado": 100, "codigo_item_servico": 3697, "quantidade": 10},
    )
    assert r["estimated_unit_price"] is None
    assert r["estimated_total"] is None
    assert r["catmat"] is None
    r = canonical(
        "results",
        {
            "valorUnitarioHomologado": 2,
            "valorTotalHomologado": 20,
            "quantidadeHomologada": 10,
        },
    )
    assert r["homologated_unit_price"] == 2
    assert r["estimated_unit_price"] is None


def test_bad_pagination_fails(tmp_path):
    client = HttpClient(
        Config(output=tmp_path, rate=1e12),
        httpx.MockTransport(
            lambda _: httpx.Response(
                200, json={"resultado": [{"a": 1}], "totalPaginas": 2}
            )
        ),
    )
    store = Store(tmp_path)
    with pytest.raises(ValueError, match="repetida"):
        Compras(client, store).rows("purchases", {})
    with pytest.raises(ValueError, match="truncada"):
        Compras(client, store).rows("items", {})
    client.close()
    store.db.close()


def test_normalization_realistic_quality_and_origin(tmp_path):
    from public_spending.pipeline.normalize import normalize

    store = Store(tmp_path)
    config = {"start": "2025-01-01", "end": "2025-12-31", "keywords": ["monitor"]}
    store.db.execute(
        "INSERT INTO runs VALUES (?,?,?,?,?,?)",
        ("test", "2026-01-01", "2026-01-01", "partial", json.dumps(config), "[]"),
    )
    body = b'{"resultado":[{"idCompraItem":"a","materialOuServico":"M","codItemCatalogo":1,"quantidade":2,"valorUnitarioEstimado":1.23456789,"unidadeMedida":"UN"},{"idCompraItem":"b","quantidade":null,"valorUnitarioEstimado":"malformed"},{"idCompraItem":"c","quantidade":null}],"totalPaginas":1}'
    _, path = store.save("query", 1, "https://official.test/items", {}, body)
    store.pin("test", "query", 1, "items", path)
    report = normalize(Config(output=tmp_path), "test")
    assert report["counts"]["items"] == 2
    assert report["rejected"] == 1
    assert report["incomplete"] == 1
    import pyarrow.parquet as pq

    rows = pq.read_table(tmp_path / "processed/test/items.parquet").to_pylist()
    assert rows[0]["estimated_unit_price"] == Decimal("1.23456789")
    assert rows[0]["raw_path"] == path
    # Re-normalizing the run after a refresh must use the historical pinned bytes.
    store.save(
        "query",
        1,
        "https://official.test/items",
        {},
        b'{"resultado":[],"totalPaginas":0}',
    )
    assert normalize(Config(output=tmp_path), "test")["counts"]["items"] == 2
    store.db.close()


def test_no_credentials_in_config_repr():
    assert "secret-value" not in repr(Config(transparency_key="secret-value"))


def test_sample_orchestration_preserves_pncp_link(tmp_path, monkeypatch):
    from public_spending.pipeline import collect as pipeline
    from public_spending.pipeline.normalize import normalize

    real_http_class = HttpClient

    def handler(request):
        path = request.url.path
        if "/api/consulta/" in path:
            return httpx.Response(200, json={"numeroControlePNCP": "control-1"})
        if "consultarUasg" in path:
            rows = [
                {
                    "codigoUasg": "153045",
                    "codigoOrgao": 26233,
                    "cnpjCpfOrgao": "07272636000131",
                }
            ]
        elif "1_consultarContratacoes" in path:
            rows = [
                {
                    "idCompra": "purchase-1",
                    "numeroControlePNCP": "control-1",
                    "anoCompraPncp": 2025,
                    "sequencialCompraPncp": 1,
                    "orgaoEntidadeCnpj": "07272636000131",
                    "dataPublicacaoPncp": "2025-01-01",
                }
            ]
        else:
            rows = []
        return httpx.Response(
            200,
            json={"resultado": rows, "totalPaginas": 1, "totalRegistros": len(rows)},
        )

    monkeypatch.setattr(
        pipeline,
        "HttpClient",
        lambda config: real_http_class(config, httpx.MockTransport(handler)),
    )
    config = Config(
        output=tmp_path, start=date(2025, 1, 1), end=date(2025, 12, 31), rate=1e12
    )
    run = pipeline.collect(config, sample=True)
    report = normalize(config, run)
    assert report["state"] == "partial"
    assert report["counts"]["pncp"] == 1
    assert report["source_links"] == 1
    assert report["purchases_without_pncp_match"] == 0
    assert report["financial"]["state"] == "not_collected"


# Simula uma falha de coleta para conferir o estado e o conteúdo do relatório produzido.
def test_failure_generates_report_without_financial_claim(tmp_path, monkeypatch):
    from public_spending.pipeline import collect as pipeline
    from public_spending.pipeline.normalize import normalize

    def unavailable(*args):
        raise FetchError("official source unavailable")

    monkeypatch.setattr(pipeline, "verify", unavailable)
    config = Config(output=tmp_path)
    with pytest.raises(FetchError):
        pipeline.collect(config)
    report = normalize(config)
    assert report["state"] == "failed"
    assert report["counts"] == {}
    assert report["purchases_without_pncp_match"] is None
    assert report["financial"]["state"] == "not_collected"


def test_default_period_is_requested_three_years(monkeypatch):
    monkeypatch.delenv("START_DATE", raising=False)
    monkeypatch.delenv("END_DATE", raising=False)
    assert Config.from_env().start == date(2023, 1, 1)
    assert Config.from_env().end == date(2025, 12, 31)


def test_exact_request_reuse_across_scopes(tmp_path):
    store = Store(tmp_path)
    body = b'{"resultado":[],"totalPaginas":0}'
    _, path = store.save(
        "first-scope", 1, "https://official.test", {"pagina": 1, "codigo": "42"}, body
    )
    assert (
        store.reuse(
            "second-scope", 1, "https://official.test", {"codigo": "42", "pagina": 1}
        )[1]
        == path
    )
    assert (
        store.reuse(
            "third-scope", 1, "https://official.test", {"codigo": "43", "pagina": 1}
        )
        is None
    )
    store.db.close()


def test_select_latest_source_version_not_last_array_position():
    from public_spending.pipeline.normalize import newer_version

    recent = {
        "updated_at_source": "2025-05-14T18:24:00",
        "collected_at": "2026-11-09T00:00:00+00:00",
    }
    old = {
        "updated_at_source": "2023-11-21T20:32:00",
        "collected_at": "2026-11-09T00:00:00+00:00",
    }
    assert newer_version(recent, old) == recent
    assert newer_version(old, recent) == recent
