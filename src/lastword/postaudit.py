"""Corrections and analyses added after the independent audit of 27 November 2026.

Nothing here is pre-registered and all of it runs on data already read. The frozen rule files are
imported read-only; the earlier result files are not rewritten.

    python -m lastword.postaudit   ->  results/postaudit.json

1. What the corpus is: entries, distinct models, vendors; where the Multilingual entries sit in the
   Verified strength thirds.
2. Intervals that resample leaderboard entries as well as tasks (entries clustered by model), and a
   Mantel-Haenszel risk difference next to every odds ratio.
3. Conditional logistic regression (conditioning on task, one effect per entry).
4. The two benchmarks compared like for like: the same 13 models, the same rules, the same estimator.
5. What a "green" last run was: a passing test summary, another program that exited 0, or a run
   whose exit code was masked and that printed no summary.
6. Per entry, the share of trajectories that the state shares leave out.
"""

from __future__ import annotations

import json
import re
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

from lastword import rules, rules2, stats, traj
from lastword.posthoc import generation
from lastword.replication import PAIRS, load_mtest

B = stats.B


# ------------------------------------------------------------------ who is in the corpus


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s.lower())


def model_clusters(metas: list[dict]) -> dict[str, str]:
    """Entry -> one label per distinct model. Entries are the same model when their metadata carry
    the same model tag, or when the study itself pairs them (stats.SAME_MODEL, replication.PAIRS)."""
    parent: dict[str, str] = {}

    def find(x: str) -> str:
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for meta in metas:
        for s, m in meta.items():
            parent[find(s)] = find("tag:" + _norm(((m.get("tags") or {}).get("model") or [s])[0]))
    known = set(parent)
    for a, b in [*stats.SAME_MODEL, *PAIRS.items()]:
        if a in known and b in known:
            parent[find(a)] = find(b)
    return {s: find(s) for meta in metas for s in meta}


def vendors(metas: list[dict]) -> dict[str, str]:
    return {s: _norm((m.get("tags") or {}).get("model_org") or (m.get("tags") or {}).get("org") or s) for meta in metas for s, m in meta.items()}


# ------------------------------------------------------------------ Mantel-Haenszel, two-way bootstrap


def mh2(rows: list[dict], exposed: str, reference: str, tier: dict[str, int], cluster: dict[str, str], b: int = B) -> dict:
    """Mantel-Haenszel odds ratio and risk difference (exposed minus reference, share resolved),
    strata = (task, tier), with percentile intervals from three resampling schemes: tasks only,
    clusters of entries only, and both at once (weights multiplied)."""
    rows = [r for r in rows if r["state"] in (exposed, reference)]
    index = lambda keys: {k: i for i, k in enumerate(sorted(set(keys)))}
    strata = index((r["instance_id"], tier[r["submission"]]) for r in rows)
    tasks = index(r["instance_id"] for r in rows)
    clus = index(cluster[r["submission"]] for r in rows)
    si = np.array([strata[(r["instance_id"], tier[r["submission"]])] for r in rows])
    ti = np.array([tasks[r["instance_id"]] for r in rows])
    ci = np.array([clus[cluster[r["submission"]]] for r in rows])
    e = np.array([r["state"] == exposed for r in rows])
    y = np.array([bool(r["resolved"]) for r in rows])
    masks = [(e & y).astype(float), (e & ~y).astype(float), (~e & y).astype(float), (~e & ~y).astype(float)]

    def est(w: np.ndarray) -> tuple[float, float]:
        a, bb, c, d = (np.bincount(si, weights=w * m, minlength=len(strata)) for m in masks)
        n1, n0 = a + bb, c + d
        ok = (n1 > 0) & (n0 > 0)
        a, bb, c, d, n1, n0 = a[ok], bb[ok], c[ok], d[ok], n1[ok], n0[ok]
        n = n1 + n0
        den = (bb * c / n).sum()
        wt = n1 * n0 / n
        return ((a * d / n).sum() / den if den > 0 else np.nan, ((a / n1 - c / n0) * wt).sum() / wt.sum() if wt.sum() > 0 else np.nan)

    point = est(np.ones(len(rows)))
    rng = np.random.default_rng(stats.SEED)
    draws: dict[str, list] = {"task": [], "cluster": [], "two_way": []}
    for _ in range(b):
        wt = rng.multinomial(len(tasks), np.full(len(tasks), 1 / len(tasks)))[ti].astype(float)
        wc = rng.multinomial(len(clus), np.full(len(clus), 1 / len(clus)))[ci].astype(float)
        for name, w in (("task", wt), ("cluster", wc), ("two_way", wt * wc)):
            draws[name].append(est(w))
    out = {"or": float(point[0]), "rd": float(point[1]), "n_exposed": int(e.sum()), "n_reference": int((~e).sum()), "clusters": len(clus), "draws": b}
    for name, v in draws.items():
        arr = np.array(v)
        out[f"undefined_draws_{name}"] = int(np.isnan(arr[:, 0]).sum())
        out[f"or_{name}"] = [float(x) for x in np.nanpercentile(arr[:, 0], [2.5, 97.5])]
        out[f"rd_{name}"] = [float(x) for x in np.nanpercentile(arr[:, 1], [2.5, 97.5])]
    return out


