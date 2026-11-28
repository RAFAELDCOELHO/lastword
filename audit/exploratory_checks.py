"""Exploratory checks for the methods review of `lastword`. EXPLORATORY, ON DATA ALREADY READ.
Reads only: data/derived/rows_{dev,test,test_v2,mtest}.jsonl, data/derived/submissions.json, results/replication.json
and checks/final_run_*.jsonl (made by checks/green_evidence.py from already-analysed trajectories).
Writes nothing into the repository. Usage: python checks/exploratory_checks.py > checks/exploratory_checks_output.txt"""
import json, re, warnings
import numpy as np, pandas as pd
from pathlib import Path
from scipy import stats as sst
warnings.filterwarnings('ignore')
R = Path('.')
SUB = ("unverified", "red", "trace_only", "inconclusive", "green", "edit_undetected")
load = lambda n: [json.loads(l) for l in (R / f'data/derived/rows_{n}.jsonl').read_text().splitlines() if l]
pop = lambda rs: pd.DataFrame([r for r in rs if r['state'] in SUB and r['resolved'] is not None])
rows = {n: load(n) for n in ['dev', 'test', 'test_v2', 'mtest']}
meta = json.loads((R / 'data/derived/submissions.json').read_text())
score = {s: float((m.get('info') or {}).get('resolved') or 0) for s, m in meta.items()}
cuts = np.percentile(list(score.values()), [100 / 3, 200 / 3])
tier = {s: int(np.searchsorted(cuts, v, side='right')) for s, v in score.items()}
gen = lambda s: '1.x' if '_mini-v1.' in s else ('2.0.0' if '_mini-v2.0.0' in s else 'later')
df, df2, dm = pop(rows['test']), pop(rows['test_v2']), pop(rows['mtest'])
for d in (df, df2):
    d['tier'] = d.submission.map(tier); d['gen'] = d.submission.map(gen)

def mh(d, ref='unverified', strata=('instance_id',), exposed='green'):
    d = d[d.state.isin([exposed, ref])]
    e = (d.state == exposed).values; y = d.resolved.astype(bool).values
    key = d[list(strata)].astype(str).agg('|'.join, axis=1); su, si = np.unique(key, return_inverse=True)
    A = np.bincount(si, e & y, len(su)); B = np.bincount(si, e & ~y, len(su)); C = np.bincount(si, ~e & y, len(su)); D = np.bincount(si, ~e & ~y, len(su))
    n = A + B + C + D; ok = ((A + B) > 0) & ((C + D) > 0)
    A, B, C, D, n = A[ok], B[ok], C[ok], D[ok], n[ok]
    num, den = A * D / n, B * C / n; n1, n0 = A + B, C + D; w = n1 * n0 / n
    return dict(OR=num.sum() / den.sum(), RD=((A / n1 - C / n0) * w).sum() / w.sum(), strata=int(ok.sum()), contributing=int(((num > 0) | (den > 0)).sum()),
                n_ref=int((~e).sum()), ad=num.sum(), bc=den.sum())

def boot(d, ref='unverified', strata=('instance_id',), B=2000, seed=3, cluster=None):
    """Percentile intervals of the MH OR resampling tasks, entries (or a coarser cluster), and both (pigeonhole)."""
    d = d[d.state.isin(['green', ref])]; e = (d.state == 'green').values; y = d.resolved.astype(bool).values
    key = d[list(strata)].astype(str).agg('|'.join, axis=1); su, si = np.unique(key, return_inverse=True)
    tu, ti = np.unique(d.instance_id, return_inverse=True)
    cl = d.submission if cluster is None else d.submission.map(cluster); eu, ei = np.unique(cl, return_inverse=True)
    rng = np.random.default_rng(seed); res = {'task': [], 'entry': [], 'twoway': []}
    for _ in range(B):
        wt = rng.multinomial(len(tu), np.full(len(tu), 1 / len(tu)))[ti]; we = rng.multinomial(len(eu), np.full(len(eu), 1 / len(eu)))[ei]
        for nm, w in (('task', wt), ('entry', we), ('twoway', wt * we)):
            w = w.astype(float)
            A = np.bincount(si, w * (e & y), len(su)); Bb = np.bincount(si, w * (e & ~y), len(su)); C = np.bincount(si, w * (~e & y), len(su)); D = np.bincount(si, w * (~e & ~y), len(su))
            n = A + Bb + C + D; ok = n > 0; den = (Bb[ok] * C[ok] / n[ok]).sum()
            if den > 0: res[nm].append((A[ok] * D[ok] / n[ok]).sum() / den)
    return {k: [round(float(x), 2) for x in np.percentile(v, [2.5, 97.5])] for k, v in res.items()}

