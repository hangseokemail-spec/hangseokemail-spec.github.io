"""우리 앱이 낸 값을 종목마다 한 장으로 모아 회의에 붙인다(2027-01-01 석스님 "내 앱들과 내부 데이터 적극 활용해").
AI를 부르지 않고 이미 있는 파일만 읽는다. 값마다 app(어느 앱), at(자료의 날), root(뿌리)를 달고, 묵은 것은 빼면서 까닭을 lost에 남긴다.
root가 같은 값은 여러 앱에서 나와도 근거 하나다. 시험에서 떨어진 신호(회사 자기 차트, 엘리엇 파동, 임원 매도, 급락 까닭 등)는 읽지 않는다."""
import datetime as dt
import json
import os
import re
import urllib.request

SITE = 'https://seoks.app'
OLD_D = 4        # 날마다 만드는 자료(이익 전망, 신호, 지표, 종가). 긴 연휴를 견디게
CALL_D = 120     # 실적 레이더: 마지막 콜이 이보다 오래되면 한 분기를 놓친 것
BOOK_D = 75      # TOP100 글: 이보다 오래되면 뺌. 이 안이어도 주가와 목표가는 읽지 않음
HINT_D = 45
FAIL = '읽지 못함: '
STOPPED = {'pb': '석스 콜', 'stance': '대세 협의체', 'regime': '시장국면', 'fund': '펀더멘털 저울', 'chart': '차트', 'ta': '기술 분석(옛)', 'wind': '증시 풍향계', 'criteria': '판단 기준'}
ROOTS = {'회사 발표': '콜, 공시, 투자설명서에서 회사가 한 말과 낸 숫자', '증권사 추정': '야후에 모인 애널리스트 이익 예상. 이익 전망과 갭은 같은 뿌리',
         '주가': '종가에서 셈한 것. 기술적 분석, 매매 신호, 발표 뒤 반응은 같은 뿌리', '증권사 의견': '리포트의 주장. 증권사 추정과 한 뿌리로 센다', '시장 자료': '금리, 신용, 유동성, 심리', '우리 글': '우리가 원문을 읽고 내린 판단'}


def _read(p):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _web(path):
    try:
        with urllib.request.urlopen(urllib.request.Request(SITE + path, headers={'User-Agent': 'seoks-wealth'}), timeout=30) as r:
            body = r.read()
    except OSError as e:
        return {} if getattr(e, 'code', 0) == 404 else None      # None = 읽지 못함(없는 것과 다름)
    try:
        return json.loads(body)
    except ValueError:
        return {}      # 없는 주소에는 첫 화면(글)이 온다


def _days(day, now):
    try:
        return (now.date() - dt.date.fromisoformat(str(day)[:10])).days
    except ValueError:
        return 10 ** 6


def bad(hub, expect, now):
    """지금의 자료가 끊겼나 → 까닭들. expect = 이미 끝났어야 할 마지막 거래일(YYYY-MM-DD).
    화면 자료는 아침 06:20에 만들므로 마지막 장의 것이 정오까지 없을 때부터 끊긴 것으로 본다."""
    out = []
    t = _read(os.path.join(hub, 'tech', 'data', 'index.json')) or {}
    if not t.get('asof'):
        out.append('기술적 분석의 자료를 읽지 못함')
    elif t['asof'] < expect and (now.hour >= 12 or _days(t['asof'], now) > OLD_D):
        out.append(f"기술적 분석의 종가가 {t['asof']}에 멈춤")
    g = _read(os.path.join(hub, 'core', 'data', 'gap.json')) or {}
    if not g.get('asof'):
        out.append('이익 예상과 주가의 엇갈림을 읽지 못함')
    elif _days(g['asof'], now) > OLD_D:
        out.append(f"이익 예상과 주가의 엇갈림이 {g['asof']}에 멈춤")
    return out


def stale(board, now):
    """옛 답만 남은 앱 → {이름: 자료의 날}. 회의에 근거로 쓰지 않게 알린다."""
    apps = (board or {}).get('apps') or {}
    return {v: apps[k].get('asof') for k, v in STOPPED.items() if isinstance(apps.get(k), dict) and _days(apps[k].get('asof'), now) > 3}


