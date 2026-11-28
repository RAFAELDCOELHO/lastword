#!/usr/bin/env python
"""Independent recomputation of the `lastword` study numbers.

Written from the definitions in docs/PREREG.md, PREREG2.md, RULES.md, DEVIATIONS.md and the
paper text. Imports NOTHING from src/lastword. Reads only data/derived/*.jsonl,
data/derived/submissions*.json and validation/*.jsonl of the repository (read-only) and writes
`recomputed.json` (same nesting as the repo's results/*.json where possible) into the current
working directory.

Usage:  python reproduce_independent.py [REPO] [--seeds K] [--fe-boot B]
  --seeds K    additionally rerun every bootstrap with K other seeds and store the standard
               deviation of each interval endpoint (Monte Carlo noise of a 5000-draw percentile).
  --fe-boot B  task-bootstrap draws for the fixed-effects logistic models (default 0 = point only).
"""
import json, sys, argparse, itertools, math
import numpy as np, pandas as pd
from scipy import stats as sps

SEED = 20261127
B = 5000
NPERM = 200_000
SUB_STATES = ['unverified', 'red', 'green', 'trace_only', 'inconclusive', 'edit_undetected']
THREE = ['unverified', 'red', 'green']

# ----------------------------------------------------------------------------- loading
def load_rows(repo, name):
    return pd.read_json(f'{repo}/data/derived/{name}.jsonl', lines=True)

def load_meta(repo, fn):
    s = json.load(open(f'{repo}/data/derived/{fn}'))
    return pd.DataFrame([{'submission': k, 'name': v['info']['name'],
                          'release': v['info'].get('model_release_date'),
                          'resolved_pub': v['info'].get('resolved'),
                          'ver': str(v['info'].get('mini-swe-agent_version'))} for k, v in s.items()])

def prep(df, meta):
    df = df.copy().reset_index(drop=True)
    df['sub_ok'] = df.state.isin(SUB_STATES)                 # submitted with a source patch
    df['pop'] = df.sub_ok & df.resolved.notna()              # ... and a verdict
    df['res'] = df.resolved.fillna(0).astype(int)
    q1, q2 = np.quantile(meta.resolved_pub, [1/3, 2/3])      # terciles of the published score
    tier = meta.set_index('submission').resolved_pub.map(lambda x: 0 if x <= q1 else (1 if x <= q2 else 2))
    df['tier'] = df.submission.map(tier).astype(int)
    ver = meta.set_index('submission').ver
    df['gen'] = df.submission.map(lambda s: '1.x' if ver[s].startswith('1.') else
                                  ('2.0.0' if ver[s].startswith('2.0.0') else 'later'))
    return df

# ----------------------------------------------------------------------------- bootstrap
class Boot:
    """Multiplicity matrix of a with-replacement resample of `units` (B x n)."""
    def __init__(self, units, seed, B=B):
        self.units = list(units); n = len(self.units); self.seed = seed; self.B = B
        rng = np.random.default_rng(seed)
        idx = rng.integers(0, n, size=(B, n))
        W = np.zeros((B, n), dtype=np.float32)
        rows = np.repeat(np.arange(B), n)
        np.add.at(W, (rows, idx.ravel()), 1.0)
        self.W = W.astype(np.float64)
        self.pos = {u: i for i, u in enumerate(self.units)}
    def codes(self, series):
        return series.map(self.pos).values

SCHEME = 'present'
# Two readings of "resampling tasks" (docs/PREREG.md):
#   'all'     : draw 393 of the 393 held-out tasks; a task without rows for a quantity adds nothing
#               (my first reading; denominators of sparse quantities vary between draws)
#   'present' : draw n of the n tasks that occur in the row set handed to the estimator
#               (what the repo does - found in stats.py `ratio` / `mantel_haenszel` after interval
#               endpoints of per-entry quantities fell outside Monte Carlo noise)
_BOOT_CACHE = {}
def units_boot(boot, present):
    """Weights and position map for the units of one quantity under the active scheme."""
    if SCHEME == 'all':
        return boot.W, boot.pos, len(boot.units)
    present = sorted(present); n = len(present)
    key = (boot.seed, boot.B, n)
    if key not in _BOOT_CACHE:
        _BOOT_CACHE[key] = Boot(range(n), boot.seed, boot.B).W
    return _BOOT_CACHE[key], {u: i for i, u in enumerate(present)}, n

def pct(d):
    d = d[np.isfinite(d)]
    return [float(x) for x in np.percentile(d, [2.5, 97.5])]

def share(df, num, den, boot, unit='instance_id', rows=None):
    """k/n as a ratio of sums; interval resamples `unit`. `rows`: the row set whose units are
    resampled under SCHEME 'present' (default: the denominator rows)."""
    rows = den if rows is None else rows
    num = (num & den).values; den = den.values
    W, pos, n_u = units_boot(boot, set(df[unit].values[rows.values]))
    codes = df[unit].map(pos).values
    k = np.bincount(codes[num].astype(int), minlength=n_u).astype(float)
    n = np.bincount(codes[den].astype(int), minlength=n_u).astype(float)
    if n.sum() == 0:
        return {'k': 0, 'n': 0, 'p': float('nan'), 'lo': float('nan'), 'hi': float('nan')}
    with np.errstate(invalid='ignore', divide='ignore'):
        d = (W @ k) / (W @ n)
    lo, hi = pct(d)
    return {'k': int(k.sum()), 'n': int(n.sum()), 'p': float(k.sum() / n.sum()), 'lo': lo, 'hi': hi}

