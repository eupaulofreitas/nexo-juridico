"""Single composition root for REST and future MCP transports."""

import os
from dataclasses import dataclass
from pathlib import Path

from .application import (
    AdvisorService,
    CaseService,
    CourtAdapter,
    DecisionPdfExporter,
    EphemeralDecisionStore,
    SearchOrchestrator,
)
from .infrastructure import OpenAIProvider, SQLiteStore
from .pdf import ReportLabDecisionPdfRenderer
from .stj import STJAdapter
from .tjsp import TJSPAdapter
from .trf4 import TRF4Adapter


@dataclass(frozen=True)
class Services:
    cases: CaseService
    advisor: AdvisorService
    search: SearchOrchestrator
    pdf_exporter: DecisionPdfExporter


def build_services(
    db_path: Path | None = None, adapters: list[CourtAdapter] | None = None, provider=None
) -> Services:
    root = Path(__file__).resolve().parents[2]
    db = SQLiteStore(db_path or Path(os.getenv("NEXO_DB_PATH", root / "data" / "nexo.sqlite3")))
    export_store = EphemeralDecisionStore()
    return Services(
        cases=CaseService(db),
        advisor=AdvisorService(db, db, provider or OpenAIProvider(), root / "docs" / "legal"),
        search=SearchOrchestrator(adapters if adapters is not None else [
            STJAdapter(export_store=export_store), TRF4Adapter(), TJSPAdapter()
        ]),
        pdf_exporter=DecisionPdfExporter(export_store, ReportLabDecisionPdfRenderer()),
    )
