#!/usr/bin/env python3
"""해석실 채택 장부 — 1달 시험(2026-12-19 ~ 2027-01-17) 재는 도구. 규칙은 core/interp/README.md.

  new  --kind night|claim|miss|deep --date YYYY-MM-DD --id ID --title "한 줄" [--check YYYY-MM-DD] [--conf N]
       [--from 앞선ID --state 굵어짐|그대로|약해짐|끊김] [--thread 실ID]   (12/20 석스님 A: 선 잇기)
  use  ID --verdict use|part|drop --where brief:<판>|seokonomy:<토>|sunday:<일> [--why "한 줄"] [--by 누가]
  open [--date YYYY-MM-DD]  밤 해석판 쓰기 전: 지난 3밤 안에 살아 있는 줄기(이어 쓸지·끊을지 정할 것)
  cut  ID --date YYYY-MM-DD --why "한 줄"   이어 쓰지 않고 끊김으로 닫기(새 선 없이)
  chains [--since YYYY-MM-DD]  줄기별 길이·상태 흐름·마지막 확신·확인일·채택(금 묶음·1달 판정용)
  link ID ID --date YYYY-MM-DD --why "한 줄"   (주말) 두 줄기가 만난다 — 같은 원인·같은 숫자에 닿음
  month [--month YYYY-MM]   (월) 면 장부 id·실·만남으로 줄기를 묶어 '면 후보'를 보인다 — 면은 FRAMES.md 자리가 세움
  traces [--min 3]          뇌 기억(core/thesis/MEMORY.md) 쪽에 넘길 만한 줄기 — 출력만, 기억 장부에 쓰지 않음(동결)
  export [--out 파일]       장부 전체를 한 장(md)으로 — 드라이브 AI/석코노미/interp/장부/<날짜>.md 에 회차마다 올림
  week [--end YYYY-MM-DD]   지난 7일 칸별 건수·읽힘·채택률 + 줄기
  all                       시험 시작부터 합계(1달 판정용)
공개 허브에 남는 것은 id·제목 한 줄·판정뿐 — 본문은 seoks-ledger interp/. 보유·비중·계좌를 넣지 않는다.
"""
import argparse, datetime as dt, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
LEDGER = os.path.join(BASE, 'ledger.jsonl')
USE = os.path.join(BASE, 'use.jsonl')
CUT = os.path.join(BASE, 'cut.jsonl')
LINK = os.path.join(BASE, 'link.jsonl')
THREADS = os.path.join(BASE, '..', 'data', 'threads.json')
KST = dt.timezone(dt.timedelta(hours=9))
START = '2026-12-19'
KINDS = ('night', 'claim', 'miss', 'deep')
VERDICTS = ('use', 'part', 'drop')
BAN = ('보유', '비중', '계좌', '평단')
STATES = ('새', '굵어짐', '그대로', '약해짐', '끊김')
OPEN_NIGHTS = 3                    # 이만큼 밤 동안 안 이어지면 '조용히 끊김'으로 본다


def now():
    return dt.datetime.now(KST).strftime('%Y-%m-%d %H:%M')


def load(p):
    if not os.path.exists(p):
        return []
    out = []
    with open(p, encoding='utf-8') as f:
        for ln in f:
            ln = ln.strip()
            if ln:
                try:
                    out.append(json.loads(ln))
                except ValueError:
                    pass
    return out


def add(p, row):
    with open(p, 'a', encoding='utf-8') as f:
        f.write(json.dumps(row, ensure_ascii=False) + '\n')


def clean(s):
    for w in BAN:
        if w in (s or ''):
            sys.exit(f'공개 장부에 "{w}" 낱말은 쓰지 않는다: {s}')
    return (s or '').strip()[:120]


def root_of(rid, by_id):
    seen = set()
    while rid in by_id and by_id[rid].get('from') and rid not in seen:
        seen.add(rid)
        rid = by_id[rid]['from']
    return rid


