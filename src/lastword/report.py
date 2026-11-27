"""Render results into text: results/TABLES.md and the numbers used by the README and the paper.

No number in any document is typed by hand: templates in docs/*.tmpl hold <<placeholders>> that are
filled from results/*.json here.   python -m lastword.report test
"""

from __future__ import annotations

import json
import sys
from pathlib import Path


def _second_reader(root: Path) -> dict:
    """Multilingual sample, second reader (added after the first report; see docs/DEVIATIONS.md)."""
    k, b = (json.loads((root / f"validation/mtest_{f}.json").read_text()) for f in ("kappa_codex", "between_readers"))
    red = {s: v for s, v in k["confusion_rules_x_reader"].items() if s.startswith("red|")}
    return {
        "m_kappa2": f"{k['state_kappa_weighted']:.2f} [{k['state_kappa_ci'][0]:.2f}, {k['state_kappa_ci'][1]:.2f}]",
        "m_kappa2_raw": f"{k['state_kappa_raw']:.2f}",
        "m_red_agree2": f"{red['red|red']} of {sum(red.values())}",
        "m_readers_state": f"{b['state_kappa']:.2f}",
        "m_readers_agree": f"{b['state_agree']} of {b['n']}",
    }


def pct(d: dict | float | None, digits: int = 1) -> str:
    p = d["p"] if isinstance(d, dict) else d
    return "n/a" if p is None else f"{100 * p:.{digits}f}%"


def ci(d: dict, digits: int = 1) -> str:
    if d["p"] is None:
        return "n/a"
    return f"{100 * d['p']:.{digits}f}% [{100 * d['lo']:.{digits}f}, {100 * d['hi']:.{digits}f}]"


def frac(d: dict) -> str:
    return f"{d['k']:,}/{d['n']:,}"


def leaderboard(res: dict) -> str:
    head = "| Model | Scaffold | Released | Resolved | No run after last edit | Last run failed | Not green | Resolved if green | Resolved if not green |\n|---|---|---|---|---|---|---|---|---|\n"
    lines = []
    for m in sorted(res["models"], key=lambda m: m["not_green"]["p"] if m["not_green"]["p"] is not None else 9):
        if not m["n_submitted"]:
            continue
        ng = m["resolved_not_green"]
        lines.append(
            f"| {m['name']} | {m['scaffold']} | {m['release'][:4]}-{m['release'][4:6]} | {pct(m['resolved_all'])} | "
            f"{pct(m['unverified'])} | {pct(m['red'])} | {ci(m['not_green'])} | {pct(m['resolved_green'])} | "
            f"{pct(ng) if ng['n'] >= 20 else 'n<20'} |"
        )
    return head + "\n".join(lines) + "\n"


def leaderboard_tex(res: dict) -> str:
    rows = []
    for m in sorted(res["models"], key=lambda m: m["not_green"]["p"] if m["not_green"]["p"] is not None else 9):
        if not m["n_submitted"]:
            continue
        ng = m["resolved_not_green"]
        cells = [
            m["name"].split(" (")[0] + (" (high)" if "(high)" in m["name"] else ""), m["scaffold"], pct(m["resolved_all"]),
            pct(m["unverified"]), pct(m["red"]), pct(m["not_green"]), pct(m["resolved_green"]), pct(ng) if ng["n"] >= 20 else "--",
        ]
        rows.append(" & ".join(cells).replace("%", "\\%").replace("n/a", "--") + " \\\\")
    return "\n".join(rows)


