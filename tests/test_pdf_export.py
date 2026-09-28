import os
import re
import time
from io import BytesIO

import httpx
import pytest
from fastapi.testclient import TestClient
from nexo import stj
from nexo.api import create_app
from nexo.application import DecisionPdfExporter, EphemeralDecisionStore
from nexo.domain import CourtDecision
from nexo.pdf import NOTICE, ReportLabDecisionPdfRenderer
from pypdf import PdfReader

RESOURCE = (
    "https://dadosabertos.web.stj.jus.br/dataset/espelhos-de-acordaos-terceira-turma/"
    "resource/example/download/20260831.json"
)
RECORD = {
    "id": "1460095", "numeroProcesso": "2230535", "numeroRegistro": "202503222257",
    "siglaClasse": "REsp", "descricaoClasse": "RECURSO ESPECIAL",
    "nomeOrgaoJulgador": "TERCEIRA TURMA", "ministroRelator": "MOURA RIBEIRO",
    "dataDecisao": "20260812", "dataPublicacao": "DJEN DATA:17/08/2026",
    "tipoDeDecisao": "ACÓRDÃO", "ementa": "RESPONSABILIDADE CIVIL. DANO MORAL. AÇÃO.",
    "decisao": "A Turma, por unanimidade, conheceu do recurso.",
    "referenciasLegislativas": ["Código Civil, art. 186"],
    "jurisprudenciaCitada": "REsp de exemplo para teste local",
}


def text_of(content: bytes) -> tuple[str, int]:
    reader = PdfReader(BytesIO(content))
    return "\n".join(page.extract_text() for page in reader.pages), len(reader.pages)


def test_pdf_endpoint_contains_official_data_and_notices(monkeypatch, tmp_path):
    original = httpx.AsyncClient

    def handler(request):
        if request.url.path.endswith("package_search"):
            return httpx.Response(200, json={"success": True, "result": {"results": [{
                "name": "espelhos-de-acordaos-terceira-turma",
                "resources": [{"name": "20260831.json", "url": RESOURCE, "size": 1000}],
            }]}})
        assert str(request.url) == RESOURCE
        return httpx.Response(200, json=[RECORD])

    transport = httpx.MockTransport(handler)
    monkeypatch.setattr(stj.httpx, "AsyncClient",
                        lambda **kwargs: original(transport=transport, **kwargs))
    api = TestClient(create_app(tmp_path / "api.sqlite3"))
    response = api.post("/v1/search", json={"query": "responsabilidade civil dano moral",
                                             "sources": ["STJ"]})
    assert response.status_code == 200
    decision = response.json()["decisions"][0]
    assert decision["export_id"] and decision["official_url"] == RESOURCE
    assert api.get(f'/v1/decisions/{decision["official_identifier"]}/pdf').status_code == 404
    pdf = api.get(f'/v1/decisions/{decision["export_id"]}/pdf')
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.headers["content-disposition"] == 'attachment; filename="STJ_REsp_2230535_1460095.pdf"'
    assert pdf.headers["cache-control"] == "no-store"
    assert pdf.content.startswith(b"%PDF-") and len(pdf.content) > 1000
    extracted, pages = text_of(pdf.content)
    assert 1 <= pages <= 4
    for expected in (
        "1460095", "2230535", "202503222257", "TERCEIRA TURMA", "MOURA RIBEIRO",
        "RESPONSABILIDADE CIVIL", "A Turma, por unanimidade", "Código Civil, art. 186",
        "REsp de exemplo",
    ):
        assert expected in extracted
    assert RESOURCE in extracted.replace("\n", "")
    assert NOTICE in re.sub(r"\s+", " ", extracted)
    assert api.get("/v1/decisions/https:%2F%2Fexample.com/pdf").status_code == 404


def test_optional_fields_omitted_and_unsafe_text_escaped():
    store = EphemeralDecisionStore()
    decision = CourtDecision(
        source="STJ", official=True, retrieved_at="2026-09-27T12:00:00+00:00",
        original_query="ação", executed_query="ementa: ação", official_identifier="12",
        official_url=RESOURCE, process_number="../123", chamber="TERCEIRA TURMA",
        summary="AÇÃO <script>alert('x')</script> & danos " + ("longo " * 6500),
    )
    token = store.put(decision, {"siglaClasse": "REsp", "decisao": "Decisão com acentuação."})
    assert token
    exported = DecisionPdfExporter(store, ReportLabDecisionPdfRenderer()).export(token)
    assert exported is not None
    content, filename = exported
    assert filename == "STJ_REsp_123_12.pdf"
    extracted, pages = text_of(content)
    assert pages > 1
    assert "AÇÃO <script>alert('x')</script> & danos" in extracted
    assert "Decisão com acentuação." in extracted
    assert "Não informado" not in extracted
    assert "Jurisprudência citada" not in extracted
    assert "https://example.com" not in extracted


def test_expired_and_oversized_exports_are_unavailable(monkeypatch):
    store = EphemeralDecisionStore(ttl_seconds=1, max_items=1, max_item_chars=200)
    decision = CourtDecision(
        source="STJ", official=True, retrieved_at="now", original_query="q",
        executed_query="q", official_identifier="12", official_url=RESOURCE,
    )
    assert store.put(decision, {"decisao": "x" * 300}) is None
    start = time.monotonic()
    monkeypatch.setattr("nexo.application.time.monotonic", lambda: start)
    token = store.put(decision, {})
    assert token and store.get(token) is not None
    monkeypatch.setattr("nexo.application.time.monotonic", lambda: start + 2)
    assert store.get(token) is None
    assert DecisionPdfExporter(store, ReportLabDecisionPdfRenderer()).export(token) is None
    assert DecisionPdfExporter(store, ReportLabDecisionPdfRenderer()).export("../etc/passwd") is None
    assert store.put(CourtDecision(
        source="STJ", official=True, retrieved_at="now", original_query="q",
        executed_query="q", official_identifier="12", official_url="https://example.com/a.json",
    ), {}) is None


@pytest.mark.skipif(os.getenv("NEXO_STJ_PDF_LIVE_TEST") != "1", reason="live opt-in only")
def test_live_official_stj_result_exports_pdf(tmp_path):
    api = TestClient(create_app(tmp_path / "live.sqlite3"))
    result = api.post("/v1/search", json={
        "query": "responsabilidade civil dano moral", "sources": ["STJ"],
        "stj": {"date_from": "2026-08-01", "date_to": "2026-08-31",
                "court_bodies": ["Terceira Turma"], "max_resources": 1},
    })
    assert result.status_code == 200
    assert result.json()["sources"][0]["status"] == "SUCCESS_WITH_RESULTS"
    decision = next(d for d in result.json()["decisions"]
                    if d["official_identifier"] == "1460095")
    assert decision["process_number"] == "2230535"
    pdf = api.get(f'/v1/decisions/{decision["export_id"]}/pdf')
    assert pdf.status_code == 200
    text, pages = text_of(pdf.content)
    assert 1 <= pages <= 8
    for value in ("1460095", "2230535", "MOURA RIBEIRO", "TERCEIRA TURMA",
                  "202503222257", "Superior Tribunal de Justiça"):
        assert value in text
    assert NOTICE in re.sub(r"\s+", " ", text)
    assert decision["official_url"] in text.replace("\n", "")