def line(name, d, ref='unverified', strata=('instance_id',), b=True, cluster=None):
    o = mh(d, ref, strata); s = f"{name:58s} OR {o['OR']:.2f}  RD {100 * o['RD']:+.1f}pt  strata {o['strata']} (with mixed outcomes {o['contributing']})  n_ref {o['n_ref']}  ad={o['ad']:.1f} bc={o['bc']:.1f}"
    if b:
        ci = boot(d, ref, strata, cluster=cluster); s += f"  CI task {ci['task']} entry {ci['entry']} two-way {ci['twoway']}"
    print(s)

def irls(X, y, off, ridge=1e-6):
    b = np.zeros(X.shape[1])
    for _ in range(50):
        p = 1 / (1 + np.exp(-np.clip(X @ b + off, -30, 30))); W = p * (1 - p)
        H = (X * W[:, None]).T @ X + ridge * np.eye(X.shape[1]); step = np.linalg.solve(H, X.T @ (y - p) - ridge * b); b += step
        if np.abs(step).max() < 1e-8: break
    return b, np.linalg.inv(H)

def two_stage(d, ref='unverified', min_n=8):
    """Entry as the unit. Per entry: logit(resolved) = a + b*[state==ref] + offset(logit of the task's solve rate among the OTHER entries of d).
    Then random-effects meta-analysis of b (DerSimonian-Laird tau^2, Hartung-Knapp t interval, k-1 df). Reports exp(-b): green vs ref."""
    a = d.copy(); a['y'] = a.resolved.astype(int); tot = a.groupby('instance_id').y.agg(['sum', 'count']); res = []
    for s, x in a.groupby('submission'):
        x = x[x.state.isin(['green', ref])]
        if (x.state == ref).sum() < min_n or (x.state == 'green').sum() < min_n: continue
        t = tot.loc[x.instance_id]; p = (t['sum'].values - x.y.values + 0.5) / (t['count'].values - 1 + 1)
        b, V = irls(np.column_stack([np.ones(len(x)), (x.state == ref).astype(float)]), x.y.values.astype(float), np.log(p / (1 - p)))
        res.append((s, b[1], np.sqrt(V[1, 1]), int((x.state == ref).sum())))
    r = pd.DataFrame(res, columns=['entry', 'b', 'se', 'n_ref']); w = 1 / r.se ** 2; mu = (w * r.b).sum() / w.sum(); Q = (w * (r.b - mu) ** 2).sum(); k = len(r)
    tau2 = max(0, (Q - (k - 1)) / (w.sum() - (w ** 2).sum() / w.sum())); ws = 1 / (r.se ** 2 + tau2); m = (ws * r.b).sum() / ws.sum()
    se = np.sqrt((ws * (r.b - m) ** 2).sum() / ((k - 1) * ws.sum())); tq = sst.t.ppf(0.975, k - 1)
    return dict(k=k, OR=np.exp(-m), lo=np.exp(-(m + tq * se)), hi=np.exp(-(m - tq * se)), tau=np.sqrt(tau2), worse=int((r.b < 0).sum())), r

def ts(name, d, ref='unverified'):
    o, _ = two_stage(d, ref); print(f"{name:58s} k={o['k']:2d} OR {o['OR']:.2f} [{o['lo']:.2f}, {o['hi']:.2f}]  tau {o['tau']:.2f}  entries where {ref} resolves less: {o['worse']}/{o['k']}")

