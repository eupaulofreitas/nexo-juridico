import asyncio

import httpx
from nexo import stj
from nexo.domain import CourtSearchQuery, SearchStatus


def test_stj_challenge_is_reported_without_parsing(monkeypatch):
    real_client = httpx.AsyncClient
    transport = httpx.MockTransport(
        lambda request: httpx.Response(
            403, headers={"Cf-Mitigated": "challenge"}, text="Verification required"
        )
    )
    monkeypatch.setattr(
        stj.httpx,
        "AsyncClient",
        lambda **kwargs: real_client(transport=transport, **kwargs),
    )
    result = asyncio.run(stj.STJAdapter().search(CourtSearchQuery("termo", ("STJ",))))
    assert result.sources[0].status == SearchStatus.ANTI_AUTOMATION_CHALLENGE
    assert result.decisions == ()


def test_stj_unknown_html_is_not_reported_as_empty(monkeypatch):
    real_client = httpx.AsyncClient
    transport = httpx.MockTransport(
        lambda request: httpx.Response(200, text="<html>unknown</html>")
    )
    monkeypatch.setattr(
        stj.httpx,
        "AsyncClient",
        lambda **kwargs: real_client(transport=transport, **kwargs),
    )
    result = asyncio.run(stj.STJAdapter().search(CourtSearchQuery("termo", ("STJ",))))
    assert result.sources[0].status == SearchStatus.UPSTREAM_CHANGED