def _pool(L, t):
    """실적 레이더의 회사 한 장. 콜 날짜가 가장 새것."""
    d = os.path.join(L, 'radar', 'v3', 'pool', t)
    got = [x for n in (os.listdir(d) if os.path.isdir(d) else []) if n.endswith('.json') and (x := _read(os.path.join(d, n)))]
    return max(got, key=lambda x: str(x.get('call_date')), default=None)


def radar(L, t, now):
    x = _pool(L, t)
    if not x:
        return None, '실적 레이더에 없음'
    if _days(x.get('call_date'), now) > CALL_D:
        return None, f"실적 레이더의 마지막 콜이 {x.get('call_date')}이라 뺌"
    kept, move = x.get('kept') or [], x.get('gmove') or []
    r = {'app': '실적 레이더', 'at': x['call_date'], 'root': '회사 발표', 'fq': x.get('fq'), 'verdict': (x.get('verdict') or {}).get('why'),
         'break_lines': [{k: s.get(k) for k in ('t', 'now', 'st')} for s in x.get('sig') or []],
         'promise': {'지킨 것': sum(bool(k.get('ok')) for k in kept), '모두': len(kept), '어긴 것': [k for k in kept if not k.get('ok')]} if kept else None,
         'guide': [{k: g.get(k) for k in ('item', 'now', 'prev', 'dir')} for g in move[:5]], 'warnings': x.get('warnings') or [], 'new_risk': (x.get('risk_new') or [])[:3], 'watch': (x.get('watch') or [])[:3],
         'who_pays': x.get('line1')}
    a = x.get('reaction') or {}
    return {k: v for k, v in r.items() if v not in (None, [], {})} | ({'after_call': {'root': '주가', '하루%': a.get('d1'), '닷새%': a.get('d5'), '그 뒤 지금까지%': a.get('since'), 'at': a.get('since_date')}} if a.get('since') is not None else {}), None


def estimate(est, gap, t, now):
    x = ((est or {}).get('data') or {}).get(t)
    if not x:
        return None, '이익 전망에 없음'
    if _days(x.get('got'), now) > OLD_D:
        return None, f"이익 전망이 {x.get('got')}에 멈춰 뺌"
    e, v, d = (x.get('eps_trend') or {}).get('+1y') or {}, (x.get('eps_revisions') or {}).get('+1y') or {}, x.get('derived') or {}
    c, w, m, q = (e.get(k) for k in ('current', '7daysAgo', '30daysAgo', '90daysAgo'))
    ch = lambda a: round((c / a - 1) * 100, 1) if c is not None and a and a > 0 and c > 0 else None      # noqa: E731  적자가 끼면 비율은 뜻이 없음
    r = {'app': '이익 전망(실적 레이더)', 'at': x['got'], 'root': '증권사 추정', '내년 주당이익': c, '한 주 변화%': ch(w), '한 달 변화%': ch(m), '석 달 변화%': ch(q), '한 달 전': m, '석 달 전': q,
         '한 달 올린 곳': v.get('upLast30days'), '한 달 내린 곳': v.get('downLast30days'), '내년 이익의 몇 배': d.get('fpe'), '증권사 수': d.get('n')}
    if (ch(m) or 0) * ((v.get('upLast30days') or 0) - (v.get('downLast30days') or 0)) < 0:
        r['조심'] = '평균이 움직인 쪽과 고친 증권사 수가 서로 반대. 명단이 바뀌었거나 한두 곳이 크게 고친 것일 수 있어 이것만으로 판단하지 않음'
    g = next(({'side': k, **{n: y.get(n) for n in ('eps', 'rel')}} for k in ('up', 'down') for y in (gap or {}).get(k) or [] if y.get('t') == t), None)
    if g and _days((gap or {}).get('asof'), now) <= OLD_D:
        r['갭'] = {'뜻': '석 달 동안 이익 예상과 주가가 반대로 감', **g, 'at': gap['asof']}
    return {k: z for k, z in r.items() if z is not None}, None


# 규칙마다 다시 재는 중이라 살 값과 팔 값을 쓰지 않는 회사(1/1 15:29, 「지금 사?」 스레드). 보여도 되는 규칙의 표시가 나오면 이 줄을 지우고 그 표시로 거른다
WAIT = {'AXP', 'GS', 'META', 'MSFT', 'TJX'}


