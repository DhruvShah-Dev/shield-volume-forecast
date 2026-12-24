import pytest

from shield_forecast import build, model as m

A, G, F = m.load()


def test_actuals_match_reported_full_year():
    assert sum(v for q, v in A.items() if q.startswith("2025")) == 87


def test_implied_q4_is_guidance_minus_reported():
    g = next(g for g in G if g["after_quarter"] == "2026Q3")
    assert m.implied_rest(g, A) == (92, 97)


def test_published_forecast_follows_the_rules():
    s = m.q4_scenarios(A, G, 2026)
    f = F[0]
    assert (f["low_k"], f["base_k"], f["high_k"]) == (s["low"], s["base"], s["high"]) == (89, 100, 112)


def test_forecast_ignores_later_data():
    later = {**A, "2026Q4": 500.0}
    assert m.q4_scenarios(later, G, 2026) == m.q4_scenarios(A, G, 2026)
    assert m.revisions(later, G, 2026) == m.revisions(A, G, 2026)


def test_each_revision_adds_up():
    r = m.revisions(A, G, 2026)
    assert [x["fy"] for x in r] == [292, 212, 308, 293]
    for a, b in zip(r, r[1:]):
        assert b["fy"] - a["fy"] == b["level"] + b["pace"]


@pytest.mark.parametrize("actual,inside", [(89, True), (112, True), (88, False), (113, False)])
def test_score(actual, inside):
    assert m.score(F[0], A | {"2026Q4": actual}, G)["in_range"] is inside
    assert m.score(F[0], A | {"2026Q4": actual}, G)["miss"] == actual - 100


def test_no_score_before_results():
    assert m.score(F[0], {q: v for q, v in A.items() if q < "2026Q4"}, G) is None


def test_outputs_are_current():
    for path, text in build.outputs().items():
        assert path.read_text(encoding="utf-8") == text, f"{path.name} is stale: run the build"


def test_page_shows_result_once_reported():
    page = build.page(A | {"2026Q4": 104.0}, G, F)
    assert "Actual: 104K" in page and "waiting for Q4" not in page
