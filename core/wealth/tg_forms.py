#!/usr/bin/env python3
"""텔레그램 틀 셋 — 대세 카드 · 새 기업·ETF 추천 · 행동 요령 울림 (석스님 12/18 05:08, JUDGE.md 6절·17절 '알림').

"이런 대세와 새로운 기업 추천, 구체적 행동요령은 텔레그램과 앱 알림으로 줘..텔레그램은 내용을 구체적으로 적어서 보여줘.. 앱 보라고 알림만 보내지 말고"

글은 장부(비공개 seoks-ledger) wealth/alerts.jsonl 'tg' 칸에만 들어가고, push.py가 석스님 1:1 봇 대화로 본문 그대로 보낸다(4,000자 단위로 나눔).
담는 것: 계좌 별칭·종목·비중 %→%·주 수·가격선·까닭. 쓰지 않는 것: 계좌 번호·원화 잔고·평가 금액·비밀번호(push.py가 한 번 더 걸러 냄).
표준 라이브러리만.
"""


def _v(x, d='-'):
    return d if x in (None, '', []) else x


def acct_rows(rows):
    """계좌별 할 일 표 — [{account, ticker, from_pct, to_pct, shares, price, why}] → 줄들."""
    out = []
    for r in rows or []:
        if not isinstance(r, dict):
            continue
        s = f"· {_v(r.get('account'), '계좌')} — {_v(r.get('ticker'), '')}"
        if r.get('from_pct') is not None or r.get('to_pct') is not None:
            s += f" {_v(r.get('from_pct'), '?')}%→{_v(r.get('to_pct'), '?')}%"
        if r.get('shares') not in (None, ''):
            s += f" · {r['shares']}주"
        if r.get('price') not in (None, ''):
            s += f" · 가격선 {r['price']}"
        if r.get('why'):
            s += f" · {r['why']}"
        out.append(s)
    return out


def stance_card(cur, rows=None, note=None):
    """대세 카드: 국면·방향·확신 / 바뀐 점 / 근거 셋 / 무효·확인 조건 / 계좌별 할 일 / 다음 협의체."""
    w = cur.get('why') or {}
    L = [f"[대세] {_v(cur.get('phase'))} · {_v(cur.get('direction'))} · 확신 {_v(cur.get('conf'))}% ({_v(cur.get('day'))})",
         f"바뀐 점: {_v(cur.get('changed'))}"]
    if cur.get('alarm'):
        L.append(f"★ {cur['alarm']}")
    L += ['근거', f"· 펀더(실적 레이더): {_v(w.get('fund'))}", f"· 센티: {_v(w.get('senti'))}", f"· 매크로: {_v(w.get('macro'))}"]
    if w.get('all'):
        L.append(f"· 종합: {w['all']}")
    inv = [c.get('text') or f"{c.get('what')} {c.get('op')} {c.get('value')}" for c in cur.get('invalid_if') or [] if isinstance(c, dict)]
    L.append('무효 조건: ' + (' / '.join(inv) or '-'))
    L.append('확인 조건: ' + (' / '.join(str(x) for x in cur.get('confirm_if') or []) or '-'))
    ar = acct_rows(rows)
    L += (['계좌별 지금 할 일'] + ar) if ar else ['계좌별 지금 할 일: ' + (note or '정리 중 — 행동 요령 반영 뒤 이어서 보냄')]
    L.append(f"다음 협의체: {_v(cur.get('next'), '토 07:00 정기')}")
    return '\n'.join(L)


def pick_card(p):
    """새 기업·ETF 추천(추천 포트 교체 포함): 무엇을 · 왜(시대 흐름·실적·밸류) · 넣는 비중 · 빼는 것과 까닭 · 깨지는 조건.
    p = {port, in:[{ticker, why, flow?, earn?, value?}], out:[{ticker, why}], weights:{티커: %}, why, risk}"""
    wts = p.get('weights') or {}
    L = [f"[새 추천] {_v(p.get('port'), '추천 포트')} — {_v(p.get('stance'), '교체')}"]
    for x in p.get('in') or []:
        if not isinstance(x, dict):
            continue
        t = x.get('ticker')
        L.append(f"+ {t}" + (f" 비중 {wts[t]}%" if t in wts else ''))
        for k, lab in (('flow', '시대 흐름'), ('earn', '실적'), ('value', '밸류')):
            if x.get(k):
                L.append(f"  {lab}: {x[k]}")
        if x.get('why'):
            L.append(f"  왜: {x['why']}")
    for x in p.get('out') or []:
        if isinstance(x, dict):
            L.append(f"− {x.get('ticker')} 뺌 — {_v(x.get('why'))}")
    if p.get('why'):
        L.append(f"종합: {p['why']}")
    L.append(f"깨지는 조건: {_v(p.get('risk'))}")
    return '\n'.join(L)


def act_card(x, now_s=None, stance=None, rows=None):
    """행동 요령 울림: 원인 한 줄(쉬운 말) · 계좌별 할 일 · 대세와의 관계 · 안 하면 생길 일."""
    cause = x.get('cause') or x.get('label') or f"{_v(x.get('target'))} {_v(now_s, '')} — 미리 걸어 둔 선에 닿음".strip()
    L = [f"[행동 요령] {cause}"]
    ar = acct_rows(rows or ([{'account': x.get('account'), 'ticker': x.get('target'), 'from_pct': x.get('from_pct'),
                              'to_pct': x.get('to_pct'), 'shares': x.get('shares'), 'price': x.get('price_line'),
                              'why': x.get('action')}] if x.get('account') or x.get('action') else []))
    L += (['계좌별 할 일'] + ar) if ar else []
    if stance and stance.get('direction'):
        g = x.get('stance_gate')
        L.append(f"대세와의 관계: 지금 대세 {stance.get('phase')} · {stance.get('direction')}" +
                 (f" — 이 행동은 {', '.join(g) if isinstance(g, list) else g} 대세에서 사는 행동" if g else ''))
    if x.get('if_not'):
        L.append(f"안 하면: {x['if_not']}")
    return '\n'.join(L)


if __name__ == '__main__':
    c = {'day': '2026-12-17', 'phase': '중간(반등/조정)', 'direction': '중립', 'conf': 55, 'changed': '수비 → 중립',
         'why': {'fund': 'f', 'senti': 's', 'macro': 'm'}, 'invalid_if': [{'text': 'SPY 600 아래'}]}
    assert '근거' in stance_card(c) and '무효 조건' in stance_card(c)
    assert '깨지는 조건' in pick_card({'port': '공격', 'in': [{'ticker': 'MU', 'why': 'w'}], 'weights': {'MU': 10}, 'risk': 'r'})
    assert '대세와의 관계' in act_card({'target': 'QQQ', 'account': '기동', 'action': '더 산다', 'stance_gate': ['공격']}, '500', c)
    print('tg_forms 시험 통과')