def timing(t, now, web=_web):
    """「지금 사?」: 시험을 통과한 것만. 며칠에서 몇 주짜리라 추천 비중이 아니라 사는 날과 파는 날에만 쓴다."""
    got = web('/api/radar/plan?t=' + t)
    if got is None:
        return None, FAIL + '지금 사?'
    x = got.get('firm')
    if not x:
        return None, '지금 사?에 없는 회사'
    if _days(x.get('date'), now) > OLD_D:
        return None, f"지금 사?의 셈이 {x.get('date')}에 멈춰 뺌"
    # 그 회사 자신의 과거로 확인된 조건만 쓴다(1/1 14:49 석스님). 확인된 것이 없는 회사는 사인이 켜져 있어도 값과 상태를 받지 않는다
    if not x.get('passed') and not x.get('more'):
        return None, '지금 사?에 이 회사의 과거로 확인된 조건이 없음(사지도 팔지도 않음)'
    on = [{k: o.get(k) for k in ('side', 'easy', 'age', 'h', 'n', 'k', 'any')} for o in x.get('outer') or [] if 0 < (o.get('age') or 0) <= min(3, o.get('h') or 3)]      # 시험한 자리는 켜진 첫날. 오래 켜져 있는 것은 이미 지난 신호
    # 통과했어도 최근 성적이 나빠 믿을 정도(목록의 trust와 같은 값)가 0이 된 회사의 살 값과 팔 값은 쓰지 않는다
    dip = {n: {'state': r.get('state'), 'line': r.get('line'), 'out': r.get('out'), '지난 1년 [횟수, 오른 횟수, 평균, 아무 날 평균]': (r.get('y') or [None])[0]} for n, r in (x.get('rules') or {}).items() if t not in WAIT and x.get('passed') and (x.get('grade') or 0) > 0 and r and r.get('ok') and (r.get('state') == 'buy' or r.get('open'))}
    return {'app': '지금 사?', 'at': x['date'], 'root': '주가', '쓰는 곳': '사는 날과 파는 날만. 비중의 근거로 쓰지 않음', '믿을 정도(0 우연과 비슷, 1 약함, 2 보통)': x.get('grade'),
            '켜진 눌림 매수(이 회사의 과거로 확인된 것만)': dip or '없음', '켜진 바깥 신호': on or '없음'}, None


def chart(hub, t, now):
    x = _read(os.path.join(hub, 'tech', 'data', 't', t + '.json'))
    if not x:
        return None, '기술적 분석에 없음'
    if _days(x.get('asof'), now) > OLD_D:
        return None, f"기술적 분석의 종가가 {x.get('asof')}에 멈춰 뺌"
    er = x.get('er') or {}
    return {'app': '기술적 분석', 'at': x['asof'], 'root': '주가', '쓰는 곳': '지금 자리와 다음 발표일. 이동평균과 상대강도는 앞날을 맞히지 못한 시험이 있어 방향의 근거로 쓰지 않음', 'px': x.get('px'), 'ma50': x.get('ma50'), 'ma200': x.get('ma200'),
            '1년 고점보다%': x.get('hip'), '석 달 S&P 500보다%': (x.get('rel') or {}).get('r3'), '다음 발표': er.get('next')}, None


def book(t, now, web=_web):
    x = web('/top100/data/' + t + '.json')
    if x is None:
        return None, FAIL + 'TOP100'
    if not x or not x.get('verdict'):
        return None, 'TOP100에 없음'
    m = x.get('meta') or {}
    at = m.get('fixed') or str(x.get('rv') or '')[:10]
    if _days(at, now) > BOOK_D:
        return None, f'TOP100 글이 {at}에 멈춰 뺌'
    day = lambda s: _cal(s, now)      # noqa: E731
    return {'app': '기업 TOP100', 'at': at, 'root': '우리 글', '조심': f"주가 기준은 {m.get('price_basis')}. 배수와 목표가는 옛 주가라 여기 싣지 않음", 'title': x['verdict'].get('title'), 'body': x['verdict'].get('body'),
            'moat_risk': [{k: q.get(k) for k in ('moat', 'risk', 'risk_how', 'level')} for q in (x.get('mvr') or {}).get('pairs') or []], 'must_be_true': (x.get('val') or {}).get('rdcf_between'),
            'grow_limit': (x.get('growth') or {}).get('limits'), 'dates': [c[:3] for c in x.get('calendar') or [] if isinstance(c, list) and day(c[0])][:5]}, None


