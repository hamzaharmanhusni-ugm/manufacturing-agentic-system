"""Deterministic decision engine (proposal chapter 6). No LLM touches these numbers.

Eq. 1-2   usable stock, days of cover
Eq. 14    packing plant priority: grade 1-5 per criterion, weighted sum
Eq. 15-16 ship ranking: SAW normalisation (benefit x/max, cost min/x), weight re-scaling for missing data
Eq. 17-18 greedy assignment, one ship per plant, up to three alternatives
"""
from shared.config import FAILURE_RISK_BLOCK, FAILURE_RISK_WARN, SLACK_WARN_H, WAVE_LIMIT_M

PLANT_WEIGHTS = {"stockout_days": 0.35, "endurance_days": 0.20, "selling_price": 0.20,
                 "forecast_demand": 0.15, "contribution_margin": 0.10}
SHIP_WEIGHTS = {"arrival_hours": 0.35, "capacity_ton": 0.20, "proven_calls": 0.20,
                "evidence": 0.15, "wave_m": 0.10}
SHIP_COST = {"arrival_hours", "wave_m"}

# Grade boundaries b(i,1..4). "smaller is more urgent" criteria get reversed grades.
PLANT_BOUNDS = {
    "stockout_days": ([2, 4, 7, 10], True),
    "endurance_days": ([3, 5, 8, 12], True),
    "selling_price": ([1_250_000, 1_350_000, 1_450_000, 1_550_000], False),
    "forecast_demand": ([300, 450, 600, 800], False),
    "contribution_margin": ([220_000, 270_000, 320_000, 370_000], False),
}


def usable_stock(silos):
    """Eq. 1: sum over silos of max(0, level x capacity - dead stock)."""
    return sum(max(0.0, s["level_pct"] * s["capacity_ton"] - s["dead_stock_ton"]) for s in silos)


def days_of_cover(usable, p50_daily):
    """Eq. 2: usable / mean P50 demand over the 14-day horizon."""
    mean = sum(p50_daily) / len(p50_daily) if p50_daily else 0
    return usable / mean if mean > 0 else float("inf")


def grade(value, bounds, smaller_is_urgent):
    g = 1 + sum(int(value >= b) for b in bounds)  # 1..5, larger value -> higher grade
    return 6 - g if smaller_is_urgent else g


def plant_priority(plants):
    """Eq. 14. plants: list of dicts with the five criteria. Returns sorted copies with grades and score."""
    out = []
    for p in plants:
        grades = {k: grade(p[k], *PLANT_BOUNDS[k]) for k in PLANT_WEIGHTS}
        score = sum(PLANT_WEIGHTS[k] * grades[k] for k in PLANT_WEIGHTS)
        out.append({**p, "grades": grades, "priority_score": round(score, 3)})
    out.sort(key=lambda r: (-r["priority_score"], r["stockout_days"]))
    for i, r in enumerate(out, 1):
        r["rank"] = i
    return out


def saw_rank(candidates, weights=SHIP_WEIGHTS, cost=SHIP_COST):
    """Eq. 15-16. Criteria missing for every candidate are dropped and weights re-scaled (w')."""
    if not candidates:
        return []
    active = {k: w for k, w in weights.items() if any(c.get(k) is not None for c in candidates)}
    total = sum(active.values())
    active = {k: w / total for k, w in active.items()}
    norm = {}
    for k in active:
        vals = [c[k] for c in candidates if c.get(k) is not None]
        hi, lo = max(vals), min(vals)
        norm[k] = (lo, hi)
    ranked = []
    for c in candidates:
        r = {}
        for k in active:
            x = c.get(k)
            lo, hi = norm[k]
            if x is None:
                r[k] = 0.0
            elif k in cost:
                r[k] = lo / x if x > 0 else 1.0
            else:
                r[k] = x / hi if hi > 0 else 0.0
        score = sum(active[k] * r[k] for k in active)
        ranked.append({**c, "normalized": {k: round(v, 3) for k, v in r.items()},
                       "weights_used": {k: round(v, 3) for k, v in active.items()}, "saw_score": round(score, 4)})
    ranked.sort(key=lambda c: -c["saw_score"])
    return ranked


# AHP (Saaty) pairwise judgements behind SHIP_WEIGHTS, order: arrival, capacity, proven calls, evidence, wave.
SHIP_AHP = [[1, 2, 2, 2, 3],
            [1 / 2, 1, 1, 1, 2],
            [1 / 2, 1, 1, 1, 2],
            [1 / 2, 1, 1, 1, 2],
            [1 / 3, 1 / 2, 1 / 2, 1 / 2, 1]]
RI = {3: 0.58, 4: 0.90, 5: 1.12, 6: 1.24, 7: 1.32}


def ahp(matrix):
    """Weights by the geometric-mean method, then lambda max, CI = (lmax - n)/(n - 1), CR = CI/RI. CR < 0.10 is consistent."""
    n = len(matrix)
    gm = [(__import__("math").prod(row)) ** (1 / n) for row in matrix]
    w = [g / sum(gm) for g in gm]
    lmax = sum(sum(matrix[i][j] * w[j] for j in range(n)) / w[i] for i in range(n)) / n
    ci = (lmax - n) / (n - 1)
    return {"weights": [round(x, 3) for x in w], "lambda_max": round(lmax, 3), "CI": round(ci, 4), "CR": round(ci / RI[n], 4)}


