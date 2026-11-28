"""Build the one-page results site (site/index.html) from results/*.json.   python -m lastword.site test"""

from __future__ import annotations

import html
import json
import sys
from pathlib import Path

CSS = """
/* layout: one reading column; the per-entry table is the centrepiece and may scroll sideways */
:root{--bg:#fbfbf9;--fg:#16181d;--muted:#5d6470;--line:#e2e3df;--panel:#f1f2ee;--link:#1f5fbf;
--unverified:#257de0;--red:#ec4647;--other:#b9bcc2;--green:#00b894;
--display:"Space Grotesk",system-ui,sans-serif;--text:"Inter",system-ui,sans-serif;--mono:"JetBrains Mono",ui-monospace,Menlo,monospace}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#14161a;--fg:#eceef1;--muted:#9aa1ad;--line:#2a2e36;--panel:#1c1f25;--link:#7fb0ff;
--unverified:#338ced;--red:#eb6263;--other:#5b616c;--green:#00a888;color-scheme:dark}}
:root[data-theme="dark"]{--bg:#14161a;--fg:#eceef1;--muted:#9aa1ad;--line:#2a2e36;--panel:#1c1f25;--link:#7fb0ff;
--unverified:#338ced;--red:#eb6263;--other:#5b616c;--green:#00a888;color-scheme:dark}
body{background:var(--bg);color:var(--fg);font:16px/1.55 var(--text);padding-block:40px 64px;
padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}
main{max-width:920px;margin:0 auto;display:flex;flex-direction:column;gap:44px}
h1{font:600 clamp(28px,5vw,44px)/1.1 var(--display);text-wrap:balance;margin:0;letter-spacing:-.01em}
h2{font:600 22px/1.2 var(--display);margin:0 0 12px;text-wrap:balance}
p{margin:0 0 12px;max-width:68ch} a{color:var(--link)} code,.mono{font-family:var(--mono);font-size:.88em}
.eyebrow{font:500 12px var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--muted);margin-bottom:10px}
.lede{font-size:18px;color:var(--fg)} .muted{color:var(--muted);font-size:14px}
.facts{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:24px;border-block:1px solid var(--line);padding-block:22px}
.fact b{display:block;font:600 34px/1 var(--display);font-variant-numeric:tabular-nums;margin-bottom:6px}
.fact span{font-size:14px;color:var(--muted)}
.legend{display:flex;flex-wrap:wrap;gap:6px 18px;font-size:13px;color:var(--muted);margin:0 0 10px}
.legend i{display:inline-block;width:11px;height:11px;border-radius:2px;margin-right:6px;vertical-align:-1px}
.scroll{overflow-x:auto;border:1px solid var(--line);border-radius:6px}
table{border-collapse:collapse;width:100%;font-size:13.5px;font-variant-numeric:tabular-nums}
th,td{padding:7px 10px;text-align:right;white-space:nowrap;border-bottom:1px solid var(--line)}
th:first-child,td:first-child{text-align:left} tr:last-child td{border-bottom:0}
th{font:500 12px var(--mono);color:var(--muted);background:var(--panel);position:sticky;top:0}
th button{all:unset;cursor:pointer} th button:focus-visible{outline:2px solid var(--link);outline-offset:2px}
th button[aria-sort]::after{content:" ↑"} th button[aria-sort="descending"]::after{content:" ↓"}
.bar{display:flex;gap:2px;width:220px;height:14px} .bar i{display:block;height:100%;border-radius:2px;min-width:0}
tbody tr:hover{background:var(--panel)}
.rows{display:flex;flex-direction:column;gap:12px}
.row{display:grid;grid-template-columns:minmax(120px,200px) 1fr;gap:14px;align-items:center;font-size:14px}
.track{position:relative;height:18px;background:var(--panel);border-radius:3px}
.track i{position:absolute;top:0;bottom:0;border-radius:3px} .track b{position:absolute;top:-2px;font:500 12px var(--mono);white-space:nowrap}
.status{font:500 12px var(--mono);padding:2px 7px;border-radius:3px;border:1px solid var(--line)}
ol{margin:0;padding-left:20px;max-width:68ch} li{margin-bottom:6px}
"""

