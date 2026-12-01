"""Rotas validadas no OpenAPI e em respostas públicas reais."""

from typing import Any

from public_spending.clients.http import FetchError, HttpClient
from public_spending.storage import Store

BASE = "https://dadosabertos.compras.gov.br"
# Traduz os nomes internos dos recursos para rotas oficiais de Compras.gov.br.
ROUTES = {
    "uasg": "/modulo-uasg/1_consultarUasg",
    "purchases": "/modulo-contratacoes/1_consultarContratacoes_PNCP_14133",
    "items": "/modulo-contratacoes/2.1_consultarItensContratacoes_PNCP_14133_Id",
    "results": "/modulo-contratacoes/3.1_consultarResultadoItensContratacoes_PNCP_14133_Id",
    "legacy_purchases": "/modulo-legado/1_consultarLicitacao",
    "legacy_items": "/modulo-legado/2.1_consultarItemLicitacao_Id",
    "legacy_awards": "/modulo-legado/4.1_consultarItensPregoes_Id",
    "direct_purchases": "/modulo-legado/5_consultarComprasSemLicitacao",
    "direct_items": "/modulo-legado/6.1_consultarItensComprasSemLicitacao_Id",
    "references": "/modulo-pesquisa-preco/1_consultarMaterial",
    "catalog": "/modulo-material/4_consultarItemMaterial",
}


class Compras:
    def __init__(
        self,
        http: HttpClient,
        store: Store,
        snapshot: str = "default",
        refresh: bool = False,
        run_id: str = "",
        offline: bool = False,
    ) -> None:
        self.http, self.store, self.snapshot, self.refresh = (
            http,
            store,
            snapshot,
            refresh,
        )
        self.run_id = run_id
        self.offline = offline

    def rows(
        self, resource: str, params: dict[str, Any], sample: bool = False
    ) -> list[dict[str, Any]]:
        # Vincula a consulta e seus parâmetros à execução, para recuperar depois o bruto usado por
        # ela.
        url = BASE + ROUTES[resource]
        query = self.store.query_id(resource, url, params, self.snapshot)
        self.store.bind(self.run_id, query, resource)
        # As rotas de consulta por identificador retornam o conjunto em uma resposta, sem
        # paginação documentada.
        paginated = resource not in (
            "items",
            "results",
            "legacy_items",
            "legacy_awards",
            "direct_items",
        )
        page, result = 1, []
        self.store.progress(self.run_id, query, resource, "running", 0, None, 0)
        expected: int | None = None
        seen_pages: set[str] = set()
        while True:
            # Reaproveita a resposta preservada quando possível. No modo offline, a ausência no
            # cache encerra a consulta.
            request_params = {**params, **({"pagina": page} if paginated else {})}
            saved = (
                None
                if self.refresh
                else self.store.reuse(query, page, url, request_params)
            )
            if saved is None and self.offline:
                raise FetchError(
                    f"Resposta não disponível no cache offline: {resource}"
                )
            value, path = saved or self.store.save(
                query, page, url, request_params, self.http.get(url, request_params)
            )
            # Fixa a versão exata da página usada e confirma o formato da resposta antes de
            # processar os registros.
            self.store.pin(self.run_id, query, page, resource, path)
            if not isinstance(value, dict) or not isinstance(
                value.get("resultado"), list
            ):
                raise ValueError(f"{resource}: envelope inesperado; bruto {path}")
            expected = value.get("totalRegistros")
            total = value.get("totalPaginas")
            if not isinstance(total, int) or total < 0:
                raise ValueError(f"{resource}: totalPaginas inválido")
            from public_spending.storage import fingerprint

            # Detecta páginas repetidas pelo conteúdo. Isso evita aceitar contagens infladas por
            # paginação defeituosa.
            digest = fingerprint(value["resultado"])
            if digest in seen_pages and value["resultado"]:
                raise ValueError(f"{resource}: página repetida, operação incompleta")
            seen_pages.add(digest)
            # As marcas de proveniência ligam cada linha à rota, à consulta e ao arquivo bruto.
            for row in value["resultado"]:
                result.append(
                    {**row, "_resource": resource, "_raw_path": path, "_query": query}
                )
            self.store.progress(
                self.run_id, query, resource, "running", page, expected, len(result)
            )
            # O modo amostra encerra na primeira página. A coleta integral continua até a última
            # página anunciada.
            if sample or page >= total:
                break
            if not paginated:
                raise ValueError(
                    f"{resource}: resposta _Id truncada sem paginação documentada"
                )
            if not value["resultado"]:
                raise ValueError(f"{resource}: página vazia antes da conclusão")
            page += 1
        # Confere a quantidade registrada pela API somente quando a coleta foi pedida por inteiro.
        if not sample and expected is not None and len(result) != expected:
            self.store.progress(
                self.run_id,
                query,
                resource,
                "count_mismatch",
                page,
                expected,
                len(result),
            )
            raise ValueError(
                f"{resource}: totalRegistros={expected}, recebidos={len(result)}"
            )
        self.store.progress(
            self.run_id,
            query,
            resource,
            "sampled" if sample else "complete",
            page,
            expected,
            len(result),
        )
        return result
