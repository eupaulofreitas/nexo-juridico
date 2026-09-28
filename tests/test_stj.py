import asyncio
import os

import httpx
import pytest
from fastapi.testclient import TestClient
from nexo import stj
from nexo.api import create_app
from nexo.application import SearchOrchestrator
from nexo.domain import CourtSearchQuery, SearchStatus, STJSearchFilters
from nexo.stj_planner import STJLimits, STJResourcePlanner

ORIGINAL_CLIENT = httpx.AsyncClient
BASE = "https://dadosabertos.web.stj.jus.br/dataset/"
QUERY = CourtSearchQuery("responsabilidade civil dano moral", ("STJ",))
RECORD = {
    "id": "1457069", "numeroProcesso": "2991819",
    "descricaoClasse": "AGRAVO INTERNO NO AGRAVO EM RECURSO ESPECIAL",
    "nomeOrgaoJulgador": "QUARTA TURMA", "ministroRelator": "JOÃO OTÁVIO DE NORONHA",
    "dataDecisao": "20260812", "dataPublicacao": "DJEN DATA:17/08/2026",
    "tipoDeDecisao": "ACÓRDÃO",
    "ementa": "RESPONSABILIDADE CIVIL. DANO MORAL. AGRAVO INTERNO DESPROVIDO.",
}


def resource_url(name, month="20260831"):
    return f"{BASE}{name}/resource/example/download/{month}.json"


def package(name, size=1000, url=None):
    return {
        "name": name,
        "resources": [
            {"name": "20260731.json", "url": resource_url(name, "20260731"), "size": size},
            {"name": "20260831.json", "url": url or resource_url(name), "size": size},
        ],
    }


def catalog(*packages):
    return {"success": True, "result": {"results": list(packages)}}


def run(monkeypatch, handler, query=QUERY, **limits):
    transport = httpx.MockTransport(handler)
    monkeypatch.setattr(stj.httpx, "AsyncClient",
                        lambda **kwargs: ORIGINAL_CLIENT(transport=transport, **kwargs))
    return asyncio.run(stj.STJAdapter(**limits).search(query))


def test_catalog_validates_and_selects_monthly_files():
    packages = [
        package("espelhos-de-acordaos-quarta-turma"),
        package("espelhos-de-acordaos-terceira-turma", size=9_000_000),
        package("espelhos-de-acordaos-corte-especial"),
        package("unrelated"),
    ]
    resources = stj.STJResourceCatalog.discover(catalog(*packages))
    assert len(resources) == 6
    planner = STJResourcePlanner(tuple(organ for _, organ in stj.STJResourceCatalog.datasets))
    plan = planner.plan(
        resources, STJSearchFilters(), STJLimits(
            max_resources=1, max_resource_bytes=8_000_000, max_total_bytes=2_000,
        ),
    )
    assert [r.organ for r in plan.selected] == ["Quarta Turma"]
    assert any(s.court_body == "Terceira Turma" and s.reason == "TOO_LARGE" for s in plan.skipped)
    assert any(s.court_body == "Corte Especial" and s.reason == "RESOURCE_LIMIT" for s in plan.skipped)
    plan = planner.plan(
        resources, STJSearchFilters(court_bodies=("Corte Especial",)), STJLimits(),
    )
    assert [r.organ for r in plan.selected] == ["Corte Especial"]


def test_catalog_rejects_nonofficial_url():
    with pytest.raises(ValueError):
        stj.STJResourceCatalog.discover(catalog(
            {"name": "espelhos-de-acordaos-quarta-turma", "resources": [
                {"name": "20260831.json", "url": "https://example.com/20260831.json",
                 "size": 1000}
            ]}
        ))


