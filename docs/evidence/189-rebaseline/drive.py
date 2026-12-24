#!/usr/bin/env python3
"""drive.py <55|56> <sonnet|opus>: one case at a time, its 3 runs together, each saved as <case>.<n>.json. Resumable.
Stop cleanly with `touch ~/et/STOP`: the case in progress finishes."""
import concurrent.futures as cf, glob, json, os, re, shutil, subprocess, sys, time
gen, fam = sys.argv[1], sys.argv[2]
H = os.path.expanduser('~'); SRC = '/root/ev'; OUT = f'{H}/et/out/{gen}-{fam}'; CEIL = 600.0
GENCEIL = 170.0 if gen == '55' else CEIL
v = {'55': '5-5', '56': '5-6'}[gen]; why = []; os.makedirs(OUT, exist_ok=True)
LIMIT = re.compile(r"(usage|session|weekly|rate|hour)[ -]limit|hit your (\w+ )?limit", re.I)
def cost(pat): return sum(json.load(open(f))['costUsd'] for f in glob.glob(pat))
def run(case, n):
    dst = f'{OUT}/{case}.{n}.json'
    if os.path.exists(dst): return None
    tmp = f'{H}/et/t/{gen}{fam[0]}/{case[:3].strip("-")}{n}'; shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
    env = {**os.environ, 'TMPDIR': tmp, 'CLAUDE_CODE_EFFORT_LEVEL': 'medium', 'DISABLE_AUTOUPDATER': '1',
           'ANTHROPIC_DEFAULT_OPUS_MODEL': f'claude-opus-{v}', 'ANTHROPIC_DEFAULT_SONNET_MODEL': f'claude-sonnet-{v}'}
    if case[:3] in ('e18', 'e19'): env['PATH'] = f'{H}/e18bin:' + env['PATH']
    part = f'{tmp}/r.json'
    with open(f'{tmp}/log', 'w') as log:
        subprocess.run([f'{H}/evalcc/claude', 'plugin', 'eval', SRC, '--trust-plugin', '--scaffold', '--allow-tools', 'Bash',
            'Write', 'Edit', '--runs', '1', '--ablation', 'none', '--model', f'claude-{fam}-{v}', '--case', case,
            '--judge-model', 'claude-haiku-5-5', '--max-cost-usd', '12', '--keep-temp', '--no-publish',
            '--output-dir', f'{tmp}/res', '--json', part], cwd=SRC, env=env, stdout=log, stderr=log, stdin=subprocess.DEVNULL)
    txt = open(f'{tmp}/log').read()
    if not os.path.exists(part): return f'no result: {txt[-250:]}'
    d = json.load(open(part)); r = d['cases'][0]['arms']['with'][0]; errs, models = [], set()
    for t in glob.glob(f'{tmp}/claude-eval-*/out/**/trace.jsonl', recursive=True):
        for l in open(t, errors='replace'):
            if '"result"' not in l: continue
            try: e = json.loads(l)
            except Exception: continue
            if e.get('type') == 'result':
                models |= set(e.get('modelUsage') or {})
                if e.get('is_error'): errs.append(str(e.get('result'))[:200])
    if LIMIT.search(' '.join(errs) + str(r['error'])): return f'LIMIT: {(errs or [r["error"]])[0]}'
    if r['skippedPaidGraders'] or d['partial'] or r['error'] == 'interrupted': return f'incomplete: {r["error"]}'
    wrong = [m for m in models if v not in m and 'haiku' not in m]
    if wrong or not models: return f'WRONG MODEL: {sorted(models)}'
    shutil.copy(part, dst); return None
def meta(f):
    s = open(f).read(); return int(re.search(r'^timeout_seconds: *(\d+)', s, re.M)[1]), bool(re.search(r'^tags:.*\bopus\b', s, re.M))
cs = {os.path.basename(os.path.dirname(f)): meta(f) for f in glob.glob(f'{SRC}/evals/*/prompt.md')}
cases = sorted((c for c, (t, o) in cs.items() if fam == 'sonnet' or o or (gen == '56' and 'tagged' not in sys.argv)), key=lambda c: (c.startswith('e13-'), cs[c][0], c))
if gen == '56': cases = [c for c in cases if c.startswith('e10-') == ('e10' in sys.argv)]  # owner: E10 last of all
print(gen, fam, len(cases), 'cases', subprocess.run([f'{H}/evalcc/claude', '--version'], capture_output=True, text=True).stdout.strip(), flush=True)
for c in cases:
    if all(os.path.exists(f'{OUT}/{c}.{n}.json') for n in (1, 2, 3)): continue
    if os.path.exists(f'{H}/et/STOP'): why.append('STOP file'); break
    a, g = cost(f'{H}/et/out/*/*.json'), cost(f'{H}/et/out/{gen}-*/*.json')
    if a > CEIL - 12 or g > GENCEIL - 6: why.append(f'cost ceiling: total ${a:.2f}, gen ${g:.2f}'); break
    t0 = time.time()
    with cf.ThreadPoolExecutor(3 if a - float(open(f'{H}/et/WIN').read()) < 30 else 1) as ex: bad = [x for x in ex.map(lambda n: run(c, n), (1, 2, 3)) if x]
    ds = [json.load(open(f)) for f in sorted(glob.glob(f'{OUT}/{c}.?.json'))]
    print(f"{c} {[round(d['aggregates']['overallScore'], 2) for d in ds]} ${sum(d['costUsd'] for d in ds):.2f} {time.time()-t0:.0f}s {bad or ''}", flush=True)
    if bad: why.append(f'{c}: {bad[0]}'); break
done = sum(all(os.path.exists(f'{OUT}/{c}.{n}.json') for n in (1, 2, 3)) for c in cases)
print(f"END {gen}-{fam}: {done}/{len(cases)} cases complete; gen ${cost(f'{H}/et/out/{gen}-*/*.json'):.2f}; total ${cost(f'{H}/et/out/*/*.json'):.2f}; stopped: {why or 'no, all done'}", flush=True)
w = ' '.join(why)
sys.exit(0 if not why else 7 if 'STOP file' in w else 4 if 'LIMIT' in w and 'week' in w.lower() else 3 if 'LIMIT' in w else 5)