rep = json.loads((R / 'results/replication.json').read_text())
ent = pd.DataFrame(rep['entries'])
PAIRS = {  # Multilingual entry -> Verified entry, as fixed in docs/PREREG2.md / src/lastword/replication.py
 "20260213_mini-v2.0.0a0_claude-4-5-haiku": "20260217_mini-v2.0.0_claude-4-5-haiku-high", "20260213_mini-v2.0.0a0_claude-4-5-opus": "20260217_mini-v2.0.0_claude-4-5-opus-high",
 "20260213_mini-v2.0.0a0_claude-4-5-sonnet": "20260217_mini-v2.0.0_claude-4-5-sonnet-high", "20260213_mini-v2.0.0a0_claude-4-6-opus": "20260217_mini-v2.0.0_claude-4-6-opus",
 "20260213_mini-v2.0.0a0_deepseek-3-2": "20260217_mini-v2.0.0_deepseek-3-2-high", "20260213_mini-v2.0.0a0_gemini-3-flash": "20260217_mini-v2.0.0_gemini-3-flash-high",
 "20260213_mini-v2.0.0a0_gemini-3-pro": "20260226_mini-v2.0.0_gemini-3-pro-high", "20260213_mini-v2.0.0a0_glm-5": "20260217_mini-v2.0.0_glm-5-high",
 "20260213_mini-v2.0.0a0_gpt-5-2-high": "20260217_mini-v2.0.0_gpt-5-2-high", "20260213_mini-v2.0.0a0_gpt-5-mini": "20260217_mini-v2.0.0_gpt-5-mini",
 "20260213_mini-v2.0.0a0_kimi-k2-5": "20260217_mini-v2.0.0_kimi-k2-5-high", "20260216_mini-v2.0.0a0_minimax-2-5": "20260217_mini-v2.0.0_minimax-2-5-high",
 "20260902_mini-v2.4.6_gemini-3-5-flash": "20260901_mini-v2.4.2_gemini-3-5-flash"}
vp, mp = df2[df2.submission.isin(PAIRS.values())], dm[dm.submission.isin(PAIRS)]
def vendor(s):
    n = re.sub(r'^\d+_mini-v[\d.a]+[_-]', '', s).lower()
    for k, v in [('gpt', 'openai'), ('o3', 'openai'), ('o4', 'openai'), ('claude', 'anthropic'), ('sonnet', 'anthropic'), ('opus', 'anthropic'), ('gemini', 'google'), ('qwen', 'alibaba'), ('glm', 'zhipu'), ('kimi', 'moonshot'), ('deepseek', 'deepseek'), ('minimax', 'minimax'), ('devstral', 'mistral')]:
        if k in n: return v
    return n

print('# 1. Reproduction of repo estimates with an independent implementation (point estimates) and three bootstrap schemes')
d1 = df.assign(tier=df.tier.astype(str))
line('V v1 H2 green vs unverified, task x tier', d1, strata=('instance_id', 'tier'))
line('V v1 H1 green vs red, task x tier', d1, 'red', ('instance_id', 'tier'))
line('V v1 strongest third, green vs unverified', df[df.tier == 2]); line('V v1 strongest third, green vs red', df[df.tier == 2], 'red')
line('V v2 strongest third, green vs unverified', df2[df2.tier == 2])
line('M green vs unverified, strata task', dm); line('M green vs red, strata task', dm, 'red')
line('M green vs not-green (R2), strata task', dm.assign(state=np.where(dm.state == 'green', 'green', 'unverified')))
print('V H2 entry-level interval when the cluster is the vendor:', boot(d1, strata=('instance_id', 'tier'), cluster=vendor)['entry'], '| H1:', boot(d1, 'red', ('instance_id', 'tier'), cluster=vendor)['entry'])

print('\n# 2. Who is in the "strongest third" and in the Multilingual set')
e = df.groupby('submission').agg(n=('state', 'size'), unverified=('state', lambda s: (s == 'unverified').sum()), red=('state', lambda s: (s == 'red').sum()), tier=('tier', 'first'), gen=('gen', 'first'))
print('tercile cut points of published score:', cuts.round(2)); print(e.groupby(['tier', 'gen']).agg(entries=('n', 'size'), unverified=('unverified', 'sum'), red=('red', 'sum')).to_string())
print('Verified tier of the 13 paired Verified entries:', sorted(tier[v] for v in PAIRS.values()))
em = dm.groupby('submission').agg(n=('state', 'size'), unverified=('state', lambda s: (s == 'unverified').sum())); em['share'] = (em.unverified / em.n).round(3)
print(em.to_string()); print('share of all Multilingual unverified rows from the 2 entries with most:', round(em.unverified.nlargest(2).sum() / em.unverified.sum(), 3))

