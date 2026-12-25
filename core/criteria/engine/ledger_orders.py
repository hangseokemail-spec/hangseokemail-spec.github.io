#!/usr/bin/env python3
"""계좌별 주문 — ★12/21부터 state.json v 2(포트 v2)면 v2_table: 점검일마다 원칙 계좌의 규칙 몫 대 지금 몫·수량 차이.
 공개 판정(core/criteria/state.json) × 비공개 보유(seoks-ledger wealth/db/holdings.json) → 비공개 장부에만 씀 (2026-12-20 B 실행기).

    python3 "$RUNNER_HUB/core/criteria/engine/ledger_orders.py" --ledger . --hub "$RUNNER_HUB"     # 서버 작업 criteria-ledger(repo seoks-ledger)
    → <ledger>/wealth/db/criteria_orders/<asof>.json  (공개 허브에는 아무것도 쓰지 않는다 — 종목·수량·계좌가 들어 있으므로)

규칙(크기 규칙 — 전부 또는 절반 한 번에):
- 원칙 적용 계좌(accounts.json rule이 참)만. 주문 자산과 같은 티커를 그 계좌가 들고 있으면 덜기 = 전부(size 1.0) 또는 절반(0.5, 내림).
- 다시 들기 = 같은 자산을 직전에 이 스크립트가 덜기로 적은 수량 × size(내림). 기록이 없으면 수량 칸을 비우고 '직전 덜기 기록 없음'.
- 전술 진입(테마)·고변동 신규주 달력 멈춤은 계좌 수량을 정하지 않는다(후보·크기는 자산관리사 콜 몫) — 표시만.
- 판정 asof가 바뀌지 않았으면 다시 쓰지 않는다.
"""
import argparse
import datetime as dt
import glob
import hashlib
import json
import math
import os
import sys
from decimal import ROUND_FLOOR, Decimal, InvalidOperation


def dec(x):
    """원자료의 십진값 그대로(0.1 → 0.1). 빈칸(None·빈 글자)만 0, 참거짓·목록처럼 숫자가 아니면 오류 — 조용히 넘기지 않음."""
    if x is None or x == '':
        return Decimal(0)
    try:
        d = Decimal('NaN') if isinstance(x, bool) else Decimal(str(x))
    except InvalidOperation:
        d = Decimal('NaN')
    if not d.is_finite():
        raise ValueError(f'숫자가 아닌 값: {x!r}')
    return d


