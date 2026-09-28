import pytest
from nexo.domain import STJSearchFilters
from nexo.stj import STJResourceCatalog
from nexo.stj_planner import STJLimits, STJResource, STJResourcePlanner

KNOWN = tuple(organ for _, organ in STJResourceCatalog.datasets)
PLANNER = STJResourcePlanner(KNOWN)
BASE = "https://dadosabertos.web.stj.jus.br/dataset/example/resource/example/download/"


def resource(organ, month, size=100, suffix=""):
    return STJResource(organ, f"{BASE}{organ}/{month}{suffix}.json", f"{month}30.json", size)


def test_default_uses_only_latest_month_and_distributes_organs():
    resources = (
        resource("Quarta Turma", "202607"), resource("Quarta Turma", "202608"),
        resource("Terceira Turma", "202608"), resource("Corte Especial", "202608"),
    )
    plan = PLANNER.plan(resources, STJSearchFilters(), STJLimits(max_resources=2))
    assert [(r.organ, r.month) for r in plan.selected] == [
        ("Quarta Turma", "202608"), ("Terceira Turma", "202608")
    ]
    assert plan.requested_months == ("202608",)
    assert {s.reason for s in plan.skipped} == {"OUTSIDE_DATE_RANGE", "RESOURCE_LIMIT"}


def test_explicit_organs_and_one_month_with_following_publication():
    resources = (
        resource("Quarta Turma", "202607"), resource("Quarta Turma", "202608"),
        resource("Terceira Turma", "202607"), resource("Corte Especial", "202608"),
    )
    plan = PLANNER.plan(
        resources,
        STJSearchFilters(
            date_from="2026-07-01", date_to="2026-07-31",
            court_bodies=("Quarta Turma",),
        ),
        STJLimits(),
    )
    assert [(r.organ, r.month) for r in plan.selected] == [
        ("Quarta Turma", "202608"), ("Quarta Turma", "202607")
    ]
    assert plan.requested_months == ("202607",)
    assert any(s.reason == "COURT_BODY_NOT_SELECTED" for s in plan.skipped)


def test_three_month_window_budget_size_and_order():
    resources = tuple(
        resource(organ, month, 120 if month == "202606" and organ == "Quarta Turma" else 100)
        for month in ("202605", "202606", "202607", "202608")
        for organ in ("Quarta Turma", "Terceira Turma")
    )
    plan = PLANNER.plan(
        resources,
        STJSearchFilters(date_from="2026-05-01", date_to="2026-08-31"),
        STJLimits(max_resources=4, max_resource_bytes=110, max_total_bytes=300, max_months=3),
    )
    assert [r.month for r in plan.selected] == ["202608", "202607", "202606"]
    assert [r.organ for r in plan.selected] == [
        "Quarta Turma", "Quarta Turma", "Terceira Turma"
    ]
    assert {s.reason for s in plan.skipped} >= {
        "MONTH_LIMIT", "TOO_LARGE", "TOTAL_BYTE_BUDGET"
    }


def test_missing_body_and_duplicate_resource_are_explained():
    item = resource("Quarta Turma", "202608")
    plan = PLANNER.plan(
        (item, item), STJSearchFilters(court_bodies=("Quarta Turma", "Sexta Turma")),
        STJLimits(),
    )
    assert len(plan.selected) == 1
    assert {s.reason for s in plan.skipped} == {
        "DUPLICATE_RESOURCE", "NO_ELIGIBLE_RESOURCE"
    }
    assert plan.available_organs == ("Quarta Turma",)


@pytest.mark.parametrize(
    "filters",
    [
        STJSearchFilters(date_from="2026-02-30"),
        STJSearchFilters(date_from="2026/08/01"),
        STJSearchFilters(date_from="2026-09-01", date_to="2026-08-01"),
        STJSearchFilters(court_bodies=("Órgão inexistente",)),
        STJSearchFilters(max_resources=-1),
    ],
)
def test_invalid_filters_rejected_before_network(filters):
    with pytest.raises(ValueError):
        PLANNER.plan((), filters, STJLimits())
