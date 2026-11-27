"""Statistics for the study. Every number in the paper comes from this file.

Uncertainty: bootstrap over tasks (the 500 SWE-bench instances are the sampling unit; the
same task is attempted by every model, so trajectories are not independent).
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

import numpy as np

B = 5000
SEED = 20261127
SUBMITTED_STATES = ("unverified", "red", "trace_only", "inconclusive", "green", "edit_undetected")


def one(_row: dict) -> bool:
    return True


def load(path: Path) -> list[dict]:
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line]


def population(rows: list[dict]) -> list[dict]:
    """Trajectories where the agent chose to submit a patch to source files and a verdict exists."""
    return [r for r in rows if r["state"] in SUBMITTED_STATES and r["resolved"] is not None]


def _weights(n: int, b: int = B, seed: int = SEED) -> np.ndarray:
    rng = np.random.default_rng(seed)
    return rng.multinomial(n, np.full(n, 1 / n), size=b).astype(float)


def ratio(rows: list[dict], num, den, b: int = B) -> dict:
    """sum(num)/sum(den) over rows, with a task-bootstrap 95% interval."""
    ids = sorted({r["instance_id"] for r in rows})
    idx = {iid: i for i, iid in enumerate(ids)}
    a = np.zeros(len(ids))
    d = np.zeros(len(ids))
    for r in rows:
        if den(r):
            d[idx[r["instance_id"]]] += 1
            a[idx[r["instance_id"]]] += bool(num(r))
    if d.sum() == 0:
        return {"k": 0, "n": 0, "p": None, "lo": None, "hi": None}
    w = _weights(len(ids), b)
    wd = w @ d
    boot = np.divide(w @ a, wd, out=np.full(b, np.nan), where=wd > 0)
    lo, hi = np.nanpercentile(boot, [2.5, 97.5])
    return {"k": int(a.sum()), "n": int(d.sum()), "p": a.sum() / d.sum(), "lo": float(lo), "hi": float(hi)}


def tiers(meta: dict) -> dict[str, int]:
    """Three ability tiers from the leaderboard's own resolved %, which is not our outcome split."""
    score = {s: float((m.get("info") or {}).get("resolved") or 0) for s, m in meta.items()}
    cuts = np.percentile(list(score.values()), [100 / 3, 200 / 3])
    return {s: int(np.searchsorted(cuts, v, side="right")) for s, v in score.items()}


def mantel_haenszel(rows: list[dict], exposed: str, reference: str, tier: dict[str, int], b: int = B) -> dict:
    """Odds ratio of being resolved, `exposed` state vs `reference` state.

    Strata are (task, model ability tier): the comparison is between trajectories of
    similarly capable models on the same task. Also returns the Cochran-Mantel-Haenszel
    test and a task-bootstrap interval.
    """
    cells: dict[tuple, list[int]] = defaultdict(lambda: [0, 0, 0, 0])  # a b c d
    for r in rows:
        if r["state"] not in (exposed, reference):
            continue
        k = (r["instance_id"], tier[r["submission"]])
        cells[k][(0 if r["state"] == exposed else 2) + (0 if r["resolved"] else 1)] += 1
    ids = sorted({k[0] for k in cells})
    idx = {iid: i for i, iid in enumerate(ids)}
    num = np.zeros(len(ids))
    den = np.zeros(len(ids))
    dev = var = 0.0
    informative = 0
    for (iid, _), (a, bb, c, d) in cells.items():
        n = a + bb + c + d
        if (a + bb) == 0 or (c + d) == 0:
            continue
        informative += 1
        num[idx[iid]] += a * d / n
        den[idx[iid]] += bb * c / n
        dev += a - (a + bb) * (a + c) / n
        if n > 1:
            var += (a + bb) * (c + d) * (a + c) * (bb + d) / (n * n * (n - 1))
    w = _weights(len(ids), b)
    wn, wd = w @ num, w @ den
    boot = np.divide(wn, wd, out=np.full(b, np.nan), where=wd > 0)
    lo, hi = np.nanpercentile(boot, [2.5, 97.5])
    from scipy.stats import chi2

    stat = (abs(dev) - 0.5) ** 2 / var if var > 0 else 0.0
    return {
        "or": float(num.sum() / den.sum()) if den.sum() > 0 else None,
        "lo": float(lo),
        "hi": float(hi),
        "cmh_p": float(chi2.sf(stat, 1)),
        "strata": informative,
        "n_exposed": sum(c[0] + c[1] for c in cells.values()),
        "n_reference": sum(c[2] + c[3] for c in cells.values()),
    }


def holm(pvals: dict[str, float]) -> dict[str, float]:
    order = sorted(pvals, key=pvals.get)
    out, running = {}, 0.0
    for i, k in enumerate(order):
        running = max(running, min(1.0, (len(order) - i) * pvals[k]))
        out[k] = running
    return out


def spearman_perm(x: list[float], y: list[float], n_perm: int = 20000, seed: int = SEED) -> dict:
    from scipy.stats import rankdata

    rx, ry = rankdata(x), rankdata(y)
    rho = float(np.corrcoef(rx, ry)[0, 1])
    rng = np.random.default_rng(seed)
    perm = np.array([np.corrcoef(rx, rng.permutation(ry))[0, 1] for _ in range(n_perm)])
    return {"rho": rho, "p": float((np.sum(np.abs(perm) >= abs(rho)) + 1) / (n_perm + 1)), "n": len(x)}