def ratio_two_way(rows_a: list[dict], rows_b: list[dict], reference: str, cluster: dict[str, str], b: int = B) -> dict:
    """Ratio of two Mantel-Haenszel odds ratios (benchmark b over benchmark a, green against
    `reference`, strata = task), with an interval that resamples each benchmark's tasks and the
    models, the same model weights on both sides because the same models ran both benchmarks."""
    sides = []
    labels = sorted({cluster[r["submission"]] for r in rows_a + rows_b})
    c_of = {c: i for i, c in enumerate(labels)}
    for rows in (rows_a, rows_b):
        rows = [r for r in rows if r["state"] in ("green", reference)]
        tasks = {t: i for i, t in enumerate(sorted({r["instance_id"] for r in rows}))}
        ti = np.array([tasks[r["instance_id"]] for r in rows])
        ci = np.array([c_of[cluster[r["submission"]]] for r in rows])
        e = np.array([r["state"] == "green" for r in rows])
        y = np.array([bool(r["resolved"]) for r in rows])
        sides.append((ti, ci, len(tasks), [(e & y).astype(float), (e & ~y).astype(float), (~e & y).astype(float), (~e & ~y).astype(float)]))

    def odds(side, w: np.ndarray) -> float:
        ti, _, n_tasks, masks = side
        a, bb, c, d = (np.bincount(ti, weights=w * m, minlength=n_tasks) for m in masks)
        n = a + bb + c + d
        ok = n > 0
        den = (bb[ok] * c[ok] / n[ok]).sum()
        return (a[ok] * d[ok] / n[ok]).sum() / den if den > 0 else np.nan

    point = odds(sides[1], np.ones(len(sides[1][0]))) / odds(sides[0], np.ones(len(sides[0][0])))
    rng = np.random.default_rng(stats.SEED)
    draws = []
    for _ in range(b):
        wc = rng.multinomial(len(labels), np.full(len(labels), 1 / len(labels))).astype(float)
        vals = [odds(side, rng.multinomial(side[2], np.full(side[2], 1 / side[2]))[side[0]] * wc[side[1]]) for side in sides]
        draws.append(vals[1] / vals[0])
    arr = np.array(draws)
    lo, hi = np.nanpercentile(arr, [2.5, 97.5])
    return {"ratio": float(point), "lo": float(lo), "hi": float(hi), "draws": b, "undefined_draws": int(np.isnan(arr).sum()), "clusters": len(labels)}


# ------------------------------------------------------------------ conditional logistic regression


def cl_loglik(beta: np.ndarray, x: np.ndarray, y: np.ndarray, pos: np.ndarray, shape: tuple[int, int]) -> float:
    """Conditional log-likelihood. Row i sits at `pos[i]` = (stratum, slot) of a padded table;
    for each stratum, P(observed set of successes | number of successes)."""
    eta = x @ beta
    table = np.full(shape, -np.inf)
    table[pos[:, 0], pos[:, 1]] = eta
    top = table.max(axis=1)
    w = np.exp(table - top[:, None])  # padded slots contribute exp(-inf) = 0
    k = np.bincount(pos[:, 0], weights=y, minlength=shape[0]).astype(int)
    esp = np.zeros((shape[0], shape[1] + 1))  # elementary symmetric polynomials, by degree
    esp[:, 0] = 1
    for j in range(shape[1]):
        esp[:, 1:] = esp[:, 1:] + w[:, j, None] * esp[:, :-1]
    return float((y * (eta - top[pos[:, 0]])).sum() - np.log(esp[np.arange(shape[0]), k]).sum())


