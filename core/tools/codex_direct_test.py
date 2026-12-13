#!/usr/bin/env python3
"""Codex 모델 하나 직접 호출 시험 — 자동 대체 없이(12/13 석스님: GPT-6.3 Astra는 Codex CLI 0.177.1 이상 필요).

  python3 core/tools/codex_direct_test.py gpt-6.3-astra --need 0.177.1 --before "<업데이트 전 판>" [--apply deep]
→ core/ops/codex_direct_test.json. 판이 --need 이상이고 직접 호출이 'OK'를 받으면 성공.
--apply deep: 성공했을 때만 core/ops/codex_pick_test.json 의 use.deep 을 그 모델로(seoks_codex.py가 먼저 읽음 → 어려운 일 기본 모델 전환).
실패하면 아무것도 바꾸지 않는다(어려운 일은 지금 모델 그대로). 키·토큰 줄은 남기지 않는다.
"""
import datetime as dt, json, os, re, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(ROOT, 'core', 'ops', 'codex_direct_test.json')
PICK = os.path.join(ROOT, 'core', 'ops', 'codex_pick_test.json')
WRAP = os.path.join(HERE, 'seoks_codex.py')
KST = dt.timezone(dt.timedelta(hours=9))
A = sys.argv[1:]


def arg(name, d=None):
    return A[A.index(name) + 1] if name in A and A.index(name) + 1 < len(A) else d


def ver(s):
    m = re.search(r'(\d+)\.(\d+)\.(\d+)', s or '')
    return tuple(int(x) for x in m.groups()) if m else None


def clean(s):
    return [l for l in (s or '').splitlines() if 'token' not in l.lower() and 'key' not in l.lower()]


def main():
    model = A[0]
    need = arg('--need', '0.0.0')
    v = subprocess.run(['codex', '--version'], capture_output=True, text=True, timeout=60)
    now_v = (v.stdout or v.stderr).strip()
    res = {'at': dt.datetime.now(KST).isoformat(timespec='seconds'), 'model': model, 'need': need,
           'version_before': arg('--before'), 'version_after': now_v,
           'version_ok': bool(ver(now_v) and ver(now_v) >= ver(need))}
    work = tempfile.mkdtemp()
    subprocess.run(['git', 'init', '-q'], cwd=work)
    last = os.path.join(work, 'last.txt')
    t0 = time.time()
    try:  # 직접 지정(-m) — seoks_codex.py는 직접 지정이면 모델을 건드리지 않고, 실패해도 다른 모델로 넘기지 않는다
        r = subprocess.run([sys.executable, WRAP, '--', '-m', model, '--skip-git-repo-check', '-s', 'read-only',
                            '--output-last-message', last, 'Reply with exactly the single word: OK'],
                           cwd=work, capture_output=True, text=True, timeout=300)
        ans = open(last, encoding='utf-8').read().strip() if os.path.exists(last) else ''
        res.update(rc=r.returncode, answer=ans[:40], sec=round(time.time() - t0, 1),
                   warn=[l[:200] for l in clean(r.stderr) if 'metadata' in l.lower() or 'not found' in l.lower()][:3],
                   tail=' / '.join(clean(r.stdout + r.stderr)[-3:])[-300:] if r.returncode else '')
        res['call_ok'] = r.returncode == 0 and 'OK' in ans.upper() and not res['warn']
    except subprocess.TimeoutExpired:
        res.update(rc=None, call_ok=False, tail='300초 넘음')
    res['ok'] = res['version_ok'] and res['call_ok']
    task = arg('--apply')
    if res['ok'] and task:
        p = json.load(open(PICK, encoding='utf-8'))
        old = (p.get('use') or {}).get(task)
        p.setdefault('use', {})[task] = model
        p.setdefault('notes', []).append(f"{res['at']} {task}: {old} → {model} (codex_direct_test 직접 호출 성공, CLI {now_v}). "
                                         "석스님 12/13: 표준 속도에서 6.2 Astra 대비 구독 사용량 약 3배")
        json.dump(p, open(PICK, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        res['applied'] = f'{task}: {old} → {model}'
    json.dump(res, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