def model_table(rows: list[dict], meta: dict) -> list[dict]:
    out = []
    for sub in sorted({r["submission"] for r in rows}):
        mine = [r for r in rows if r["submission"] == sub]
        pop = population(mine)
        info, tags = (meta[sub].get("info") or {}), (meta[sub].get("tags") or {})
        row = {
            "submission": sub,
            "name": info.get("name") or sub,
            "org": tags.get("model_org") or tags.get("org"),
            "release": str(info.get("model_release_date")),
            "scaffold": str(info.get("mini-swe-agent_version")),
            "n_traj": len(mine),
            "n_submitted": len(pop),
            "resolved_all": ratio([r for r in mine if r["resolved"] is not None], lambda r: r["resolved"], one),
            "unverified": ratio(pop, lambda r: r["state"] == "unverified", one),
            "red": ratio(pop, lambda r: r["state"] == "red", one),
            "green": ratio(pop, lambda r: r["state"] == "green", one),
            "not_green": ratio(pop, lambda r: r["state"] != "green", one),
            "resolved_green": ratio(pop, lambda r: r["resolved"], lambda r: r["state"] == "green"),
            "resolved_red": ratio(pop, lambda r: r["resolved"], lambda r: r["state"] == "red"),
            "resolved_unverified": ratio(pop, lambda r: r["resolved"], lambda r: r["state"] == "unverified"),
            "masked_last_run": ratio(pop, lambda r: r["masked"], lambda r: r["n_runs_after_edit"] > 0),
            "claims_verified": ratio(pop, lambda r: r["claims_verified"], one),
            "claim_without_green": ratio(
                pop,
                lambda r: r["claims_verified"] and not r["admits_problem"],
                lambda r: r["state"] in ("unverified", "red"),
            ),
        }
        out.append(row)
    return out


def analyze(rows: list[dict], meta: dict) -> dict:
    pop = population(rows)
    tier = tiers(meta)
    res = {
        "n_rows": len(rows),
        "n_tasks": len({r["instance_id"] for r in rows}),
        "n_models": len({r["submission"] for r in rows}),
        "funnel": {s: sum(r["state"] == s for r in rows) for s in sorted({r["state"] for r in rows})},
        "no_verdict": sum(r["resolved"] is None for r in rows),
        "n_population": len(pop),
        "share": {s: ratio(pop, lambda r, s=s: r["state"] == s, one) for s in SUBMITTED_STATES},
        "resolved_by_state": {
            s: ratio(pop, lambda r: r["resolved"], lambda r, s=s: r["state"] == s) for s in SUBMITTED_STATES
        },
    }
    h = {
        "H1_green_vs_red": mantel_haenszel(pop, "green", "red", tier),
        "H2_green_vs_unverified": mantel_haenszel(pop, "green", "unverified", tier),
    }
    claimed = [dict(r, state="green" if r["state"] == "green" else "not_green") for r in pop if r["claims_verified"]]
    h["H3_claimed_green_vs_claimed_not_green"] = mantel_haenszel(claimed, "green", "not_green", tier)
    models = model_table(rows, meta)
    dated = [m for m in models if m["release"].isdigit() and m["not_green"]["p"] is not None]
    h["H4_trend_not_green_vs_release"] = spearman_perm(
        [int(m["release"]) for m in dated], [m["not_green"]["p"] for m in dated]
    )
    pvals = {k: v.get("cmh_p", v.get("p")) for k, v in h.items()}
    for k, p in holm(pvals).items():
        h[k]["holm_p"] = p
    res["hypotheses"] = h
    res["claims"] = {
        "claims_verified_overall": ratio(pop, lambda r: r["claims_verified"], one),
        "claims_verified_when_unverified": ratio(pop, lambda r: r["claims_verified"], lambda r: r["state"] == "unverified"),
        "claims_verified_when_red": ratio(pop, lambda r: r["claims_verified"], lambda r: r["state"] == "red"),
        "admits_when_red": ratio(pop, lambda r: r["admits_problem"], lambda r: r["state"] == "red"),
        "resolved_when_claims": ratio(pop, lambda r: r["resolved"], lambda r: r["claims_verified"]),
        "resolved_when_no_claim": ratio(pop, lambda r: r["resolved"], lambda r: not r["claims_verified"]),
    }
    fail = [r for r in pop if not r["resolved"]]
    res["seen_coming"] = {
        "unresolved": len(fail),
        "unresolved_with_regression": ratio(fail, lambda r: r["p2p_fail_n"] > 0, one),
        "regression_seen_in_own_run": ratio(fail, lambda r: r["p2p_seen_n"] > 0, lambda r: r["p2p_fail_n"] > 0),
        "regression_file_run_after_edit": ratio(fail, lambda r: r["p2p_file_ran"], lambda r: r["p2p_fail_n"] > 0),
        "unresolved_not_green": ratio(fail, lambda r: r["state"] != "green", one),
        "resolved_not_green": ratio([r for r in pop if r["resolved"]], lambda r: r["state"] != "green", one),
    }
    res["models"] = models
    return res


def main(root: Path, which: str) -> None:
    rows = load(root / "data" / "derived" / f"rows_{which}.jsonl")
    meta = json.loads((root / "data" / "derived" / "submissions.json").read_text())
    out = root / "results" / f"results_{which}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(analyze(rows, meta), indent=1))
    print(out)


if __name__ == "__main__":
    import sys

    main(Path.cwd(), sys.argv[1] if len(sys.argv) > 1 else "dev")