def build_chains(rows, cuts):
    """줄기(root id) → 선 목록(날짜순). night만 잇는다 — claim·miss·deep은 --from을 달아도 같은 줄기에 붙는다."""
    by_id = {r['id']: r for r in rows}
    ch = {}
    for r in sorted(rows, key=lambda r: (r['date'], r['id'])):
        ch.setdefault(root_of(r['id'], by_id), []).append(r)
    cut = {}
    for c in cuts:
        cut[root_of(c['id'], by_id)] = c
    return ch, cut


def nights(rows, upto):
    return sorted({r['date'] for r in rows if r['kind'] == 'night' and r['date'] < upto})


def known_threads():
    try:
        return {t['id'] for t in json.load(open(THREADS, encoding='utf-8')).get('threads', [])}
    except (OSError, ValueError):
        return set()


def show_chains(rows, uses, cuts, since='0000'):
    ch, cut = build_chains(rows, cuts)
    last = {}
    for u in uses:
        last[u['id']] = u['verdict']
    out = []
    for root, ls in ch.items():
        if ls[-1]['date'] < since or ls[0]['kind'] != 'night':
            continue
        flow = ' → '.join(r.get('state') or '새' for r in ls)
        if root in cut:
            flow += ' → 끊김(' + cut[root]['date'][5:] + ')'
        got = [last[r['id']] for r in ls if r['id'] in last]
        out.append((len(ls), root, ls, flow, got))
    out.sort(key=lambda x: (-x[0], x[1]))
    print(f'줄기 {len(out)}개 (since {since})')
    for n, root, ls, flow, got in out:
        z = ls[-1]
        th = z.get('thread') or '-'
        print(f"  [{root}] {n}밤 · 실 {th} · {flow} · 마지막 {z['id']} 확신 {z.get('conf')} 확인일 {z.get('check')} · 판정 {'/'.join(got) or '안 읽힘'}")
        print(f"      {z['title']}")
    return out


def month_view(rows, uses, cuts, links, ym):
    """줄기 → 무리(면 id > 만남으로 이어진 것 > 실 id). 억지로 면을 만들지 않고, 쌓인 것을 보여 준다."""
    by_id = {r['id']: r for r in rows}
    ch, cut = build_chains(rows, cuts)
    ch = {k: v for k, v in ch.items() if v[0]['kind'] == 'night' and any(r['date'][:7] == ym for r in v)}
    par = {k: k for k in ch}

    def f(k):
        while par[k] != k:
            par[k] = par[par[k]]
            k = par[k]
        return k
    for l in links:
        a, b = root_of(l['a'], by_id), root_of(l['b'], by_id)
        if a in par and b in par:
            par[f(a)] = f(b)
    key = {}
    for k, ls in ch.items():
        fr = next((r.get('frame') for r in reversed(ls) if r.get('frame')), None)
        th = next((r.get('thread') for r in reversed(ls) if r.get('thread')), None)
        key[k] = ('면 ' + fr) if fr else None, ('실 ' + th) if th else None
    groups = {}
    for k in ch:
        g = f(k)
        groups.setdefault(g, []).append(k)
    print(f'{ym} 면 보기 — 줄기 {len(ch)}개, 무리 {len(groups)}개')
    rank = []
    for g, ks in groups.items():
        ls = [r for k in ks for r in ch[k]]
        st = [r.get('state') for r in ls]
        labels = sorted({key[k][0] for k in ks if key[k][0]} | {key[k][1] for k in ks if key[k][1]})
        cuts_n = sum(1 for k in ks if k in cut) + st.count('끊김')
        rank.append((len(ls) + 2 * st.count('굵어짐') - st.count('약해짐') - 2 * cuts_n, g, ks, ls, st, labels, cuts_n))
    rank.sort(key=lambda r: -r[0])
    for sc, g, ks, ls, st, labels, cuts_n in rank:
        cand = len(ks) >= 2 and len(ls) >= 4 and st.count('굵어짐') >= 2 and not any(l.startswith('면 ') for l in labels)
        tag = ' ★ 새 면 후보' if cand else ''
        print(f"  [{' · '.join(labels) or '꼬리표 없음'}] 줄기 {len(ks)} · 선 {len(ls)} · 굵어짐 {st.count('굵어짐')} · 약해짐 {st.count('약해짐')} · 끊김 {cuts_n} · 점수 {sc}{tag}")
        for k in ks:
            print(f"      {ch[k][-1]['id']} {ch[k][-1]['title']}")
    print('  → 면 장부(core/thesis/FRAMES.md)는 석코노미 인뎁스 자리가 세우고 고친다. 여기서는 받치는 면 id를 달거나 ★를 새 면 후보로 넘길 뿐이다.')


