"""Transport-neutral MCP-facing operations; no remote server is exposed."""

from dataclasses import asdict

from .bootstrap import Services
from .domain import CourtSearchQuery


class MCPToolFacade:
    def __init__(self, services: Services):
        self.services = services

    def consultar_capacidades_fontes(self) -> dict:
        return {
            "sources": list(self.services.search.adapters),
            "advisor": self.services.advisor.status(),
        }

    async def buscar_jurisprudencia_ao_vivo(self, query: str, sources: list[str]) -> dict:
        result = await self.services.search.search(CourtSearchQuery(query, tuple(sources)))
        return asdict(result)
