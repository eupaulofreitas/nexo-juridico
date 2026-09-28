"""Bounded public TJSP eproc jurisprudence search for second-instance acórdãos."""

import asyncio
from datetime import UTC, datetime
from urllib.parse import parse_qs, urljoin, urlparse

import httpx
from bs4 import BeautifulSoup

from .application import utc_now
from .domain import CourtDecision, CourtSearchQuery, SearchResult, SearchSourceStatus, SearchStatus


class TJSPAdapter:
    source = "TJSP"
    base = "https://eproc1g.tjsp.jus.br/eproc/"
    form_url = base + "externo_controlador.php?acao=jurisprudencia@jurisprudencia/pesquisar"
    results_url = base + "externo_controlador.php?acao=jurisprudencia@jurisprudencia/listar_resultados"
    pages_url = base + "externo_controlador.php?acao=jurisprudencia@jurisprudencia/ajax_paginar_resultado"
    detail_action = "jurisprudencia@jurisprudencia/download_inteiro_teor"
    max_response_bytes = 1_000_000

    def __init__(self, max_pages: int = 3, max_results: int = 30, overall_timeout: float = 45.0):
        if not 1 <= max_pages <= 3 or not 1 <= max_results <= 30 or overall_timeout <= 0:
            raise ValueError("TJSP limits must be within 1–3 pages, 1–30 results and positive timeout")
        self.max_pages = max_pages
        self.max_results = max_results
        self.overall_timeout = overall_timeout

    async def search(self, query: CourtSearchQuery) -> SearchResult:
        term = query.text.strip()
        if len(term) < 2 or len(term) > 300:
            return self._status(query, SearchStatus.INVALID_QUERY)
        decisions: list[CourtDecision] = []
        seen: set[str] = set()
        try:
            async with asyncio.timeout(self.overall_timeout):
                async with httpx.AsyncClient(timeout=20.0, follow_redirects=False) as client:
                    form = await client.get(self.form_url)
                    failure = self._response_failure(form)
                    if failure:
                        return self._status(query, failure)
                    if not self._is_form(form.content):
                        return self._status(query, SearchStatus.UPSTREAM_CHANGED)
                    response = await client.post(
                        self.results_url,
                        data={
                            "txtPesquisa": term,
                            "selOrigem[]": "5",  # Segundo Grau; excludes first-instance decisions
                            "selTipoDocumento[]": "1",  # acórdão
                            "rdoCampo": "E",  # ementa
                            "chkAgruparResultados": "on",
                        },
                    )
                    page = 1
                    while True:
                        failure = self._response_failure(response)
                        if failure:
                            return self._status(query, failure)
                        soup = BeautifulSoup(response.content.decode("iso-8859-1"), "html.parser")
                        container = soup.select_one("#bodyResultados")
                        if container is None:
                            return self._status(query, SearchStatus.UPSTREAM_CHANGED)
                        cards = container.select(".resultadoItem")
                        if not cards:
                            if page == 1 and "0 documentos encontrados" in soup.get_text(" ", strip=True):
                                return self._status(query, SearchStatus.SUCCESS_EMPTY)
                            return self._status(query, SearchStatus.UPSTREAM_CHANGED)
                        new_count = 0
                        for card in cards:
                            decision = self._parse_card(card, query, utc_now(), page)
                            if decision is None:
                                return self._status(query, SearchStatus.UPSTREAM_CHANGED)
                            key = decision.official_identifier or "|".join((
                                decision.process_number or "", decision.chamber or "",
                                decision.judgment_date or "", decision.summary or "",
                            ))
                            if key not in seen:
                                seen.add(key)
                                decisions.append(decision)
                                new_count += 1
                                if len(decisions) >= self.max_results:
                                    break
                        if not new_count or len(decisions) >= self.max_results or page >= self.max_pages:
                            break
                        current = soup.select_one('[name="hdnPaginaAtual"]')
                        total = soup.select_one('[name="hdnTotalPaginas"]')
                        if not current or not total:
                            return self._status(query, SearchStatus.UPSTREAM_CHANGED)
                        if not current.get("value", "").isdigit() or not total.get("value", "").isdigit():
                            return self._status(query, SearchStatus.UPSTREAM_CHANGED)
                        if int(current["value"]) != page or int(total["value"]) < page:
                            return self._status(query, SearchStatus.UPSTREAM_CHANGED)
                        if page >= int(total["value"]):
                            break
                        if page == 1:
                            payload = self._pagination_payload(soup)
                            if payload is None:
                                return self._status(query, SearchStatus.UPSTREAM_CHANGED)
                        payload["hdnPaginaAtual"] = str(page + 1)
                        total_results = soup.select_one('[name="hdnTotalResultado"]')
                        if total_results:
                            payload["hdnTotalResultado"] = total_results.get("value", "")
                        payload["hdnTotalPaginas"] = total["value"]
                        response = await client.post(self.pages_url, data=payload)
                        page += 1
        except (httpx.RequestError, TimeoutError):
            return self._status(query, SearchStatus.UPSTREAM_UNAVAILABLE)

        return SearchResult(
            query,
            tuple(decisions),
            (SearchSourceStatus(
                self.source, SearchStatus.SUCCESS_WITH_RESULTS,
                f"Cobertura parcial do eproc TJSP (2º grau): até {self.max_pages} páginas "
                f"e {self.max_results} acórdãos; {len(decisions)} resultados recuperados na ementa. "
                "Não abrange todo o acervo do TJSP.",
            ),),
        )

    @staticmethod
    def _pagination_payload(soup: BeautifulSoup) -> dict[str, str] | None:
        form = soup.select_one("form#frmJurisprudenciaResultado")
        url = soup.select_one('[name="hdnUrlPaginar"]')
        if not form or not url or url.get("value") != (
            "externo_controlador.php?acao=jurisprudencia@jurisprudencia/ajax_paginar_resultado"
        ):
            return None
        payload: dict[str, str] = {}
        for field in form.select("input[name], select[name], textarea[name]"):
            name = field.get("name")
            if not name or field.has_attr("disabled"):
                continue
            if field.get("type") in ("checkbox", "radio") and not field.has_attr("checked"):
                continue
            if field.name == "select":
                option = field.select_one("option[selected]")
                if option:
                    payload[name] = option.get("value", "")
            elif field.name == "textarea":
                payload[name] = field.get_text()
            else:
                payload[name] = field.get("value", "")
        if (payload.get("selOrigem[]") != "5" or payload.get("selTipoDocumento[]") != "1"
                or payload.get("rdoCampo") != "E" or payload.get("selTamanhoPagina") != "10"):
            return None
        return payload

    @staticmethod
    def _is_form(body: bytes) -> bool:
        soup = BeautifulSoup(body.decode("iso-8859-1"), "html.parser")
        form = soup.select_one("form#frmJurisprudenciaPesquisa")
        return bool(form and form.select_one('[name="txtPesquisa"]'))

    @classmethod
    def _response_failure(cls, response: httpx.Response) -> SearchStatus | None:
        if response.status_code == 429:
            return SearchStatus.RATE_LIMITED
        if response.headers.get("cf-mitigated") == "challenge":
            return SearchStatus.ANTI_AUTOMATION_CHALLENGE
        if response.status_code >= 500 or len(response.content) > cls.max_response_bytes:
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
    def _detail_url(cls, card) -> tuple[str | None, str | None]:
        card_id = card.get("id", "").removeprefix("resultado")
        identifier = card_id if card_id.isdigit() else None
        node = card.select_one("a.inteiroTeor[data-link]")
        if not node:
            return None, identifier
        url = urljoin(cls.base, node["data-link"])
        parsed = urlparse(url)
        params = parse_qs(parsed.query)
        link_id = params.get("id_jurisprudencia", [None])[0]
        if (parsed.scheme != "https" or parsed.netloc != "eproc1g.tjsp.jus.br"
                or parsed.path != "/eproc/externo_controlador.php"
                or params.get("acao") != [cls.detail_action]
                or not identifier or link_id != identifier):
            return None, identifier
        return url, identifier

    @staticmethod
    def _process_url(card) -> tuple[str | None, str | None]:
        link = card.select_one("a.numero-processo")
        if not link:
            return None, None
        label = link.get_text(" ", strip=True)
        process = label.split("/")[0].strip()
        href = link.get("href", "")
        parsed = urlparse(href)
        params = parse_qs(parsed.query)
        if not process or "/TJSP" not in label:
            return None, None
        if (parsed.scheme != "https" or parsed.netloc != "eproc2g-consulta.tjsp.jus.br"
                or parsed.path != "/eproc/externo_controlador.php"
                or params.get("acao") != ["tjsp@consulta_publica_eproc/exibir_processo"]
                or params.get("num_processo") != ["".join(c for c in process if c.isdigit())]):
            return None, None
        return href, process

    @classmethod
    def _parse_card(
        cls, card, query: CourtSearchQuery, retrieved_at: str, page: int = 1
    ) -> CourtDecision | None:
        process_url, process = cls._process_url(card)
        if not process:
            return None
        values = {}
        for field in card.select(".resLabel"):
            sibling = field.find_next_sibling(class_="resValue")
            if sibling:
                label = " ".join(field.get_text(" ", strip=True).upper().split())
                values[label] = sibling.get_text(" ", strip=True)
        summary = values.get("EMENTA")
        if not summary:
            return None
        link = card.select_one("a.numero-processo")
        process_area = link.find_parent(class_="row") if link else None
        class_node = process_area.select_one("span") if process_area else None
        case_class = class_node.get_text(" ", strip=True) if class_node else None
        detail_url, identifier = cls._detail_url(card)
        return CourtDecision(
            source=cls.source,
            official=True,
            official_identifier=identifier,
            official_url=detail_url,
            full_text_url=detail_url,
            process_url=process_url,
            retrieved_at=retrieved_at,
            original_query=query.text,
            executed_query=f"ementa: {query.text.strip()}; origem: TJSP 2º grau; tipo: acórdão; página: {page}",
            process_number=process,
            case_class=case_class,
            court="TJSP",
            chamber=values.get("ÓRGÃO JULGADOR"),
            rapporteur=values.get("RELATOR") or values.get("RELATORA"),
            judgment_date=cls._date(values.get("DATA DO JULGAMENTO")),
            publication_date=cls._date(values.get("DATA DA PUBLICAÇÃO")),
            decision_type="Acórdão",
            summary=summary,
        )

    def _status(self, query: CourtSearchQuery, status: SearchStatus) -> SearchResult:
        messages = {
            SearchStatus.SUCCESS_EMPTY: "Nenhum acórdão na consulta limitada do eproc TJSP; isso não prova ausência de precedentes.",
            SearchStatus.UPSTREAM_UNAVAILABLE: "Pesquisa de jurisprudência do TJSP indisponível.",
            SearchStatus.UPSTREAM_CHANGED: "Não foi possível validar a resposta do TJSP.",
            SearchStatus.RATE_LIMITED: "O TJSP limitou as consultas no momento.",
            SearchStatus.ANTI_AUTOMATION_CHALLENGE: "O portal do TJSP exige verificação.",
            SearchStatus.INVALID_QUERY: "Consulta inválida.",
        }
        return SearchResult(query, sources=(SearchSourceStatus(self.source, status, messages[status]),))