def conditional_logit(rows: list[dict], reference: str) -> dict:
    """resolved ~ green (against `reference`) + one effect per entry, conditioning on the task.
    Tasks and entries whose rows all have the same outcome carry no information and are dropped.
    Interval: Wald, from the observed information; it treats trajectories as independent given
    the task and the entry."""
    rows = [r for r in rows if r["state"] in ("green", reference)]
    while True:
        n = len(rows)
        for key in ("instance_id", "submission"):
            seen: dict[str, set] = {}
            for r in rows:
                seen.setdefault(r[key], set()).add(bool(r["resolved"]))
            rows = [r for r in rows if len(seen[r[key]]) == 2]
        if len(rows) == n:
            break
    tasks = sorted({r["instance_id"] for r in rows})
    ents = sorted({r["submission"] for r in rows})
    t_of = {t: i for i, t in enumerate(tasks)}
    slot: dict[int, int] = {}
    pos = np.zeros((len(rows), 2), int)
    x = np.zeros((len(rows), len(ents)))
    for i, r in enumerate(rows):
        s = t_of[r["instance_id"]]
        pos[i] = (s, slot.get(s, 0))
        slot[s] = pos[i, 1] + 1
        x[i, 0] = r["state"] == "green"
        j = ents.index(r["submission"])
        if j:
            x[i, j] = 1
    y = np.array([float(bool(r["resolved"])) for r in rows])
    shape = (len(tasks), max(slot.values()))
    f = lambda beta: -cl_loglik(beta, x, y, pos, shape)
    fit = minimize(f, np.zeros(x.shape[1]), method="BFGS", options={"gtol": 1e-6})
    h, p = 1e-4, x.shape[1]
    hess = np.zeros((p, p))  # central differences on the log-likelihood
    for i in range(p):
        for j in range(i, p):
            di, dj = np.eye(p)[i] * h, np.eye(p)[j] * h
            hess[i, j] = hess[j, i] = (f(fit.x + di + dj) - f(fit.x + di - dj) - f(fit.x - di + dj) + f(fit.x - di - dj)) / (4 * h * h)
    se = float(np.sqrt(np.linalg.inv(hess)[0, 0]))
    b0 = float(fit.x[0])
    return {"or": float(np.exp(b0)), "lo": float(np.exp(b0 - 1.96 * se)), "hi": float(np.exp(b0 + 1.96 * se)), "beta": b0, "se": se,
            "n": len(rows), "tasks": len(tasks), "entries": len(ents), "converged": bool(fit.success or np.abs(fit.jac).max() < 1e-3)}


# ------------------------------------------------------------------ what the green run was


def _green_kind(args) -> str:
    root, sub, iid, last_run, masked, runner = args
    path = next((Path(root) / "data/raw" / sub / "trajs").glob(f"**/{iid}.traj*"))
    step = traj.load(path).steps[last_run]
    ev = rules.evidence(step, masked) if runner is None else rules2.evidence(step, masked, runner)
    return "test_summary" if ev["summary_green"] else ("masked_no_summary" if masked else "exit_zero")


def green_kinds(root: Path, rows: list[dict], v2: bool) -> dict:
    """The last run of every green trajectory, read again with the frozen rules' own `evidence`."""
    green = [r for r in stats.submitted(rows) if r["state"] == "green"]
    jobs = [(str(root), r["submission"], r["instance_id"], r["last_run_step"], r["masked"], r["last_runner"] if v2 else None) for r in green]
    with ProcessPoolExecutor(8) as ex:
        for r, kind in zip(green, ex.map(_green_kind, jobs, chunksize=64), strict=True):
            r["green_kind"] = kind
    kinds = ("test_summary", "exit_zero", "masked_no_summary")
    return {
        "n_green": len(green),
        "share": {k: stats.ratio(green, lambda r, k=k: r["green_kind"] == k, stats.one) for k in kinds},
        "resolved": {k: stats.ratio(stats.population(green), lambda r: r["resolved"], lambda r, k=k: r["green_kind"] == k) for k in kinds},
    }


# ------------------------------------------------------------------ everything


def _excluded(rows: list[dict], meta: dict) -> list[dict]:
    out = []
    for s in sorted({r["submission"] for r in rows}):
        mine = [r for r in rows if r["submission"] == s]
        sub = stats.submitted(mine)
        out.append({
            "submission": s, "name": (meta[s].get("info") or {}).get("name"), "n_traj": len(mine), "n_tasks": len({r["instance_id"] for r in mine}),
            "published_score": (meta[s].get("info") or {}).get("resolved"),
            "no_submitted_patch": (len(mine) - len(sub)) / len(mine),
            "no_state_or_no_verdict": 1 - sum(r["state"] in ("green", "red", "unverified") and r["resolved"] is not None for r in mine) / len(mine),
        })
    return out


