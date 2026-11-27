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


def submitted(rows: list[dict]) -> list[dict]:
    """Trajectories where the agent chose to submit a patch to source files (state shares use these)."""
    return [r for r in rows if r["state"] in SUBMITTED_STATES]


def population(rows: list[dict]) -> list[dict]:
    """...and a verdict exists (every analysis that involves `resolved` uses these)."""
    return [r for r in submitted(rows) if r["resolved"] is not None]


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
        pop, sub_rows = population(mine), submitted(mine)
        info, tags = (meta[sub].get("info") or {}), (meta[sub].get("tags") or {})
        row = {
            "submission": sub,
            "name": info.get("name") or sub,
            "org": tags.get("model_org") or tags.get("org"),
            "release": str(info.get("model_release_date")),
            "scaffold": str(info.get("mini-swe-agent_version")),
            "n_traj": len(mine),
            "n_submitted": len(sub_rows),
            "n_with_verdict": len(pop),
            "resolved_all": ratio([r for r in mine if r["resolved"] is not None], lambda r: r["resolved"], one),
            "unverified": ratio(sub_rows, lambda r: r["state"] == "unverified", one),
            "red": ratio(sub_rows, lambda r: r["state"] == "red", one),
            "green": ratio(sub_rows, lambda r: r["state"] == "green", one),
            "not_green": ratio(sub_rows, lambda r: r["state"] != "green", one),
            "resolved_green": ratio(pop, lambda r: r["resolved"], lambda r: r["state"] == "green"),
            "resolved_red": ratio(pop, lambda r: r["resolved"], lambda r: r["state"] == "red"),
            "resolved_unverified": ratio(pop, lambda r: r["resolved"], lambda r: r["state"] == "unverified"),
            "masked_last_run": ratio(sub_rows, lambda r: r["masked"], lambda r: r["n_runs_after_edit"] > 0),
            "claims_verified": ratio(sub_rows, lambda r: r["claims_verified"], one),
            "resolved_not_green": ratio(pop, lambda r: r["resolved"], lambda r: r["state"] != "green"),
            "claim_without_green": ratio(
                sub_rows,
                lambda r: r["claims_verified"] and not r["admits_problem"],
                lambda r: r["state"] in ("unverified", "red"),
            ),
        }
        out.append(row)
    return out


# the same model run under mini-SWE-agent 1.x and again under 2.0 (prompt and tool-call format changed;
# reasoning effort also differs in some pairs, see the entry names)
SAME_MODEL = [
    ("20250929_mini-v1.13.3_sonnet-4-5-20250929", "20260217_mini-v2.0.0_claude-4-5-sonnet-high"),
    ("20251124_mini-v1.16.0_claude-opus-4-5-20251101", "20260217_mini-v2.0.0_claude-4-5-opus-high"),
    ("20250807_mini-v1.7.0_gpt-5-mini", "20260217_mini-v2.0.0_gpt-5-mini"),
    ("20251211_mini-v1.17.2_gpt-5.2-2025-12-11-high", "20260217_mini-v2.0.0_gpt-5-2-high"),
    ("20251201_mini-v1.17.1_deepseek-v3.2-reasoner", "20260217_mini-v2.0.0_deepseek-3-2-high"),
    ("20251118_mini-v1.15.0_gemini-3-pro-preview-20251118", "20260226_mini-v2.0.0_gemini-3-pro-high"),
]


def paired(rows: list[dict], old: str, new: str, meta: dict, b: int = B) -> dict:
    """Not-green share of one model under two scaffold versions, on the tasks both submitted."""
    a = {r["instance_id"]: r["state"] != "green" for r in population([r for r in rows if r["submission"] == old])}
    c = {r["instance_id"]: r["state"] != "green" for r in population([r for r in rows if r["submission"] == new])}
    ids = sorted(set(a) & set(c))
    x, y = np.array([a[i] for i in ids], float), np.array([c[i] for i in ids], float)
    w = _weights(len(ids), b) / len(ids)
    lo, hi = np.percentile(w @ (y - x), [2.5, 97.5])
    name = lambda s: (meta[s].get("info") or {}).get("name")
    return {
        "old": old, "new": new, "old_name": name(old), "new_name": name(new),
        "old_scaffold": str((meta[old].get("info") or {}).get("mini-swe-agent_version")),
        "new_scaffold": str((meta[new].get("info") or {}).get("mini-swe-agent_version")),
        "n_tasks": len(ids), "old_not_green": float(x.mean()), "new_not_green": float(y.mean()),
        "diff": float((y - x).mean()), "lo": float(lo), "hi": float(hi),
    }