def stats(rows, uses, since, until):
    got = [r for r in rows if since <= r['date'] <= until and not r.get('hold')]   # 대조일은 읽힐 수 없으니 채택률에서 뺀다
    last = {}
    for u in uses:
        last[u['id']] = u          # 같은 id를 여러 번 판정하면 마지막 것
    by = {}
    for r in got:
        k = by.setdefault(r['kind'], {'n': 0, 'read': 0, 'use': 0, 'part': 0, 'drop': 0})
        k['n'] += 1
        u = last.get(r['id'])
        if u:
            k['read'] += 1
            k[u['verdict']] += 1
    return by


def show(by, title):
    print(title)
    tot = {'n': 0, 'read': 0, 'use': 0, 'part': 0, 'drop': 0}
    for kind in KINDS:
        k = by.get(kind)
        if not k:
            continue
        for x in tot:
            tot[x] += k[x]
        rate = (k['use'] + k['part']) / k['read'] * 100 if k['read'] else 0
        print(f"  {kind}: 쓴 것 {k['n']} · 읽힘 {k['read']} · 채택 {k['use']}+일부 {k['part']} · 버림 {k['drop']} · 채택률 {rate:.0f}%")
    rate = (tot['use'] + tot['part']) / tot['read'] * 100 if tot['read'] else 0
    print(f"  합계: 쓴 것 {tot['n']} · 읽힘 {tot['read']} · 채택률 {rate:.0f}% (판정 잣대 README 5절: 40%↑ 계속 · 20~40% 줄임 · 20% 미만 멈춤)")


