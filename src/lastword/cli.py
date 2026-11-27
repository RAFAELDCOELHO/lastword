"""lastword check <file> | audit <dir> | hook | show <file>"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

from lastword import claude_code, rules, traj


def _check(path: Path) -> dict:
    if path.suffix == ".jsonl":
        return claude_code.check(path)
    return rules.analyze(traj.load(path)).as_dict()


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    cmd = argv[0] if argv else "help"
    if cmd == "check":
        row = _check(Path(argv[1]))
        print(json.dumps({k: row[k] for k in ("state", "n_runs_after_edit", "masked", "claims_verified", "admits_problem")}))
        return 0
    if cmd == "audit":  # every Claude Code transcript under a directory
        counts: Counter = Counter()
        for p in sorted(Path(argv[1]).expanduser().rglob("*.jsonl")):
            try:
                row = claude_code.check(p)
            except (OSError, ValueError, KeyError):
                continue
            if row["sources"]:
                counts[row["state"]] += 1
                counts["claimed verified without a passing run"] += (
                    row["claims_verified"] and not row["admits_problem"] and row["state"] in ("unverified", "red")
                )
        total = sum(counts[s] for s in rules.STATES)
        print(f"sessions that edited source files: {total}")
        for k, v in counts.most_common():
            print(f"  {k:42} {v:5}  {100 * v / max(total, 1):5.1f}%")
        return 0
    if cmd == "hook":
        try:
            out = claude_code.hook_decision(json.load(sys.stdin))
        except Exception as e:  # a broken hook must never wedge the agent  # noqa: BLE001
            print(f"lastword hook: {e}", file=sys.stderr)
            return 0
        if out:
            print(json.dumps(out))
        return 0
    if cmd == "show":
        from lastword.show import digest

        print(digest(argv[1]))
        return 0
    print(__doc__)
    return 0 if cmd == "help" else 2


if __name__ == "__main__":
    raise SystemExit(main())
