"""Bounded search of official STJ open-data monthly JSON, without persistence."""

import asyncio
import json
import re
import time
import unicodedata
from collections import Counter
from dataclasses import replace
from datetime import UTC, datetime
from urllib.parse import urlparse

import httpx

from .application import DecisionExportRegistry, utc_now
from .domain import (
    CourtDecision,
    CourtSearchQuery,
    ResourceSkip,
    SearchCoverage,
    SearchResult,
    SearchSourceStatus,
    SearchStatus,
    STJSearchFilters,
)
from .stj_planner import STJLimits, STJResource, STJResourcePlanner


class ResourceTooLarge(ValueError):
    pass


class STJResourceCatalog:
    """Discover official monthly JSON metadata without downloading records."""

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
            found.extend(candidates)
        if not found:
            raise ValueError("no eligible monthly STJ JSON")
        return tuple(found)

class STJAdapter:
    source = "STJ"

    def __init__(
        self, *, organs: tuple[str, ...] | None = None, max_resources: int = 6,
        max_resource_bytes: int = 8_000_000, max_total_bytes: int = 20_000_000,
        max_results: int = 30, global_timeout: float = 45.0, max_months: int = 3,
        export_store: DecisionExportRegistry | None = None,
    ) -> None:
        if min(max_resources, max_resource_bytes, max_total_bytes, max_results, max_months) <= 0 or global_timeout <= 0:
            raise ValueError("STJ limits must be positive")
        self.organs = organs
        self.export_store = export_store
        self.ceilings = STJLimits(max_resources, max_resource_bytes, max_total_bytes,
                                  max_results, global_timeout, max_months)
        self.planner = STJResourcePlanner(
            tuple(organ for _, organ in STJResourceCatalog.datasets)
        )

    async def available_court_bodies(self) -> tuple[str, ...]:
        async with httpx.AsyncClient(timeout=20.0, follow_redirects=False) as client:
            response, body = await self._read(
                client, STJResourceCatalog.url, STJResourceCatalog.max_catalog_bytes,
                params={"q": "espelhos de acórdãos", "rows": 10},
            )
            if self._http_failure(response):
                raise ValueError("STJ catalog unavailable")
            resources = STJResourceCatalog.discover(json.loads(body))
            return tuple(dict.fromkeys(resource.organ for resource in resources))

    async def search(self, query: CourtSearchQuery) -> SearchResult:
        words = self._words(query.text)
        if not words:
            return self._status(query, SearchStatus.INVALID_QUERY)
        filters = query.stj or STJSearchFilters(court_bodies=self.organs or ())
        if self.organs and not filters.court_bodies:
            filters = replace(filters, court_bodies=self.organs)
        try:
            initial = self.planner.plan((), filters, self.ceilings)
        except ValueError:
            return self._status(query, SearchStatus.INVALID_QUERY)

        decisions: list[CourtDecision] = []
        seen: set[tuple[str, ...]] = set()
        consulted: list[STJResource] = []
        runtime_skips: list[ResourceSkip] = []
        transferred = 0
        resource_bytes = 0
        last_failure = SearchStatus.UPSTREAM_UNAVAILABLE
        started = time.monotonic()
        deadline = started + initial.limits.global_timeout
        executed_query = "ementa: " + " E ".join(words)
        plan = initial
        undated = 0
        try:
            async with asyncio.timeout(initial.limits.global_timeout):
                async with httpx.AsyncClient(timeout=20.0, follow_redirects=False) as client:
                    response, body = await self._read(
                        client, STJResourceCatalog.url, STJResourceCatalog.max_catalog_bytes,
                        params={"q": "espelhos de acórdãos", "rows": 10},
                    )
                    transferred += len(body)
                    failure = self._http_failure(response)
                    if failure:
                        return self._status(query, failure)
                    resources = STJResourceCatalog.discover(json.loads(body))
                    plan = self.planner.plan(resources, filters, self.ceilings)
                    for resource in plan.selected:
                        if time.monotonic() + 2.0 >= deadline:
                            runtime_skips.append(ResourceSkip(
                                resource.organ, resource.month, "TIME_BUDGET"
                            ))
                            break
                        remaining = plan.limits.max_total_bytes - resource_bytes
                        if resource.size > remaining:
                            runtime_skips.append(ResourceSkip(
                                resource.organ, resource.month, "TOTAL_BYTE_BUDGET"
                            ))
                            continue
                        try:
                            response, body = await self._read(
                                client, resource.url,
                                min(plan.limits.max_resource_bytes, remaining),
                            )
                            transferred += len(body)
                            resource_bytes += len(body)
                            failure = self._http_failure(response)
                            if failure:
                                last_failure = failure
                                runtime_skips.append(ResourceSkip(
                                    resource.organ, resource.month, failure.value
                                ))
                                continue
                            records = json.loads(body)
                            if not self._valid_records(records):
                                last_failure = SearchStatus.UPSTREAM_CHANGED
                                runtime_skips.append(ResourceSkip(
                                    resource.organ, resource.month, "INVALID_FORMAT"
                                ))
                                continue
                        except ResourceTooLarge:
                            runtime_skips.append(ResourceSkip(
                                resource.organ, resource.month, "TOO_LARGE"
                            ))
                            continue
                        except (httpx.RequestError, ValueError, UnicodeDecodeError) as exc:
                            last_failure = (
                                SearchStatus.UPSTREAM_CHANGED if isinstance(exc, ValueError)
                                else SearchStatus.UPSTREAM_UNAVAILABLE
                            )
                            runtime_skips.append(ResourceSkip(
                                resource.organ, resource.month,
                                "PARSE_ERROR" if isinstance(exc, ValueError) else "DOWNLOAD_ERROR"
                            ))
                            continue
                        consulted.append(resource)
                        for record in records:
                            if not all(word in self._fold(record.get("ementa") or "") for word in words):
                                continue
                            key = self._key(record)
                            if key in seen:
                                continue
                            decision = self._decision(
                                record, query, executed_query, resource.url, utc_now()
                            )
                            legal_date = decision.judgment_date or decision.publication_date
                            if filters.date_from or filters.date_to:
                                if legal_date is None:
                                    undated += 1
                                    continue
                                if (filters.date_from and legal_date < filters.date_from
                                        or filters.date_to and legal_date > filters.date_to):
                                    continue
                            seen.add(key)
                            if self.export_store is not None:
                                token = self.export_store.put(
                                    decision, self._export_details(record)
                                )
                                if token:
                                    decision = replace(decision, export_id=token)
                            decisions.append(decision)
                            if len(decisions) >= plan.limits.max_results:
                                break
                        if len(decisions) >= plan.limits.max_results:
                            break
        except TimeoutError:
            runtime_skips.append(ResourceSkip("", "", "GLOBAL_TIMEOUT"))
        except (httpx.RequestError, ValueError, UnicodeDecodeError, TypeError) as exc:
            status = (SearchStatus.UPSTREAM_CHANGED if isinstance(exc, (ValueError, TypeError))
                      else SearchStatus.UPSTREAM_UNAVAILABLE)
            return self._status(query, status)

        skipped = (*plan.skipped, *runtime_skips)
        counts = dict(Counter(item.reason for item in skipped))
        elapsed = round(time.monotonic() - started, 2)
        coverage = SearchCoverage(
            requested_court_bodies=filters.court_bodies,
            available_court_bodies=plan.available_organs,
            consulted_court_bodies=tuple(dict.fromkeys(r.organ for r in consulted)),
            requested_date_from=filters.date_from, requested_date_to=filters.date_to,
            requested_months=plan.requested_months,
            consulted_months=tuple(dict.fromkeys(r.month for r in consulted)),
            processed_resources=len(consulted), planned_resources=len(plan.selected),
            skipped_resources=skipped[:30], skipped_counts=counts,
            undated_matches=undated, transferred_bytes=transferred,
            elapsed_seconds=elapsed,
        )
        if not consulted:
            status = SearchStatus.NO_COVERAGE if not plan.selected else last_failure
            return self._status(query, status, coverage)
        status = SearchStatus.SUCCESS_WITH_RESULTS if decisions else SearchStatus.SUCCESS_EMPTY
        message = (
            "Pesquisa parcial nos Dados Abertos oficiais do STJ. Órgãos consultados: "
            + ", ".join(coverage.consulted_court_bodies)
            + ". Meses dos arquivos: " + ", ".join(coverage.consulted_months)
            + f". Recursos: {len(consulted)}/{len(plan.selected)}; {transferred} bytes; {elapsed:.1f}s."
        )
        if skipped:
            message += " Exclusões: " + ", ".join(
                f"{reason} {count}" for reason, count in counts.items()
            ) + "."
        if undated:
            message += f" {undated} registros textualmente coincidentes sem data válida foram omitidos."
        return SearchResult(
            query, tuple(decisions), (SearchSourceStatus(self.source, status, message, coverage),)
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

    @staticmethod
    def _export_details(record: dict) -> dict[str, str]:
        fields = (
            "numeroRegistro", "siglaClasse", "descricaoClasse", "decisao",
            "jurisprudenciaCitada", "notas", "informacoesComplementares",
            "teseJuridica", "tema", "referenciasLegislativas", "acordaosSimilares",
        )
        details = {}
        for field in fields:
            value = record.get(field)
            if isinstance(value, str):
                text = value.strip()
            elif isinstance(value, (int, float)) and not isinstance(value, bool):
                text = str(value)
            elif isinstance(value, list):
                text = "\n".join(
                    json.dumps(item, ensure_ascii=False) if isinstance(item, dict) else str(item)
                    for item in value if isinstance(item, (str, int, dict))
                )
            else:
                continue
            if text:
                details[field] = text
        return details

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

    def _status(
        self, query: CourtSearchQuery, status: SearchStatus,
        coverage: SearchCoverage | None = None,
    ) -> SearchResult:
        messages = {
            SearchStatus.ANTI_AUTOMATION_CHALLENGE: "O portal de dados do STJ exige verificação.",
            SearchStatus.RATE_LIMITED: "O STJ limitou as consultas no momento.",
            SearchStatus.UPSTREAM_UNAVAILABLE: "Os dados abertos do STJ estão indisponíveis no momento.",
            SearchStatus.UPSTREAM_CHANGED: "Não foi possível validar os dados abertos do STJ.",
            SearchStatus.INVALID_QUERY: "Consulta inválida.",
            SearchStatus.NO_COVERAGE: "Nenhum arquivo oficial elegível para os filtros e limites solicitados.",
        }
        return SearchResult(
            query, sources=(SearchSourceStatus(self.source, status,
                                               messages.get(status), coverage),)
        )
