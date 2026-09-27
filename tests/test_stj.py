import asyncio
import os

import httpx
import pytest
from fastapi.testclient import TestClient
from nexo import stj
from nexo.api import create_app
from nexo.application import SearchOrchestrator
from nexo.domain import CourtSearchQuery, SearchStatus

ORIGINAL_CLIENT = httpx.AsyncClient
BASE = "https://dadosabertos.web.stj.jus.br/dataset/example/resource/example/download/"
QUERY = CourtSearchQuery("responsabilidade civil dano moral", ("STJ",))
RECORD = {
    "id": "1457069", "numeroProcesso": "2991819",
    "descricaoClasse": "AGRAVO INTERNO NO AGRAVO EM RECURSO ESPECIAL",
    "nomeOrgaoJulgador": "QUARTA TURMA", "ministroRelator": "JOÃO OTÁVIO DE NORONHA",
    "dataDecisao": "20260812", "dataPublicacao": "DJEN DATA:17/08/2026",
    "tipoDeDecisao": "ACÓRDÃO",
    "ementa": "RESPONSABILIDADE CIVIL. DANO MORAL. AGRAVO INTERNO DESPROVIDO.",
}


def package(name, size=1000, url=None):
    return {
        "name": name,
        "resources": [
            {"name": "20260731.json", "url": BASE + "20260731.json", "size": size},
            {"name": "20260831.json", "url": url or BASE + "20260831.json", "size": size},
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
    assert [r.organ for r in resources] == ["Quarta Turma", "Terceira Turma", "Corte Especial"]
    assert all(r.name == "20260831.json" for r in resources)
    selected, skipped = stj.STJResourceCatalog.select(
        resources, organs=None, max_resources=1, max_resource_bytes=8_000_000,
        max_total_bytes=2_000,
    )
    assert [r.organ for r in selected] == ["Quarta Turma"]
    assert any("Terceira Turma" in s and "acima" in s for s in skipped)
    assert any("Corte Especial" in s and "limite" in s for s in skipped)
    selected, _ = stj.STJResourceCatalog.select(
        resources, organs=("Corte Especial",), max_resources=6,
        max_resource_bytes=8_000_000, max_total_bytes=20_000_000,
    )
    assert [r.organ for r in selected] == ["Corte Especial"]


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
    assert decision.official_url == BASE + "20260831.json"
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
    assert "formato inválido" in result.sources[0].message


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
    assert "acima do limite" in result.sources[0].message


def test_timeout_and_challenge(monkeypatch):
    def timeout_handler(request):
        raise httpx.ReadTimeout("synthetic", request=request)

    assert run(monkeypatch, timeout_handler).sources[0].status == SearchStatus.UPSTREAM_UNAVAILABLE
    result = run(monkeypatch, lambda _: httpx.Response(
        403, headers={"Cf-Mitigated": "challenge"}
    ))
    assert result.sources[0].status == SearchStatus.ANTI_AUTOMATION_CHALLENGE


def test_global_timeout_preserves_completed_resource(monkeypatch):
    original_read = stj.STJAdapter._read
    calls = 0

    async def delayed(client, url, limit, params=None):
        nonlocal calls
        calls += 1
        if calls == 3:
            await asyncio.sleep(0.05)
        return await original_read(client, url, limit, params)

    monkeypatch.setattr(stj.STJAdapter, "_read", staticmethod(delayed))

    def handler(request):
        if request.url.path.endswith("package_search"):
            return httpx.Response(200, json=catalog(
                package("espelhos-de-acordaos-quarta-turma"),
                package("espelhos-de-acordaos-terceira-turma"),
            ))
        return httpx.Response(200, json=[RECORD])

    result = run(monkeypatch, handler, global_timeout=0.01)
    assert result.sources[0].status == SearchStatus.SUCCESS_WITH_RESULTS
    assert len(result.decisions) == 1
    assert "tempo global esgotado" in result.sources[0].message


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
    assert "recursos efetivamente consultados" in api.get(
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
