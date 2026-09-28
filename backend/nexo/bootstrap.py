"""Single composition root for REST and future MCP transports."""

import os
from dataclasses import dataclass
from pathlib import Path

from .application import (
    AdvisorService,
    CaseProcessRefreshService,
    CaseService,
    CourtAdapter,
    DecisionPdfExporter,
    EphemeralDecisionStore,
    ProcessQueryAdapter,
    ProcessQueryService,
    ProcessSourceRouter,
    SearchOrchestrator,
)
from .infrastructure import OpenAIProvider, SQLiteStore
from .pdf import ReportLabDecisionPdfRenderer
from .stj import STJAdapter
from .tjmg_process import TJMGUnifiedProcessAdapter
from .tjsp import TJSPAdapter
from .trf4 import TRF4Adapter


@dataclass(frozen=True)
class Services:
    cases: CaseService
    advisor: AdvisorService
    search: SearchOrchestrator
    pdf_exporter: DecisionPdfExporter
    process_query: ProcessQueryService
    case_process_refresh: CaseProcessRefreshService


def build_services(
    db_path: Path | None = None, adapters: list[CourtAdapter] | None = None, provider=None,
    process_adapter: ProcessQueryAdapter | None = None,
) -> Services:
    root = Path(__file__).resolve().parents[2]
    db = SQLiteStore(db_path or Path(os.getenv("NEXO_DB_PATH", root / "data" / "nexo.sqlite3")))
    export_store = EphemeralDecisionStore()
    cases = CaseService(db)
    process_query = ProcessQueryService(process_adapter or TJMGUnifiedProcessAdapter())
    return Services(
        cases=cases,
        advisor=AdvisorService(db, db, provider or OpenAIProvider(), root / "docs" / "legal"),
        search=SearchOrchestrator(adapters if adapters is not None else [
            STJAdapter(export_store=export_store), TRF4Adapter(), TJSPAdapter()
        ]),
        pdf_exporter=DecisionPdfExporter(export_store, ReportLabDecisionPdfRenderer()),
        process_query=process_query,
        case_process_refresh=CaseProcessRefreshService(
            cases, ProcessSourceRouter({("8", "13"): process_query})
        ),
    )
