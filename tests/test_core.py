import asyncio
from dataclasses import asdict

from nexo.application import CaseService, SearchOrchestrator
from nexo.bootstrap import build_services
from nexo.domain import (
    CourtDecision,
    CourtSearchQuery,
    SearchResult,
    SearchSourceStatus,
    SearchStatus,
)
from nexo.infrastructure import SQLiteStore
from nexo.mcp import MCPToolFacade


def test_case_roundtrip_and_update(tmp_path):
    store = SQLiteStore(tmp_path / "cases.sqlite3")
    service = CaseService(store)
    case = service.create("  Caso de teste  ", "Cível", None, None)
    assert case.title == "Caso de teste"
    assert service.get(case.id) == case
    updated = service.update(case.id, {"client_name": "Cliente de teste"})
    assert updated is not None
    assert updated.client_name == "Cliente de teste"
    assert len(service.list()) == 1
    assert SQLiteStore(tmp_path / "cases.sqlite3").get(case.id) == updated


def test_decision_contract_keeps_missing_fields_null():
    decision = CourtDecision(
        source="FONTE_TESTE",
        official=True,
        retrieved_at="2026-01-01T00:00:00+00:00",
        original_query="termo",
        executed_query="termo",
    )
    data = asdict(decision)
    assert data["process_number"] is None
    assert data["rapporteur"] is None
    assert data["official_url"] is None
    assert data["official_identifier"] is None


def test_search_orchestrator_isolates_partial_failure():
    class Good:
        source = "GOOD"

        async def search(self, query):
            return SearchResult(
                query, sources=(SearchSourceStatus("GOOD", SearchStatus.SUCCESS_EMPTY),)
            )

    class Broken:
        source = "BROKEN"

        async def search(self, query):
            raise OSError("synthetic upstream failure")

    query = CourtSearchQuery("termo", ("GOOD", "BROKEN"))
    result = asyncio.run(SearchOrchestrator([Good(), Broken()]).search(query))
    assert [status.status for status in result.sources] == [
        SearchStatus.SUCCESS_EMPTY,
        SearchStatus.UPSTREAM_UNAVAILABLE,
    ]
    assert result.decisions == ()


def test_unknown_source_is_invalid_query():
    result = asyncio.run(
        SearchOrchestrator([]).search(CourtSearchQuery("termo", ("NOPE",)))
    )
    assert result.sources[0].status == SearchStatus.INVALID_QUERY


def test_mcp_facade_uses_shared_search_service(tmp_path):
    class Empty:
        source = "EMPTY"

        async def search(self, query):
            return SearchResult(
                query,
                sources=(SearchSourceStatus(self.source, SearchStatus.SUCCESS_EMPTY),),
            )

    services = build_services(tmp_path / "mcp.sqlite3", [Empty()])
    facade = MCPToolFacade(services)
    assert facade.consultar_capacidades_fontes()["sources"] == ["EMPTY"]
    result = asyncio.run(facade.buscar_jurisprudencia_ao_vivo("termo", ["EMPTY"]))
    assert result["sources"][0]["status"] == SearchStatus.SUCCESS_EMPTY
