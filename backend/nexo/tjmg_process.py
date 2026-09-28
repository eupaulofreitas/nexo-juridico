"""On-demand public process lookup through TJMG's unified consultation service."""

import asyncio
import json
import re
from datetime import UTC, datetime
from urllib.parse import urlencode

import httpx

from .domain import (
    ProcessCoverage,
    ProcessMovement,
    ProcessQueryResult,
    ProcessSubject,
    PublicProcess,
)

API_URL = "https://consulta-processual-api.tjmg.jus.br"
PORTAL_URL = "https://consulta.tjmg.jus.br/pesquisa"
MAX_PROCESSES = 5
MAX_MOVEMENTS = 20
MAX_BYTES = 1_000_000


class UpstreamChanged(Exception):
    pass


def _text(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    return value.strip() or None


def _strings(value: object) -> tuple[str, ...]:
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        return ()
    return tuple(item.strip() for item in value if item.strip())


def _subjects(record: dict) -> tuple[ProcessSubject, ...]:
    primary = record.get("assuntoPrincipal")
    primary_known = isinstance(primary, list)
    subjects: list[ProcessSubject] = []
    seen: set[str] = set()
    groups = (
        (_strings(primary), True),
        (_strings(record.get("assunto")), False if primary_known else None),
    )
    for descriptions, principal in groups:
        for description in descriptions:
            if description not in seen:
                subjects.append(ProcessSubject(description, principal))
                seen.add(description)
    return tuple(subjects)


def _json(response: httpx.Response, content: bytes) -> dict:
    if "application/json" not in response.headers.get(
        "content-type", ""
    ).lower():
        raise UpstreamChanged
    try:
        payload = json.loads(content)
    except (ValueError, UnicodeError) as exc:
        raise UpstreamChanged from exc
    if not isinstance(payload, dict):
        raise UpstreamChanged
    return payload


def _official_url(number: str, process_id: str) -> str:
    formatted = f"{number[:7]}-{number[7:9]}.{number[9:13]}.{number[13]}.{number[14:16]}.{number[16:]}"
    query = {"numeroProcesso": [formatted], "page": 0, "exclude": {}}
    detail = {"processoId": process_id}
    return PORTAL_URL + "?" + urlencode({
        "q": json.dumps(query, ensure_ascii=False, separators=(",", ":")),
        "d": json.dumps(detail, ensure_ascii=False, separators=(",", ":")),
    })


def _movement(value: object) -> ProcessMovement:
    if not isinstance(value, dict) or not _text(value.get("descricao")):
        raise UpstreamChanged
    return ProcessMovement(
        date=_text(value.get("data")), description=value["descricao"].strip(),
        event=_text(value.get("evento")), additional_info=_text(value.get("complemento")),
    )


class TJMGUnifiedProcessAdapter:
    source = "TJMG_UNIFIED"

    def __init__(self, client: httpx.AsyncClient | None = None):
        self.client = client

    async def _post(self, client: httpx.AsyncClient, path: str, body: dict) -> dict:
        async with client.stream("POST", path, json=body) as response:
            if response.status_code == 429:
                raise _Status("RATE_LIMITED")
            if response.status_code in (401, 403):
                raise _Status("ANTI_AUTOMATION_CHALLENGE")
            if response.status_code >= 500:
                raise _Status("UPSTREAM_UNAVAILABLE")
            if response.status_code != 200:
                raise UpstreamChanged
            if "application/json" not in response.headers.get("content-type", "").lower():
                raise UpstreamChanged
            content = bytearray()
            async for chunk in response.aiter_bytes():
                content.extend(chunk)
                if len(content) > MAX_BYTES:
                    raise UpstreamChanged
            return _json(response, bytes(content))

    async def query(self, process_number: str) -> ProcessQueryResult:
        try:
            async with asyncio.timeout(45):
                if self.client is not None:
                    return await self._query(self.client, process_number)
                async with httpx.AsyncClient(
                    base_url=API_URL, timeout=httpx.Timeout(15.0), follow_redirects=False,
                    headers={"Accept": "application/json",
                             "User-Agent": "NexoJuridico/0.1 (consulta pessoal)"},
                ) as client:
                    return await self._query(client, process_number)
        except TimeoutError:
            return ProcessQueryResult(process_number, self.source, "UPSTREAM_UNAVAILABLE",
                                      message="A consulta oficial excedeu o limite de tempo.")

    async def _query(self, client: httpx.AsyncClient, number: str) -> ProcessQueryResult:
        try:
            payload = await self._post(client, f"/processos?page=0&size={MAX_PROCESSES}",
                                       {"filter": {"numeroProcesso": [number]}})
            total, records = payload.get("total"), payload.get("processos")
            if not isinstance(total, int) or total < 0 or not isinstance(records, list):
                raise UpstreamChanged
            if total == 0 and not records:
                return ProcessQueryResult(number, self.source, "PROCESS_NOT_FOUND",
                    message="Nenhum registro público retornado. Isso não comprova inexistência ou ausência de restrição.")
            if total < len(records) or not records or len(records) > MAX_PROCESSES:
                raise UpstreamChanged

            processes: list[PublicProcess] = []
            restricted = 0
            movement_partial = False
            systems: set[str] = set()
            for record in records:
                if not isinstance(record, dict) or record.get("numeroCnj") != number:
                    raise UpstreamChanged
                if not isinstance(record.get("segredoJustica"), bool):
                    raise UpstreamChanged
                if record.get("segredoJustica") is True:
                    restricted += 1
                    continue
                system, process_id = _text(record.get("sistema")), _text(record.get("id"))
                if not system or not re.fullmatch(r"[A-Z0-9_]{2,24}", system):
                    raise UpstreamChanged
                if not process_id or not re.fullmatch(r"[A-Za-z0-9_-]{1,32}", process_id):
                    raise UpstreamChanged
                systems.add(system)
                moves_payload = await self._post(
                    client, f"/processos/{system}/{process_id}/movimentacoes?page=0&size={MAX_MOVEMENTS}", {}
                )
                values = moves_payload.get("values")
                if not isinstance(values, list) or not isinstance(moves_payload.get("nextPage"), bool):
                    raise UpstreamChanged
                if len(values) > MAX_MOVEMENTS:
                    raise UpstreamChanged
                moves = tuple(_movement(value) for value in values)
                movement_partial = movement_partial or moves_payload["nextPage"]
                last = record.get("ultimaMovimentacao")
                last_date = _text(last.get("data")) if isinstance(last, dict) else None
                processes.append(PublicProcess(
                    process_number=number, official_identifier=f"{system}:{process_id}",
                    official_url=_official_url(number, process_id), source=self.source,
                    system=system, instance=_text(record.get("tipoJustica")),
                    case_class=_text(record.get("classe")),
                    subjects=_subjects(record),
                    district=_text(record.get("comarca")),
                    judicial_body=_text(record.get("orgaoJulgador")),
                    judge=_text(record.get("magistrado")),
                    distribution_date=_text(record.get("dataDistribuicao")),
                    phase=_text(record.get("fase")),
                    active_parties=_strings(record.get("poloAtivo")),
                    passive_parties=_strings(record.get("poloPassivo")),
                    movements=moves, last_movement_date=last_date,
                    retrieved_at=datetime.now(UTC).isoformat(),
                ))
            partial = total > len(records) or restricted > 0 or movement_partial
            coverage = ProcessCoverage(total, len(processes), tuple(sorted(systems)),
                MAX_MOVEMENTS, partial,
                "Até 5 registros e 20 movimentações recentes por registro; histórico pode continuar no portal."
                if partial else "Consulta aos registros públicos retornados nesta página.")
            status = "SUCCESS_WITH_RESULTS" if processes else "ACCESS_RESTRICTED"
            message = ("Há registros restritos omitidos." if restricted else None)
            return ProcessQueryResult(number, self.source, status, tuple(processes), coverage,
                                      message)
        except _Status as exc:
            return ProcessQueryResult(number, self.source, exc.status,
                message="A fonte oficial não permitiu concluir a consulta.")
        except (httpx.RequestError, TimeoutError):
            return ProcessQueryResult(number, self.source, "UPSTREAM_UNAVAILABLE",
                message="A fonte oficial não respondeu à consulta.")
        except UpstreamChanged:
            return ProcessQueryResult(number, self.source, "UPSTREAM_CHANGED",
                message="A resposta da fonte oficial não corresponde ao contrato validado.")


class _Status(Exception):
    def __init__(self, status: str):
        self.status = status
