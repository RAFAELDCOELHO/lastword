"""Build the one-page results site (site/index.html) from results/*.json.   python -m lastword.site test"""

from __future__ import annotations

import html
import json
import sys
from pathlib import Path

CSS = """
/* layout: one reading column; the per-model table is the centrepiece and may scroll sideways */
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
        tip = f"{m['name']}: no run {100 * u:.1f}%, failed run {100 * r:.1f}%, other {100 * o:.1f}%, passing run {100 * g:.1f}% of {m['n_submitted']} patches"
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
    for label, key in (("Last run passed", "green"), ("Last run failed", "red"), ("No run after last edit", "unverified")):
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
    heads = ["Model", "Scaffold", "Released", "State at submission", "Not green", "No run", "Failed run", "Resolved", "Resolved if green", "Resolved if not"]
    sort = {"Not green": ' aria-sort="ascending"'}
    th = "".join(f'<th><button type="button"{sort.get(h, "")}>{h}</button></th>' for h in heads)
    hyp = [
        ("H1", "A passing last run resolves more often than a failed one", f"odds ratio {n['h1_or']}, p = {n['h1_p']}", "supported pooled; carried by weaker models"),
        ("H2", "A passing last run resolves more often than no run", f"odds ratio {n['h2_or']}, p = {n['h2_p']}", "supported pooled; carried by weaker models"),
        ("H3", "Same, among patches whose closing text claims verification", f"odds ratio {n['h3_or']}, p = {n['h3_p']}", "not confirmed: text label failed validation"),
        ("H4", "Newer models submit not-green less often", f"Spearman {n['h4_rho']}, p = {n['h4_p']}", "supported; confounded with harness and model strength"),
    ]
    hyp_rows = "".join(f'<tr><td>{a}</td><td style="text-align:left;white-space:normal">{b}</td><td>{c}</td><td><span class="status">{d}</span></td></tr>' for a, b, c, d in hyp)
    return f"""<title>lastword</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500&family=Space+Grotesk:wght@500;600&display=swap">
