"""세 앱을 동시에 돌려 결과를 모은다. 어디 있는지는 config.json의 engines에 적는다."""
import concurrent.futures as cf
import json
import os
import subprocess
import sys

import contract
import policy


def run_one(name, cmd, subject, asof=None, timeout=60, cwd=None):
    """→ (결과 또는 None, 오류 글 또는 None)"""
    if not cmd:
        return None, '아직 연결되지 않음'
    args = [sys.executable if x == '{python}' else x for x in cmd] + ['signal']
    if name != 'macro':
        args += ['--ticker', subject['ticker']]
    if asof:
        args += ['--asof', asof]
    try:
        p = subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=timeout,
                           env={**os.environ, 'HUB': os.path.abspath(cwd or '.')})
    except subprocess.TimeoutExpired:
        return None, f'{timeout}초 안에 답하지 않음'
    except OSError as e:
        return None, f'실행하지 못함: {e.strerror}'
    try:
        s = json.loads(p.stdout)
    except ValueError:
        return None, f'JSON이 아님(끝 코드 {p.returncode}): {p.stderr.strip()[-300:]}'
    errs = contract.check(s)
    if errs:
        return None, '형식이 맞지 않음: ' + '; '.join(errs[:3])
    if s['engine'] != name:
        return None, f'{name} 자리에 {s["engine"]} 결과가 옴'
    if name != 'macro' and s['subject'].get('ticker') != subject['ticker']:
        return None, f'다른 종목({s["subject"].get("ticker")})의 결과가 옴'
    return s, None


def needed(subject):
    return policy.gates(subject['type'], subject.get('stock_market', True))


def run_all(subject, cfg, asof=None, on_done=None, only=None):
    """→ ({engine: 결과/None}, {engine: 오류}). on_done(engine, ok)은 하나 끝날 때마다. only를 주면 그 앱만."""
    names = [only] if only else needed(subject)
    out, errs = {n: None for n in policy.ORDER}, {}
    with cf.ThreadPoolExecutor(len(names)) as ex:
        jobs = {ex.submit(run_one, n, cfg['engines'].get(n), subject, asof, cfg['engine_timeout'], os.path.expanduser(cfg['cwd'])): n for n in names}
        for j in cf.as_completed(jobs):
            n = jobs[j]
            out[n], err = j.result()
            if err:
                errs[n] = err
            if on_done:
                on_done(n, err is None)
    return out, errs
