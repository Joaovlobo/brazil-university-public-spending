# Exercita a paginação diretamente na API quando o teste de integração com rede está habilitado.
"""Opt-in, rede real: RUN_LIVE_TESTS=1 uv run pytest tests/test_live.py -s."""

import os

import pytest

from public_spending.clients.compras import Compras
from public_spending.clients.http import HttpClient
from public_spending.config import Config
from public_spending.storage import Store, decode


@pytest.mark.skipif(
    os.environ.get("RUN_LIVE_TESTS") != "1", reason="Integração real opt-in"
)
def test_real_reference_pagination(tmp_path):
    config = Config(output=tmp_path)
    store, http = Store(tmp_path), HttpClient(config)
    try:
        client = Compras(http, store, run_id="live-test")
        rows = client.rows(
            "references",
            {
                "tipo": "codigoItemCatalogo",
                "codigo": "17302",
                "esfera": "F",
                "dataCompraInicio": "2025-01-01",
                "dataCompraFim": "2025-12-31",
                "tamanhoPagina": 10,
            },
        )
        paths = store.db.execute("SELECT path FROM pages ORDER BY page").fetchall()
        first = decode((tmp_path / paths[0][0]).read_bytes())
        assert len(paths) == first["totalPaginas"]
        assert len(rows) == first["totalRegistros"]
        cached = client.rows(
            "references",
            {
                "tipo": "codigoItemCatalogo",
                "codigo": "17302",
                "esfera": "F",
                "dataCompraInicio": "2025-01-01",
                "dataCompraFim": "2025-12-31",
                "tamanhoPagina": 10,
            },
        )
        assert rows == cached
        print(f"LIVE: {len(paths)} páginas; {len(rows)} observações; retomada idêntica")
    finally:
        http.close()
        store.db.close()
