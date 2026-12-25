#!/usr/bin/env python3
"""회의를 여는 신호 가운데 다른 앱의 답, 글에서 나온 큰 소식, 보유 변화(12/25 석스님, JUDGE.md 21절). acct_watch.py의 scan이 부른다.

코드는 찾아서 줄에 세우기만 한다. 신호는 회의를 열 뿐 추천을 바꾸지 않는다.

| 무엇 | 언제 회의 | 왜 |
|---|---|---|
| 석스 콜과 타점이 함께 나빠짐 | 두 거래일 자료에서 이어지면 바로 | 하루 가격으로 답을 뒤집지 않으려고. 석스 콜은 저울과 타점을 합친 답이라 값과 흐름이 함께 나빠진 때다 |
| 앱의 계산법이 바뀌어 달라진 답 | 열지 않음 | 회사 사정이 바뀐 것이 아님(core/share/moves.json의 rule) |
| 저울만 나빠짐 | 두 거래일 이어지면 토요일 | 주가가 올라 비싸진 때가 많음 |
| 타점·차트만 바뀜 | 회의를 열지 않음(자료로만) | 12/23~12/25 사흘에 650번 바뀜 |
| 큰 소식(확인·보도) | 바로. 같은 회사의 글 소식으로 이레에 두 번까지, 그다음은 토요일 | AI가 읽고 크기를 가린 것만(장부 share/news.json) |
| 큰 소식(소문, 두 번째 확인 전) | 토요일 | 확인되면 다시 줄에 서고 바로 |
| 앞서 전한 소식이 취소됨 | 그 소식으로 회의를 세웠으면 같은 빠르기로 다시 | 옛 소식으로 정한 답이 남지 않게 |
| 엇갈리는 소문이 붙음 | 열지 않음(자료로만) | 확인된 사실은 그대로임 |
| 레이더가 콜에서 새로 찾은 것 | 그 발표로 회의를 열었으면 토요일, 아니면 바로 | 한 발표로 두 번 열지 않으려고 |
| 추천에 없는 종목을 사거나 추천 종목을 다 팖 | 20분 뒤 바로 | 옛 추천은 그 자리에서 멈춤. 그 안에 되돌리시면 없던 일 |
| 산 뒤의 비중이 추천과 3%p 넘게 다름 | 토요일. 매수 안내는 그대로 | 장부의 현금이 늦거나 비는 때가 많아 비중만으로는 확실하지 않음 |
| 추천대로 사고팖 | 열지 않음 | 추천을 따르는 중 |

이 신호들은 core/wealth/acct_gate.json의 open이 true일 때만 줄에 선다. 회의를 열 수 없을 때 줄에만 서면 매수 안내가 회의도 없이 멈추기 때문이다.
"""
import datetime as dt

SETTLE_DAYS = 2      # 답이 이만큼의 거래일 자료에서 이어져야 바뀐 것으로 침
SAME_D, SAME_N = 7, 2      # 같은 회사의 큰 소식으로 이만큼(일) 안에 바로 여는 횟수
NEWS_H = 26          # 글 소식 파일이 이보다 묵으면 못 읽은 것
CALL_D = 4           # 실적 신호와 레이더의 콜 날짜가 이만큼(일) 안이면 같은 발표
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


def lately(q, a, t, now, but='', days=SAME_D):
    """이 계좌에서 그 회사의 글 소식으로 요 며칠 바로 연 횟수(실적·보유 같은 다른 신호와, but에 적은 그 소식의 아직 답하지 않은 판은 세지 않음). runs = 같은 소식의 앞 판으로 바로 열었던 때들."""
    near = lambda s: dt.timedelta() <= now - ts(s) <= dt.timedelta(days=days)      # noqa: E731
    mine = [(k, e) for k, e in q.items() if k.startswith(a + '|news:') and (e.get('sig') or {}).get('t') == t]
    return sum(near(s) for _, e in mine for s in e.get('runs') or []) + sum(e.get('when') == 'now' and not (k == but and e['state'] != '끝') and near(e['found']) for k, e in mine)


def ruled(moves):
    """{(앱, 티커)} = 지금 답이 회사 사정이 아니라 앱의 계산법이 바뀌어 달라진 것(core/share/moves.json의 rule)."""
    last = {}
    for m in (moves or {}).get('moves') or [] if isinstance(moves, dict) else []:
        if isinstance(m, dict) and m.get('turn'):
            k = (m.get('app'), m.get('on'))
            if k not in last or m.get('n', 0) > last[k].get('n', 0):
                last[k] = m
    return {k for k, m in last.items() if m.get('rule')}