def test_two_organs_normalization_dedup_and_limit(monkeypatch):
    packages = [package("espelhos-de-acordaos-quarta-turma"),
                package("espelhos-de-acordaos-terceira-turma")]
    calls = []

    def handler(request):
        calls.append(str(request.url))
        if request.url.path.endswith("package_search"):
            return httpx.Response(200, json=catalog(*packages))
        return httpx.Response(200, json=[RECORD, {**RECORD, "id": "1457070",
                                                 "nomeOrgaoJulgador": "TERCEIRA TURMA"}])

    result = run(monkeypatch, handler)
    assert result.sources[0].status == SearchStatus.SUCCESS_WITH_RESULTS
    assert len(calls) == 3
    assert len(result.decisions) == 2
    assert "Quarta Turma" in result.sources[0].message
    assert "Terceira Turma" in result.sources[0].message
    decision = result.decisions[0]
    assert decision.official_identifier == "1457069"
    assert decision.official_url == resource_url("espelhos-de-acordaos-quarta-turma")
    assert decision.process_number == "2991819"
    assert decision.case_class == RECORD["descricaoClasse"]
    assert decision.rapporteur == RECORD["ministroRelator"]
    assert decision.judgment_date == "2026-08-12"
    assert decision.publication_date == "2026-08-17"
    assert decision.full_text_url is None
    assert decision.executed_query == "ementa: responsabilidade E civil E dano E moral"

    calls.clear()
    limited = run(monkeypatch, handler, max_results=1)
    assert len(limited.decisions) == 1
    assert len(calls) == 2


def test_empty_is_only_for_valid_consulted_resource(monkeypatch):
    def handler(request):
        if request.url.path.endswith("package_search"):
            return httpx.Response(200, json=catalog(
                package("espelhos-de-acordaos-quarta-turma")
            ))
        return httpx.Response(200, json=[RECORD])

    result = run(monkeypatch, handler, CourtSearchQuery("termo inexistente", ("STJ",)))
    assert result.sources[0].status == SearchStatus.SUCCESS_EMPTY
    assert result.decisions == ()


def test_partial_failure_preserves_valid_results(monkeypatch):
    def handler(request):
        if request.url.path.endswith("package_search"):
            return httpx.Response(200, json=catalog(
                package("espelhos-de-acordaos-quarta-turma"),
                package("espelhos-de-acordaos-terceira-turma"),
            ))
        if request.url.path.endswith("20260831.json") and not hasattr(handler, "served"):
            handler.served = True
            return httpx.Response(200, json=[RECORD])
        return httpx.Response(200, json={"unexpected": []})

    result = run(monkeypatch, handler)
    assert result.sources[0].status == SearchStatus.SUCCESS_WITH_RESULTS
    assert len(result.decisions) == 1
    assert result.sources[0].coverage.skipped_counts["INVALID_FORMAT"] == 1


def test_invalid_resource_is_not_empty(monkeypatch):
    def handler(request):
        if request.url.path.endswith("package_search"):
            return httpx.Response(200, json=catalog(
                package("espelhos-de-acordaos-quarta-turma")
            ))
        return httpx.Response(200, json={"unexpected": []})

    assert run(monkeypatch, handler).sources[0].status == SearchStatus.UPSTREAM_CHANGED


def test_actual_byte_limit_skips_resource_and_continues(monkeypatch):
    count = 0

    def handler(request):
        nonlocal count
        if request.url.path.endswith("package_search"):
            return httpx.Response(200, json=catalog(
                package("espelhos-de-acordaos-quarta-turma", size=10),
                package("espelhos-de-acordaos-terceira-turma", size=10),
            ))
        count += 1
        if count == 1:
            return httpx.Response(200, content=b"x" * 500)
        return httpx.Response(200, json=[RECORD])

    result = run(monkeypatch, handler, max_resource_bytes=400)
    assert result.sources[0].status == SearchStatus.SUCCESS_WITH_RESULTS
    assert result.sources[0].coverage.skipped_counts["TOO_LARGE"] == 1


def test_timeout_and_challenge(monkeypatch):
    def timeout_handler(request):
        raise httpx.ReadTimeout("synthetic", request=request)

    assert run(monkeypatch, timeout_handler).sources[0].status == SearchStatus.UPSTREAM_UNAVAILABLE
    result = run(monkeypatch, lambda _: httpx.Response(
        403, headers={"Cf-Mitigated": "challenge"}
    ))
    assert result.sources[0].status == SearchStatus.ANTI_AUTOMATION_CHALLENGE


