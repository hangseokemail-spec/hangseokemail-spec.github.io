#!/usr/bin/env python3
"""제미나이(Antigravity)·GPT(Codex) 새 모델 알아채기 — 클로드는 core/tools/model_watch.py (12/9 05:27 석스님 "3개 회사의 새로운 모델이
나오면 제일 먼저 할 일은 역할 분담을 테스트해 보는 거야"). 서버 작업 peer-model-watch(매일, 토큰 0 — 목록 조회만).

  python3 core/runner/peer_models_watch.py            agy models + Codex 모델 목록(GPT는 2026-12-20까지)
알던 목록 core/models/peers_known.json 에 없는 이름이 생기면(처음 본 회사는 기록만):
  ① 역할 시험 대기열 core/models/trials/queue/<회사>_<모델>.json → 서버 role-trial이 감시로 6과목 시험 → 배치표 반영 → 결과 편지
  ② hq 편지 core/signal/hq/inbox/<시각>-새모델-<모델>.md (급함: 다음 정기 — 시험 결과 편지가 뒤따름)
같은 계열의 생각 세기 갈래(-low·-medium·-high·-xhigh)는 한 번만 시험(-high 먼저). Antigravity 안 Claude·GPT 몫은 비상용이라 보지 않는다.
원자료 줄은 core/ops/codex_models.json(Codex — 목록 명령이 판마다 달라 시도한 길을 남김). 키·토큰은 적지 않는다.
"""
import datetime as dt
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(HUB, 'core', 'tools'))
from model_watch import enqueue  # noqa: E402

KST = dt.timezone(dt.timedelta(hours=9))
KNOWN = os.path.join(HUB, 'core', 'models', 'peers_known.json')
CODEX_RAW = os.path.join(HUB, 'core', 'ops', 'codex_models.json')
INBOX = os.path.join(HUB, 'core', 'signal', 'hq', 'inbox')
GPT_LAST = '2099-12-31'  # 12/12 17:08 석스님 'gpt는 유지' — 종료일 없음(먼 날짜로 둠)
EFFORT = re.compile(r'-(low|medium|high|xhigh)$')


def now():
    return dt.datetime.now(KST)


def jload(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:  # noqa: BLE001
        return d


def clean_env():
    return {k: v for k, v in os.environ.items() if k not in ('GEMINI_API_KEY', 'GEMINI_RESEARCH_KEY', 'GOOGLE_API_KEY')}


def agy_models():
    """agy models → 제미나이 이름 목록(못 읽으면 None)."""
    exe = shutil.which('agy') or os.path.expanduser('~/.local/bin/agy')
    if not os.path.exists(exe):
        return None
    cmd = ['dbus-run-session', '--', 'sh', '-c', 'printf "" | gnome-keyring-daemon --unlock --components=secrets >/dev/null 2>&1; exec "$@"', 'agy', exe, 'models']
    if not (shutil.which('dbus-run-session') and shutil.which('gnome-keyring-daemon')):
        cmd = [exe, 'models']
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=90, env=clean_env(), cwd=tempfile.mkdtemp(), stdin=subprocess.DEVNULL)
    except Exception:  # noqa: BLE001
        return None
    names = []
    for line in (r.stdout + '\n' + r.stderr).splitlines():
        tok = line.strip().split('\t')[0].split()[0] if line.strip() else ''
        if re.match(r'^gemini-[a-z0-9.\-]+$', tok) and tok not in names:
            names.append(tok)
    return names or None


