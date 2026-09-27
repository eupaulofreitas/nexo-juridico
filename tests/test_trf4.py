import asyncio
import os
from urllib.parse import urlparse

import httpx
import pytest
from nexo import trf4
from nexo.application import SearchOrchestrator
from nexo.domain import CourtSearchQuery, SearchStatus

QUERY = CourtSearchQuery("responsabilidade civil dano moral", ("TRF4",))
PROCESS_URL = (
    "http://www.trf4.jus.br/trf4/processos/acompanhamento/resultado_pesquisa.php"
    "?selForma=NU&selOrigem=TRF&txtValor=50035005420224047118"
)
FORM = '<form id="frmJurisprudenciaPesquisa"><input name="txtPesquisa"></form>'
CARD = f"""
<div id="bodyResultados"><div class="resultadoItem">
  <div class="resLabel">PROCESSO</div><div class="resValue"><div class="row">
    <a class="numero-processo" href="{PROCESS_URL}">5003500-54.2022.4.04.7118/TRF4</a>
    <span>AC - Apelação Cível</span>
  </div></div>
  <div class="resLabel">ÓRGÃO JULGADOR</div><div class="resValue">4ª Turma</div>
  <div class="resLabel">DATA DO JULGAMENTO</div><div class="resValue">23/09/2026</div>
  <div class="resLabel">DATA DA PUBLICAÇÃO</div><div class="resValue">23/09/2026</div>
  <div class="resLabel">RELATOR</div><div class="resValue">SÉRGIO RENATO TEJADA GARCIA</div>
  <div class="resLabel">EMENTA</div><div class="resValue">DIREITO CIVIL. DANO MORAL.</div>
</div></div>
"""


def search_with_transport(monkeypatch, handler, query=QUERY):
    real_client = httpx.AsyncClient
    transport = httpx.MockTransport(handler)
    monkeypatch.setattr(
        trf4.httpx, "AsyncClient", lambda **kwargs: real_client(transport=transport, **kwargs)
    )
    return asyncio.run(trf4.TRF4Adapter().search(query))


def test_trf4_public_form_post_and_normalization(monkeypatch):
    requests = []

    def handler(request):
        requests.append(request)
        if request.method == "GET":
            assert str(request.url) == trf4.TRF4Adapter.form_url
            return httpx.Response(200, content=FORM.encode("iso-8859-1"))
        assert str(request.url) == trf4.TRF4Adapter.results_url
        body = request.content.decode()
        assert "txtPesquisa=responsabilidade+civil+dano+moral" in body
        assert "selOrigem%5B%5D=1" in body
        assert "selTipoDocumento%5B%5D=1" in body
        assert "rdoCampo=E" in body
        return httpx.Response(200, content=CARD.encode("iso-8859-1"))

    result = search_with_transport(monkeypatch, handler)
    assert len(requests) == 2
    assert result.sources[0].status == SearchStatus.SUCCESS_WITH_RESULTS
    assert len(result.decisions) == 1
    decision = result.decisions[0]
    assert decision.source == decision.court == "TRF4"
    assert decision.official is True
    assert decision.process_number == "5003500-54.2022.4.04.7118"
    assert decision.case_class == "AC - Apelação Cível"
    assert decision.chamber == "4ª Turma"
    assert decision.rapporteur == "SÉRGIO RENATO TEJADA GARCIA"
    assert decision.judgment_date == decision.publication_date == "2026-09-23"
    assert decision.summary == "DIREITO CIVIL. DANO MORAL."
    assert decision.official_url == PROCESS_URL
    assert decision.full_text_url is None
    assert decision.original_query == QUERY.text


def test_trf4_valid_empty_response(monkeypatch):
    result = search_with_transport(
        monkeypatch,
        lambda request: httpx.Response(
            200,
            content=(FORM if request.method == "GET" else
                     '<div id="bodyResultados">0 documentos encontrados</div>').encode("iso-8859-1"),
        ),
    )
    assert result.sources[0].status == SearchStatus.SUCCESS_EMPTY
    assert not result.decisions


def test_trf4_changed_result_is_not_empty(monkeypatch):
    result = search_with_transport(
        monkeypatch,
        lambda request: httpx.Response(
            200,
            content=(FORM if request.method == "GET" else
                     '<div id="bodyResultados">alterado</div>').encode("iso-8859-1"),
        ),
    )
    assert result.sources[0].status == SearchStatus.UPSTREAM_CHANGED


def test_trf4_rejects_nonofficial_link(monkeypatch):
    result = search_with_transport(
        monkeypatch,
        lambda request: httpx.Response(
            200,
            content=(FORM if request.method == "GET" else
                     CARD.replace(PROCESS_URL, "https://example.com/decision")).encode("iso-8859-1"),
        ),
    )
    assert result.sources[0].status == SearchStatus.UPSTREAM_CHANGED


@pytest.mark.parametrize("code,expected", [
    (403, SearchStatus.UPSTREAM_CHANGED),
    (429, SearchStatus.RATE_LIMITED),
    (503, SearchStatus.UPSTREAM_UNAVAILABLE),
])
def test_trf4_http_failure(monkeypatch, code, expected):
    result = search_with_transport(monkeypatch, lambda request: httpx.Response(code))
    assert result.sources[0].status == expected


def test_trf4_timeout(monkeypatch):
    def handler(request):
        raise httpx.ReadTimeout("test timeout", request=request)

    result = search_with_transport(monkeypatch, handler)
    assert result.sources[0].status == SearchStatus.UPSTREAM_UNAVAILABLE


def test_trf4_failure_is_isolated_from_stj(monkeypatch):
    class STJEmpty:
        source = "STJ"

        async def search(self, query):
            from nexo.domain import SearchResult, SearchSourceStatus

            return SearchResult(query, sources=(SearchSourceStatus("STJ", SearchStatus.SUCCESS_EMPTY),))

    def handler(request):
        return httpx.Response(503)

    real_client = httpx.AsyncClient
    monkeypatch.setattr(
        trf4.httpx, "AsyncClient", lambda **kwargs: real_client(transport=httpx.MockTransport(handler), **kwargs)
    )
    query = CourtSearchQuery(QUERY.text, ("STJ", "TRF4"))
    result = asyncio.run(SearchOrchestrator([STJEmpty(), trf4.TRF4Adapter()]).search(query))
    assert [source.status for source in result.sources] == [
        SearchStatus.SUCCESS_EMPTY, SearchStatus.UPSTREAM_UNAVAILABLE,
    ]


@pytest.mark.skipif(os.getenv("NEXO_TRF4_LIVE_TEST") != "1", reason="live opt-in only")
def test_trf4_live_official_jurisprudence():
    result = asyncio.run(trf4.TRF4Adapter().search(QUERY))
    assert result.sources[0].status == SearchStatus.SUCCESS_WITH_RESULTS
    decision = result.decisions[0]
    assert decision.court == "TRF4" and decision.process_number and decision.summary
    assert urlparse(decision.official_url).hostname == "www.trf4.jus.br"
