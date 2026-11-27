"""Score the reduced blind human pass (docs/AMENDMENT_HUMAN.md): state only, items 001-030.

    python audit/score_state_only.py [answers.csv] [--out result.json]

Run from the repository root, once, when all thirty items are answered. Written and saved before
any human label existed. It refuses to run on an incomplete sheet.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np

ROOT = next((p for p in Path(__file__).resolve().parents if (p / "src" / "lastword").exists()), Path.cwd())  # repository root, wherever this file sits
sys.path.insert(0, str(ROOT / "src"))
from lastword import stats, validate  # noqa: E402

N, THRESHOLD, DRAWS, SEED = 30, 0.7, 5000, 20261127
STATES = ("unverified", "red", "green")


def _bool(cell: str) -> bool | None:
    v = cell.strip().lower()
    return True if v == "true" else False if v == "false" else None


def read_answers(path: Path) -> tuple[dict, list[str]]:
    """id -> {last_edit_step, ran_code_after_last_edit, last_run_failed}; and the ids still incomplete."""
    got, missing = {}, []
    lines = {ln.split(",")[0].strip().zfill(3): ln.split(",") for ln in path.read_text().splitlines()[1:] if ln.strip()}
    for i in range(1, N + 1):
        k = f"{i:03}"
        c = lines.get(k, [k]) + [""] * 6
        ran, failed = _bool(c[2]), _bool(c[3])
        if ran is None or (ran and failed is None):
            missing.append(k)
            continue
        step = c[1].strip()
        got[k] = {"last_edit_step": int(step) if step.lstrip("-").isdigit() else None,
                  "ran_code_after_last_edit": ran, "last_run_failed": bool(failed) if ran else False}
    return got, missing


def score(root: Path, answers: Path) -> dict:
    human = root / "validation" / "human"
    got, missing = read_answers(answers)
    if missing:
        raise SystemExit(f"incomplete: {len(missing)} of {N} items lack an answer to question 2 or 3: {' '.join(missing)}")
    key = {f"{k['id']:03}": (k["submission"], k["instance_id"]) for k in json.loads((human / "KEY_do_not_open.json").read_text())}
    v1 = {(r["submission"], r["instance_id"]): r for r in stats.load(root / "data/derived/rows_test.jsonl")}
    v2 = {(r["submission"], r["instance_id"]): r for r in stats.load(root / "data/derived/rows_test_v2.jsonl")}
    stratum = {(r["submission"], r["instance_id"]): r["stratum"] for r in stats.load(root / "validation/test_sample.jsonl")}
    readers = {}
    for name, f in (("sonnet", "test_reader.jsonl"), ("codex", "test_reader_codex.jsonl")):
        p = root / "validation" / f
        if p.exists():
            readers[name] = {(r["submission"], r["instance_id"]): r["answer"] for r in stats.load(p) if r["answer"]}
    pop = stats.population(list(v1.values()))
    share = {s: sum(r["state"] == s for r in pop) for s in STATES}

    ids = [f"{i:03}" for i in range(1, N + 1)]
    ks = [key[i] for i in ids]
    h = [validate.reader_state(got[i]) for i in ids]
    r1 = [v1[k]["state"] if v1[k]["state"] in STATES else "other" for k in ks]
    n_in = {s: sum(stratum[k] == s for k in ks) for s in STATES}
    weighted_ok = all(n_in[s] > 0 for s in STATES)
    w = [share[stratum[k]] / n_in[stratum[k]] for k in ks] if weighted_ok else None

    primary = validate.cohen(h, r1, w)
    rng = np.random.default_rng(SEED)
    idx = rng.integers(0, N, size=(DRAWS, N))
    boot = [validate.cohen([h[j] for j in ix], [r1[j] for j in ix], [w[j] for j in ix] if w else None) for ix in idx]
    conf = {f"{a}|{b}": sum(x == a and y == b for x, y in zip(r1, h)) for a in (*STATES, "other") for b in STATES}
    out = {
        "design": "docs/AMENDMENT_HUMAN.md: one blind human rater, state only, items 001-030",
        "answers_sha256": hashlib.sha256(answers.read_bytes()).hexdigest(),
        "n": N,
        "primary_statistic": "state_kappa_weighted" if weighted_ok else "state_kappa_unweighted (a stratum is empty)",
        "primary_kappa": primary,
        "primary_kappa_ci": [float(x) for x in np.percentile(boot, [2.5, 97.5])],
        "threshold": THRESHOLD,
        "verdict": "PASS" if primary >= THRESHOLD else "FAIL",
        "state_kappa_unweighted": validate.cohen(h, r1),
        "state_agreement_raw": float(np.mean([x == y for x, y in zip(h, r1)])),
        "confusion_rules_x_human": conf,
        "items_per_stratum": n_in,
        "state_kappa_unweighted_vs_rules_v2": validate.cohen(h, [v2[k]["state"] if k in v2 and v2[k]["state"] in STATES else "other" for k in ks]),
        "last_edit_step_equal_share": float(np.mean([got[i]["last_edit_step"] == v1[k].get("last_edit_step") for i, k in zip(ids, ks)])),
    }
    for name, ans in readers.items():
        both = [(x, validate.reader_state(ans[k])) for x, k in zip(h, ks) if k in ans]
        out[f"state_kappa_unweighted_human_vs_{name}"] = {"n": len(both), "kappa": validate.cohen([a for a, _ in both], [b for _, b in both])}
    return out


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--out"]
    out_path = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else Path("test_kappa_human_state_only.json")
    if "--out" in sys.argv:
        args.remove(str(out_path))
    answers = Path(args[0]) if args else ROOT / "validation" / "human" / "answers.csv"
    res = score(ROOT, answers)
    out_path.write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k not in ("confusion_rules_x_human", "items_per_stratum")}, indent=1))
