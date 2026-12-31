#!/usr/bin/env python3
"""회사마다 새 실적 발표를 읽는 AI를 정하고, 오퍼스를 구독으로 부른다.

12/29 10:21 석스님 "아스트라보다 너 토큰양이 더 많으니 아스트라랑 너랑 토큰 소모량이 비슷하게 짜. 지금은 아스트라가 너무 큰 짐이네"
- 표는 core/radar/api/readers.json. 한 회사는 늘 같은 AI가 읽고, 약속과 결과도 그 AI가 잇는다. 없던 회사는 지금까지 적게 맡은 쪽에 더한다.
- 오퍼스는 서버의 Antigravity 구독(agy)으로 부른다. 유료 API는 쓰지 않는다. 막히면 부른 쪽이 아스트라로 바꿔 읽는다.

  python3 core/radar/readers.py build --ledger <장부>     표를 처음 만들거나 새 회사를 더한다. 이미 정한 회사는 바꾸지 않는다
  python3 core/radar/readers.py show
"""
import argparse, collections, glob, json, os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.dirname(os.path.dirname(HERE))
TABLE = os.path.join(HERE, 'api', 'readers.json')
AIS = ('astra', 'opus')
ARG = 115000        # 물음 한 덩이의 한도(리눅스 인자 128KB 안쪽)


def table():
    try:
        with open(TABLE, encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return {'about': '회사마다 새 실적 발표를 읽는 AI. 정한 뒤에는 바꾸지 않는다. 고치는 코드 core/radar/readers.py', 'companies': {}}


def save(d):
    os.makedirs(os.path.dirname(TABLE), exist_ok=True)
    with open(TABLE, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
        f.write('\n')


def add(c, t):
    n = collections.Counter(c.values())
    c[t] = min(AIS, key=lambda a: (n[a], c and list(c.values())[-1] == a))


def who(t):
    """이 회사를 읽는 AI. 처음 보는 회사면 표에 더한다."""
    d = table()
    if t not in d['companies']:
        add(d['companies'], t)
        save(d)
    return d['companies'][t]


def build(ledger):
    """발표일 차례로 번갈아 놓는다. 석 달 뒤에도 비슷한 차례로 발표하니 몰리는 날에도 반씩 된다."""
    last = {}
    for p in glob.glob(os.path.join(ledger, 'digest/calls/????-??-??-*.json')):
        b = os.path.basename(p)[:-5]
        last[b[11:]] = max(last.get(b[11:], ''), b[:10])
    d = table()
    for t in sorted(last, key=lambda t: (last[t], t)):
        if t not in d['companies']:
            add(d['companies'], t)
    save(d)
    days = collections.defaultdict(collections.Counter)
    for t, day in last.items():
        days[day][d['companies'][t]] += 1
    worst = max((abs(c['astra'] - c['opus']) for c in days.values()), default=0)
    print(dict(collections.Counter(d['companies'].values())), '하루 안에서 가장 크게 벌어진 차이', worst)


def model(names, effort='medium'):
    """이름 목록에서 가장 새 오퍼스."""
    ms = [m for m in names if re.fullmatch(rf'claude-opus-[\d-]+-{effort}', m)]
    return max(ms, key=lambda m: [int(x) for x in re.findall(r'\d+', m)]) if ms else None


def opus(prompt, timeout_s=900):
    """물음 하나 → (답 글, 모델, {in, cached, out}). 안 되면 RuntimeError."""
    sys.path.insert(0, os.path.join(HUB, 'core/agents/tasks'))
    import run as R
    try:
        out = subprocess.run(R.agy_cmd(['models']), capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL, cwd=tempfile.gettempdir()).stdout
    except (OSError, subprocess.TimeoutExpired) as e:
        raise RuntimeError(f'agy를 부르지 못함: {type(e).__name__}') from e
    m = model(re.findall(r'claude-[\w-]+', out))
    if not m:
        raise RuntimeError('agy 목록에 오퍼스가 없음')
    work = tempfile.mkdtemp(prefix='opus-')
    try:
        raw = prompt.encode()
        body = prompt
        if len(raw) > ARG:      # 넘치는 뒷부분은 읽기 전용 파일로 나눠 둔다
            parts, buf = [], ''
            for ln in prompt.splitlines(keepends=True):
                if len((buf + ln).encode()) > 60000 and buf:
                    parts.append(buf)
                    buf = ''
                buf += ln
            parts.append(buf)
            for i, x in enumerate(parts, 1):
                with open(os.path.join(work, f'{i}.md'), 'w', encoding='utf-8') as f:
                    f.write(x)
            body = f'작업 폴더의 1.md부터 {len(parts)}.md까지 차례로 끝까지 읽고, 거기 적힌 일을 그대로 한다. 파일 읽기 도구만 쓴다.'
        body += '\n\n터미널 명령, 웹, 파일 쓰기는 쓰지 않는다. 답은 JSON 하나만 쓴다.'
        R.lock_ro(work)
        r = R.run_gemini_cli(body, 'text', timeout_s, model=m, cwd=work, extra_args=['--disable-slash-commands', '--settings', '{}'], clean_env=True)
    finally:
        R.drop_dir(work)
    if r.get('error'):
        raise RuntimeError(f"오퍼스 답 없음: {r['error'][:200]}")
    u = r.get('usage') or {}
    cached = int(u.get('cache_read_tokens') or 0)
    return r['text'], m, {'in': int(u.get('input_tokens') or 0), 'cached': cached, 'out': int(u.get('output_tokens') or 0) + int(u.get('thinking_tokens') or 0)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('do', choices=['build', 'show'])
    ap.add_argument('--ledger', default='.')
    a = ap.parse_args()
    if a.do == 'build':
        return build(a.ledger)
    c = table()['companies']
    print({x: [t for t, w in c.items() if w == x] for x in AIS})


if __name__ == '__main__':
    main()