def apps(q, a, names, board, now, put, say, nm, rule=frozenset(), rid='', cut='', step=None):
    """앱의 답. 함께 보는 앱들의 자료의 날(asof)이 같고, 바로 다음 거래일로 이어진 것만 센다. step(티커, 날) = 그날 뒤 첫 거래일.
    기준은 추천(rid)마다 새로 잡는다. 회의가 본 자료(cut 날까지)에서 이미 나빴던 답은 기준이고, 처음 봤을 때 나빴어도 자료가 그 뒤 날짜면 새로 나빠진 것으로 센다.
    이번에 달라진 앱의 답이 모두 계산법 때문(rule)이면 회의를 열지 않고 새 기준으로 삼는다."""
    asof = {k: v.get('asof') for k, v in (board.get('apps') or {}).items() if isinstance(v, dict)}
    at = {(n.get('app'), n.get('on')): n for n in board.get('notes') or [] if isinstance(n, dict)}
    for t in sorted(names):
        for key, who in {'down': ('pb', 'ta'), 'value': ('fund',)}.items():
            got = [at.get((w, t)) for w in who]
            if not all(n and n.get('d') in ('up', 'mid', 'down') for n in got) or not all(asof.get(w) for w in who):      # 못 읽은 답은 바뀐 것으로 치지 않음
                continue
            if len({asof[w] for w in who}) > 1:      # 한 앱이 아직 앞날 자료면 같은 날이 될 때까지 기다림
                continue
            day, on, k = asof[who[0]], all(n['d'] == 'down' for n in got), f'{a}|seen:{key}:{t}'
            m = q.get(k)
            if not m or m['val'].get('rid') != rid:
                new = on and day > cut
                m = _memo(q, k, {'rid': rid, 'on': on and not new, 'was': [None] * len(who) if new else [n['d'] for n in got], 'last': '', 'days': 0, 'n': (m or {'val': {}})['val'].get('n', 0)}, now)
            v = m['val']
            if not isinstance(v['last'], str):      # 옛 모양(앱마다의 날 목록)
                v.update(last='', days=0)
            if on == v['on']:
                v.update(days=0, last='', was=[n['d'] for n in got])
                continue
            if v['last'] and day <= v['last']:      # 아직 새 날의 자료가 아님
                continue
            v.update(days=v['days'] + 1 if v['last'] and step(t, v['last']) == day else 1, last=day)
            if v['days'] < SETTLE_DAYS:
                continue
            turned = [w for w, x, n in zip(who, v['was'], got) if x != n['d']]
            v.update(on=on, days=0, last='', was=[n['d'] for n in got])
            if on and not (turned and all((w, t) in rule for w in turned)):
                v['n'] += 1
                line = f"{nm.get(t, t)}: " + ('석스 콜과 타점의 답이 함께 나빠져 두 거래일째 이어집니다.' if key == 'down' else '펀더멘털 저울이 지금 값이 비싸다고 답을 바꿨습니다.')
                put(q, a, f'app-{key}:{t}', 'now' if key == 'down' else 'week', v['n'], say('바꿀 신호', line, ' · '.join(str(n.get('k')) for n in got), t=t), now)


def radar(q, a, names, board, cut, now, put, say, nm):
    """실적 레이더가 새 콜에서 찾은 달라진 점. 같은 발표로 이미 회의를 세웠으면 토요일에 본다."""
    for n in board.get('notes') or []:
        if not isinstance(n, dict):
            continue
        t = n.get('on')
        if n.get('app') != 'radar' or t not in names or not n.get('k'):
            continue
        try:
            seen, call = bool(n.get('at')) and ts(n['at']) <= cut, dt.date.fromisoformat(str(n['k'])[:10])      # k = 그 콜의 날
        except ValueError:
            continue
        had = any(k.startswith(f'{a}|earn:{t}:') and e.get('sig') and abs((ts(e['found']).date() - call).days) <= CALL_D for k, e in q.items())
        put(q, a, f'radar:{t}', 'week' if had else 'now', n['k'], say('실적', f"{nm.get(t, t)}: {n.get('why') or n.get('say') or ''}", t=t), now, seen)


