#!/usr/bin/env python3
"""회의를 여는 신호 가운데 다른 앱의 답, 글에서 나온 큰 소식, 보유 변화(12/25 석스님, JUDGE.md 21절). acct_watch.py의 scan이 부른다.

코드는 찾아서 줄에 세우기만 한다. 신호는 회의를 열 뿐 추천을 바꾸지 않는다.

| 무엇 | 언제 회의 | 왜 |
|---|---|---|
| 석스 콜과 타점이 함께 나빠짐 | 두 거래일 자료에서 이어지면 바로 | 하루 가격으로 답을 뒤집지 않으려고. 석스 콜은 저울과 타점을 합친 답이라 값과 흐름이 함께 나빠진 때다 |
| 앱의 계산법이 바뀌어 달라진 답 | 열지 않음 | 회사 사정이 바뀐 것이 아님(core/share/moves.json의 rule) |
| 저울만 나빠짐 | 두 거래일 이어지면 토요일 | 주가가 올라 비싸진 때가 많음 |
| 타점·차트만 바뀜 | 회의를 열지 않음(자료로만) | 12/23~12/25 사흘에 650번 바뀜 |
| 큰 소식(확인·보도) | 바로. 같은 회사로 이레에 두 번까지, 그다음은 토요일 | AI가 읽고 크기를 가린 것만(장부 share/news.json) |
| 큰 소식(소문, 두 번째 확인 전) | 토요일 | 확인되면 다시 줄에 서고 바로 |
| 앞서 전한 소식이 취소됨 | 그 소식으로 회의를 세웠으면 같은 빠르기로 다시 | 옛 소식으로 정한 답이 남지 않게 |
| 엇갈리는 소문이 붙음 | 열지 않음(자료로만) | 확인된 사실은 그대로임 |
| 레이더가 콜에서 새로 찾은 것 | 그 발표로 회의를 열었으면 토요일, 아니면 바로 | 한 발표로 두 번 열지 않으려고 |
| 추천과 다른 쪽으로 사고팖 | 마지막으로 고친 지 20분 뒤 바로 | 옛 추천은 그 자리에서 멈춤 |
| 추천대로 사고팖 | 열지 않음 | 추천을 따르는 중 |
"""
import datetime as dt

SETTLE_DAYS = 2      # 답이 이만큼의 거래일 자료에서 이어져야 바뀐 것으로 침
SAME_D, SAME_N = 7, 2      # 같은 회사의 큰 소식으로 이만큼(일) 안에 바로 여는 횟수
NEWS_H = 26          # 글 소식 파일이 이보다 묵으면 못 읽은 것
QUIET_MIN = 20       # 보유를 고친 지 이만큼(분) 지나야 회의를 엶. 여러 종목을 이어서 넣으실 때 한 번만 열리게
NEAR = 3.0           # 추천 비중과 이만큼(%p) 안이면 같은 것으로 봄


def ts(s):
    t = dt.datetime.fromisoformat(str(s))
    if not t.tzinfo:
        raise ValueError('시간대가 없는 시각')
    return t


def _memo(q, k, val, now):
    q[k] = {'val': val, 'state': '끝', 'when': 'week', 'found': now.isoformat(timespec='seconds')}
    return q[k]


def lately(q, a, t, now, days=SAME_D):
    """이 계좌에서 그 회사로 요 며칠 세운 '바로' 신호의 수."""
    return sum(1 for k, e in q.items() if k.startswith(a + '|') and e.get('when') == 'now' and (e.get('sig') or {}).get('t') == t and dt.timedelta() <= now - ts(e['found']) <= dt.timedelta(days=days))


def ruled(moves):
    """{(앱, 티커)} = 지금 답이 회사 사정이 아니라 앱의 계산법이 바뀌어 달라진 것(core/share/moves.json의 rule)."""
    last = {}
    for m in (moves or {}).get('moves') or [] if isinstance(moves, dict) else []:
        if isinstance(m, dict) and m.get('turn'):
            k = (m.get('app'), m.get('on'))
            if k not in last or m.get('n', 0) > last[k].get('n', 0):
                last[k] = m
    return {k for k, m in last.items() if m.get('rule')}


