#!/usr/bin/env python3
"""Seok's Bridge 모델 보유 변화 장부 core/model/holdings.json (토큰 0, 코드만 — O-bridge-보유변화, 2026-11-29).

거래일마다 두 모델(m1 Alpha·m2 Keel)이 장 마감 때 들고 있던 종목과 비중, 그날 새로 든 것(in)·빠진 것(out)·
비중이 바뀐 것(chg)을 그 주문의 이유(reason)·판(edition)·근거 링크(links)와 함께 남긴다. 화면 desk/ 「보유 변화」가 읽는다.

모양
  {"_설명", "updated", "base", "days": [
    {"date": "2026-11-27",
     "m1": {"nav", "cash_w", "pos": [{"t", "w", "sh", "cash_like"}],
            "in":  [{"t", "w", "sh", "order_id", "reason", "edition", "links"}],
            "out": [{"t", "from_w", "sh", "order_id", "reason", "edition", "links"}],
            "chg": [{"t", "from_w", "to_w", "d_sh", "order_id", "reason", "edition", "links", "trade"}]},
     "m2": {…}}]}
  - w·from_w·to_w는 그날(또는 전날) 미국 종가 비중 %. cash_w는 현금 비중 %. sh는 주식 수.
  - chg: 그날 체결로 수량이 바뀐 것(trade=true, 크기와 상관없이) + 체결 없이 가격만으로 2%p 넘게 바뀐 것(trade=false)
    + 분할로 수량만 바뀐 것(trade=false).
  - 첫날(base)은 전액 현금. 그 뒤는 trades.jsonl 체결을 날짜순으로 쌓아 만든다(엔진 상태와 같은 셈: 매수 −금액−비용,
    매도 +금액−비용, 배당 +금액, 분할은 수량만).
  - 이유가 비면 "판 총평 참고"와 그 판 총평 링크. 조건·손절로 빠진 것은 엔진이 reason 맨 앞에 조건 문장을 붙인다.

엔진(engine.py)이 매 실행 끝에 sync()를 불러 아직 없는 날만 덧붙인다(지난 날은 고치지 않음 — 덧붙이기만).
모델 포트만 쓴다. 개인 계좌·보유 종목은 읽지 않는다.

사용  python3 core/model/holdings.py            빠진 날만 덧붙이기(시세는 엔진의 야후 일봉)
      python3 core/model/holdings.py --rebuild  처음부터 다시 만들기(장부를 고쳤을 때만)
      python3 core/model/holdings.py --check    모양 검사만(publish.py도 같은 check()를 쓴다)
"""
import datetime as dt
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MD = os.path.join(ROOT, 'core', 'model')
OUT = os.path.join(MD, 'holdings.json')
MODELS = ('m1', 'm2')
DRIFT = 2.0  # 체결 없이 비중이 이만큼(%p) 넘게 바뀌면 chg에 넣는다
DESK = 'https://seoks.app/desk/#brief/'


