#!/usr/bin/env python3
"""seoks_codex.py 실제 호출 시험(서버, 12/13 계정 B) — 갈래마다 모델을 실제로 불러 'OK' 한 단어를 받는지 본다.

  python3 core/tools/codex_pick_test.py          # 시험 → core/ops/codex_pick_test.json
① 갈래별 사슬(CHAINS)의 모델 전부를 -m 직접 지정으로 한 번씩(어느 모델이 이 계정에서 되는지)
② --task 갈래마다 자동 선택(직접 지정 없이)으로 한 번씩 — 고른 모델·종료 코드·초
③ 직접 지정 최우선: --task deep 에 -m gpt-6-luna 를 주면 luna로 도는지
④ 표준 입력(-) 자동 분류: '코드 리팩터' 문장을 표준 입력으로 → code 갈래로 가는지
⑤ 예전 호출 그대로(권한 -s read-only·웹 검색 -c·--output-last-message)가 지나가는지 — ②가 이 꼴로 부름
키·토큰 줄은 남기지 않는다.
"""
import datetime as dt, json, os, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(ROOT, 'core', 'ops', 'codex_pick_test.json')
WRAP = os.path.join(HERE, 'seoks_codex.py')
sys.path.insert(0, HERE)
import seoks_codex as SC  # noqa: E402

KST = dt.timezone(dt.timedelta(hours=9))
ASK = 'Reply with exactly the single word: OK'
BASE = ['--skip-git-repo-check', '-s', 'read-only', '-c', 'tools.web_search=true']


def clean(s):
    return [l for l in (s or '').splitlines() if 'token' not in l.lower() and 'key' not in l.lower()]


def call(pre, exec_args, stdin=None, timeout=240):
    work = tempfile.mkdtemp()
    subprocess.run(['git', 'init', '-q'], cwd=work)
    last = os.path.join(work, 'last.txt')
    args = [sys.executable, WRAP, *pre, '--', *BASE, '--output-last-message', last, *exec_args]
    t0 = time.time()
    try:
        r = subprocess.run(args, cwd=work, input=stdin, capture_output=True, text=True, timeout=timeout)
        ans = open(last, encoding='utf-8').read().strip() if os.path.exists(last) else ''
        pickline = next((l for l in (r.stderr or '').splitlines() if l.startswith('seoks_codex:')), '')
        return {'rc': r.returncode, 'ok': r.returncode == 0 and 'OK' in ans.upper(), 'answer': ans[:40],
                'sec': round(time.time() - t0, 1), 'pick': pickline[len('seoks_codex: '):] if pickline else 'explicit',
                'tail': ' / '.join(clean(r.stdout + r.stderr)[-3:])[-300:] if r.returncode else ''}
    except subprocess.TimeoutExpired:
        return {'rc': None, 'ok': False, 'sec': timeout, 'tail': f'{timeout}초 넘음'}


def main():
    res = {'at': dt.datetime.now(KST).isoformat(timespec='seconds'), 'models': SC.MODELS, 'chains': SC.CHAINS,
           'known': sorted(SC.known_models() or []), 'explicit_models': {}, 'auto': {}, 'checks': {}}
    for m in sorted({m for c in SC.CHAINS.values() for m in c}):
        res['explicit_models'][m] = call([], ['-m', m, ASK])
        print('model', m, res['explicit_models'][m].get('ok'), res['explicit_models'][m].get('sec'), flush=True)
    for t in [*SC.MODELS, 'default']:
        res['auto'][t] = call(['--task', t], [ASK])
        print('task', t, res['auto'][t].get('pick'), res['auto'][t].get('ok'), flush=True)
    r = call(['--task', 'deep'], ['-m', 'gpt-6-luna', ASK])
    res['checks']['explicit_first'] = dict(r, pass_=r.get('pick') == 'explicit' and r.get('ok'))
    r = call([], ['-'], stdin='코드 리팩터 시험입니다. ' + ASK)
    res['checks']['stdin_auto'] = dict(r, pass_=r.get('pick', '').startswith('task=code') and r.get('ok'))
    # 갈래별 실제로 쓸 모델(자동 선택이 된 것, 안 되면 사슬에서 되는 첫 모델)
    use = {}
    for t, chain in SC.CHAINS.items():
        a = res['auto'].get(t) or {}
        use[t] = a.get('pick', '').split('model=')[-1] if a.get('ok') else next((m for m in chain if (res['explicit_models'].get(m) or {}).get('ok')), None)
    res['use'] = use
    res['all_ok'] = all(use.values()) and all(c.get('pass_') for c in res['checks'].values())
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(res, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('use', use, 'all_ok', res['all_ok'])
    return 0


if __name__ == '__main__':
    sys.exit(main())