def apps(q, a, names, board, now, put, say, nm, rule=frozenset()):
    """앱의 답. 게시판의 asof(그 앱이 본 자료의 날)로 며칠 이어졌는지 센다. 처음 본 답은 기준으로만 삼는다. rule에 든 답(계산법이 바뀐 것)만으로 나빠졌으면 회의를 열지 않고 새 기준으로 삼는다."""
    asof = {k: v.get('asof') for k, v in (board.get('apps') or {}).items() if isinstance(v, dict)}
    at = {(n.get('app'), n.get('on')): n for n in board.get('notes') or []}
    for t in sorted(names):
        need = {'down': ('pb', 'ta'), 'value': ('fund',)}
        for key, who in need.items():
            got = [at.get((w, t)) for w in who]
            if not all(n and n.get('d') in ('up', 'mid', 'down') for n in got):      # 못 읽은 답은 바뀐 것으로 치지 않음
                continue
            if not all(asof.get(w) for w in who):
                continue
            day = min(asof[w] for w in who)
            on, k = all(n['d'] == 'down' for n in got), f'{a}|seen:{key}:{t}'
            m = q.get(k) or _memo(q, k, {'on': on, 'days': [], 'n': 0}, now)
            v = m['val']
            if on == v['on']:
                v['days'] = []
                continue
            v['days'] = sorted({*v['days'], day})
            if len(v['days']) < SETTLE_DAYS:
                continue
            v.update(on=on, days=[])
            if on and not all((w, t) in rule for w in who):
                v['n'] += 1
                line = f"{nm.get(t, t)}: " + ('석스 콜과 타점의 답이 함께 나빠져 두 거래일째 이어집니다.' if key == 'down' else '펀더멘털 저울이 지금 값이 비싸다고 답을 바꿨습니다.')
                put(q, a, f'app-{key}:{t}', 'now' if key == 'down' and not lately(q, a, t, now) else 'week', v['n'], say('바꿀 신호', line, ' · '.join(str(n.get('k')) for n in got), t=t), now)


def radar(q, a, names, board, cut, now, put, say, nm):
    """실적 레이더가 새 콜에서 찾은 달라진 점. 같은 발표로 이미 회의를 세웠으면 토요일에 본다."""
    for n in board.get('notes') or []:
        t = n.get('on')
        if n.get('app') != 'radar' or t not in names or not n.get('k'):
            continue
        had = any(k.startswith(f'{a}|earn:{t}:') and e.get('sig') and now - ts(e['found']) <= dt.timedelta(days=10) for k, e in q.items())
        put(q, a, f'radar:{t}', 'week' if had else 'now', n['k'], say('실적', f"{nm.get(t, t)}: {n.get('why') or n.get('say') or ''}", t=t), now, bool(n.get('at')) and ts(n['at']) <= cut)


def news(q, a, names, box, cut, now, put, say):
    """글에서 나온 큰 소식(장부 share/news.json). 크기와 확실함은 그쪽 AI가 가렸고 여기서는 옮기기만 한다."""
    for x in box.get('items') or [] if isinstance(box, dict) else []:
        try:
            mine, first, seen = sorted(set(x['on']) & set(names)), ts(x['first_at']), ts(x['at'])
            key, line = f"news:{x['id']}", str(x['line']).strip()
            val = [x.get('rev', 1), x.get('sure') != '소문', x.get('checked') is True, bool(x.get('cancel')), bool(x.get('doubt'))]
        except (KeyError, TypeError, ValueError):
            continue
        if not mine or x.get('big') not in ('바로', '토요일') or not line or x.get('out'):
            continue
        t, sure, e = mine[0], x.get('sure') in ('확인', '보도'), q.get(f'{a}|{key}')
        if x.get('cancel'):      # 앞서 넘긴 소식이 취소되거나 부인됨. 그 소식으로 회의를 세운 적이 있을 때만 다시 따짐
            if e and e.get('sig') and e['val'] != val:
                put(q, a, key, 'now' if e['when'] == 'now' else 'week', val, say('바꿀 신호', f'앞서 전한 소식이 취소되거나 부인됐습니다: {line}', t=t), now)
            continue
        if e and val[4] and not e['val'][4] and e['val'][1:4] == val[1:4]:      # 엇갈리는 소문만 붙음. 회의 자료에는 실리고 회의를 새로 열지는 않음
            e['val'] = val
            continue
        earn = str(x.get('fact') or '')
        if earn.startswith('earn:') and f'{a}|{earn}' in q:      # 그 발표는 실적 신호가 이미 맡음
            continue
        fast = x['big'] == '바로' and sure and x.get('checked') is True and lately(q, a, t, now) < SAME_N
        src = next((s.get('url') for s in x.get('src') or [] if isinstance(s, dict) and s.get('url')), '')
        put(q, a, key, 'now' if fast else 'week', val, say('바꿀 신호', line if sure else f'확인되지 않은 소식: {line}', src=src, t=t), now, first <= cut and seen <= cut)


