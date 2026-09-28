"""Contract tests for the bounded public TJSP eproc adapter."""

import asyncio
import os
from urllib.parse import urlparse

import httpx
import pytest
from nexo import tjsp
from nexo.application import SearchOrchestrator
from nexo.domain import CourtSearchQuery, SearchResult, SearchSourceStatus, SearchStatus

ORIGINAL_CLIENT = httpx.AsyncClient
QUERY = CourtSearchQuery("responsabilidade civil dano moral", ("TJSP",))
IDENTIFIER = "611790367391387166433632836691"
PROCESS = "4009585-97.2025.8.26.0562"
PROCESS_URL = (
    "https://eproc2g-consulta.tjsp.jus.br/eproc/externo_controlador.php"
    "?acao=tjsp@consulta_publica_eproc/exibir_processo&num_processo=40095859720258260562"
)
DETAIL_URL = (
    "https://eproc1g.tjsp.jus.br/eproc/externo_controlador.php"
    "?acao=jurisprudencia@jurisprudencia/download_inteiro_teor"
    f"&id_jurisprudencia={IDENTIFIER}&termosPesquisados=Y2l2aWw="
)
FORM = '<form id="frmJurisprudenciaPesquisa"><input name="txtPesquisa"></form>'


def page_html(page=1, total=1, identifier=IDENTIFIER, detail=DETAIL_URL,
              process_url=PROCESS_URL, summary="DIREITO CIVIL. DANO MORAL."):
    card = f'''<div class="resultadoItem" id="resultado{identifier}">
      <a class="inteiroTeor" data-link="{detail}"></a>
      <div class="resLabel">PROCESSO</div><div class="resValue"><div class="row">
        <a class="numero-processo" href="{process_url}">{PROCESS}/TJSP</a>
        <span>ApCiv - Apelação</span></div></div>
      <div class="resLabel">ÓRGÃO JULGADOR</div><div class="resValue">3ª Câmara</div>
      <div class="resLabel">DATA DO JULGAMENTO</div><div class="resValue">26/09/2026</div>
      <div class="resLabel">DATA DA PUBLICAÇÃO</div><div class="resValue">27/09/2026</div>
      <div class="resLabel">RELATORA</div><div class="resValue">MARIA JOSÉ</div>
      <div class="resLabel">EMENTA</div><div class="resValue">{summary}</div>
    </div>'''
    return f'''<form id="frmJurisprudenciaResultado">
      <input name="txtPesquisa" value="responsabilidade civil dano moral">
      <input name="selOrigem[]" value="5"><input name="selTipoDocumento[]" value="1">
      <input name="rdoCampo" value="E">
      <select name="selTamanhoPagina"><option selected value="10">10</option></select>
      <input name="hdnUrlPaginar" value="externo_controlador.php?acao=jurisprudencia@jurisprudencia/ajax_paginar_resultado">
      <input name="hdnPaginaAtual" value="{page}"><input name="hdnTotalPaginas" value="{total}">
      <input name="hdnTotalResultado" value="{total * 10}">
      <div id="bodyResultados">{card}</div></form>'''


def search(monkeypatch, handler, **limits):
    transport = httpx.MockTransport(handler)
    monkeypatch.setattr(tjsp.httpx, "AsyncClient",
                        lambda **kwargs: ORIGINAL_CLIENT(transport=transport, **kwargs))
    return asyncio.run(tjsp.TJSPAdapter(**limits).search(QUERY))


def test_public_post_normalizes_official_result(monkeypatch):
    requests = []

    def handler(request):
        requests.append(request)
        if request.method == "GET":
            assert str(request.url) == tjsp.TJSPAdapter.form_url
            return httpx.Response(200, content=FORM.encode("iso-8859-1"))
        assert str(request.url) == tjsp.TJSPAdapter.results_url
        body = request.content.decode()
        assert "selOrigem%5B%5D=5" in body
        assert "selTipoDocumento%5B%5D=1" in body
        assert "rdoCampo=E" in body
        return httpx.Response(200, content=page_html().encode("iso-8859-1"))

    result = search(monkeypatch, handler)
    assert len(requests) == 2
    assert result.sources[0].status == SearchStatus.SUCCESS_WITH_RESULTS
    assert "Cobertura parcial" in result.sources[0].message
    decision = result.decisions[0]
    assert decision.source == decision.court == "TJSP" and decision.official
    assert decision.process_number == PROCESS and decision.case_class == "ApCiv - Apelação"
    assert decision.chamber == "3ª Câmara" and decision.rapporteur == "MARIA JOSÉ"
    assert decision.judgment_date == "2026-09-26" and decision.publication_date == "2026-09-27"
    assert decision.decision_type == "Acórdão" and decision.summary == "DIREITO CIVIL. DANO MORAL."
    assert decision.official_identifier == IDENTIFIER
    assert decision.official_url == decision.full_text_url == DETAIL_URL
    assert decision.process_url == PROCESS_URL