def main(a):
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest='cmd', required=True)
    n = sp.add_parser('new')
    n.add_argument('--kind', required=True, choices=KINDS)
    n.add_argument('--date', required=True)
    n.add_argument('--id', required=True)
    n.add_argument('--title', required=True)
    n.add_argument('--check')
    n.add_argument('--conf', type=int)
    n.add_argument('--from', dest='frm', help='이어받은 앞선 id(어제 이전 선)')
    n.add_argument('--state', choices=STATES[1:], help='앞선과 견준 상태 — --from이 있으면 꼭')
    n.add_argument('--hold', action='store_true', help='대조일(EVAL.md 2-2) — 브리프에 주지 않은 밤')
    n.add_argument('--frame', help='받치거나 흔드는 면 장부 id(F-…, core/thesis/FRAMES.md) — 아는 때만')
    n.add_argument('--thread', help='실 장부 id(core/data/threads.json 또는 seoks-ledger digest/threads)')
    o = sp.add_parser('open')
    o.add_argument('--date')
    c = sp.add_parser('cut')
    c.add_argument('id')
    c.add_argument('--date', required=True)
    c.add_argument('--why', required=True)
    lk = sp.add_parser('link')
    lk.add_argument('a')
    lk.add_argument('b')
    lk.add_argument('--date', required=True)
    lk.add_argument('--why', required=True)
    mo = sp.add_parser('month')
    mo.add_argument('--month')
    tr = sp.add_parser('traces')
    tr.add_argument('--min', type=int, default=3)
    ex = sp.add_parser('export')
    ex.add_argument('--out')
    cs = sp.add_parser('chains')
    cs.add_argument('--since', default='0000')
    u = sp.add_parser('use')
    u.add_argument('id')
    u.add_argument('--verdict', required=True, choices=VERDICTS)
    u.add_argument('--where', required=True)
    u.add_argument('--why', default='')
    u.add_argument('--by', default='')
    w = sp.add_parser('week')
    w.add_argument('--end')
    sp.add_parser('all')
    x = ap.parse_args(a)
    rows, uses, cuts = load(LEDGER), load(USE), load(CUT)
    by_id = {r['id']: r for r in rows}
    if x.cmd == 'new':
        if x.id in by_id:
            print(f'이미 있음: {x.id}')
            return 0
        row = {'id': x.id, 'kind': x.kind, 'date': x.date, 'title': clean(x.title),
               'check': x.check, 'conf': x.conf, 'at': now()}
        if x.hold:
            row['hold'] = True
        th = x.thread
        if x.frm:
            if x.frm not in by_id:
                sys.exit(f'--from 장부에 없는 id: {x.frm}')
            if not x.state:
                sys.exit('--from을 달면 --state(굵어짐|그대로|약해짐|끊김)도 꼭 단다')
            if by_id[x.frm]['date'] > x.date:
                sys.exit('--from은 같은 날이거나 앞선 날의 선이어야 한다')
            row.update({'from': x.frm, 'state': x.state, 'root': root_of(x.frm, by_id)})
            th = th or by_id[x.frm].get('thread')
            x.frame = x.frame or by_id[x.frm].get('frame')
        elif x.state:
            sys.exit('--state는 --from과 같이 쓴다(새 선은 상태 없이)')
        if th:
            if known_threads() and th not in known_threads():
                print(f'참고: 실 id {th}는 허브 threads.json에 없음(seoks-ledger 실 장부 id면 그대로 둠)')
            row['thread'] = clean(th)
        if x.frame:
            row['frame'] = clean(x.frame)
        add(LEDGER, row)
        print(f"등록: {x.id}" + (f" ← {x.frm} ({x.state})" if x.frm else ''))
    elif x.cmd == 'open':
        d = x.date or dt.datetime.now(KST).strftime('%Y-%m-%d')
        ns = nights(rows, d)[-OPEN_NIGHTS:]
        ch, cut = build_chains(rows, cuts)
        live = [(root, ls) for root, ls in ch.items()
                if ls[0]['kind'] == 'night' and ls[-1]['date'] in ns and root not in cut
                and (ls[-1].get('state') != '끊김')]
        print(f'{d} 밤 해석판 앞 — 지난 {len(ns)}밤({", ".join(ns) or "없음"})에 살아 있는 줄기 {len(live)}개')
        for root, ls in sorted(live, key=lambda x: x[1][-1]['date']):
            z = ls[-1]
            print(f"  {z['id']} ({len(ls)}밤, 실 {z.get('thread') or '-'}, 확신 {z.get('conf')}) {z['title']}")
        print('  → 이어 쓰면 new --from <위 id> --state …, 오늘 증거로 끊겼으면 cut <id>. 둘 다 아니면 두어도 된다'
              f'({OPEN_NIGHTS}밤 안 이어지면 조용히 끊김으로 셈).')
    elif x.cmd == 'cut':
        if x.id not in by_id:
            sys.exit(f'장부에 없는 id: {x.id}')
        add(CUT, {'id': x.id, 'state': '끊김', 'date': x.date, 'why': clean(x.why), 'at': now()})
        print(f'끊김: {x.id}')
    elif x.cmd == 'link':
        for i in (x.a, x.b):
            if i not in by_id:
                sys.exit(f'장부에 없는 id: {i}')
        add(LINK, {'a': x.a, 'b': x.b, 'date': x.date, 'why': clean(x.why), 'at': now()})
        print(f'만남: {x.a} ↔ {x.b}')
    elif x.cmd == 'month':
        month_view(rows, uses, cuts, load(LINK), x.month or dt.datetime.now(KST).strftime('%Y-%m'))
    elif x.cmd == 'traces':
        ch, cut = build_chains(rows, cuts)
        n = 0
        for root, ls in ch.items():
            st = [r.get('state') for r in ls]
            nd = len({r['date'] for r in ls})
            if ls[0]['kind'] != 'night' or nd < x.min or root in cut or st[-1] == '끊김' or '굵어짐' not in st:
                continue
            z = ls[-1]
            print(json.dumps({'src': 'interp', 'chain': root, 'last': z['id'], 'title': z['title'], 'nights': nd,
                              'states': [s_ or '새' for s_ in st], 'thread': z.get('thread'), 'frame': z.get('frame'),
                              'note': '출처 독립성은 본문 카드 id로 확인 — 기억 장부 입력 여부는 전략실 판단(뇌 로직 동결)'},
                             ensure_ascii=False))
            n += 1
        print(f'# 후보 {n}개 (서로 다른 {x.min}밤 이상·굵어짐 1번 이상·끊기지 않음)')
    elif x.cmd == 'export':
        import contextlib, io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            print(f'# 해석실 장부 — {now()} KST (id·제목·확인일·판정만, 본문은 칸별 폴더)\n')
            print('## 선 전부'); print('| id | 칸 | 날짜 | 이어받음 | 상태 | 실 | 면 | 확신 | 확인일 | 제목 |'); print('|---|---|---|---|---|---|---|---|---|---|')
            for r in rows:
                print(f"| {r['id']} | {r['kind']} | {r['date']} | {r.get('from') or ''} | {r.get('state') or '새'} | {r.get('thread') or ''} | {r.get('frame') or ''} | {r.get('conf') or ''} | {r.get('check') or ''} | {r['title']} |")
            print('\n## 읽는 쪽 판정(소급 포함)'); print('| id | 판정 | 어디 | 누가 | 까닭 | 때 |'); print('|---|---|---|---|---|---|')
            for u in uses:
                print(f"| {u['id']} | {u['verdict']} | {u['where']} | {u.get('by','')} | {u.get('why','')} | {u['at']} |")
            print('\n## 끊김'); [print(f"- {c['date']} {c['id']} — {c['why']}") for c in cuts] or print('- 없음')
            print('\n## 만남'); [print(f"- {l['date']} {l['a']} ↔ {l['b']} — {l['why']}") for l in load(LINK)] or print('- 없음')
            print('\n## 줄기'); print('```'); show_chains(rows, uses, cuts); print('```')
            print('\n## 합계'); print('```'); show(stats(rows, uses, START, '9999'), f'해석실 시험 합계 {START} ~'); print('```')
        t = buf.getvalue()
        if x.out:
            open(x.out, 'w', encoding='utf-8').write(t)
            print(f'씀: {x.out}')
        else:
            print(t)
    elif x.cmd == 'chains':
        show_chains(rows, uses, cuts, x.since)
    elif x.cmd == 'use':
        if not any(r['id'] == x.id for r in rows):
            sys.exit(f'장부에 없는 id: {x.id}')
        add(USE, {'id': x.id, 'verdict': x.verdict, 'where': x.where, 'why': clean(x.why), 'by': x.by, 'at': now()})
        print(f'판정: {x.id} {x.verdict}')
    elif x.cmd == 'week':
        end = x.end or dt.datetime.now(KST).strftime('%Y-%m-%d')
        since = (dt.date.fromisoformat(end) - dt.timedelta(days=6)).isoformat()
        show(stats(rows, uses, since, end), f'해석실 {since} ~ {end}')
        show_chains(rows, uses, cuts, since)
    else:
        end = dt.datetime.now(KST).strftime('%Y-%m-%d')
        show(stats(rows, uses, START, end), f'해석실 시험 합계 {START} ~ {end}')
        out = show_chains(rows, uses, cuts, START)
        many = [o for o in out if o[0] >= 2]
        print(f"  줄기 요약: {len(out)}개 중 2밤 이상 이어진 것 {len(many)}개 · 굵어짐 {sum(o[3].count('굵어짐') for o in out)} · 끊김 {sum(o[3].count('끊김') for o in out)}")
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