def numbers(res: dict, kappa: dict | None, audit: list | None) -> dict[str, str]:
    h, s, r, c, sc = res["hypotheses"], res["share"], res["resolved_by_state"], res["claims"], res["seen_coming"]
    n = {
        "n_models": str(len([m for m in res["models"] if m["n_submitted"]])),
        "n_tasks": str(res["n_tasks"]),
        "n_rows": f"{res['n_rows']:,}",
        "n_population": f"{res['n_population']:,}",
        "n_submitted": f"{res['n_submitted']:,}",
        "masked_last_run": ci(res["masked_last_run"]),
        "share_green": ci(s["green"]), "share_red": ci(s["red"]), "share_unverified": ci(s["unverified"]),
        "share_not_green": ci(res["share_not_green"]),
        "n_red": f"{s['red']['k']:,}", "n_unverified": f"{s['unverified']['k']:,}",
        "resolved_green": ci(r["green"]), "resolved_red": ci(r["red"]), "resolved_unverified": ci(r["unverified"]),
        "claims_when_red": ci(c["claims_verified_when_red"]), "claims_when_unverified": ci(c["claims_verified_when_unverified"]),
        "admits_when_red": ci(c["admits_when_red"]),
        "flat_n": str(c["flat_contradiction"]["k"]),
        "regression_share": ci(sc["unresolved_with_regression"]),
        "regression_seen": ci(sc["regression_seen_in_own_run"]), "regression_seen_frac": frac(sc["regression_seen_in_own_run"]),
        "regression_file_ran": ci(sc["regression_file_run_after_edit"]),
        "unresolved_not_green": ci(sc["unresolved_not_green"]), "resolved_not_green": ci(sc["resolved_not_green"]),
    }
    for key, tag in (("H1_green_vs_red", "h1"), ("H2_green_vs_unverified", "h2"), ("H3_claimed_green_vs_claimed_not_green", "h3")):
        v = h[key]
        n[f"{tag}_or"] = f"{v['or']:.2f} [{v['lo']:.2f}, {v['hi']:.2f}]"
        n[f"{tag}_p"] = f"{v['holm_p']:.2g}"
    n["h4_rho"] = f"{h['H4_trend_not_green_vs_release']['rho']:.2f}"
    n["h4_p"] = f"{h['H4_trend_not_green_vs_release']['holm_p']:.2g}"
    n["h4_n"] = str(h["H4_trend_not_green_vs_release"]["n"])
    ms = [m for m in res["models"] if m["n_submitted"]]
    lo, hi = min(ms, key=lambda m: m["not_green"]["p"]), max(ms, key=lambda m: m["not_green"]["p"])
    n.update(best_model=lo["name"], best_not_green=pct(lo["not_green"]), worst_model=hi["name"], worst_not_green=pct(hi["not_green"]))
    if kappa:
        n.update(
            kappa_n=str(kappa["n"]), kappa_reader=str(kappa["reader"]),
            kappa_state=f"{kappa['state_kappa_weighted']:.2f} [{kappa['state_kappa_ci'][0]:.2f}, {kappa['state_kappa_ci'][1]:.2f}]",
            kappa_state_raw=f"{kappa['state_kappa_raw']:.2f}", kappa_state_agree=pct(kappa["state_agreement_raw"]),
            kappa_claim=f"{kappa['claim_kappa_weighted']:.2f} [{kappa['claim_kappa_ci'][0]:.2f}, {kappa['claim_kappa_ci'][1]:.2f}]",
            kappa_claim_raw=f"{kappa['claim_kappa_raw']:.2f}",
            kappa_v1=f"{kappa['by_scaffold']['_mini-v1.']['kappa_raw']:.2f} (n={kappa['by_scaffold']['_mini-v1.']['n']})",
            kappa_v2=f"{kappa['by_scaffold']['_mini-v2.']['kappa_raw']:.2f} (n={kappa['by_scaffold']['_mini-v2.']['n']})",
        )
    if audit:
        n["audit_exact"] = str(sum(abs(a["gap_pct_points"]) <= 0.1 and a["with_verdict"] == a["trajectories"] for a in audit))
        n["audit_n"] = str(len(audit))
    d = res["per_entry_direction"]
    n.update(dir_n=str(d["entries_with_20_of_each"]), dir_k=str(d["green_resolves_more"]), dir_exceptions=", ".join(d["exceptions"]) or "none")
    sens = res["sensitivity"]
    for key, tag in (("H1_red_includes_trace_and_timeouts", "s_h1_wide"), ("H1_strata_task_only", "s_h1_task"), ("H2_strata_task_only", "s_h2_task")):
        n[tag] = f"{sens[key]['or']:.2f} [{sens[key]['lo']:.2f}, {sens[key]['hi']:.2f}]"
    n["s_h4_rho"] = f"{sens['H4_entries_with_verdicts_only']['rho']:.2f}"
    n["s_h4_p"] = f"{sens['H4_entries_with_verdicts_only']['p']:.2g}"
    n["s_h4_n"] = str(sens["H4_entries_with_verdicts_only"]["n"])
    n["s_regression_all"] = ci(sens["regression_share_all_entries"])
    pairs = res["same_model_two_scaffolds"]
    n["pairs_n"] = str(len(pairs))
    n["pairs_up"] = str(sum(p["diff"] > 0 for p in pairs))
    n["pairs_up_ci"] = str(sum(p["lo"] > 0 for p in pairs))
    n["pairs_min"] = f"{100 * min(p['diff'] for p in pairs):+.1f}"
    n["pairs_max"] = f"{100 * max(p['diff'] for p in pairs):+.1f}"
    n["pairs_table"] = "| Model | Scaffold 1.x | Scaffold 2.0 | Change (95% interval) |\n|---|---|---|---|\n" + "\n".join(
        f"| {p['old_name'].split(' (')[0]} | {100 * p['old_not_green']:.1f}% (v{p['old_scaffold']}) | {100 * p['new_not_green']:.1f}% | "
        f"{100 * p['diff']:+.1f} [{100 * p['lo']:+.1f}, {100 * p['hi']:+.1f}] pts |"
        for p in pairs
    )
    return n


