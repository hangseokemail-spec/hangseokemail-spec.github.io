#!/usr/bin/env python3
"""쌍둥이 이어받기 — 계정 A가 멈추면 계정 B가 읽고 바로 잇는다(2026-12-29 20:04 석스님 "계정 a와 b는 쌍둥이라고 생각하고").

이어받을 글은 비공개 장부 command/twin/ 에만 둔다(이 저장소는 공개).
  이어받기.md     지금 하는 일, 다음 한 걸음, 그렇게 정한 까닭, 하면 안 되는 것, 기다리는 답. A가 쓴다
  B가-한-일.md    B가 이어받은 동안 한 일. A가 돌아오면 이것부터 읽는다
  files/          B가 못 여는 A 공용 폴더의 지침 사본

  python3 core/a/twin.py now   --ledger <장부>                 남은 양, 지금 누가 하나, 글을 쓴 뒤 바뀐 것
  python3 core/a/twin.py need  --ledger <장부>                 새로 쓸 때인가(끝 코드 0 = 씀, 3 = 안 씀). 예약이 맨 먼저 부른다
  python3 core/a/twin.py brief --ledger <장부>                 오늘 아침 브리프를 누가 내나(끝 코드 0 = A, 3 = B). A 예약이 맨 먼저 부른다
  python3 core/a/twin.py copy  --ledger <장부> --from <폴더>   지침 사본 맞추기
  python3 core/a/twin.py check --ledger <장부>                 칸이 다 있나, 키처럼 보이는 글이 없나
모델을 부르지 않는다. 넘기는 스위치는 core/runner/a_handoff.py.
"""
import argparse, datetime as dt, os, re, shutil, subprocess, sys

HUB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(HUB, 'core', 'runner'))
import a_handoff as H  # noqa: E402

PAGE, DONE = 'command/twin/이어받기.md', 'command/twin/B가-한-일.md'
PARTS = ('## 석스님 말씀', '## 시각이 정해진 일', '## 지금 하는 일', '## 하면 안 되는 것', '## 석스님 답을 기다리는 것', '## A가 돌아오면')
COPY = {'brief/daily': ('.md', '.txt', '.json'), 'brief/daily/tools': ('.py',), 'brief/과거사': ('.md',), 'tistory': ('.md',)}   # 공용 폴더에서 B에게도 있어야 하는 것(바로 아래 파일만)
KEYS = re.compile(r'(?<![A-Za-z])sk-[A-Za-z0-9_-]{12,}|gh[pousr]_[A-Za-z0-9]{16,}|github_pat_\w{16,}|AKIA[0-9A-Z]{12,}|AIza[\w-]{20,}|xox[bp]-[\w-]{10,}|-----BEGIN')


def written(ledger):
    try:
        with open(os.path.join(ledger, PAGE), encoding='utf-8') as f:
            m = re.search(r'^쓴 때: (\S+ \S+)', f.read(), re.M)
        return H.parse_t(m.group(1)) if m else None
    except OSError:
        return None


def need(left, age_h):
    """(쓸까, 까닭). 넉넉하면 하루 한 번, 25% 아래면 부를 때마다."""
    if age_h is None:
        return True, '글이 없음'
    if left is None:
        return age_h >= 5, '남은 양을 모름'
    if left <= 25:
        return age_h >= 2, f'남은 양 {left:.0f}%'
    return age_h >= 20, f'남은 양 {left:.0f}%, 넉넉함'


def files(ledger):
    root = os.path.join(ledger, 'command', 'twin')
    return [os.path.join(d, n) for d, _, ns in os.walk(root) for n in ns]


def bad(ledger):
    out = []
    try:
        page = open(os.path.join(ledger, PAGE), encoding='utf-8').read()
    except OSError:
        return ['이어받기.md가 없음']
    out += [f'칸 없음: {p}' for p in PARTS if p not in page]
    if not written(ledger):
        out.append("'쓴 때: YYYY-MM-DD HH:MM' 줄이 없음")
    if len(page) > 12000:
        out.append(f'너무 김({len(page)}자, 12000자 안쪽)')
    for p in files(ledger):
        if KEYS.search(open(p, encoding='utf-8', errors='replace').read()):
            out.append(f'키처럼 보이는 글: {os.path.relpath(p, ledger)}')
    return out