def test_date_filter_uses_judgment_then_publication_and_counts_undated(monkeypatch):
    records = [
        RECORD,
        {**RECORD, "id": "2", "dataDecisao": None, "dataPublicacao": "DJEN DATA:19/08/2026"},
        {**RECORD, "id": "3", "dataDecisao": "20260712", "dataPublicacao": "DJEN DATA:19/08/2026"},
        {**RECORD, "id": "4", "dataDecisao": None, "dataPublicacao": None},
    ]

    def handler(request):
        if request.url.path.endswith("package_search"):
            return httpx.Response(200, json=catalog(
                package("espelhos-de-acordaos-quarta-turma")
            ))
        return httpx.Response(200, json=records)

    query = CourtSearchQuery(QUERY.text, ("STJ",), STJSearchFilters(
        date_from="2026-08-01", date_to="2026-08-31",
        court_bodies=("Quarta Turma",),
    ))
    result = run(monkeypatch, handler, query)
    assert [d.official_identifier for d in result.decisions] == ["1457069", "2"]
    coverage = result.sources[0].coverage
    assert coverage.undated_matches == 1
    assert coverage.requested_months == ("202608",)
    assert coverage.consulted_court_bodies == ("Quarta Turma",)
    assert coverage.consulted_months == ("202608",)


def test_invalid_date_and_organ_return_invalid_query_without_http(monkeypatch):
    def forbidden(_):
        raise AssertionError("network should not be called")

    for filters in (
        STJSearchFilters(date_from="2026-02-30"),
        STJSearchFilters(date_from="2026-09-01", date_to="2026-08-01"),
        STJSearchFilters(court_bodies=("Inexistente",)),
    ):
        query = CourtSearchQuery(QUERY.text, ("STJ",), filters)
        assert run(monkeypatch, forbidden, query).sources[0].status == SearchStatus.INVALID_QUERY


def test_known_organ_without_resource_in_period_reports_no_coverage(monkeypatch):
    def handler(request):
        assert request.url.path.endswith("package_search")
        return httpx.Response(200, json=catalog(
            package("espelhos-de-acordaos-quarta-turma")
        ))

    query = CourtSearchQuery(QUERY.text, ("STJ",), STJSearchFilters(
        date_from="2026-01-01", date_to="2026-01-31",
        court_bodies=("Quarta Turma",),
    ))
    result = run(monkeypatch, handler, query)
    assert result.sources[0].status == SearchStatus.NO_COVERAGE
    assert result.decisions == ()
    assert result.sources[0].coverage.processed_resources == 0
    assert result.sources[0].coverage.skipped_counts["NO_ELIGIBLE_RESOURCE"] == 1


def test_api_filters_available_organs_and_trf4_compatibility(tmp_path, monkeypatch):
    def handler(request):
        if request.url.path.endswith("package_search"):
            return httpx.Response(200, json=catalog(
                package("espelhos-de-acordaos-quarta-turma"),
                package("espelhos-de-acordaos-terceira-turma"),
            ))
        return httpx.Response(200, json=[RECORD])

    monkeypatch.setattr(stj.httpx, "AsyncClient", lambda **kwargs: ORIGINAL_CLIENT(
        transport=httpx.MockTransport(handler), **kwargs
    ))

    class TRF4Stub:
        source = "TRF4"

        async def search(self, query):
            from nexo.domain import SearchResult, SearchSourceStatus
            return SearchResult(query, sources=(
                SearchSourceStatus("TRF4", SearchStatus.SUCCESS_EMPTY),))

    api = TestClient(create_app(db_path=tmp_path / "nexo.db",
                                adapters=[stj.STJAdapter(), TRF4Stub()]))
    bodies = api.get("/v1/stj/court-bodies")
    assert bodies.status_code == 200
    assert bodies.json()["court_bodies"] == ["Quarta Turma", "Terceira Turma"]
    response = api.post("/v1/search", json={
        "query": QUERY.text, "sources": ["STJ", "TRF4"],
        "stj": {"date_from": "2026-08-01", "date_to": "2026-08-31",
                "court_bodies": ["Quarta Turma"]},
    })
    assert response.status_code == 200
    payload = response.json()
    assert [s["status"] for s in payload["sources"]] == [
        "SUCCESS_WITH_RESULTS", "SUCCESS_EMPTY"
    ]
    assert payload["sources"][0]["coverage"]["processed_resources"] == 1
    invalid = api.post("/v1/search", json={
        "query": QUERY.text, "sources": ["STJ"],
        "stj": {"date_from": "2026-02-30"},
    })
    assert invalid.json()["sources"][0]["status"] == "INVALID_QUERY"
    legacy = api.post("/v1/search", json={"query": QUERY.text, "sources": ["STJ"]})
    assert legacy.json()["sources"][0]["status"] == "SUCCESS_WITH_RESULTS"


