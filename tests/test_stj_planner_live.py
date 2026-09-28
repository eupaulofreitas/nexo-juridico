"""Opt-in, bounded live performance scenarios against official STJ open data."""

import asyncio
import os

import pytest
from nexo.domain import CourtSearchQuery, SearchStatus, STJSearchFilters
from nexo.stj import STJAdapter

TEXT = "responsabilidade civil dano moral"
AUGUST = {"date_from": "2026-08-01", "date_to": "2026-08-31"}
THREE_MONTHS = {"date_from": "2026-06-01", "date_to": "2026-08-31"}
SCENARIOS = (
    ("A", STJSearchFilters(**AUGUST, court_bodies=("Quarta Turma",), max_resources=1)),
    ("B", STJSearchFilters(**AUGUST, court_bodies=("Quarta Turma", "Terceira Turma"),
                            max_resources=2)),
    ("C", STJSearchFilters(**AUGUST)),
    ("D", STJSearchFilters(**THREE_MONTHS, court_bodies=("Quarta Turma",))),
    ("E", STJSearchFilters(**THREE_MONTHS)),
)


@pytest.mark.skipif(os.getenv("NEXO_STJ_PLANNER_LIVE_TEST") != "1",
                    reason="bounded live benchmark is opt-in")
def test_stj_planner_live_scenarios():
    for label, filters in SCENARIOS:
        result = asyncio.run(STJAdapter().search(
            CourtSearchQuery(TEXT, ("STJ",), filters)
        ))
        source = result.sources[0]
        coverage = source.coverage
        assert source.status in (SearchStatus.SUCCESS_WITH_RESULTS, SearchStatus.SUCCESS_EMPTY)
        assert coverage is not None
        assert coverage.processed_resources <= 6
        assert coverage.transferred_bytes <= 21_000_000
        print(
            f"{label}: status={source.status} planned={coverage.planned_resources} "
            f"processed={coverage.processed_resources} skipped={coverage.skipped_counts} "
            f"bytes={coverage.transferred_bytes} seconds={coverage.elapsed_seconds} "
            f"results={len(result.decisions)} organs={coverage.consulted_court_bodies} "
            f"months={coverage.consulted_months}",
            flush=True,
        )
        if label == "A":
            assert any(d.chamber == "QUARTA TURMA" for d in result.decisions)
        if label == "B":
            assert {"QUARTA TURMA", "TERCEIRA TURMA"} <= {
                d.chamber for d in result.decisions
            }


@pytest.mark.skipif(os.getenv("NEXO_STJ_PLANNER_LIVE_TEST") != "1",
                    reason="bounded live benchmark is opt-in")
def test_third_panel_single_month():
    filters = STJSearchFilters(**AUGUST, court_bodies=("Terceira Turma",), max_resources=1)
    result = asyncio.run(STJAdapter().search(CourtSearchQuery(TEXT, ("STJ",), filters)))
    assert result.sources[0].status == SearchStatus.SUCCESS_WITH_RESULTS
    assert result.sources[0].coverage.processed_resources == 1
    assert all(d.chamber == "TERCEIRA TURMA" for d in result.decisions)
    assert any(d.official_identifier == "1460095" for d in result.decisions)
