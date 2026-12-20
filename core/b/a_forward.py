#!/usr/bin/env python3
"""계정 A에서 온 B 일감을 「계정 A 업무 이어받기」(a-takeover)로 넘긴다.
12/20 10:03 석스님 "a쪽에서 넘어온 일 다 계정 a 업무 이어받기 프로젝트로 넘겨.. 그쪽에서 일괄 처리할 수 있게" · "앞으로도 계속".

  python3 core/b/a_forward.py run [--also 파일 이름 …] [--push]   # core/b/inbox → core/signal/a-takeover/inbox (본문 그대로, 머리에 넘김 한 줄)
  python3 core/b/a_forward.py late                                # 넘긴 일감 가운데 마감이 1시간 안이거나 지났는데 아무도 안 잡은 것
  python3 core/b/a_forward.py selftest

넘기지 않는 것: 지금 누가 선점하고 있는 일감(끝나거나 선점이 풀리면 넘어감) · 서버 코드가 쓴 자동 일감('보낸 곳'에 서버, 자산관리사 질문·행동알림·판단요청)
 · 넘김표 정시 몫(*-A한도-* — a-takeover가 B 실행기에 맡겨 둔 것) · 계정 B 자기 일(보낸 곳이 b…·a-takeover).
도는 곳: 깃허브 .github/workflows/a-forward.yml(core/b/inbox에 올라오는 즉시) · B 실행기 회차 처음. 신호선(signal_watch·backup)은 이 일감으로 B를 깨우지 않는다.
"""
import datetime as dt
import glob
import json
import os
import re
import subprocess
import sys

HUB = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
KST = dt.timezone(dt.timedelta(hours=9))
SRC, DST = 'core/b/inbox', 'core/signal/a-takeover/inbox'
AUTO = re.compile(r'-A한도-(?!대행)|wealth-질문|wealth-행동알림|판단요청')
IDENT = ['-c', 'user.name=hangseokemail-spec', '-c', 'user.email=hangseokemail-spec@users.noreply.github.com']


def now():
    return dt.datetime.now(KST)


def field(txt, name):
    m = re.search(rf'^\s*[-*]\s*\**{name}\**\s*:\s*(.*)$', txt, re.M)
    return m.group(1).replace('*', '').strip() if m else ''


def from_a(name, txt):
    """계정 A(전략실·A 프로젝트·클로드 A)가 보낸 일감인가."""
    who = re.split(r'·\s*받는 곳', field(txt, '보낸 곳'))[0].strip()
    if not who or AUTO.search(name) or '서버' in who or re.match(r'(b\b|b-|B |계정 B|a-takeover)', who):
        return False
    return bool(re.match(r'(hq|전략실|본부|지휘|ai-link|클로드 A|듀엣 A)', who) or re.search(r'계정 A|클로드 A|듀엣 A', who))


def held(name):
    """살아 있는 선점이 있나."""
    try:
        with open(os.path.join(HUB, 'core', 'claims', f'b-{name[:-3]}.json'), encoding='utf-8') as f:
            return dt.datetime.fromisoformat(json.load(f)['until']) > now()
    except (OSError, ValueError, KeyError):
        return False


def read(p):
    with open(os.path.join(HUB, p), encoding='utf-8') as f:
        return f.read()


def done(txt):
    return bool(re.search(r'^\s*(?:[-*>]\s*)?\**처리\**\s*:', txt, re.M))


def run(also=(), push=False):
    moved = []
    for p in sorted(glob.glob(os.path.join(HUB, SRC, '*.md'))):
        n = os.path.basename(p)
        txt = read(f'{SRC}/{n}')
        if done(txt) or held(n) or not (from_a(n, txt) or n in also):
            continue
        os.makedirs(os.path.join(HUB, DST), exist_ok=True)
        with open(os.path.join(HUB, DST, n), 'w', encoding='utf-8') as f:
            f.write(f'넘김: {now():%Y-%m-%d %H:%M} B 편지함 → a-takeover(석스님 12/20 10:03 "a쪽에서 넘어온 일 다 계정 a 업무 이어받기 프로젝트로 넘겨"). '
                    f'잡을 때 `python3 core/tools/claim.py take b-{n[:-3]} --by "a-takeover"`\n' + txt)
        os.remove(p)
        moved.append(n)
        print('넘김', n)
    if not moved:
        print('넘길 일감 없음')
        return 0
    if push:
        g = lambda *a: subprocess.run(['git', *a], cwd=HUB, capture_output=True, text=True)   # noqa: E731
        g('add', '-A', '--', SRC, DST)
        g(*IDENT, 'commit', '-q', '-m', f'A 일감 {len(moved)}장을 「계정 A 업무 이어받기」로 넘김')
        for _ in range(5):
            if g(*IDENT, 'pull', '-q', '--rebase', 'origin', 'main').returncode == 0 and g('push', '-q', 'origin', 'HEAD:main').returncode == 0:
                print('올림')
                return 0
            g('rebase', '--abort')
        print('올리기 실패')
        return 1
    return 0