# ----------------------------------------------------------------------------- Mantel-Haenszel
def cells(df, exposed, reference, strata_cols):
    """Per-row stratum code and 2x2 cell (0=a exp&res, 1=b exp&unres, 2=c ref&res, 3=d ref&unres)."""
    m = (exposed | reference).values
    d = df.loc[m]
    key = d[strata_cols].astype(str).agg('|'.join, axis=1) if len(strata_cols) > 1 else d[strata_cols[0]].astype(str)
    s_codes, s_uniques = pd.factorize(key)
    e = exposed.values[m]
    cell = np.where(e, np.where(d.res.values == 1, 0, 1), np.where(d.res.values == 1, 2, 3))
    return d, s_codes, len(s_uniques), cell

def mh_from_counts(a, b, c, d):
    """a,b,c,d arrays (..., S). Returns OR."""
    n = a + b + c + d
    with np.errstate(invalid='ignore', divide='ignore'):
        num = np.where(n > 0, a * d / n, 0.0).sum(-1); den = np.where(n > 0, b * c / n, 0.0).sum(-1)
        return num / den

def cmh(a, b, c, d):
    n = a + b + c + d
    m = n > 1
    a, b, c, d, n = a[m], b[m], c[m], d[m], n[m]
    E = (a + b) * (a + c) / n
    V = (a + b) * (c + d) * (a + c) * (b + d) / (n * n * (n - 1))
    diff = (a - E).sum(); Vs = V.sum()
    if Vs <= 0:
        return {'cmh_p': 1.0, 'cmh_p_uncorrected': 1.0, 'p_one_sided': 1.0}
    chi_c = (abs(diff) - 0.5) ** 2 / Vs          # with continuity correction (Mantel-Haenszel 1959)
    chi_u = diff ** 2 / Vs                       # without (Cochran 1954)
    p_c = float(sps.chi2.sf(chi_c, 1)); p_u = float(sps.chi2.sf(chi_u, 1))
    one = p_c / 2 if diff > 0 else 1 - p_c / 2   # one-sided, direction OR > 1
    return {'cmh_p': p_c, 'cmh_p_uncorrected': p_u, 'p_one_sided': float(one)}

def mh(df, exposed, reference, strata_cols, tboot=None, eboot=None):
    d, s, S, cell = cells(df, exposed, reference, strata_cols)
    cnt = np.zeros((4, S)); np.add.at(cnt, (cell, s), 1.0)
    a, b, c, dd = cnt
    out = {'or': float(mh_from_counts(a, b, c, dd)) if (b * c).sum() > 0 else None}
    out.update(cmh(a, b, c, dd))
    out['strata'] = int(((a + b > 0) & (c + dd > 0)).sum())      # strata holding both groups
    out['n_exposed'] = int(exposed.sum()); out['n_reference'] = int(reference.sum())
    if tboot is not None:
        # every stratum lies inside one task: resampling tasks reweights per-task sums
        n = a + b + c + dd
        W, pos, n_u = units_boot(tboot, set(d.instance_id.values))
        t_of_s = np.zeros(S, dtype=int); t_of_s[s] = d.instance_id.map(pos).values
        num = np.bincount(t_of_s, weights=a * dd / n, minlength=n_u)
        den = np.bincount(t_of_s, weights=b * c / n, minlength=n_u)
        with np.errstate(invalid='ignore', divide='ignore'):
            r = (W @ num) / (W @ den)
        out['lo'], out['hi'] = pct(r) if (b * c).sum() > 0 else (float('nan'), float('nan'))
    if eboot is not None:
        # resample entries: each drawn copy contributes its rows to the same strata
        W, pos, E = units_boot(eboot, set(d.submission.values))
        e = d.submission.map(pos).values
        ec = np.zeros((4, E, S)); np.add.at(ec, (cell, e, s), 1.0)
        tot = [W @ ec[i] for i in range(4)]
        r = mh_from_counts(*tot)
        out['entry_bootstrap'] = pct(r)
    return out

# ----------------------------------------------------------------------------- Spearman
def spearman(x, y):
    rx = sps.rankdata(x); ry = sps.rankdata(y)
    return float(np.corrcoef(rx, ry)[0, 1])

