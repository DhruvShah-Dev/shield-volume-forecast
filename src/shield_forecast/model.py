"""Forecast rules and scoring. All volumes are in thousands of Shield tests."""
import csv
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def rows(name, folder=None):
    with open((folder or ROOT / "data") / f"{name}.csv", encoding="utf-8", newline="") as f:
        out = list(csv.DictReader(f))
    for r in out:
        for k in r:
            if k.endswith("_k"):
                r[k] = float(r[k])
    return out


def load(folder=None):
    actuals = {r["quarter"]: r["tests_k"] for r in rows("actuals", folder)}
    return actuals, rows("guidance", folder), rows("forecasts", folder)


def through(actuals, quarter):
    """Only what had been reported once `quarter` was out."""
    return {q: v for q, v in actuals.items() if q <= quarter}


def adds(actuals):
    v = [actuals[q] for q in sorted(actuals)]
    return [b - a for a, b in zip(v, v[1:])]


def rnd(x):
    return math.floor(x + 0.5)


def implied_rest(g, actuals):
    """What full-year guidance leaves for the quarters not yet reported."""
    done = sum(v for q, v in through(actuals, g["after_quarter"]).items() if q[:4] == g["year"])
    return g["low_k"] - done, g["high_k"] - done


def q4_scenarios(actuals, guidance, year):
    """Low, base and high for Q4 of `year`, using data through Q3."""
    known = through(actuals, f"{year}Q3")
    last, steps = known[f"{year}Q3"], adds(known)
    top = {}
    for y in (year - 1, year):
        g = next(g for g in guidance if g["after_quarter"] == f"{y}Q3")
        top[y] = implied_rest(g, known)[1]
    beat = known[f"{year - 1}Q4"] / top[year - 1]
    return {
        "low": rnd(last + min(steps[-4:])),   # weakest step of the last four quarters
        "base": rnd(last + steps[-1]),        # same step as last quarter
        "high": rnd(top[year] * beat),        # beats guidance's top end like last year
    }


def full_year_rule(actuals, after_quarter, year):
    """Base rule run forward: every remaining quarter adds the same as the last one."""
    known = through(actuals, after_quarter)
    level, step = known[after_quarter], adds(known)[-1]
    total = 0
    for n in range(1, 5):
        q = f"{year}Q{n}"
        if q in known:
            total += known[q]
        else:
            level += step
            total += level
    return total


def revisions(actuals, guidance, year):
    """Rebuilt after each report, with each change split into level and pace."""
    out, prev = [], None
    for g in (g for g in guidance if g["year"] == str(year)):
        aq = g["after_quarter"]
        known = through(actuals, aq)
        row = {**g, "fy": full_year_rule(actuals, aq, year), "step": adds(known)[-1],
               "actual": known[aq], "expected": None, "level": None, "pace": None}
        if prev:
            left = 4 - int(aq[-1])
            row["expected"] = prev["actual"] + prev["step"]
            row["level"] = (row["actual"] - row["expected"]) * (left + 1)
            row["pace"] = (row["step"] - prev["step"]) * left * (left + 1) / 2
        out.append(row)
        prev = row
    return out


RULES = {
    "Add what last quarter added (used)": lambda v: 2 * v[-1] - v[-2],
    "Add the average of the last two": lambda v: v[-1] + (v[-1] - v[-3]) / 2,
    "Grow by last quarter's percentage": lambda v: v[-1] ** 2 / v[-2],
    "No growth": lambda v: v[-1],
}


def backtest(actuals, first="2025Q3", last="2026Q3"):
    qs = sorted(actuals)
    out = []
    for name, rule in RULES.items():
        miss = [actuals[q] - rule([actuals[p] for p in qs if p < q]) for q in qs if first <= q <= last]
        nxt = rule([actuals[q] for q in qs if q <= last])
        out.append({"rule": name, "misses": miss, "avg": sum(map(abs, miss)) / len(miss), "next": nxt})
    return out


def score(forecast, actuals, guidance):
    """None until the actual is in data/actuals.csv."""
    actual = actuals.get(forecast["quarter"])
    if actual is None:
        return None
    g = next(g for g in guidance if g["after_quarter"] == forecast["data_through"])
    mid = sum(implied_rest(g, actuals)) / 2
    return {"actual": actual, "miss": actual - forecast["base_k"], "guide_miss": actual - mid,
            "in_range": forecast["low_k"] <= actual <= forecast["high_k"]}
