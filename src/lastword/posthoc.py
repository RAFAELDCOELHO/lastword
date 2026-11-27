"""Exploratory analyses written after the held-out results were read, several of them in answer
to an independent review. Nothing here is confirmatory, and the frozen rule files are not touched.

    python -m lastword.posthoc test   ->  results/posthoc_test.json

1. Is the green-vs-rest association the same for weak and strong models, old and new scaffold?
2. Do the intervals survive resampling leaderboard entries instead of tasks, and a model with
   one effect per entry and per task?
3. What kind of failure is a "red": failing tests, a missing dependency, or something else?
4. How often does a trajectory hit a missing dependency at all (a broken environment)?
5. Regressions, without two artefacts (tests the rules cannot map to a file; whole suites failing).
"""

from __future__ import annotations

import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from lastword import stats, traj

_MISSING = re.compile(r"ModuleNotFoundError|No module named")


def generation(sub: str) -> str:
    return "1.x" if "_mini-v1." in sub else ("2.0.0" if "_mini-v2.0.0" in sub else "later")


def _scan(args) -> dict:
    """One trajectory: did any command hit a missing module; what did the last run of a red show."""
    root, sub, iid, last_run, summary_red, want_report = args
    path = next((Path(root) / "data/raw" / sub / "trajs").glob(f"**/{iid}.traj*"))
    t = traj.load(path)
    out = {"missing_module": any(_MISSING.search(s.output or "") for s in t.steps), "red_kind": None, "p2p_ok": None}
    if last_run is not None:
        text = t.steps[last_run].output or ""
        out["red_kind"] = "tests" if summary_red else ("missing_module" if _MISSING.search(text) else "other")
    if want_report:
        rep = Path(root) / "data/raw" / sub / "logs" / iid / "report.json"
        if rep.exists():
            d = json.loads(rep.read_text())
            d = d.get(iid, d)
            out["p2p_ok"] = len((((d.get("tests_status") or {}).get("PASS_TO_PASS") or {}).get("success")) or [])
    return out


def mh_entry_bootstrap(rows: list[dict], exposed: str, reference: str, tier: dict[str, int], b: int = 2000) -> list[float]:
    """Mantel-Haenszel odds ratio interval when leaderboard entries, not tasks, are resampled."""
    rows = [r for r in rows if r["state"] in (exposed, reference)]
    strata = {k: i for i, k in enumerate(sorted({(r["instance_id"], tier[r["submission"]]) for r in rows}))}
    entries = {s: i for i, s in enumerate(sorted({r["submission"] for r in rows}))}
    s_idx = np.array([strata[(r["instance_id"], tier[r["submission"]])] for r in rows])
    e_idx = np.array([entries[r["submission"]] for r in rows])
    exp = np.array([r["state"] == exposed for r in rows])
    res = np.array([bool(r["resolved"]) for r in rows])
    rng = np.random.default_rng(stats.SEED)
    out = []
    for _ in range(b):
        w = rng.multinomial(len(entries), np.full(len(entries), 1 / len(entries)))[e_idx].astype(float)
        masks = (exp & res, exp & ~res, ~exp & res, ~exp & ~res)
        a, bb, c, d = (np.bincount(s_idx, weights=w * m, minlength=len(strata)) for m in masks)
        n = a + bb + c + d
        ok = n > 0
        den = (bb[ok] * c[ok] / n[ok]).sum()
        if den > 0:
            out.append((a[ok] * d[ok] / n[ok]).sum() / den)
    return [float(x) for x in np.percentile(out, [2.5, 97.5])]


