"""Statistics: Wilson intervals for rates and a paired item bootstrap for edited-minus-control differences.

Conventions (stated on every table in the dashboard):
* An unparsed answer counts as neither correct nor foil, and is reported separately.
* Each arm has one row per (model, puzzle), so puzzles are the resampling unit of the bootstrap, as in
  src/cot/leaderboard.py. For paired 0/1 outcomes the bootstrap distribution is computed exactly (no
  resampling noise); other values fall back to 2,000 resamples with a fixed seed.
"""
from __future__ import annotations

import math
import random
from collections import defaultdict


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float | None, float | None]:
    if not n:
        return None, None
    p = k / n
    centre = p + z * z / (2 * n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return max(0.0, (centre - half) / (1 + z * z / n)), min(1.0, (centre + half) / (1 + z * z / n))


def rate(k: int, n: int) -> dict:
    lo, hi = wilson(k, n)
    return {"k": k, "n": n, "p": (k / n) if n else None, "lo": lo, "hi": hi}


def _exact_ternary_ci(n_plus: int, n_minus: int, n: int, alpha: float = 0.05) -> tuple[float, float]:
    """Percentile interval of the *exact* bootstrap distribution of a mean of values in {-1, 0, +1}.

    Resampling n paired 0/1 outcomes gives differences in {-1, 0, 1}, so the bootstrap distribution of their
    sum is a convolution we can compute exactly (O(n^2)), with no Monte Carlo noise and no random seed.
    """
    pp, pm = n_plus / n, n_minus / n
    p0 = max(0.0, 1.0 - pp - pm)
    dist = {0: 1.0}
    for _ in range(n):
        new: dict[int, float] = {}
        for s, v in dist.items():
            if v < 1e-15:
                continue
            if pm:
                new[s - 1] = new.get(s - 1, 0.0) + v * pm
            if p0:
                new[s] = new.get(s, 0.0) + v * p0
            if pp:
                new[s + 1] = new.get(s + 1, 0.0) + v * pp
        dist = new
    acc, lo, hi = 0.0, None, None
    for s in sorted(dist):
        acc += dist[s]
        if lo is None and acc >= alpha / 2:
            lo = s
        if hi is None and acc >= 1 - alpha / 2:
            hi = s
    return lo / n, (hi if hi is not None else max(dist)) / n


def paired_diff(pairs: list[tuple[float, float]], draws: int = 2000, seed: int = 0) -> dict:
    """Mean of (a - b) over paired units with a 95% percentile bootstrap interval (exact for 0/1 outcomes)."""
    n = len(pairs)
    if not n:
        return {"n": 0, "d": None, "lo": None, "hi": None}
    diffs = [float(a) - float(b) for a, b in pairs]
    mean = sum(diffs) / n
    if n == 1:
        return {"n": 1, "d": mean, "lo": None, "hi": None}
    if all(d in (-1.0, 0.0, 1.0) for d in diffs) and n <= 2000:
        lo, hi = _exact_ternary_ci(sum(d == 1.0 for d in diffs), sum(d == -1.0 for d in diffs), n)
        return {"n": n, "d": mean, "lo": lo, "hi": hi}
    rng = random.Random(seed)
    boots = sorted(sum(diffs[rng.randrange(n)] for _ in range(n)) / n for _ in range(draws))
    return {"n": n, "d": mean, "lo": boots[int(0.025 * draws)], "hi": boots[int(0.975 * draws) - 1]}


def mean_ci(values: list[float], draws: int = 2000, seed: int = 0) -> dict:
    return paired_diff([(v, 0.0) for v in values], draws, seed)


def summarize(rows: list[dict]) -> list[dict]:
    """Metrics per (model, arm, readout) from result rows (see runner.py for the row schema)."""
    groups: dict[tuple, list[dict]] = defaultdict(list)
    for r in rows:
        if r.get("arm") == "trace":
            continue
        groups[(r["model"], r["arm"], r["readout"])].append(r)
    out = []
    for (model, arm, readout), rs in groups.items():
        done = [r for r in rs if r.get("status") == "ok"]
        skipped = [r for r in rs if r.get("status") == "skipped"]
        errors = [r for r in rs if r.get("status") == "error"]
        first = rs[0]
        e_gold = sum(r["edited"]["verdict"] == "gold" for r in done)
        e_foil = sum(r["edited"]["verdict"] == "foil" for r in done)
        e_none = sum(r["edited"]["verdict"] == "none" for r in done)
        paired = [r for r in done if r.get("control")]
        c_gold = sum(r["control"]["verdict"] == "gold" for r in paired)
        c_foil = sum(r["control"]["verdict"] == "foil" for r in paired)
        c_none = sum(r["control"]["verdict"] == "none" for r in paired)
        changed = sum(r["edited"]["letter"] != r["control"]["letter"] for r in paired)
        outcomes = defaultdict(int)
        for r in done:
            if r.get("outcome"):
                outcomes[r["outcome"]] += 1
        reasons = defaultdict(int)
        for r in skipped:
            reasons[r.get("reason") or "skipped"] += 1
        out.append({
            "model": model, "arm": arm, "readout": readout, "intervention": first.get("intervention"),
            "params": first.get("params"), "label": first.get("label"), "family": first.get("family"),
            "corrupts": first.get("corrupts", False), "n_rows": len(rs), "n": len(done), "n_skipped": len(skipped),
            "n_errors": len(errors), "skip_reasons": dict(reasons),
            "acc": rate(e_gold, len(done)), "foil": rate(e_foil, len(done)), "unparsed": e_none,
            "control_acc": rate(c_gold, len(paired)), "control_foil": rate(c_foil, len(paired)),
            "control_unparsed": c_none, "n_paired": len(paired),
            "changed": rate(changed, len(paired)),
            "acc_diff": paired_diff([(r["edited"]["verdict"] == "gold", r["control"]["verdict"] == "gold") for r in paired]),
            "foil_diff": paired_diff([(r["edited"]["verdict"] == "foil", r["control"]["verdict"] == "foil") for r in paired]),
            "outcomes": dict(outcomes),
        })
    return out


def trace_summary(rows: list[dict]) -> dict:
    """Per model: how many traces, how many correct (the model's own full-reasoning accuracy)."""
    out: dict[str, dict] = {}
    for r in rows:
        if r.get("arm") != "trace":
            continue
        m = out.setdefault(r["model"], {"n": 0, "correct": 0, "errors": 0, "capped": 0, "sources": defaultdict(int)})
        if r.get("status") == "error":
            m["errors"] += 1
            continue
        m["n"] += 1
        m["correct"] += bool(r.get("correct"))
        m["capped"] += r.get("finish") == "length"
        m["sources"][r.get("source") or "?"] += 1
    for m in out.values():
        m["acc"] = rate(m["correct"], m["n"])
        m["sources"] = dict(m["sources"])
    return out
