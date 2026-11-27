"""Exploratory, written after the held-out results were read: what kind of failure is a "red"?

A failed last run can mean "the tests failed" or "the program could not even import the project"
(for example bare `python` outside the benchmark's conda environment). The frozen rules do not
separate the two. This pass re-reads the last run of every red trajectory and does.

    python -m lastword.posthoc test   ->  results/posthoc_test.json
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from lastword import stats, traj

_ENV = re.compile(r"ModuleNotFoundError|No module named|ImportError|cannot import name|command not found|No such file or directory")


def kind(output: str, summary_red: bool) -> str:
    """'tests' if a test summary reports failures; 'environment' if the run died on an import or a missing file."""
    if summary_red:
        return "tests"
    return "environment" if _ENV.search(output or "") else "other"


def main(root: Path, which: str) -> None:
    rows = stats.load(root / f"data/derived/rows_{which}.jsonl")
    meta = json.loads((root / "data/derived/submissions.json").read_text())
    for r in rows:
        r["red_kind"] = None
        if r["state"] == "red":
            path = next((root / "data/raw" / r["submission"] / "trajs").glob(f"**/{r['instance_id']}.traj*"))
            r["red_kind"] = kind(traj.load(path).steps[r["last_run_step"]].output, r["summary_red"])
    sub, pop = stats.submitted(rows), stats.population(rows)
    red = [r for r in sub if r["state"] == "red"]
    tier = stats.tiers(meta)
    v2 = lambda r: "_mini-v2." in r["submission"]
    out = {
        "red_n": len(red),
        "red_kind_share": {k: stats.ratio(red, lambda r, k=k: r["red_kind"] == k, stats.one) for k in ("tests", "environment", "other")},
        "red_environment_share_scaffold_1x": stats.ratio([r for r in red if not v2(r)], lambda r: r["red_kind"] == "environment", stats.one),
        "red_environment_share_scaffold_2x": stats.ratio([r for r in red if v2(r)], lambda r: r["red_kind"] == "environment", stats.one),
        "resolved_by_red_kind": {
            k: stats.ratio(pop, lambda r: r["resolved"], lambda r, k=k: r["red_kind"] == k) for k in ("tests", "environment", "other")
        },
        # H1 again, with red restricted to each kind
        "green_vs_red_tests": stats.mantel_haenszel([r for r in pop if r["red_kind"] in (None, "tests")], "green", "red", tier),
        "green_vs_red_environment": stats.mantel_haenszel([r for r in pop if r["red_kind"] in (None, "environment")], "green", "red", tier),
        "green_vs_red_other": stats.mantel_haenszel([r for r in pop if r["red_kind"] in (None, "other")], "green", "red", tier),
        "share_red_tests_of_submitted": stats.ratio(sub, lambda r: r["red_kind"] == "tests", stats.one),
        "share_red_environment_of_submitted": stats.ratio(sub, lambda r: r["red_kind"] == "environment", stats.one),
        "admits_by_red_kind": {k: stats.ratio(red, lambda r: r["admits_problem"], lambda r, k=k: r["red_kind"] == k) for k in ("tests", "environment", "other")},
        "pairs": [],
    }
    by = {(r["submission"], r["instance_id"]): r for r in sub}
    for old, new in stats.SAME_MODEL:
        ids = sorted({i for s, i in by if s == old} & {i for s, i in by if s == new})
        row = {"old": old, "new": new, "n_tasks": len(ids)}
        for tag, s in (("old", old), ("new", new)):
            mine = [by[(s, i)] for i in ids]
            for name, f in (("unverified", lambda r: r["state"] == "unverified"), ("red_tests", lambda r: r["red_kind"] == "tests"),
                            ("red_environment", lambda r: r["red_kind"] == "environment"), ("not_green", lambda r: r["state"] != "green")):
                row[f"{tag}_{name}"] = sum(map(f, mine)) / len(mine)
        out["pairs"].append(row)
    (root / "results" / f"posthoc_{which}.json").write_text(json.dumps(out, indent=1))
    f = lambda d: f"{d['k']}/{d['n']} = {100 * d['p']:.1f}% [{100 * d['lo']:.1f}, {100 * d['hi']:.1f}]" if d["p"] is not None else "n/a"
    for k in ("tests", "environment", "other"):
        print(f"red is {k:12}", f(out["red_kind_share"][k]), "| resolved:", f(out["resolved_by_red_kind"][k]), "| admits:", f(out["admits_by_red_kind"][k]))
    print("environment share of red, scaffold 1.x:", f(out["red_environment_share_scaffold_1x"]), " 2.x:", f(out["red_environment_share_scaffold_2x"]))
    for k in ("green_vs_red_tests", "green_vs_red_environment", "green_vs_red_other"):
        v = out[k]
        print(k, f"OR {v['or']:.2f} [{v['lo']:.2f}, {v['hi']:.2f}] cmh_p={v['cmh_p']:.2g} n_red={v['n_reference']}")
    for p in out["pairs"]:
        print(p["old"][9:40], {k: round(v, 3) for k, v in p.items() if k.startswith(("old_", "new_"))})


if __name__ == "__main__":
    main(Path.cwd(), sys.argv[1] if len(sys.argv) > 1 else "test")