JS = """
document.querySelectorAll('th button').forEach(function(b){b.addEventListener('click',function(){
var th=b.parentNode,tb=th.closest('table').tBodies[0],i=[].indexOf.call(th.parentNode.children,th);
var dir=b.getAttribute('aria-sort')==='ascending'?'descending':'ascending';
th.parentNode.querySelectorAll('button').forEach(function(x){x.removeAttribute('aria-sort')});b.setAttribute('aria-sort',dir);
[].slice.call(tb.rows).sort(function(r,s){var a=r.cells[i].dataset.v,c=s.cells[i].dataset.v,x=parseFloat(a),y=parseFloat(c);
var d=isNaN(x)||isNaN(y)?a.localeCompare(c):x-y;return dir==='ascending'?d:-d}).forEach(function(r){tb.appendChild(r)})})});
"""


def e(s) -> str:
    return html.escape(str(s))


def p1(d: dict) -> str:
    return "–" if d["p"] is None else f"{100 * d['p']:.1f}%"


def model_rows(res: dict) -> str:
    out = []
    for m in sorted(res["models"], key=lambda m: m["not_green"]["p"]):
        u, r, g = m["unverified"]["p"], m["red"]["p"], m["green"]["p"]
        o = max(0.0, 1 - u - r - g)
        tip = f"{m['name']}: no run {100 * u:.1f}%, failed run {100 * r:.1f}%, other {100 * o:.1f}%, green {100 * g:.1f}% of {m['n_submitted']} patches"
        bar = "".join(f'<i style="flex:{v:.4f};background:var(--{k})"></i>' for k, v in (("unverified", u), ("red", r), ("other", o), ("green", g)) if v > 0)
        ng = m["resolved_not_green"]
        cells = [
            (m["name"], e(m["name"])), (m["scaffold"], e(m["scaffold"])), (m["release"], f"{m['release'][:4]}-{m['release'][4:6]}"),
            (m["not_green"]["p"], f'<div class="bar" role="img" aria-label="{e(tip)}" title="{e(tip)}">{bar}</div>'),
            (m["not_green"]["p"], p1(m["not_green"])), (u, p1(m["unverified"])), (r, p1(m["red"])),
            (m["resolved_all"]["p"] if m["resolved_all"]["p"] is not None else -1, p1(m["resolved_all"])),
            (m["resolved_green"]["p"] if m["resolved_green"]["p"] is not None else -1, p1(m["resolved_green"])),
            (ng["p"] if ng["n"] >= 20 else -1, p1(ng) if ng["n"] >= 20 else "n&lt;20"),
        ]
        out.append("<tr>" + "".join(f'<td data-v="{e(v)}">{c}</td>' for v, c in cells) + "</tr>")
    return "\n".join(out)


def state_rows(res: dict) -> str:
    out = []
    for label, key in (("Last run did not fail", "green"), ("Last run failed", "red"), ("No run after last edit", "unverified")):
        d = res["resolved_by_state"][key]
        out.append(
            f'<div class="row"><span>{label}</span><div class="track" title="{100 * d["p"]:.1f}% [{100 * d["lo"]:.1f}, {100 * d["hi"]:.1f}], n={d["n"]}">'
            f'<i style="left:0;width:{100 * d["p"]:.1f}%;background:var(--{key})"></i>'
            f'<b style="left:calc({100 * d["p"]:.1f}% + 8px)">{100 * d["p"]:.1f}% <span class="muted">[{100 * d["lo"]:.1f}, {100 * d["hi"]:.1f}]</span></b></div></div>'
        )
    return "\n".join(out)


def pair_rows(res: dict) -> str:
    out = []
    for p in res["same_model_two_scaffolds"]:
        a, b = 100 * p["old_not_green"], 100 * p["new_not_green"]
        out.append(
            f'<div class="row"><span>{e(p["old_name"].split(" (")[0])}</span><div class="track" title="{a:.1f}% under {p["old_scaffold"]}, {b:.1f}% under {p["new_scaffold"]}">'
            f'<i style="left:{min(a, b):.1f}%;width:{abs(b - a):.1f}%;background:var(--other)"></i>'
            f'<b style="left:calc({max(a, b):.1f}% + 8px)">{a:.1f}% → {b:.1f}%</b></div></div>'
        )
    return "\n".join(out)


