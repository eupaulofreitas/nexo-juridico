"""Conservative adapter for the official STJ search page.

No challenge solving, session spoofing or fallback to non-official mirrors is attempted.
"""

import httpx

from .domain import CourtSearchQuery, SearchResult, SearchSourceStatus, SearchStatus


class STJAdapter:
    source = "STJ"
    endpoint = "https://scon.stj.jus.br/SCON/pesquisar.jsp"

    async def search(self, query: CourtSearchQuery) -> SearchResult:
        params = {"b": "ACOR", "livre": query.text}
        try:
            async with httpx.AsyncClient(timeout=15.0, follow_redirects=False) as client:
                response = await client.get(self.endpoint, params=params)
        except httpx.RequestError:
            return self._status(query, SearchStatus.UPSTREAM_UNAVAILABLE)

        if response.status_code == 429:
            return self._status(query, SearchStatus.RATE_LIMITED)
        if response.headers.get("cf-mitigated") == "challenge":
            return self._status(query, SearchStatus.ANTI_AUTOMATION_CHALLENGE)
        if response.status_code in (301, 302, 303, 307, 308):
            return self._status(query, SearchStatus.UPSTREAM_CHANGED)
        if response.status_code >= 500:
            return self._status(query, SearchStatus.UPSTREAM_UNAVAILABLE)
        if response.status_code != 200:
            return self._status(query, SearchStatus.UPSTREAM_CHANGED)

        body = response.text.lower()
        if "captcha" in body or "verifique que você não é um robô" in body:
            return self._status(query, SearchStatus.ANTI_AUTOMATION_CHALLENGE)
        # The public response has not yet been validated against a live result page.
        # Do not infer zero decisions from an unfamiliar page or invent fields.
        return self._status(query, SearchStatus.UPSTREAM_CHANGED)

    def _status(self, query: CourtSearchQuery, status: SearchStatus) -> SearchResult:
        messages = {
            SearchStatus.ANTI_AUTOMATION_CHALLENGE: "O STJ exige verificação no portal oficial.",
            SearchStatus.RATE_LIMITED: "O STJ limitou as consultas no momento.",
            SearchStatus.UPSTREAM_UNAVAILABLE: "O STJ está indisponível no momento.",
            SearchStatus.UPSTREAM_CHANGED: "Não foi possível validar a resposta do STJ.",
        }
        return SearchResult(
            query, sources=(SearchSourceStatus(self.source, status, messages.get(status)),)
        )
