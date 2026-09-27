"""Bounded search of official STJ open-data monthly JSON, without persistence."""

import asyncio
import json
import re
import time
import unicodedata
from dataclasses import dataclass
from datetime import UTC, datetime
from urllib.parse import urlparse

import httpx

from .application import utc_now
from .domain import CourtDecision, CourtSearchQuery, SearchResult, SearchSourceStatus, SearchStatus


@dataclass(frozen=True)
class STJResource:
    organ: str
    url: str
    name: str
    size: int


class ResourceTooLarge(ValueError):
    pass


class STJResourceCatalog:
    """Discover the newest JSON publication for each verified CKAN package."""

    url = "https://dadosabertos.web.stj.jus.br/api/3/action/package_search"
    # Prioritize the two Turmas with live verified civil matches; then the higher bodies.
    datasets = (
        ("espelhos-de-acordaos-quarta-turma", "Quarta Turma"),
        ("espelhos-de-acordaos-terceira-turma", "Terceira Turma"),
        ("espelhos-de-acordaos-corte-especial", "Corte Especial"),
        ("espelhos-de-acordaos-primeira-secao", "Primeira Seção"),
        ("espelhos-de-acordaos-segunda-secao", "Segunda Seção"),
        ("espelhos-de-acordaos-terceira-secao", "Terceira Seção"),
        ("espelhos-de-acordaos-primeira-turma", "Primeira Turma"),
        ("espelhos-de-acordaos-segunda-turma", "Segunda Turma"),
        ("espelhos-de-acordaos-quinta-turma", "Quinta Turma"),
        ("espelhos-de-acordaos-sexta-turma", "Sexta Turma"),
    )
    max_catalog_bytes = 1_000_000

    @classmethod
    def discover(cls, data: object) -> tuple[STJResource, ...]:
        if not isinstance(data, dict) or data.get("success") is not True:
            raise ValueError("invalid CKAN response")
        result = data.get("result")
        if not isinstance(result, dict) or not isinstance(result.get("results"), list):
            raise TypeError("invalid CKAN results")
        packages = {
            p["name"]: p for p in result["results"]
            if isinstance(p, dict) and isinstance(p.get("name"), str)
        }
        found = []
        for dataset, organ in cls.datasets:
            package = packages.get(dataset)
            if not isinstance(package, dict) or not isinstance(package.get("resources"), list):
                continue
            candidates = []
            for item in package["resources"]:
                if not isinstance(item, dict):
                    continue
                name, url, size = (item.get(key) for key in ("name", "url", "size"))
                if not isinstance(name, str) or not re.fullmatch(r"\d{8}\.json", name):
                    continue
                if not isinstance(url, str) or type(size) is not int or size <= 0:
                    continue
                parsed = urlparse(url)
                if (
                    parsed.scheme != "https"
                    or parsed.hostname != "dadosabertos.web.stj.jus.br"
                    or parsed.username is not None or parsed.password is not None
                    or parsed.query or parsed.fragment
                    or not parsed.path.startswith("/dataset/")
                    or not parsed.path.endswith("/download/" + name)
                ):
                    continue
                candidates.append(STJResource(organ, url, name, size))
            if candidates:
                found.append(max(candidates, key=lambda r: r.name))
        if not found:
            raise ValueError("no eligible monthly STJ JSON")
        return tuple(found)

    @staticmethod
    def select(
        resources: tuple[STJResource, ...], *, organs: tuple[str, ...] | None,
        max_resources: int, max_resource_bytes: int, max_total_bytes: int,
    ) -> tuple[tuple[STJResource, ...], tuple[str, ...]]:
        selected = []
        skipped = []
        total = 0
        for resource in resources:
            if organs is not None and resource.organ not in organs:
                continue
            if resource.size > max_resource_bytes:
                skipped.append(f"{resource.organ}: arquivo acima do limite")
            elif len(selected) >= max_resources or total + resource.size > max_total_bytes:
                skipped.append(f"{resource.organ}: limite de recursos/bytes")
            else:
                selected.append(resource)
                total += resource.size
        return tuple(selected), tuple(skipped)