def news(q, a, names, box, cut, now, put, say):
    """글에서 나온 큰 소식(장부 share/news.json). 크기와 확실함은 그쪽 AI가 가렸고 여기서는 옮기기만 한다."""
    for x in box.get('stories') or [] if isinstance(box, dict) else []:
        try:
            mine, first, seen = sorted(set(x['on']) & set(names)), ts(x['first_at']), ts(x['at'])
            key, line = f"news:{x['id']}", str(x['line']).strip()
            val = [x.get('rev', 1), x.get('sure') != '소문', x.get('checked') is True, bool(x.get('cancel')), bool(x.get('doubt')), [line, x['big'], x.get('fact')]]
        except (KeyError, TypeError, ValueError):
            continue
        if not mine or x.get('big') not in ('바로', '토요일') or not line or x.get('out'):
            continue
        me = f'{a}|{key}'
        t, sure, e = min(mine, key=lambda y: lately(q, a, y, now, me)), x.get('sure') in ('확인', '보도'), q.get(me)
        if e and e['state'] == '끝' and seen <= cut:      # 이미 답한 소식의 새 판도 추천을 정한 회의가 본 것
            e['val'] = val
            continue
        if x.get('cancel'):      # 앞서 넘긴 소식이 취소되거나 부인됨. 그 소식으로 회의를 세운 적이 있을 때만 다시 따짐
            if e and e.get('sig') and e['val'] != val:
                put(q, a, key, 'now' if e['when'] == 'now' else 'week', val, say('바꿀 신호', f'앞서 전한 소식이 취소되거나 부인됐습니다: {line}', t=t), now)
            continue
        if e and val[4] and not e['val'][4] and e['val'][1:4] + e['val'][5:] == val[1:4] + val[5:]:      # 내용은 그대로고 엇갈리는 소문만 붙음. 회의 자료에는 실리고 회의를 새로 열지는 않음
            e['val'] = val
            continue
        earn = str(x.get('fact') or '')
        same = earn.startswith('earn:') and bool((q.get(f'{a}|{earn}') or {}).get('sig'))      # 그 발표로는 실적 신호가 이미 회의를 세움. 새 사실일 수 있어 버리지 않고 토요일에 봄
        fast = not same and x['big'] == '바로' and sure and x.get('checked') is True and lately(q, a, t, now, me) < SAME_N
        fast = fast or bool(e and e['state'] != '끝' and e['when'] == 'now')      # 아직 답하지 않은 급한 소식은 새 판이 와도 토요일로 미루지 않음
        src = next((s.get('url') for s in x.get('src') or [] if isinstance(s, dict) and s.get('url')), '')
        put(q, a, key, 'now' if fast else 'week', val, say('바꿀 신호', line if sure else f'확인되지 않은 소식: {line}', src=src, t=t), now, first <= cut and seen <= cut)
        if e and q[me] is not e and e.get('sig'):      # 답한 소식의 새 판. 앞 판으로 바로 열었던 때를 이어 적어 이레 두 번을 넘지 않게
            q[me]['runs'] = [s for s in [*(e.get('runs') or []), *([e['found']] if e['when'] == 'now' and e['state'] == '끝' else [])] if now - ts(s) <= dt.timedelta(days=SAME_D)]      # 끝난 회의 이름을 적는 past(acct_watch.settle)와 다른 칸


def news_bad(box, now):
    """글 소식 파일이 믿을 만한가 → 문제들."""
    if not isinstance(box, dict) or not isinstance(box.get('stories'), list):
        return ['글에서 나온 큰 소식(news.json)을 읽지 못함']
    try:
        old = not dt.timedelta(minutes=-5) <= now - ts(box['made']) <= dt.timedelta(hours=NEWS_H)
    except (KeyError, TypeError, ValueError):
        old = True
    bad = ['글에서 나온 큰 소식이 하루 넘게 묵음'] if old else []
    f = box.get('apps') or box.get('feeds') or {}
    if not isinstance(f, dict):
        return bad + ['글 소식의 원천 상태를 읽지 못함']
    return bad + [f'글 소식의 원천 {k}을 읽지 못함' for k, v in f.items() if isinstance(v, dict) and v.get('stop', v.get('ok') is False)]      # stop = 새 소식을 못 보고 있음. ok는 미룬 이야기 한 건에도 false라 stop이 없을 때만 봄


