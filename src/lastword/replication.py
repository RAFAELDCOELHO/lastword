"""The pre-registered replication on SWE-bench Multilingual (docs/PREREG2.md), rules v2.

    python -m lastword.replication   ->  results/replication.json
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from lastword import stats
from lastword.posthoc import mh_entry_bootstrap

# Multilingual entry -> its scaffold 2.x entry on Verified (fixed in docs/PREREG2.md)
PAIRS = {
    "20260213_mini-v2.0.0a0_claude-4-5-haiku": "20260217_mini-v2.0.0_claude-4-5-haiku-high",
    "20260213_mini-v2.0.0a0_claude-4-5-opus": "20260217_mini-v2.0.0_claude-4-5-opus-high",
    "20260213_mini-v2.0.0a0_claude-4-5-sonnet": "20260217_mini-v2.0.0_claude-4-5-sonnet-high",
    "20260213_mini-v2.0.0a0_claude-4-6-opus": "20260217_mini-v2.0.0_claude-4-6-opus",
    "20260213_mini-v2.0.0a0_deepseek-3-2": "20260217_mini-v2.0.0_deepseek-3-2-high",
    "20260213_mini-v2.0.0a0_gemini-3-flash": "20260217_mini-v2.0.0_gemini-3-flash-high",
    "20260213_mini-v2.0.0a0_gemini-3-pro": "20260226_mini-v2.0.0_gemini-3-pro-high",
    "20260213_mini-v2.0.0a0_glm-5": "20260217_mini-v2.0.0_glm-5-high",
    "20260213_mini-v2.0.0a0_gpt-5-2-high": "20260217_mini-v2.0.0_gpt-5-2-high",
    "20260213_mini-v2.0.0a0_gpt-5-mini": "20260217_mini-v2.0.0_gpt-5-mini",
    "20260213_mini-v2.0.0a0_kimi-k2-5": "20260217_mini-v2.0.0_kimi-k2-5-high",
    "20260216_mini-v2.0.0a0_minimax-2-5": "20260217_mini-v2.0.0_minimax-2-5-high",
    "20260902_mini-v2.4.6_gemini-3-5-flash": "20260901_mini-v2.4.2_gemini-3-5-flash",
}


# Two files of one entry (Gemini 3.5 Flash) are named `<task>.js-<n>.js-<n>`, and the file name is
# taken as the task id. They are not tasks of the benchmark (one of them is a development-split task
# under its real id), have no verdict, and were counted as two extra tasks and two green patches.
# Dropped after the freeze, in answer to an independent audit; see docs/DEVIATIONS.md.
MALFORMED_IDS = {"mrdoob__three.js-25687.js-25687", "mrdoob__three.js-26589.js-26589"}


def load_mtest(root: Path) -> list[dict]:
    return [r for r in stats.load(root / "data/derived/rows_mtest.jsonl") if r["instance_id"] not in MALFORMED_IDS]


def one_sided_spearman(x: list[float], y: list[float], n_perm: int = 20000) -> dict:
    from scipy.stats import rankdata

    rx, ry = rankdata(x), rankdata(y)
    rho = float(np.corrcoef(rx, ry)[0, 1])
    rng = np.random.default_rng(stats.SEED)
    perm = np.array([np.corrcoef(rx, rng.permutation(ry))[0, 1] for _ in range(n_perm)])
    return {"rho": rho, "p": float((np.sum(perm >= rho) + 1) / (n_perm + 1)), "n": len(x)}


def mh(rows: list[dict], exposed: str, reference: str, flat: dict) -> dict:
    v = stats.mantel_haenszel(rows, exposed, reference, flat)
    v["entry_bootstrap"] = mh_entry_bootstrap(rows, exposed, reference, flat)
    v["p_one_sided"] = v["cmh_p"] / 2 if (v["or"] or 0) > 1 else 1 - v["cmh_p"] / 2
    return v


def main(root: Path) -> None:
    rows = load_mtest(root)
    meta = json.loads((root / "data/derived/submissions_multilingual.json").read_text())
    verified = {m["submission"]: m for m in json.loads((root / "results/results_test.json").read_text())["models"]}
    sub, pop = stats.submitted(rows), stats.population(rows)
    flat = dict.fromkeys({r["submission"] for r in rows}, 0)  # strata = task only
    one = stats.one
    entries = []
    for s in sorted(flat):
        mine = [r for r in sub if r["submission"] == s]
        entries.append({
            "submission": s, "name": (meta[s].get("info") or {}).get("name"), "n_submitted": len(mine),
            "not_green": stats.ratio(mine, lambda r: r["state"] != "green", one),
            "unverified": stats.ratio(mine, lambda r: r["state"] == "unverified", one),
            "red": stats.ratio(mine, lambda r: r["state"] == "red", one),
            "resolved": stats.ratio([r for r in rows if r["submission"] == s and r["resolved"] is not None], lambda r: r["resolved"], one),
            "verified_not_green": verified[PAIRS[s]]["not_green"]["p"] if s in PAIRS else None,
        })
    paired = [e for e in entries if e["verified_not_green"] is not None]
    binary = [dict(r, state="green" if r["state"] == "green" else "not_green") for r in pop]
    red = [r for r in sub if r["state"] == "red"]
    kinds = ("tests", "missing_dependency", "other")
    out = {
        "n_rows": len(rows), "n_tasks": len({r["instance_id"] for r in rows}), "n_entries": len(flat),
        "n_submitted": len(sub), "n_population": len(pop),
        "funnel": {s: sum(r["state"] == s for r in rows) for s in sorted({r["state"] for r in rows})},
        "share": {s: stats.ratio(sub, lambda r, s=s: r["state"] == s, one) for s in ("unverified", "red", "green")},
        "share_not_green": stats.ratio(sub, lambda r: r["state"] != "green", one),
        "resolved_by_state": {s: stats.ratio(pop, lambda r: r["resolved"], lambda r, s=s: r["state"] == s) for s in ("unverified", "red", "green")},
        "missing_any_step": stats.ratio(rows, lambda r: r["missing_any_step"], one),
        "R1": one_sided_spearman([e["verified_not_green"] for e in paired], [e["not_green"]["p"] for e in paired]),
        "R2_green_vs_not_green": mh(binary, "green", "not_green", flat),
        "green_vs_unverified": mh(pop, "green", "unverified", flat),
        "green_vs_red": mh(pop, "green", "red", flat),
        "red_kind_share": {k: stats.ratio(red, lambda r, k=k: r["red_kind"] == k, one) for k in kinds},
        "resolved_by_red_kind": {k: stats.ratio(pop, lambda r: r["resolved"], lambda r, k=k: r["state"] == "red" and r["red_kind"] == k) for k in kinds},
        "R3_green_vs_red_other": mh([r for r in pop if r["state"] != "red" or r["red_kind"] == "other"], "green", "red", flat),
        "green_vs_red_tests": mh([r for r in pop if r["state"] != "red" or r["red_kind"] == "tests"], "green", "red", flat),
        "entries": entries,
    }
    holm = stats.holm({"R1": out["R1"]["p"], "R3": out["R3_green_vs_red_other"]["p_one_sided"]})
    out["R1"]["holm_p"], out["R3_green_vs_red_other"]["holm_p"] = holm["R1"], holm["R3"]
    (root / "results/replication.json").write_text(json.dumps(out, indent=1))
    f = lambda d: f"{d['k']}/{d['n']} = {100 * d['p']:.1f}% [{100 * d['lo']:.1f}, {100 * d['hi']:.1f}]" if d["p"] is not None else "n/a"
    g = lambda v: f"OR {v['or']:.2f} [{v['lo']:.2f}, {v['hi']:.2f}] entries [{v['entry_bootstrap'][0]:.2f}, {v['entry_bootstrap'][1]:.2f}] n_ref={v['n_reference']}"
    print({k: out[k] for k in ("n_rows", "n_tasks", "n_entries", "n_submitted", "n_population", "funnel")})
    print("not green", f(out["share_not_green"]), "| unverified", f(out["share"]["unverified"]), "| red", f(out["share"]["red"]))
    for s in ("green", "red", "unverified"):
        print("resolved |", s, f(out["resolved_by_state"][s]))
    print("R1", out["R1"])
    print("R2 green vs not-green", g(out["R2_green_vs_not_green"]))
    print("   green vs unverified", g(out["green_vs_unverified"]), "| green vs red", g(out["green_vs_red"]))
    for k in kinds:
        print("red kind", k, f(out["red_kind_share"][k]), "resolved", f(out["resolved_by_red_kind"][k]))
    print("R3 green vs red-other", g(out["R3_green_vs_red_other"]), "one-sided p", round(out["R3_green_vs_red_other"]["p_one_sided"], 4), "holm", round(out["R3_green_vs_red_other"]["holm_p"], 4))
    print("   green vs red-tests", g(out["green_vs_red_tests"]))
    for e in sorted(entries, key=lambda e: e["not_green"]["p"]):
        v = e["verified_not_green"]
        print(f"{(e['name'] or e['submission'])[:28]:28} n={e['n_submitted']:3} not_green={100 * e['not_green']['p']:5.1f}%  on Verified: {'-' if v is None else f'{100 * v:.1f}%'}")


if __name__ == "__main__":
    main(Path.cwd())