class STJAdapter:
    source = "STJ"

    def __init__(
        self, *, organs: tuple[str, ...] | None = None, max_resources: int = 6,
        max_resource_bytes: int = 8_000_000, max_total_bytes: int = 20_000_000,
        max_results: int = 30, global_timeout: float = 45.0,
    ) -> None:
        if min(max_resources, max_resource_bytes, max_total_bytes, max_results) <= 0 or global_timeout <= 0:
            raise ValueError("STJ limits must be positive")
        self.organs = organs
        self.max_resources = max_resources
        self.max_resource_bytes = max_resource_bytes
        self.max_total_bytes = max_total_bytes
        self.max_results = max_results
        self.global_timeout = global_timeout

    async def search(self, query: CourtSearchQuery) -> SearchResult:
        words = self._words(query.text)
        if not words:
            return self._status(query, SearchStatus.INVALID_QUERY)
        decisions: list[CourtDecision] = []
        seen: set[tuple[str, ...]] = set()
        consulted: list[str] = []
        skipped: list[str] = []
        transferred = 0
        selected_count = 0
        last_failure = SearchStatus.UPSTREAM_UNAVAILABLE
        started = time.monotonic()
        executed_query = "ementa: " + " E ".join(words)
        try:
            async with asyncio.timeout(self.global_timeout):
                async with httpx.AsyncClient(timeout=20.0, follow_redirects=False) as client:
                    response, body = await self._read(
                        client, STJResourceCatalog.url, STJResourceCatalog.max_catalog_bytes,
                        params={"q": "espelhos de acórdãos", "rows": 10},
                    )
                    catalog_size = len(body)
                    transferred += catalog_size
                    failure = self._http_failure(response)
                    if failure:
                        return self._status(query, failure)
                    resources = STJResourceCatalog.discover(json.loads(body))
                    selected, selection_skips = STJResourceCatalog.select(
                        resources, organs=self.organs, max_resources=self.max_resources,
                        max_resource_bytes=self.max_resource_bytes,
                        max_total_bytes=self.max_total_bytes,
                    )
                    skipped.extend(selection_skips)
                    selected_count = len(selected)
                    for resource in selected:
                        try:
                            remaining = self.max_total_bytes - (
                                transferred - catalog_size
                            )
                            if remaining <= 0:
                                skipped.append(f"{resource.organ}: limite total de bytes")
                                continue
                            response, body = await self._read(
                                client, resource.url, min(self.max_resource_bytes, remaining)
                            )
                            transferred += len(body)
                            failure = self._http_failure(response)
                            if failure:
                                last_failure = failure
                                skipped.append(f"{resource.organ}: {failure.value}")
                                continue
                            records = json.loads(body)
                            if not self._valid_records(records):
                                last_failure = SearchStatus.UPSTREAM_CHANGED
                                skipped.append(f"{resource.organ}: formato inválido")
                                continue
                        except ResourceTooLarge:
                            skipped.append(f"{resource.organ}: arquivo acima do limite")
                            continue
                        except (httpx.RequestError, ValueError, UnicodeDecodeError) as exc:
                            last_failure = (
                                SearchStatus.UPSTREAM_CHANGED if isinstance(exc, ValueError)
                                else SearchStatus.UPSTREAM_UNAVAILABLE
                            )
                            skipped.append(f"{resource.organ}: download ou parsing falhou")
                            continue
                        consulted.append(f"{resource.organ} {resource.name[:6]}")
                        for record in records:
                            if not all(word in self._fold(record.get("ementa") or "") for word in words):
                                continue
                            key = self._key(record)
                            if key in seen:
                                continue
                            seen.add(key)
                            decisions.append(self._decision(
                                record, query, executed_query, resource.url, utc_now()
                            ))
                            if len(decisions) >= self.max_results:
                                break
                        if len(decisions) >= self.max_results:
                            break
        except TimeoutError:
            skipped.append("tempo global esgotado")
        except (httpx.RequestError, ValueError, UnicodeDecodeError, TypeError) as exc:
            status = (SearchStatus.UPSTREAM_CHANGED if isinstance(exc, (ValueError, TypeError))
                      else SearchStatus.UPSTREAM_UNAVAILABLE)
            return self._status(query, status)
        if not consulted:
            return self._status(query, last_failure)
        status = SearchStatus.SUCCESS_WITH_RESULTS if decisions else SearchStatus.SUCCESS_EMPTY
        elapsed = time.monotonic() - started
        message = (
            "Cobertura parcial; ementas em arquivos mensais oficiais: "
            + ", ".join(consulted)
            + f". Consultados {len(consulted)}/{selected_count}; {transferred} bytes; {elapsed:.1f}s."
        )
        if skipped:
            message += " Não consultados: " + "; ".join(skipped) + "."
        return SearchResult(
            query, tuple(decisions), (SearchSourceStatus(self.source, status, message),)
        )

    @staticmethod
    async def _read(
        client: httpx.AsyncClient, url: str, limit: int,
        params: dict | None = None,
    ) -> tuple[httpx.Response, bytes]:
        async with client.stream("GET", url, params=params) as response:
            length = response.headers.get("content-length")
            if length and length.isdecimal() and int(length) > limit:
                raise ResourceTooLarge("response above byte limit")
            body = bytearray()
            async for chunk in response.aiter_bytes():
                body.extend(chunk)
                if len(body) > limit:
                    raise ResourceTooLarge("response above byte limit")
            return response, bytes(body)

    @staticmethod
    def _fold(value: str) -> str:
        return "".join(char for char in unicodedata.normalize("NFKD", value.casefold())
                       if not unicodedata.combining(char))

    @classmethod
    def _words(cls, value: str) -> tuple[str, ...]:
        return tuple(dict.fromkeys(re.findall(r"[\w]+", cls._fold(value))))

    @staticmethod
    def _http_failure(response: httpx.Response) -> SearchStatus | None:
        if response.status_code == 429:
            return SearchStatus.RATE_LIMITED
        if response.headers.get("cf-mitigated") == "challenge":
            return SearchStatus.ANTI_AUTOMATION_CHALLENGE
        if response.status_code >= 500:
            return SearchStatus.UPSTREAM_UNAVAILABLE
        if response.status_code != 200:
            return SearchStatus.UPSTREAM_CHANGED
        return None

    @staticmethod
    def _valid_records(records: object) -> bool:
        return (
            isinstance(records, list) and bool(records)
            and all(isinstance(record, dict) and "id" in record
                    and "numeroProcesso" in record and "ementa" in record
                    and (record["ementa"] is None or isinstance(record["ementa"], str))
                    for record in records)
            and any(isinstance(record.get("ementa"), str) for record in records)
        )

    @staticmethod
    def _key(record: dict) -> tuple[str, ...]:
        identifier = STJAdapter._text(record.get("id"))
        if identifier:
            return ("id", identifier)
        return ("fallback", *(STJAdapter._text(record.get(field)) or "" for field in (
            "numeroProcesso", "nomeOrgaoJulgador", "dataDecisao", "ementa"
        )))

    @staticmethod
    def _date(value: object) -> str | None:
        if not isinstance(value, str):
            return None
        match = re.search(r"\b(\d{2}/\d{2}/\d{4}|\d{8})\b", value)
        if match is None:
            return None
        raw = match.group(1)
        try:
            return datetime.strptime(raw, "%d/%m/%Y" if "/" in raw else "%Y%m%d").replace(
                tzinfo=UTC
            ).date().isoformat()
        except ValueError:
            return None

    @staticmethod
    def _text(value: object) -> str | None:
        if value is None or isinstance(value, bool) or not isinstance(value, (str, int)):
            return None
        return str(value).strip() or None

    @classmethod
    def _decision(
        cls, record: dict, query: CourtSearchQuery, executed_query: str,
        official_url: str, retrieved_at: str,
    ) -> CourtDecision:
        return CourtDecision(
            source=cls.source, official=True, official_identifier=cls._text(record.get("id")),
            official_url=official_url, retrieved_at=retrieved_at,
            original_query=query.text, executed_query=executed_query,
            process_number=cls._text(record.get("numeroProcesso")),
            case_class=cls._text(record.get("descricaoClasse")), court="STJ",
            chamber=cls._text(record.get("nomeOrgaoJulgador")),
            rapporteur=cls._text(record.get("ministroRelator")),
            judgment_date=cls._date(record.get("dataDecisao")),
            publication_date=cls._date(record.get("dataPublicacao")),
            decision_type=cls._text(record.get("tipoDeDecisao")),
            summary=cls._text(record.get("ementa")),
        )

    def _status(self, query: CourtSearchQuery, status: SearchStatus) -> SearchResult:
        messages = {
            SearchStatus.ANTI_AUTOMATION_CHALLENGE: "O portal de dados do STJ exige verificação.",
            SearchStatus.RATE_LIMITED: "O STJ limitou as consultas no momento.",
            SearchStatus.UPSTREAM_UNAVAILABLE: "Os dados abertos do STJ estão indisponíveis no momento.",
            SearchStatus.UPSTREAM_CHANGED: "Não foi possível validar os dados abertos do STJ.",
            SearchStatus.INVALID_QUERY: "Consulta inválida.",
        }
        return SearchResult(
            query, sources=(SearchSourceStatus(self.source, status, messages.get(status)),)
        )