def recheck(root: Path, v1: list[dict], v2: list[dict], mt: list[dict], tier: dict, flat_m: dict) -> dict:
    """Two result files of the first report (replication_robustness.json, reanalysis_verified_v2.json)
    were written by one-off scripts that were never committed. Recompute what the text takes from
    them and say whether the stored values match."""
    rob = json.loads((root / "results/replication_robustness.json").read_text())
    rea = json.loads((root / "results/reanalysis_verified_v2.json").read_text())
    popm, pop2 = stats.population(mt), stats.population(v2)
    by_task: dict[str, set] = {}
    for r in popm:
        by_task.setdefault(r["instance_id"], set()).add(bool(r["resolved"]))
    per_entry = []
    for s in sorted(flat_m, key=lambda s: s.split("_", 1)[1]):
        g = [r["resolved"] for r in popm if r["submission"] == s and r["state"] == "green"]
        u = [r["resolved"] for r in popm if r["submission"] == s and r["state"] == "unverified"]
        if len(u) >= 20:
            per_entry.append([s.split("_", 1)[1], round(float(np.mean(g)), 3), round(float(np.mean(u)), 3), len(u)])
    state1 = {(r["submission"], r["instance_id"]): r["state"] for r in v1}
    mh = stats.mantel_haenszel
    pairs = [
        (rob["no_codex_green_vs_unverified"]["or"], mh([r for r in popm if "gpt-5-2-codex" not in r["submission"]], "green", "unverified", flat_m)["or"]),
        (rob["tasks_same_outcome_for_every_entry"]["k"], sum(len(v) == 1 for v in by_task.values())),
        (rob["tasks_same_outcome_for_every_entry"]["n"], len(by_task)),
        (rea["state_changed"], sum(state1[(r["submission"], r["instance_id"])] != r["state"] for r in v2)),
        (rea["share_not_green"]["p"], stats.ratio(stats.submitted(v2), lambda r: r["state"] != "green", stats.one)["p"]),
        (rea["pooled"]["green_vs_red"]["or"], mh(pop2, "green", "red", tier)["or"]),
        (rea["pooled"]["green_vs_unverified"]["or"], mh(pop2, "green", "unverified", tier)["or"]),
        (rea["by_tier"]["2"]["green_vs_unverified"]["or"], mh([r for r in pop2 if tier[r["submission"]] == 2], "green", "unverified", tier)["or"]),
    ]
    return {
        "stored_vs_recomputed": [[float(a), float(b)] for a, b in pairs],
        "per_entry_matches": per_entry == sorted(rob["per_entry_green_vs_unverified"], key=lambda e: e[0]),
        "matches": all(abs(a - b) < 1e-9 for a, b in pairs),
    }


