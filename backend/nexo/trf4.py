"""Bounded public eproc jurisprudence search for TRF4 acórdãos."""

from datetime import UTC, datetime
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup

from .application import utc_now
from .domain import CourtDecision, CourtSearchQuery, SearchResult, SearchSourceStatus, SearchStatus


class TRF4Adapter:
    source = "TRF4"
    base = "https://eproc-jur.trf4.jus.br/eproc2trf4/"
    form_url = base + "externo_controlador.php?acao=jurisprudencia@jurisprudencia/pesquisar"
    results_url = base + "externo_controlador.php?acao=jurisprudencia@jurisprudencia/listar_resultados"
    max_response_bytes = 1_000_000
    max_results = 10

    async def search(self, query: CourtSearchQuery) -> SearchResult:
        term = query.text.strip()
        if len(term) < 2 or len(term) > 300:
            return self._status(query, SearchStatus.INVALID_QUERY)
        try:
            async with httpx.AsyncClient(timeout=20.0, follow_redirects=False) as client:
                form = await client.get(self.form_url)
                failure = self._failure(form)
                if failure:
                    return self._status(query, failure)
                if len(form.content) > self.max_response_bytes:
                    return self._status(query, SearchStatus.UPSTREAM_UNAVAILABLE)
                if not self._is_form(form.content):
                    return self._status(query, SearchStatus.UPSTREAM_CHANGED)
                response = await client.post(
                    self.results_url,
                    data={
                        "txtPesquisa": term,
                        "selOrigem[]": "1",  # TRF4, not TRU4 or first-instance courts
                        "selTipoDocumento[]": "1",  # acórdão
                        "rdoCampo": "E",  # ementa
                        "chkAgruparResultados": "on",
                    },
                )
                failure = self._failure(response)
                if failure:
                    return self._status(query, failure)
                if len(response.content) > self.max_response_bytes:
                    return self._status(query, SearchStatus.UPSTREAM_UNAVAILABLE)
        except httpx.RequestError:
            return self._status(query, SearchStatus.UPSTREAM_UNAVAILABLE)

        soup = BeautifulSoup(response.content.decode("iso-8859-1"), "html.parser")
        if not soup.select_one("#bodyResultados"):
            return self._status(query, SearchStatus.UPSTREAM_CHANGED)
        cards = soup.select("#bodyResultados .resultadoItem")
        if not cards:
            # The official result count distinguishes a valid empty search from a changed page.
            if "0 documentos encontrados" not in soup.get_text(" ", strip=True):
                return self._status(query, SearchStatus.UPSTREAM_CHANGED)
            return self._status(query, SearchStatus.SUCCESS_EMPTY)

        retrieved_at = utc_now()
        decisions = []
        for card in cards[: self.max_results]:
            decision = self._parse_card(card, query, retrieved_at)
            if decision is None:
                return self._status(query, SearchStatus.UPSTREAM_CHANGED)
            decisions.append(decision)
        return SearchResult(
            query,
            tuple(decisions),
            (SearchSourceStatus(self.source, SearchStatus.SUCCESS_WITH_RESULTS,
                                "Cobertura: primeira página de acórdãos do TRF4, pesquisa na ementa."),),
        )

    @staticmethod
    def _is_form(body: bytes) -> bool:
        soup = BeautifulSoup(body.decode("iso-8859-1"), "html.parser")
        form = soup.select_one("form#frmJurisprudenciaPesquisa")
        return bool(form and form.select_one('[name="txtPesquisa"]'))

    @staticmethod
    def _failure(response: httpx.Response) -> SearchStatus | None:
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
    def _date(value: str | None) -> str | None:
        if not value:
            return None
        try:
            return datetime.strptime(value, "%d/%m/%Y").replace(tzinfo=UTC).date().isoformat()
        except ValueError:
            return None

    @classmethod
    def _parse_card(cls, card, query: CourtSearchQuery, retrieved_at: str) -> CourtDecision | None:
        link = card.select_one("a.numero-processo[href]")
        if not link:
            return None
        href = link.get("href", "")
        parsed = urlparse(href)
        if (parsed.scheme not in ("http", "https") or parsed.hostname != "www.trf4.jus.br"
                or parsed.path != "/trf4/processos/acompanhamento/resultado_pesquisa.php"):
            return None
        label = link.get_text(" ", strip=True)
        process = label.split("/")[0].strip()
        if not process or "/TRF4" not in label:
            return None
        values = {}
        for field in card.select(".resLabel"):
            sibling = field.find_next_sibling(class_="resValue")
            if sibling:
                values[field.get_text(" ", strip=True)] = sibling.get_text(" ", strip=True)
        summary = values.get("EMENTA")
        if not summary:
            return None
        process_area = link.find_parent(class_="row")
        class_node = process_area.select_one("span") if process_area else None
        case_class = class_node.get_text(" ", strip=True) if class_node else None
        return CourtDecision(
            source=cls.source,
            official=True,
            official_url=href,
            retrieved_at=retrieved_at,
            original_query=query.text,
            executed_query=f"ementa: {query.text.strip()}; origem: TRF4; tipo: acórdão; página: 1",
            process_number=process,
            case_class=case_class,
            court="TRF4",
            chamber=values.get("ÓRGÃO JULGADOR"),
            rapporteur=values.get("RELATOR") or values.get("RELATORA"),
            judgment_date=cls._date(values.get("DATA DO JULGAMENTO")),
            publication_date=cls._date(values.get("DATA DA PUBLICAÇÃO")),
            decision_type="Acórdão",
            summary=summary,
        )

    def _status(self, query: CourtSearchQuery, status: SearchStatus) -> SearchResult:
        messages = {
            SearchStatus.SUCCESS_EMPTY: "Nenhum acórdão na consulta de ementas do TRF4.",
            SearchStatus.UPSTREAM_UNAVAILABLE: "Pesquisa de jurisprudência do TRF4 indisponível.",
            SearchStatus.UPSTREAM_CHANGED: "Não foi possível validar a resposta do TRF4.",
            SearchStatus.RATE_LIMITED: "O TRF4 limitou as consultas no momento.",
            SearchStatus.ANTI_AUTOMATION_CHALLENGE: "O portal do TRF4 exige verificação.",
            SearchStatus.INVALID_QUERY: "Consulta inválida.",
        }
        return SearchResult(query, sources=(SearchSourceStatus(self.source, status, messages[status]),))