def copy(ledger, src):
    n = 0
    for rel, ends in COPY.items():
        a, b = os.path.join(src, rel), os.path.join(ledger, 'command/twin/files', rel)
        names = [x for x in os.listdir(a) if x.endswith(ends)]   # 폴더를 못 열면 여기서 멈춘다. 있던 사본은 그대로
        if not names:
            raise SystemExit(f'{a}에 글이 없음. 사본을 그대로 둠')
        os.makedirs(b, exist_ok=True)
        for x in names:
            shutil.copyfile(os.path.join(a, x), os.path.join(b, x))
            n += 1
        for x in {y for y in os.listdir(b) if os.path.isfile(os.path.join(b, y))} - set(names):
            os.remove(os.path.join(b, x))
    return n


def now_text(ledger, now):
    u, hold, lim = H.a_usage(HUB, now), H.b_hold(HUB, now), H.limit_until(HUB, now)
    f = lambda t: t.astimezone(H.KST).strftime('%m/%d %H:%M')  # noqa: E731
    out = [f'지금 {f(now)}']
    out.append(f'A 주간 남은 양 {u[0]:.0f}% ({f(u[1])}에 잼, 초기화 {f(u[2])})' if u else 'A 남은 양 모름(집 PC가 이번 주에 잰 값이 없음)')
    if u and now - u[1] >= H.USAGE_FRESH:
        out.append('위 값은 세 시간 넘게 묵었음. 저절로 넘기지 않음')
    out.append(f'B 쉼: {f(hold[1])}까지' if hold else 'B 쉼 없음')
    tw = H.twin_until(HUB, now)
    if lim:
        out.append(f'넘김 표시 켜짐: {f(lim)}까지 B가 모두 함')
    elif tw:
        out.append(f'B가 이음: {f(tw)}까지 「지금 하는 일」 가운데 맡은 이가 B인 것은 B가 함. 시각이 정해진 일은 A 예약이 함(브리프는 twin.py brief)')
    else:
        out.append('넘김 표시 꺼짐: A가 함')
    if H.a_low(HUB, now):
        out.append('A는 시각이 정해진 일과 석스님 말씀만 한다' + ('. B가 쉬는 동안 남은 양은 아침 브리프 몫' if hold else ''))
    w = written(ledger)
    out.append(f'이어받을 글 쓴 때 {f(w)}' if w else '이어받을 글 없음')
    if w:
        for name, repo in (('허브', HUB), ('장부', ledger)):
            r = subprocess.run(['git', '-C', repo, 'log', f'--since={w.isoformat()}', '--format=%s', '-200'], capture_output=True, text=True)
            rows = [x for x in r.stdout.splitlines() if re.search(r'\(#\d+\)|Merge pull request', x)]
            if rows:
                out.append(f'그 뒤 {name}에 합친 것 {len(rows)}: ' + ' / '.join(x[:70] for x in rows[:15]))
    return '\n'.join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=('now', 'need', 'brief', 'copy', 'check'))
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--from', dest='src', default='/mnt/project-files')
    a = ap.parse_args()
    t = dt.datetime.now(H.KST)
    if a.cmd == 'now':
        print(now_text(a.ledger, t))
    elif a.cmd == 'need':
        u, w = H.a_usage(HUB, t), written(a.ledger)
        yes, why = need(u[0] if u else None, (t - w).total_seconds() / 3600 if w else None)
        print('씀' if yes else '안 씀', '-', why)
        sys.exit(0 if yes else 3)
    elif a.cmd == 'brief':
        who = H.brief_turn(HUB, t)
        print(f'오늘 브리프: {who}')
        sys.exit(3 if who == 'B' else 0)
    elif a.cmd == 'copy':
        print('사본', copy(a.ledger, a.src))
    else:
        b = bad(a.ledger)
        print('\n'.join(b) or '이상 없음')
        sys.exit(1 if b else 0)


if __name__ == '__main__':
    main()
