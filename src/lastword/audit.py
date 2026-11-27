"""Does the data say what its labels say? Per entry: files found, verdicts found, and whether
our resolved % reproduces the leaderboard's published number.   python -m lastword.audit
"""

from __future__ import annotations

import json
from pathlib import Path

from lastword import stats


def duplicates(root: Path) -> list[tuple[str, str, int]]:
    """Pairs of entries that share byte-identical trajectory files, from the manifest checksums."""
    by: dict[str, dict[str, str]] = {}
    for line in (root / "data/MANIFEST.tsv").read_text().splitlines():
        rel, _, digest = line.split("\t")
        if ".traj" in rel:
            by.setdefault(rel.split("/")[0], {})[rel.rsplit("/", 1)[-1]] = digest
    names = sorted(by)
    out = []
    for i, a in enumerate(names):
        for b in names[i + 1 :]:
            same = sum(1 for k, h in by[a].items() if by[b].get(k) == h)
            if same:
                out.append((a, b, same))
    return out


def main(root: Path) -> None:
    for a, b, same in duplicates(root):
        print(f"identical trajectory files: {a} <-> {b}: {same}")
    meta = json.loads((root / "data/derived/submissions.json").read_text())
    rows = []
    for which in ("dev", "test"):
        p = root / f"data/derived/rows_{which}.jsonl"
        rows += stats.load(p) if p.exists() else []
    out = []
    for sub, m in sorted(meta.items()):
        mine = [r for r in rows if r["submission"] == sub]
        verdict = [r for r in mine if r["resolved"] is not None]
        published = float((m.get("info") or {}).get("resolved") or 0)
        # the leaderboard divides by all 500 tasks; a task with no trajectory counts as unresolved
        ours = 100 * sum(r["resolved"] for r in verdict) / 500
        out.append({
            "submission": sub,
            "trajectories": len(mine),
            "with_verdict": len(verdict),
            "report_and_table_disagree": sum(
                r["resolved_report"] is not None and r["resolved_details"] is not None and r["resolved_report"] != r["resolved_details"]
                for r in mine
            ),
            "published_resolved_pct": published,
            "our_resolved_pct": round(ours, 2),
            "gap_pct_points": round(ours - published, 2),
        })
    (root / "results").mkdir(exist_ok=True)
    (root / "results/data_audit.json").write_text(json.dumps(out, indent=1))
    print(f"{'entry':56} traj verdict clash  published  ours   gap")
    for o in out:
        flag = "  <-- check" if abs(o["gap_pct_points"]) > 1 or o["trajectories"] < 480 else ""
        print(f"{o['submission'][:56]:56} {o['trajectories']:4} {o['with_verdict']:7} {o['report_and_table_disagree']:5} "
              f"{o['published_resolved_pct']:9.1f} {o['our_resolved_pct']:6.1f} {o['gap_pct_points']:+5.1f}{flag}")


if __name__ == "__main__":
    main(Path.cwd())
