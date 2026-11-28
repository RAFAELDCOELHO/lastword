"""Exploratory, on data already read: what does the FINAL run of each held-out trajectory show?
Reads only trajectories listed in data/derived/rows_test_v2.jsonl and rows_mtest.jsonl (already analysed).
Imports the frozen rule modules read-only; writes only to the current working directory."""
import sys, json, re
sys.dont_write_bytecode = True
R = '.'
sys.path.insert(0, R + '/src')
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from lastword import rules2, traj

TESTCMD = re.compile(r"pytest|py\.test|unittest|runtests|\btox\b|\bnox\b|manage\.py\s+test|bin/test|\bgo\s+test|cargo\s+(?:nextest|test)|npm\s+(?:run\s+)?test|yarn\s+(?:run\s+)?test|pnpm\s+(?:run\s+)?test|jest|vitest|mocha|mvnw?\b.*\btest|gradlew?\b.*\btest|rspec|rake\s+(?:test|spec)|phpunit|pest\b|make\s+\w*(?:test|check)|ctest|sphinx-build")

def one(a):
    sub, iid = a
    try:
        path = next((Path(R) / 'data/raw' / sub / 'trajs').glob(f'**/{iid}.traj*'))
    except StopIteration:
        return None
    t = traj.load(path)
    sources = rules2.source_files(t.submission)
    kinds = rules2._kinds(t, sources, loose=False)
    if sources and not any(k.edit for k in kinds):
        kinds = rules2._kinds(t, sources, loose=True)
    last_edit = max((i for i, k in enumerate(kinds) if k.edit), default=-1)
    runs = [i for i, k in enumerate(kinds) if k.run and not rules2._never_started(t.steps[i], k.masked, k.runner)]
    after = [i for i in runs if i >= last_edit] if last_edit >= 0 else []
    ev = [rules2.evidence(t.steps[i], kinds[i].masked, kinds[i].runner) for i in after]
    out = {'submission': sub, 'instance_id': iid, 'n_after': len(after)}
    if after:
        l = ev[-1]; s = t.steps[after[-1]]
        out.update(fin_summary_green=bool(l['summary_green']), fin_summary_red=bool(l['summary_red']), fin_exit_red=bool(l['exit_red']),
                   fin_masked=bool(l['masked']), fin_rc=l['rc'], fin_runner=kinds[after[-1]].runner, fin_missing=bool(l['missing']),
                   fin_trace=bool(l['trace']), fin_testcmd=bool(TESTCMD.search(s.command or '')), fin_outlen=len(s.output or ''),
                   any_summary_green_after=any(e['summary_green'] for e in ev), any_testcmd_after=any(TESTCMD.search(t.steps[i].command or '') for i in after))
    return out

if __name__ == '__main__':
    for which in ('mtest', 'test_v2'):
        rows = [json.loads(l) for l in open(f'{R}/data/derived/rows_{which}.jsonl') if l.strip()]
        jobs = [(r['submission'], r['instance_id']) for r in rows if r['state'] in ('green', 'red', 'unverified', 'trace_only', 'inconclusive')]
        with ProcessPoolExecutor(8) as ex, open(f'checks/final_run_{which}.jsonl', 'w') as f:
            n = 0
            for o in ex.map(one, jobs, chunksize=32):
                if o: f.write(json.dumps(o) + '\n'); n += 1
        print(which, n, 'of', len(jobs), flush=True)