def deadline(txt):
    m = re.search(r'(20\d\d-\d\d-\d\d)(?:\s*\([^)]*\))?\s+(\d{1,2}:\d\d)', field(txt, '마감') or (re.search(r'마감\s*[^\n]*', txt) or [''])[0])
    try:
        return dt.datetime.strptime(' '.join(m.groups()), '%Y-%m-%d %H:%M').replace(tzinfo=KST) if m else None
    except ValueError:
        return None


def late(t=None):
    t, out = t or now(), []
    for p in sorted(glob.glob(os.path.join(HUB, DST, '*.md'))):
        n = os.path.basename(p)
        txt = read(f'{DST}/{n}')
        d = deadline(txt)
        if txt.startswith('넘김:') and not done(txt) and not held(n) and d and d - t <= dt.timedelta(hours=1):
            out.append((n, d))
    return out


def selftest():
    global HUB
    import tempfile
    T = [from_a('x.md', f'# 제목\n- 보낸 곳: {w}\n') for w in ('hq(전략실)', '계정 A 「석스 금융 앱 순환 관리실」 · 받는 곳: b', '클로드 A(작업실 스레드)', 'ai-link(계정 A 프로젝트 「AI 연결·보고 관리실」)',
                                                                       '프로젝트 「아이들의 성장 앨범」(계정 A)', '**hq(듀엣 A 「일-이어받기」)**')]
    T += [not from_a('x.md', f'- 보낸 곳: {w}\n') for w in ('hq(서버 코드)', '서버 wealth-judge-req(자동)', 'b(해석실 — x)', 'b(B 실행기 — 전략실 인계)', 'b-duet(계정 B 듀엣)', 'a-takeover(계정 B 「계정 A 업무 이어받기」)', '')]
    T += [not from_a('20261221-0540-A한도-brief.md', '- 보낸 곳: hq\n'), from_a('20261220-0946-A한도-대행-시작.md', '- 보낸 곳: hq\n'), not from_a('a-wealth-질문-1.md', '- 보낸 곳: hq\n')]
    HUB = tempfile.mkdtemp()
    for d in (SRC, 'core/claims'):
        os.makedirs(os.path.join(HUB, d))
    w = lambda p, s: open(os.path.join(HUB, p), 'w', encoding='utf-8').write(s)   # noqa: E731
    w(f'{SRC}/1.md', '# 가\n- 보낸 곳: hq\n- 마감: **2026-12-20 13:00 KST**\n')
    w(f'{SRC}/2.md', '# 나\n- 보낸 곳: hq\n')
    w('core/claims/b-2.json', json.dumps({'until': (now() + dt.timedelta(hours=1)).isoformat()}))
    w(f'{SRC}/3.md', '# 다\n- 보낸 곳: b(해석실)\n')
    w(f'{SRC}/4.md', '# 라\n- 보낸 곳: b\n')
    run(also=('4.md',))
    T += [sorted(os.listdir(os.path.join(HUB, SRC))) == ['2.md', '3.md'], sorted(os.listdir(os.path.join(HUB, DST))) == ['1.md', '4.md'], '# 가\n- 보낸 곳: hq' in read(f'{DST}/1.md')]
    S = lambda h: dt.datetime(2026, 12, 20, h, 0, tzinfo=KST)   # noqa: E731
    T += [late(S(11)) == [], [x[0] for x in late(S(12))] == ['1.md']]
    print(f'통과 {len(T)}' if all(T) else ('틀림', [i for i, x in enumerate(T) if not x]))
    return 0 if all(T) else 1


def main(a):
    if a[:1] == ['selftest']:
        return selftest()
    if a[:1] == ['run']:
        return run([x for x in a[1:] if x.endswith('.md')], '--push' in a)
    if a[:1] == ['late']:
        L = late()
        for n, d in L:
            print(f'{d:%m/%d %H:%M} {DST}/{n}')
        print(f'늦는 일감 {len(L)}')
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
