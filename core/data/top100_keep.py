"""TOP100 일봉 되돌림 막기(12/25 총점검 2번).

12/25 10:16 top100 일봉이 98종목 모두 12/24 → 12/23으로 뒤로 갔다. update_daily.py가 야후가 준 봉을
그대로 덮어써서, 야후가 하루 늦은 봉을 주면 이미 받아 둔 새 봉이 사라진다.

  python3 core/data/top100_keep.py snap <data 폴더> <기록 파일>   # 돌리기 전 종목마다 마지막 날짜
  python3 core/data/top100_keep.py fix  <data 폴더> <기록 파일>   # 돌린 뒤 날짜가 앞으로 간 종목은 이전 파일로 되돌림
  python3 core/data/top100_keep.py restore <data 폴더> <커밋>  # 그 커밋의 봉이 지금보다 새것인 종목만 그 커밋 것으로(한 번 되살리기)
  python3 core/data/top100_keep.py quotes <data 폴더>          # update_quotes 뒤: 시세 줄이 일봉보다 옛날인 종목은 일봉 종가로
  python3 core/data/top100_keep.py ok   <data 폴더> <거래일>     # 이미 모든 종목이 그 거래일이면 0(건너뛰기), 아니면 3

fix는 되돌린 종목의 bases.json 칸도 이전 값으로 돌리고 health.json의 late·ok를 다시 계산한다.
data 폴더는 git 사본이어야 한다(되돌리는 원본은 HEAD).
"""
import json, os, subprocess, sys


def last_dates(d):
    out = {}
    h = os.path.join(d, 'hist')
    for n in sorted(os.listdir(h)) if os.path.isdir(h) else []:
        if not n.endswith('.json'):
            continue
        try:
            b = json.load(open(os.path.join(h, n), encoding='utf-8')).get('bars') or []
        except (OSError, ValueError):
            continue
        if b:
            out[n[:-5]] = b[-1][0]
    return out


def head_json(d, rel, ref='HEAD'):
    try:
        return json.loads(subprocess.run(['git', '-C', d, 'show', ref + ':' + rel], capture_output=True, text=True, check=True).stdout)
    except (subprocess.CalledProcessError, ValueError):
        return None


def fix(d, snap, ref='HEAD'):
    before = json.load(open(snap, encoding='utf-8')) if isinstance(snap, str) else snap
    now = last_dates(d)
    back = sorted(t for t, v in before.items() if t in now and now[t] < v)
    if not back:
        print('일봉 되돌림 없음')
        return 0
    for t in back:
        subprocess.run(['git', '-C', d, 'checkout', ref, '--', f'hist/{t}.json'], check=True)
    bp = os.path.join(d, 'bases.json')
    old_b = head_json(d, 'bases.json', ref) or {}
    try:
        bases = json.load(open(bp, encoding='utf-8'))
    except (OSError, ValueError):
        bases = {}
    for t in back:
        if t in old_b:
            bases[t] = old_b[t]
    json.dump(bases, open(bp, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    hp = os.path.join(d, 'health.json')
    h = json.load(open(hp, encoding='utf-8'))
    exp, now = h.get('expected'), last_dates(d)
    late = [[t, now.get(t)] for t, _ in (h.get('late') or []) if now.get(t) != exp]
    h.update(late=late, ok=not late, kept=back[:200], kept_why='새로 받은 봉이 이미 있던 봉보다 옛날이라 이전 봉을 지킴(top100_keep.py)')
    json.dump(h, open(hp, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('일봉 되돌림 막음', len(back), '종목 · 남은 늦은 종목', len(late), back[:10])
    return 0


def quotes(d):
    """quotes.json 시세 줄이 hist 일봉보다 옛날인 종목을 일봉 종가로 채운다(야후 5일치가 하루 늦게 온 때)."""
    qp = os.path.join(d, 'quotes.json')
    q = json.load(open(qp, encoding='utf-8'))
    try:
        bases = json.load(open(os.path.join(d, 'bases.json'), encoding='utf-8'))
    except (OSError, ValueError):
        bases = {}
    rows, done = q.get('rows') or {}, []
    for t, r in rows.items():
        try:
            b = json.load(open(os.path.join(d, 'hist', t + '.json'), encoding='utf-8'))['bars']
            day, px, prev = b[-1][0], b[-1][4], b[-2][4]
        except (OSError, ValueError, KeyError, IndexError):
            continue
        if str(r[3])[:10] < day:
            rows[t] = [round(px, 4), round((px / prev - 1) * 100, 3) if prev else None, prev, day + ' 16:00'] + (bases.get(t) or r[4:])
            done.append(t)
    if not done:
        print('시세 줄 채울 것 없음')
        return 0
    days, exp = [str(r[3])[:10] for r in rows.values()], q.get('px_expected') or ''
    top = max(set(days), key=days.count)
    q.update(px_date=top, px_final=top <= exp, px_late=sum(x < exp for x in days))
    json.dump(q, open(qp, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('시세 줄 일봉으로 채움', len(done), '종목 · 남은 늦은 종목', q['px_late'])
    return 0


def main(a):
    if len(a) == 2 and a[0] == 'quotes':
        return quotes(a[1])
    if len(a) < 3:
        print(__doc__)
        return 2
    cmd, d, x = a[0], a[1], a[2]
    if cmd == 'snap':
        json.dump(last_dates(d), open(x, 'w', encoding='utf-8'))
        return 0
    if cmd == 'fix':
        return fix(d, x)
    if cmd == 'restore':
        subprocess.run(['git', '-C', d, 'fetch', '-q', '--depth', '50', 'origin', 'data'], check=False)
        names = subprocess.run(['git', '-C', d, 'ls-tree', '--name-only', x, 'hist/'], capture_output=True, text=True).stdout.split()
        then = {}
        for n in names:
            b = (head_json(d, n, x) or {}).get('bars') or []
            if b:
                then[os.path.basename(n)[:-5]] = b[-1][0]
        return fix(d, then, x)
    if cmd == 'ok':
        try:
            h = json.load(open(os.path.join(d, 'health.json'), encoding='utf-8'))
        except (OSError, ValueError):
            return 3
        return 0 if h.get('expected') == x and not h.get('late') else 3
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
