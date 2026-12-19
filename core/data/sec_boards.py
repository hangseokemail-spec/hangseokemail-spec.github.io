#!/usr/bin/env python3
"""SEC 사건 요약판 — 장부에 이미 쌓인 Form 4·8-K 사건을 앱이 바로 읽는 공개 파일 둘로 (2026-12-19 전략실 인계 4, 흐름표밖 form4·8k).

새로 모으지 않는다: 사건은 feed-sec가 장부(events)에 넣은 것, 매수·매도 구분은 fv-insider가 이미 받은 Finviz Form 4 장부
(core/data/fv_insider.json — 매수 전부·매도 10만 달러 이상, SEC 원문 주소 붙음)에서 맞춘다. 사실 숫자·링크만, 해석·예측 없음.

만드는 파일
  core/data/insider_board.json  종목별 최근 30일 Form 4 — {asof, win, note, syms: {티커: {n30, last, buy_n, sell_n, buy_usd, sell_usd}}}
      n30·last = 장부 Form 4 공시 건수·마지막 공시일(옵션 행사·보상·증여 포함 전부)
      buy_*/sell_* = fv_insider의 장내 매수(Buy)·매도(Sale) 30일 합(매도는 10만 달러 이상 건만 — note에 적음)
      읽는 곳: TOP100 내부자 칸(top100 scripts/refresh_fund.py → f4) · 자산관리사 판단 재료(core/wealth/score.py — 보유 종목만, 비공개 장부 안에서)
  core/data/k8_board.json       종목별 최근 90일 8-K(2.02 실적 공시 제외 — 그건 8k_earnings) — {asof, days, syms: {티커: [[날짜, 항목, 원문], …]}}
      읽는 곳: 실적 레이더 3판 회사 화면 '공시 사건' 칸(core/radar/v3/gen.py → D.k8)

  python3 core/data/sec_boards.py run [--hub .] [--dry]
  python3 core/data/sec_boards.py --self-test
표준 라이브러리만, 토큰 0.
"""
import argparse, datetime as dt, json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
KST = dt.timezone(dt.timedelta(hours=9))
WIN = 30
K8_DAYS = 90
K8_MAX = 8


def norm(t):
    return str(t or '').strip().upper().replace('.', '-')


def _jl(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return d


def build(events, fv, today):
    """events = 장부 사건(form4·8k), fv = fv_insider.json, today = 'YYYY-MM-DD'(KST)."""
    d0 = dt.date.fromisoformat(today)
    since30 = (d0 - dt.timedelta(days=WIN)).isoformat()
    since90 = (d0 - dt.timedelta(days=K8_DAYS)).isoformat()
    ins, k8 = {}, {}
    for e in events:
        day = str(e.get('date') or e.get('known_at') or '')[:10]
        for s in e.get('syms') or []:
            t = norm(s)
            if not t:
                continue
            if e.get('kind') == 'form4' and day >= since30:
                r = ins.setdefault(t, {'n30': 0, 'last': None, 'buy_n': 0, 'sell_n': 0, 'buy_usd': 0, 'sell_usd': 0})
                r['n30'] += 1
                r['last'] = max(r['last'] or '', day)
            elif e.get('kind') == '8k' and day >= since90:
                items = str((e.get('metrics') or {}).get('items') or '')
                if '2.02' in items:
                    continue
                k8.setdefault(t, {})[e.get('url') or e.get('id')] = [day, items, e.get('url') or '']
    ci = {c: i for i, c in enumerate((fv or {}).get('cols') or [])}
    if all(k in ci for k in ('t', 'd', 'tx', 'usd')):
        for row in (fv or {}).get('rows') or []:
            day = str(row[ci['d']] or '')[:10]
            if day < since30 or day > today:
                continue
            side = {'Buy': 'buy', 'Sale': 'sell'}.get(row[ci['tx']])
            if not side:
                continue
            t = norm(row[ci['t']])
            r = ins.setdefault(t, {'n30': 0, 'last': None, 'buy_n': 0, 'sell_n': 0, 'buy_usd': 0, 'sell_usd': 0})
            r[side + '_n'] += 1
            r[side + '_usd'] += int(round(float(row[ci['usd']] or 0)))
    now = dt.datetime.now(KST).isoformat(timespec='minutes')
    board = {
        'asof': today, 'made': now, 'win': WIN,
        'src': '장부 events kind=form4(feed-sec, SEC 공시 건수) + core/data/fv_insider.json(Finviz Form 4 장내 매수·매도)',
        'note': f'n30·last = 최근 {WIN}일 Form 4 공시 건수·마지막 공시일(옵션 행사·보상 포함). buy·sell = 장내 매수(P)·매도(S), '
                f'매도는 10만 달러 이상 건만(fv_insider 규칙). 사실 숫자만 — 점수·예측 아님.',
        'cols': ['n30', 'last', 'buy_n', 'sell_n', 'buy_usd', 'sell_usd'],
        'syms': dict(sorted(ins.items())),
    }
    kb = {
        'asof': today, 'made': now, 'days': K8_DAYS,
        'src': '장부 events kind=8k(feed-sec, 8-K 중 2.02 실적 공시 뺀 것)',
        'note': '날짜·항목 번호(Item)·SEC 원문 링크만 — 해석 없음. 종목마다 새것부터 최대 8건.',
        'cols': ['date', 'items', 'url'],
        'syms': {t: sorted(v.values(), key=lambda x: x[0], reverse=True)[:K8_MAX] for t, v in sorted(k8.items())},
    }
    return board, kb


def _write(p, obj):
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(p), suffix='.tmp')
    with os.fdopen(fd, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))
        f.write('\n')
    os.chmod(tmp, 0o644)
    os.replace(tmp, p)


