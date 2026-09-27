from fastapi.testclient import TestClient
from nexo.api import create_app


class UnconfiguredProvider:
    configured = False


class ConfiguredProvider:
    configured = True

    async def respond(self, instructions, messages):
        assert "Nunca invente" in instructions
        assert messages[-1].content == "Qual é o contexto?"
        return "Resposta sintética de teste."


class EmptyAdapter:
    source = "TEST_SOURCE"

    async def search(self, query):
        from nexo.domain import SearchResult, SearchSourceStatus, SearchStatus

        return SearchResult(
            query,
            sources=(SearchSourceStatus(self.source, SearchStatus.SUCCESS_EMPTY),),
        )


def client(tmp_path):
    return TestClient(
        create_app(tmp_path / "api.sqlite3", [EmptyAdapter()], UnconfiguredProvider())
    )


def test_case_api_and_advisor_without_key(tmp_path):
    api = client(tmp_path)
    assert api.get("/health").json() == {"status": "ok"}
    assert api.get("/v1/capabilities").json()["advisor"] == "CONFIGURATION_REQUIRED"
    created = api.post(
        "/v1/cases", json={"title": "Cobrança", "practice_area": "Cível"}
    )
    assert created.status_code == 201
    case_id = created.json()["id"]
    assert api.get(f"/v1/cases/{case_id}").json()["title"] == "Cobrança"
    assert len(api.get("/v1/cases").json()) == 1
    changed = api.patch(f"/v1/cases/{case_id}", json={"client_name": "Pessoa A"})
    assert changed.json()["client_name"] == "Pessoa A"
    assert api.get(f"/v1/cases/{case_id}/conversation").json() == []
    response = api.post(f"/v1/cases/{case_id}/messages", json={"content": "Olá"})
    assert response.status_code == 503
    assert response.json()["detail"] == "CONFIGURATION_REQUIRED"


def test_search_api_explicit_empty_and_invalid(tmp_path):
    api = client(tmp_path)
    empty = api.post(
        "/v1/search", json={"query": "termo de teste", "sources": ["TEST_SOURCE"]}
    )
    assert empty.status_code == 200
    assert empty.json()["sources"][0]["status"] == "SUCCESS_EMPTY"
    assert empty.json()["decisions"] == []
    invalid = api.post("/v1/search", json={"query": "termo", "sources": ["UNKNOWN"]})
    assert invalid.json()["sources"][0]["status"] == "INVALID_QUERY"
    assert api.post("/v1/search", json={"query": "a"}).status_code == 422


def test_advisor_conversation_persists_with_configured_provider(tmp_path):
    api = TestClient(
        create_app(tmp_path / "advisor.sqlite3", [EmptyAdapter()], ConfiguredProvider())
    )
    case_id = api.post(
        "/v1/cases", json={"title": "Caso sintético", "practice_area": "Cível"}
    ).json()["id"]
    response = api.post(
        f"/v1/cases/{case_id}/messages", json={"content": "Qual é o contexto?"}
    )
    assert response.status_code == 200
    assert [item["role"] for item in response.json()] == ["user", "assistant"]
    history = api.get(f"/v1/cases/{case_id}/conversation").json()
    assert len(history) == 2
    assert history[1]["content"] == "Resposta sintética de teste."