def test_global_timeout_preserves_completed_resource(monkeypatch):
    original_read = stj.STJAdapter._read
    calls = 0

    async def delayed(client, url, limit, params=None):
        nonlocal calls
        calls += 1
        if calls == 3:
            await asyncio.sleep(2.2)
        return await original_read(client, url, limit, params)

    monkeypatch.setattr(stj.STJAdapter, "_read", staticmethod(delayed))

    def handler(request):
        if request.url.path.endswith("package_search"):
            return httpx.Response(200, json=catalog(
                package("espelhos-de-acordaos-quarta-turma"),
                package("espelhos-de-acordaos-terceira-turma"),
            ))
        return httpx.Response(200, json=[RECORD])

    result = run(monkeypatch, handler, global_timeout=2.05)
    assert result.sources[0].status == SearchStatus.SUCCESS_WITH_RESULTS
    assert len(result.decisions) == 1
    assert result.sources[0].coverage.skipped_counts["GLOBAL_TIMEOUT"] == 1


def test_stj_api_capability_and_orchestration_isolation(tmp_path, monkeypatch):
    def handler(request):
        raise httpx.ReadTimeout("synthetic", request=request)

    result = run(monkeypatch, handler)
    assert result.sources[0].status == SearchStatus.UPSTREAM_UNAVAILABLE

    class TRF4Stub:
        source = "TRF4"

        async def search(self, query):
            from nexo.domain import SearchResult, SearchSourceStatus
            return SearchResult(query, sources=(
                SearchSourceStatus("TRF4", SearchStatus.SUCCESS_EMPTY),))

    combined = asyncio.run(SearchOrchestrator([
        stj.STJAdapter(), TRF4Stub()
    ]).search(CourtSearchQuery("termo", ("STJ", "TRF4"))))
    assert {s.source: s.status for s in combined.sources} == {
        "STJ": SearchStatus.UPSTREAM_UNAVAILABLE, "TRF4": SearchStatus.SUCCESS_EMPTY
    }
    api = TestClient(create_app(db_path=tmp_path / "nexo.db", adapters=[TRF4Stub()]))
    assert "mês de arquivo mais recente" in api.get(
        "/v1/capabilities"
    ).json()["source_details"]["STJ"]


@pytest.mark.skipif(os.getenv("NEXO_STJ_LIVE_TEST") != "1", reason="live opt-in only")
def test_stj_live_official_open_data_two_organs():
    result = asyncio.run(stj.STJAdapter(
        organs=("Quarta Turma", "Terceira Turma"), max_resources=2,
    ).search(QUERY))
    assert result.sources[0].status == SearchStatus.SUCCESS_WITH_RESULTS
    assert {"QUARTA TURMA", "TERCEIRA TURMA"} <= {d.chamber for d in result.decisions}
    assert all(d.official_url.startswith("https://dadosabertos.web.stj.jus.br/")
               and d.official_identifier and d.summary for d in result.decisions)
