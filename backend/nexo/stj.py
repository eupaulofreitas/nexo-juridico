"""Bounded, on-demand search in an official STJ open-data monthly publication.

The CKAN catalog explicitly offers machine access. This adapter searches only the
latest published JSON file for the Fourth Panel, in memory, without storing a corpus.
It does not call SCON or attempt to pass its anti-automation challenge.
"""

import json
import re
import unicodedata
from datetime import UTC, datetime
from urllib.parse import urlparse

import httpx

from .application import utc_now
from .domain import CourtDecision, CourtSearchQuery, SearchResult, SearchSourceStatus, SearchStatus


class STJAdapter:
    source = "STJ"
    catalog = "https://dadosabertos.web.stj.jus.br/api/3/action/package_show"
    dataset = "espelhos-de-acordaos-quarta-turma"
    max_resource_bytes = 8_000_000
    max_results = 20

    async def search(self, query: CourtSearchQuery) -> SearchResult:
        words = self._words(query.text)
        if not words:
            return self._status(query, SearchStatus.INVALID_QUERY)

        try:
            async with httpx.AsyncClient(timeout=30.0, follow_redirects=False) as client:
                catalog_response = await client.get(self.catalog, params={"id": self.dataset})
                failure = self._http_failure(catalog_response)
                if failure:
                    return self._status(query, failure)
                catalog = catalog_response.json()
                resource = self._latest_resource(catalog)
                if resource is None:
                    return self._status(query, SearchStatus.UPSTREAM_CHANGED)
                if resource[2] > self.max_resource_bytes:
                    return self._status(query, SearchStatus.UPSTREAM_UNAVAILABLE)

                url, label, _ = resource
                async with client.stream("GET", url) as response:
                    failure = self._http_failure(response)
                    if failure:
                        return self._status(query, failure)
                    body = bytearray()
                    async for chunk in response.aiter_bytes():
                        body.extend(chunk)
                        if len(body) > self.max_resource_bytes:
                            return self._status(query, SearchStatus.UPSTREAM_UNAVAILABLE)
        except httpx.RequestError:
            return self._status(query, SearchStatus.UPSTREAM_UNAVAILABLE)
        except (ValueError, UnicodeDecodeError):
            return self._status(query, SearchStatus.UPSTREAM_CHANGED)

        try:
            records = json.loads(body)
        except (ValueError, UnicodeDecodeError):
            return self._status(query, SearchStatus.UPSTREAM_CHANGED)
        if not self._valid_records(records):
            return self._status(query, SearchStatus.UPSTREAM_CHANGED)

        retrieved_at = utc_now()
        executed_query = "ementa: " + " E ".join(words)
        matches = []
        for record in records:
            folded_ementa = self._fold(record.get("ementa") or "")
            if all(word in folded_ementa for word in words):
                matches.append(record)
        decisions = tuple(
            self._decision(record, query, executed_query, url, retrieved_at)
            for record in matches[: self.max_results]
        )
        status = SearchStatus.SUCCESS_WITH_RESULTS if decisions else SearchStatus.SUCCESS_EMPTY
        message = (
            f"Cobertura parcial: espelhos da Quarta Turma no arquivo {label}; "
            "termos combinados na ementa."
        )
        return SearchResult(query, decisions, (SearchSourceStatus(self.source, status, message),))

    @staticmethod
    def _fold(value: str) -> str:
        return "".join(
            char for char in unicodedata.normalize("NFKD", value.casefold())
            if not unicodedata.combining(char)
        )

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

    @classmethod
    def _latest_resource(cls, catalog: object) -> tuple[str, str, int] | None:
        if not isinstance(catalog, dict) or catalog.get("success") is not True:
            return None
        result = catalog.get("result")
        if not isinstance(result, dict) or result.get("name") != cls.dataset:
            return None
        resources = result.get("resources")
        if not isinstance(resources, list):
            return None
        candidates = []
        for resource in resources:
            if not isinstance(resource, dict):
                continue
            name, url, size = (resource.get(key) for key in ("name", "url", "size"))
            if not isinstance(name, str) or not re.fullmatch(r"\d{8}\.json", name):
                continue
            if not isinstance(url, str) or not isinstance(size, int) or size <= 0:
                continue
            parsed = urlparse(url)
            if (
                parsed.scheme != "https"
                or parsed.hostname != "dadosabertos.web.stj.jus.br"
                or not parsed.path.startswith("/dataset/")
                or not parsed.path.endswith("/" + name)
            ):
                continue
            candidates.append((name, url, size))
        if not candidates:
            return None
        name, url, size = max(candidates)
        return url, name, size

    @staticmethod
    def _valid_records(records: object) -> bool:
        return (
            isinstance(records, list)
            and bool(records)
            and all(
                isinstance(record, dict)
                and "id" in record
                and "numeroProcesso" in record
                and "ementa" in record
                and (record["ementa"] is None or isinstance(record["ementa"], str))
                for record in records
            )
            and any(isinstance(record.get("ementa"), str) for record in records)
        )

    @staticmethod
    def _date(value: object) -> str | None:
        if not isinstance(value, str):
            return None
        match = re.search(r"\b(\d{2}/\d{2}/\d{4}|\d{8})\b", value)
        if match is None:
            return None
        raw = match.group(1)
        try:
            parsed = datetime.strptime(raw, "%d/%m/%Y" if "/" in raw else "%Y%m%d").replace(
                tzinfo=UTC
            )
        except ValueError:
            return None
        return parsed.date().isoformat()

    @staticmethod
    def _text(value: object) -> str | None:
        if value is None or isinstance(value, bool) or not isinstance(value, (str, int)):
            return None
        stripped = str(value).strip()
        return stripped or None

    @classmethod
    def _decision(
        cls, record: dict, query: CourtSearchQuery, executed_query: str,
        official_url: str, retrieved_at: str,
    ) -> CourtDecision:
        return CourtDecision(
            source=cls.source,
            official=True,
            official_identifier=cls._text(record.get("id")),
            official_url=official_url,
            retrieved_at=retrieved_at,
            original_query=query.text,
            executed_query=executed_query,
            process_number=cls._text(record.get("numeroProcesso")),
            case_class=cls._text(record.get("descricaoClasse")),
            court="STJ",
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