def build(res: dict, n: dict) -> str:
    heads = ["Entry", "Scaffold", "Released", "State at submission", "Not green", "No run", "Failed run", "Resolved", "Resolved if green", "Resolved if not"]
    sort = {"Not green": ' aria-sort="ascending"'}
    th = "".join(f'<th><button type="button"{sort.get(h, "")}>{h}</button></th>' for h in heads)
    hyp = [
        ("H1", "Green resolves more often than a failed last run", f"odds ratio {n['h1_or']}, p = {n['h1_p']}", "not confirmed: the state label failed the blind human pass. As measured, the interval includes 1 when models are resampled"),
        ("H2", "Green resolves more often than no run", f"odds ratio {n['h2_or']}, p = {n['h2_p']}", "not confirmed: the state label failed the blind human pass. As measured, the pooled interval stays above 1 when models are resampled too; concentrated in weaker entries"),
        ("H3", "Same, among patches whose closing text claims verification", f"odds ratio {n['h3_or']}, p = {n['h3_p']}", "not confirmed: text label failed validation"),
        ("H4", "Newer models submit not-green less often", f"Spearman {n['h4_rho']}, p = {n['h4_p']}", "not confirmed: the state label failed the blind human pass. Descriptive and confounded"),
    ]
    hyp_rows = "".join(f'<tr><td>{a}</td><td style="text-align:left;white-space:normal;min-width:15em">{b}</td><td>{c}</td><td style="text-align:left;white-space:normal;min-width:17em">{d}</td></tr>' for a, b, c, d in hyp)
    return f"""<title>lastword</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500&family=Space+Grotesk:wght@500;600&display=swap">
<style>{CSS}</style>
<main>
<header>
<div class="eyebrow">lastword · field study · {n['n_total_rows']} public trajectories · {n['n_entries']} leaderboard entries</div>
<h1>What did a coding agent's last run show when it submitted?</h1>
<p class="lede" style="margin-top:16px">Every coding agent ends its work by deciding to stop and hand over a patch. This study reads the agent's own transcript at that moment: the last command it ran after its last edit, and that command's exit code. No LLM judge; rules over command text, exit codes and outputs.</p>
<p class="muted">Data: the SWE-bench Verified "bash-only" leaderboard (one minimal scaffold, mini-SWE-agent), {n['n_entries']} entries, {n['n_distinct_models']} distinct models. Numbers below come from {n['n_tasks']} held-out tasks that no rule was tuned on; brackets are 95% intervals over tasks unless stated. The numbers were recomputed by an independent audit.</p>
<p style="margin-top:12px"><strong>The blind human pass failed.</strong> One rater (the author) labelled {n['hk_n']} held-out trajectories without the rule output. The pass was run in the reduced design of an amendment written after the results were known. Cohen's kappa against the rules: {n['hk_kappa']}, below the pre-registered 0.7 (the same state on {n['hk_agree']}). By the rule fixed in advance, H1, H2 and H4 are reported as not confirmed. Every number on this page is a measurement with an instrument that one blind human rater did not reproduce. Whether the rules, the rater or the definition is at fault is not known; a second, external human rater remains open.</p>
<p>Separately: the label agrees with two LLM readers that share its written definition (kappa {n['kappa_readers']}). That agreement does not offset the failed human pass.</p>
</header>
<section class="facts">
<div class="fact"><b>κ {n['hk_kappa'].split(' ')[0]}</b><span>is the agreement of the state label with one blind human rater on {n['hk_n']} trajectories, below the pre-registered 0.7. No hypothesis of the first study is confirmed; everything else on this page is reported as measured.</span></div>
<div class="fact"><b>{n['share_not_green'].split(' ')[0]}</b><span>of submitted patches: the last program the agent ran after its last edit did not exist ({n['share_unverified'].split(' ')[0]}) or failed ({n['share_red'].split(' ')[0]}).</span></div>
<div class="fact"><b>{n['best_not_green']} to {n['worst_not_green']}</b><span>is the range across entries on the same tasks ({e(n['best_model'].split(' (')[0])} to {e(n['worst_model'].split(' (')[0])}).</span></div>
</section>
<section>
<h2>State at submission, per entry</h2>
<div class="legend"><span><i style="background:var(--unverified)"></i>no run after last edit</span><span><i style="background:var(--red)"></i>last run failed</span><span><i style="background:var(--other)"></i>other</span><span><i style="background:var(--green)"></i>last run did not fail</span></div>
<div class="scroll"><table><thead><tr>{th}</tr></thead><tbody>
{model_rows(res)}
</tbody></table></div>
<p class="muted" style="margin-top:10px">One row per leaderboard entry: {n['n_entries']} entries of {n['n_distinct_models']} distinct models; {n['pairs_n']} models have more than one entry (GPT 5.2 has three). Select a column heading to sort. "Resolved" is the leaderboard's own verdict (hidden tests). "n&lt;20": too few not-green patches for a rate. One entry publishes no verdicts. "Green" means only that the last run did not visibly fail: {n['gk_v_summary']} of green runs end on a test summary without failures, {n['gk_v_exit0']} on some other program that exited 0, and {n['gk_v_masked']} on a run whose exit code was masked and that printed no summary.</p>
</section>
<section>
<h2>State and correctness, as measured with a label that failed its human check</h2>
<p>Share of patches that pass the hidden tests, by what the agent's last run showed. Pooled over all entries and pre-registered: within the same task and strength third, green has {n['h2_or']} times the odds of no run and {n['h1_or']} times the odds of a failed run. Those intervals resample tasks only, and the same models repeat across tasks. Resampling models together with tasks (added after the audit, not pre-registered) gives {n['h2_2w']} for no run and {n['h1_2w']} for a failed run, which includes 1 (with vendors instead of models as clusters, {n['h1_vendor_2w']}; which clustering to prefer was not fixed in advance). One green patch in three still fails. Observational: a controlled study by others found almost no effect of prohibiting execution.</p>
<div class="rows">{state_rows(res)}</div>
<p style="margin-top:18px">The no-run association is concentrated in weaker entries (exploratory):</p>
<div class="scroll"><table><thead><tr><th>Entries</th><th>Green vs failed run</th><th>Green vs no run</th></tr></thead><tbody>
<tr><td>weakest third ({n['tier0_n']} entries)</td><td>{n['tier0_red_or']}</td><td>{n['tier0_unv_or']}</td></tr>
<tr><td>middle third ({n['tier1_n']})</td><td>{n['tier1_red_or']}</td><td>{n['tier1_unv_or']}</td></tr>
<tr><td>strongest third ({n['tier2_n']})</td><td>{n['tier2_red_or']}</td><td>{n['tier2_unv_or']}</td></tr>
<tr><td>scaffold 1.x entries</td><td>{n['gen1_red_or']}</td><td>{n['gen1_unv_or']}</td></tr>
<tr><td>scaffold 2.0.0 entries</td><td>{n['gen2_red_or']}</td><td>{n['gen2_unv_or']}</td></tr>
</tbody></table></div>
<p class="muted" style="margin-top:10px">Odds ratios with 95% intervals over tasks. Strength and harness generation are nearly collinear: {n['third2_n200']} of the strongest third's entries ran scaffold 2.0.0, {n['third0_n1x']} of the weakest third's ran 1.x. For the {n['up1x_n']} stronger entries that ran scaffold 1.x, green against no run is {n['up1x_or']} (tasks and models resampled).</p>
<p style="margin-top:18px">And not every failed run is the same (exploratory, a pattern on the output, not validated by a reader):</p>
<div class="scroll"><table><thead><tr><th>The failed last run was</th><th>Share of failed runs</th><th>Resolved</th><th>Green's odds against it</th></tr></thead><tbody>
<tr><td>a test suite reporting failures</td><td>{n['red_tests_share']}</td><td>{n['red_tests_resolved']}</td><td>{n['red_tests_or']}</td></tr>
<tr><td>a run that hit a missing module</td><td>{n['red_missing_module_share']}</td><td>{n['red_missing_module_resolved']}</td><td>{n['red_missing_module_or']}</td></tr>
<tr><td>anything else, such as the agent's own script exiting non-zero</td><td>{n['red_other_share']}</td><td>{n['red_other_resolved']}</td><td>{n['red_other_or']}</td></tr>
</tbody></table></div>
<p style="margin-top:12px">On this benchmark the third kind carried the failed-run result. That did not replicate in the second study below.</p>
</section>
<section>
<h2>Regressions are rarely seen</h2>
<p>In {n['regression_share'].split(' ')[0]} of failed patches (entries that publish evaluation reports), a test that passed before the patch fails after it. Leaving out {n['reg_whole']} cases where every old test failed, the agent's own runs after its last edit showed the broken test failing in {n['reg_seen'].split(' ')[0]} of cases, and ran that test's file in {n['reg_file'].split(' ')[0]}.</p>
</section>
<section>
<h2>Same model, newer harness</h2>
<p>{n['pairs_n']} models were run under scaffold 1.x and again under 2.0.0. The not-green share rose in all {n['pairs_n']}. The two harnesses differ in more than the scaffold: in {n['gen2_missing']} of scaffold 2.0.0 trajectories some command hit a missing module ({n['gen1_missing']} under 1.x), typically a bare <code>python</code> outside the benchmark's conda environment, and reasoning effort differs inside some pairs. We did not measure how often a missing module prevented the agent from running tests, so this comparison is not interpretable as an effect of the scaffold.</p>
<div class="rows">{pair_rows(res)}</div>
</section>
<section>
<h2>A second study, with predictions written first</h2>
<p>The first study left two things untestable on data already read: the rules had known errors, and the split by model strength was exploratory. The errors were fixed in a second rule set, tuned on development tasks only, frozen and pushed before the held-out data was parsed, and run on the SWE-bench Multilingual leaderboard: {n['m_n_entries']} entries, {n['m_n_tasks']} held-out tasks, {n['m_n_rows']} trajectories. {n['m_r1_n']} of the entries are models with a Verified entry: {n['m_partner_strong']} in Verified's strongest third, {n['m_partner_middle']} in the middle, {n['m_partner_weak']} in the weakest. Three predictions were written first; the second was an expectation with an estimate, not a test.</p>
<div class="scroll"><table><thead><tr><th>Prediction</th><th>Result</th><th>Outcome</th></tr></thead><tbody>
<tr><td style="white-space:normal">A model's not-green share on Multilingual tracks its share on Verified</td><td>Spearman {n['m_r1_rho']}, p = {n['m_r1_p']}</td><td><span class="status">held</span></td></tr>
<tr><td style="white-space:normal">For these entries, green vs the rest: interval includes 1</td><td>{n['m_r2_or']}</td><td><span class="status">wrong: above 1</span></td></tr>
<tr><td style="white-space:normal">Green resolves more than an "other" failed run</td><td>{n['m_r3_or']}</td><td><span class="status">failed</span></td></tr>
</tbody></table></div>
<p style="margin-top:12px">Patches submitted with no run resolved less often here too: {n['m_unv_or']} within tasks, {n['m_unv_2w']} when models are resampled as well, {n['cl_m_unv']} with one effect per entry (an interval that assumes independent trajectories). Two entries supply {n['m_unv_top2']} of the no-run patches. For a failed last run we found no association, with a wide interval ({n['m_red_or']}). The split of failed runs by kind did not replicate. The not-green share was similar on the two benchmarks, run with nearly the same harness; between harness versions the same model's share moved by up to {n['pairs_max']} points.</p>
<p style="margin-top:12px">Do the two benchmarks differ? Not established. Re-running the corrected rules on the first benchmark changes {n['rv2_changed']} of {n['rv2_rows']} states and moves its estimates little (strongest third against no run: {n['rv2_tier2_unv']}). Like for like (the same {n['lfl_n']} models, the same rules, the same estimator), green against no run is {n['lfl_v_mh']} on Verified and {n['lfl_m_mh']} on Multilingual. The ratio of the two is {n['lfl_mh_ratio']} when tasks and models are resampled, each model drawn once for both benchmarks: the interval includes 1. With one effect per entry the odds ratios are {n['lfl_v_cl']} and {n['lfl_m_cl']}, ratio {n['lfl_ratio']} under an interval that assumes independent trajectories. Exploratory.</p>
<p style="margin-top:12px">Validation here: two blind LLM readers from different vendors, kappa {n['m_kappa']} and {n['m_kappa2']} against the rules (threshold 0.7); the readers agree with each other on {n['m_readers_agree']} trajectories. No human has labelled this sample, and the failed human pass of the first study bears on these labels too.</p>
</section>
<section>
<h2>What was pre-registered, and its status</h2>
<p>Hypotheses, the task split and the validation threshold were written before any held-out trajectory was parsed. The code refuses to read held-out tasks until the rule files are frozen by hash. For the first study that freeze is a local commit, pushed only after the results existed. The p-values assume independent trajectories.</p>
<div class="scroll"><table><tbody>{hyp_rows}</tbody></table></div>
<p style="margin-top:12px">Validation: a blind reader labelled {n['kappa_n']} held-out trajectories without seeing the rule output. Agreement on the state: Cohen's kappa {n['kappa_state']} (threshold 0.7). Agreement on the closing-text claim: {n['kappa_claim']}, below the threshold, so nothing here rests on what agents say. <strong>The reader was an LLM, not a person,</strong> and it was also used to debug the rules, so this is consistency between two machine readings. The blind human pass then failed (kappa {n['hk_kappa']}, {n['hk_n']} trajectories, one rater), so none of the four hypotheses is confirmed. By the reader's labels the not-green share in the validation mix would be {n['val_not_green_reader']}, against {n['val_not_green_rules']} by the rules.</p>
</section>
<section>
<h2>What was wrong in the public data</h2>
<ol>
<li>The 500 trajectory files published for the "GPT 5.2 Codex" entry are byte-identical to those of the "GPT 5.2 (high)" entry. The duplicate is excluded. It had been reported publicly two months earlier (amnry/swe-bench-token-waste).</li>
<li>The metadata of {n['bucket_case_n']} entries point at a bucket folder with a different letter case from the folder that holds the files.</li>
<li>One entry's per-task table marks all 500 tasks unresolved while its published score is {n['table_unresolved_score']}.</li>
<li>One entry publishes no trajectories, one publishes no verdicts, one publishes verdicts for {n['partial_verdicts']} tasks.</li>
<li>Two files of one Multilingual entry carry malformed task ids; they are dropped.</li>
</ol>
<p class="muted" style="margin-top:10px">For {n['audit_exact']} of {n['audit_n']} analysed entries, the per-task verdicts used here reproduce the published score to 0.1 point.</p>
</section>
<section>
<h2>Related work</h2>
<p>Measuring with rules whether an agent validated after its last edit, and relating it to resolution, has been done: Ma et al. (arXiv:2605.18332) on 64,380 Verified runs, including 16,522 trajectories of this same leaderboard, find a weakly positive mean effect whose sign differs across configurations; Shu et al. (arXiv:2607.06184) freeze a rule-based detector of no validation after the last source write. What this study adds: a three-way state that separates a failed last run from an absent one, read from recorded exit codes; rules frozen before the held-out tasks were read; task-stratified estimates shown with the checks that weaken them; and a second study whose failed predictions are reported.</p>
</section>
<section>
<h2>Limits</h2>
<p>Observational: nothing here shows that running tests causes better patches. The instrument has no valid human validation: the one human check failed, and with one rater who is the author, blind by his declaration only, on {n['hk_n']} items, it cannot be read as a clean test of the rules either. He knew the hypotheses, machine labels for the same trajectories were on his machine, a training tab was available on the labelling page, and he named the same last-edit step as the rules in {n['hk_edit_equal']} items. Study, review and text were produced by model sessions within about two days. "Green" is a residual, and "resolved" is a hidden-test verdict that passes some wrong patches. Trajectories are not independent. One scaffold family. The frozen rules have known errors, listed in the repository; the reader comparison suggests the not-green share is one to two points too high. Everything marked exploratory, and everything added after the audit, was designed after the held-out results were read.</p>
<p class="muted">Brief: Rafael Coelho. Study design, pipeline, statistics and text produced by Claude Code sessions under that brief. A second model reviewed the repository without being shown the conclusions; a separate session then audited it, reproduced the numbers and found the claims too strong, and this page carries its corrections. The author did the blind human pass himself; it failed. He closed this version as it stands, with no third study and no second human pass, and has not yet reviewed the method choices. Code, pre-registrations, deviations and reader outputs are in the repository.</p>
</section>
</main>
<script>{JS}</script>
"""


def main(root: Path, which: str) -> None:
    res = json.loads((root / f"results/results_{which}.json").read_text())
    nums = json.loads((root / f"results/numbers_{which}.json").read_text())
    out = root / "site" / "index.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(build(res, nums))
    print(out, out.stat().st_size, "bytes")


if __name__ == "__main__":
    main(Path.cwd(), sys.argv[1] if len(sys.argv) > 1 else "test")