def _cal(s, now):
    """'1/5' 같은 날이 오늘부터 석 달 안인가. 해가 없으면 가까운 쪽으로 읽는다."""
    try:
        m, d = (int(v) for v in str(s).split('/')[:2])
        for y in (now.year, now.year + 1):
            if 0 <= (dt.date(y, m, d) - now.date()).days <= 92:
                return True
    except ValueError:
        pass
    return False


def hints(L, t, now):
    out = []
    try:
        with open(os.path.join(L, 'future', 'hint', 'hints.jsonl'), encoding='utf-8') as f:
            for line in f:
                x = json.loads(line)
                at = x.get('seen') or x.get('at') or x.get('day') or x.get('date') or ''
                if x.get('t') == t and x.get('strong', 0) >= 2 and _days(at, now) <= HINT_D:
                    out.append({'at': str(at)[:10], **{k: x.get(k) for k in ('kind', 'what', 'num', 'origin', 'wrong_if')}})
    except (OSError, ValueError):
        pass
    return out[-4:]


# 종목의 우리말 이름과 산업 ETF의 변화 이름표는 장부 wealth/acct/alias.json {name, move}에 둔다(공개 저장소에 담은 종목이 드러나지 않게).


def claims(L, t, now):
    """날마다 읽기(future/claims): 모은 글에서 원문과 대조된 주장. 요약글이 섞여 있어 이것만으로 비중을 바꾸지 않는다."""
    d, out = os.path.join(L, 'future', 'claims', 'day'), []
    alias = _read(os.path.join(L, 'wealth', 'acct', 'alias.json')) or {}
    ko = (alias.get('name') or {}).get(t) or (_pool(L, t) or {}).get('ko')
    flat = lambda x: str(x).replace(' ', '').lower()      # noqa: E731
    for n in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        if n.endswith('.jsonl') and _days(n[:10], now) <= 7:
            with open(os.path.join(d, n), encoding='utf-8') as f:
                for line in f:
                    x = json.loads(line)
                    if any(ko and flat(ko) in flat(v) or flat(v) == t.lower() for v in x.get('firms') or []) or x.get('move') in ((alias.get('move') or {}).get(t) or ()):
                        out.append({k: x.get(k) for k in ('at', 'src', 'claim', 'num', 'side', 'fact')})
    return out[-6:]


def reports(L, t, now, etf=None):
    """석스뱅크의 읽은 리포트 카드(reports/cards). 그 회사를 깊이 다룬(다룬 회사가 적은) 새 카드 넷. 남의 의견이라 사실과 숫자만 쓴다."""
    want = {t} | set((etf or {}).get('big') or [])
    got = [x for x in ((_read(os.path.join(L, 'reports', 'cards', 'index.json')) or {}).get('cards') or {}).values() if x.get('ok') and _days(x.get('date'), now) <= 30 and want & set(x.get('tickers') or [])]
    got.sort(key=lambda x: str(x['date']), reverse=True)
    got.sort(key=lambda x: -len(want & set(x['tickers'])) / len(x['tickers']))
    return [{k: x.get(k) for k in ('date', 'broker', 'title', 'thesis')} for x in got[:4]]