def hold(q, a, now_, rec, rid, now, put, say, own=None):
    """보유 변화. now_ = {fp 지문, qty {티커: 수량}, val {티커: 원화 값} 또는 None(시세가 빠짐), cash 원화 또는 None(모름)}, rec = {티커: 추천 비중 %} 또는 None(아직 모름), rid = 추천 번호.
    그 추천을 정했을 때의 보유(own, 기록에 없으면 처음 봤을 때의 것)를 base로 삼아 셈하므로 여러 번 나눠 고치셔도 앞의 것을 잊지 않고, 비중을 모르던 동안의 거래도 알게 된 뒤에 본다.
    - 확실한 것(바로): 추천에 없는 종목을 더 샀거나, 추천에 있는 종목을 (이 추천 뒤에 사신 것이라도) 모두 팔았음. 수량만 보면 되므로 현금이나 시세가 틀려도 헛울리지 않는다.
    - 비중으로만 보이는 것(토요일, 매수 안내는 그대로): 장부의 현금은 늦거나 비는 때가 많아 비중은 확실하지 않다. 한 주를 빼도 추천보다 많거나, 한 주를 더해도 모자랄 때만 적는다."""
    k, qty = f'{a}|seen:hold', {t: n for t, n in now_['qty'].items() if n > 0}
    m = q.get(k)
    if not m or m['val'].get('rid') != rid:
        m = _memo(q, k, {'rid': rid, 'base': qty if own is None else {t: n for t, n in own.items() if n > 0}, 'fp': now_['fp'], 'off': [], 'near': []}, now)
        for x in ('hold', 'share'):      # 앞 추천에 견준 것은 새 추천에 뜻이 없음
            if (e := q.get(f'{a}|{x}')) and e['state'] == '대기':
                e['state'] = '끝'
    v = m['val']
    v['fp'] = now_['fp']
    v['had'] = sorted({*(v.get('had') or []), *v['base'], *qty})      # 이 추천 뒤로 한 번이라도 가졌던 종목. 추천 비중을 모르는 동안에도 쌓음
    if rec is None:
        return
    base, val, cash = v['base'], now_['val'] if qty else {}, now_['cash']
    d = {t: qty.get(t, 0) - base.get(t, 0) for t in {*base, *qty}}
    off = sorted(t for t, x in d.items() if x > 0 and not rec.get(t)) + [t for t in v['had'] if rec.get(t) and not qty.get(t)]
    if off != v['off']:
        v['off'] = off
        e = q.get(f'{a}|hold')
        if off:
            put(q, a, 'hold', 'now', [rid, off, now_['fp']], say('보유 변화', f"추천과 다르게 사고파셨습니다({', '.join(off)}). 새 보유를 기준으로 추천과 분석을 다시 정합니다.", t=off[0] if len(off) == 1 else None), now)
        elif e:      # 되돌리심. 회의가 이미 답했어도 값을 비워, 같은 것을 다시 하시면 새 일
            e.update(state='끝', val=None)
    if val is None or qty and not sum(val.values()):      # 다 파셨으면 값을 몰라도 비중 대기를 끝냄
        return
    tot, near = sum(val.values()) + (cash or 0), []
    for t, x in d.items():
        if x and rec.get(t) and qty.get(t):
            w, one = val[t] / tot * 100, val[t] / qty[t] / tot * 100
            if x > 0 and cash is not None and w - one > rec[t] + NEAR or x < 0 and w + one < rec[t] - NEAR:
                near.append(t)
    if sorted(near) != v['near']:
        v['near'] = sorted(near)
        e = q.get(f'{a}|share')
        if not near and e:
            e.update(state='끝', val=None)
        elif near:
            put(q, a, 'share', 'week', [rid, v['near']], say('보유 변화', f"산 뒤의 비중이 추천과 다르게 보입니다({', '.join(v['near'])}). 현금이 맞게 적혔는지와 함께 봅니다."), now)


def now_of(v, ctx, is_kr, norm, fp):
    """장부의 계좌 한 칸(holdings·cash) → hold가 보는 모양. 종가나 환율이 하나라도 없으면 val은 None(비중을 모름). fp = 지문을 만드는 함수. 수량과 지문을 한 번 읽은 같은 자료에서 만든다."""
    us, kr, qty, val = ctx['cells']['US'], ctx['cells']['KR'], {}, {}
    own = [h for h in v['holdings'] or [] if h.get('qty')]
    fx = ctx['fxs'].get(us[-1][1]) if us else None
    for h in own:
        t, n, home = norm(h['ticker']), float(h['qty']), is_kr(h['ticker'])
        qty[t] = round(qty.get(t, 0) + n, 6)
        b = (ctx['bars'].get(h['ticker']) or {}).get(kr[-1][0] if home else us[-1][1]) if us and kr else None
        val = {**val, t: val.get(t, 0) + n * b['c'] * (1 if home else fx)} if val is not None and b and (home or fx) else None
    c = v.get('cash') or {}
    cash = sum(float(x) * (fx if k == 'USD' else 1) for k, x in c.items() if k in ('KRW', 'USD')) if c and (fx or 'USD' not in c) else None
    return {'fp': fp(own), 'qty': qty, 'val': val, 'cash': cash}