def jload(p, d=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return d


def r2(x):
    return None if x is None else round(x, 2)


def _why(trs, ed_fallback=None):
    """그 종목의 그날 체결들에서 이유 하나. 자금 마련 매도보다 본래 주문을 먼저."""
    trs = [t for t in trs if t.get('side') in ('buy', 'sell')]
    trs.sort(key=lambda t: str(t.get('order') or '').endswith('-fund'))
    t = trs[0] if trs else {}
    ed = t.get('edition') or ed_fallback
    reason = (t.get('reason') or '').strip()
    links = [dict(l) for l in (t.get('links') or []) if isinstance(l, dict) and l.get('url')]
    if ed:
        links.append({'label': f'{int(ed[5:7])}/{int(ed[8:10])} Bridge 총평', 'url': DESK + ed})
    if not reason:
        reason = '판 총평 참고' if ed else '이유 기록 없음'
    return {'order_id': t.get('order'), 'reason': reason, 'edition': ed, 'links': links}


def model_day(d, sh, cash, close, day_tr, prev, cash_like):
    """한 모델의 하루. sh {t: 수량}, close {t: 그날 종가}, day_tr 그날 이 모델 체결, prev 전날 이 모델 줄."""
    val = {t: x * close[t] for t, x in sh.items() if x > 1e-9}
    nav = cash + sum(val.values())
    pos = [{'t': t, 'w': r2(100 * v / nav), 'sh': sh[t], 'cash_like': t in cash_like} for t, v in val.items()]
    pos.sort(key=lambda p: -p['w'])
    pw = {p['t']: p for p in (prev or {}).get('pos', [])}
    now = {p['t']: p for p in pos}
    by_t = {}
    for t in day_tr:
        by_t.setdefault(t['t'], []).append(t)
    traded = {t for t, x in by_t.items() if any(y.get('side') in ('buy', 'sell') for y in x)}
    ins, outs, chg = [], [], []
    for t, p in now.items():
        if t not in pw:
            ins.append({'t': t, 'w': p['w'], 'sh': p['sh'], **_why(by_t.get(t, []))})
    for t, p in pw.items():
        if t not in now:
            outs.append({'t': t, 'from_w': p['w'], 'sh': p['sh'], **_why(by_t.get(t, []))})
    for t, p in now.items():
        if t not in pw:
            continue
        a, b = pw[t]['sh'], p['sh']
        dw = (p['w'] or 0) - (pw[t]['w'] or 0)
        if t in traded and abs(b - a) > 1e-9:
            chg.append({'t': t, 'from_w': pw[t]['w'], 'to_w': p['w'], 'd_sh': round(b - a, 6), 'trade': True, **_why(by_t[t])})
        elif abs(b - a) > 1e-9:
            chg.append({'t': t, 'from_w': pw[t]['w'], 'to_w': p['w'], 'd_sh': round(b - a, 6), 'trade': False,
                        'order_id': None, 'reason': '주식 분할로 수량만 바뀌었다(매매 없음).', 'edition': None, 'links': []})
        elif abs(dw) > DRIFT:
            chg.append({'t': t, 'from_w': pw[t]['w'], 'to_w': p['w'], 'd_sh': 0, 'trade': False, 'order_id': None,
                        'reason': '매매 없이 가격이 움직여 비중이 바뀌었다.', 'edition': None, 'links': []})
    ins.sort(key=lambda x: -(x['w'] or 0))
    outs.sort(key=lambda x: -(x['from_w'] or 0))
    chg.sort(key=lambda x: (not x['trade'], -abs((x['to_w'] or 0) - (x['from_w'] or 0))))
    return {'nav': r2(nav), 'cash_w': r2(100 * cash / nav) if nav else None, 'pos': pos, 'in': ins, 'out': outs, 'chg': chg}


def replay(cfg, dates, trades, close_of, split_of=None):
    """dates(미국 거래일, 첫날 = base)마다 두 모델의 줄을 다시 만든다. close_of(t, d) → 그날(없으면 그 전) 종가."""
    cash_like = set(cfg.get('cash_like', []))
    base = cfg['base']
    mids = [m['id'] for m in cfg['models']]
    state = {mid: {'sh': {}, 'cash': float(base['cash'])} for mid in mids}
    tr = sorted(trades, key=lambda t: t['date'])
    ti, days, prev = 0, [], {mid: None for mid in mids}
    for i, d in enumerate(dates):
        if split_of and i:
            for mid in mids:
                for t in list(state[mid]['sh']):
                    k = split_of(t, d)
                    if k:
                        state[mid]['sh'][t] = round(state[mid]['sh'][t] * k, 6)
        day_tr = []
        while ti < len(tr) and tr[ti]['date'] <= d:
            t = tr[ti]
            ti += 1
            s = state.get(t.get('model'))
            if s is None:
                continue
            if t['date'] == d:
                day_tr.append(t)
            if t['side'] == 'buy':
                s['sh'][t['t']] = s['sh'].get(t['t'], 0) + t['shares']
                s['cash'] -= t['value'] + (t.get('fee') or 0)
            elif t['side'] == 'sell':
                s['sh'][t['t']] = s['sh'].get(t['t'], 0) - t['shares']
                s['cash'] += t['value'] - (t.get('fee') or 0)
                if s['sh'][t['t']] <= 1e-9:
                    s['sh'].pop(t['t'], None)
            elif t['side'] == 'div':
                s['cash'] += t['value']
        row = {'date': d}
        for mid in mids:
            s = state[mid]
            close = {t: close_of(t, d) for t in s['sh']}
            row[mid] = model_day(d, dict(s['sh']), s['cash'], close, [t for t in day_tr if t.get('model') == mid],
                                 prev[mid], cash_like)
            prev[mid] = row[mid]
        if i == 0 and d == base['date']:
            row['note'] = '출발 — 두 모델 모두 10만 달러 전부 현금'
        days.append(row)
    return days, state


def doc_of(cfg, days):
    return {'_설명': 'Seok\'s Bridge 모델 보유 변화(core/model/holdings.py가 trades.jsonl·시세로 만들고 엔진이 날마다 덧붙인다). '
                     'w=미국 종가 비중%, in=새로 든 종목, out=빠진 종목, chg=비중이 바뀐 종목(trade=체결 여부), reason=주문 이유. 투자 권유 아님.',
            'updated': dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'),
            'base': cfg['base']['date'], 'days': days}


def sync(cfg, dates, trades, close_of, split_of=None, st=None, rebuild=False, write=True):
    """빠진 날만 덧붙인다(rebuild=True면 처음부터). 바뀐 날 수를 돌려준다."""
    old = None if rebuild else jload(OUT)
    have = {x['date'] for x in (old or {}).get('days', [])}
    days, state = replay(cfg, dates, trades, close_of, split_of)
    if st and days:  # 마지막 날 보유가 엔진 상태와 같은지(다르면 알림만)
        for mid in MODELS:
            sp = {t: p['sh'] for t, p in ((st.get('models') or {}).get(mid) or {}).get('pos', {}).items()}
            mine = {p['t']: p['sh'] for p in days[-1][mid]['pos']}
            if st.get('last_date') == days[-1]['date'] and sp != mine:
                print(f'보유 변화: {mid} 다시 쌓은 보유 {mine}와 엔진 상태 {sp}가 다름 — 확인 필요')
    if old and not rebuild:
        last = max(have) if have else ''
        add = [x for x in days if x['date'] > last]
        out = dict(old)
        out['days'] = old['days'] + add
    else:
        add = days
        out = doc_of(cfg, days)
    if add:
        out['updated'] = dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')
    probs = check(out)
    for p in probs:
        print('보유 변화 모양 ·', p)
    if write and (add or rebuild or old is None) and not probs:
        with open(OUT, 'w', encoding='utf-8') as f:
            json.dump(out, f, ensure_ascii=False, indent=1)
            f.write('\n')
    return len(add), out


def check(doc):
    """모양 검사. 문제 목록(비면 통과)."""
    p = []
    if not isinstance(doc, dict) or not isinstance(doc.get('days'), list) or not doc['days']:
        return ['days 목록이 없음']
    prev = ''
    for x in doc['days']:
        d = x.get('date', '')
        if not (isinstance(d, str) and len(d) == 10 and d > prev):
            p.append(f'날짜 순서·형식: {d!r}')
        prev = d if isinstance(d, str) else prev
        for mid in MODELS:
            m = x.get(mid)
            if not isinstance(m, dict):
                p.append(f'{d} {mid}: 없음')
                continue
            for k in ('pos', 'in', 'out', 'chg'):
                if not isinstance(m.get(k), list):
                    p.append(f'{d} {mid}: {k} 목록 아님')
            if not isinstance(m.get('cash_w'), (int, float)):
                p.append(f'{d} {mid}: cash_w 없음')
            tot = sum(q.get('w') or 0 for q in m.get('pos') or []) + (m.get('cash_w') or 0)
            if m.get('pos') is not None and abs(tot - 100) > 0.6:
                p.append(f'{d} {mid}: 비중 합 {tot:.2f}%')
            for q in m.get('pos') or []:
                if not q.get('t') or not isinstance(q.get('w'), (int, float)) or not isinstance(q.get('sh'), (int, float)):
                    p.append(f'{d} {mid}: pos 칸(t·w·sh) 빠짐')
            for k in ('in', 'out', 'chg'):
                for q in m.get(k) or []:
                    if not q.get('t') or not q.get('reason') or not isinstance(q.get('links'), list):
                        p.append(f'{d} {mid} {k}: t·reason·links 빠짐')
    return p[:20]


def _engine_ctx():
    sys.path.insert(0, MD)
    import engine  # noqa
    cfg = jload(os.path.join(MD, 'models.json'))
    engine.START = dt.date.fromisoformat(cfg['base']['date'])
    engine.CASH_LIKE = cfg.get('cash_like', [])
    return engine, cfg


def close_fn(engine):
    def close_of(t, d):
        return engine.last_close(t, d)

    def split_of(t, d):
        return engine.bars(t, engine.START)[2].get(d)
    return close_of, split_of


def load_trades():
    p = os.path.join(MD, 'trades.jsonl')
    if not os.path.exists(p):
        return []
    with open(p, encoding='utf-8') as f:
        return [json.loads(l) for l in f if l.strip()]


def main():
    if '--check' in sys.argv:
        doc = jload(OUT)
        probs = check(doc) if doc else ['holdings.json 없음']
        for q in probs:
            print('고칠 것 ·', q)
        if not probs:
            print(f"통과 · {len(doc['days'])}일, 마지막 {doc['days'][-1]['date']}")
        sys.exit(1 if probs else 0)
    engine, cfg = _engine_ctx()
    nav = jload(os.path.join(MD, 'nav.json'))
    st = jload(os.path.join(MD, 'state.json'))
    c, s = close_fn(engine)
    n, out = sync(cfg, nav['dates'], load_trades(), c, s, st=st, rebuild='--rebuild' in sys.argv)
    print(f"보유 변화: 덧붙인 날 {n}, 모두 {len(out['days'])}일, 마지막 {out['days'][-1]['date']}")


if __name__ == '__main__':
    main()
