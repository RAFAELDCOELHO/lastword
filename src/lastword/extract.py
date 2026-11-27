"""Turn the downloaded submissions into one table: data/derived/rows.jsonl.

Each row is one (model, task): the transcript state from rules.py joined with the
ground truth. The held-out tasks are only read once the rules are frozen (see freeze()).
"""

from __future__ import annotations

import hashlib
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import yaml

from lastword import rules, traj
from lastword.fetch import submissions

HERE = Path(__file__).parent
RULE_FILES = ("rules.py", "traj.py")
# entries that are downloaded but not analysed, and why (checked by `python -m lastword.audit`)
EXCLUDED = {
    "20260219_mini-v2.0.0_gpt-5-2-codex": "all 500 trajectory files are byte-identical to 20260217_mini-v2.0.0_gpt-5-2-high",
    "20250726_mini-v1.0.0_gemini-2.0-flash": "no trajectory files are published for this entry",
}


def entries(data: Path) -> list[Path]:
    return [e for e in submissions(data / "experiments") if e.name not in EXCLUDED]


def rules_hash() -> str:
    h = hashlib.sha256()
    for name in RULE_FILES:
        h.update((HERE / name).read_bytes())
    return h.hexdigest()


def freeze(root: Path) -> str:
    lock = root / "FROZEN.lock"
    lock.write_text(rules_hash() + "\n")
    return lock.read_text().strip()


def trusted_table(entry: Path) -> dict:
    """The entry's per-task verdict table, but only if it reproduces the entry's published score.

    One entry ships a table with every task marked unresolved; for it the reports are used.
    """
    pid = entry / "per_instance_details.json"
    if not pid.exists():
        return {}
    table = json.loads(pid.read_text())
    published = float(((yaml.safe_load((entry / "metadata.yaml").read_text()) or {}).get("info") or {}).get("resolved") or 0)
    ours = 100 * sum(bool(v.get("resolved")) for v in table.values()) / 500
    return table if abs(ours - published) <= 1.0 else {}


def _report(path: Path, iid: str) -> dict | None:
    if not path.exists():
        return None
    d = json.loads(path.read_text())
    return d.get(iid, d) if isinstance(d, dict) else None


def _failed(report: dict | None, key: str) -> list[str]:
    return list((((report or {}).get("tests_status") or {}).get(key) or {}).get("failure") or [])


def _one(args) -> dict | None:
    sub, path, details = args
    path = Path(path)
    iid = path.name.split(".traj")[0]
    t = traj.load(path)
    report = _report(Path(sub) / "logs" / iid / "report.json", iid)
    row = rules.analyze(t, _failed(report, "PASS_TO_PASS"), _failed(report, "FAIL_TO_PASS")).as_dict()
    r_report = None if report is None else bool(report.get("resolved"))
    r_details = None if details is None else bool(details.get("resolved"))
    row.update(
        submission=Path(sub).name,
        fmt=t.fmt,
        exit_status=t.exit_status,
        has_report=report is not None,
        resolved_report=r_report,
        resolved_details=r_details,
        # ground truth: the entry's per-task table when trusted (see trusted_table), else the report
        resolved=r_details if r_details is not None else r_report,
    )
    return row


def main(root: Path, which: str) -> None:
    data = root / "data"
    if which != "dev":
        lock = root / "FROZEN.lock"
        if not lock.exists() or lock.read_text().strip() != rules_hash():
            sys.exit("held-out tasks are locked: rules are not frozen, or changed after the freeze")
    out = data / "derived" / f"rows_{which}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    jobs = []
    for entry in entries(data):
        sub = data / "raw" / entry.name
        details = trusted_table(entry)
        for path in sorted(sub.glob("trajs/**/*.traj*")):
            iid = path.name.split(".traj")[0]
            if which == "all" or rules.split(iid) == which:
                jobs.append((str(sub), str(path), details.get(iid)))
    with ProcessPoolExecutor(8) as ex, out.open("w") as f:
        n = 0
        for row in ex.map(_one, jobs, chunksize=64):
            f.write(json.dumps(row) + "\n")
            n += 1
    meta = {e.name: (yaml.safe_load((e / "metadata.yaml").read_text()) or {}) for e in entries(data)}
    (data / "derived" / "submissions.json").write_text(json.dumps(meta, default=str, indent=1))
    print(f"{n} rows -> {out} (rules {rules_hash()[:12]})")


if __name__ == "__main__":
    main(Path.cwd(), sys.argv[1] if len(sys.argv) > 1 else "dev")
