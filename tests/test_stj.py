import asyncio
import os

import httpx
import pytest
from nexo import stj
from nexo.domain import CourtSearchQuery, SearchStatus

RESOURCE_URL = (
    "https://dadosabertos.web.stj.jus.br/dataset/example/resource/example/"
    "download/20260831.json"
)
QUERY = CourtSearchQuery("responsabilidade civil dano moral", ("STJ",))
RECORD = {
    "id": "1457069",
    "numeroProcesso": "2991819",
    "descricaoClasse": "AGRAVO INTERNO NO AGRAVO EM RECURSO ESPECIAL",
    "nomeOrgaoJulgador": "QUARTA TURMA",
    "ministroRelator": "JOÃO OTÁVIO DE NORONHA",
    "dataDecisao": "20260812",
    "dataPublicacao": "DJEN DATA:17/08/2026",
    "tipoDeDecisao": "ACÓRDÃO",
    "ementa": "RESPONSABILIDADE CIVIL. DANO MORAL. AGRAVO INTERNO DESPROVIDO.",
}


def catalog(url=RESOURCE_URL, size=1000):
    return {
        "success": True,
        "result": {
            "name": stj.STJAdapter.dataset,
            "resources": [
                {"name": "20260731.json", "url": url.replace("20260831", "20260731"), "size": size},
                {"name": "20260831.json", "url": url, "size": size},
            ],
        },
    }


def search_with_transport(monkeypatch, handler, query=QUERY):
    real_client = httpx.AsyncClient
    transport = httpx.MockTransport(handler)
    monkeypatch.setattr(
        stj.httpx, "AsyncClient", lambda **kwargs: real_client(transport=transport, **kwargs)
    )
    return asyncio.run(stj.STJAdapter().search(query))


def test_stj_parses_and_normalizes_official_record(monkeypatch):
    def handler(request):
        if request.url.path.endswith("package_show"):
            assert request.url.params["id"] == stj.STJAdapter.dataset
            return httpx.Response(200, json=catalog())
        assert str(request.url) == RESOURCE_URL
        return httpx.Response(200, json=[RECORD])

    result = search_with_transport(monkeypatch, handler)
    assert result.sources[0].status == SearchStatus.SUCCESS_WITH_RESULTS
    assert "Cobertura parcial" in result.sources[0].message
    assert len(result.decisions) == 1
    decision = result.decisions[0]
    assert decision.source == "STJ" and decision.official is True
    assert decision.official_identifier == "1457069"
    assert decision.official_url == RESOURCE_URL
    assert decision.process_number == "2991819"
    assert decision.case_class == RECORD["descricaoClasse"]
    assert decision.rapporteur == RECORD["ministroRelator"]
    assert decision.chamber == "QUARTA TURMA"
    assert decision.judgment_date == "2026-08-12"
    assert decision.publication_date == "2026-08-17"
    assert decision.summary == RECORD["ementa"]
    assert decision.full_text_url is None
    assert decision.original_query == QUERY.text
    assert decision.executed_query == "ementa: responsabilidade E civil E dano E moral"


def test_stj_valid_file_without_matches_is_empty_only_for_partial_coverage(monkeypatch):
    def handler(request):
        if request.url.path.endswith("package_show"):
            return httpx.Response(200, json=catalog())
        return httpx.Response(200, json=[RECORD])

    query = CourtSearchQuery("termo inexistente", ("STJ",))
    result = search_with_transport(monkeypatch, handler, query)
    assert result.sources[0].status == SearchStatus.SUCCESS_EMPTY
    assert "Quarta Turma" in result.sources[0].message
    assert result.decisions == ()


def test_stj_changed_data_shape_is_not_empty(monkeypatch):
    def handler(request):
        if request.url.path.endswith("package_show"):
            return httpx.Response(200, json=catalog())
        return httpx.Response(200, json={"unexpected": []})

    result = search_with_transport(monkeypatch, handler)
    assert result.sources[0].status == SearchStatus.UPSTREAM_CHANGED


def test_stj_challenge_is_reported_without_parsing(monkeypatch):
    result = search_with_transport(
        monkeypatch,
        lambda request: httpx.Response(403, headers={"Cf-Mitigated": "challenge"}),
    )
    assert result.sources[0].status == SearchStatus.ANTI_AUTOMATION_CHALLENGE
    assert result.decisions == ()


def test_stj_timeout_is_unavailable(monkeypatch):
    def handler(request):
        raise httpx.ReadTimeout("synthetic timeout", request=request)

    result = search_with_transport(monkeypatch, handler)
    assert result.sources[0].status == SearchStatus.UPSTREAM_UNAVAILABLE


def test_stj_rejects_nonofficial_resource_url(monkeypatch):
    def handler(request):
        return httpx.Response(200, json=catalog(url="https://example.com/20260831.json"))

    result = search_with_transport(monkeypatch, handler)
    assert result.sources[0].status == SearchStatus.UPSTREAM_CHANGED


@pytest.mark.skipif(os.getenv("NEXO_STJ_LIVE_TEST") != "1", reason="live opt-in only")
def test_stj_live_official_open_data():
    result = asyncio.run(stj.STJAdapter().search(QUERY))
    assert result.sources[0].status == SearchStatus.SUCCESS_WITH_RESULTS
    assert result.decisions
    decision = result.decisions[0]
    assert decision.process_number and decision.summary
    assert decision.official_url.startswith("https://dadosabertos.web.stj.jus.br/")
