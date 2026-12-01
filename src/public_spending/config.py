"""Configuração exclusivamente por ambiente (datas inclusivas)."""

import os
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path


@dataclass(frozen=True)
class Config:
    # UASG identifica a unidade compradora da UFC, enquanto o código do órgão identifica a
    # instituição.
    uasg: str = "153045"
    orgao: str = "26233"
    start: date = date(2023, 1, 1)
    end: date = date(2025, 12, 31)
    keywords: tuple[str, ...] = ()
    output: Path = Path("data")
    # Controla tempo de resposta, novas tentativas, taxa de requisições por minuto e tamanho de
    # página.
    timeout: float = 45
    retries: int = 3
    rate: float = 30
    page_size: int = 100
    # Códigos de modalidade enviados às rotas de coleta que usam esse filtro.
    modalities: tuple[int, ...] = (
        1,
        2,
        3,
        4,
        5,
        6,
        7,
        8,
        9,
        10,
        11,
        12,
        20,
        22,
        33,
        44,
        99,
    )
    pncp_enabled: bool = True
    # Omite a credencial da representação textual da configuração.
    transparency_key: str = field(default="", repr=False)

    def __post_init__(self) -> None:
        # Rejeita parâmetros inconsistentes no momento em que a configuração é criada.
        if self.start > self.end or self.timeout <= 0 or self.rate <= 0:
            raise ValueError("Datas, timeout ou taxa inválidos")
        if self.retries < 0 or not 10 <= self.page_size <= 500:
            raise ValueError("Retries ou tamanho de página inválidos")
        if not self.uasg.isdigit() or len(self.uasg) != 6:
            raise ValueError("UASG deve ter seis dígitos")

    @classmethod
    def from_env(cls) -> "Config":
        # Converte variáveis do ambiente para os tipos usados pela coleta, aplicando os padrões
        # aos valores ausentes.
        e = os.environ
        return cls(
            uasg=e.get("UASG_CODE", "153045"),
            orgao=e.get("ORGAO_CODE", "26233"),
            start=date.fromisoformat(e.get("START_DATE", "2023-01-01")),
            end=date.fromisoformat(e.get("END_DATE") or "2025-12-31"),
            keywords=tuple(
                k.strip().casefold()
                for k in e.get("CATEGORY_KEYWORDS", "").split(",")
                if k.strip()
            ),
            output=Path(e.get("OUTPUT_DIR", "data")),
            timeout=float(e.get("REQUEST_TIMEOUT", "45")),
            retries=int(e.get("MAX_RETRIES", "3")),
            rate=float(e.get("RATE_LIMIT_PER_MINUTE", "30")),
            page_size=int(e.get("PAGE_SIZE", "100")),
            modalities=tuple(
                int(x)
                for x in e.get(
                    "MODALITIES", "1,2,3,4,5,6,7,8,9,10,11,12,20,22,33,44,99"
                ).split(",")
            ),
            pncp_enabled=e.get("PNCP_ENABLED", "true").lower() in ("true", "1", "yes"),
            transparency_key=e.get("PORTAL_TRANSPARENCIA_API_KEY", ""),
        )
