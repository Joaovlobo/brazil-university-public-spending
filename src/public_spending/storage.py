"""SQLite local para checkpoints; respostas imutáveis por hash e por consulta."""

import hashlib
import json
import sqlite3
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def now() -> str:
    return datetime.now(UTC).isoformat()


def decode(body: bytes) -> Any:
    from decimal import Decimal

    return json.loads(body, parse_float=Decimal)


# Usa JSON com chaves ordenadas para identificar o mesmo conteúdo independentemente da ordem dos
# campos.
def fingerprint(value: object) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, default=str).encode()
    ).hexdigest()


# Separa os metadados de coleta no SQLite das respostas brutas gravadas em arquivos.
class Store:
    def __init__(self, root: Path) -> None:
        self.root = root
        (root / "raw").mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(root / "state.sqlite")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS pages (
          query TEXT, page INTEGER, path TEXT, url TEXT, params TEXT,
          fetched_at TEXT, PRIMARY KEY(query,page));
        CREATE TABLE IF NOT EXISTS versions (
          query TEXT, page INTEGER, path TEXT, fetched_at TEXT,
          PRIMARY KEY(query,page,path));
        CREATE TABLE IF NOT EXISTS run_pages (
          run_id TEXT, query TEXT, page INTEGER, resource TEXT, path TEXT, url TEXT, params TEXT, fetched_at TEXT,
          PRIMARY KEY(run_id,query,page));
        CREATE TABLE IF NOT EXISTS query_status (
          run_id TEXT, query TEXT, resource TEXT, state TEXT, last_page INTEGER,
          expected INTEGER, received INTEGER, updated_at TEXT, PRIMARY KEY(run_id,query));
        CREATE TABLE IF NOT EXISTS runs (
          id TEXT PRIMARY KEY, started TEXT, finished TEXT, state TEXT, config TEXT, error TEXT);
        """)

    # Identifica a consulta pela combinação de fonte, rota e parâmetros.
    def query_id(
        self, resource: str, url: str, params: dict[str, Any], snapshot: str
    ) -> str:
        return fingerprint([resource, url, params, snapshot])

    # Recupera uma página já registrada junto com o caminho da resposta bruta.
    def cached(self, query: str, page: int) -> tuple[Any, str] | None:
        row = self.db.execute(
            "SELECT path FROM pages WHERE query=? AND page=?", (query, page)
        ).fetchone()
        if not row:
            return None
        path = row[0]
        return decode((self.root / path).read_bytes()), path

    # Procura uma requisição idêntica que possa ser reutilizada a partir de outra consulta.
    def reuse(
        self, query: str, page: int, url: str, params: dict[str, Any]
    ) -> tuple[Any, str] | None:
        """Reuse exactly equal requests across scopes, preserving the original timestamp."""
        saved = self.cached(query, page)
        if saved:
            return saved
        row = self.db.execute(
            "SELECT path,fetched_at FROM pages WHERE url=? AND params=? ORDER BY fetched_at DESC LIMIT 1",
            (url, json.dumps(params, sort_keys=True)),
        ).fetchone()
        if row is None:
            return None
        path, fetched = row
        self.db.execute(
            "INSERT OR REPLACE INTO pages VALUES (?,?,?,?,?,?)",
            (query, page, path, url, json.dumps(params, sort_keys=True), fetched),
        )
        self.db.execute(
            "INSERT OR IGNORE INTO versions VALUES (?,?,?,?)",
            (query, page, path, fetched),
        )
        self.db.commit()
        return decode((self.root / path).read_bytes()), path

    # Grava o corpo pelo hash de conteúdo e registra o caminho correspondente nos metadados da
    # página.
    def save(
        self, query: str, page: int, url: str, params: dict[str, Any], body: bytes
    ) -> tuple[Any, str]:
        stamp = now()
        digest = hashlib.sha256(body).hexdigest()
        rel = f"raw/{query}/{page}-{digest}.json"
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        # Exact response bytes, immutable even when the endpoint changes.
        if not path.exists():
            with tempfile.NamedTemporaryFile(
                dir=path.parent, delete=False
            ) as temporary:
                temporary.write(body)
                temporary_path = Path(temporary.name)
            temporary_path.replace(path)
        self.db.execute(
            "INSERT OR IGNORE INTO versions VALUES (?,?,?,?)", (query, page, rel, stamp)
        )
        value = decode(
            body
        )  # Invalid JSON remains archived; no valid checkpoint is advanced.
        self.db.execute(
            "INSERT OR REPLACE INTO pages VALUES (?,?,?,?,?,?)",
            (query, page, rel, url, json.dumps(params, sort_keys=True), stamp),
        )
        self.db.commit()
        return value, rel

    # Relaciona a consulta à execução e ao recurso que a solicitou.
    def bind(self, run_id: str, query: str, resource: str) -> None:
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS run_queries (run_id TEXT, query TEXT, resource TEXT, PRIMARY KEY(run_id,query))"
        )
        self.db.execute(
            "INSERT OR IGNORE INTO run_queries VALUES (?,?,?)",
            (run_id, query, resource),
        )
        self.db.commit()

    # Fixa a versão da página usada pela execução para permitir reprocessamento auditável.
    def pin(self, run_id: str, query: str, page: int, resource: str, path: str) -> None:
        self.db.execute(
            """INSERT OR REPLACE INTO run_pages
            SELECT ?,query,page,?,path,url,params,fetched_at FROM pages
            WHERE query=? AND page=? AND path=?""",
            (run_id, resource, query, page, path),
        )
        self.db.commit()

    # Registra o estado da consulta e as contagens associadas à paginação.
    def progress(
        self,
        run_id: str,
        query: str,
        resource: str,
        state: str,
        page: int,
        expected: int | None,
        received: int,
    ) -> None:
        self.db.execute(
            "INSERT OR REPLACE INTO query_status VALUES (?,?,?,?,?,?,?,?)",
            (run_id, query, resource, state, page, expected, received, now()),
        )
        self.db.commit()