def run(a):
    import ledger
    today = dt.datetime.now(KST).date().isoformat()
    since = (dt.date.fromisoformat(today) - dt.timedelta(days=K8_DAYS + 3)).isoformat()
    ev = ledger.get_events(kinds=['form4', '8k'], since=since)
    if not ev:
        print('장부 form4·8k 사건 0건 — 장부 자리(SEOKS_DATA_DIR·RUNNER_ROOT)를 확인. 파일은 그대로 둠')
        return 0
    fv = _jl(os.path.join(a.hub, 'core', 'data', 'fv_insider.json'), {}) or {}
    board, kb = build(ev, fv, today)
    n4 = sum(1 for e in ev if e.get('kind') == 'form4')
    print(f'사건 form4 {n4} · 8k {len(ev) - n4} → insider_board {len(board["syms"])}종목 · k8_board {len(kb["syms"])}종목')
    if a.dry:
        return 0
    for name, obj in (('insider_board.json', board), ('k8_board.json', kb)):
        p = os.path.join(a.hub, 'core', 'data', name)
        old = _jl(p, {}) or {}
        if {k: v for k, v in old.items() if k != 'made'} == {k: v for k, v in obj.items() if k != 'made'}:
            continue
        _write(p, obj)
    return 0


def selftest():
    today = '2026-12-19'
    ev = [
        {'kind': 'form4', 'date': '2026-12-16', 'syms': ['BRK-B'], 'url': 'u1'},
        {'kind': 'form4', 'date': '2026-12-10', 'syms': ['BRK.B'], 'url': 'u2'},
        {'kind': 'form4', 'date': '2026-11-01', 'syms': ['OLD'], 'url': 'u3'},            # 30일 밖
        {'kind': '8k', 'date': '2026-12-17', 'syms': ['OKTA'], 'url': 'k1', 'metrics': {'items': '5.02,9.01'}},
        {'kind': '8k', 'date': '2026-12-17', 'syms': ['OKTA'], 'url': 'k1', 'metrics': {'items': '5.02,9.01'}},  # 같은 공시 두 번
        {'kind': '8k', 'date': '2026-12-18', 'syms': ['OKTA'], 'url': 'k2', 'metrics': {'items': '2.02,9.01'}},  # 실적 — 뺌
        {'kind': '8k', 'date': '2026-08-01', 'syms': ['OKTA'], 'url': 'k3', 'metrics': {'items': '8.01'}},       # 90일 밖
    ]
    fv = {'cols': ['t', 'who', 'role', 'd', 'tx', 'px', 'sh', 'usd'],
          'rows': [['BRK.B', 'a', 'CEO', '2026-12-15', 'Buy', 1, 1, 50000.4], ['BRK-B', 'b', 'Dir', '2026-12-12', 'Sale', 1, 1, 200000],
                   ['ZZZ', 'c', 'CFO', '2026-12-01', 'Buy', 1, 1, 10000], ['ZZZ', 'c', 'CFO', '2026-10-01', 'Buy', 1, 1, 9e9]]}
    b, k = build(ev, fv, today)
    s = b['syms']
    assert s['BRK-B'] == {'n30': 2, 'last': '2026-12-16', 'buy_n': 1, 'sell_n': 1, 'buy_usd': 50000, 'sell_usd': 200000}, s['BRK-B']
    assert 'OLD' not in s, s
    assert s['ZZZ']['n30'] == 0 and s['ZZZ']['buy_usd'] == 10000, s['ZZZ']
    assert k['syms'] == {'OKTA': [['2026-12-17', '5.02,9.01', 'k1']]}, k['syms']
    print('sec_boards self-test 통과 — form4 30일·티커 맞춤·매수매도 합, 8k 2.02 제외·중복 제거·90일')
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', nargs='?', default='run', choices=['run'])
    ap.add_argument('--hub', default=os.path.abspath(os.path.join(HERE, '..', '..')))
    ap.add_argument('--dry', action='store_true')
    ap.add_argument('--self-test', action='store_true')
    a = ap.parse_args()
    if a.self_test:
        return selftest()
    return run(a)


if __name__ == '__main__':
    sys.exit(main())