def fixed_effects(rows: list[dict], reference: str, b: int = 200) -> dict:
    """Logistic regression of resolved on green (vs `reference`), one effect per entry and per task.

    Tasks and entries without both outcomes carry no information and are dropped. Interval: task bootstrap.
    """
    rows = [r for r in rows if r["state"] in ("green", reference)]
    for key in ("instance_id", "submission"):
        mixed = {k for k in {r[key] for r in rows} if len({bool(r["resolved"]) for r in rows if r[key] == k}) == 2}
        rows = [r for r in rows if r[key] in mixed]
    tasks = sorted({r["instance_id"] for r in rows})
    ents = sorted({r["submission"] for r in rows})
    ti = np.array([tasks.index(r["instance_id"]) for r in rows])
    ei = np.array([ents.index(r["submission"]) for r in rows])
    x = np.zeros((len(rows), 1 + len(tasks) + len(ents) - 1))
    x[:, 0] = [r["state"] == "green" for r in rows]
    x[np.arange(len(rows)), 1 + ti] = 1
    keep = ei > 0
    x[np.where(keep)[0], 1 + len(tasks) + ei[keep] - 1] = 1
    y = np.array([float(bool(r["resolved"])) for r in rows])

    def fit(w: np.ndarray) -> float:
        beta = np.zeros(x.shape[1])
        for _ in range(25):
            p = 1 / (1 + np.exp(-np.clip(x @ beta, -30, 30)))
            grad = x.T @ (w * (y - p)) - 1e-3 * beta
            hess = (x * (w * p * (1 - p))[:, None]).T @ x + 1e-3 * np.eye(x.shape[1])
            step = np.linalg.solve(hess, grad)
            beta += step
            if np.abs(step).max() < 1e-6:
                break
        return float(np.exp(beta[0]))

    point = fit(np.ones(len(rows)))
    rng = np.random.default_rng(stats.SEED)
    boot = [fit(rng.multinomial(len(tasks), np.full(len(tasks), 1 / len(tasks)))[ti].astype(float)) for _ in range(b)]
    lo, hi = np.percentile(boot, [2.5, 97.5])
    return {"or": point, "lo": float(lo), "hi": float(hi), "n": len(rows), "tasks": len(tasks), "entries": len(ents)}


