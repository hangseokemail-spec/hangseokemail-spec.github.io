#!/usr/bin/env python3
"""실적 레이더 명부 universe.json 만들기·갱신(코드, AI 0).

명부 하나에 세 묶음을 둔다(COUNCIL-2026-12-08 ④, r1-B 2절).
  top100  = 시총 100위(TOP100 표) 중 실에 집(home)이 있는 회사
  outside = 시총 100위 중 실 밖 — chains.json peers(통신·리츠) 동종 비교 묶음
  core    = 100위 밖 실 핵심(실 마디 tickers에 있는 회사). 상한 30곳·마디당 4(비상장은 이름만, 셈에서 뺌)
           — 넣고 빼는 건 chain_candidates.py 점수표 → 월간 협의체가 정한다(이 코드는 셈만 적음).

순위 변동 규칙(매달 첫 미국 거래일에만 명부를 바꾼다)
  들어오기: 표 순위 95위 안이면 바로 top100으로.
  나가기  : 110위 밖이 2달 연속(첫 거래일 판정 2번)이면 나감. 나간 회사가 실 마디 회사면 core로 남고,
            아니면 한 분기(92일) 더 받은 뒤(exit_due) 지운다. 카드 이력은 건드리지 않는다.
  TOP100 표가 110줄이 안 되면 표에 없는 회사의 순위는 '모름'(rank null) — 나가기 셈에 넣지 않고 rank_note에 적는다.

  python3 core/radar/universe.py [--top100 <파일|주소>] [--asof YYYY-MM-DD] [--force] [--check]
  python3 core/radar/universe.py --selftest
"""
import argparse, datetime as D, json, os, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.dirname(os.path.dirname(HERE))
TOP100_URL = 'https://seoks.app/top100/data/top100.json'
IN_RANK, OUT_RANK, OUT_MONTHS, GRACE_DAYS = 95, 110, 2, 92
CORE_CAP, NODE_CAP = 30, 4


