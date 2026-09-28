from fastapi.testclient import TestClient
from nexo.api import create_app
from nexo.application import normalize_cnj
from nexo.domain import ProcessCoverage, ProcessQueryResult, PublicProcess

TJMG = "5006259-17.2015.8.13.0145"
TJSP = "4003564-36.2025.8.26.0100"
RAW_TJMG = "50062591720158130145"


def public_process(system: str, process_id: str) -> PublicProcess:
    return PublicProcess(
        process_number=RAW_TJMG, official_identifier=f"{system}:{process_id}",
        official_url="https://consulta.tjmg.jus.br/pesquisa?q=example", source="TJMG_UNIFIED",
        system=system, instance="Primeira Instância", case_class="Classe sintética",
        subjects=(), district=None, judicial_body=None, judge=None, distribution_date=None,
        phase=None, active_parties=(), passive_parties=(), movements=(),
        last_movement_date=None, retrieved_at="2026-09-28T12:00:00+00:00",
    )


class Adapter:
    source = "TJMG_UNIFIED"

    def __init__(self, status="SUCCESS_WITH_RESULTS"):
        self.calls = []
        self.status = status

    async def query(self, number):
        self.calls.append(number)
        if self.status != "SUCCESS_WITH_RESULTS":
            return ProcessQueryResult(number, self.source, self.status,
                                      message="Estado sintético da fonte")
        return ProcessQueryResult(
            number, self.source, self.status,
            processes=(public_process("SIAP", "1"), public_process("PJE", "2")),
            coverage=ProcessCoverage(3, 2, ("PJE", "SIAP"), 20, True,
                                     "Histórico parcial da fonte"),
        )


def setup(tmp_path, adapter):
    return TestClient(create_app(tmp_path / "cases.sqlite3", process_adapter=adapter))


def create_case(api, number=None):
    response = api.post("/v1/cases", json={
        "title": "Caso sintético", "practice_area": "Cível", "process_number": number,
    })
    assert response.status_code == 201
    return response.json()["id"]


def refresh(api, case_id):
    return api.post(f"/v1/cases/{case_id}/refresh-process-data")


def test_refresh_reuses_single_process_service_and_keeps_records_separate(tmp_path):
    adapter = Adapter()
    api = setup(tmp_path, adapter)
    case_id = create_case(api, TJMG)
    response = refresh(api, case_id)
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    data = response.json()
    assert data["status"] == "SUCCESS_WITH_RESULTS"
    assert [p["official_identifier"] for p in data["processes"]] == ["SIAP:1", "PJE:2"]
    assert data["coverage"]["partial"] is True
    assert adapter.calls == [RAW_TJMG]
    assert api.get(f"/v1/cases/{case_id}").json()["process_number"] == TJMG


def test_missing_invalid_and_other_court_never_contact_tjmg(tmp_path):
    adapter = Adapter()
    api = setup(tmp_path, adapter)
    missing = create_case(api)
    invalid = create_case(api, "5006259-18.2015.8.13.0145")
    other = create_case(api, TJSP)
    assert refresh(api, missing).json()["status"] == "NO_PROCESS_NUMBER"
    assert refresh(api, invalid).json()["status"] == "INVALID_QUERY"
    assert normalize_cnj(TJSP) is not None
    response = refresh(api, other)
    assert response.json()["status"] == "SOURCE_NOT_AVAILABLE"
    assert response.json()["message"] == "Atualização oficial ainda não disponível para este tribunal."
    assert adapter.calls == []
    assert refresh(api, "unknown").status_code == 404


def test_restricted_and_upstream_statuses_are_preserved(tmp_path):
    for status in ("ACCESS_RESTRICTED", "UPSTREAM_UNAVAILABLE", "UPSTREAM_CHANGED",
                   "RATE_LIMITED", "ANTI_AUTOMATION_CHALLENGE", "PROCESS_NOT_FOUND"):
        adapter = Adapter(status)
        api = setup(tmp_path / status, adapter)
        case_id = create_case(api, TJMG)
        result = refresh(api, case_id).json()
        assert result["status"] == status
        assert result["processes"] == []
        assert adapter.calls == [RAW_TJMG]