def sensitivity(cands, keys=("arrival_hours", "capacity_ton"), step=0.2):
    """Does the winner change when one weight moves +/-20 % (others re-normalised)? SAW min/max normalisation depends on the
    candidate set, so this is run on the same set the planner ranked."""
    base = saw_rank(cands)[0]["vessel"]
    flips = []
    for k in keys:
        for sgn in (-1, 1):
            w = dict(SHIP_WEIGHTS)
            w[k] *= 1 + sgn * step
            win = saw_rank(cands, weights=w)[0]["vessel"]
            if win != base:
                flips.append(f"{win} wins if the {k.replace('_', ' ')} weight is {'+' if sgn > 0 else '-'}{int(step * 100)} %")
    return {"stable": not flips, "note": "; ".join(flips) or "winner unchanged for +/-20 % on arrival and capacity weights"}


def eligible(ship, cement_type):
    """Hard filters before ranking (proposal 6.8). Returns (ok, reason)."""
    if ship.get("in_maintenance"):
        return False, "in maintenance"
    if ship.get("committed"):
        return False, ship.get("committed_to") or "committed to another voyage"
    if cement_type not in ship.get("cement_types", []):
        return False, f"cannot carry {cement_type}"
    if ship.get("wave_m") is not None and ship["wave_m"] > WAVE_LIMIT_M:
        return False, f"sailing not advised (wave {ship['wave_m']} m)"
    if ship.get("failure_risk", 0) > FAILURE_RISK_BLOCK:
        return False, f"predictive maintenance: failure risk {ship['failure_risk']:.0%} in 14 days, dock first"
    return True, ""


def assign(priorities, ship_options, needs, n_alternatives=3):
    """Eq. 17-18 greedy assignment.

    priorities: output of plant_priority (sorted).
    ship_options: {plant_id: [ship dicts with arrival_hours, capacity_ton, ...]}.
    needs: {plant_id: {"cement_type": .., "space_ton": .., "needs_delivery": bool}}.
    """
    free = {s["vessel"] for opts in ship_options.values() for s in opts}
    plan, excluded = [], []
    for p in priorities:
        pid = p["plant_id"]
        need = needs[pid]
        if not need["needs_delivery"]:
            continue
        cands, warnings = [], []
        for s in ship_options.get(pid, []):
            ok, why = eligible(s, need["cement_type"])
            if not ok:
                excluded.append({"plant_id": pid, "vessel": s["vessel"], "reason": why})
                continue
            if s["vessel"] in free:
                cands.append(s)
        # Delay tolerance: slack = hours between the pessimistic arrival and the projected stock-out.
        stockout_h = p.get("stockout_days", 999) * 24
        for s in cands:
            s["slack_hours"] = round(stockout_h - (s["arrival_hours"] + (s.get("arrival_range_hours") or 0)), 1)
        in_time = [s for s in cands if s["slack_hours"] >= 0]
        if in_time:  # only vessels that beat the stock-out compete on SAW
            ranked = saw_rank(in_time) + sorted((s for s in cands if s["slack_hours"] < 0), key=lambda s: s["arrival_hours"])
        else:  # nobody beats it: the fastest vessel wins, whatever its SAW score
            ranked = sorted(saw_rank(cands), key=lambda s: s["arrival_hours"])
            if ranked:
                warnings.append("no vessel arrives before the stock-out: fastest vessel chosen")
        if not ranked:
            plan.append({"plant_id": pid, "vessel": None, "warning": "no eligible vessel", "priority": p})
            continue
        best = ranked[0]
        basis = "SAW" if best["slack_hours"] >= 0 else "fastest (late)"
        sens = (sensitivity(in_time) if len(in_time) >= 2 else
                {"stable": True, "note": "only one vessel arrives in time" if in_time else "no vessel arrives in time: fastest chosen, weights do not apply"})
        if best["slack_hours"] < 0:
            warnings.append(f"LATE: arrives {-best['slack_hours']:.0f} h after the projected stock-out, mitigation required")
        if 0 <= best["slack_hours"] < SLACK_WARN_H:
            warnings.append(f"thin margin: arrives only {best['slack_hours']:.0f} h before stock-out")
        if best.get("failure_risk", 0) > FAILURE_RISK_WARN:
            warnings.append(f"{best['vessel']} failure risk {best['failure_risk']:.0%} in 14 days")
        free.discard(best["vessel"])
        qty = int(min(best["capacity_ton"], need["space_ton"]))
        plan.append({"plant_id": pid, "cement_type": need["cement_type"], "vessel": best["vessel"],
                     "quantity_ton": qty, "arrival_hours": best["arrival_hours"],
                     "arrival_range_hours": best.get("arrival_range_hours"), "saw_score": best["saw_score"],
                     "slack_hours": best["slack_hours"], "basis": basis, "sensitivity": sens,
                     "ranking": ranked[:n_alternatives + 1], "alternatives": [r["vessel"] for r in ranked[1:n_alternatives + 1]],
                     "warnings": warnings, "priority": p})
    return plan, excluded


if __name__ == "__main__":  # python -m shared.decision_engine
    r = ahp(SHIP_AHP)
    print(r)
    assert r["CR"] < 0.10
    c = [{"vessel": "A", "arrival_hours": 30, "capacity_ton": 3000, "proven_calls": 3, "evidence": 1, "wave_m": 1},
         {"vessel": "B", "arrival_hours": 32, "capacity_ton": 7500, "proven_calls": 3, "evidence": 1, "wave_m": 1}]
    print(sensitivity(c))
