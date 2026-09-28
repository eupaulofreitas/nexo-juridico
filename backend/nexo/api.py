from dataclasses import asdict
from pathlib import Path
from typing import Annotated

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel, Field, StringConstraints

from .application import CourtAdapter, ProcessQueryAdapter
from .bootstrap import build_services
from .domain import CourtSearchQuery, STJSearchFilters
from .stj import STJAdapter

NonEmpty = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
OptionalText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)]


class CaseCreate(BaseModel):
    title: NonEmpty
    practice_area: NonEmpty
    client_name: OptionalText | None = None
    process_number: OptionalText | None = None


class CaseUpdate(BaseModel):
    title: NonEmpty | None = None
    practice_area: NonEmpty | None = None
    client_name: OptionalText | None = None
    process_number: OptionalText | None = None


class MessageRequest(BaseModel):
    content: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=12000)
    ]


class SearchRequest(BaseModel):
    query: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=300)]
    sources: list[str] = Field(default_factory=list, max_length=4)
    stj: "STJSearchRequest | None" = None


class ProcessQueryRequest(BaseModel):
    process_number: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=32)]


class STJSearchRequest(BaseModel):
    date_from: str | None = None
    date_to: str | None = None
    court_bodies: list[str] = Field(default_factory=list, max_length=10)
    max_resources: int | None = Field(default=None, ge=1, le=6)
    max_total_bytes: int | None = Field(default=None, ge=1, le=20_000_000)
    global_timeout: float | None = Field(default=None, gt=0, le=45)


def create_app(
    db_path: Path | None = None, adapters: list[CourtAdapter] | None = None, provider=None,
    process_adapter: ProcessQueryAdapter | None = None,
) -> FastAPI:
    services = build_services(db_path, adapters, provider, process_adapter)
    cases, advisor, search = services.cases, services.advisor, services.search
    app = FastAPI(title="Nexo Jurídico", version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
        allow_methods=["GET", "POST", "PATCH"],
        allow_headers=["Content-Type"],
    )

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.get("/v1/capabilities")
    def capabilities():
        return {
            "sources": list(search.adapters),
            "source_details": {
                "STJ": "Dados Abertos oficiais; filtros opcionais de órgão e período. Sem filtros, consulta somente o mês de arquivo mais recente, dentro dos limites.",
                "TRF4": "eproc público; até 3 páginas e 30 acórdãos do TRF4 pesquisados na ementa.",
                "TJSP": "eproc público de 2º grau; até 3 páginas e 30 acórdãos na ementa. Cobertura parcial, sem todo o acervo histórico do TJSP.",
                "Falcão": "Portal acessível no navegador; integração de backend não validada.",
            },
            "advisor": advisor.status(),
            "persistent_jurisprudence": False,
            "process_queries": {"TJMG": "Consulta processual pública unificada por CNJ; cobertura parcial e sem documentos."},
        }

    @app.get("/v1/stj/court-bodies")
    async def stj_court_bodies():
        adapter = search.adapters.get("STJ")
        if not isinstance(adapter, STJAdapter):
            raise HTTPException(503, "Fonte STJ indisponível")
        try:
            organs = await adapter.available_court_bodies()
        except (httpx.RequestError, ValueError, TypeError) as exc:
            raise HTTPException(503, "Catálogo do STJ indisponível") from exc
        return {"court_bodies": organs, "note": "Conjuntos presentes no catálogo oficial; cada pesquisa aplica limites de recursos e tempo."}

    @app.get("/v1/cases")
    def list_cases():
        return [asdict(case) for case in cases.list()]

    @app.post("/v1/cases", status_code=201)
    def create_case(body: CaseCreate):
        return asdict(cases.create(**body.model_dump()))

    @app.get("/v1/cases/{case_id}")
    def get_case(case_id: str):
        case = cases.get(case_id)
        if case is None:
            raise HTTPException(404, "Caso não encontrado")
        return asdict(case)

    @app.patch("/v1/cases/{case_id}")
    def update_case(case_id: str, body: CaseUpdate):
        changes = body.model_dump(exclude_unset=True)
        if changes.get("title") is None and "title" in changes:
            raise HTTPException(422, "Título inválido")
        if changes.get("practice_area") is None and "practice_area" in changes:
            raise HTTPException(422, "Área inválida")
        case = cases.update(case_id, changes)
        if case is None:
            raise HTTPException(404, "Caso não encontrado")
        return asdict(case)

    @app.post("/v1/cases/{case_id}/refresh-process-data")
    async def refresh_case_process_data(case_id: str, response: Response):
        response.headers["Cache-Control"] = "no-store"
        result = await services.case_process_refresh.refresh(case_id)
        if result is None:
            raise HTTPException(404, "Caso não encontrado")
        return asdict(result)

    @app.get("/v1/advisors")
    def advisors():
        return [
            {
                "id": advisor.advisor.id,
                "name": advisor.advisor.name,
                "practice_area": advisor.advisor.practice_area,
                "status": advisor.status(),
            }
        ]

    @app.get("/v1/cases/{case_id}/conversation")
    def conversation(case_id: str):
        history = advisor.history(case_id)
        if history is None:
            raise HTTPException(404, "Caso não encontrado")
        return [asdict(message) for message in history]

    @app.post("/v1/cases/{case_id}/messages")
    async def send_message(case_id: str, body: MessageRequest):
        if advisor.status() != "READY":
            raise HTTPException(503, "CONFIGURATION_REQUIRED")
        try:
            messages = await advisor.send(case_id, body.content)
        except Exception as exc:
            raise HTTPException(502, "O assessor está indisponível no momento") from exc
        if messages is None:
            raise HTTPException(404, "Caso não encontrado")
        return [asdict(message) for message in messages]

    @app.post("/v1/search")
    async def court_search(body: SearchRequest):
        stj = STJSearchFilters(
            date_from=body.stj.date_from,
            date_to=body.stj.date_to,
            court_bodies=tuple(body.stj.court_bodies),
            max_resources=body.stj.max_resources,
            max_total_bytes=body.stj.max_total_bytes,
            global_timeout=body.stj.global_timeout,
        ) if body.stj else None
        query = CourtSearchQuery(body.query, tuple(body.sources), stj)
        return asdict(await search.search(query))

    @app.post("/v1/processes/query")
    async def process_query(body: ProcessQueryRequest, response: Response):
        response.headers["Cache-Control"] = "no-store"
        return asdict(await services.process_query.query(body.process_number))

    @app.get("/v1/decisions/{export_id}/pdf")
    def decision_pdf(export_id: str):
        exported = services.pdf_exporter.export(export_id)
        if exported is None:
            raise HTTPException(404, "Exportação indisponível ou expirada. Faça a pesquisa novamente.")
        content, filename = exported
        return Response(
            content, media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{filename}"',
                     "Cache-Control": "no-store"},
        )

    return app


app = create_app()