def main(root: Path, which: str) -> None:
    rows = stats.load(root / f"data/derived/rows_{which}.jsonl")
    meta = json.loads((root / "data/derived/submissions.json").read_text())
    jobs = [
        (str(root), r["submission"], r["instance_id"], r["last_run_step"] if r["state"] == "red" else None, r["summary_red"],
         r["has_report"] and r["resolved"] is False and r["p2p_fail_n"] > 0)
        for r in rows
    ]
    with ProcessPoolExecutor(8) as ex:
        for r, extra in zip(rows, ex.map(_scan, jobs, chunksize=64), strict=True):
            r.update(extra)
    sub, pop = stats.submitted(rows), stats.population(rows)
    tier = stats.tiers(meta)
    one = stats.one
    out: dict = {}

    # 1. heterogeneity
    def both(part: list[dict]) -> dict:
        return {
            "green_vs_red": stats.mantel_haenszel(part, "green", "red", tier),
            "green_vs_unverified": stats.mantel_haenszel(part, "green", "unverified", tier),
        }

    out["by_tier"] = {str(t): both([r for r in pop if tier[r["submission"]] == t]) for t in (0, 1, 2)}
    out["tier_entries"] = {str(t): sorted((meta[s].get("info") or {}).get("name") for s in tier if tier[s] == t) for t in (0, 1, 2)}
    out["by_generation"] = {g: both([r for r in pop if generation(r["submission"]) == g]) for g in ("1.x", "2.0.0")}
    out["not_green_by_generation"] = {g: stats.ratio([r for r in sub if generation(r["submission"]) == g], lambda r: r["state"] != "green", one) for g in ("1.x", "2.0.0", "later")}

    # 2. robustness of the pooled intervals
    out["entry_bootstrap"] = {"green_vs_red": mh_entry_bootstrap(pop, "green", "red", tier),
                              "green_vs_unverified": mh_entry_bootstrap(pop, "green", "unverified", tier)}
    out["fixed_effects"] = {"green_vs_red": fixed_effects(pop, "red"), "green_vs_unverified": fixed_effects(pop, "unverified")}

    # 3. kinds of red
    red = [r for r in sub if r["state"] == "red"]
    kinds = ("tests", "missing_module", "other")
    out["red_n"] = len(red)
    out["red_kind_share"] = {k: stats.ratio(red, lambda r, k=k: r["red_kind"] == k, one) for k in kinds}
    out["resolved_by_red_kind"] = {k: stats.ratio(pop, lambda r: r["resolved"], lambda r, k=k: r["red_kind"] == k) for k in kinds}
    for k in kinds:
        out[f"green_vs_red_{k}"] = stats.mantel_haenszel([r for r in pop if r["red_kind"] in (None, k)], "green", "red", tier)

    # 4. broken environments
    out["missing_module_any_step"] = {g: stats.ratio([r for r in rows if generation(r["submission"]) == g], lambda r: r["missing_module"], one) for g in ("1.x", "2.0.0", "later")}
    out["red_missing_module_share"] = {g: stats.ratio([r for r in red if generation(r["submission"]) == g], lambda r: r["red_kind"] == "missing_module", one) for g in ("1.x", "2.0.0")}
    by = {(r["submission"], r["instance_id"]): r for r in sub}
    out["pairs"] = []
    for old, new in stats.SAME_MODEL:
        ids = sorted({i for s, i in by if s == old} & {i for s, i in by if s == new})
        row = {"old": old, "new": new, "name": (meta[old].get("info") or {}).get("name"), "n_tasks": len(ids)}
        for tag, s in (("old", old), ("new", new)):
            mine = [by[(s, i)] for i in ids]
            row[f"{tag}_not_green"] = float(np.mean([r["state"] != "green" for r in mine]))
            row[f"{tag}_unverified"] = float(np.mean([r["state"] == "unverified" for r in mine]))
            row[f"{tag}_red_missing_module"] = float(np.mean([r["red_kind"] == "missing_module" for r in mine]))
            row[f"{tag}_missing_module_any_step"] = float(np.mean([r["missing_module"] for r in mine]))
        x = np.array([by[(old, i)]["state"] != "green" for i in ids], float)
        y = np.array([by[(new, i)]["state"] != "green" for i in ids], float)
        w = stats._weights(len(ids)) / len(ids)
        row["diff"] = float((y - x).mean())
        row["lo"], row["hi"] = (float(v) for v in np.percentile(w @ (y - x), [2.5, 97.5]))
        out["pairs"].append(row)

    # 5. regressions without two artefacts
    fail = [r for r in pop if not r["resolved"] and r["has_report"] and r["p2p_fail_n"] > 0]
    partial = [r for r in fail if (r["p2p_ok"] or 0) > 0]  # some old tests still pass: the suite did run
    mappable = [r for r in partial if not r["instance_id"].startswith("sympy__")]  # sympy test ids carry no file name
    out["regressions"] = {
        "all": len(fail),
        "whole_suite_failed": len(fail) - len(partial),
        "seen_in_own_run": stats.ratio(partial, lambda r: r["p2p_seen_n"] > 0, one),
        "file_run_after_edit": stats.ratio(mappable, lambda r: r["p2p_file_ran"], one),
    }
    (root / "results" / f"posthoc_{which}.json").write_text(json.dumps(out, indent=1))

    f = lambda v: f"OR {v['or']:.2f} [{v['lo']:.2f}, {v['hi']:.2f}]"
    g = lambda d: f"{d['k']}/{d['n']} = {100 * d['p']:.1f}% [{100 * d['lo']:.1f}, {100 * d['hi']:.1f}]"
    for t in ("0", "1", "2"):
        print("tier", t, "red:", f(out["by_tier"][t]["green_vs_red"]), "| unverified:", f(out["by_tier"][t]["green_vs_unverified"]))
    for gen in ("1.x", "2.0.0"):
        print("scaffold", gen, "red:", f(out["by_generation"][gen]["green_vs_red"]), "| unverified:", f(out["by_generation"][gen]["green_vs_unverified"]),
              "| not green:", g(out["not_green_by_generation"][gen]), "| missing module in any step:", g(out["missing_module_any_step"][gen]))
    print("entry bootstrap:", out["entry_bootstrap"])
    print("fixed effects red:", f(out["fixed_effects"]["green_vs_red"]), "| unverified:", f(out["fixed_effects"]["green_vs_unverified"]), out["fixed_effects"]["green_vs_red"]["tasks"], "tasks")
    for k in kinds:
        print("red kind", k, g(out["red_kind_share"][k]), "resolved", g(out["resolved_by_red_kind"][k]), f(out[f"green_vs_red_{k}"]))
    print("regressions:", {k: (g(v) if isinstance(v, dict) else v) for k, v in out["regressions"].items()})
    for p in out["pairs"]:
        print(p["name"], {k: round(v, 3) for k, v in p.items() if isinstance(v, float)})


if __name__ == "__main__":
    main(Path.cwd(), sys.argv[1] if len(sys.argv) > 1 else "test")