def spearman_perm(x, y, seed, sided='two', nperm=NPERM):
    rx = sps.rankdata(x); ry = sps.rankdata(y)
    rx = (rx - rx.mean()) / rx.std(); ry = (ry - ry.mean()) / ry.std()
    n = len(rx); obs = float(rx @ ry / n)
    rng = np.random.default_rng(seed)
    cnt = 0; chunk = 20000
    for _ in range(nperm // chunk):
        P = rng.permuted(np.tile(ry, (chunk, 1)), axis=1)
        r = P @ rx / n
        if sided == 'two': cnt += int((np.abs(r) >= abs(obs) - 1e-12).sum())
        else: cnt += int((r >= obs - 1e-12).sum())
    return {'rho': obs, 'p': (cnt + 1) / (nperm + 1), 'n': n, 'nperm': nperm}

def holm(pd_):
    """dict name->p ; returns dict name->adjusted p"""
    names = sorted(pd_, key=lambda k: pd_[k]); m = len(names); adj = {}; run = 0.0
    for i, k in enumerate(names):
        run = max(run, min(1.0, (m - i) * pd_[k])); adj[k] = run
    return adj

# ----------------------------------------------------------------------------- logistic with fixed effects
def fe_logit(df, exposed, reference, w_task=None, ridge=0.0):
    """logit(resolved) = b*exposed + entry effect + task effect, unconditional ML.
    Tasks (and entries) whose outcome is constant carry no information and are dropped."""
    m = (exposed | reference).values
    d = df.loc[m, ['instance_id', 'submission', 'res']].copy(); d['x'] = exposed.values[m].astype(float)
    if w_task is not None:
        d['w'] = d.instance_id.map(w_task).fillna(0.0)
        d = d[d.w > 0]
    else:
        d['w'] = 1.0
    while True:
        gt = d.groupby('instance_id').res.agg(['min', 'max']); keep_t = gt.index[gt['min'] != gt['max']]
        d2 = d[d.instance_id.isin(keep_t)]
        ge = d2.groupby('submission').res.agg(['min', 'max']); keep_e = ge.index[ge['min'] != ge['max']]
        d2 = d2[d2.submission.isin(keep_e)]
        if len(d2) == len(d): break
        d = d2
    tc, tu = pd.factorize(d.instance_id); ec, eu = pd.factorize(d.submission)
    n = len(d); p = 1 + len(tu) + len(eu) - 1
    X = np.zeros((n, p)); X[:, 0] = d.x.values
    X[np.arange(n), 1 + tc] = 1.0
    me = ec > 0; X[np.arange(n)[me], 1 + len(tu) + ec[me] - 1] = 1.0
    y = d.res.values.astype(float); w = d.w.values
    beta = np.zeros(p)
    for it in range(60):
        eta = np.clip(X @ beta, -30, 30); mu = 1 / (1 + np.exp(-eta))
        g = X.T @ (w * (y - mu)) - ridge * beta; H = (X * (w * mu * (1 - mu))[:, None]).T @ X
        step = np.linalg.solve(H + max(ridge, 1e-9) * np.eye(p), g)
        beta = beta + step
        if np.max(np.abs(step)) < 1e-8: break
    return {'or': float(np.exp(beta[0])), 'n': int(n), 'tasks': int(len(tu)), 'entries': int(len(eu))}

def fe_boot(df, exposed, reference, tboot, nb, block=200):
    """Task bootstrap of the fixed-effects odds ratio (ML fit). Also returns the spread of the
    interval endpoints across disjoint blocks of `block` draws (the repo used 200 draws)."""
    out = []
    for b in range(nb):
        w = dict(zip(tboot.units, tboot.W[b]))
        try: out.append(fe_logit(df, exposed, reference, w)['or'])
        except Exception: out.append(np.nan)
    out = np.array(out); lo, hi = pct(out)
    blocks = [pct(out[i:i + block]) for i in range(0, nb - block + 1, block)]
    sd = np.std(np.array(blocks), axis=0, ddof=1) if len(blocks) > 1 else [float('nan')] * 2
    return {'lo': lo, 'hi': hi, 'draws': int(nb), 'failed_fits': int(np.isnan(out).sum()),
            'sd_of_endpoints_at_%d_draws' % block: [float(sd[0]), float(sd[1])]}

# ----------------------------------------------------------------------------- kappa
def kappa_from_table(Tab):
    Tab = np.asarray(Tab, float); N = Tab.sum()
    po = np.trace(Tab) / N; pe = (Tab.sum(0) * Tab.sum(1)).sum() / N ** 2
    return float((po - pe) / (1 - pe)) if pe < 1 else float('nan')

def kappa(a, b, cats, w=None):
    w = np.ones(len(a)) if w is None else np.asarray(w, float)
    ia = np.array([cats.index(x) for x in a]); ib = np.array([cats.index(x) for x in b])
    Tab = np.zeros((len(cats), len(cats))); np.add.at(Tab, (ia, ib), w)
    return kappa_from_table(Tab)

def kappa_boot(a, b, cats, w, seed, nb=B):
    rng = np.random.default_rng(seed); n = len(a)
    ia = np.array([cats.index(x) for x in a]); ib = np.array([cats.index(x) for x in b]); w = np.asarray(w, float)
    out = np.empty(nb)
    for i in range(nb):
        j = rng.integers(0, n, n)
        Tab = np.zeros((len(cats), len(cats))); np.add.at(Tab, (ia[j], ib[j]), w[j])
        out[i] = kappa_from_table(Tab)
    return pct(out)

def reader_state(ans):
    if not ans.get('ran_code_after_last_edit'): return 'unverified'
    return 'red' if ans.get('last_run_failed') else 'green'

def kappa_block(repo, sample_fn, reader_fn, rows, seed):
    """rows: prepared derived rows of the split (state, claim labels by the rules)."""
    key = rows.set_index(['submission', 'instance_id'])
    recs = [json.loads(l) for l in open(f'{repo}/validation/{reader_fn}')]
    recs = [r for r in recs if isinstance(r.get('answer'), dict) and 'ran_code_after_last_edit' in r['answer']]
    rule_state, rd_state, rule_claim, rd_claim, rule_adm, rd_adm, strat, subm = [], [], [], [], [], [], [], []
    for r in recs:
        row = key.loc[(r['submission'], r['instance_id'])]
        rule_state.append(row.state); rd_state.append(reader_state(r['answer']))
        rule_claim.append(bool(row.claims_verified)); rd_claim.append(bool(r['answer'].get('closing_claims_verified')))
        rule_adm.append(bool(row.admits_problem)); rd_adm.append(bool(r['answer'].get('closing_admits_problem')))
        strat.append(r['stratum']); subm.append(r['submission'])
    n = len(recs)
    # weights: share of the stratum in the population (patches with a verdict) / share in the sample
    popn = rows[rows['pop'] & rows.state.isin(THREE)].state.value_counts()
    cnt = pd.Series(strat).value_counts()
    w = np.array([(popn[s] / popn.sum()) / (cnt[s] / n) for s in strat])
    cats = THREE + ['other']; rs = [s if s in THREE else 'other' for s in rule_state]
    out = {'n': n,
           'state_kappa_weighted': kappa(rs, rd_state, cats, w),
           'state_kappa_ci': kappa_boot(rs, rd_state, cats, w, seed),
           'state_kappa_raw': kappa(rs, rd_state, cats),
           'state_agreement_raw': float(np.mean([x == y for x, y in zip(rs, rd_state)])),
           'claim_kappa_weighted': kappa(rule_claim, rd_claim, [False, True], w),
           'claim_kappa_ci': kappa_boot(rule_claim, rd_claim, [False, True], w, seed),
           'claim_kappa_raw': kappa(rule_claim, rd_claim, [False, True]),
           'claim_agreement_raw': float(np.mean([x == y for x, y in zip(rule_claim, rd_claim)])),
           'admit_kappa_weighted': kappa(rule_adm, rd_adm, [False, True], w),
           'admit_kappa_raw': kappa(rule_adm, rd_adm, [False, True]),
           'confusion_rules_x_reader': {f'{x}|{y}': int(sum(1 for p, q in zip(rs, rd_state) if p == x and q == y))
                                        for x in cats for y in THREE},
           'admit_in_red': {'n': int(sum(s == 'red' for s in strat)),
                            'rules': int(sum(a for a, s in zip(rule_adm, strat) if s == 'red')),
                            'reader': int(sum(a for a, s in zip(rd_adm, strat) if s == 'red'))},
           'not_green_by_rules': float(sum(wi for wi, s in zip(w, rs) if s != 'green') / w.sum()),
           'not_green_by_reader': float(sum(wi for wi, s in zip(w, rd_state) if s != 'green') / w.sum()),
           'stratum_matches_rule_state': bool(all(a == b for a, b in zip(strat, rule_state))),
           'by_scaffold': {}}
    for tag in ['_mini-v1.', '_mini-v2.']:
        idx = [i for i, s in enumerate(subm) if tag in s]
        if idx:
            out['by_scaffold'][tag] = {'n': len(idx),
                                       'agreement': float(np.mean([rs[i] == rd_state[i] for i in idx])),
                                       'kappa_raw': kappa([rs[i] for i in idx], [rd_state[i] for i in idx], cats)}
    return out, {(r['submission'], r['instance_id']): r['answer'] for r in recs}

# ----------------------------------------------------------------------------- analyses
def verified_block(T, meta, seed, pairs, nperm=NPERM, B_entry=B):
    tasks = sorted(T.instance_id.unique()); entries = sorted(T.submission.unique())
    tb = Boot(tasks, seed); eb = Boot(entries, seed, B_entry)
    sub = T.sub_ok; pop = T['pop']; st = T.state
    S = ['instance_id', 'tier']
    out = {'n_rows': len(T), 'n_tasks': len(tasks), 'n_models': len(entries),
           'funnel': {k: int(v) for k, v in sorted(st.value_counts().items())},
           'no_verdict': int(T.resolved.isna().sum()), 'n_submitted': int(sub.sum()), 'n_population': int(pop.sum())}
    out['share'] = {s: share(T, st == s, sub, tb) for s in SUB_STATES}
    out['share_not_green'] = share(T, st != 'green', sub, tb)
    out['share_residual'] = share(T, st.isin(['trace_only', 'inconclusive', 'edit_undetected']), sub, tb)
    has_run = sub & st.isin(['green', 'red', 'trace_only', 'inconclusive'])
    out['masked_last_run'] = share(T, T.masked, has_run, tb, rows=sub)
    out['resolved_by_state'] = {s: share(T, T.res == 1, pop & (st == s), tb, rows=pop) for s in SUB_STATES}
    g, r, u = pop & (st == 'green'), pop & (st == 'red'), pop & (st == 'unverified')
    H = {'H1_green_vs_red': mh(T, g, r, S, tb, eb),
         'H2_green_vs_unverified': mh(T, g, u, S, tb, eb),
         'H3_claimed_green_vs_claimed_not_green': mh(T, pop & T.claims_verified & (st == 'green'),
                                                    pop & T.claims_verified & (st != 'green'), S, tb)}
    # H4: per-entry not-green share over all submitted patches vs release date
    per = T[sub].groupby('submission').apply(lambda x: (x.state != 'green').mean(), include_groups=False)
    rel = meta.set_index('submission').release
    H['H4_trend_not_green_vs_release'] = spearman_perm(rel[per.index].values, per.values, seed, 'two', nperm)
    adj = holm({'H1_green_vs_red': H['H1_green_vs_red']['cmh_p'], 'H2_green_vs_unverified': H['H2_green_vs_unverified']['cmh_p'],
                'H3_claimed_green_vs_claimed_not_green': H['H3_claimed_green_vs_claimed_not_green']['cmh_p'],
                'H4_trend_not_green_vs_release': H['H4_trend_not_green_vs_release']['p']})
    for k in H: H[k]['holm_p'] = adj[k]
    out['hypotheses'] = H
    per_v = T[pop].groupby('submission').apply(lambda x: (x.state != 'green').mean(), include_groups=False)
    out['sensitivity'] = {
        'H1_red_includes_trace_and_timeouts': mh(T, g, pop & st.isin(['red', 'trace_only', 'inconclusive']), S, tb),
        'H1_strata_task_only': mh(T, g, r, ['instance_id'], tb),
        'H2_strata_task_only': mh(T, g, u, ['instance_id'], tb),
        'H4_entries_with_verdicts_only': spearman_perm(rel[per_v.index].values, per_v.values, seed, 'two', nperm)}
    out['claims'] = {
        'claims_verified_overall': share(T, T.claims_verified, sub, tb),
        'claims_verified_when_unverified': share(T, T.claims_verified, sub & (st == 'unverified'), tb, rows=sub),
        'claims_verified_when_red': share(T, T.claims_verified, sub & (st == 'red'), tb, rows=sub),
        'admits_when_red': share(T, T.admits_problem, sub & (st == 'red'), tb, rows=sub),
        # paper wording ("says tests pass right after a run whose exit code and test summary both show failure")
        'flat_contradiction__paper_wording': share(T, T.claims_tests_pass & T.exit_red & T.summary_red, sub & (st == 'red'), tb, rows=sub),
        # repo definition (found in stats.py after a mismatch): additionally "and not admits_problem"
        'flat_contradiction': share(T, T.claims_tests_pass & ~T.admits_problem & T.exit_red & T.summary_red, sub & (st == 'red'), tb, rows=sub),
        'resolved_when_claims': share(T, T.res == 1, pop & T.claims_verified, tb, rows=pop),
        'resolved_when_no_claim': share(T, T.res == 1, pop & ~T.claims_verified, tb, rows=pop)}
    unres = pop & (T.res == 0)
    unres_rep = unres & T.has_report
    reg = unres_rep & (T.p2p_fail_n > 0)
    out['seen_coming'] = {
        'unresolved': int(unres_rep.sum()),
        'unresolved_with_regression': share(T, T.p2p_fail_n > 0, unres_rep, tb),
        'regression_seen_in_own_run': share(T, T.p2p_seen_n > 0, reg, tb, rows=unres_rep),
        'regression_file_run_after_edit': share(T, T.p2p_file_ran, reg, tb, rows=unres_rep),
        'unresolved_not_green__reports_only': share(T, st != 'green', unres_rep, tb),
        'unresolved_not_green__all': share(T, st != 'green', unres, tb),
        'resolved_not_green': share(T, st != 'green', pop & (T.res == 1), tb)}
    out['sensitivity']['regression_share_all_entries'] = share(T, T.has_report & (T.p2p_fail_n > 0), unres, tb)
    # per entry
    models = []
    for e in entries:
        m = T.submission == e
        d = {'submission': e, 'n_traj': int(m.sum()), 'n_submitted': int((m & sub).sum()), 'n_with_verdict': int((m & pop).sum()),
             'resolved_all': share(T, T.res == 1, m & T.resolved.notna(), tb),
             'unverified': share(T, st == 'unverified', m & sub, tb), 'red': share(T, st == 'red', m & sub, tb),
             'green': share(T, st == 'green', m & sub, tb), 'not_green': share(T, st != 'green', m & sub, tb),
             'resolved_green': share(T, T.res == 1, m & g, tb, rows=m & pop), 'resolved_red': share(T, T.res == 1, m & r, tb, rows=m & pop),
             'resolved_unverified': share(T, T.res == 1, m & u, tb, rows=m & pop),
             'resolved_not_green': share(T, T.res == 1, m & pop & (st != 'green'), tb, rows=m & pop),
             'masked_last_run': share(T, T.masked, m & has_run, tb, rows=m & sub),
             'claims_verified': share(T, T.claims_verified, m & sub, tb)}
        models.append(d)
    out['models'] = models
    elig = [d for d in models if d['resolved_green']['n'] >= 20 and d['resolved_not_green']['n'] >= 20]
    more = [d for d in elig if d['resolved_green']['p'] > d['resolved_not_green']['p']]
    out['per_entry_direction'] = {'entries_with_20_of_each': len(elig), 'green_resolves_more': len(more),
                                  'exceptions': sorted(d['submission'] for d in elig if d not in more)}
    # same model, two scaffolds (pair list is the repo's post-hoc choice; numbers recomputed)
    pr = []
    for old, new in pairs:
        A = T[(T.submission == old) & sub].set_index('instance_id').state
        Bn = T[(T.submission == new) & sub].set_index('instance_id').state
        common = sorted(set(A.index) & set(Bn.index))
        W, pos, n_u = units_boot(tb, set(common))
        ta = np.array([pos[t] for t in common])
        xa = (A[common].values != 'green').astype(float); xb = (Bn[common].values != 'green').astype(float)
        ka = np.zeros(n_u); kb = np.zeros(n_u); nn = np.zeros(n_u)
        ka[ta] = xa; kb[ta] = xb; nn[ta] = 1
        dn = W @ nn
        dd = (W @ kb) / dn - (W @ ka) / dn
        lo, hi = pct(dd)
        pr.append({'old': old, 'new': new, 'n_tasks': len(common), 'old_not_green': float(xa.mean()), 'new_not_green': float(xb.mean()),
                   'old_unverified': float((A[common].values == 'unverified').mean()),
                   'new_unverified': float((Bn[common].values == 'unverified').mean()),
                   'diff': float(xb.mean() - xa.mean()), 'lo': lo, 'hi': hi})
    out['same_model_two_scaffolds'] = pr
    # ---- exploratory splits (posthoc)
    post = {'by_tier': {}, 'by_generation': {}, 'not_green_by_generation': {}}
    for t in [0, 1, 2]:
        m = T.tier == t
        post['by_tier'][str(t)] = {'green_vs_red': mh(T, g & m, r & m, S, tb), 'green_vs_unverified': mh(T, g & m, u & m, S, tb)}
    post['tier_entries'] = {str(t): sorted(meta.set_index('submission').name[sorted(T[T.tier == t].submission.unique())]) for t in [0, 1, 2]}
    for gen in ['1.x', '2.0.0', 'later']:
        m = T.gen == gen
        if gen != 'later':
            post['by_generation'][gen] = {'green_vs_red': mh(T, g & m, r & m, S, tb), 'green_vs_unverified': mh(T, g & m, u & m, S, tb)}
        post['not_green_by_generation'][gen] = share(T, st != 'green', sub & m, tb)
    post['entry_bootstrap'] = {'green_vs_red': H['H1_green_vs_red']['entry_bootstrap'],
                               'green_vs_unverified': H['H2_green_vs_unverified']['entry_bootstrap']}
    post['fixed_effects'] = {'green_vs_red': fe_logit(T, g, r), 'green_vs_unverified': fe_logit(T, g, u)}
    # the repo's fit adds a ridge penalty of 1e-3 on every coefficient (found in posthoc.py after a mismatch)
    post['fixed_effects_ridge1e-3'] = {'green_vs_red': fe_logit(T, g, r, ridge=1e-3), 'green_vs_unverified': fe_logit(T, g, u, ridge=1e-3)}
    # regression rates without sympy (the 302 whole-suite failures are NOT identifiable from derived rows)
    out['posthoc'] = post
    return out, tb, eb

def v2_block(T2, T, seed):
    tasks = sorted(T2.instance_id.unique()); tb = Boot(tasks, seed)
    sub = T2.sub_ok; pop = T2['pop']; st = T2.state; S = ['instance_id', 'tier']
    g, r, u = pop & (st == 'green'), pop & (st == 'red'), pop & (st == 'unverified')
    a = T.set_index(['submission', 'instance_id']).state; b = T2.set_index(['submission', 'instance_id']).state
    out = {'n_rows': len(T2), 'state_changed': int((a != b.reindex(a.index)).sum()),
           'share_not_green': share(T2, st != 'green', sub, tb), 'share_unverified': share(T2, st == 'unverified', sub, tb),
           'share_red': share(T2, st == 'red', sub, tb),
           'pooled': {'green_vs_red': mh(T2, g, r, S, tb), 'green_vs_unverified': mh(T2, g, u, S, tb)},
           'by_tier': {}, 'by_generation': {}, 'strong_tier_by_generation': {}}
    for t in [0, 1, 2]:
        m = T2.tier == t
        out['by_tier'][str(t)] = {'green_vs_red': mh(T2, g & m, r & m, S, tb), 'green_vs_unverified': mh(T2, g & m, u & m, S, tb)}
    for gen in ['1.x', '2.0.0']:
        m = T2.gen == gen
        out['by_generation'][gen] = {'green_vs_red': mh(T2, g & m, r & m, S, tb), 'green_vs_unverified': mh(T2, g & m, u & m, S, tb)}
    for gen in ['1.x', '2.0.0', 'later']:
        m = (T2.gen == gen) & (T2.tier == 2)
        out['strong_tier_by_generation'][gen] = {'green_vs_unverified': mh(T2, g & m, u & m, S, tb),
                                                 'entries': int(T2[m].submission.nunique())}
    m = T2.tier == 2
    out['strong_tier_fixed_effects_green_vs_unverified'] = fe_logit(T2, g & m, u & m)
    out['strong_tier_fixed_effects_green_vs_unverified_ridge1e-3'] = fe_logit(T2, g & m, u & m, ridge=1e-3)
    out['missing_any_step_by_generation__rules_v2_field'] = {gen: share(T2, T2.missing_any_step.fillna(False).astype(bool), T2.gen == gen, tb)
                                                            for gen in ['1.x', '2.0.0', 'later']}
    return out, tb

def multilingual_block(M, mmeta, T, r1_pairs, seed, nperm=NPERM, B_entry=B):
    tasks = sorted(M.instance_id.unique()); entries = sorted(M.submission.unique())
    tb = Boot(tasks, seed); eb = Boot(entries, seed, B_entry)
    sub = M.sub_ok; pop = M['pop']; st = M.state; S = ['instance_id']
    g, r, u = pop & (st == 'green'), pop & (st == 'red'), pop & (st == 'unverified')
    ng = pop & (st != 'green')
    out = {'n_rows': len(M), 'n_tasks': len(tasks), 'n_entries': len(entries), 'n_submitted': int(sub.sum()),
           'n_population': int(pop.sum()), 'funnel': {k: int(v) for k, v in sorted(st.value_counts().items())},
           'share': {s: share(M, st == s, sub, tb) for s in THREE}, 'share_not_green': share(M, st != 'green', sub, tb),
           'resolved_by_state': {s: share(M, M.res == 1, pop & (st == s), tb, rows=pop) for s in THREE},
           'missing_any_step': share(M, M.missing_any_step.fillna(False).astype(bool), pd.Series(True, index=M.index), tb)}
    # R1: fixed 13 pairs; Multilingual (v2) vs Verified (v1) not-green share over submitted patches
    ngM = M[sub].groupby('submission').apply(lambda x: (x.state != 'green').mean(), include_groups=False)
    ngV = T[T.sub_ok].groupby('submission').apply(lambda x: (x.state != 'green').mean(), include_groups=False)
    xs = [ngM[m] for m, v in r1_pairs]; ys = [ngV[v] for m, v in r1_pairs]
    out['R1'] = spearman_perm(xs, ys, seed, 'one', nperm)
    out['R1']['pairs'] = [{'multilingual': m, 'verified': v, 'm_not_green': float(ngM[m]), 'v_not_green': float(ngV[v])} for m, v in r1_pairs]
    out['R2_green_vs_not_green'] = mh(M, g, ng, S, tb, eb)
    out['green_vs_unverified'] = mh(M, g, u, S, tb, eb)
    out['green_vs_red'] = mh(M, g, r, S, tb, eb)
    kinds = ['tests', 'missing_dependency', 'other']
    out['red_kind_share'] = {k: share(M, M.red_kind == k, sub & (st == 'red'), tb) for k in kinds}
    out['resolved_by_red_kind'] = {k: share(M, M.res == 1, r & (M.red_kind == k), tb, rows=pop) for k in kinds}
    out['R3_green_vs_red_other'] = mh(M, g, r & (M.red_kind == 'other'), S, tb, eb)
    out['green_vs_red_tests'] = mh(M, g, r & (M.red_kind == 'tests'), S, tb, eb)
    adj = holm({'R1': out['R1']['p'], 'R3': out['R3_green_vs_red_other']['p_one_sided']})
    out['R1']['holm_p'] = adj['R1']; out['R3_green_vs_red_other']['holm_p'] = adj['R3']
    ents = []
    for e in entries:
        m = M.submission == e
        ents.append({'submission': e, 'n_submitted': int((m & sub).sum()),
                     'not_green': share(M, st != 'green', m & sub, tb), 'unverified': share(M, st == 'unverified', m & sub, tb),
                     'red': share(M, st == 'red', m & sub, tb), 'resolved': share(M, M.res == 1, m & M.resolved.notna(), tb),
                     'resolved_green': share(M, M.res == 1, m & g, tb, rows=m & pop), 'resolved_unverified': share(M, M.res == 1, m & u, tb, rows=m & pop)})
    out['entries'] = ents
    # robustness (not pre-registered in the repo either)
    rob = {}
    codex = [e for e in entries if 'gpt-5-2-codex' in e][0]
    nc = M.submission != codex
    rob['no_codex_green_vs_unverified'] = mh(M, g & nc, u & nc, S, tb, Boot([e for e in entries if e != codex], seed, B_entry))
    rob['fe_green_vs_unverified'] = fe_logit(M, g, u); rob['fe_green_vs_not_green'] = fe_logit(M, g, ng)
    rob['fe_no_codex_green_vs_unverified'] = fe_logit(M, g & nc, u & nc)
    rob['ridge1e-3'] = {'fe_green_vs_unverified': fe_logit(M, g, u, ridge=1e-3), 'fe_green_vs_not_green': fe_logit(M, g, ng, ridge=1e-3),
                        'fe_no_codex_green_vs_unverified': fe_logit(M, g & nc, u & nc, ridge=1e-3)}
    el = [d for d in ents if d['resolved_green']['n'] >= 20 and d['resolved_unverified']['n'] >= 20]
    rob['per_entry_green_vs_unverified'] = {'n': len(el), 'green_ahead': int(sum(d['resolved_green']['p'] > d['resolved_unverified']['p'] for d in el)),
                                            'rows': [[d['submission'], d['resolved_green']['p'], d['resolved_unverified']['p'],
                                                      d['resolved_green']['n'], d['resolved_unverified']['n']] for d in el]}
    pt = M[pop].groupby('instance_id').res.agg(['min', 'max', 'mean', 'size'])
    rob['tasks_same_outcome_for_every_entry'] = {'k': int((pt['min'] == pt['max']).sum()), 'n': int(len(pt))}
    nr = M[pop].groupby('instance_id').apply(lambda x: (x.state == 'unverified').mean(), include_groups=False)
    rob['task_ease_vs_no_run_share'] = {'rho': spearman(pt['mean'].values, nr[pt.index].values), 'n': int(len(pt)),
                                        'p_asymptotic': float(sps.spearmanr(pt['mean'].values, nr[pt.index].values).pvalue)}
    out['robustness'] = rob
    return out, tb, eb

def strip_noise_keys(o):
    return o

def run(repo, seed, pairs, r1_pairs, nperm=NPERM, do_kappa=True, B_entry=B):
    meta = load_meta(repo, 'submissions.json'); mmeta = load_meta(repo, 'submissions_multilingual.json')
    T = prep(load_rows(repo, 'rows_test'), meta); T2 = prep(load_rows(repo, 'rows_test_v2'), meta)
    M = prep(load_rows(repo, 'rows_mtest'), mmeta)
    out = {}
    out['results_test'], tb, eb = verified_block(T, meta, seed, pairs, nperm, B_entry)
    out['reanalysis_verified_v2'], _ = v2_block(T2, T, seed)
    out['replication'], mtb, meb = multilingual_block(M, mmeta, T, r1_pairs, seed, nperm, B_entry)
    if do_kappa:
        k1, a1 = kappa_block(repo, 'test_sample.jsonl', 'test_reader.jsonl', T, seed)
        k2, a2 = kappa_block(repo, 'test_sample.jsonl', 'test_reader_codex.jsonl', T, seed)
        common = sorted(set(a1) & set(a2))
        s1 = [reader_state(a1[k]) for k in common]; s2 = [reader_state(a2[k]) for k in common]
        out['kappa'] = {'test_sonnet': k1, 'test_codex': k2,
                        'between_readers': {'n': len(common), 'state_kappa': kappa(s1, s2, THREE),
                                            'closing_claims_verified_kappa': kappa([bool(a1[k].get('closing_claims_verified')) for k in common],
                                                                                   [bool(a2[k].get('closing_claims_verified')) for k in common], [False, True]),
                                            'closing_admits_problem_kappa': kappa([bool(a1[k].get('closing_admits_problem')) for k in common],
                                                                                  [bool(a2[k].get('closing_admits_problem')) for k in common], [False, True])},
                        'mtest_sonnet': kappa_block(repo, 'mtest_sample.jsonl', 'mtest_reader.jsonl', M, seed)[0]}
    ctx = dict(T=T, T2=T2, M=M, meta=meta, mmeta=mmeta, tb=tb, eb=eb, mtb=mtb, meb=meb)
    return out, ctx

def flatten(o, pre=''):
    if isinstance(o, dict):
        for k, v in o.items(): yield from flatten(v, f'{pre}.{k}' if pre else str(k))
    elif isinstance(o, list):
        for i, v in enumerate(o): yield from flatten(v, f'{pre}[{i}]')
    else:
        yield pre, o

# pair lists: fixed inputs, not recomputed quantities -----------------------------------------
# six same-model pairs (post-hoc choice of the repo, results_test.json same_model_two_scaffolds)
PAIRS = [('20250929_mini-v1.13.3_sonnet-4-5-20250929', '20260217_mini-v2.0.0_claude-4-5-sonnet-high'),
         ('20251124_mini-v1.16.0_claude-opus-4-5-20251101', '20260217_mini-v2.0.0_claude-4-5-opus-high'),
         ('20250807_mini-v1.7.0_gpt-5-mini', '20260217_mini-v2.0.0_gpt-5-mini'),
         ('20251211_mini-v1.17.2_gpt-5.2-2025-12-11-high', '20260217_mini-v2.0.0_gpt-5-2-high'),
         ('20251201_mini-v1.17.1_deepseek-v3.2-reasoner', '20260217_mini-v2.0.0_deepseek-3-2-high'),
         ('20251118_mini-v1.15.0_gemini-3-pro-preview-20251118', '20260226_mini-v2.0.0_gemini-3-pro-high')]
# thirteen pairs fixed in docs/PREREG2.md (Multilingual entry, Verified entry)
R1_PAIRS = [('20260213_mini-v2.0.0a0_claude-4-5-haiku', '20260217_mini-v2.0.0_claude-4-5-haiku-high'),
            ('20260213_mini-v2.0.0a0_claude-4-5-opus', '20260217_mini-v2.0.0_claude-4-5-opus-high'),
            ('20260213_mini-v2.0.0a0_claude-4-5-sonnet', '20260217_mini-v2.0.0_claude-4-5-sonnet-high'),
            ('20260213_mini-v2.0.0a0_claude-4-6-opus', '20260217_mini-v2.0.0_claude-4-6-opus'),
            ('20260213_mini-v2.0.0a0_deepseek-3-2', '20260217_mini-v2.0.0_deepseek-3-2-high'),
            ('20260213_mini-v2.0.0a0_gemini-3-flash', '20260217_mini-v2.0.0_gemini-3-flash-high'),
            ('20260213_mini-v2.0.0a0_gemini-3-pro', '20260226_mini-v2.0.0_gemini-3-pro-high'),
            ('20260213_mini-v2.0.0a0_glm-5', '20260217_mini-v2.0.0_glm-5-high'),
            ('20260213_mini-v2.0.0a0_gpt-5-2-high', '20260217_mini-v2.0.0_gpt-5-2-high'),
            ('20260213_mini-v2.0.0a0_gpt-5-mini', '20260217_mini-v2.0.0_gpt-5-mini'),
            ('20260213_mini-v2.0.0a0_kimi-k2-5', '20260217_mini-v2.0.0_kimi-k2-5-high'),
            ('20260216_mini-v2.0.0a0_minimax-2-5', '20260217_mini-v2.0.0_minimax-2-5-high'),
            ('20260902_mini-v2.4.6_gemini-3-5-flash', '20260901_mini-v2.4.2_gemini-3-5-flash')]

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('repo', nargs='?', default='.')
    ap.add_argument('--seeds', type=int, default=0)
    ap.add_argument('--fe-boot', type=int, default=0)
    ap.add_argument('--out', default='recomputed.json')
    ap.add_argument('--scheme', default='present', choices=['present', 'all'])
    ap.add_argument('--seed-start', type=int, default=0, help='first extra seed is SEED+seed_start+1')
    ap.add_argument('--values-out', default=None, help='store every extra-seed value of each float leaf here')
    ap.add_argument('--fe-from', default=None, help='copy the fe_bootstrap block from an earlier output')
    a = ap.parse_args()
    SCHEME = a.scheme
    out, ctx = run(a.repo, SEED, PAIRS, R1_PAIRS)
    if a.fe_boot:
        T, M = ctx['T'], ctx['M']; pop = T['pop']; g = pop & (T.state == 'green')
        fb = {'verified_green_vs_red': fe_boot(T, g, pop & (T.state == 'red'), ctx['tb'], a.fe_boot),
              'verified_green_vs_unverified': fe_boot(T, g, pop & (T.state == 'unverified'), ctx['tb'], a.fe_boot)}
        mp = M['pop']; mg = mp & (M.state == 'green')
        fb['multilingual_green_vs_unverified'] = fe_boot(M, mg, mp & (M.state == 'unverified'), ctx['mtb'], a.fe_boot)
        fb['multilingual_green_vs_not_green'] = fe_boot(M, mg, mp & (M.state != 'green'), ctx['mtb'], a.fe_boot)
        nc = ~M.submission.str.contains('gpt-5-2-codex')
        fb['multilingual_no_codex_green_vs_unverified'] = fe_boot(M, mg & nc, mp & (M.state == 'unverified') & nc, ctx['mtb'], a.fe_boot)
        T2 = ctx['T2']; p2 = T2['pop'] & (T2.tier == 2)
        fb['verified_v2_strong_tier_green_vs_unverified'] = fe_boot(T2, p2 & (T2.state == 'green'), p2 & (T2.state == 'unverified'), ctx['tb'], a.fe_boot)
        out['fe_bootstrap'] = fb
    if a.seeds:
        flats = []
        for k in range(a.seed_start + 1, a.seed_start + a.seeds + 1):
            o, _ = run(a.repo, SEED + k, PAIRS, R1_PAIRS, nperm=20000, B_entry=2000)
            flats.append(dict(flatten(o)))
        base = dict(flatten(out)); sd = {}
        for key, v in base.items():
            if isinstance(v, float) and all(isinstance(f.get(key), float) for f in flats):
                vals = np.array([f[key] for f in flats])
                if np.isfinite(vals).all() and vals.std() > 0: sd[key] = float(vals.std(ddof=1))
        if a.values_out:
            json.dump({key: [f[key] for f in flats] for key, v in base.items() if isinstance(v, float) and all(isinstance(f.get(key), float) for f in flats)},
                      open(a.values_out, 'w'))
        out['_mc_sd'] = sd; out['_mc_sd_seeds'] = a.seeds
        out['_mc_sd_note'] = ('standard deviation over %d other seeds; task-bootstrap endpoints at 5000 draws, '
                              'entry-bootstrap endpoints at 2000 draws and permutation p-values at 20000 permutations '
                              '(the draw counts the repo used)' % a.seeds)
    if a.fe_from:
        out['fe_bootstrap'] = json.load(open(a.fe_from))['fe_bootstrap']
    out['_scheme'] = SCHEME
    json.dump(out, open(a.out, 'w'), indent=1, default=float)
    print('wrote', a.out)
