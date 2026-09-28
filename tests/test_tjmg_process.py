import asyncio
import os
from urllib.parse import parse_qs, urlparse

import httpx
import pytest
from fastapi.testclient import TestClient
from nexo.api import create_app
from nexo.application import ProcessQueryService, normalize_tjmg_cnj
from nexo.domain import ProcessSubject
from nexo.tjmg_process import API_URL, TJMGUnifiedProcessAdapter

CNJ = "50062591720158130145"
FORMATTED = "5006259-17.2015.8.13.0145"


def record(**changes):
    item = {
        "numeroCnj": CNJ, "id": "123", "sistema": "PJE", "segredoJustica": False,
        "classe": "Classe de teste", "assunto": ["Assunto"], "poloAtivo": ["Parte A"],
        "poloPassivo": ["Parte B"], "tipoJustica": "Primeira Instância",
        "orgaoJulgador": "Vara de teste", "comarca": "Comarca de teste",
        "dataDistribuicao": "2023-05-08T00:00:00",
        "ultimaMovimentacao": {"data": "2025-01-02", "descricao": "Ato público"},
    }
    item.update(changes)
    return item


def run(handler):
    async def query():
        async with httpx.AsyncClient(base_url=API_URL, transport=httpx.MockTransport(handler)) as client:
            return await ProcessQueryService(TJMGUnifiedProcessAdapter(client)).query(FORMATTED)
    return asyncio.run(query())


def response(request, *, records=None, total=None, moves=None, next_page=False):
    if request.url.path == "/processos":
        assert request.url.params["page"] == "0"
        assert request.url.params["size"] == "5"
        assert request.headers["content-type"] == "application/json"
        assert request.content == b'{"filter":{"numeroProcesso":["50062591720158130145"]}}'
        return httpx.Response(200, json={"total": total if total is not None else len(records or []),
                                         "processos": records or []})
    assert request.url.path == "/processos/PJE/123/movimentacoes"
    assert request.url.params["size"] == "20"
    return httpx.Response(200, json={"values": moves or [], "nextPage": next_page})


def test_cnj_validity_and_invalid_queries_never_reach_network():
    assert normalize_tjmg_cnj(FORMATTED) == CNJ
    assert normalize_tjmg_cnj(CNJ) == CNJ
    for value in ["5006259-18.2015.8.13.0145", "5006259-17.2015.8.26.0145", "abc"]:
        assert normalize_tjmg_cnj(value) is None

    class NoNetwork:
        source = "TJMG_UNIFIED"

        async def query(self, _number):
            pytest.fail("Unexpected upstream request")

    assert asyncio.run(ProcessQueryService(NoNetwork()).query("abc")).status == "INVALID_QUERY"


def test_normalization_movements_and_official_url():
    result = run(lambda request: response(request, records=[record()], moves=[
        {"data": "2025-01-02", "descricao": "Ato público", "evento": "1"},
        {"data": "2025-01-01", "descricao": "Distribuído", "complemento": "Público"},
    ], next_page=True))
    assert result.status == "SUCCESS_WITH_RESULTS"
    assert result.coverage.partial
    assert result.coverage.systems == ("PJE",)
    process = result.processes[0]
    assert process.case_class == "Classe de teste"
    assert process.subjects == (ProcessSubject("Assunto"),)
    assert process.distribution_date == "2023-05-08T00:00:00"
    assert process.active_parties == ("Parte A",)
    assert [m.description for m in process.movements] == ["Ato público", "Distribuído"]
    url = urlparse(process.official_url)
    assert url.scheme == "https" and url.netloc == "consulta.tjmg.jus.br"
    assert '"processoId":"123"' in parse_qs(url.query)["d"][0]


def test_missing_optional_fields_and_empty_movements():
    result = run(lambda request: response(request, records=[record(
        classe=None, assunto=None, poloAtivo=None, poloPassivo=None, ultimaMovimentacao=None)]))
    assert result.status == "SUCCESS_WITH_RESULTS"
    assert result.processes[0].case_class is None
    assert result.processes[0].subjects == ()
    assert result.processes[0].movements == ()


def test_subjects_preserve_primary_other_order_and_no_duplicates():
    result = run(lambda request: response(request, records=[record(
        assuntoPrincipal=["Indenização por Dano Moral", "Outro principal"],
        assunto=["Indenização por Dano Material", "Indenização por Dano Moral",
                 "Outro assunto", "Indenização por Dano Material"],
    )]))
    assert result.status == "SUCCESS_WITH_RESULTS"
    assert result.processes[0].subjects == (
        ProcessSubject("Indenização por Dano Moral", True),
        ProcessSubject("Outro principal", True),
        ProcessSubject("Indenização por Dano Material", False),
        ProcessSubject("Outro assunto", False),
    )
    single = run(lambda request: response(request, records=[record(
        assuntoPrincipal=[], assunto=["Assunto único"])]))
    assert single.processes[0].subjects == (ProcessSubject("Assunto único", False),)
    unknown = run(lambda request: response(request, records=[record(assunto=["Sem indicador"])]))
    assert unknown.processes[0].subjects == (ProcessSubject("Sem indicador"),)