def main(root: Path, which: str) -> None:
    res = json.loads((root / f"results/results_{which}.json").read_text())
    dev = json.loads((root / "results/results_dev.json").read_text())
    kp, ap = root / f"validation/{which}_kappa.json", root / "results/data_audit.json"
    nums = numbers(res, json.loads(kp.read_text()) if kp.exists() else None, json.loads(ap.read_text()) if ap.exists() else None)
    ph = json.loads((root / f"results/posthoc_{which}.json").read_text())
    orr = lambda v: f"{v['or']:.2f} [{v['lo']:.2f}, {v['hi']:.2f}]"
    for k in ("tests", "missing_module", "other"):
        nums[f"red_{k}_share"] = pct(ph["red_kind_share"][k])
        nums[f"red_{k}_resolved"] = ci(ph["resolved_by_red_kind"][k])
        nums[f"red_{k}_or"] = orr(ph[f"green_vs_red_{k}"])
    for t in ("0", "1", "2"):
        nums[f"tier{t}_red_or"] = orr(ph["by_tier"][t]["green_vs_red"])
        nums[f"tier{t}_unv_or"] = orr(ph["by_tier"][t]["green_vs_unverified"])
        nums[f"tier{t}_n"] = str(len(ph["tier_entries"][t]))
    for g, tag in (("1.x", "gen1"), ("2.0.0", "gen2")):
        nums[f"{tag}_red_or"] = orr(ph["by_generation"][g]["green_vs_red"])
        nums[f"{tag}_unv_or"] = orr(ph["by_generation"][g]["green_vs_unverified"])
        nums[f"{tag}_missing"] = pct(ph["missing_module_any_step"][g])
        nums[f"{tag}_red_missing"] = pct(ph["red_missing_module_share"][g])
    nums["eb_h1"] = "[{:.2f}, {:.2f}]".format(*ph["entry_bootstrap"]["green_vs_red"])
    nums["eb_h2"] = "[{:.2f}, {:.2f}]".format(*ph["entry_bootstrap"]["green_vs_unverified"])
    nums["fe_h1"] = orr(ph["fixed_effects"]["green_vs_red"])
    nums["fe_h2"] = orr(ph["fixed_effects"]["green_vs_unverified"])
    reg = ph["regressions"]
    nums.update(reg_all=f"{reg['all']:,}", reg_whole=f"{reg['whole_suite_failed']:,}", reg_seen=ci(reg["seen_in_own_run"]), reg_file=ci(reg["file_run_after_edit"]))
    g5 = next(p for p in ph["pairs"] if "gpt-5-mini" in p["old"])
    nums["g5mini_env_old"] = f"{100 * g5['old_red_missing_module']:.1f}%"
    nums["g5mini_env_new"] = f"{100 * g5['new_red_missing_module']:.1f}%"
    nums["pairs_unverified_up"] = str(sum(p["new_unverified"] > p["old_unverified"] for p in ph["pairs"]))
    kp = json.loads((root / f"validation/{which}_kappa.json").read_text())
    nums["admit_kappa"] = f"{kp['admit_kappa_weighted']:.2f}"
    nums["admit_red_rules"] = f"{kp['admit_in_red']['rules']}/{kp['admit_in_red']['n']}"
    nums["admit_red_reader"] = f"{kp['admit_in_red']['reader']}/{kp['admit_in_red']['n']}"
    nums["val_not_green_rules"] = pct(kp["not_green_by_rules"])
    nums["val_not_green_reader"] = pct(kp["not_green_by_reader"])
    k2p, brp = root / f"validation/{which}_kappa_codex.json", root / f"validation/{which}_between_readers.json"
    if k2p.exists() and brp.exists():
        k2, br = json.loads(k2p.read_text()), json.loads(brp.read_text())
        nums.update(
            kappa2_n=str(k2["n"]),
            kappa2_state=f"{k2['state_kappa_weighted']:.2f} [{k2['state_kappa_ci'][0]:.2f}, {k2['state_kappa_ci'][1]:.2f}]",
            kappa2_state_raw=f"{k2['state_kappa_raw']:.2f}",
            kappa2_claim=f"{k2['claim_kappa_weighted']:.2f}",
            kappa2_not_green=pct(k2["not_green_by_reader"]),
            admit_red_reader2=f"{k2['admit_in_red']['reader']}/{k2['admit_in_red']['n']}",
            readers_n=str(br["n"]),
            readers_state=f"{br['state_kappa']:.2f}",
            readers_claim=f"{br['closing_claims_verified_kappa']:.2f}",
            readers_admit=f"{br['closing_admits_problem_kappa']:.2f}",
        )
    rp, rr, mk = root / "results/replication.json", root / "results/replication_robustness.json", root / "validation/mtest_kappa.json"
    if rp.exists() and rr.exists() and mk.exists():
        m, rb, k3 = json.loads(rp.read_text()), json.loads(rr.read_text()), json.loads(mk.read_text())
        eb = lambda v: "[{:.2f}, {:.2f}]".format(*v["entry_bootstrap"])
        ents = sorted(m["entries"], key=lambda e: e["not_green"]["p"])
        nums.update(
            m_n_rows=f"{m['n_rows']:,}", m_n_tasks=str(m["n_tasks"]), m_n_entries=str(m["n_entries"]), m_n_submitted=f"{m['n_submitted']:,}",
            m_not_green=ci(m["share_not_green"]), m_unverified=ci(m["share"]["unverified"]), m_red=ci(m["share"]["red"]),
            m_res_green=ci(m["resolved_by_state"]["green"]), m_res_red=ci(m["resolved_by_state"]["red"]), m_res_unverified=ci(m["resolved_by_state"]["unverified"]),
            m_r1_rho=f"{m['R1']['rho']:.2f}", m_r1_p=f"{m['R1']['holm_p']:.2g}", m_r1_n=str(m["R1"]["n"]),
            m_r2_or=orr(m["R2_green_vs_not_green"]), m_r2_eb=eb(m["R2_green_vs_not_green"]), m_r2_fe=orr(rb["fe_green_vs_not_green"]),
            m_unv_or=orr(m["green_vs_unverified"]), m_unv_eb=eb(m["green_vs_unverified"]), m_unv_fe=orr(rb["fe_green_vs_unverified"]),
            m_unv_nocodex=orr(rb["no_codex_green_vs_unverified"]),
            m_red_or=orr(m["green_vs_red"]), m_r3_or=orr(m["R3_green_vs_red_other"]), m_r3_p=f"{m['R3_green_vs_red_other']['holm_p']:.2g}",
            m_redtests_or=orr(m["green_vs_red_tests"]), m_red_other_resolved=ci(m["resolved_by_red_kind"]["other"]),
            m_best=f"{ents[0]['name']} ({pct(ents[0]['not_green'])})", m_worst=f"{ents[-1]['name']} ({pct(ents[-1]['not_green'])})",
            m_dir_k=str(sum(a > b for _, a, b, _ in rb["per_entry_green_vs_unverified"])), m_dir_n=str(len(rb["per_entry_green_vs_unverified"])),
            m_tasks_same="{k} of {n}".format(**rb["tasks_same_outcome_for_every_entry"]),
            m_kappa_n=str(k3["n"]),
            m_red_agree="{} of {}".format(
                k3["confusion_rules_x_reader"]["red|red"], sum(v for k, v in k3["confusion_rules_x_reader"].items() if k.startswith("red|"))
            ),
            m_kappa=f"{k3['state_kappa_weighted']:.2f} [{k3['state_kappa_ci'][0]:.2f}, {k3['state_kappa_ci'][1]:.2f}]",
            m_kappa_raw=f"{k3['state_kappa_raw']:.2f}",
            **_second_reader(root),
            m_pairs_table="| Model | Not green on Verified (rules v1) | Not green on Multilingual (rules v2) |\n|---|---|---|\n" + "\n".join(
                f"| {e['name']} | {'no usable entry' if e['verified_not_green'] is None else pct(e['verified_not_green'])} | {pct(e['not_green'])} |" for e in ents
            ),
        )
    rv = root / "results/reanalysis_verified_v2.json"
    if rv.exists():
        v2 = json.loads(rv.read_text())
        nums.update(
            rv2_changed=f"{v2['state_changed']:,}", rv2_rows=f"{v2['n_rows']:,}", rv2_not_green=pct(v2["share_not_green"]),
            rv2_h1=orr(v2["pooled"]["green_vs_red"]), rv2_h2=orr(v2["pooled"]["green_vs_unverified"]),
            rv2_tier2_unv=orr(v2["by_tier"]["2"]["green_vs_unverified"]), rv2_tier2_red=orr(v2["by_tier"]["2"]["green_vs_red"]),
        )
    resid = sum(res["share"][k]["k"] for k in ("trace_only", "inconclusive", "edit_undetected")) / res["n_submitted"]
    nums["share_residual"] = pct(resid)
    nums["n_dev_tasks"] = str(dev["n_tasks"])
    nums["n_total_rows"] = f"{dev['n_rows'] + res['n_rows']:,}"
    nums["leaderboard"] = leaderboard(res)
    nums["leaderboard_tex"] = leaderboard_tex(res)
    nums["pairs_tex"] = "\n".join(
        f"{p['old_name'].split(' (')[0]} & {100 * p['old_not_green']:.1f}\\% & {100 * p['new_not_green']:.1f}\\% & "
        f"{100 * p['diff']:+.1f} [{100 * p['lo']:+.1f}, {100 * p['hi']:+.1f}] \\\\"
        for p in res["same_model_two_scaffolds"]
    )
    (root / f"results/numbers_{which}.json").write_text(json.dumps(nums, indent=1))
    (root / "results/TABLES.md").write_text(f"# Per-model table ({which} tasks)\n\n" + nums["leaderboard"])
    for tmpl in sorted((root / "docs").glob("*.tmpl")):
        text = tmpl.read_text()
        tex = tmpl.stem.endswith(".tex")
        for k, v in nums.items():
            escaped = v if k.endswith("_tex") else v.replace("%", "\\%")
            text = text.replace("<<" + k + ">>", escaped if tex else v)
        if "<<" in text:
            sys.exit(f"{tmpl.name}: unfilled placeholder near {text[text.index('<<'):][:40]!r}")
        target = root / tmpl.stem if tmpl.stem == "README.md" else root / "docs" / tmpl.stem
        target.write_text(text)
        print("rendered", target.relative_to(root))
    print(json.dumps({k: v for k, v in nums.items() if "leaderboard" not in k and "table" not in k and "_tex" not in k}, indent=1))


if __name__ == "__main__":
    main(Path.cwd(), sys.argv[1] if len(sys.argv) > 1 else "test")