def lots(w, money, p):
    """몫 × 자금 ÷ 종가를 내림한 주 수 — 십진으로 셈해 부동소수점 때문에 한 주가 덜 나오지 않게(12/22)."""
    return int((dec(w) * money / dec(p)).to_integral_value(rounding=ROUND_FLOOR))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', default='.')
    ap.add_argument('--hub', default=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..')))
    ap.add_argument('--out')
    ap.add_argument('--state', help='판정 파일(미리보기용 — 기본 허브 core/criteria/state.json)')
    a = ap.parse_args()
    db = os.path.join(a.ledger, 'wealth', 'db')
    od = a.out or os.path.join(db, 'criteria_orders')
    sp = a.state or os.path.join(a.hub, 'core', 'criteria', 'state.json')
    try:
        hj = json.load(open(os.path.join(os.path.dirname(sp), 'hold.json'), encoding='utf-8'))
    except (OSError, ValueError):
        hj = {}
    try:
        st = json.load(open(sp, encoding='utf-8'))
    except (OSError, ValueError):
        st = None
    sent = ((st or {}).get('보낸 점검일') or {}).get('asof')
    back = bool(st and sent and sent > str(st.get('asof') or ''))   # 자료가 보낸 점검일보다 앞으로 되돌아감
    if hj.get('확인 중') or st is None or (st or {}).get('확인 중') or back:
        # 어느 갈래든 '확인 중'이 나가 있으면 보낸 점검일 표(와 그날 표)를 거둠(아스트라·페이블 12/22 ③·3)
        fs = sorted(glob.glob(os.path.join(od, '*.json')))
        days = {d for d in (sent, (st or {}).get('asof')) if d}
        paths = [os.path.join(od, f'{d}.json') for d in sorted(days)] or fs[-1:]
        why = hj if hj.get('확인 중') else ((st or {}).get('확인 중') or ('자료가 보낸 점검일보다 앞으로 되돌아감' if back else '상태 파일을 못 읽음'))
        n = 0
        for path in paths:
            if os.path.exists(path):
                old = json.load(open(path, encoding='utf-8'))
                if old.get('표') or old.get('fp'):
                    old.update({'표': [], '뜻': '확인 중 — 이 판정일 표는 거둠, 사고팔지 마세요', '확인 중': why, 'fp': None})
                    json.dump(old, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
                    print('확인 중 — 옛 표 거둠', os.path.basename(path)); n += 1
        if not n:
            print('확인 중 — 쓰지 않음')
        return 0
    hold = json.load(open(os.path.join(db, 'holdings.json'), encoding='utf-8'))
    acc = json.load(open(os.path.join(db, 'accounts.json'), encoding='utf-8'))
    accs = acc if isinstance(acc, list) else acc.get('accounts', list(acc.values()))
    rule = {x['id']: bool(x.get('rule')) for x in accs if isinstance(x, dict) and 'id' in x}
    os.makedirs(od, exist_ok=True)
    path = os.path.join(od, f"{st['asof']}.json")
    # 지문 = 판정(sig·맞춤) + 보유·계좌 파일 — 잔고 캡처만 새로 와도 표를 다시 만든다(네온 12/22 ①)
    h = hashlib.sha256(json.dumps([st.get('sig'), (st.get('v2') or {}).get('맞춤'), st.get('확인 중')], ensure_ascii=False).encode())
    for f in ('holdings.json', 'accounts.json'):
        h.update(open(os.path.join(db, f), 'rb').read())
    # 종가 파일도 지문에(아스트라·네온 12/22 ④) — 늦게 들어온 종가·보충된 규칙 밖 종목 종가도 표에 반영
    tks = set(((st.get('v2') or {}).get('모델 몫') or {}).get('규칙', {}))
    for ac in (hold.get('accounts') or {}).values():
        tks |= {x.get('ticker') for x in ac.get('holdings', []) if x.get('ticker')}
    for t in sorted(tks):
        pf = os.path.join(a.hub, 'stock', 'data', 'px', f'{t}.json')
        h.update(t.encode() + (open(pf, 'rb').read() if os.path.exists(pf) else b'-'))
    fp = h.hexdigest()[:16]
    if os.path.exists(path):
        old = json.load(open(path, encoding='utf-8'))
        if old.get('fp') == fp:
            print('같은 판·같은 보유 — 그대로')
            return 0
    # 직전 덜기 수량(자산·계좌별)
    last_trim = {}
    for f in sorted(glob.glob(os.path.join(od, '*.json'))):
        if os.path.basename(f) >= f"{st['asof']}.json":
            continue
        for r in json.load(open(f, encoding='utf-8')).get('rows', []):
            if r.get('kind') == '덜기' and r.get('qty'):
                last_trim[(r['account'], r['ticker'])] = r['qty']
    if st.get('v') == 2:
        return v2_table(st, hold, rule, path, a.hub, fp)
    rows = []
    for o in st.get('주문', []):
        tk = o['asset']
        if tk.startswith('테마:'):
            rows.append({'kind': '전술', 'ticker': tk, 'act': o['act'], 'note': '계좌 수량은 자산관리사 콜 몫(후보 상위 3 · 1/β 크기)'})
            continue
        trim = '덜기' in o['act']
        for aid, ac in (hold.get('accounts') or {}).items():
            if not rule.get(aid, False):
                continue
            q = sum(float(h.get('qty') or 0) for h in ac.get('holdings', []) if h.get('ticker') == tk)
            if trim:
                if q <= 0:
                    continue
                n = q if o['size'] == 1.0 else math.floor(q / 2)
                rows.append({'kind': '덜기', 'account': aid, 'ticker': tk, 'act': o['act'], 'size': o['size'], 'qty': n, 'to': o.get('to'),
                             'when': f"{st.get('체결일')} 종가(조건 주문은 전날 밤)"})
            else:
                base = last_trim.get((aid, tk))
                rows.append({'kind': '다시 들기', 'account': aid, 'ticker': tk, 'act': o['act'], 'size': o['size'],
                             'qty': math.floor(base * o['size']) if base else None, 'note': None if base else '직전 덜기 기록 없음 — 수량은 석스님 판단',
                             'when': f"{st.get('체결일')} 종가"})
    out = {'asof': st['asof'], 'sig': st.get('sig'), 'fp': fp, 'criteria': st.get('criteria'), 'from': 'core/criteria/state.json', 'rows': rows,
           '미룸': [f"{x['asset']} {x['act']} — {x['why']}" for x in st.get('미룸', [])]}
    json.dump(out, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f"계좌별 주문 {len(rows)}줄 → {os.path.relpath(path, a.ledger)}")
    return 0



def v2_table(st, hold, rule, path, hub, fp=None):
    """포트 v2(12/21~): 점검일마다 원칙 적용 계좌의 '규칙 몫 대 지금 몫' 표. 몫 = 계좌 평가액(수량 × 허브 마지막 종가, 달러) 기준.
    값은 판정일 종가·달러만. 달러 아닌 보유·현금이나 종가 모르는 종목이 있으면 그 계좌 표를 만들지 않음(틀린 수량보다 빈칸).
    목표 수량은 내림, 지금 수량은 소수점 그대로. 두 가지로 적음 — '목표 수량'·'차이' = 규칙 밖 종목까지 다 바꿀 때(자금 = 계좌 전체),
    '목표 수량(규칙 밖 유지)'·'차이(규칙 밖 유지)' = 규칙 밖 종목을 그대로 둘 때(자금 = 전체 − 규칙 밖 평가액).
    규칙 밖 = 포트 v2가 다루는 자산(축·회전 후보·BIL)이 아닌 것. v2 자산인데 이번 몫이 0이면 규칙 안이라 두 쪽 다 목표 0."""
    v = st['v2']
    if st.get('확인 중'):
        # 판정이 '확인 중'이 되면 그 판정일의 옛 표를 거둠 — 쓰지 말라는 표시만 남김(아스트라 12/22 ④)
        if os.path.exists(path):
            json.dump({'asof': st['asof'], 'sig': st.get('sig'), 'fp': fp, 'v': 2, '뜻': '확인 중 — 이 판정일 표는 거둠, 사고팔지 마세요',
                       '확인 중': st['확인 중'], '표': []}, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            print('확인 중 — 옛 표 거둠')
        else:
            print('확인 중 — 쓰지 않음')
        return 0
    if not v.get('점검일'):
        print('점검일 아님 — 쓰지 않음')
        return 0
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import port_v2 as V
    w = v['모델 몫']['규칙']
    managed, broken = v.get('관리 대상'), None
    if '관리 대상' not in v:   # 옛 판(칸 없음)은 그 판정이 쓴 기준판 번호의 파일에서 — 지금 기준판(current.json)으로 대신하지 않음
        pv = json.load(open(os.path.join(hub, 'core', 'criteria', 'versions', f"{st['criteria']}.json"), encoding='utf-8'))['portfolio_v2']
        managed = pv['core']['assets'] + pv['rotation']['universe'] + ['BIL']
    elif not (isinstance(managed, list) and managed and all(isinstance(t, str) and t for t in managed)):
        managed, broken = [], "판정 파일의 '관리 대상' 칸이 깨짐 — 규칙 안팎을 몰라 수량을 만들지 않음"   # 옛 판으로 조용히 바꾸지 않음(12/22 가3)
    managed = set(managed) | set(w)
    asof = dt.date.fromisoformat(st['asof'])
    px = {}

    def close(t):
        """판정일(asof) 종가만 — 더 새 종가·없는 종가는 None(0원으로 치지 않음)."""
        if t not in px:
            m, _ = V.load(t, os.path.join(hub, 'stock', 'data', 'px'))
            c = (m or {}).get(asof)
            px[t] = c if isinstance(c, (int, float)) and c > 0 else None   # 0·음수·숫자 아님은 모르는 값
        return px[t]
    tables = []
    for aid, ac in (hold.get('accounts') or {}).items():
        if not rule.get(aid, False):
            continue
        stop = [broken] if broken else []
        q = {}
        for h in ac.get('holdings', []):
            if str(h.get('cur') or 'USD').upper() != 'USD':
                stop.append(f"{h.get('ticker')} 통화 {h.get('cur')}(달러 아님)")
            n = dec(h.get('qty'))
            if n < 0:
                stop.append(f"{h.get('ticker')} 수량 음수({n})")
            q[h['ticker']] = q.get(h['ticker'], Decimal(0)) + n
        cash = {} if ac.get('cash') in (None, '') else ac['cash']
        if isinstance(cash, dict):
            for k, x in cash.items():
                if str(k).upper() != 'USD' and dec(x):
                    stop.append(f"현금 {k}(달러 아님)")
            usd_cash = dec(cash.get('USD')) or dec(cash.get('usd'))
            if usd_cash < 0:
                stop.append(f'달러 현금이 음수({usd_cash}) — 미수·신용 확인 필요')
        else:
            usd_cash = Decimal(0)
            if dec(cash):
                stop.append('현금 통화 모름')
        for t in set(w) | set(q):
            if close(t) is None:
                stop.append(f"{t} {asof} 종가 없음")
        upd = str(ac.get('updated') or '')
        tb = {'account': aid, '보유 기준': upd}
        try:
            age = (asof - dt.date.fromisoformat(upd[:10])).days
        except ValueError:
            age = 999
        if age > 7:
            tb['보유 확인 필요'] = f'보유 캡처가 {age}일 전({upd[:10]}) — 맞추기 전에 새 캡처로 수량 확인'
        if stop:   # 환율·종가를 모르면 수량을 만들지 않음(틀린 수량보다 빈칸)
            tb['표 못 만듦'] = stop
            tables.append(tb)
            continue
        val = {t: n * dec(close(t)) for t, n in q.items()}
        tot = sum(val.values()) + usd_cash
        base = usd_cash + sum(x for t, x in val.items() if t in managed)   # 규칙 밖을 그대로 둘 때 규칙에 쓸 자금(현금 + 규칙 안 평가액)
        rows = []
        for t in sorted(set(w) | set(q)):
            p = close(t)
            r = {'ticker': t, '규칙 몫': round(w.get(t, 0), 4), '지금 몫': round(float(val.get(t, 0) / tot), 4) if tot else None,
                 '지금 수량': float(q.get(t, 0)), '종가': p, '목표 수량': lots(w.get(t, 0), tot, p)}
            r['차이'] = round(float(r['목표 수량'] - q.get(t, 0)), 4)
            n2 = lots(w.get(t, 0), base, p) if t in managed else float(q[t])
            r['목표 수량(규칙 밖 유지)'], r['차이(규칙 밖 유지)'] = n2, round(float(dec(n2) - q.get(t, 0)), 4)
            if t not in managed:
                r['note'] = '규칙 밖 종목 — 석스님 판단(전환 때 한 번에)'
            elif t not in w:
                r['note'] = '포트 v2 자산이지만 이번 몫은 0 — 덜기'
            rows.append(r)
        tb.update({'평가액(달러)': round(float(tot), 2), '규칙 자금(규칙 밖 유지, 달러)': round(float(base), 2), 'rows': rows})
        tables.append(tb)
    if v.get('맞춤'):
        mean = '이 점검일은 맞추는 주(권고 또는 규칙 전환 — v1→v2, v2→v2.1) — 이 표대로 한 번에 맞춤(규칙 밖 종목은 석스님 판단)'
    else:
        mean = '권고 없는 주 — 참고만, 손대지 않음'
    if broken:   # 지문을 비워 판정 파일이 고쳐지면 같은 판이어도 다시 만든다
        fp = None
        print(broken, file=sys.stderr)
    out = {'asof': st['asof'], 'sig': st.get('sig'), 'fp': fp, 'criteria': st.get('criteria'), 'v': 2, 'from': 'core/criteria/state.json',
           '체결일': st.get('체결일'), '주문(공개 판정)': [f"{o['kind']} {o['asset']} {o['act']}" for o in st.get('주문', [])],
           '표': tables, '뜻': mean}
    json.dump(out, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f"v2 계좌 표 {len(tables)}개 → {os.path.basename(path)}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
