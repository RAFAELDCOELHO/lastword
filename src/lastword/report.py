"""Render results into text: results/TABLES.md and the numbers used by the README and the paper.

No number in any document is typed by hand: templates in docs/*.tmpl hold <<placeholders>> that are
filled from results/*.json here.   python -m lastword.report test
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from lastword.extract import EXCLUDED

# the entry whose per-task table marks every task unresolved (its evaluation reports are used instead)
TABLE_ALL_UNRESOLVED = "20260226_mini-v2.0.0_gemini-3-pro-high"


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


def leaderboard(res: dict, excluded: dict) -> str:
    head = "| Entry | Scaffold | Released | Held-out tasks | No patch submitted | Resolved | No run after last edit | Last run failed | Not green | Resolved if green | Resolved if not green |\n|---|---|---|---|---|---|---|---|---|---|---|\n"
    lines = []
    for m in sorted(res["models"], key=lambda m: m["not_green"]["p"] if m["not_green"]["p"] is not None else 9):
        if not m["n_submitted"]:
            continue
        ng = m["resolved_not_green"]
        lines.append(
            f"| {m['name']} | {m['scaffold']} | {m['release'][:4]}-{m['release'][4:6]} | {excluded[m['submission']]['n_tasks']} | "
            f"{pct(excluded[m['submission']]['no_submitted_patch'])} | {pct(m['resolved_all'])} | "
            f"{pct(m['unverified'])} | {pct(m['red'])} | {ci(m['not_green'])} | {pct(m['resolved_green'])} | "
            f"{pct(ng) if ng['n'] >= 20 else 'n<20'} |"
        )
    return head + "\n".join(lines) + "\n"


def leaderboard_tex(res: dict, excluded: dict) -> str:
    rows = []
    for m in sorted(res["models"], key=lambda m: m["not_green"]["p"] if m["not_green"]["p"] is not None else 9):
        if not m["n_submitted"]:
            continue
        ng = m["resolved_not_green"]
        cells = [
            m["name"].split(" (")[0] + (" (high)" if "(high)" in m["name"] else ""), m["scaffold"],
            str(excluded[m["submission"]]["n_tasks"]), pct(excluded[m["submission"]]["no_submitted_patch"]), pct(m["resolved_all"]),
            pct(m["unverified"]), pct(m["red"]), pct(m["not_green"]), pct(m["resolved_green"]), pct(ng) if ng["n"] >= 20 else "--",
        ]
        rows.append(" & ".join(cells).replace("%", "\\%").replace("n/a", "--") + " \\\\")
    return "\n".join(rows)


def postaudit_numbers(pa: dict, res: dict, ph: dict, rp: dict) -> dict[str, str]:
    """Everything added after the independent audit (results/postaudit.json)."""
    iv = lambda v: f"[{v[0]:.2f}, {v[1]:.2f}]"
    rd = lambda v: f"{100 * v['rd']:+.1f} [{100 * v['rd_two_way'][0]:+.1f}, {100 * v['rd_two_way'][1]:+.1f}]"
    cl = lambda v: f"{v['or']:.2f} [{v['lo']:.2f}, {v['hi']:.2f}]"
    c, v, m, lf, cg = pa["corpus"], pa["verified"], pa["multilingual"], pa["like_for_like"], pa["conditional_logit"]
    names = lambda xs: ", ".join(xs)
    n = {
        "n_entries": str(c["entries"]), "n_model_tags": str(c["model_tags"]), "n_distinct_models": str(c["models"]), "n_vendors": str(c["vendors"]),
        "m_partner_strong": str(len(c["m_partner_third"]["2"])), "m_partner_middle": str(len(c["m_partner_third"]["1"])),
        "m_partner_middle_names": names(c["m_partner_third"]["1"]), "m_partner_weak": str(len(c["m_partner_third"]["0"])),
        "m_partner_weak_names": names(c["m_partner_third"]["0"]), "m_unpaired_names": names(c["m_unpaired"]),
        "third2_n200": str(c["third_by_generation"]["2"]["2.0.0"]), "third0_n1x": str(c["third_by_generation"]["0"]["1.x"]),
        "bucket_case_n": str(len(c["bucket_case_mismatch"])), "bucket_case_names": names(c["bucket_case_mismatch"]),
        "h1_2w": iv(v["H1_green_vs_red"]["or_two_way"]), "h2_2w": iv(v["H2_green_vs_unverified"]["or_two_way"]),
        "h1_vendor_2w": "[{:.3f}, {:.2f}]".format(*v["H1_vendor_clusters"]["or_two_way"]), "h2_vendor_2w": iv(v["H2_vendor_clusters"]["or_two_way"]),
        "n_clusters_v": str(v["H1_green_vs_red"]["clusters"]), "n_clusters_vendor": str(v["H1_vendor_clusters"]["clusters"]),
        "two_way_draws": f"{v['H1_green_vs_red']['draws']:,}",
        "up1x_mid": str(c["third_by_generation"]["1"]["1.x"]),
        "lfl_v_rd": rd(lf["verified_mh"]), "lfl_m_rd": rd(lf["multilingual_mh"]),
        "lfl_mh_ratio": f"{lf['mh_ratio_two_way']['ratio']:.2f} [{lf['mh_ratio_two_way']['lo']:.2f}, {lf['mh_ratio_two_way']['hi']:.2f}]",
        "strong_same": "{k} of {n}".format(**pa["strongest_third_tasks_same_outcome"]),
        "h1_rd": rd(v["H1_green_vs_red"]), "h2_rd": rd(v["H2_green_vs_unverified"]),
        "up1x_or": f"{v['upper_two_thirds_scaffold_1x']['or']:.2f} {iv(v['upper_two_thirds_scaffold_1x']['or_two_way'])}",
        "up1x_n": str(v["upper_two_thirds_scaffold_1x_entries"]),
        "m_r2_2w": iv(m["R2_green_vs_not_green"]["or_two_way"]), "m_unv_2w": iv(m["green_vs_unverified"]["or_two_way"]),
        "m_red_2w": iv(m["green_vs_red"]["or_two_way"]),
        "m_r2_rd": rd(m["R2_green_vs_not_green"]), "m_unv_rd": rd(m["green_vs_unverified"]), "m_red_rd": rd(m["green_vs_red"]),
        "cl_h1": cl(cg["verified_green_vs_red"]), "cl_h2": cl(cg["verified_green_vs_unverified"]),
        "cl_m_r2": cl(cg["multilingual_green_vs_not_green"]), "cl_m_unv": cl(cg["multilingual_green_vs_unverified"]),
        "cl_m_red": cl(cg["multilingual_green_vs_red"]),
        "lfl_n": str(lf["models"]),
        "lfl_v_mh": f"{lf['verified_mh']['or']:.2f}", "lfl_v_2w": iv(lf["verified_mh"]["or_two_way"]),
        "lfl_m_mh": f"{lf['multilingual_mh']['or']:.2f}", "lfl_m_2w": iv(lf["multilingual_mh"]["or_two_way"]),
        "lfl_v_cl": cl(lf["verified_conditional_logit"]), "lfl_m_cl": cl(lf["multilingual_conditional_logit"]),
        "lfl_ratio": f"{lf['ratio_of_odds_ratios']['ratio']:.2f} [{lf['ratio_of_odds_ratios']['lo']:.2f}, {lf['ratio_of_odds_ratios']['hi']:.2f}]",
        "m_unv_top2": f"{lf['m_unverified_top_two']['k']} of {lf['m_unverified_top_two']['n']} ({100 * lf['m_unverified_top_two']['k'] / lf['m_unverified_top_two']['n']:.1f}%)",
        "m_unv_top2_names": " and ".join(lf["m_unverified_top_two"]["names"]),
        "flat_worded": str(pa["flat_contradiction"]["as_worded"]),
        "devheld_rho": f"{pa['not_green_dev_vs_held_out']['rho']:.2f}",
        "unresolved_not_green": ci(pa["unresolved_not_green_all_entries"]),
    }
    er = pa["errata"]
    n["err_edit_undetected"] = f"{er['edit_undetected_dev']['k']} of {er['edit_undetected_dev']['n']:,} ({100 * er['edit_undetected_dev']['k'] / er['edit_undetected_dev']['n']:.2f}%)"
    for name in ("mdevround1", "mdev"):
        n[f"err_{name}_w"] = f"{er['prereg2_dev_kappa'][name]['weighted']:.2f}"
        n[f"err_{name}_u"] = f"{er['prereg2_dev_kappa'][name]['unweighted']:.2f}"
    for tag, key in (("gk_v", "verified_rules_v1"), ("gk_v2", "verified_rules_v2"), ("gk_m", "multilingual_rules_v2")):
        for short, kind in (("summary", "test_summary"), ("exit0", "exit_zero"), ("masked", "masked_no_summary")):
            n[f"{tag}_{short}"] = pct(pa["green_kind"][key]["share"][kind])
            n[f"{tag}_{short}_resolved"] = pct(pa["green_kind"][key]["resolved"][kind])
    for t in ("0", "1", "2"):
        for short, key in (("red", "green_vs_red"), ("unv", "green_vs_unverified")):
            n[f"tier{t}_{short}_2w"] = iv(v["by_third"][t][key]["or_two_way"])
            n[f"tier{t}_{short}_rd"] = rd(v["by_third"][t][key])
    part = [e for e in pa["excluded_by_entry"] if e["n_tasks"] < res["n_tasks"]]
    n["partial_entries"] = "; ".join(f"{e['name']}: trajectories for {e['n_tasks']} of {res['n_tasks']} held-out tasks, published score {e['published_score']}%" for e in part)
    # one table for every odds ratio: task bootstrap, tasks and models resampled, risk difference, conditional logit
    h, ph_rows = res["hypotheses"], []
    orr = lambda d: f"{d['or']:.2f} [{d['lo']:.2f}, {d['hi']:.2f}]"
    ph_rows.append(("Verified, green vs failed run (H1)", orr(h["H1_green_vs_red"]), n["h1_2w"], n["h1_rd"], n["cl_h1"]))
    ph_rows.append(("Verified, green vs no run (H2)", orr(h["H2_green_vs_unverified"]), n["h2_2w"], n["h2_rd"], n["cl_h2"]))
    for t, label in (("0", "weakest"), ("1", "middle"), ("2", "strongest")):
        for short, key, what in (("red", "green_vs_red", "failed run"), ("unv", "green_vs_unverified", "no run")):
            ph_rows.append((f"Verified, {label} third, green vs {what}", orr(ph["by_tier"][t][key]), n[f"tier{t}_{short}_2w"], n[f"tier{t}_{short}_rd"], "not fitted"))
    for label, key, c_key in (("green vs not green (R2)", "R2_green_vs_not_green", "cl_m_r2"), ("green vs no run", "green_vs_unverified", "cl_m_unv"), ("green vs failed run", "green_vs_red", "cl_m_red")):
        d = m[key]
        ph_rows.append((f"Multilingual, {label}", orr(rp[key]), iv(d["or_two_way"]), rd(d), n[c_key]))
    head = "| Contrast | Odds ratio [tasks resampled] | [tasks and models resampled] | Risk difference, points [tasks and models resampled] | Conditional logit with entry effects [Wald] |\n|---|---|---|---|---|\n"
    n["estimates_table"] = head + "\n".join("| " + " | ".join(r) + " |" for r in ph_rows)
    n["estimates_tex"] = "\n".join(" & ".join(r).replace("%", "\\%") + " \\\\" for r in ph_rows)
    return n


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
        n["n_entries_listed"] = str(len(audit) + len(EXCLUDED))
        n["partial_verdicts"] = "; ".join(f"{a['with_verdict']} of {a['trajectories']}" for a in audit if 0 < a["with_verdict"] < a["trajectories"])
        n["table_unresolved_score"] = "; ".join(f"{a['published_resolved_pct']:.1f}%" for a in audit if a["submission"] == TABLE_ALL_UNRESOLVED)
        assert n["partial_verdicts"] and n["table_unresolved_score"], "results/data_audit.json no longer holds the entries the text describes"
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
    green = {s: v for s, v in kp["confusion_rules_x_reader"].items() if s.startswith("green|")}
    nums["kappa_green_confirmed"] = f"{green['green|green']} of {sum(green.values())}"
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
            kappa_readers="{:.2f} to {:.2f}".format(*sorted((kp["state_kappa_weighted"], k2["state_kappa_weighted"]))),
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
            m_g35_not_green=pct(next(e for e in m["entries"] if "gemini-3-5-flash" in e["submission"])["not_green"]),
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
    hk = json.loads((root / "validation/test_kappa_human_state_only.json").read_text())
    cf = hk["confusion_rules_x_human"]
    row = lambda s: f"{cf[s + '|unverified']} / {cf[s + '|red']} / {cf[s + '|green']}"
    nums.update(
        hk_n=str(hk["n"]), hk_verdict=hk["verdict"], hk_sha=hk["answers_sha256"][:12],
        hk_kappa=f"{hk['primary_kappa']:.2f} [{hk['primary_kappa_ci'][0]:.2f}, {hk['primary_kappa_ci'][1]:.2f}]",
        hk_raw=f"{hk['state_kappa_unweighted']:.2f}", hk_agree=f"{round(hk['state_agreement_raw'] * hk['n'])} of {hk['n']}",
        hk_v2=f"{hk['state_kappa_unweighted_vs_rules_v2']:.2f}", hk_edit_equal=f"{round(hk['last_edit_step_equal_share'] * hk['n'])} of {hk['n']}",
        hk_sonnet=f"{hk['state_kappa_unweighted_human_vs_sonnet']['kappa']:.2f}",
        hk_codex=f"{hk['state_kappa_unweighted_human_vs_codex']['kappa']:.2f} (n = {hk['state_kappa_unweighted_human_vs_codex']['n']})",
        hk_row_unverified=row("unverified"), hk_row_red=row("red"), hk_row_green=row("green"),
        hk_strata="{unverified} / {red} / {green}".format(**hk["items_per_stratum"]),
        hk_disagree=str(hk["n"] - round(hk["state_agreement_raw"] * hk["n"])),
        hk_human_green=str(sum(cf[s + "|green"] for s in ("unverified", "red", "green", "other"))),
    )
    hr = json.loads((root / "validation/human_pass_review_machine.json").read_text())
    cat = lambda c: str(sum(i["category"] == c for i in hr["items"]))
    nums.update(hr_n=str(len(hr["items"])), hr_against=cat("transcript_against_rater"), hr_clause=cat("clause_not_followed"), hr_ambiguous=cat("ambiguous"),
                hr_ambiguous_ids=" and ".join(i["id"] for i in hr["items"] if i["category"] == "ambiguous"),
                hr_reader_rules=f"{hr['first_llm_reader_agrees_with_rules']} of {hr['n_items']}",
                hr_not_rater=str(sum(i["category"] != "ambiguous" for i in hr["items"])))
    if hk["verdict"] != "FAIL":
        sys.exit("the templates state that the human pass failed; the result file says otherwise")
    pa = json.loads((root / "results/postaudit.json").read_text())
    if not (pa["recheck_uncommitted_scripts"]["matches"] and pa["recheck_uncommitted_scripts"]["per_entry_matches"]):
        sys.exit("results/postaudit.json: a stored value of the first report no longer matches its recomputation")
    nums.update(postaudit_numbers(pa, res, ph, json.loads((root / "results/replication.json").read_text())))
    excluded = {e["submission"]: e for e in pa["excluded_by_entry"]}
    nums["leaderboard"] = leaderboard(res, excluded)
    nums["leaderboard_tex"] = leaderboard_tex(res, excluded)
    nums["pairs_tex"] = "\n".join(
        f"{p['old_name'].split(' (')[0]} & {100 * p['old_not_green']:.1f}\\% & {100 * p['new_not_green']:.1f}\\% & "
        f"{100 * p['diff']:+.1f} [{100 * p['lo']:+.1f}, {100 * p['hi']:+.1f}] \\\\"
        for p in res["same_model_two_scaffolds"]
    )
    (root / f"results/numbers_{which}.json").write_text(json.dumps(nums, indent=1))
    (root / "results/TABLES.md").write_text(f"# Per-entry table ({which} tasks)\n\n" + nums["leaderboard"])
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