def market(L, now):
    """Daily의 지표와 유동성·심리, 그리고 그날 우리가 쓴 글의 결론."""
    d, out, lost = _read(os.path.join(L, 'daily', 'latest.json')), {}, []
    if not d or _days(d.get('date'), now) > OLD_D:
        return out, ['Daily를 읽지 못했거나 묵음']
    i, f = d.get('ind') or {}, _read(os.path.join(L, 'daily', 'flow.json')) or d.get('flow') or {}
    out['지표'] = {'app': 'Daily 경제 지표', 'at': d['date'], 'root': '시장 자료', 'h': i.get('h'), 'sum': i.get('sum'), 'now': [{k: c.get(k) for k in ('n', 'v', 'u', 'chg', 'date')} for c in i.get('cards') or []]}
    if _days((f.get('asof') or {}).get('mood'), now) <= OLD_D + 3:
        m = f.get('map') or {}
        out['유동성과 심리'] = {'app': 'Daily 유동성과 심리', 'at': f['asof'], 'root': '시장 자료', 'h': f.get('h'), 'p': f.get('p'), '비슷한 때 13주 뒤 S&P 500': {'지금 칸': str(f.get('key')).split('|')[0], 'cells': m.get('cells')}}
    else:
        lost.append('유동성과 심리가 묵어 뺌')
    out['우리 글'] = [{'app': 'Daily 기사', 'at': d['date'], 'root': '우리 글', 'h': a.get('h'), 'dek': a.get('dek'), 'ans': a.get('ans'), 'num': a.get('num')} for a in d.get('articles') or []]
    return out, lost


def ours(hub, L, ticks, now, web=_web):
    """→ ({'roots', 'market', 'stocks': {종목: {...}}}, 빠진 것들)"""
    est, gap = _read(os.path.join(hub, 'core', 'data', 'yf_est.json')), _read(os.path.join(hub, 'core', 'data', 'gap.json'))
    etf = _read(os.path.join(L, 'wealth', 'acct', 'etf_in.json')) or {}
    m, lost = market(L, now)
    out = {}
    for t in sorted(ticks):
        r, no = {}, []
        if t in etf:      # ETF는 스스로 이익이 없으니 안에 든 큰 회사들의 값을 본다
            r['안에 든 회사'] = {c: {k: v for k, v in (('radar', (lambda y: y and {k: y.get(k) for k in ('at', 'verdict', 'warnings') if y.get(k)})(radar(L, c, now)[0])), ('est', (lambda y: y and {k: y.get(k) for k in ('at', '한 달 변화%', '석 달 변화%', '내년 이익의 몇 배') if k in y})(estimate(est, gap, c, now)[0]))) if v} for c in etf[t]['big']}
            r['안에 든 회사 주의'] = etf[t].get('note')
        for k, (v, why) in {'radar': (None, None) if t in etf else radar(L, t, now), 'est': (None, None) if t in etf else estimate(est, gap, t, now), 'top100': (None, None) if t in etf else book(t, now, web), 'timing': (None, None) if t in etf else timing(t, now, web), 'chart': chart(hub, t, now)}.items():
            if v:
                r[k] = v
            elif why:
                no.append(why)
        h = [] if t in etf else hints(L, t, now)
        if h:
            r['hints'] = {'app': '10배 힌트', 'root': '남의 글에서 뽑아 원문과 대조한 사실', 'rows': h}
        q = reports(L, t, now, etf.get(t))
        if q:
            r['reports'] = {'app': '석스뱅크 리포트 카드', 'root': '증권사 의견', 'rows': q}
        c = claims(L, t, now)
        if c:
            r['claims'] = {'app': '날마다 읽기', 'root': '남의 글에서 뽑아 원문과 대조한 주장', 'rows': c}
        fd = os.path.join(L, 'filings', t)
        if os.path.isdir(fd) and (n := [n for n in sorted(os.listdir(fd)) if _days(n[:10], now) <= 45][-6:]):
            r['filings'] = n
        lost += [f'{t}: {n}' for n in no if n.startswith(FAIL)]
        if no:
            r['없는 것'] = no
        out[t] = r
        if not any(k in r for k in ('radar', 'est', 'top100', '안에 든 회사')):
            lost.append(f'{t}: 우리 앱에 회사 자료 없음')
    return {'roots': ROOTS, 'market': m, 'stocks': out}, lost


MOVED = ('늘리는 쪽', '줄이는 쪽', '그대로 두는 쪽', '바꾸지 못함')
TRADED = ('추천이 낫다', '실제가 낫다', '가릴 수 없다')


