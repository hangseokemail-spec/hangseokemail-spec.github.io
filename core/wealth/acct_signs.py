#!/usr/bin/env python3
"""회의를 여는 신호 가운데 다른 앱의 답, 글에서 나온 큰 소식, 보유 변화(12/25 석스님, JUDGE.md 21절). acct_watch.py의 scan이 부른다.

코드는 찾아서 줄에 세우기만 한다. 신호는 회의를 열 뿐 추천을 바꾸지 않는다.

| 무엇 | 언제 회의 | 왜 |
|---|---|---|
| 석스 콜이 '사지 마세요'로 바뀜. 그동안 주가는 오르지 않음 | 두 거래일 자료에서 이어지면 바로 | 석스 콜의 '사지 마세요'는 실적과 값이 기준에 못 미칠 때만 나온다. 주가가 오르지 않았는데 나빠졌으면 비싸져서가 아니라 회사 쪽을 보는 눈이 달라진 것이다 |
| 석스 콜이 '사지 마세요'로 바뀜. 그동안 주가가 오름 | 두 거래일 이어지면 토요일 | 주가가 올라 비싸진 것일 수 있어 급하지 않음 |
| 앱의 계산법이 바뀌어 달라진 답 | 열지 않음 | 회사 사정이 바뀐 것이 아님(core/share/moves.json의 rule) |
| 펀더멘털 저울이 나빠짐(석스 콜이 다루지 않는 회사) | 위와 같음 | 석스 콜이 다루는 회사는 두 답이 같이 움직이므로 한 번만 셈 |
| 타점·차트가 바뀜 | 회의를 열지 않음 | 12/25 석스님 "타점을 보고 신호로 삼긴 애매함". 이미 나온 추천을 얼마나 강하게 말할지에만 씀(tone) |
| S&P 500이 이틀 연속 200일선 아래에서 마감 | 바로. 회의가 답할 때까지 매수 안내가 멈춤 | 석코노미의 '새 매수 멈춤' 기준. 파는 신호가 아니다. 다시 이틀 연속 위에서 마감하기 전에는 또 열지 않음(acct_watch.py의 signals) |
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
CALL_OFF = 10        # 석스 콜의 답이 이만큼(일) 넘게 없으면 다루지 않는 회사로 봄
CALL_D = 4           # 실적 신호와 레이더의 콜 날짜가 이만큼(일) 안이면 같은 발표
QUIET_MIN = 20       # 보유를 고친 지 이만큼(분) 지나야 회의를 엶. 여러 종목을 이어서 넣으실 때 한 번만 열리게
TONE = {'매수': {'up': ('강하게', '차트도 사기 좋은 자리입니다.'), 'mid': ('보통', '차트는 아직 사기 좋은 자리를 기다리고 있습니다.'), 'down': ('조심스럽게', '차트로는 위험 구간이라 산 뒤에 더 내릴 수 있습니다. 사는 이유는 회사 쪽에 있습니다.')},
        '매도': {'down': ('강하게', '차트로도 위험 구간입니다.'), 'mid': ('보통', '차트는 아직 방향을 정하지 못했습니다.'), 'up': ('조심스럽게', '차트는 아직 좋습니다. 파는 이유는 회사 쪽에 있습니다.')}}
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
    """{(앱, 티커): 그 자료의 날} = 가장 새로 달라진 답이 회사 사정이 아니라 앱의 계산법 때문인 것(core/share/moves.json의 rule)."""
    last = {}
    for m in (moves or {}).get('moves') or [] if isinstance(moves, dict) else []:
        if isinstance(m, dict) and m.get('turn'):
            k = (m.get('app'), m.get('on'))
            if k not in last or m.get('n', 0) > last[k].get('n', 0):
                last[k] = m
    return {k: str(m.get('asof') or '') for k, m in last.items() if m.get('rule')}


def called(q, a, t, day):
    """석스 콜이 요즘 다루던 회사인가 — 하루 이틀 빠진 것은 다루는 것으로, CALL_OFF일 넘게 답이 없으면 그만 다루는 것으로 보고 저울을 읽는다."""
    v = (q.get(f'{a}|seen:call:{t}') or {}).get('val') or {}
    seen = max(str(v.get('from') or ''), str(v.get('last') or ''))
    return bool(seen) and (dt.date.fromisoformat(day) - dt.date.fromisoformat(seen)).days <= CALL_OFF


def last_open(t, day, step):
    """그날이나 그 앞의 마지막 거래일 — 추천을 정한 날이 휴장일이어도 그때의 종가를 찾게."""
    d = dt.date.fromisoformat(day)
    while step(t, (d - dt.timedelta(days=1)).isoformat()) != d.isoformat():
        d -= dt.timedelta(days=1)
    return d.isoformat()


def apps(q, a, names, board, now, put, say, nm, rule=None, rid='', cut='', step=None, close=None):
    """앱의 답. 자료의 날(asof)이 바로 다음 거래일로 이어진 것만 센다. step(티커, 날) = 그날 뒤 첫 거래일, close(티커, 날) = 그날의 종가 또는 None.
    기준은 추천(rid)마다 새로 잡는다. 회의가 본 자료(cut 날까지)에서 이미 나빴던 답은 기준이고, 처음 봤을 때 나빴어도 자료가 그 뒤 날짜면 새로 나빠진 것으로 센다.
    달라진 답이 계산법 때문(rule)이면 회의를 열지 않고 새 기준으로 삼는다. 타점은 보지 않는다(12/25 석스님)."""
    asof = {k: v.get('asof') for k, v in (board.get('apps') or {}).items() if isinstance(v, dict)}
    at = {(n.get('app'), n.get('on')): n for n in board.get('notes') or [] if isinstance(n, dict)}
    for t in sorted(names):
        for key, w in {'call': 'pb', 'value': 'fund'}.items():
            n, day, k = at.get((w, t)), asof.get(w), f'{a}|seen:{key}:{t}'
            if not n or n.get('d') not in ('up', 'mid', 'down') or not day or key == 'value' and (('pb', t) in at or called(q, a, t, day)):      # 못 읽은 답은 바뀐 것으로 치지 않음. 석스 콜이 다루는 회사의 저울은 따로 세지 않음(오늘만 빠진 때도)
                continue
            on, m = n['d'] == 'down', q.get(k)
            if step(t, (dt.date.fromisoformat(day) - dt.timedelta(days=1)).isoformat()) != day:      # 휴장일에 찍힌 자료는 새 거래일의 것이 아님
                continue
            if not m or m['val'].get('rid') != rid or not {'on', 'last', 'days', 'from', 'n'} <= set(m['val']):      # 옛 모양으로 적힌 것도 기준부터 다시
                old = (m or {'val': {}})['val']
                new = on and day > cut and not (old.get('on') and old.get('from', '9') <= cut)      # 앞 추천 때 이미 나쁘다고 세어 회의가 본 답은 새 추천에서 다시 세지 않음
                m = _memo(q, k, {'rid': rid, 'on': on and not new, 'last': '', 'days': 0, 'from': cut if new else day, 'n': (m or {'val': {}})['val'].get('n', 0)}, now)
            v = m['val']
            if on == v['on']:
                if day >= max(v['from'], v['last']):      # 묵은 자료가 다시 온 것으로 이어지던 날을 지우지 않음
                    v.update(days=0, last='', **{'from': day})
                continue
            if v['last'] and day <= v['last'] or day <= v['from']:      # 아직 새 날의 자료가 아님
                continue
            v.update(days=v['days'] + 1 if v['last'] and step(t, v['last']) == day else 1, last=day)
            if v['days'] < SETTLE_DAYS:
                continue
            was, is_ = (close(t, last_open(t, d, step)) if close else None for d in (v['from'], day))
            by_rule = (rule or {}).get((w, t), '') > v['from']      # 마지막으로 괜찮았던 날 뒤의 계산법 변경만. 한 달 전의 변경이 이번 소식을 가리지 않게
            v.update(on=on, days=0, last='', **{'from': day})
            if on and day > cut and not by_rule:      # 두 날 모두 추천을 정한 회의가 본 자료면 새 소식이 아님
                v['n'] += 1
                rose = bool(was and is_ and is_ > was)      # 주가를 모르면 비싸진 것이라고 짐작하지 않고 바로 봄
                line = f"{nm.get(t, t)}: " + ("석스 콜이 '사지 마세요'로 바뀌어 두 거래일째 이어집니다. " if key == 'call' else "펀더멘털 저울이 '사지 마세요'로 바뀌어 두 거래일째 이어집니다. ") \
                    + ('그동안 주가가 올라 비싸진 것일 수 있습니다.' if rose else '그동안 주가는 오르지 않아 회사 쪽에서 달라진 것을 확인합니다.' if was and is_ else '무엇이 달라졌는지 확인합니다.')
                put(q, a, f'app-{key}:{t}', 'week' if rose else 'now', v['n'], say('바꿀 신호', line, str(n.get('k')), t=t), now)


def side(rec, was, now_, had, qty):
    """아직 하지 않은 매매의 방향 → '매수' | '매도' | None. rec 추천 비중, was 앞 추천의 비중(앞 추천이 없으면 None), now_ 지금 비중(현금을 모르면 None), had 추천을 정한 때의 수량, qty 지금 수량.
    주가가 움직여 비중만 달라진 것과 이미 사고파신 것(추천을 정한 뒤 다 파신 것도)은 방향이 없다."""
    if rec and qty <= had and (not qty and not had or (was is None or rec > was) and now_ is not None and now_ < rec - NEAR):
        return '매수'
    if qty and qty >= had and (not rec or (was is None or rec < was) and now_ is not None and now_ > rec + NEAR):
        return '매도' if had else None      # 추천을 정한 뒤에 사신 것은 파는 추천이 없었음
    return None


def tone(rows, board, expect):
    """이미 정한 추천을 얼마나 강하게 말할지(12/25 석스님: "타점은 매수 매도 추천의 얘기 강도를 조절할 때 정도"). rows = [(티커, side의 답)] → {티커: {side, lv, line}}.
    말의 세기만 바꾼다. 종목·비중·사는 날·회의에는 쓰지 않는다. 타점이 없거나 expect(끝난 마지막 거래일)의 것이 아니면 세기를 말하지 않는다."""
    if ((board.get('apps') or {}).get('ta') or {}).get('asof') != expect:
        return {}
    at, out = {n.get('on'): n.get('d') for n in board.get('notes') or [] if isinstance(n, dict) and n.get('app') == 'ta'}, {}
    for t, way in rows:
        if way and at.get(t) in TONE[way]:
            lv, line = TONE[way][at[t]]
            out[t] = {'side': way, 'lv': lv, 'line': line}
    return out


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
    if not isinstance(f, dict) or not f:      # 원천 목록이 비었으면 새 소식이 없는 것이 아니라 어디서도 읽지 않은 것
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