def test_multiple_official_systems_preserve_separate_records():
    def handler(request):
        if request.url.path == "/processos":
            return response(request, records=[record(), record(id="456", sistema="SIAP")])
        assert request.url.path in (
            "/processos/PJE/123/movimentacoes", "/processos/SIAP/456/movimentacoes"
        )
        return httpx.Response(200, json={"values": [], "nextPage": False})

    result = run(handler)
    assert result.status == "SUCCESS_WITH_RESULTS"
    assert [p.official_identifier for p in result.processes] == ["PJE:123", "SIAP:456"]
    assert result.coverage.systems == ("PJE", "SIAP")


def test_not_found_and_restricted():
    assert run(lambda request: response(request, records=[])).status == "PROCESS_NOT_FOUND"
    restricted = run(lambda request: response(request, records=[record(segredoJustica=True)]))
    assert restricted.status == "ACCESS_RESTRICTED"
    assert restricted.processes == ()
    assert restricted.coverage.partial
    assert run(lambda request: response(request, records=[
        record(segredoJustica="false")])).status == "UPSTREAM_CHANGED"


@pytest.mark.parametrize("upstream,expected", [
    (httpx.Response(200, text="<html>changed</html>"), "UPSTREAM_CHANGED"),
    (httpx.Response(200, json={"unexpected": []}), "UPSTREAM_CHANGED"),
    (httpx.Response(200, headers={"Content-Type": "application/json"},
                    content=b" " * 1_000_001), "UPSTREAM_CHANGED"),
    (httpx.Response(429), "RATE_LIMITED"),
    (httpx.Response(403, text="challenge"), "ANTI_AUTOMATION_CHALLENGE"),
    (httpx.Response(503), "UPSTREAM_UNAVAILABLE"),
])
def test_upstream_failures_are_not_not_found(upstream, expected):
    result = run(lambda _request: upstream)
    assert result.status == expected
    assert result.processes == ()


def test_timeout_and_unexpected_movements():
    def timeout(_request):
        raise httpx.ReadTimeout("timeout")
    assert run(timeout).status == "UPSTREAM_UNAVAILABLE"

    def bad_movements(request):
        if request.url.path == "/processos":
            return response(request, records=[record()])
        return httpx.Response(200, json={"unexpected": []})
    assert run(bad_movements).status == "UPSTREAM_CHANGED"


def test_process_api_uses_separate_service(tmp_path):
    class Stub:
        source = "TJMG_UNIFIED"

        async def query(self, number):
            assert number == CNJ
            async with httpx.AsyncClient(base_url=API_URL, transport=httpx.MockTransport(
                lambda request: response(
                    request, records=[record(assuntoPrincipal=["Principal"], assunto=["Secundário"])]
                )
            )) as client:
                return await TJMGUnifiedProcessAdapter(client).query(number)

    api = TestClient(create_app(tmp_path / "api.sqlite3", process_adapter=Stub()))
    assert "TJMG" in api.get("/v1/capabilities").json()["process_queries"]
    assert "TJMG_UNIFIED" not in api.get("/v1/capabilities").json()["sources"]
    assert api.post("/v1/processes/query", json={"process_number": "bad"}).json()["status"] == "INVALID_QUERY"
    result = api.post("/v1/processes/query", json={"process_number": FORMATTED})
    assert result.status_code == 200 and result.json()["status"] == "SUCCESS_WITH_RESULTS"
    assert result.headers["cache-control"] == "no-store"
    assert result.json()["processes"][0]["subjects"] == [
        {"description": "Principal", "principal": True},
        {"description": "Secundário", "principal": False},
    ]


@pytest.mark.skipif(os.getenv("NEXO_TJMG_PROCESS_LIVE_TEST") != "1", reason="live opt-in only")
def test_live_official_public_process():
    result = asyncio.run(ProcessQueryService(TJMGUnifiedProcessAdapter()).query(FORMATTED))
    assert result.status == "SUCCESS_WITH_RESULTS"
    assert result.processes
    assert all(p.official_url.startswith("https://consulta.tjmg.jus.br/pesquisa?")
               and p.process_number == CNJ for p in result.processes)
    assert all(
        ProcessSubject("Indenização por Dano Moral", True) in process.subjects
        and ProcessSubject("Indenização por Dano Material", False) in process.subjects
        for process in result.processes
    )