def codex_models():
    """Codex 모델 목록 — 판마다 명령이 달라 차례로 시도하고, 캐시 파일도 본다. (이름 목록, 시도 기록)."""
    tries, names = [], []
    pat = re.compile(r'\b(gpt-[0-9][a-z0-9.\-]*|o[0-9][a-z0-9.\-]*|codex-[a-z0-9.\-]+)\b', re.I)
    if shutil.which('codex'):
        for args in (['codex', 'models', 'list'], ['codex', 'models'], ['codex', 'debug', 'models']):
            try:
                r = subprocess.run(args, capture_output=True, text=True, timeout=60, cwd=tempfile.mkdtemp(), stdin=subprocess.DEVNULL)
            except Exception as e:  # noqa: BLE001
                tries.append({'cmd': ' '.join(args), 'error': type(e).__name__})
                continue
            found = sorted(set(m.lower() for m in pat.findall(r.stdout)))
            tries.append({'cmd': ' '.join(args), 'rc': r.returncode, 'found': found[:40],
                          'head': [l for l in r.stdout.splitlines() if l.strip() and 'token' not in l.lower()][:8]})
            if r.returncode == 0 and found:
                names += found
                break
    else:
        tries.append({'cmd': 'codex', 'error': '명령 없음'})
    for f in glob.glob(os.path.expanduser('~/.codex/models_cache*.json')) + glob.glob(os.path.expanduser('~/.codex/*model*.json')):
        try:
            found = sorted(set(m.lower() for m in pat.findall(open(f, encoding='utf-8').read())))
            tries.append({'file': os.path.basename(f), 'found': found[:40]})
            names += found
        except OSError:
            pass
    return sorted(set(names)) or None, tries


def family(name):
    return EFFORT.sub('', name)


def letter(co, names):
    os.makedirs(INBOX, exist_ok=True)
    p = os.path.join(INBOX, f'{now().strftime("%Y%m%d-%H%M")}-새모델-{co}-{re.sub(r"[^0-9A-Za-z._-]+", "_", names[0])}.md')
    open(p, 'w', encoding='utf-8').write(
        f'# 새 모델({co}): {", ".join(names)}\n\n- 보낸 곳: peer-model-watch(서버)\n- 받는 곳: hq\n- 급함: 다음 정기\n- 종류: 알림\n'
        f'- 한 일: 역할 시험 대기열에 넣음(core/models/trials/queue/) — 서버 role-trial이 6과목 시험 → 과목별 이긴 쪽을 배치표에 반영 → 결과 편지가 뒤따름\n'
        f'- 할 일(전략실): 결과 편지에서 바뀐 자리 확인. 이름만 바뀐 같은 모델이면 queue 파일에 "done" 칸을 넣어 시험을 건너뜀.\n')


def main():
    known = jload(KNOWN, {}) or {}
    out = {'at': now().isoformat(timespec='seconds')}
    for co, fn in (('gemini', agy_models), ('gpt', None)):
        if co == 'gpt':
            if now().date().isoformat() > GPT_LAST:
                out['gpt'] = f'GPT 구독 {GPT_LAST}까지 — 안 봄'
                continue
            names, tries = codex_models()
            json.dump({'at': out['at'], 'names': names, 'tries': tries}, open(CODEX_RAW, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        else:
            names = fn()
        if not names:
            out[co] = '목록 못 읽음 — 건너뜀'
            continue
        old = known.get(co)
        if old is None:   # 처음 본 회사는 기록만(설치 때 한꺼번에 시험하지 않게)
            known[co] = names
            out[co] = f'처음 — {len(names)}개 기록만'
            continue
        new = [n for n in names if n not in old]
        fams = {}
        for n in new:
            if family(n) in {family(o) for o in old}:
                continue   # 이미 아는 계열의 세기 갈래 — 시험 안 함
            fams.setdefault(family(n), []).append(n)
        picked = []
        for f, ns in fams.items():
            pick = next((n for n in ns if n.endswith('-high')), ns[0])
            enqueue(f'{co}:{pick}', 'peer-model-watch')
            picked.append(pick)
        if picked:
            letter(co, picked)
        known[co] = sorted(set(old) | set(names))
        out[co] = f'{len(names)}개 · 새 이름 {len(new)} · 시험 대기 {len(picked)}' + (': ' + ', '.join(picked) if picked else '')
    known['updated'] = out['at']
    json.dump(known, open(KNOWN, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False))


if __name__ == '__main__':
    main()