CARD = {'radar': '실적 레이더', 'est': '이익 전망(실적 레이더)', 'top100': '기업 TOP100', 'timing': '지금 사?'}      # 그 회사 하나를 본 카드. 1/1 14:49 석스님 "매수 매도는 각 기업별 카드 만들어서 진행하는거야"
HAS = ('radar', 'est', 'top100', '안에 든 회사', 'timing', 'chart', 'hints', 'reports', 'claims')
NUM = re.compile(r'(?<![\w.])([+\-−]?)(\d[\d,]*(?:\.\d+)?)\s*(%|퍼센트)?')
DOWN = re.compile('내리|내림|내려|줄|낮|감소|떨어|아래|밑|적자|하향|깎|느려|빠|손실|마이너스')


def nums(s):
    """글 안의 숫자 → [(부호, 크기, 소수 자리, 퍼센트인가)]. 날짜와 연도는 뺀다."""
    s = re.sub(r'\d{4}-\d{2}(?:-\d{2})?|\b20\d\d\b', ' ', s)
    return [(-1 if g and g in '-−' else 1 if g else 0, float(n.replace(',', '')), len(n.split('.')[1]) if '.' in n else 0, bool(u)) for g, n, u in NUM.findall(s)]


def flat(o, k=''):
    """자료 한 건을 글로. 이름이 %로 끝나는 칸의 숫자에는 %를 붙인다."""
    if isinstance(o, dict):
        o = {**o, **{k: f'{o[k]}{o["u"]}' for k in ('v', 'chg') if o.get(k) is not None}} if o.get('u') and 'v' in o else o      # Daily 지표는 값과 단위를 따로 둔다
        return ' | '.join(flat(v, n) for n, v in o.items())
    if isinstance(o, list):
        return ' | '.join(flat(v, k) for v in o)
    return f"{k} {o}{'%' if k.endswith('%') and isinstance(o, (int, float)) else ''}"


INSIDE = {'radar': '실적 레이더', 'est': '이익 전망(실적 레이더)'}      # ETF 안에 든 회사의 값은 앱 이름 없이 이 칸에 있다


def part(o, app):
    """자료 안에서 그 앱의 값 [한 건씩]. 리포트처럼 여러 건이면 한 건마다 나눈다."""
    if isinstance(o, list):
        return [y for x in o for y in part(x, app)]
    if not isinstance(o, dict):
        return []
    if o.get('app') == app:
        return o['rows'] if isinstance(o.get('rows'), list) else [o]
    return [y for k, v in o.items() for y in ((list(v.values()) if isinstance(v, dict) else [v]) if k == app else [v] if INSIDE.get(k) == app and isinstance(v, dict) and 'app' not in v else part(v, app))]


def mismatch(r, src):
    """답 한 줄이 자료 한 건과 맞나 → 까닭들. 반올림은 봐주고, 기간을 말하는 수(3개월)는 보지 않는다."""
    val, have, out = str(r['value']), nums(src), []
    day, soft = re.findall(r'\d{4}-\d{2}-\d{2}', str(r['at'])), bool(DOWN.search(val))
    if not day or not all(x in src for x in day):
        out.append(f"의 at({str(r['at'])[:30]})이 그 자료에 있는 날(YYYY-MM-DD)이 아님")

    def same(g, n, d, u):
        for s, h, _, v in have:
            k = 1 if u == v or not u else 100 if h < 1.5 and not v else 0      # 답이 퍼센트면 자료도 퍼센트이거나 0.2처럼 비율로 적힌 것
            if k and abs(h * k - n) <= 0.5 * 10 ** -d + 1e-9 and ((g < 0) == (s < 0) or not g and soft):      # 빼기를 글로 풀어 쓴 것(3% 줄었다)은 받음
                return True
        return False
    for g, n, d, u in nums(re.sub(r'\d+\s*(?:개월|달|주|일|년|분기|월|거래일)', ' ', val)):
        if not same(g, n, d, u):
            out.append(f"의 value에 그 자료에 없는 숫자(부호와 단위까지) {'-' if g < 0 else ''}{n:g}{'%' if u else ''}이 있음")
    bare = lambda x: re.sub(r'\W', '', x)      # noqa: E731
    if not nums(val) and not any(bare(val)[i:i + 5] in bare(src) for i in range(max(1, len(bare(val)) - 4))):
        out.append('의 value가 자료의 숫자나 글을 그대로 옮긴 것이 아님')
    return out