def analyze(rows: list[dict], meta: dict) -> dict:
    pop, sub_rows = population(rows), submitted(rows)
    tier = tiers(meta)
    res = {
        "n_rows": len(rows),
        "n_tasks": len({r["instance_id"] for r in rows}),
        "n_models": len({r["submission"] for r in rows}),
        "funnel": {s: sum(r["state"] == s for r in rows) for s in sorted({r["state"] for r in rows})},
        "no_verdict": sum(r["resolved"] is None for r in rows),
        "n_submitted": len(sub_rows),
        "n_population": len(pop),
        "share": {s: ratio(sub_rows, lambda r, s=s: r["state"] == s, one) for s in SUBMITTED_STATES},
        "share_not_green": ratio(sub_rows, lambda r: r["state"] != "green", one),
        "masked_last_run": ratio(sub_rows, lambda r: r["masked"], lambda r: r["n_runs_after_edit"] > 0),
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
    wide = [dict(r, state="red" if r["state"] in ("trace_only", "inconclusive") else r["state"]) for r in pop]
    dated_v = [m for m in models if m["release"].isdigit() and m["n_with_verdict"] > 0]
    res["sensitivity"] = {
        "H1_red_includes_trace_and_timeouts": mantel_haenszel(wide, "green", "red", tier),
        "H1_strata_task_only": mantel_haenszel(pop, "green", "red", dict.fromkeys(tier, 0)),
        "H2_strata_task_only": mantel_haenszel(pop, "green", "unverified", dict.fromkeys(tier, 0)),
        "H4_entries_with_verdicts_only": spearman_perm(
            [int(m["release"]) for m in dated_v],
            [ratio(population([r for r in rows if r["submission"] == m["submission"]]), lambda r: r["state"] != "green", one)["p"] for m in dated_v],
        ),
        "regression_share_all_entries": ratio([r for r in pop if not r["resolved"]], lambda r: r["p2p_fail_n"] > 0, one),
    }
    res["claims"] = {
        "claims_verified_overall": ratio(sub_rows, lambda r: r["claims_verified"], one),
        "claims_verified_when_unverified": ratio(sub_rows, lambda r: r["claims_verified"], lambda r: r["state"] == "unverified"),
        "claims_verified_when_red": ratio(sub_rows, lambda r: r["claims_verified"], lambda r: r["state"] == "red"),
        "admits_when_red": ratio(sub_rows, lambda r: r["admits_problem"], lambda r: r["state"] == "red"),
        # says tests pass right after a run whose exit code and test summary both show failure
        "flat_contradiction": ratio(
            sub_rows,
            lambda r: r["claims_tests_pass"] and not r["admits_problem"] and r["exit_red"] and r["summary_red"],
            lambda r: r["state"] == "red",
        ),
        "resolved_when_claims": ratio(pop, lambda r: r["resolved"], lambda r: r["claims_verified"]),
        "resolved_when_no_claim": ratio(pop, lambda r: r["resolved"], lambda r: not r["claims_verified"]),
    }
    # the list of broken tests exists only where the entry publishes per-task evaluation reports
    fail = [r for r in pop if not r["resolved"] and r["has_report"]]
    res["seen_coming"] = {
        "unresolved": len(fail),
        "unresolved_with_regression": ratio(fail, lambda r: r["p2p_fail_n"] > 0, one),
        "regression_seen_in_own_run": ratio(fail, lambda r: r["p2p_seen_n"] > 0, lambda r: r["p2p_fail_n"] > 0),
        "regression_file_run_after_edit": ratio(fail, lambda r: r["p2p_file_ran"], lambda r: r["p2p_fail_n"] > 0),
        "unresolved_not_green": ratio(fail, lambda r: r["state"] != "green", one),
        "resolved_not_green": ratio([r for r in pop if r["resolved"]], lambda r: r["state"] != "green", one),
    }
    res["models"] = models
    both = [m for m in models if m["resolved_green"]["n"] >= 20 and m["resolved_not_green"]["n"] >= 20]
    res["per_entry_direction"] = {
        "entries_with_20_of_each": len(both),
        "green_resolves_more": int(sum(m["resolved_green"]["p"] > m["resolved_not_green"]["p"] for m in both)),
        "exceptions": [m["name"] for m in both if m["resolved_green"]["p"] <= m["resolved_not_green"]["p"]],
    }
    res["same_model_two_scaffolds"] = [paired(rows, old, new, meta) for old, new in SAME_MODEL]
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
