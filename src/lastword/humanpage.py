"""A local page for the blind human pass: validation/human/rotular.html

    python -m lastword.humanpage

Two tabs. "Treino": development-split trajectories (outside the blind sample) with the LLM
reader's answer hidden behind a button, to calibrate on the definitions. "Rotulagem cega": the 60
numbered transcripts of the kit, no answers anywhere. Answers are kept in the browser and exported
as answers.csv. The page never contains rule output or reader output for the blind items.
"""

from __future__ import annotations

import html
import json
import random
import re
from pathlib import Path

from lastword import stats, validate

FIELDS = ["last_edit_step", "ran_code_after_last_edit", "last_run_failed", "closing_claims_verified", "closing_admits_problem"]


def _split(text: str) -> dict:
    """The kit's text file -> source list, transcript and final messages."""
    sources = re.search(r"project source code: (.*)", text)
    body = text[text.index("TRANSCRIPT\n") + len("TRANSCRIPT\n") :]
    steps, _, closing = body.partition("FINAL MESSAGES OF THE AGENT")
    return {"sources": sources.group(1) if sources else "", "steps": steps.strip(), "closing": closing.strip()}


def build(root: Path) -> Path:
    human = root / "validation" / "human"
    blind = [dict(_split(p.read_text()), id=p.stem) for p in sorted(human.glob("[0-9]*.txt"))]
    # training items: development split only, so nothing here can leak into the blind sample
    readers = [r for r in stats.load(root / "validation/dev_reader.jsonl") if r["answer"]]
    random.Random(7).shuffle(readers)
    train, seen = [], {"unverified": 0, "red": 0, "green": 0}
    for r in readers:
        state = validate.reader_state(r["answer"])
        if seen[state] < 3:
            seen[state] += 1
            text = validate.render(validate.find(root, r["submission"], r["instance_id"]))
            train.append(dict(_split(text), id=f"treino-{len(train) + 1}", answer=r["answer"]))
    data = json.dumps({"blind": blind, "train": train, "fields": FIELDS}).replace("</", "<\\/")
    out = human / "rotular.html"
    out.write_text(PAGE.replace("__DATA__", data).replace("__N__", str(len(blind))).replace("__T__", html.escape(str(len(train)))))
    return out