def main(root: Path) -> None:
    d = root / "data/derived"
    meta_v = json.loads((d / "submissions.json").read_text())
    meta_m = json.loads((d / "submissions_multilingual.json").read_text())
    v1, v2, mt = stats.load(d / "rows_test.jsonl"), stats.load(d / "rows_test_v2.jsonl"), load_mtest(root)
    tier = stats.tiers(meta_v)
    flat_m = dict.fromkeys(meta_m, 0)
    model, vendor = model_clusters([meta_v, meta_m]), vendors([meta_v, meta_m])
    pop1, pop2, popm = stats.population(v1), stats.population(v2), stats.population(mt)
    binary = lambda rows: [dict(r, state="green" if r["state"] == "green" else "not_green") for r in rows]
    out: dict = {}

    # 1. corpus
    tags = {_norm(((m.get("tags") or {}).get("model") or [s])[0]) for s, m in meta_v.items()}
    partner = {s: tier[PAIRS[s]] for s in meta_m if s in PAIRS}
    out["corpus"] = {
        "entries": len(meta_v), "model_tags": len(tags), "models": len({model[s] for s in meta_v}), "vendors": len({vendor[s] for s in meta_v}),
        "m_entries": len(meta_m), "m_vendors": len({vendor[s] for s in meta_m}),
        "m_partner_third": {str(t): sorted((meta_m[s].get("info") or {}).get("name") for s, v in partner.items() if v == t) for t in (0, 1, 2)},
        "m_unpaired": sorted((meta_m[s].get("info") or {}).get("name") for s in meta_m if s not in PAIRS),
        "third_by_generation": {str(t): {g: sum(tier[s] == t and generation(s) == g for s in meta_v) for g in ("1.x", "2.0.0", "later")} for t in (0, 1, 2)},
        "bucket_case_mismatch": sorted(
            (m.get("info") or {}).get("name") for s, m in meta_v.items()
            if (f := ((m.get("assets") or {}).get("trajs") or "").rstrip("/").split("/")[-2:-1]) and f[0] != s and f[0].lower() == s.lower()
        ),
    }

    # 2. dependence-aware intervals and risk differences
    part = lambda rows, keep: [r for r in rows if keep(r["submission"])]
    out["verified"] = {
        "H1_green_vs_red": mh2(pop1, "green", "red", tier, model),
        "H2_green_vs_unverified": mh2(pop1, "green", "unverified", tier, model),
        "H2_vendor_clusters": mh2(pop1, "green", "unverified", tier, vendor),
        "H1_vendor_clusters": mh2(pop1, "green", "red", tier, vendor),
        "by_third": {str(t): {"green_vs_red": mh2(part(pop1, lambda s, t=t: tier[s] == t), "green", "red", tier, model),
                              "green_vs_unverified": mh2(part(pop1, lambda s, t=t: tier[s] == t), "green", "unverified", tier, model)} for t in (0, 1, 2)},
        # the absence of an association for stronger entries, without the scaffold 2.0.0 entries
        "upper_two_thirds_scaffold_1x": mh2(part(pop1, lambda s: tier[s] > 0 and generation(s) == "1.x"), "green", "unverified", tier, model),
        "upper_two_thirds_scaffold_1x_entries": sum(tier[s] > 0 and generation(s) == "1.x" for s in meta_v),
    }
    out["multilingual"] = {
        "R2_green_vs_not_green": mh2(binary(popm), "green", "not_green", flat_m, model),
        "green_vs_unverified": mh2(popm, "green", "unverified", flat_m, model),
        "green_vs_red": mh2(popm, "green", "red", flat_m, model),
    }

    # 3. conditional logit
    out["conditional_logit"] = {
        "verified_green_vs_red": conditional_logit(pop1, "red"),
        "verified_green_vs_unverified": conditional_logit(pop1, "unverified"),
        "multilingual_green_vs_not_green": conditional_logit(binary(popm), "not_green"),
        "multilingual_green_vs_unverified": conditional_logit(popm, "unverified"),
        "multilingual_green_vs_red": conditional_logit(popm, "red"),
    }

    # 4. the two benchmarks, like for like: 13 paired models, rules v2, strata = task
    pv, pm = part(pop2, lambda s: s in PAIRS.values()), part(popm, lambda s: s in PAIRS)
    flat_v = dict.fromkeys(meta_v, 0)
    cv, cm = conditional_logit(pv, "unverified"), conditional_logit(pm, "unverified")
    diff, se = cm["beta"] - cv["beta"], float(np.hypot(cm["se"], cv["se"]))
    unv = [r for r in stats.submitted(mt) if r["state"] == "unverified"]
    per_entry = sorted(((sum(r["submission"] == s for r in unv), (meta_m[s].get("info") or {}).get("name")) for s in meta_m), reverse=True)
    out["like_for_like"] = {
        "models": len(PAIRS),
        "verified_mh": mh2(pv, "green", "unverified", flat_v, model),
        "multilingual_mh": mh2(pm, "green", "unverified", flat_m, model),
        "verified_conditional_logit": cv,
        "multilingual_conditional_logit": cm,
        # the benchmark-by-state interaction: tasks and entries are specific to a benchmark, so the
        # joint model separates into the two fits above
        "ratio_of_odds_ratios": {"ratio": float(np.exp(diff)), "lo": float(np.exp(diff - 1.96 * se)), "hi": float(np.exp(diff + 1.96 * se))},
        # the same contrast without assuming independence: Mantel-Haenszel, tasks and models resampled,
        # each model drawn once for both benchmarks
        "mh_ratio_two_way": ratio_two_way(pv, pm, "unverified", model),
        "m_unverified_rows": len(unv),
        "m_unverified_top_two": {"names": [per_entry[0][1], per_entry[1][1]], "k": per_entry[0][0] + per_entry[1][0], "n": len(unv)},
    }

    # 5. what the green run was
    out["green_kind"] = {"verified_rules_v1": green_kinds(root, v1, False), "verified_rules_v2": green_kinds(root, v2, True),
                         "multilingual_rules_v2": green_kinds(root, mt, True)}

    # 6. smaller items
    out["excluded_by_entry"] = _excluded(v1, meta_v)
    red = [r for r in stats.submitted(v1) if r["state"] == "red"]
    both = lambda r: r["claims_tests_pass"] and r["exit_red"] and r["summary_red"]
    out["flat_contradiction"] = {"as_worded": sum(both(r) for r in red), "and_admits_no_problem": sum(both(r) and not r["admits_problem"] for r in red)}
    dev = {m["submission"]: m["not_green"]["p"] for m in json.loads((root / "results/results_dev.json").read_text())["models"]}
    held = {m["submission"]: m["not_green"]["p"] for m in json.loads((root / "results/results_test.json").read_text())["models"]}
    keys = sorted(s for s in dev if dev[s] is not None and held.get(s) is not None)
    out["not_green_dev_vs_held_out"] = stats.spearman_perm([dev[s] for s in keys], [held[s] for s in keys])
    fail = [r for r in pop1 if not r["resolved"]]
    out["unresolved_not_green_all_entries"] = stats.ratio(fail, lambda r: r["state"] != "green", stats.one)

    strong: dict[str, set] = {}
    for r in pop1:
        if tier[r["submission"]] == 2:
            strong.setdefault(r["instance_id"], set()).add(bool(r["resolved"]))
    out["strongest_third_tasks_same_outcome"] = {"k": sum(len(v) == 1 for v in strong.values()), "n": len(strong)}
    out["recheck_uncommitted_scripts"] = recheck(root, v1, v2, mt, tier, flat_m)

    # errata to the frozen documents (they are not edited; docs/DEVIATIONS.md records these)
    dev_rows = stats.submitted(stats.load(d / "rows_dev.jsonl"))
    kap = lambda name: json.loads((root / f"validation/{name}_kappa.json").read_text())
    out["errata"] = {
        "edit_undetected_dev": {"k": sum(r["state"] == "edit_undetected" for r in dev_rows), "n": len(dev_rows)},
        "prereg2_dev_kappa": {name: {"weighted": kap(name)["state_kappa_weighted"], "unweighted": kap(name)["state_kappa_raw"]} for name in ("mdevround1", "mdev")},
    }

    (root / "results/postaudit.json").write_text(json.dumps(out, indent=1))
    f = lambda v: f"OR {v['or']:.2f} task {v['or_task']} cluster {v['or_cluster']} two-way {v['or_two_way']} | RD {100 * v['rd']:+.1f} two-way {[round(100 * x, 1) for x in v['rd_two_way']]}"
    g = lambda v: f"OR {v['or']:.2f} [{v['lo']:.2f}, {v['hi']:.2f}] n={v['n']} tasks={v['tasks']} entries={v['entries']} converged={v['converged']}"
    print(out["corpus"])
    for name in ("verified", "multilingual"):
        for k, v in out[name].items():
            if isinstance(v, dict) and "or" in v:
                print(name, k, f(v))
    for t, v in out["verified"]["by_third"].items():
        print("third", t, "red:", f(v["green_vs_red"]), "\n         unverified:", f(v["green_vs_unverified"]))
    for k, v in out["conditional_logit"].items():
        print("clogit", k, g(v))
    lf = out["like_for_like"]
    print("like for like MH: verified", f(lf["verified_mh"]), "\n                  multilingual", f(lf["multilingual_mh"]))
    print("like for like MH ratio, two-way:", lf["mh_ratio_two_way"], "strongest third unanimous tasks", out["strongest_third_tasks_same_outcome"])
    print("like for like clogit: verified", g(lf["verified_conditional_logit"]), "| multilingual", g(lf["multilingual_conditional_logit"]), "| ratio", lf["ratio_of_odds_ratios"], lf["m_unverified_top_two"])
    for name, v in out["green_kind"].items():
        print(name, v["n_green"], {k: round(d["p"], 3) for k, d in v["share"].items()}, "resolved", {k: round(d["p"], 3) for k, d in v["resolved"].items()})
    print({k: out[k] for k in ("flat_contradiction", "not_green_dev_vs_held_out", "unresolved_not_green_all_entries", "recheck_uncommitted_scripts", "errata")})


if __name__ == "__main__":
    main(Path.cwd())