def test_pagination_and_deduplication(monkeypatch):
    requests = []

    def handler(request):
        requests.append(request)
        if request.method == "GET":
            return httpx.Response(200, content=FORM.encode())
        if str(request.url) == tjsp.TJSPAdapter.results_url:
            html = page_html(total=3)
        else:
            assert str(request.url) == tjsp.TJSPAdapter.pages_url
            page = 2 if b"hdnPaginaAtual=2" in request.content else 3
            html = page_html(page=page, total=3,
                             identifier=str(int(IDENTIFIER) + 1) if page == 2 else IDENTIFIER)
        return httpx.Response(200, content=html.encode("iso-8859-1"))

    result = search(monkeypatch, handler)
    assert len(requests) == 4
    assert len(result.decisions) == 2
    assert result.decisions[1].executed_query.endswith("página: 2")
    result = search(monkeypatch, handler, max_results=1)
    assert len(result.decisions) == 1


def test_empty_and_changed_are_distinct(monkeypatch):
    def response(html):
        return lambda request: httpx.Response(
            200, content=(FORM if request.method == "GET" else html).encode("iso-8859-1")
        )

    assert search(monkeypatch, response('<div id="bodyResultados">0 documentos encontrados</div>')).sources[0].status == SearchStatus.SUCCESS_EMPTY
    assert search(monkeypatch, response('<div id="bodyResultados">novo formato</div>')).sources[0].status == SearchStatus.UPSTREAM_CHANGED


@pytest.mark.parametrize("code, expected", [
    (429, SearchStatus.RATE_LIMITED), (503, SearchStatus.UPSTREAM_UNAVAILABLE),
    (403, SearchStatus.UPSTREAM_CHANGED),
])
def test_http_status(monkeypatch, code, expected):
    assert search(monkeypatch, lambda request: httpx.Response(code)).sources[0].status == expected


def test_challenge_and_timeout(monkeypatch):
    assert search(monkeypatch, lambda request: httpx.Response(
        403, headers={"cf-mitigated": "challenge"}
    )).sources[0].status == SearchStatus.ANTI_AUTOMATION_CHALLENGE

    def timeout(request):
        raise httpx.ReadTimeout("timeout", request=request)

    assert search(monkeypatch, timeout).sources[0].status == SearchStatus.UPSTREAM_UNAVAILABLE


def test_optional_fields_and_unofficial_links(monkeypatch):
    html = page_html(detail="https://example.com/decision", process_url=PROCESS_URL,
                     summary="PRESCRIÇÃO BANCÁRIA.")
    html = html.replace('<div class="resLabel">RELATORA</div><div class="resValue">MARIA JOSÉ</div>', '')
    result = search(monkeypatch, lambda request: httpx.Response(
        200, content=(FORM if request.method == "GET" else html).encode("iso-8859-1")
    ))
    decision = result.decisions[0]
    assert decision.rapporteur is None and decision.summary == "PRESCRIÇÃO BANCÁRIA."
    assert decision.official_url is decision.full_text_url is None
    assert decision.process_url == PROCESS_URL


def test_wrong_process_link_rejects_result(monkeypatch):
    html = page_html(process_url="https://example.com/process")
    result = search(monkeypatch, lambda request: httpx.Response(
        200, content=(FORM if request.method == "GET" else html).encode("iso-8859-1")
    ))
    assert result.sources[0].status == SearchStatus.UPSTREAM_CHANGED


def test_federated_failure_is_isolated(monkeypatch):
    class STJEmpty:
        source = "STJ"

        async def search(self, query):
            return SearchResult(query, sources=(SearchSourceStatus("STJ", SearchStatus.SUCCESS_EMPTY),))

    monkeypatch.setattr(tjsp.httpx, "AsyncClient", lambda **kwargs: ORIGINAL_CLIENT(
        transport=httpx.MockTransport(lambda request: httpx.Response(503)), **kwargs
    ))
    query = CourtSearchQuery(QUERY.text, ("STJ", "TJSP"))
    result = asyncio.run(SearchOrchestrator([STJEmpty(), tjsp.TJSPAdapter()]).search(query))
    assert [source.status for source in result.sources] == [
        SearchStatus.SUCCESS_EMPTY, SearchStatus.UPSTREAM_UNAVAILABLE,
    ]


@pytest.mark.skipif(os.getenv("NEXO_TJSP_LIVE_TEST") != "1", reason="live opt-in only")
def test_tjsp_live_official_jurisprudence():
    result = asyncio.run(tjsp.TJSPAdapter(max_pages=2, max_results=12).search(QUERY))
    assert result.sources[0].status == SearchStatus.SUCCESS_WITH_RESULTS
    assert 10 < len(result.decisions) <= 12
    assert any(decision.executed_query.endswith("página: 2") for decision in result.decisions)
    decision = result.decisions[0]
    assert decision.process_number and decision.summary and decision.official_identifier
    assert urlparse(decision.full_text_url).hostname == "eproc1g.tjsp.jus.br"
    assert urlparse(decision.process_url).hostname == "eproc2g-consulta.tjsp.jus.br"
    with httpx.Client(timeout=20, follow_redirects=False) as client:
        detail = client.get(decision.full_text_url)
    assert detail.status_code == 200 and decision.process_number.encode() in detail.content
