"""Transporte GET com limitação de taxa e erros sem cabeçalhos/segredos."""

import random
import time
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from typing import Any

import httpx

from public_spending.config import Config


class FetchError(RuntimeError):
    """Falha de transporte ou resposta definitiva."""


# Interpreta o tempo de espera indicado pelo servidor para uma nova tentativa.
def retry_after(value: str | None) -> float:
    if not value:
        return 0
    try:
        return max(0, float(value))
    except ValueError:
        try:
            return max(
                0, (parsedate_to_datetime(value) - datetime.now(UTC)).total_seconds()
            )
        except (ValueError, TypeError, OverflowError):
            return 0


# Centraliza as requisições HTTP e as tentativas diante de falhas temporárias.
class HttpClient:
    def __init__(
        self, config: Config, transport: httpx.BaseTransport | None = None
    ) -> None:
        self.config = config
        self.client = httpx.Client(
            timeout=config.timeout, transport=transport, follow_redirects=True
        )
        self.last_request = 0.0
        self.interval = 60 / config.rate
        self.successes = 0

    def close(self) -> None:
        self.client.close()

    # Executa a consulta e classifica as falhas para decidir se cabe uma nova tentativa.
    def get(self, url: str, params: dict[str, Any]) -> bytes:
        for attempt in range(self.config.retries + 1):
            time.sleep(max(0, self.interval - (time.monotonic() - self.last_request)))
            self.last_request = time.monotonic()
            delay = 0.0
            try:
                response = self.client.get(url, params=params)
                if response.status_code == 204:
                    return b'{"resultado":[],"totalPaginas":0,"totalRegistros":0,"paginasRestantes":0}'
                if response.status_code not in (429, 500, 502, 503, 504):
                    if not response.is_success:
                        raise FetchError(
                            f"GET {url}: HTTP {response.status_code}; parâmetros inválidos ou acesso recusado"
                        )
                    self.successes += 1
                    if self.successes >= 20:
                        self.interval = max(60 / self.config.rate, self.interval * 0.8)
                        self.successes = 0
                    return response.content
                delay = retry_after(response.headers.get("Retry-After"))
                if response.status_code == 429:
                    self.successes = 0
                    self.interval = min(
                        max(self.interval * 2, 1.0), max(2.0, 60 / self.config.rate)
                    )
            except httpx.TransportError:
                pass
            if attempt == self.config.retries:
                raise FetchError(
                    f"GET {url}: falha transitória após {attempt + 1} tentativas"
                )
            time.sleep(max(delay, 2**attempt + random.uniform(0, 0.5)))
        raise AssertionError("unreachable")