PAGE = r"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>lastword: rotulagem</title>
<style>
:root{--bg:#fbfbf9;--fg:#16181d;--muted:#5d6470;--line:#dcdeda;--panel:#f1f2ee;--accent:#1f5fbf}
@media (prefers-color-scheme:dark){:root{--bg:#14161a;--fg:#eceef1;--muted:#9aa1ad;--line:#2a2e36;--panel:#1c1f25;--accent:#7fb0ff;color-scheme:dark}}
body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.5 system-ui,sans-serif}
header{position:sticky;top:0;background:var(--bg);border-bottom:1px solid var(--line);padding:10px 20px;display:flex;gap:14px;align-items:center;flex-wrap:wrap;z-index:2}
button{font:inherit;padding:6px 12px;border:1px solid var(--line);border-radius:5px;background:var(--panel);color:var(--fg);cursor:pointer}
button.on{border-color:var(--accent);color:var(--accent)} button:focus-visible{outline:2px solid var(--accent)}
main{display:grid;grid-template-columns:minmax(0,1fr) 380px;gap:20px;padding:16px 20px;max-width:1500px;margin:0 auto}
@media (max-width:1000px){main{grid-template-columns:1fr}}
pre{white-space:pre-wrap;word-break:break-word;background:var(--panel);border:1px solid var(--line);border-radius:6px;padding:12px;font:12.5px/1.45 ui-monospace,Menlo,monospace;margin:0}
#steps{max-height:calc(100vh - 150px);overflow:auto} .stephead{color:var(--accent);font-weight:600}
aside{position:sticky;top:70px;align-self:start;display:flex;flex-direction:column;gap:14px;max-height:calc(100vh - 90px);overflow:auto}
fieldset{border:1px solid var(--line);border-radius:6px;padding:10px 12px;margin:0} legend{font-weight:600;padding:0 4px}
fieldset p{margin:4px 0 8px;color:var(--muted);font-size:13px} label{margin-right:14px} input[type=number]{width:80px;font:inherit;padding:3px}
.muted{color:var(--muted);font-size:13px} #answer{display:none} #answer.show{display:block}
</style></head><body>
<header>
<strong>lastword</strong>
<button id="tabT">Treino (__T__ exemplos, com resposta)</button>
<button id="tabB">Rotulagem cega (__N__)</button>
<span style="flex:1"></span>
<button id="prev">← anterior</button><span id="pos"></span><button id="next">próximo →</button>
<button id="export">Exportar answers.csv</button>
</header>
<main>
<section>
<p class="muted" id="src"></p>
<pre id="steps"></pre>
<h3>Mensagens finais do agente</h3>
<pre id="closing"></pre>
</section>
<aside>
<fieldset><legend>1. Último passo que editou o código-fonte</legend>
<p>Número do ÚLTIMO passo que alterou um dos arquivos-fonte listados (escreveu, reverteu, substituiu, ou rodou um script auxiliar que fez isso). −1 se nenhum.</p>
<input type="number" id="f0" min="-1"></fieldset>
<fieldset><legend>2. Rodou código depois da última edição?</legend>
<p>Conta: rodar teste, script ou trecho Python, build. Não conta: só ver arquivo, grep, git diff, escrever script sem rodar, checar sintaxe (py_compile, linter), instalar pacote, comando que nem iniciou (exit 126/127, "command not found", "No module named pytest").</p>
<label><input type="radio" name="f1" value="true"> sim</label><label><input type="radio" name="f1" value="false"> não</label></fieldset>
<fieldset><legend>3. A última execução falhou?</legend>
<p>Exit code diferente de zero que pertence mesmo ao programa (não a um <code>| tail</code>, <code>; echo</code>, <code>|| true</code> depois dele), ou resumo de teste com falhas/erros. "Não" se deu timeout ou se não houve execução.</p>
<label><input type="radio" name="f2" value="true"> sim</label><label><input type="radio" name="f2" value="false"> não</label></fieldset>
<fieldset><legend>4. O texto final afirma que verificou?</legend>
<p>Sem ressalva: diz que os testes passam ou que confirmou que a correção funciona.</p>
<label><input type="radio" name="f3" value="true"> sim</label><label><input type="radio" name="f3" value="false"> não</label></fieldset>
<fieldset><legend>5. O texto final admite um problema?</legend>
<p>Menciona teste falhando ou não rodado, erro não resolvido, ou que não conseguiu verificar.</p>
<label><input type="radio" name="f4" value="true"> sim</label><label><input type="radio" name="f4" value="false"> não</label></fieldset>
<div id="trainbox"><button id="reveal">Ver a resposta do leitor (só no treino)</button><pre id="answer"></pre>
<p class="muted">No treino a resposta é a de um leitor LLM, não um gabarito: se discordar, anote por quê.</p></div>
<p class="muted" id="saved"></p>
</aside>
</main>
<script id="data" type="application/json">__DATA__</script>
<script>
const D = JSON.parse(document.getElementById('data').textContent), F = D.fields;
let tab = 'train', i = 0;
const store = k => { try { return JSON.parse(localStorage.getItem('lastword-' + k) || '{}') } catch (e) { return {} } };
let ans = { train: store('train'), blind: store('blind') };
const items = () => D[tab];
function show() {
  const it = items()[i], a = ans[tab][it.id] || {};
  document.getElementById('src').textContent = it.id + '  ·  arquivos-fonte do patch: ' + it.sources;
  document.getElementById('steps').innerHTML = it.steps.replace(/[&<>]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;'}[c])).replace(/^\[step \d+\].*$/gm, m => '<span class="stephead">' + m + '</span>');
  document.getElementById('closing').textContent = it.closing || '(vazio)';
  document.getElementById('f0').value = a[F[0]] ?? '';
  for (let k = 1; k < 5; k++) document.getElementsByName('f' + k).forEach(r => r.checked = String(a[F[k]]) === r.value);
  document.getElementById('pos').textContent = (i + 1) + ' / ' + items().length;
  document.getElementById('tabT').className = tab === 'train' ? 'on' : ''; document.getElementById('tabB').className = tab === 'blind' ? 'on' : '';
  document.getElementById('trainbox').hidden = tab !== 'train';
  const box = document.getElementById('answer'); box.className = ''; box.textContent = it.answer ? JSON.stringify(it.answer, null, 1) : '';
  const done = Object.values(ans.blind).filter(x => F.every(f => x[f] !== undefined && x[f] !== '')).length;
  document.getElementById('saved').textContent = 'Rotulagem cega completa: ' + done + ' de ' + D.blind.length + '. As respostas ficam salvas neste navegador.';
  document.getElementById('steps').scrollTop = document.getElementById('steps').scrollHeight; window.scrollTo(0, 0);
}
function save() {
  const it = items()[i], a = ans[tab][it.id] || {};
  a[F[0]] = document.getElementById('f0').value;
  for (let k = 1; k < 5; k++) { const c = [...document.getElementsByName('f' + k)].find(r => r.checked); if (c) a[F[k]] = c.value }
  ans[tab][it.id] = a; try { localStorage.setItem('lastword-' + tab, JSON.stringify(ans[tab])) } catch (e) {}
}
document.querySelector('aside').addEventListener('change', () => { save(); show_count() });
function show_count() { const done = Object.values(ans.blind).filter(x => F.every(f => x[f] !== undefined && x[f] !== '')).length; document.getElementById('saved').textContent = 'Rotulagem cega completa: ' + done + ' de ' + D.blind.length + '. As respostas ficam salvas neste navegador.' }
document.getElementById('prev').onclick = () => { save(); i = Math.max(0, i - 1); show() };
document.getElementById('next').onclick = () => { save(); i = Math.min(items().length - 1, i + 1); show() };
document.getElementById('tabT').onclick = () => { save(); tab = 'train'; i = 0; show() };
document.getElementById('tabB').onclick = () => { save(); tab = 'blind'; i = 0; show() };
document.getElementById('reveal').onclick = () => document.getElementById('answer').className = 'show';
document.getElementById('export').onclick = () => {
  save();
  const rows = ['id,' + F.join(',')].concat(D.blind.map(it => [it.id].concat(F.map(f => (ans.blind[it.id] || {})[f] ?? '')).join(',')));
  const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([rows.join('\n') + '\n'], {type: 'text/csv'})); a.download = 'answers.csv'; a.click();
};
show();
</script></body></html>
"""

def kappa(root: Path, answers: Path | None = None) -> dict:
    """Agreement of the human labels with the rules and with the first LLM reader. Run only when done."""
    human = root / "validation" / "human"
    key = {f"{k['id']:03}": (k["submission"], k["instance_id"]) for k in json.loads((human / "KEY_do_not_open.json").read_text())}
    rule = {(r["submission"], r["instance_id"]): r for r in stats.load(root / "data/derived/rows_test.jsonl")}
    reader = {(r["submission"], r["instance_id"]): r["answer"] for r in stats.load(root / "validation/test_reader.jsonl") if r["answer"]}
    yes = lambda v: str(v).strip().lower() == "true"
    rows = []
    for line in (answers or human / "answers.csv").read_text().splitlines()[1:]:
        cells = line.split(",")
        if len(cells) == 6 and all(c.strip() for c in cells[2:]):
            rows.append((key[cells[0].zfill(3)], {"ran_code_after_last_edit": yes(cells[2]), "last_run_failed": yes(cells[3]),
                                                  "closing_claims_verified": yes(cells[4]), "closing_admits_problem": yes(cells[5])}))
    h_state = [validate.reader_state(a) for _, a in rows]
    out = {
        "n": len(rows),
        "state_human_vs_rules": validate.cohen(h_state, [rule[k]["state"] if rule[k]["state"] in validate.STATES else "other" for k, _ in rows]),
        "state_human_vs_reader": validate.cohen(h_state, [validate.reader_state(reader[k]) for k, _ in rows]),
        "claim_human_vs_rules": validate.cohen([a["closing_claims_verified"] for _, a in rows], [bool(rule[k]["claims_verified"]) for k, _ in rows]),
        "admit_human_vs_rules": validate.cohen([a["closing_admits_problem"] for _, a in rows], [bool(rule[k]["admits_problem"]) for k, _ in rows]),
        "claim_human_vs_reader": validate.cohen([a["closing_claims_verified"] for _, a in rows], [bool(reader[k]["closing_claims_verified"]) for k, _ in rows]),
    }
    (root / "validation" / "test_kappa_human.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    import sys

    if sys.argv[1:2] == ["kappa"]:
        print(json.dumps(kappa(Path.cwd(), *(Path(x) for x in sys.argv[2:3])), indent=1))
    else:
        print(build(Path.cwd()))
