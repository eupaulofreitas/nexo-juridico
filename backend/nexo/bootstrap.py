"""Single composition root for REST and future MCP transports."""

import os
from dataclasses import dataclass
from pathlib import Path

from .application import AdvisorService, CaseService, CourtAdapter, SearchOrchestrator
from .infrastructure import OpenAIProvider, SQLiteStore
from .stj import STJAdapter
from .trf4 import TRF4Adapter


@dataclass(frozen=True)
class Services:
    cases: CaseService
    advisor: AdvisorService
    search: SearchOrchestrator


def build_services(
    db_path: Path | None = None, adapters: list[CourtAdapter] | None = None, provider=None
) -> Services:
    root = Path(__file__).resolve().parents[2]
    db = SQLiteStore(db_path or Path(os.getenv("NEXO_DB_PATH", root / "data" / "nexo.sqlite3")))
    return Services(
        cases=CaseService(db),
        advisor=AdvisorService(db, db, provider or OpenAIProvider(), root / "docs" / "legal"),
        search=SearchOrchestrator(adapters if adapters is not None else [STJAdapter(), TRF4Adapter()]),
    )