print('\n# 3. Like-for-like: same 13 models, same rules v2, same estimator (strata = task)')
line('V v2, 13 paired entries, green vs unverified', vp); line('M, 13 paired entries, green vs unverified', mp)
nm = [s for s in PAIRS if 'gpt-5-mini' not in s]
line('V v2, 12 paired (without GPT 5 mini)', df2[df2.submission.isin([PAIRS[s] for s in nm])]); line('M, 12 paired (without GPT 5 mini)', dm[dm.submission.isin(nm)])
line('M without GPT 5.2 Codex and GPT 5 mini', dm[~dm.submission.str.contains('codex|gpt-5-mini')])

print('\n# 4. Entry as the unit (two-stage model, Hartung-Knapp interval)')
for nme, d in [('M all 14', dm), ('M 13 paired', mp), ('V v2 13 paired', vp), ('V v2 strongest third', df2[df2.tier == 2]), ('V v2 middle third', df2[df2.tier == 1]), ('V v2 weakest third', df2[df2.tier == 0]),
               ('V v2 all', df2), ('V v2 scaffold 1.x', df2[df2.gen == '1.x']), ('V v2 scaffold 2.0.0', df2[df2.gen == '2.0.0']), ('V v2 middle+strong thirds under scaffold 1.x', df2[(df2.tier >= 1) & (df2.gen == '1.x')])]:
    ts(nme, d)
ts('V v2 all, green vs red', df2, 'red'); ts('M all, green vs red', dm, 'red')
line('V v2 middle+strong thirds under scaffold 1.x (MH, task x tier)', df2[(df2.tier >= 1) & (df2.gen == '1.x')].assign(tier=lambda x: x.tier.astype(str)), strata=('instance_id', 'tier'))

print('\n# 5. Saturation: tasks on which every entry of the set has the same outcome')
def sat(lab, d):
    g = d.groupby('instance_id').resolved.mean(); u = d[d.state == 'unverified'].instance_id.map(g)
    print(f"{lab:26s} tasks {len(g)}  all resolved {np.mean(g == 1):.3f}  none resolved {np.mean(g == 0):.3f}  unanimous {np.mean((g == 1) | (g == 0)):.3f}  solve rate in [0.2, 0.8] {np.mean((g >= .2) & (g <= .8)):.3f}  | unverified rows on unanimous tasks {((u == 0) | (u == 1)).mean():.3f}")
sat('V all 40 entries', df2); sat('V strongest third', df2[df2.tier == 2]); sat('V 13 paired', vp); sat('M all 14', dm); sat('M 13 paired', mp)

print('\n# 6. Environment indicator (rules v2 field missing_any_step) and language')
print('share of trajectories with a missing module/command in any step: V 1.x', round(df2[df2.gen == '1.x'].missing_any_step.mean(), 3), '| V 2.0.0', round(df2[df2.gen == '2.0.0'].missing_any_step.mean(), 3), '| M', round(dm.missing_any_step.mean(), 3))
LANG = {'Java': 'apache__druid apache__lucene google__gson javaparser__javaparser projectlombok__lombok reactivex__rxjava', 'Rust': 'astral-sh__ruff burntsushi__ripgrep nushell__nushell sharkdp__bat tokio-rs__axum tokio-rs__tokio uutils__coreutils',
        'JS/TS': 'axios__axios babel__babel facebook__docusaurus immutable-js__immutable-js mrdoob__three.js preactjs__preact vuejs__core', 'PHP': 'briannesbitt__carbon laravel__framework php-cs-fixer__php-cs-fixer phpoffice__phpspreadsheet',
        'Go': 'caddyserver__caddy gin-gonic__gin gohugoio__hugo hashicorp__terraform prometheus__prometheus', 'Ruby': 'faker-ruby__faker fastlane__fastlane fluent__fluentd jekyll__jekyll jordansissel__fpm rubocop__rubocop',
        'C/C++': 'fmtlib__fmt jqlang__jq micropython__micropython nlohmann__json redis__redis valkey-io__valkey'}