def jl(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:
        return d


def load_top100(src):
    if src.startswith('http'):
        req = urllib.request.Request(src, headers={'User-Agent': 'SeoksRadar universe'})
        return json.loads(urllib.request.urlopen(req, timeout=60).read())
    return jl(src, {})


def us_closed(hub):
    cal = jl(os.path.join(hub, 'core', 'calendar.json'), {}) or {}
    return set((cal.get('us') or {}).get('closed') or {})


def first_trading_day(year, month, closed):
    d = D.date(year, month, 1)
    while d.weekday() >= 5 or d.isoformat() in closed:
        d += D.timedelta(days=1)
    return d


def places(chains):
    """티커 → 이 티커가 적힌 '실/마디' 목록(순서대로), 마디 → 이름, 비상장 모음."""
    where, names, private = {}, {}, set()
    for ch in chains.get('chains', []):
        for st in ch.get('steps', []):
            for nd in st.get('nodes', []):
                k = f"{ch['id']}/{nd['id']}"
                names[k] = nd.get('name')
                for t in nd.get('tickers', []):
                    where.setdefault(t, []).append(k)
                private |= set(nd.get('private') or [])
    return where, names, private


def build(t100, chains, prev, asof, closed, force=False):
    alias = chains.get('alias') or {}
    home = chains.get('home') or {}
    where, nnames, private = places(chains)
    peer_of = {t: p['id'] for p in chains.get('peers') or [] for t in p.get('tickers', [])}
    ko = chains.get('names') or {}
    scouts = chains.get('scouts') or {}
    rows = t100.get('rows') or []
    rank = {alias.get(r['t'], r['t']): r['rank'] for r in rows}
    en = {alias.get(r['t'], r['t']): r.get('n') for r in rows}
    long_table = len(rows) >= OUT_RANK
    pent = {e['ticker']: e for e in (prev or {}).get('entries', [])}
    y, m = map(int, asof[:7].split('-'))
    ftd = first_trading_day(y, m, closed).isoformat()
    month = asof[:7]
    boot = not pent
    rule_day = boot or force or (asof >= ftd and (prev or {}).get('applied_month') != month)
    log = []

    # 1) 시총 100위 묶음(top100·outside) 정하기
    members = {t for t, e in pent.items() if e['group'] in ('top100', 'outside')} if not boot else set(rank)
    out_m = {t: pent.get(t, {}).get('out_months', 0) for t in members}
    exit_due = {t: pent[t].get('exit_due') for t in pent if pent[t].get('exit_due')}
    since = {t: pent[t].get('since') for t in pent}
    why_old = {t: pent[t].get('why') for t in pent}
    if rule_day and not boot:
        for t, r in rank.items():
            if t not in members and r <= IN_RANK:
                members.add(t)
                out_m[t] = 0
                since[t] = asof
                why_old[t] = f'시총 {r}위 — {IN_RANK}위 안으로 들어옴({asof})'
                log.append(f'들어옴 {t} {r}위')
        for t in sorted(members):
            r = rank.get(t)
            if r is not None and r <= OUT_RANK:
                out_m[t] = 0
                if exit_due.pop(t, None):
                    log.append(f'다시 {OUT_RANK}위 안 {t} — 나감 예고 거둠')
                continue
            if r is None and not long_table:
                continue  # 순위 모름 — 셈하지 않음
            if exit_due.get(t):
                continue  # 이미 나감 예고 — 유예 끝나기만 기다림
            out_m[t] = out_m.get(t, 0) + 1
            if out_m[t] >= OUT_MONTHS:
                members.discard(t)
                if t in where:
                    log.append(f'나감→실 핵심 {t}')
                    why_old[t] = f'{OUT_RANK}위 밖 {OUT_MONTHS}달 — 실 마디 회사라 실 핵심으로({asof})'
                else:
                    members.add(t)  # 유예 동안 그대로 받음
                    exit_due[t] = (D.date.fromisoformat(asof) + D.timedelta(days=GRACE_DAYS)).isoformat()
                    log.append(f'나감 예고 {t} → {exit_due[t]}까지 받음')
    # 유예 끝난 회사 지우기
    for t, due in list(exit_due.items()):
        if due and due <= asof:
            exit_due.pop(t)
            members.discard(t)
            log.append(f'지움 {t}(유예 끝)')

    entries = []
    seen = set()

    def ent(t, group, why):
        hn = home.get(t) if t in home else (where.get(t) or [None])[0]
        also = [p for p in where.get(t, []) if p != hn]
        r = rank.get(t)
        e = {'ticker': t, 'name': ko.get(t) or en.get(t) or t, 'en': en.get(t) or (pent.get(t) or {}).get('en'),
             'rank': r, 'home': hn, 'also': also, 'group': group, 'since': since.get(t) or asof, 'why': why_old.get(t) or why}
        if group == 'outside':
            e['peer'] = peer_of.get(t)
        if t in private:
            e['private'] = True
        if t in scouts:   # 변화 관찰 기업 — 어닝콜은 받되 상한 셈·온도·개수에서는 뺀다(12/23)
            e['scout'] = scouts[t].get('why') or True
        if out_m.get(t):
            e['out_months'] = out_m[t]
        if r is None and group in ('top100', 'outside'):
            e['rank_note'] = f'TOP100 표({len(rows)}줄)에 없음 — {OUT_RANK}위 밖인지 모름' if not long_table else f'{OUT_RANK}위 밖'
        if exit_due.get(t):
            e['exit_due'] = exit_due[t]
        entries.append(e)
        seen.add(t)

    for t in sorted(members, key=lambda x: (rank.get(x) or 999, x)):
        hn = home.get(t) if t in home else (where.get(t) or [None])[0]
        if hn:
            ent(t, 'top100', f'시총 {rank.get(t)}위 — {nnames.get(hn, hn)} 마디')
        else:
            ent(t, 'outside', f'시총 {rank.get(t)}위 — 실 밖, 동종 비교({peer_of.get(t) or "묶음 없음"})')
    for t in where:
        if t in seen:
            continue
        hn = home.get(t) if t in home else where[t][0]
        why = '비상장 — 이름만, 온도 계산에서 뺌' if t in private else f"변화 관찰 — {scouts[t].get('why')}" if t in scouts else f'{nnames.get(hn, hn)} 마디 — 100위 밖 실 회사'
        ent(t, 'core', why)

    # 2) 실 핵심 상한 셈(정하지 않고 적기만)
    core = [e for e in entries if e['group'] == 'core' and not e.get('private') and not e.get('scout')]
    per = {}
    for e in core:
        per.setdefault(e['home'], []).append(e['ticker'])
    cap = {'limit': CORE_CAP, 'per_node': NODE_CAP, 'count': len(core), 'over': max(0, len(core) - CORE_CAP),
           'over_nodes': {k: v for k, v in per.items() if len(v) > NODE_CAP},
           'note': '넘친 곳은 chain_candidates.py 점수표로 월간 협의체가 정한다'}
    outside = [e['ticker'] for e in entries if e['group'] == 'outside']
    out = {'version': 1, 'asof': asof, 'owner': 'radar-universe',
           'note': '실적 레이더 명부 하나. group top100(시총 100위·실에 집 있음) · outside(100위 중 실 밖 — 동종 비교) · core(100위 밖 실 핵심). '
                   'home = 회사 한 장 기본 자리(chains.json home), also = 보조 자리. 순위 출처 TOP100 표(seoks.app/top100/data/top100.json). '
                   f'순위 변동: 매달 첫 미국 거래일, 들어오기 {IN_RANK}위 안, 나가기 {OUT_RANK}위 밖 {OUT_MONTHS}달 연속(실 마디 회사는 core로 남음, 아니면 {GRACE_DAYS}일 더). 코드 core/radar/universe.py.',
           'source': {'top100_snap': t100.get('snap'), 'top100_rows': len(rows)},
           'applied_month': month if rule_day else (prev or {}).get('applied_month'),
           'next_rule_day': first_trading_day(y + (m == 12), m % 12 + 1, closed).isoformat(),
           'counts': {'top100': sum(1 for e in entries if e['group'] == 'top100'), 'outside': len(outside),
                      'core': len(core), 'scout': sum(1 for e in entries if e.get('scout')), 'core_private': sum(1 for e in entries if e['group'] == 'core' and e.get('private'))},
           'outside': outside, 'cap': cap, 'log': log, 'entries': entries}
    return out


def check(u, expect_outside=4):
    """100위 중 실 밖이 몇 곳인지 — home 없는 top100 회사 수."""
    t100 = [e for e in u['entries'] if e['group'] in ('top100', 'outside') and e.get('rank')]
    off = sorted(e['ticker'] for e in t100 if not e.get('home'))
    return len(t100), off, (len(off) == expect_outside)


def selftest():
    chains = {'chains': [{'id': 'c', 'steps': [{'nodes': [{'id': 'n', 'name': '마디', 'tickers': ['A', 'B', 'X', 'P'], 'private': ['P']}]}]}],
              'home': {'A': 'c/n', 'B': 'c/n', 'X': 'c/n', 'P': 'c/n', 'Z': None}, 'peers': [{'id': 'tel', 'tickers': ['Z']}], 'names': {}}
    closed = set()
    t = {'rows': [{'t': 'A', 'rank': 1}, {'t': 'B', 'rank': 2}, {'t': 'Z', 'rank': 3}, {'t': 'Q', 'rank': 4}]}
    u = build(t, chains, None, '2026-12-08', closed)
    g = {e['ticker']: e['group'] for e in u['entries']}
    assert g == {'A': 'top100', 'B': 'top100', 'Z': 'outside', 'Q': 'outside', 'X': 'core', 'P': 'core'}, g
    assert u['counts']['core'] == 1 and u['counts']['core_private'] == 1
    # 1월 첫 거래일(1/1 휴일 아님 셈 — closed 비움 → 1/1 목요일): B가 120위로, C가 90위로 들어옴
    rows = [{'t': 'A', 'rank': 1}, {'t': 'Z', 'rank': 3}, {'t': 'Q', 'rank': 4}, {'t': 'C', 'rank': 90}, {'t': 'B', 'rank': 120}, {'t': 'D', 'rank': 99}]
    rows += [{'t': f'F{i}', 'rank': 100 + i} for i in range(1, 11)]
    u2 = build({'rows': rows}, chains, u, '2026-01-01', closed)
    g2 = {e['ticker']: e for e in u2['entries']}
    assert g2['C']['group'] == 'outside' and g2['C']['since'] == '2026-01-01'
    assert 'D' not in g2  # 99위는 95위 밖이라 안 들어옴
    assert g2['B']['group'] == 'top100' and g2['B']['out_months'] == 1
    u3 = build({'rows': rows}, chains, u2, '2026-01-15', closed)  # 같은 달 다시 — 규칙 안 돎
    assert {e['ticker']: e.get('out_months') for e in u3['entries']}['B'] == 1
    u4 = build({'rows': rows}, chains, u3, '2026-02-02', closed)  # 2달째 → B는 실 마디 회사라 core
    g4 = {e['ticker']: e for e in u4['entries']}
    assert g4['B']['group'] == 'core', g4['B']
    rows5 = [r for r in rows if r['t'] != 'Q'] + [{'t': 'Q', 'rank': 130}]
    u5 = build({'rows': rows5}, chains, u4, '2026-03-02', closed)
    u6 = build({'rows': rows5}, chains, u5, '2026-04-01', closed)
    g6 = {e['ticker']: e for e in u6['entries']}
    assert g6['Q'].get('exit_due') == '2026-07-02', g6['Q']  # 실 밖 회사는 한 분기 더
    u7 = build({'rows': rows5}, chains, u6, '2026-07-02', closed)
    assert 'Q' not in {e['ticker'] for e in u7['entries']}
    n, off, ok = check(u)
    assert off == ['Q', 'Z'] and not ok
    print('selftest ok')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--hub', default=HUB)
    ap.add_argument('--top100', default=TOP100_URL)
    ap.add_argument('--chains', default=os.path.join(HERE, 'chains.json'))
    ap.add_argument('--out', default=os.path.join(HERE, 'universe.json'))
    ap.add_argument('--asof', default=D.datetime.now(D.timezone(D.timedelta(hours=9))).date().isoformat())
    ap.add_argument('--force', action='store_true', help='첫 거래일이 아니어도 순위 규칙 적용')
    ap.add_argument('--check', action='store_true', help='100위 중 실 밖이 4곳인지 확인만(쓰지 않음)')
    ap.add_argument('--selftest', action='store_true')
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    chains = jl(a.chains, {})
    prev = jl(a.out)
    if a.check:
        n, off, ok = check(prev)
        print(f'100위 {n}곳 중 실 밖 {len(off)}곳: {" ".join(off)} — {"맞음" if ok else "4곳 아님"}')
        sys.exit(0 if ok else 1)
    t100 = load_top100(a.top100)
    if not t100.get('rows'):
        sys.exit('TOP100 표를 못 읽음')
    u = build(t100, chains, prev, a.asof, us_closed(a.hub), a.force)
    json.dump(u, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    n, off, ok = check(u)
    print(f"명부 {len(u['entries'])}곳 — top100 {u['counts']['top100']} · 실 밖 {u['counts']['outside']} · 실 핵심 {u['counts']['core']}(+비상장 {u['counts']['core_private']}) · 상한 넘침 {u['cap']['over']}")
    print(f'100위 {n}곳 중 실 밖 {len(off)}곳: {" ".join(off)} — {"맞음" if ok else "4곳 아님"}')
    for x in u['log']:
        print(' ', x)


if __name__ == '__main__':
    main()