def made_up(r, card):
    """답에 적은 값과 날이 그 종목(또는 시장)의 그 앱 자료 한 건에 정말 함께 있나 → 까닭들."""
    got = part([card['stocks'].get(r.get('ticker')), card.get('market')], r['app']) if r.get('app') else []
    return min((mismatch(r, flat(x)) for x in got), key=len) if got else [f"의 app({str(r.get('app'))[:30]})이 이 종목의 자료에 없음"]


def answer_errors(x, card, traded):
    """답 한 계좌가 우리 값을 썼고 실제 매매에 답했나. card = ours의 stocks와 market, traded = 추천과 다르게 담긴 종목들."""
    a, bad = x.get('account'), []
    rows = [r for r in x.get('ours') or [] if isinstance(r, dict)]
    for r in rows:
        if r.get('moved') not in MOVED or not str(r.get('value') or '').strip() or not str(r.get('at') or '').strip():
            bad.append(f"{a}: 우리 값 줄이 덜 채워짐({r.get('ticker')})")
        elif r.get('app') == CARD['timing'] and r.get('ticker') in WAIT:      # 먼저 굳힌 회의 자료에는 값이 남아 있다
            bad.append(f"{a}: {r['ticker']}의 지금 사? 값은 다시 재는 중이라 근거로 쓰지 않음")
        else:
            bad += [f"{a}: {r.get('ticker')} {e}" for e in made_up(r, card)]
    want = {t for t in {y.get('ticker') for y in x.get('target') or []} | set(traded) if any(k in card['stocks'].get(t, {}) for k in HAS)}
    if want - {r.get('ticker') for r in rows}:
        bad.append(f"{a}: 우리 앱 값으로 답하지 않은 종목 {', '.join(sorted(want - {r.get('ticker') for r in rows}))}")
    # 사고팔 까닭은 그 회사의 카드에서 나와야 한다. 시장 지표, 리포트, 추린 명단만으로는 받지 않는다
    bare = sorted(t for t in want if any(k in card['stocks'].get(t, {}) for k in CARD) and not any(r.get('ticker') == t and r.get('app') in CARD.values() for r in rows))
    if bare:
        bad.append(f"{a}: 그 회사의 카드({', '.join(CARD.values())})에서 나온 값 없이 답한 종목 {', '.join(bare)}")
    done = {r.get('ticker'): r for r in x.get('trades') or [] if isinstance(r, dict)}
    miss = [t for t in traded if done.get(t, {}).get('better') not in TRADED or not str(done.get(t, {}).get('why') or '').strip()]
    if miss:
        bad.append(f"{a}: 추천과 다르게 담으신 것에 답하지 않음 {', '.join(sorted(miss))}")
    return bad


def traded(now):
    """추천과 다르게 담긴 종목: 한쪽이 0이거나 차이가 5%포인트를 넘는 것."""
    return sorted(r['t'] for r in (now or {}).get('rows') or [] if r.get('t') != '현금' and (bool(r.get('rec')) != bool(r.get('now') or r.get('part')) or _far(r)))


def _far(r):
    """추천과 5%포인트 넘게 다른가. 현금을 몰라 전체 비중이 없으면 주식끼리의 비중으로 본다."""
    v = r.get('now') if r.get('now') is not None else r.get('part')
    return v is not None and abs(v - (r.get('rec') or 0)) > 5


def lacking(L, m, rows):
    d = _read(os.path.join(L, 'wealth', 'acct', 'meet', m['key'], 'dossier.json')) or {}
    if not d.get('ours') or not d.get('accounts'):
        return ['회의 자료를 읽지 못해 근거를 확인할 수 없음']
    by = {}
    for a, x in d['accounts'].items():
        by[a] = {r['t'] if 't' in r else r.get('ticker') for r in (x.get('rec') or {}).get('rows') or []}
    # 그대로 두는 계좌는 목표를 적지 않고, 추천에서 빼는 종목은 새 목표에 없으므로 지금 추천의 종목도 함께 본다
    return [e for x in rows if x.get('account') in d['accounts'] for e in answer_errors({**x, 'target': (x.get('target') or []) + [{'ticker': t} for t in by[x['account']]]}, d['ours'], traded(d['accounts'][x['account']]['now']))]
