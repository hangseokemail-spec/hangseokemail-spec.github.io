#!/usr/bin/env python3
"""계정 A에서 온 B 일감을 「계정 A 업무 이어받기」(a-takeover)로 넘긴다.
12/20 10:03 석스님 "a쪽에서 넘어온 일 다 계정 a 업무 이어받기 프로젝트로 넘겨.. 그쪽에서 일괄 처리할 수 있게" · "앞으로도 계속".

  python3 core/b/a_forward.py run [--also 파일 이름 …] [--push]   # core/b/inbox → core/signal/a-takeover/inbox (본문 그대로, 머리에 넘김 한 줄)
  python3 core/b/a_forward.py late                                # 넘긴 일감 가운데 마감이 1시간 안이거나 지났는데(마감 없는 '즉시'는 3시간) 아무도 안 잡은 것
  python3 core/b/a_forward.py net                                 # 서버 안전망 — 새로 늦은 것이 있으면 core/b/inbox에 목록 한 장(B를 깨움)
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
SOON = dt.datetime(2027, 1, 4, 20, 0, tzinfo=KST)   # 정기 줍기를 끈 뒤(1/2 석스님): 이때부터 온 일감은 5분 안에 안 잡히면 B를 부른다. 그 전 것은 예전 규칙
WAIT = dt.timedelta(minutes=5)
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
    if field(txt, '바로 B').startswith('예'):   # 12/25 10:50 석스님 "무거운 작업들 다 b로 넘겨.. 병렬로 동시에 빠르게" — B 즉시 회차가 한 장씩 바로 잡게(a-takeover는 몰아서 처리)
        return False
    if re.search(r'^\s*[-*]\s*\**실행\**\s*:\s*API', txt, re.M):   # 서버 API 실행기는 core/b/inbox만 본다 — 옮기면 아무도 못 찾는다(12/22)
        return False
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


def stamp(name):
    m = re.match(r'(\d{8}-\d{4})', name)
    try:
        return dt.datetime.strptime(m.group(1), '%Y%m%d-%H%M').replace(tzinfo=KST) if m else None
    except ValueError:
        return None


def deadline(txt, name=''):
    """마감 시각. '- 마감:' 줄 → 줄 머리 '마감:' → '급함' 줄의 '(마감 …)' 순서로만 본다 — 제목이나 본문에 인용된 앞 일감의 마감은 읽지 않는다.
    '12/21 20:00'처럼 연도가 없으면 편지 이름의 연도(12월 편지의 1월 마감은 다음 해)."""
    line = field(txt, '마감') or next(iter(re.findall(r'^\s*마감\s*:\s*(.+)$', txt, re.M)), '') or next(iter(re.findall(r'마감\s*([^\n)]*)', field(txt, '급함'))), '')
    line = line.replace('*', '')
    m = re.search(r'(20\d\d)-(\d\d)-(\d\d)(?:\s*\([^)]*\))?\s+(\d{1,2}):(\d\d)', line)
    try:
        if m:
            return dt.datetime(*map(int, m.groups()), tzinfo=KST)
        m, s = re.search(r'(?<!\d)(\d{1,2})/(\d{1,2})(?:\s*\([^)]*\))?\s+(\d{1,2}):(\d\d)', line), stamp(name)
        if m and s:
            mo, d, h, mi = map(int, m.groups())
            return dt.datetime(s.year + (mo < s.month - 6), mo, d, h, mi, tzinfo=KST)
    except ValueError:
        pass
    return None


def when(txt):
    m = re.search(r'(\d{4})-(\d{2})-(\d{2})(?:\s*\([^)]*\))?\s+(\d{1,2}):(\d{2})', field(txt, '할 때'))
    try:
        return dt.datetime(*map(int, m.groups()), tzinfo=KST) if m else None
    except ValueError:
        return None


def scan(t=None):
    """a-takeover 편지함에서 처리 줄도 살아 있는 선점도 없는 것 → (늦음, 묵음).
    늦음 = 마감이 1시간 안이거나 지남, 또는 마감 없는 '즉시'가 3시간 넘음 — B가 대신 한다.
    SOON 뒤에 온 것은 급함과 상관없이 5분 동안 아무도 안 잡으면 늦음(정기 줍기가 없어 받을 곳이 비지 않게, 1/2).
    묵음 = 그 밖에 24시간 넘은 것(급하지 않은 일감·공지) — 목록만. 대신 하지 않는다(12/20 석스님 "그쪽에서 일괄 처리").
    12/22: 예전엔 '넘김:'으로 시작하는 편지만 봐서, 규칙대로 이 편지함에 바로 쓴 편지는 마감이 지나도 안 걸렸다(23장 중 22장)."""
    t, out, stale = t or now(), [], []
    for p in sorted(glob.glob(os.path.join(HUB, DST, '*.md'))):
        n = os.path.basename(p)
        txt = read(f'{DST}/{n}')
        if done(txt) or held(n):
            continue
        d, s = deadline(txt, n), stamp(n)
        notice = '공지' in n or '공지' in field(txt, '종류')
        if not notice and s and s >= SOON:
            at = max(s + WAIT, when(txt) or s)   # '할 때'가 앞날이면 그때
            if at <= t:
                out.append((n, d or at))
        elif not notice and d is None and s and field(txt, '급함').startswith('즉시') and t - s >= dt.timedelta(hours=3):
            out.append((n, s + dt.timedelta(hours=3)))
        elif not notice and d and d - t <= dt.timedelta(hours=1):
            out.append((n, d))
        elif s and t - s >= dt.timedelta(hours=24):
            stale.append((n, s))
    return out, stale


def late(t=None):
    return scan(t)[0]


def net(t=None):
    """서버 안전망(작업 a-late, 15분마다·토큰 0): 새로 늦은 일감이 있으면 목록 한 장을 core/b/inbox에 써서 B 실행기를 깨운다.
    같은 일감은 24시간에 한 번만 올리고, 하루 4장까지(SOON 뒤에는 12장)."""
    t = t or now()
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'runner'))
    try:
        import a_handoff
        hold = a_handoff.b_hold(HUB, t)
    except Exception as e:  # noqa: BLE001 — 판단이 깨져도 안전망은 그대로 돈다
        hold = None
        print('안전망: 쉼 창 판단 오류', e.__class__.__name__)
    if hold:
        print('안전망: 계정 B 쉼 창이라 끝날 때까지 쓰지 않음')
        return 0
    seen, today = set(), 0
    for p in glob.glob(os.path.join(HUB, SRC, '*-a-takeover-안전망.md')) + glob.glob(os.path.join(HUB, SRC, 'done', '*-a-takeover-안전망.md')):
        s = stamp(os.path.basename(p))
        if s and t - s < dt.timedelta(hours=24):
            seen |= set(re.findall(r'^\s*- `([^`]+)`', open(p, encoding='utf-8').read(), re.M))
        today += bool(s and s.date() == t.date())
    new = [(n, d) for n, d in late(t) if n not in seen]
    cap = 12 if t >= SOON else 4
    if not new or today >= cap:
        print(f'안전망: 새로 늦은 일감 {len(new)}장' + (f' — 오늘 {cap}장을 다 써서 내일' if new else ''))
        return 0
    name = f'{t:%Y%m%d-%H%M}-a-takeover-안전망.md'
    with open(os.path.join(HUB, SRC, name), 'w', encoding='utf-8') as f:
        f.write(f'# 안전망 — 기다리는 a-takeover 일감 {len(new)}장\n'
                '- 보낸 곳: 서버 안전망(a_forward.py net — a-takeover 편지함)\n- 할 때: 바로\n- 급함: 즉시\n'
                f'- 결과 둘 곳: 일감마다 적힌 곳\n- 할 일: 아래를 위에서부터 한 장씩 — `python3 core/tools/claim.py take b-<파일> --by "<내 이름>"`(1이면 건너뜀) → '
                '이미 끝났거나 뒤 편지가 대신한 일이면(결과 파일·최근 커밋으로 확인) 다시 하지 말고 까닭 한 줄로 닫기, 아니면 그 일감대로 → '
                f'일감 맨 위에 `처리:` 줄 → `git mv`로 `{DST}/done/`. 한 회차에 다 못 하면 한 데까지만 닫고 이 편지의 남은 줄은 그대로 둔다.\n\n'
                + '\n'.join(f'- `{n}` 마감 {d:%m/%d %H:%M}' for n, d in new) + '\n')
    print(f'안전망: {name} — {len(new)}장')
    return 0


def selftest():
    global HUB
    import tempfile
    T = [from_a('x.md', f'# 제목\n- 보낸 곳: {w}\n') for w in ('hq(전략실)', '계정 A 「석스 금융 앱 순환 관리실」 · 받는 곳: b', '클로드 A(작업실 스레드)', 'ai-link(계정 A 프로젝트 「AI 연결·보고 관리실」)',
                                                                       '프로젝트 「아이들의 성장 앨범」(계정 A)', '**hq(듀엣 A 「일-이어받기」)**')]
    T += [not from_a('x.md', f'- 보낸 곳: {w}\n') for w in ('hq(서버 코드)', '서버 wealth-judge-req(자동)', 'b(해석실 — x)', 'b(B 실행기 — 전략실 인계)', 'b-duet(계정 B 듀엣)', 'a-takeover(계정 B 「계정 A 업무 이어받기」)', '')]
    T += [not from_a('x.md', '- 보낸 곳: 계정 A 「금융」\n- 바로 B: 예(석스님 12/25)\n'), from_a('x.md', '- 보낸 곳: 계정 A 「금융」\n- 바로 B: 아니오\n')]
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
    # 12/22: 바로 쓴 편지·연도 없는 마감·제목의 '마감'·마감 없는 즉시·공지·인용된 마감
    D = lambda s, n='20261220-0800-x.md': deadline(s, n)   # noqa: E731
    E = lambda *a: dt.datetime(*a, tzinfo=KST)   # noqa: E731
    T += [D('# 가\n- 마감: 월 12/21 20:00 KST\n') == E(2026, 12, 21, 20, 0), D('- 마감: 1/3 09:00\n') == E(2027, 1, 3, 9, 0),
          D('# 점검과 마감 넘김\n- 급함: 즉시 (마감 2026-12-22 06:00 KST — 첫 쓰임)\n') == E(2026, 12, 22, 6, 0),
          D('마감: 12/21 16:00 KST (늦어도 …)\n') == E(2026, 12, 21, 16, 0), D('- 급함: 즉시\n앞 일감(마감 2026-12-22 02:40)은 닫음\n') is None,
          D('- 마감: 없음\n') is None]
    for f in os.listdir(os.path.join(HUB, DST)):
        os.remove(os.path.join(HUB, DST, f))
    w(f'{DST}/20261220-0800-가.md', '- 보낸 곳: hq\n- 급함: 즉시\n')
    w(f'{DST}/20261220-0801-나.md', '- 보낸 곳: hq\n- 급함: 다음 정기\n')
    w(f'{DST}/20261220-0802-공지.md', '- 보낸 곳: hq\n- 급함: 즉시\n')
    w(f'{DST}/20261220-0803-다.md', '- 급함: 즉시\n- 처리: 끝\n')
    T += [[x[0] for x in late(S(10))] == [], [x[0] for x in late(S(11))] == ['20261220-0800-가.md'],
          [x[0] for x in scan(E(2026, 12, 21, 9, 0))[1]] == ['20261220-0801-나.md', '20261220-0802-공지.md']]
    T += [not from_a('x.md', '- 보낸 곳: hq\n- 실행: API(서버)\n'), from_a('x.md', '- 보낸 곳: hq\n- 실행: B만\n')]
    net(S(12))
    L = glob.glob(os.path.join(HUB, SRC, '*안전망*'))
    T += [len(L) == 1 and '`20261220-0800-가.md`' in open(L[0], encoding='utf-8').read() and not from_a(L[0], open(L[0], encoding='utf-8').read())]
    net(S(13))
    T += [len(glob.glob(os.path.join(HUB, SRC, '*안전망*'))) == 1]
    # 1/2: SOON 뒤에 온 일감은 급함 칸과 상관없이 5분 뒤, 공지는 빼고, '할 때'는 지킨다
    for f in glob.glob(os.path.join(HUB, DST, '*')) + glob.glob(os.path.join(HUB, SRC, '*안전망*')):
        os.remove(f)
    w(f'{DST}/20270104-2100-가.md', '- 보낸 곳: 계정 A\n- 급함: 다음 정기\n')
    w(f'{DST}/20270104-2101-공지.md', '- 보낸 곳: 계정 A\n')
    w(f'{DST}/20270104-2102-나.md', '- 보낸 곳: 계정 A\n- 할 때: 2027-01-05 09:00\n')
    w(f'{DST}/20270104-2103-다.md', '- 보낸 곳: 계정 A\n- 마감: 2027-01-08 09:00\n')
    w(f'{DST}/20270104-1900-옛것.md', '- 보낸 곳: 계정 A\n- 급함: 다음 정기\n')
    N = lambda t: [x[0][14:-3] for x in late(t)]   # noqa: E731
    T += [N(E(2027, 1, 4, 21, 4)) == [], N(E(2027, 1, 4, 21, 35)) == ['가', '다'], N(E(2027, 1, 5, 9, 0)) == ['가', '나', '다']]
    print(f'통과 {len(T)}' if all(T) else ('틀림', [i for i, x in enumerate(T) if not x]))
    return 0 if all(T) else 1


def main(a):
    if a[:1] == ['selftest']:
        return selftest()
    if a[:1] == ['run']:
        return run([x for x in a[1:] if x.endswith('.md')], '--push' in a)
    if a[:1] == ['net']:
        return net()
    if a[:1] == ['late']:
        L, stale = scan()
        for n, d in L:
            print(f'{d:%m/%d %H:%M} {DST}/{n}')
        print(f'늦는 일감 {len(L)}')
        if stale:
            print(f'묵은 편지 {len(stale)}(하루 넘음 — 목록만, 대신 하지 않음): ' + ' · '.join(n for n, _ in stale))
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