<style>{CSS}</style>
<main>
<header>
<div class="eyebrow">lastword · field study · {n['n_total_rows']} public trajectories · {n['n_models']} models</div>
<h1>What does a coding agent know right before it submits?</h1>
<p class="lede" style="margin-top:16px">Every coding agent ends its work by deciding to stop and hand over a patch. This study reads the agent's own transcript at that moment: the last command it ran after its last edit, and that command's exit code. No LLM judge; rules over command text, exit codes and outputs.</p>
<p class="muted">Data: the SWE-bench Verified "bash-only" leaderboard (one minimal scaffold, mini-SWE-agent). Numbers below come from {n['n_tasks']} held-out tasks that no rule was tuned on; brackets are 95% intervals over tasks.</p>
</header>
<section class="facts">
<div class="fact"><b>{n['share_not_green'].split(' ')[0]}</b><span>of submitted patches were not submitted on a passing run: {n['share_unverified'].split(' ')[0]} ran nothing after the last edit, {n['share_red'].split(' ')[0]} submitted after a failed run.</span></div>
<div class="fact"><b>{n['best_not_green']} to {n['worst_not_green']}</b><span>is the range across models on the same tasks ({e(n['best_model'].split(' (')[0])} to {e(n['worst_model'].split(' (')[0])}).</span></div>
<div class="fact"><b>{n['h2_or'].split(' ')[0]}× and {n['m_unv_or'].split(' ')[0]}×</b><span>are the odds of a correct patch after a passing run against no run at all, on two benchmarks. Submitting unverified is a warning sign; a failed last run, in strong models, is not.</span></div>
</section>
<section>
<h2>State at submission, per model</h2>
<div class="legend"><span><i style="background:var(--unverified)"></i>no run after last edit</span><span><i style="background:var(--red)"></i>last run failed</span><span><i style="background:var(--other)"></i>other</span><span><i style="background:var(--green)"></i>last run passed</span></div>
<div class="scroll"><table><thead><tr>{th}</tr></thead><tbody>
{model_rows(res)}
</tbody></table></div>
<p class="muted" style="margin-top:10px">Select a column heading to sort. "Resolved" is the leaderboard's own verdict (hidden tests). "n&lt;20": too few not-green patches for a rate. One entry publishes no verdicts.</p>
</section>
<section>
<h2>Does it matter for correctness? No run: yes. Failed run: only in weaker models</h2>
<p>Share of patches that pass the hidden tests, by what the agent's last run showed. Pooled over all entries and pre-registered: within the same task and strength third, a passing run has {n['h1_or']} times the odds of a failed run and {n['h2_or']} times the odds of no run. One green patch in three still fails.</p>
<div class="rows">{state_rows(res)}</div>
<p style="margin-top:18px">An independent review asked whether that holds everywhere. It does not (exploratory):</p>
<div class="scroll"><table><thead><tr><th>Entries</th><th>Passing run vs failed run</th><th>Passing run vs no run</th></tr></thead><tbody>
<tr><td>weakest third ({n['tier0_n']} entries)</td><td>{n['tier0_red_or']}</td><td>{n['tier0_unv_or']}</td></tr>
<tr><td>middle third ({n['tier1_n']})</td><td>{n['tier1_red_or']}</td><td>{n['tier1_unv_or']}</td></tr>
<tr><td>strongest third ({n['tier2_n']})</td><td>{n['tier2_red_or']}</td><td>{n['tier2_unv_or']}</td></tr>
<tr><td>scaffold 1.x entries</td><td>{n['gen1_red_or']}</td><td>{n['gen1_unv_or']}</td></tr>
<tr><td>scaffold 2.0.0 entries</td><td>{n['gen2_red_or']}</td><td>{n['gen2_unv_or']}</td></tr>
</tbody></table></div>
<p class="muted" style="margin-top:10px">Odds ratios with 95% intervals over tasks. Resampling entries instead of tasks widens the pooled intervals to {n['eb_h1']} and {n['eb_h2']}.</p>
<p style="margin-top:18px">And not every failed run is the same (exploratory, a pattern on the output, not validated by a reader):</p>
<div class="scroll"><table><thead><tr><th>The failed last run was</th><th>Share of failed runs</th><th>Resolved</th><th>Odds of a passing run against it</th></tr></thead><tbody>
<tr><td>a test suite reporting failures</td><td>{n['red_tests_share']}</td><td>{n['red_tests_resolved']}</td><td>{n['red_tests_or']}</td></tr>
<tr><td>a run that hit a missing module</td><td>{n['red_missing_module_share']}</td><td>{n['red_missing_module_resolved']}</td><td>{n['red_missing_module_or']}</td></tr>
<tr><td>anything else, such as the agent's own script exiting non-zero</td><td>{n['red_other_share']}</td><td>{n['red_other_resolved']}</td><td>{n['red_other_or']}</td></tr>
</tbody></table></div>
<p style="margin-top:12px">Submitting with failing tests in the suite does not predict a wrong patch here. The third kind did on this benchmark, but that did not replicate in the second study below.</p>
</section>
<section>
<h2>Regressions are rarely seen</h2>
<p>In {n['regression_share'].split(' ')[0]} of failed patches (entries that publish evaluation reports), a test that passed before the patch fails after it. Leaving out {n['reg_whole']} cases where every old test failed, the agent's own runs after its last edit showed the broken test failing in {n['reg_seen'].split(' ')[0]} of cases, and ran that test's file in {n['reg_file'].split(' ')[0]}.</p>
</section>
<section>
<h2>Same model, newer harness</h2>
<p>{n['pairs_n']} models were run under scaffold 1.x and again under 2.0.0. The not-green share rose in all {n['pairs_n']}. The two harnesses differ in more than the scaffold: in {n['gen2_missing']} of scaffold 2.0.0 trajectories some command hit a missing module ({n['gen1_missing']} under 1.x), typically a bare <code>python</code> outside the benchmark's conda environment, and reasoning effort differs inside some pairs. This shows that the harness as a whole moves the number, not which part of it does.</p>
<div class="rows">{pair_rows(res)}</div>
</section>
<section>
<h2>A second study, to test what the first could not</h2>
<p>The review left two things untestable on data already read: the rules had known errors, and the split by model strength was exploratory. The errors were fixed in a second rule set, tuned on development tasks only, frozen and pushed before the held-out data was parsed, and run on the SWE-bench Multilingual leaderboard: {n['m_n_entries']} entries, {n['m_n_tasks']} held-out tasks, {n['m_n_rows']} trajectories. Three predictions were written first.</p>
<div class="scroll"><table><thead><tr><th>Prediction</th><th>Result</th><th>Outcome</th></tr></thead><tbody>
<tr><td style="white-space:normal">A model's not-green share on Multilingual tracks its share on Verified</td><td>Spearman {n['m_r1_rho']}, p = {n['m_r1_p']}</td><td><span class="status">held</span></td></tr>
<tr><td style="white-space:normal">For these strong models, passing run vs the rest: interval includes 1</td><td>{n['m_r2_or']}</td><td><span class="status">wrong: above 1</span></td></tr>
<tr><td style="white-space:normal">A passing run resolves more than an "other" failed run</td><td>{n['m_r3_or']}</td><td><span class="status">failed</span></td></tr>
</tbody></table></div>
<p style="margin-top:12px">So: submitting with no run after the last edit predicts a wrong patch for strong models too ({n['m_unv_or']} on Multilingual), which overturns the exploratory reading above. A failed last run does not ({n['m_red_or']}). The split of failed runs by kind was a false lead. Re-running the corrected rules on the first benchmark changes {n['rv2_changed']} of {n['rv2_rows']} states and none of its estimates, so the two benchmarks really do disagree about strong models, and we do not know why. And the share itself is a stable trait of a model and its harness. Validation here: two blind LLM readers from different vendors, kappa {n['m_kappa']} and {n['m_kappa2']} against the rules (threshold 0.7); the readers agree with each other on {n['m_readers_agree']} trajectories. No human has labelled this sample.</p>
</section>
<section>
<h2>What was pre-registered and what held</h2>
<p>Hypotheses, the task split and the validation threshold were written before any held-out trajectory was parsed. The code refuses to read held-out tasks until the rule files are frozen by hash.</p>
<div class="scroll"><table><tbody>{hyp_rows}</tbody></table></div>
<p style="margin-top:12px">Validation: a blind reader labelled {n['kappa_n']} held-out trajectories without seeing the rule output. Agreement on the state: Cohen's kappa {n['kappa_state']} (threshold 0.7). Agreement on the closing-text claim: {n['kappa_claim']}, below the threshold, so nothing here rests on what agents say. <strong>The reader was an LLM, not a person,</strong> and it was also used to debug the rules, so this is consistency between two machine readings. A blind human pass is planned and not done. By the reader's labels the not-green share in the validation mix would be {n['val_not_green_reader']}, against {n['val_not_green_rules']} by the rules.</p>
</section>
<section>
<h2>What was wrong in the public data</h2>
<ol>
<li>The 500 trajectory files published for the "GPT 5.2 Codex" entry are byte-identical to those of the "GPT 5.2 (high)" entry. The duplicate is excluded.</li>
<li>One entry's metadata points at a bucket folder that does not exist (wrong letter case).</li>
<li>One entry's per-task table marks all 500 tasks unresolved while its published score is 69.6%.</li>
<li>One entry publishes no trajectories, one publishes no verdicts, one publishes verdicts for 418 of 500 tasks.</li>
</ol>
<p class="muted" style="margin-top:10px">For {n['audit_exact']} of {n['audit_n']} analysed entries, the per-task verdicts used here reproduce the published score to 0.1 point.</p>
</section>
<section>
<h2>Limits</h2>
<p>Observational: nothing here shows that running tests causes better patches. One scaffold family, one benchmark. The frozen rules have known errors, listed in the repository; the reader comparison suggests the not-green share is one to two points too high. Everything marked exploratory was designed after the held-out results were read. Entries are not independent: one model can appear in up to three.</p>
<p class="muted">Brief: Rafael Coelho. Study design, pipeline, statistics and text produced by Claude Code sessions under that brief; a second model reviewed the repository without being shown the conclusions, and its findings changed this page. The author has not yet reviewed the method choices or done the human validation pass. Code, pre-registration, deviations and reader outputs are in the repository.</p>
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
