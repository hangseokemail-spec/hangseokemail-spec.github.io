"""세 앱을 동시에 돌려 결과를 모은다. 어디 있는지는 config.json의 engines에 적는다."""
import concurrent.futures as cf
import json
import os
import re
try:
    import resource   # 리눅스 전용 — 윈도우(집 PC)에는 없음(12/24 23:27 집 PC 회차가 여기서 멈춤)
except ImportError:
    resource = None
import subprocess
import sys
import time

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
    return accept(name, subject, p.stdout, f'끝 코드 {p.returncode}: {p.stderr.strip()[-300:]}')


def accept(name, subject, text, note=''):
    """앱이 낸 글을 검사한다. → (결과 또는 None, 오류 글 또는 None)"""
    try:
        s = json.loads(text)
    except ValueError:
        return None, f'JSON이 아님({note})'
    errs = contract.check(s)
    if errs:
        return None, '형식이 맞지 않음: ' + '; '.join(errs[:3])
    if s['engine'] != name:
        return None, f'{name} 자리에 {s["engine"]} 결과가 옴'
    if name != 'macro' and s['subject'].get('ticker') != subject['ticker']:
        return None, f'다른 종목({s["subject"].get("ticker")})의 결과가 옴'
    return s, None


def spent():
    """→ (흐른 초, 끝난 아래 프로세스들이 쓴 CPU 초). 둘의 차이가 크면 서버가 CPU를 못 받았거나 밖을 기다린 것이다"""
    if resource is None:   # 윈도우: 아래 프로세스 CPU를 못 재므로 0(흐른 초만 비교에 씀)
        return time.monotonic(), 0.0
    u = resource.getrusage(resource.RUSAGE_CHILDREN)
    return time.monotonic(), u.ru_utime + u.ru_stime


def run_many(name, cmd, subjects, cwd, timeout=600, chunk=40):
    """종목 여럿을 한 앱에 잇달아 묻는다(batch.py). 답은 run_one과 같고, 앱을 켜는 시간이 한 번만 든다. → {티커: 결과}
    chunk: 앱이 읽은 자료가 메모리에 쌓이지 않게 이만큼마다 새로 켠다"""
    out = {}
    for i in range(0, len(subjects), chunk):
        t0, c0 = spent()
        part = {s['ticker']: s for s in subjects[i:i + chunk]}
        args = [sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'batch.py'), *[x for x in cmd if x != '{python}']]
        p = subprocess.run(args, input='\n'.join(part), cwd=cwd, capture_output=True, text=True, timeout=timeout, env={**os.environ, 'HUB': os.path.abspath(cwd)})
        for line in p.stdout.splitlines():
            x = json.loads(line)
            out[x['ticker']], err = accept(name, part[x['ticker']], x['out'])
            if err:
                print(f'{name} {x["ticker"]}: {err}', file=sys.stderr)
        t1, c1 = spent()      # 시간 초과로 끊겨도 어디까지 갔는지 로그에 남는다(실행기의 cpu_s는 끊긴 작업에서 0으로 나온다)
        print(f'{name} {min(i + chunk, len(subjects))}/{len(subjects)}곳: {t1 - t0:.0f}초(CPU {c1 - c0:.0f}초)', file=sys.stderr, flush=True)
    return out


def held_back(name, subject, cfg, s):
    """자료가 틀린 것을 알고 있는 종목이면 그 앱의 판정을 지우고 까닭만 남긴다(config.json의 hold). 고쳐지면 그 줄을 지운다."""
    why = cfg.get('hold', {}).get(name, {}).get(subject.get('ticker'))
    if not s or not why:
        return s
    return {**{k: s[k] for k in ('schema', 'engine', 'engine_version', 'subject', 'computed_at')}, 'status': 'error', 'reason': why}


def marks(ticker, hub):
    """신호에는 없고 fund/index.json에만 있는 표시. est: 주식 수를 추정한 회사. nq: [새 분기 실적이 나온 날, 답을 계산한 마지막 분기 말일]"""
    try:
        with open(os.path.join(hub, 'fund', 'index.json'), encoding='utf-8') as f:
            r = next((r for r in json.load(f)['rows'] if r['t'] == ticker), {})
    except (OSError, ValueError, KeyError):
        return {}
    return {**({'est': 1} if r.get('est') else {}), **({'nq': [r['newq'], r['end']]} if r.get('newq') and r.get('end') else {})}


def rechecking(ticker, hub):
    """펀더멘털이 '팔라'의 근거를 다시 확인하는 회사면 그 이유 한 문장(fund/index.json의 hc, 회사 자료의 hchk). 아니면 None."""
    try:
        with open(os.path.join(hub, 'fund', 'index.json'), encoding='utf-8') as f:
            row = next((r for r in json.load(f)['rows'] if r['t'] == ticker and r.get('hc')), None)
        if not row:
            return None
        with open(os.path.join(hub, 'fund', f'g{row["g"]}.json'), encoding='utf-8') as f:
            return json.load(f)[ticker].get('hchk') or row['hc']
    except (OSError, ValueError, KeyError):
        return None


def waiting(ticker, hub):
    """펀더멘털의 답이 '기다리세요'인 회사가 무엇을 기다리는지와 살 가격까지의 거리(fund/index.json의 why, buy_px). 아니면 None."""
    try:
        with open(os.path.join(hub, 'fund', 'index.json'), encoding='utf-8') as f:
            r = next((r for r in json.load(f)['rows'] if r['t'] == ticker and r.get('entry') == 'wait'), None)
        if not r or r.get('why') not in ('price', 'moat', 'quality'):
            return None
        far = r['buy_px'] / r['price'] - 1 if r.get('buy_px') and r.get('price') else 0
        return {'why': r['why'], **({'px': r['buy_px'], 'far': far} if -2 / 3 <= far < 0 else {})}   # 3분의 1도 안 되는 가격은 다시 확인하는 중이라 적지 않는다
    except (OSError, ValueError, KeyError, TypeError):
        return None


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
            out[n] = held_back(n, subject, cfg, out[n])
            if n == 'fundamental' and out[n]:
                out[n] = {**out[n], **marks(subject.get('ticker'), os.path.expanduser(cfg['cwd']))}
                if out[n].get('nq'):                       # 이미 나온 실적을 "곧 나올 실적(예상)"이라고 적지 않는다
                    out[n]['next_checks'] = [c for c in out[n].get('next_checks') or [] if not re.search('어림|추정|예상', c['what'])]
            hc = out[n] and n == 'fundamental' and rechecking(subject.get('ticker'), os.path.expanduser(cfg['cwd']))
            if hc:
                out[n] = {**out[n], 'hc': hc}
            on = out[n] and n == 'fundamental' and waiting(subject.get('ticker'), os.path.expanduser(cfg['cwd']))
            if on:
                out[n] = {**out[n], 'waits': on}
            if err:
                errs[n] = err
            if on_done:
                on_done(n, err is None)
    return out, errs
