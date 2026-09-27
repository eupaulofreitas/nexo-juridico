from dataclasses import asdict
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, StringConstraints

from .application import CourtAdapter
from .bootstrap import build_services
from .domain import CourtSearchQuery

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


def create_app(
    db_path: Path | None = None, adapters: list[CourtAdapter] | None = None, provider=None
) -> FastAPI:
    services = build_services(db_path, adapters, provider)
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
                "STJ": "Dados Abertos oficiais; consulta sob demanda de até 6 arquivos mensais recentes, com cobertura limitada aos órgãos e recursos efetivamente consultados.",
                "TRF4": "eproc público; até 3 páginas e 30 acórdãos do TRF4 pesquisados na ementa.",
                "Falcão": "Portal acessível no navegador; integração de backend não validada.",
            },
            "advisor": advisor.status(),
            "persistent_jurisprudence": False,
        }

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
        query = CourtSearchQuery(body.query, tuple(body.sources))
        return asdict(await search.search(query))

    return app


app = create_app()