r2l = {r: l for l, rs in LANG.items() for r in rs.split()}; dm['lang'] = dm.instance_id.str.rsplit('-', n=1).str[0].map(r2l); assert dm.lang.notna().all()
print(dm.groupby('lang').agg(rows=('state', 'size'), tasks=('instance_id', 'nunique'), unverified=('state', lambda s: (s == 'unverified').sum()), share=('state', lambda s: round((s == 'unverified').mean(), 3)), resolved=('resolved', lambda s: round(s.mean(), 3))).to_string())
for l, x in dm.groupby('lang'): line(f'M {l}', x, b=False)
line('M Java+Rust', dm[dm.lang.isin(['Java', 'Rust'])]); line('M other five language groups', dm[~dm.lang.isin(['Java', 'Rust'])])

print('\n# 7. What the final run of a "green" trajectory shows (from checks/final_run_*.jsonl)')
def gk(r):
    if r.state != 'green': return r.state
    if r.fin_summary_green: return 'green: passing test summary'
    if r.fin_testcmd: return 'green: test command, no summary' + (' (masked)' if r.fin_masked else '')
    return 'green: other program' + (', masked' if r.fin_masked else ', exit 0')
for lab, d, n in [('Verified held-out, rules v2', df2, 'test_v2'), ('Multilingual held-out', dm, 'mtest')]:
    f = pd.DataFrame([json.loads(l) for l in open(f'checks/final_run_{n}.jsonl')]); x = d.merge(f, on=['submission', 'instance_id'], how='left'); x['gk'] = x.apply(gk, axis=1); g = x[x.state == 'green']
    t = g.groupby('gk').agg(n=('resolved', 'size'), resolved=('resolved', lambda s: round(s.mean(), 3))); t['share_of_green'] = (t.n / len(g)).round(3); print(lab, '| green rows', len(g)); print(t.to_string())
    x['s'] = np.where(x.gk == 'green: passing test summary', 'green', np.where(x.state == 'green', 'weak', x.state)); st = ('instance_id', 'tier') if 'tier' in x else ('instance_id',)
    if 'tier' in x: x['tier'] = x.tier.astype(str)
    line('  green with passing test summary vs unverified', x.assign(state=x.s), strata=st, b=False); line('  other green vs unverified', x.assign(state=x.s.replace({'green': 'x', 'weak': 'green'})), strata=st, b=False)
    line('  green with passing summary vs other green', x.assign(state=x.s.replace({'unverified': 'x', 'weak': 'unverified'})), strata=st, b=False)
    if 'gen' in x: print('  share of submitted rows ending on a passing test summary, by scaffold:', x.groupby('gen').apply(lambda q: round((q.gk == 'green: passing test summary').mean(), 3)).to_dict())

print('\n# 8. Split and tiers')
dd = pd.DataFrame([r for r in rows['dev'] if r['resolved'] is not None]); dr = dd.groupby('submission').resolved.mean(); sc = {s: dr.get(s, 0.0) for s in meta}; c = np.percentile(list(sc.values()), [100 / 3, 200 / 3])
td = {s: int(np.searchsorted(c, v, side='right')) for s, v in sc.items()}; df['tier_dev'] = df.submission.map(td).astype(str)
print('entries that change third when thirds come from development-task resolve rates only:', sum(tier[s] != td[s] for s in meta), 'of', len(meta))
line('H2 with development-only thirds', df, strata=('instance_id', 'tier_dev'), b=False); line('H1 with development-only thirds', df, 'red', ('instance_id', 'tier_dev'), b=False); line('strongest third (development-only), green vs unverified', df[df.tier_dev == '2'], b=False)
ng = lambda rs: pd.DataFrame([r for r in rs if r['state'] in SUB]).groupby('submission').apply(lambda g: (g.state != 'green').mean())
j = pd.concat([ng(rows['dev']), ng(rows['test'])], axis=1, keys=['dev', 'test']).dropna(); print('per-entry not-green share, development vs held-out tasks: Spearman', round(sst.spearmanr(j.dev, j.test)[0], 3), 'n', len(j))
print('\n# 9. R1 with the vendor as the unit')
p = ent[ent.verified_not_green.notna()].assign(m=lambda x: x.not_green.map(lambda d: d['p']), v=lambda x: x.submission.map(vendor)); vm = p.groupby('v')[['verified_not_green', 'm']].mean(); s = sst.spearmanr(vm.verified_not_green, vm.m)
print('pairs', len(p), 'Spearman', round(sst.spearmanr(p.verified_not_green, p.m)[0], 3), '| vendor means: n', len(vm), 'Spearman', round(s[0], 3), 'p', round(s[1], 3))