def news_bad(box, now):
    """글 소식 파일이 믿을 만한가 → 문제들."""
    if not isinstance(box, dict):
        return ['글에서 나온 큰 소식(news.json)을 읽지 못함']
    try:
        old = not dt.timedelta(minutes=-5) <= now - ts(box['made']) <= dt.timedelta(hours=NEWS_H)
    except (KeyError, TypeError, ValueError):
        old = True
    bad = ['글에서 나온 큰 소식이 하루 넘게 묵음'] if old else []
    f = box.get('apps') or box.get('feeds') or {}
    return bad + [f'글 소식의 원천 {k}을 읽지 못함' for k, v in f.items() if isinstance(v, dict) and v.get('ok') is False]


def hold(q, a, now_, rec, now, put, say):
    """보유 변화. now_ = {fp 지문, qty {티커: 수량}, val {티커: 원화 값} 또는 None, cash 원화 또는 None}, rec = {티커: 추천 비중 %} 또는 None(추천 없음).
    추천과 다른 쪽으로 움직였을 때만 회의를 세운다. 사고팔아도 총액은 그대로다. 장부의 현금은 늦거나 비는 때가 많아, 종목이 바뀐 때의 총액은 앞서 알던 총액보다 작게 잡지 않는다(나눠 사시는 중에 비중이 부풀지 않게). 현금만 따로 고치시면 그 값을 믿는다."""
    k, val, cash = f'{a}|seen:hold', now_['val'], now_['cash']
    m, stock = q.get(k), sum(val.values()) if val is not None else None
    old = (m or {}).get('val') or {}
    same, tot = bool(m) and old.get('fp') == now_['fp'], None if stock is None else stock + (cash or 0)
    if m and tot is not None and old.get('tot') and old.get('stock') is not None and not (same and cash is not None and cash != old.get('cash')):
        tot = max(tot, old['tot'] + (stock - old['stock'] if same else 0))
    new = {'fp': now_['fp'], 'qty': now_['qty'], 'cash': cash, **({'tot': old.get('tot'), 'stock': old.get('stock')} if tot is None else {'tot': tot, 'stock': stock})}
    if same:
        m['val'] = new
        return
    _memo(q, k, new, now)
    if m is None or rec is None:
        return
    off = []
    for t in sorted(set(old.get('qty') or {}) | set(now_['qty'])):
        d = now_['qty'].get(t, 0) - (old.get('qty') or {}).get(t, 0)
        w = (val or {}).get(t, 0) / tot * 100 if tot and (t in (val or {}) or not now_['qty'].get(t)) else None
        r = rec.get(t, 0)
        if d and (w is None or d > 0 and (not r or w > r + NEAR) or d < 0 and w < r - NEAR):
            off.append(t)
    put(q, a, 'hold', 'now', now_['fp'], say('보유 변화', f"추천과 다르게 사고파셨습니다({', '.join(off)}). 새 보유를 기준으로 추천과 분석을 다시 정합니다.", t=off[0] if len(off) == 1 else None) if off else None, now)


def now_of(v, ctx, is_kr, norm):
    """장부의 계좌 한 칸(holdings·cash) → hold가 보는 모양. 종가가 하나라도 없으면 val은 None(비중을 모름)."""
    us, kr, qty, val = ctx['cells']['US'], ctx['cells']['KR'], {}, {}
    for h in v.get('holdings') or []:
        t, n = norm(h['ticker']), float(h.get('qty') or 0)
        qty[t] = qty.get(t, 0) + n
        own = is_kr(h['ticker'])
        day = (kr[-1][0] if own else us[-1][1]) if us and kr else None
        b = (ctx['bars'].get(h['ticker']) or {}).get(day)
        if val is not None:
            val = {**val, t: val.get(t, 0) + n * b['c'] * (1 if own else ctx['fxs'][us[-1][1]])} if b else None
    c = v.get('cash') or {}
    cash = sum(float(x) * (ctx['fxs'][us[-1][1]] if k == 'USD' else 1) for k, x in c.items() if k in ('KRW', 'USD')) if c and us else None
    return {'fp': '', 'qty': {t: round(n, 6) for t, n in qty.items() if n}, 'val': val, 'cash': cash}
