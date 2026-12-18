#!/usr/bin/env python3
"""해석실 채택 장부 — 1달 시험(2026-12-19 ~ 2027-01-17) 재는 도구. 규칙은 core/interp/README.md.

  new  --kind night|claim|miss|deep --date YYYY-MM-DD --id ID --title "한 줄" [--check YYYY-MM-DD] [--conf N]
  use  ID --verdict use|part|drop --where brief:<판>|seokonomy:<토>|sunday:<일> [--why "한 줄"] [--by 누가]
  week [--end YYYY-MM-DD]   지난 7일 칸별 건수·읽힘·채택률
  all                       시험 시작부터 합계(1달 판정용)
공개 허브에 남는 것은 id·제목 한 줄·판정뿐 — 본문은 seoks-ledger interp/. 보유·비중·계좌를 넣지 않는다.
"""
import argparse, datetime as dt, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
LEDGER = os.path.join(BASE, 'ledger.jsonl')
USE = os.path.join(BASE, 'use.jsonl')
KST = dt.timezone(dt.timedelta(hours=9))
START = '2026-12-19'
KINDS = ('night', 'claim', 'miss', 'deep')
VERDICTS = ('use', 'part', 'drop')
BAN = ('보유', '비중', '계좌', '평단')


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


def stats(rows, uses, since, until):
    got = [r for r in rows if since <= r['date'] <= until]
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
    rows, uses = load(LEDGER), load(USE)
    if x.cmd == 'new':
        if any(r['id'] == x.id for r in rows):
            print(f'이미 있음: {x.id}')
            return 0
        add(LEDGER, {'id': x.id, 'kind': x.kind, 'date': x.date, 'title': clean(x.title),
                     'check': x.check, 'conf': x.conf, 'at': now()})
        print(f'등록: {x.id}')
    elif x.cmd == 'use':
        if not any(r['id'] == x.id for r in rows):
            sys.exit(f'장부에 없는 id: {x.id}')
        add(USE, {'id': x.id, 'verdict': x.verdict, 'where': x.where, 'why': clean(x.why), 'by': x.by, 'at': now()})
        print(f'판정: {x.id} {x.verdict}')
    elif x.cmd == 'week':
        end = x.end or dt.datetime.now(KST).strftime('%Y-%m-%d')
        since = (dt.date.fromisoformat(end) - dt.timedelta(days=6)).isoformat()
        show(stats(rows, uses, since, end), f'해석실 {since} ~ {end}')
    else:
        end = dt.datetime.now(KST).strftime('%Y-%m-%d')
        show(stats(rows, uses, START, end), f'해석실 시험 합계 {START} ~ {end}')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
