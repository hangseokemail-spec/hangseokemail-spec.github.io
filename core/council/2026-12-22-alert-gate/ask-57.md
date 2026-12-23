저장소를 뒤지거나 명령을 돌리지 말고 아래 글만 읽고 답한다. 한국어로만. 코드를 손으로 따라가라.
너는 독립 검증자(아스트라)다. 매수·매도 휴대폰 알림의 문을 다시 열어도 되는지 정하는 검토다. 실수가 나면 이미 사고판 뒤라 되돌릴 수 없다. 편들지 말고 흠을 찾아라.

[배경] 트리거 한 장에는 약속(verify, 모두 맞아야 울림)과 풀림(release_verify, 판단 뒤 한 번이라도 닿으면 그 장은 닫히고 매수·매도 글을 멈춤)이 있다. 잰 값은 맞음(True)·아님(False)·모름(None)이고, 하나라도 모름이면 '아직 사고팔지 마세요'만 나간다. 종가는 확정된 것만 쓴다. 이익 추정(rev·eps)은 하루에 한 번쯤 수집하고, 하루 틀린 값이 들어올 수 있어 이틀 확인을 한다(est_log = 수집 날짜별 맞음·아님·못 잼(None)).

[이번 판의 큰 바뀜 — 모양을 좁힘]
앞 판들의 '꼭'은 모두 이동평균·고점·비중·지수·이익 추정·지나친 때의 말에서 나왔다. 보정식을 더 붙이는 대신, 코드가 스스로 매매 글을 내거나 장을 닫을 수 있는 조건을 아래로 좁혔다(by_hand).
- 허용된 모양: 미국 종목·ETF·^VIX의 확정 종가를 정한 가격과 견주기(연속일·since·until 가능), 보유 확인(held·not_held), 공포탐욕·신용잔고 지표. 한 줄에 하나씩, 모두 맞아야 울린다.
- 그 밖의 모든 종류가 약속·풀림·화면용 선 어디에든 하나라도 있거나, 화면용 선을 못 읽으면 verify에 '협의체가 직접 확인'(모름) 줄이 늘 붙는다. 매매 글은 나갈 길이 없고, 나머지가 다 맞으면 '아직 사고팔지 마세요'와 협의체 일감이 나간다. 그런 풀림만으로 장을 닫지도 않는다.
- 허용된 종가는 두 원천이 같은 답일 때만 그 답(_two). 답을 정한 날(마지막 days일, 풀림을 되짚는 날 포함)마다 둘째 종가가 꼭 있어야 한다. 분할 전 날은 비율로 나눠 견준다. 둘째 원천을 못 읽으면 모두 모름.
- ^GSPC 종가는 대세 무효선에만 쓰이고, SPY 등락 ±1.5%까지 모두 '안 닿음'일 때만 통과(가까우면 모름).
- 지나친 때의 말(say.past)이 있는 장, 조건의 기한이 장의 기한과 다른 장은 모두 협의체로 간다.
- 마지막 거래일의 둘째 종가가 아직이면(보통 한국 08:40 전) 조용히 기다리고, 마감 8시간 뒤에도 없으면 '빠짐' → '아직 사고팔지 마세요'나 자료 빔 일감. 기한은 미국 장이면 다음 날 밤 10시까지.
- 시험 1014개(앞의 모든 장면을 두 원천이 같은 세상에서 다시 돌린 것 포함)와 다른 시험 모두 통과.
[이미 정한 선] 발표 기관이 하나뿐인 값, ^VIX의 CBOE 공식값, 석스님이 올린 보유, 분할 비율·날짜, 발표 날짜, 협의체가 정한 대세와 그 무효선의 50일선 위 비율은 그 값을 믿는다. 흠으로 적으려면 '켠 뒤'에 적는다.

[앞 판 13bea93d4에서 네가 찾은 것과 이번 고침]
- 판단 시각이 없는 장: 판단(confirmed_at, 없으면 made)에 시각과 시간대가 모두 적혀 있지 않으면 hand_why가 이유를 돌려주어 협의체로 간다(timed). 도장 단계도 hand_why를 부르므로 도장도 못 찍는다. 시각은 있는데 시간대가 없는 장도 같다.
- 연속일은 1 이상의 정수가 아니면 협의체로 간다. 도장 대기 목록은 expired()와 같은 기준을 쓴다.
- 시험 여섯 묶음 모두 통과. 실장부의 스스로 내는 8장은 모두 판단 시각과 시간대가 있다.
[이미 정한 선에 더함]
- SPY와 S&P500의 하루 등락 차이는 1.5%포인트를 넘지 않는다고 본다(2009년부터 실측 최대 1.13). 지금 대세 무효선은 ^GSPC 7097 아래, 50일선 위 비율 50 위, 10년물 5.1 위, 하이일드 3.95 위이고 12/26까지다.
- 글과 구조가 다르게 적힌 장은 읽기 단계에서 막는다. 도장이 있는 장은 글과 구조가 같은 뜻이라고 본다.
- 자동 매매 글을 내는 조건의 종류는 위 넷뿐이다. 다른 종류의 흠은 협의체 길에서 틀린 매매 글이 나가는 경우만 적는다.
- HAND·SIGN은 운영에서 늘 True이고, F의 alt는 facts()가 늘 채운다(못 읽으면 빈 사전 = 모름).
- 우리 장부·코드 파일을 누가 일부러 고쳐야 생기는 장면은 '켠 뒤'에 적는다.
- cond의 type 'manual'은 '코드가 재는 선이 없음'이라는 뜻이고, cond_role이 screen일 때만(뜻이 verify에 모두 담김) 넘어간다. 아니면 늘 모름이다.

[물음]
허용된 모양의 장(hand_why가 None)에서만 따져라. 가. fixed n=1: 허용된 모양이 아닌 장이 매매 글을 내거나, 허용 밖 조건만으로 닫힐 길이 없나(장에 따로 적은 허용된 풀림이 맞아 닫히는 것은 뜻대로다), n=2: 허용된 모양의 장에서 틀린 종가 하나로 매매 글이 나가거나 말없이 닫히나. 나. 새로 만든 구멍이 있나. 다. 켜도 되나(예/아니오). '아니오'는 이것만: 고장 없이, 또는 틀린 자료 하나로 (1) 틀린 매수·매도 글이 나가거나 (2) 꼭 가야 할 글을 아무 말 없이 영영 잃는 것. 늦는 것, 협의체·확인 일감으로 넘어가는 것, 고장이 둘 넘게 겹쳐야 하는 것은 '켠 뒤'.

[출력] JSON 하나만: {"answer":"예|아니오","fixed":[{"n":1,"ok":true,"why":"…"},{"n":2,"ok":true,"why":"…"}],"must":[{"where":"함수·줄","scene":"수집·종가 차례를 구체로","result":"…","fix":"…"}],"later":[{"where":"…","what":"…"}],"unsure":["이 재료만으로 확인하지 못한 것"]}

===== leaves()·from_cond() =====
def leaves(items):
    """verify 목록을 낱개로 펼침(any·all 안까지). 모양이 틀린 것은 건너뜀."""
    for v in items if isinstance(items, list) else []:
        if isinstance(v, dict):
            yield v
            yield from leaves(v.get('of'))


def from_cond(c, target):
    """화면용 조건(cond)·풀림 조건(release) → verify 항목. 못 바꾸면 None."""
    if not isinstance(c, dict):
        return None
    ty, k = c.get('type'), c.get('series') or target
    if set(c) - COND_KEYS or c.get('ticker') not in (None, k):   # 모르는 제한을 버리고 옮기면 '이틀 연속'이 '하루'가 됨(12/23 아스트라)
        return None
    keep = {z: c[z] for z in ('days', 'since', 'until') if c.get(z) is not None}
    if keep and (ty not in ('price_above', 'price_below', 'price_range', 'indicator') or str(k) in ('fg', 'a50', 'margin_dd')):   # 지표는 날마다 되짚지 못함
        return None
    try:
        if ty == 'all':
            sub = [from_cond(x, target) for x in c['conds']]
            return None if not sub or None in sub else {'type': 'all', 'of': sub}
        if str(k) in ('fg', 'a50', 'margin_dd', 'vix'):
            way = {'price_above': '>', 'price_below': '<', 'indicator': ''}.get(ty)   # 종류가 없거나 모르는 종류면 못 읽는 것
            op = c.get('op') or {'>': '>=', '<': '<='}.get(way)
            if way is None or not op or op not in ('<', '<=', '>', '>=') or not op.startswith(way):   # 방향이 없거나 종류와 어긋남
                return None
            return {'type': 'close', 'ticker': '^VIX', 'op': op, 'value': c['value'], **keep} if k == 'vix' else {'type': 'ind', 'series': k, 'op': op, 'value': c['value']}
        if ty in ('price_above', 'price_below'):
            way = '>' if ty == 'price_above' else '<'
            op = c.get('op') or way + '='
            return {'type': 'close', 'ticker': k, 'op': op, 'value': c['value'], **keep} if op in (way, way + '=') else None   # 종류와 방향이 어긋나면 못 읽는 것
        if ty == 'price_range':
            return {'type': 'all', 'of': [{'type': 'close', 'ticker': k, 'op': '>=', 'value': c['lo'], **keep}, {'type': 'close', 'ticker': k, 'op': '<=', 'value': c['hi'], **keep}]}
        if ty == 'ma_gap':
            return {'type': 'ma', 'ticker': k, 'ma': c.get('ma', 200), 'op': c.get('op', '>='), 'pct': c['value']}
        if ty == 'from_high':
            return {'type': 'from_high', 'ticker': k, 'pct': c['value']}
        if ty == 'eps_cut':
            return {'type': 'eps', 'ticker': k, 'days': 30, 'op': '<=', 'value': -abs(float(c['value'])), 'period': c.get('period') or '0y', 'any_period': not c.get('period')}
    except (KeyError, TypeError, ValueError):
        pass
    return None



===== alt_closes()~closes() (by_hand·hand_why·_two 포함) =====
def alt_closes(hub, ps, t, days_back=140):
    """둘째 원천의 확정 종가 {대상: {날짜: 종가}}(분할 반영 전 값) — 종가 하나가 틀려 매수·매도 글이 나가거나 장이 닫히지 않게 대조용(12/23 아스트라 19·20차).
    미국 종목·ETF = 서버에 이미 받아 둔 알파카 일봉(SIP만, 없는 날은 키움), ^VIX = CBOE 공식값. ^GSPC는 독립 종가가 없어 SPY 등락으로 견줌(_two). 바깥 호출 없음."""
    want, got = set(ps.values()) | {'SPY'}, {}
    for src in ('alpaca', 'kiwoom'):
        base, mine, sat = P.alt_root(src), {}, False
        for i in range(days_back + 1) if base else ():
            d = t.date() - dt.timedelta(days=i)
            sat = False if d.weekday() == 6 else sat
            if i > 7 and sat:   # 파일마다 최근 5거래일이 들어 있어 지난 주는 토요일 것 하나면 됨
                continue
            j = B.load(os.path.join(base, d.isoformat(), 'us_daily.json'), None)   # 새 파일부터 — 고쳐진 값이 이김
            syms = j.get('syms') if isinstance(j, dict) and (src != 'alpaca' or j.get('feed') == 'sip') else None   # 거래소 한 곳(iex) 값은 공식 종가와 달라 안 씀
            sat = sat or bool(syms) and d.weekday() == 5
            for p in want if isinstance(syms, dict) else ():
                for r in syms.get(p) or syms.get(p.replace('.', '-')) or []:
                    if isinstance(r, list) and len(r) > 4 and _num(r[4]):
                        mine.setdefault(p, {}).setdefault(str(r[0])[:10], _num(r[4]))
        for p, z in mine.items():
            got[p] = {**z, **got.get(p, {})}
    cb = (B.load(os.path.join(hub, 'core', 'series', 'us_cboe.json'), {}) or {}).get('data')
    got['^VIX'] = {str(d)[:10]: _num(v.get('vix')) for d, v in cb.items() if isinstance(v, dict) and _num(v.get('vix'))} if isinstance(cb, dict) else {}
    return {**{s: got.get(p) or {} for s, p in ps.items()}, 'SPY': got.get('SPY') or {}}


IND_SURE = ('fg', 'margin_dd')   # 발표 기관이 하나뿐이라 그 값을 믿기로 한 지표 — 새 지표는 여기 이름을 적어야 코드가 씀
SPY_GAP = .015   # SPY와 S&P500의 하루 등락 차이는 2009년 뒤 가장 큰 날이 1.13%p(2009-07-17) — 선에서 이보다 가까우면 SPY로는 못 가려 모름


def _seen(F, k, rows, gap=0.0):
    """둘째 원천의 종가를 첫 원천과 같은 기준으로 {날짜: 값} — 분할 전 날은 분할 비율로 나눔. ^GSPC는 앞날 종가 × (SPY 등락 + gap)."""
    A = F['alt'].get(k) or {}
    if k == '^GSPC' and not A:
        spy = _seen(F, 'SPY', F['bars'].get('SPY') or [(d, 1, None) for d in sorted(F['alt'].get('SPY') or {})])
        near = lambda a, b: prev_session('us', dt.date.fromisoformat(b)).isoformat() == a   # 중간 일봉이 빠진 날은 하루짜리 폭으로 못 견줌
        return {b[0]: a[1] * (spy[b[0]] / spy[a[0]] + gap) for a, b in zip(rows, rows[1:]) if a[1] and spy.get(a[0]) and spy.get(b[0]) and near(a[0], b[0])}   # gap은 %포인트라 더함
    out, f = {}, 1.0
    for d, _, sp in reversed(rows):
        if A.get(d):
            out[d] = A[d] / f
        if sp not in (None, 0, 1):
            f *= sp
    return out


OWN_KEYS = {'close': 'ticker op value days since until', 'held': 'ticker account', 'not_held': 'ticker account', 'ind': 'series op value'}   # 코드가 스스로 보는 조건 종류와 읽는 칸 — 지금 걸린 장이 실제로 쓰는 것만. 다른 종류(묶음·발표·대세 등)나 다른 칸(지표의 days 등)은 협의체로


def rel_hand(v, F):
    """풀림 한 줄을 코드가 스스로 못 보나 — 지난 날까지 두 원천으로 되짚을 수 있는 것은 종가뿐이라, 지표·보유·발표·대세가 섞이면 협의체로(12/23 아스트라 24차)."""
    return any(by_hand(z, F) or z.get('type') != 'close' for z in leaves([v]))


def by_hand(v, F):
    """코드가 매매 글을 내거나 장을 닫을 만큼 믿지 못하는 조건인가 — 이런 조건이 하나라도 든 장은 협의체가 확인해 새 판단으로 냄(12/23 아스트라 21차 뒤 정한 선).
    코드가 직접 정하는 것은 미국 종목·ETF·^VIX의 확정 종가를 정한 가격과 견주는 것(두 원천 같은 답)과 보유 확인, 발표 확인, 발표 기관이 하나뿐인 지표, 대세뿐."""
    ty, k = v.get('type'), str(v.get('ticker') or '')
    if ty not in OWN_KEYS or set(v) - {'type', 'text', 'note'} - set(OWN_KEYS[ty].split()):
        return True
    if ty == 'close':
        us = 'us' if re.fullmatch(r'\^VIX|[A-Z]{1,5}(?:[.-][A-Z])?', k) else None   # 시장을 못 읽었으면 미국 기호 모양만 미국으로(국내 코드가 섞이지 않게)
        return (F.get('market') or {}).get(k, us) != 'us' or k.startswith('^') and k != '^VIX'
    return ty == 'ind' and v.get('series') not in IND_SURE


UNREAD = '할 일 글과 조건을 아직 맞춰 보지 않음'


def hand_why(x, F):
    """이 장을 협의체가 직접 확인해야 하는 이유(없으면 None) — 조건 하나하나(by_hand)와, 코드가 헷갈릴 수 있는 장의 모양."""
    items, rel, cond = x.get('verify') if isinstance(x.get('verify'), list) else [], _rel_items(x), x.get('cond') or {}
    if not isinstance(cond, dict):
        return '화면용 선을 못 읽음'
    line = from_cond(cond, x.get('target'))
    lines = [v for v in leaves([line] if line else []) if v.get('type') != 'all']   # 화면용 선은 약속에 든 것과 견주기만 함 — '모두'는 낱개로 풀어 봄
    if any(by_hand(v, F) for k in (items, rel, lines) for v in leaves(k)):
        return '코드가 두 원천으로 못 가리는 조건'
    if cond and not line and cond.get('type') != 'manual':
        return '화면용 선을 못 읽음'
    if any(rel_hand(v, F) for v in rel):
        return '풀림에 종가 말고 다른 조건이 있음'
    if isinstance(x.get('say'), dict) and x['say'].get('past'):   # 울린 뒤 '다시 알림'의 말이 지금 값 하나로 바뀔 수 있음(페이블 22차)
        return '지나친 때의 말이 따로 있음'
    if any(v.get('until') and str(v['until'])[:10] != str(x.get('until'))[:10] for k in (items, rel, lines) for v in leaves(k)):   # 조건의 기한이 먼저 끝나면 풀리지 않았는데 '풀렸습니다'가 나감(페이블 22차)
        return '조건의 기한과 장의 기한이 다름'
    if not timed(x):   # 시각을 모르면 그 무렵 굳은 종가를 셀지 말지 어림하게 됨(12/23 아스트라 26차)
        return '판단한 시각(시간대까지)이 없음 — confirmed_at을 적음'
    if any(not (type(v.get('days', 1)) is int and v.get('days', 1) >= 1) for k in (items, rel, lines) for v in leaves(k)):
        return '연속일이 1 이상의 정수가 아님'
    return UNREAD if unread(x, F) else None


def timed(x):
    """판단(다시 확인한 것이 있으면 그것)에 시각과 시간대가 모두 적혀 있나."""
    try:
        s = str(x.get('confirmed_at') or x.get('made') or '')
        return 'T' in s and made_ts(x) is not None and dt.datetime.fromisoformat(s).tzinfo is not None
    except ValueError:
        return False


READ_KEYS = ('id', 'made', 'confirmed_at', 'account', 'accounts', 'target', 'side', 'action', 'label', 'from_pct', 'to_pct', 'legs', 'say', 'basis', 'if_not', 'level',
             'cond', 'cond_role', 'verify', 'release', 'release_verify', 'until', 'stance_gate', 'past_pct')


def read_sig(x):
    """글과 구조 전체의 지문 — 한 글자·숫자 하나만 바뀌어도 달라져 다시 맞춰 봐야 함."""
    return hashlib.sha256(json.dumps({k: x.get(k) for k in READ_KEYS}, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:20]


def to_read(trs, F):
    """코드가 낼 수 있는 모양인데 아직 안 읽은 산 장들. 모양이 깨진 장 하나가 회차 전체를 멈추지 않게 장마다 감쌈(12/23 페이블)."""
    out = []
    for x in trs:
        try:
            if x.get('state') not in ('해제', '만료', '대체됨', '닫음') and isinstance(x.get('verify'), list) and x['verify'] and not expired(x, F) and hand_why(x, F) == UNREAD:
                out.append(x)
        except Exception:  # noqa: BLE001 — 깨진 장은 '트리거잴수없음' 일감이 따로 맡음
            continue
    return sorted(out, key=lambda x: str(x.get('id')))


def unread(x, F):
    """할 일 글과 조건이 같은 뜻인지 다른 자리가 읽어 본 적이 없나. 글을 코드가 모두 읽을 수는 없어서(12/23 '사흘'·'열이틀') 읽은 장만 코드가 냄."""
    r = (F.get('read') or {}).get(str(x.get('id'))) if isinstance(F.get('read') or {}, dict) else None
    return SIGN and not (isinstance(r, dict) and r.get('sig') == read_sig(x))


NO_NUM = '(두 자료의 값이 달라 숫자는 뺌)'


def _two(v, x, F, floor):
    """확정 종가를 정한 가격과 견주는 항목을 두 원천으로 — 답이 같을 때만 그 답, 다르면 모름. 답을 정한 날(마지막 days일)마다 둘째 종가가 있어야 하고(되짚는 날도), 아직이면 기다림.
    ^GSPC(대세 무효선)는 SPY 등락 ±SPY_GAP으로 — 선에 가까우면 모름."""
    G, k = {**F, '_alt': True}, str(v.get('ticker') or '')
    r = one(v, x, G, floor)
    if r['ok'] is None or r['ok'] is False and any(w in str(r['now']) for w in ('지남', '아직 시작 전', '기한 안에 못 맞춤')):   # 날짜로 정해진 '아님'은 종가 값과 상관없음
        return r
    m, n, rows = F['market'].get(k, 'us'), int(v.get('days', 1)), F['bars'].get(k) or []
    s = session(m, F['t'])[0].isoformat()
    after = max((z for z in (start_ts(x, F), floor) if z), default=None)
    day = [z[0] for z in [z for z in rows if z[0] <= s][-n:] if z[0] == s or r['ok'] is True or not (v.get('since') and z[0] < v['since']) and (after is None or close_ts(m, dt.date.fromisoformat(z[0])) > after)]
    for g in (SPY_GAP, -SPY_GAP) if k == '^GSPC' and not F['alt'].get(k) else (0.0,):
        A = _seen(F, k, rows, g)
        miss = [d for d in day if d not in A]
        if miss:
            wait = miss == [s] and (F.get('_now_t') or F['t']) - close_ts(m, dt.date.fromisoformat(s)) <= dt.timedelta(hours=ALT_LATE_H)
            return {**r, 'ok': None, 'now': f"{r['now']} — {k} {_md(miss[-1])} {ALT_WAIT if wait else ALT_MISS}", 'seen': r['ok']}
        q = one(v, x, {**G, 'bars': {**F['bars'], k: [(d, A.get(d, c), sp) for d, c, sp in rows]}}, floor)
        if q['ok'] is not r['ok']:
            return {**r, 'ok': None, 'now': f"{r['now']} · 둘째 원천 {q['now']} — {ALT_DIFF}", 'seen': r['ok'] or q['ok']}   # seen = 한 원천으로라도 닿음 — 매매 글은 아니어도 '아직 사고팔지 마세요'는 보냄
    mine = {d: c for d, c, _ in rows}
    if k != '^GSPC' and any(mine.get(d) and A.get(d) and abs(mine[d] / A[d] - 1) > .005 for d in day):   # 답은 같지만 값이 다름 — 틀렸을지 모르는 숫자를 휴대폰 글에 싣지 않음
        return {**r, 'now': f"확정 종가가 선에 {'닿음' if r['ok'] else '안 닿음'}{NO_NUM}"}
    return r


def _pos(v):
    """종가로 쓸 수 있는 값(0보다 큼)만 — 아니면 빈 값."""
    c = _num(v)
    return c if c and c > 0 else None


def _spike(rows, i, real=()):
    """i번째 종가가 하루에 크게 튀었다가 다음 날 튀기 전 값에 더 가깝게 돌아왔거나, 아직 다음 종가가 없어 가릴 수 없나 — 자료 오류 의심. real = 사람이 진짜 움직임이라고 확인한 날짜들."""
    a, b = rows[i - 1][1] if i > 0 else None, rows[i][1]
    if not a or not b or round(abs(b / a - 1), 9) <= JUMP or rows[i][0] in real:   # 딱 30%(국내 상한가)는 급변이 아님
        return False
    nxt = rows[i + 1][1] if i + 1 < len(rows) else None   # 다음 종가가 이어지면 오류가 아니라 진짜 움직임
    return not (nxt and round(abs(nxt / b - 1), 9) <= JUMP and abs(math.log(nxt / b)) < abs(math.log(nxt / a)))


def _real(F, k):
    """장부 wealth/jump_ok.json {종목: {날짜: 확인한 종가}} — 하루 급변이 자료 오류가 아니라고 확인한 날. 그 뒤 종가가 달라졌으면 확인은 무효."""
    j = F.get('jump_ok')
    v = next((v for z, v in j.items() if norm(z) == norm(k)), None) if isinstance(j, dict) else None
    now = {r[0]: r[1] for r in F['bars'].get(k) or []}
    return [d for d, c in v.items() if _num(c) and now.get(d) and abs(now[d] / _num(c) - 1) < .001] if isinstance(v, dict) else []


def closes(F, k, need=1, since_made=None, days=1):
    """→ (확정 종가 [(날짜, 값)…], None) 또는 (None, 까닭). 마지막은 반드시 끝난 마지막 거래일, 뒤에서 need일은 빠진 날 없이. 셈에 쓰는 마지막 days일은 급변도 봄."""
    m = F['market'].get(k, 'us')
    if m == 'none':
        return None, f'{k}는 정규장 종가가 없는 대상'
    try:
        s, final = session(m, F['t'])
    except ValueError:
        return None, '휴장일 표가 없어 거래일을 못 정함'
    if not final:
        return None, f'{s.month}/{s.day} 종가 확정 전'
    rows = [r for r in F['bars'].get(k) or [] if r[0] <= s.isoformat()]
    if not rows or rows[-1][0] != s.isoformat():
        slow = (F['t'] - close_ts(m, s)).total_seconds() > LATE_H * 3600
        return None, f'{k} {s.month}/{s.day} 종가가 ' + ('빠짐 — 시세 수집 확인' if slow else '아직 안 들어옴')
    d = s
    if len(rows) < need:
        return None, f'{k} 일봉이 모자람({len(rows)}/{need}일)'
    for r in rows[::-1][:need]:
        if r[0] != d.isoformat() or r[1] is None or r[1] <= 0:
            return None, f'{k} {d.month}/{d.day} 종가가 비었음'
        try:
            d = prev_session(m, d)
        except ValueError:
            return None, '휴장일 표가 없는 해까지 거슬러 가야 함'
    every = F['bars'].get(k) or []
    for i in range(len(rows) - 1, max(len(rows) - 1 - days, 0), -1):   # 연속으로 세는 날마다 — 첫날만 튄 자료로 '이틀 연속'이 맞지 않게(12/22 아스트라 9차)
        if _spike(every, i, _real(F, k)):
            return None, f'{k} {_md(rows[i][0])} 하루 {(rows[i][1] / rows[i - 1][1] - 1) * 100:+.0f}% — 자료 오류인지 확인'
    if since_made and (k in F.get('_split', ()) or any(r[2] not in (None, 0, 1) for r in rows if r[0] >= since_made)):
        return None, f'{k} 판단 뒤 주식 분할 — 기준 가격 다시 정함'
    return [(r[0], r[1]) for r in rows], None



===== one() 전부 =====
def one(v, x, F, floor=None):
    """항목 하나 → {'text', 'ok', 'now', 'asof'}."""
    ty = v.get('type') if isinstance(v, dict) else None
    if ty == 'close' and 'alt' in F and not F.get('_alt') and (not by_hand(v, F) or v.get('ticker') == '^GSPC'):   # 그 밖의 조건은 어차피 협의체가 확인 — 닿았는지만 봄
        return _two(v, x, F, floor)
    acc = str(v.get('account') or x.get('account') or '') if isinstance(v, dict) else ''
    if F.get('_past') is not None and ty in NOW_ONLY and (F.get('_mix') or not F.get('_cur')):   # 지난 날을 다시 볼 때 — 추정·지표·보유의 지난 값은 되짚을 수 없음. 지금 값을 그날 종가와 섞지 않고,
        # 종가와 한 묶음이면 그날 적어 둔 기록(rel_log)으로, 기록이 없으면 모름. 그 밖은 '그때 안 닿음'(지금 값은 released가 따로 잼)
        if not F.get('_mix'):
            return {'text': str(ty), 'ok': False, 'now': '', 'asof': None}
        if _dated(v):
            return _ind_then(v, F, floor)
        ok = F['_past'].get(_leaf_id(v))
        if F.get('_cur'):   # 마지막 거래일 — 앞 회차에 적어 둔 것과 지금 값 가운데 하나라도 맞으면 맞음 — 적어 둔 '아님'은 지금의 '모름'을 덮지 않음(종가만 늦게 온 사이 추정이 뒤집힌 것, 12/22 아스트라 6차)
            c = one(v, x, {**F, '_past': None}, floor)
            return {**c, 'ok': True, 'now': f"{c['now']}(이 거래일에 앞서 잰 기록 맞음)"} if ok is True and c['ok'] is not True else c
        return {'text': str(ty), 'ok': ok, 'now': '그날 잰 기록' if ok is not None else NO_LOG, 'asof': None}
    made = made_of(x)
    after = max((z for z in (start_ts(x, F), floor) if z), default=None)

    def out(text, ok, now='', asof=None):
        return {'text': text, 'ok': ok, 'now': now, 'asof': asof}

    def fresh(k, vals):   # 판단·발표 뒤에 나온 종가만
        m = F['market'].get(k, 'us')
        end = _until(x)   # 기한 뒤에 나온 종가도 안 셈(미국·한국이 섞인 조건)
        if vals and vals[-1][0] > end:
            return []
        early = dt.timedelta(hours=1 if str(k).upper() in RATES else 0)   # 금리 지수는 주식보다 한 시간 먼저 끝남
        return [z for z in vals if after is None or close_ts(m, dt.date.fromisoformat(z[0])) - early > after]
    relf = max((z for z in (*rel_ts(x.get('verify'), F), floor) if z), default=None)

    def span(k, n, since=None):
        """뒤에서 실제로 셀 날 수(1~n) — 판단·발표·since 앞이라 안 셀 날의 빠진 일봉 때문에 막히지 않게."""
        m, c = F['market'].get(k, 'us'), 0
        try:
            d = session(m, F['t'])[0]
            early = dt.timedelta(hours=1 if str(k).upper() in RATES else 0)
            while c < n and (after is None or close_ts(m, d) - early > after) and (not since or d.isoformat() >= since):
                c, d = c + 1, prev_session(m, d)
        except ValueError:
            return n
        return max(c, 1)

    def wait(text, c):   # 셀 종가가 아직 없음. 기한 뒤 종가만 남았으면 기다려도 안 옴(미국·한국이 섞인 조건)
        if c[-1][0] > _until(x):
            return out(text, False, '기한 안에 못 맞춤', c[-1][0])
        return out(text, None, '판단 뒤 첫 종가를 기다림', c[-1][0])
    try:
        if ty in ('any', 'all'):
            if ty == 'all':   # 이 갈래 안에 발표 조건이 있으면 그 발표 뒤 종가만
                floor = max((z for z in (floor, *rel_ts(v['of'], F)) if z), default=None)
                if F.get('_past') is not None and any(z.get('type') in PX for z in leaves(v['of'])):
                    F = {**F, '_mix': True}
            sub = [one(s, x, F, floor) for s in v['of']]
            if not sub:
                raise ValueError
            oks = [s['ok'] for s in sub]
            if ty == 'all':
                ok = False if False in oks else None if None in oks else True
            else:
                ok = True if True in oks else None if None in oks else False
            return {**out((' 또는 ' if ty == 'any' else ' 그리고 ').join(s['text'] for s in sub), ok,
                          ' / '.join(str(s['now']) for s in sub if s['now'])), 'of': sub, 'seen': (any if ty == 'any' else all)(s['ok'] or s.get('seen') for s in sub)}
        if ty == 'human':
            return {**out(str(v['text']), None, '코드가 잴 수 없어 사람이 확인'), 'free': True}
        k = str(v.get('ticker') or '')
        n = int(v.get('days', 1))
        if ty in ('close', 'ma', 'from_high', 'roll_high') and n < 1:
            raise ValueError
        if ty in ('close', 'ma'):
            lim, op = float(v['value'] if ty == 'close' else v['pct']), v['op']
            OPS[op]
            w = int(v['ma']) if ty == 'ma' else 1
            text = (f'{k} 종가 {lim:g} {OPKO[op]}' if ty == 'close' else f'{k} 종가가 {w}일선 대비 {lim:+g}% {OPKO[op]}') + (f' {n}일 연속' if n > 1 else '')
            if v.get('since'):
                text += f"({_md(v['since'])}{'~' + _md(v['until']) if v.get('until') else '부터'})"
            try:
                if v.get('since') and session(F['market'].get(k, 'us'), F['t'])[0].isoformat() < v['since']:   # 되짚는 날이 셈을 시작하기 전 — 그 무렵 빠진 일봉에 막히지 않게
                    return out(text, False, f"{_md(v['since'])}부터 셈 — 아직 시작 전")
                if v.get('until') and session(F['market'].get(k, 'us'), F['t'])[0].isoformat() > v['until']:
                    return out(text, False, f"정해 둔 날짜({_md(v['until'])}) 지남")
            except ValueError:
                pass
            e = span(k, n, v.get('since'))
            c, why = closes(F, k, w + e - 1, made if ty == 'close' else None, days=e)
            if why:
                return out(text, None, why)
            if v.get('until') and c[-1][0] > v['until']:
                return out(text, False, f"정해 둔 날짜({_md(v['until'])}) 지남", c[-1][0])
            idx = range(len(c) - e, len(c))
            vals = [(c[i][0], c[i][1] if ty == 'close' else _pct(c[i][1], sum(z for _, z in c[i - w + 1:i + 1]) / w)) for i in idx]
            vals = fresh(k, vals)
            if not vals:
                return wait(text, c)
            vals = [z for z in vals if not v.get('since') or z[0] >= v['since']]
            if not vals:
                return out(text, False, f"{_md(v['since'])}부터 셈 — 아직 시작 전", c[-1][0])
            ok, now = _streak(vals, op, lim, n, (lambda z: f'{z:g}') if ty == 'close' else (lambda z: f'{z:+.1f}%'))
            return out(text, ok, now, c[-1][0])
        if ty == 'from_high':
            text = f"{k} 1년 고점보다 {abs(float(v['pct'])):g}% 이상 아래"
            e = span(k, n)
            c, why = closes(F, k, 252 + e - 1, made, days=e)   # 1년 고점은 빠진 날 없는 252거래일로만, 날마다 그날까지의 고점
            if why:
                return out(text, None, why)
            every = F['bars'].get(k) or []
            if any(_spike(every, max(range(i - 251, i + 1), key=lambda z: c[z][1]), _real(F, k)) for i in range(len(c) - e, len(c))):   # 하루만 튄 값이 1년 고점이 되어 '많이 내렸다'가 되지 않게
                return out(text, None, f'{k} 1년 고점이 하루만 튄 값 — 자료 오류인지 확인')
            vals = fresh(k, [(c[i][0], _pct(c[i][1], max(z for _, z in c[i - 251:i + 1]))) for i in range(len(c) - e, len(c))])
            if not vals:
                return wait(text, c)
            ok, now = _streak(vals, '<=', -abs(float(v['pct'])), n, lambda z: f'{z:+.1f}%')
            return out(text, ok, now, c[-1][0])
        if ty == 'roll_high':
            w = int(v['window'])
            c, why = closes(F, k, w + n, made, days=n)
            text = f'{k} 종가가 그 전 {w}일 최고 종가 위' + (f' {n}일 연속' if n > 1 else '')
            if why:
                return out(text, None, why)
            hi = max(z for _, z in c[-w - n:-n])   # n일 연속이면 넘기 시작한 날 전까지의 최고
            vals = fresh(k, c[-n:])
            if not vals:
                return wait(text, c)
            ok, now = _streak(vals, '>', hi, n, lambda z: f'{z:g}')
            return out(text, ok, f'{now} (최고 {hi:g})', c[-1][0])
        if ty in ('rev', 'eps'):
            pe = v.get('period') or '+1y'
            pko = {'0y': '올해', '+1y': '내년', '0q': '이번 분기', '+1q': '다음 분기'}[pe]
            text = (f"{k} {pko} 이익 추정 30일 {'상향이 하향보다 많음' if v['want'] == 'up' else '하향이 상향보다 많음'}" if ty == 'rev'
                    else f"{k} {pko} 이익 추정 {int(v['days'])}일 변화 {float(v['value']):g}% {OPKO[v['op']]}")
            E = F['est']

            def twice(text, ok, now):   # 풀림도 같음 — 하루 틀린 값으로 매도 장이 닫히지 않게(12/22 페이블). 기다리는 동안은 울리지도 풀리지도 않음
                if not EST_TWICE or F.get('_raw'):
                    return out(text, ok, now, E['at'])
                old = x['est_log'].get(_leaf_id(v)) if isinstance(x.get('est_log'), dict) else None
                old = old if isinstance(old, dict) else {}
                old = {d: o for d, o in old.items() if d < E['at'] and (dt.date.fromisoformat(E['at']) - dt.date.fromisoformat(d)).days <= EST_MAX_DAYS + 3}
                seq = [old[d] for d in sorted(old)] + [ok]
                if seq[-2:] != [ok, ok] and (ok or F.get('_rel') or _sure(seq)):   # 매매를 일으키는 쪽(약속의 맞음, 풀림의 맞음·아님)은 마지막 두 수집이 모두 같을 때만. 약속의 아님은 앞서 두 번 이어 맞았던 것이면 하루 더 기다림(하루 튄 아님으로 '풀렸습니다'가 안 나가게)
                    return out(text, None, f'{now} — {EST_WAIT}', E['at'])
                return out(text, ok, now, E['at'])
            age = (F['t'].date() - dt.date.fromisoformat(E['at'])).days if E.get('at') else 999
            if not 0 <= age <= EST_MAX_DAYS or k in [str(z.get('ticker') if isinstance(z, dict) else z) for z in (E.get('fail') or [])] or k not in E['data']:
                return out(text, None, '이익 추정 자료가 없거나 오래됨', E.get('at'))
            if ty == 'rev':
                r = (E['data'][k].get('eps_revisions') or {}).get(pe) or {}
                u, d = _num(r.get('upLast30days')), _num(r.get('downLast30days'))
                if u is None or d is None or u + d == 0:
                    return out(text, None, '추정을 바꾼 곳이 없음', E['at'])
                return twice(text, u > d if v['want'] == 'up' else d > u, f'상향 {u:g} · 하향 {d:g}')
            r = (E['data'][k].get('eps_trend') or {}).get(pe) or {}
            a, b = _num(r.get('current')), _num(r.get(f"{int(v['days'])}daysAgo"))
            if a is None or not b or b <= 0:   # 적자에서 % 변화는 방향이 뒤집힘
                return out(text, None, '추정 자료 없음(또는 적자라 % 비교가 안 됨)', E['at'])
            g = _pct(a, b)
            return twice(text, OPS[v['op']](g, float(v['value'])), f'{g:+.1f}%')
        if ty == 'ind':
            s = v['series']
            lim = float(v['value'])
            text = f'{IND_KO[s]} {lim:g} {OPKO[v["op"]]}'
            got = F['ind'].get(s)
            if not got or got[1] is None or not ind_fresh(s, got[0], F['t']):
                return out(text, None, '자료가 없거나 오래됨', got and got[0])
            # 신용잔고는 한 달 늦게 나오는 월간 자료라 일부러 뺌 — 발표 뒤 값을 기다리면 한 달 넘게 막힘
            if relf and s != 'margin_dd' and close_ts('us', dt.date.fromisoformat(str(got[0])[:10])) <= relf:
                return out(text, None, '발표 뒤 값 — 첫 종가를 기다림', got[0])   # 발표를 함께 약속했으면 발표 뒤에 끝난 날의 지표만(이익 추정은 거시 발표와 무관해 그대로)
            if s in ('fg', 'a50') and x:   # 매 거래일 나오는 지표 — 전날 값으로 할 일을 말하지 않음(하루 늦게 나오는 금리와 월간 자료는 날짜를 적고 씀. 대세 무효선 {}도 그대로)
                last, final = session('us', F['t'])
                if not final:   # 마감 직후 — 전날 값으로 정하지 않고 오늘 값을 기다림
                    return out(text, None, f'{last.month}/{last.day} 값 확정 전')
                c = _ind_then(v, {**F, '_ind_day': last}, relf)
                return {**c, 'now': f"{c['now']}({_md(c['asof'])})"} if c['ok'] is not None else c
            return out(text, OPS[v['op']](got[1], lim), f'{got[1]:g}({_md(got[0])})', got[0])
        if ty == 'released':
            text = f"{v['series']} {v['period'][:7]}월분 발표됨"
            got = (F.get('rel') or {}).get(v['series'])
            if not got:
                return out(text, None, '발표 자료를 못 읽음')
            at = got.get(v['period'])   # 바로 그 달 값 — 더 새 달이 있어도 대신하지 않음
            if at is None or at > F['t']:
                if at is not None and F.get('_past') is not None:   # 지난 날을 다시 볼 때 — 그날은 아직 발표 전이었음을 이제 앎
                    return out(text, False, '그날은 발표 전', v['period'])
                if v.get('due') and F['t'] >= due_ts(v):   # 예정 때가 지났는데 값이 없음 — 발표가 밀렸는지 수집이 늦는지 모름(풀림 조건이면 '아직 안 풀림'으로 읽히던 길)
                    return out(text, None, '발표 예정 때가 지났는데 값이 안 들어옴', max(got))
                return out(text, False, f'마지막으로 들어온 달 {max(got)[:7]}', max(got))
            return out(text, True, f'{at.astimezone(B.KST):%m/%d %H:%M} 들어옴', v['period'])
        if ty == 'stance':
            s = F.get('stance') or {}
            if not s.get('direction') or str(s.get('valid_until') or '')[:10] < F['t'].date().isoformat():
                return out('대세 방향', None, '대세 판단 기간이 지남')
            return out(f"대세가 {'·'.join(v['is'])}", s['direction'] in v['is'], str(s['direction']))
        if ty in ('held', 'not_held'):
            if acc not in F['hold']:
                return out(f'{k} 보유 확인', None, '계좌 보유 자료 없음')
            has = norm(k) in {norm(h) for h in F['hold'][acc]}
            return out(f"{k}를 {'갖고 있음' if ty == 'held' else '아직 사지 않음'}", has if ty == 'held' else not has, '보유' if has else '없음')
        if ty == 'weight':
            lim = float(v['value'])
            text = f'{k} 비중 {lim:g}% {OPKO[v["op"]]}'
            row = F['hold'].get(acc)
            if not row or F['cash'].get(acc):   # 현금이 있으면 환율까지 있어야 해서 모름으로
                return out(text, None, '비중을 잴 수 없음')
            cur = {r.get('cur') or '' for r in row.values()}
            if len(cur) > 1 or (cur == {''} and len({F['market'].get(s, 'us') for s in row}) > 1):
                return out(text, None, '통화가 섞여 비중을 못 잼')
            val = {}
            for s, r in row.items():
                c, why = closes(F, s)
                if why:
                    return out(text, None, why)
                if not fresh(s, c[-1:]):
                    return wait(text, c)
                val[s] = r['qty'] * c[-1][1]
            w = round(sum(z for s, z in val.items() if norm(s) == norm(k)) / sum(val.values()) * 100, 9)
            return out(text, OPS[v['op']](w, lim), f'{w:.1f}%')
    except (KeyError, TypeError, ValueError, IndexError, ZeroDivisionError):
        pass
    return out('약속을 읽지 못함', None, '조건 모양 틀림')
===== rel_log()·released() =====
def rel_log(x, F):
    """종가와 묶인 추정·지표·보유를 거래일마다 따로 적은 것 — 그날 종가가 며칠 늦게 와도 그날의 추정과 맞춰 봄(12/22 원격 검토).
    그날 장이 끝나고 다음 장이 끝나기 전까지 잰 값이 그날 것 — 그사이 추정이 갱신되면 앞뒤 어느 쪽이든 한 번이라도 맞으면 맞음(파는·사는 말을 멈추는 쪽). 못 잰 것은 안 적음.
    날짜별 값이 남는 지표(_dated)는 적지 않고 그날 값을 직접 읽음. 적을 것이 없으면 None."""
    items = _rel_items(x)
    ask = [v for v in _mixed(items) if not _dated(v)]
    if not ask:
        return None
    old = x.get('rel_log') if isinstance(x.get('rel_log'), dict) and x['rel_log'].get('sig') == rel_sig(x) else {}
    out = {'sig': rel_sig(x), 'days': {k: dict(v) for k, v in (old.get('days') or {}).items()}}
    got = [(_leaf_id(v), one(v, {**x, 'verify': None}, {**F, '_rel': True})) for v in ask]
    got = [(k, r['ok']) for k, r in got]
    for m in _px_markets(items, F):
        d, final = session(m, F['t'])
        if not final:   # 마감 직후 — 방금 끝난 날의 값인지 전날 값인지 애매하니 적지 않음(다음 회차에 적음)
            continue
        row = out['days'].setdefault(f'{m}:{d.isoformat()}', {})
        for k, ok in got:
            if ok is not None:
                row[k] = bool(ok or row.get(k) is True)
    return out

def released(x, F, sure=False):
    """풀림 조건에 판단 뒤 한 번이라도 닿았나 → 줄(ok True = 풀림) 또는 None(풀림 조건 없음).
    가장 최근 종가만 보면, 닿은 날 자료가 늦었거나 대세로 쉬는 사이 닿았다가 되돌아온 것을 잊고 나중에 울린다(12/22 네온 7차).
    sure = 협의체가 볼 조건(by_hand)이 든 항목을 빼고 봄 — 장을 닫는 것은 코드가 믿고 잴 수 있는 것으로만(12/23 페이블)."""
    items = _rel_items(x)
    if sure:
        items = [] if unread(x, F) else [v for v in items if not rel_hand(v, F)]
    if not items:
        return None
    if not x.get('release_verify') and items[0].get('type') == 'human':
        return {'text': '풀림 조건', 'ok': None, 'now': '코드가 잴 수 없음', 'asof': None}
    if est_mixed(items):
        return {'text': '풀림 조건', 'ok': None, 'now': EST_MIX, 'asof': None, 'stuck': True}
    rel, y, G = {'type': 'any', 'of': items}, {**x, 'verify': None}, {**_rel_early(items, F), '_rel': True}
    px = [v for v in leaves(items) if v.get('type') in PX]
    after = start_ts(y, G)
    log = (x['rel_log'].get('days') or {}) if isinstance(x.get('rel_log'), dict) and x['rel_log'].get('sig') == rel_sig(x) else {}
    G['_split'] = {k for k in {str(v.get('ticker') or '') for v in px} if any(r[2] not in (None, 0, 1) and r[0] >= (made_of(x) or '') for r in (F.get('bars') or {}).get(k) or [])}   # 판단 뒤 분할 — 옛 가격 선과 견줄 수 없음. 다른 갈래는 그대로 되짚음
    ms = _px_markets(items, F)
    try:
        # 마지막 거래일 — 종가와 묶인 것은 그날의 값(적어 둔 것·지금 것, 지표는 그 날짜 값)으로, 따로 적은 것은 지금 값으로
        last, day = {}, None
        for m in ms:
            d, final = session(m, F['t'])
            last.update(log.get(f'{m}:{d.isoformat()}') or {} if final else {})
            u = session('us', close_ts(m, d) + dt.timedelta(minutes=30))[0]
            day = max(day or u, u)
        now = one(rel, y, {**G, '_past': last, '_cur': True, '_ind_day': day} if ms else G)
        if now['ok'] is True or not px or after is None:
            return now
        unk = None
        for m in ms:
            d = prev_session(m, session(m, F['t'])[0])
            while close_ts(m, d) > after:
                T = close_ts(m, d) + dt.timedelta(minutes=max(SETTLE_MIN, 30))
                if d.isoformat() <= _until(x):
                    r = one(rel, y, {**G, 't': T, '_past': log.get(f'{m}:{d.isoformat()}') or {}, '_ind_day': session('us', T)[0], '_now_t': F['t']})
                    if r['ok'] is True:
                        return {**r, 'now': f"{d.month}/{d.day}에 이미 닿음 — {r['now']}"}
                    if r['ok'] is None and unk is None:
                        why = [str(z['now']) for z in _unk(r)]
                        if not all('모자람' in z and px[0].get('type') != 'close' or '첫 종가를 기다림' in z for z in why):
                            unk = (d, why)
                d = prev_session(m, d)
    except ValueError:
        return {'text': '풀림 조건', 'ok': None, 'now': '휴장일 표가 없어 지난 종가를 못 봄', 'asof': None}
    if now['ok'] is False and unk:
        d, why = unk
        if all(z == IND_LATE for z in why):   # 하루 늦게 나오는 금리 — 들어오면 저절로 가려짐
            return {'text': now['text'], 'ok': None, 'now': f'{d.month}/{d.day}에 가격은 풀림 조건에 닿았는데 {why[0]}', 'asof': now['asof']}
        if all(z in (NO_LOG, IND_GAP) for z in why):   # 되짚을 수 없음 — 판단을 다시 확인(confirmed_at)하면 그 뒤부터만 봄
            return {'text': now['text'], 'ok': None, 'now': f'{d.month}/{d.day}에 가격은 풀림 조건에 닿았는데 {why[0]} — 판단을 다시 확인', 'asof': now['asof']}
        return {'text': now['text'], 'ok': None, 'now': f'지난 종가 때({d.month}/{d.day}) 닿았는지 못 잼 — 시세·자료 수집 확인', 'asof': now['asof']}
    return now



===== always()·_unk()·verify()·lint() =====
def always(x, F, trs, stale_acc):
    rows = []
    today = F['t'].date().isoformat()

    def add(text, ok, now=''):
        rows.append({'text': text, 'ok': ok, 'now': now, 'asof': today})

    def stick(text, now):   # 기다려도 안 풀림 — 판단 쪽이 고쳐야만(12/22 페이블)
        rows.append({'text': text, 'ok': None, 'now': now, 'asof': today, 'stuck': True})
    if x.get('until'):
        try:
            dt.date.fromisoformat(str(x['until'])[:10])
            add('기한 안', not expired(x, F), str(x['until'])[:10])
        except ValueError:
            add('기한', None, '날짜가 틀림')
    accs = accounts_of(x)
    if not accs:
        stick('어느 계좌의 할 일인지', '적혀 있지 않음')
    elif any(a not in F['hold'] for a in accs):
        add('지금 보유를 읽음', None, '계좌 보유 자료 없음')
    if stale_acc is None:
        add('지금 보유를 본 판단', None, '계좌와 판단을 견주지 못함')
    elif set(accs) & set(stale_acc):
        add('지금 보유를 본 판단', None, '계좌가 바뀐 뒤 새 판단이 아직 없음')
    mine = made_of(x)
    if mine is None:
        stick('판단 날짜', '언제 정한 조건인지 모름')
    elif mine > today or (made_ts(x) and made_ts(x) > F['t']):
        add('판단 날짜', None, '앞날로 적혀 있음')
    else:
        newer = [y for y in trs if isinstance(y, dict) and y.get('id') != x.get('id') and set(accounts_of(y)) & set(accs) and ticks_of(y) & ticks_of(x)
                 and str(y.get('state') or '대기') not in ('대체됨', '닫음') and newer_than(x, y) is not False]
        if newer:
            stick('가장 새 판단', f"같은 종목에 더 새 판단이 있음({max(made_of(y) or '날짜 모름' for y in newer)})")
    gate = x.get('stance_gate')
    gate = [gate] if isinstance(gate, str) else list(gate or [])
    if not set(DEFENSE) <= set(gate):   # 대세에 따라 달라지는 행동 — 대세가 유효하고 무효선이 안 닿았을 때만
        s = F.get('stance') or {}
        if not s.get('direction') or not s.get('valid_until') or str(s['valid_until'])[:10] < today:
            add('대세 판단이 유효함', None, '대세 판단 기간이 지남')
        elif not gate:
            stick('어느 대세에서 하는 행동인지', '적혀 있지 않음')
        elif s.get('direction') not in gate and s.get('phase') not in gate:
            add(f"대세가 {'·'.join(map(str, gate))}", False, str(s.get('direction')))
        else:
            add(f"대세가 {'·'.join(map(str, gate))}", True, f"{s.get('direction')}({s.get('day')})")
            for c in s.get('invalid_if') or []:
                w = str((c or {}).get('what') or '')
                key = w.lower()
                if key in IND_KO:
                    r = one({'type': 'ind', 'series': key, 'op': c.get('op'), 'value': c.get('value')}, {}, F)   # 무효선은 대세의 것 — 이 트리거의 발표 시각과 무관(하루 이틀 늦는 금리 자료로 멀쩡한 신호가 막히지 않게)
                else:
                    r = one({'type': 'close', 'ticker': w, 'op': c.get('op'), 'value': c.get('value')}, {}, F)
                    if HAND and w != '^GSPC' and by_hand({'type': 'close', 'ticker': w}, F) and r['ok'] is False:   # 둘째 원천이 없는 지수 — '안 닿음'을 한 곳만 보고 믿지 않음(12/23 아스트라 22차)
                        r = {**r, 'ok': None, 'now': f"{r['now']} — 둘째 원천이 없는 무효선, 협의체가 확인"}
                # 닿음 = 대세를 다시 정해야 함 → 모름(행동하지 않음), 안 닿음 = 통과
                rows.append({'text': f"대세 무효선 안 닿음 — {r['text']}", 'ok': True if r['ok'] is False else None,
                             'now': r['now'] + ('' if r['ok'] is not True else ' — 닿음, 대세부터 다시'), 'asof': r['asof']})
    return rows


def _unk(r):
    """그 줄을 모르게 만든 맨 안쪽 줄들."""
    sub = [z for s in r.get('of') or [] if s['ok'] is None for z in _unk(s)]
    return sub or [r]


SAY_LINT = '적어 둔 글과 확인 조건이 서로 맞지 않음'


def _free(r):
    return bool(r.get('free')) or any(_free(z) for z in r.get('of') or [])


def verify(x, F, trs=(), stale_acc=()):
    """→ {'ok': True|False|None, 'rows': […], 'at', 'left': 아직·모름 글}. verify 칸이 없거나 비면 None."""
    items = x.get('verify')
    rows = always(x, F, trs, stale_acc)
    bad = lint(x)
    if bad and items:
        rows.append({'text': '글과 확인 조건이 맞음', 'ok': None, 'now': '; '.join(bad)[:160], 'asof': None, 'free': True, 'stuck': True})
    if isinstance(items, list) and items and x.get('cond_role') != 'screen':   # cond_role 'screen' = 선은 화면용일 뿐이라고 판단이 밝힘
        w = from_cond(x.get('cond'), x.get('target'))
        if w is None:
            if isinstance(x.get('cond'), dict) and x['cond'].get('type'):
                rows.append({'text': '걸어 둔 선', 'ok': None, 'now': '코드가 잴 수 없는 조건', 'asof': None, 'stuck': True})
        elif not covered(w, items):
            c = one(w, x, F)
            rows.append({**c, 'text': '걸어 둔 선 — ' + c['text']})
    c = released(x, F)   # 풀림 조건은 판단 뒤 한 번도 '안 닿음'이 확인돼야 함(하나라도 맞으면 풀림) — 사는 조건이 기다리는 발표와 무관
    if c:
        rows.append({**c, 'text': '풀림 조건에 안 닿음 — ' + c['text'], 'ok': None if c['ok'] is None else not c['ok'], 'release': True})
    if x.get('release_note') and not x.get('release_verify'):
        rows.append({'text': '글로 적은 풀림 조건', 'ok': None, 'now': '코드가 잴 수 없어 사람이 확인', 'asof': None, 'free': True})
    if not isinstance(items, list) or not items:
        rows.append({'text': '함께 약속한 조건', 'ok': None, 'now': '코드가 확인할 모양으로 적혀 있지 않음', 'asof': None})
    else:
        rows = [one(v, x, F) for v in items] + rows
    if HAND and hand_why(x, F):
        # 이익 추정은 원천이 하나고, 이동평균·고점·비중은 옛 일봉 하나나 여러 종목의 종가에 걸려 있어 틀린 자료 하나로 답이 바뀔 수 있음(12/22~23 아스트라 17~21차)
        # → 이런 장은 코드가 매매 글을 내지 않는다. 나머지가 다 맞으면 협의체에 넘기고, 협의체가 확인해 정한 가격의 새 장·새 판단으로 낸다. 장에 적힌 어떤 표시도 이 줄을 열지 못함
        rows.append({'text': '협의체가 직접 확인', 'why': hand_why(x, F), 'ok': None, 'now': EST_ASK, 'asof': None, 'hand': True})
    oks = [r['ok'] for r in rows]
    ok = False if False in oks else True if oks and all(o is True for o in oks) else None
    unk = [r for r in rows if r['ok'] is None]
    late = ok is None and all(any(w in str(z['now']) for w in LATE) for r in unk for z in _unk(r))
    return {'ok': ok, 'late': late, 'stuck': [r['text'] for r in rows if r.get('stuck')], 'rows': rows, 'at': B.stamp(F['t']), 'left': [f"{r['text']} — {r['now']}" for r in rows if r['ok'] is not True],
            'safe': [SAY_LINT if r['text'].startswith('글과 확인') else '사람이 확인할 조건이 남음' if _free(r) else f"{r['text']} — {r['now']}" for r in rows if r['ok'] is not True]}


DAYS_KO = {'이틀': 2, '사흘': 3, '나흘': 4, '닷새': 5, '엿새': 6, '이레': 7, '여드레': 8, '아흐레': 9, '열흘': 10, '(?:두|양) ?거래일': 2, '세 ?거래일': 3, '네 ?거래일': 4, '다섯 ?거래일': 5}


def lint(x):
    """verify 칸 모양 검사 — 문제 글 목록(빈 목록이면 통과)."""
    bad = []

    def walk(v):
        if not isinstance(v, dict):
            bad.append('항목이 글')
            return
        ty = v.get('type')
        need = {'close': ('ticker', 'op', 'value'), 'ma': ('ticker', 'ma', 'op', 'pct'), 'from_high': ('ticker', 'pct'), 'roll_high': ('ticker', 'window'),
                'rev': ('ticker', 'want'), 'eps': ('ticker', 'days', 'op', 'value'), 'ind': ('series', 'op', 'value'), 'held': ('ticker',),
                'not_held': ('ticker',), 'weight': ('ticker', 'op', 'value'), 'any': ('of',), 'all': ('of',), 'human': ('text',), 'released': ('series', 'period'), 'stance': ('is',)}.get(ty)
        if need is None:
            bad.append(f'모르는 type {ty}')
            return
        miss = [k for k in need if v.get(k) in (None, '', [])]
        if miss:
            bad.append(f"{ty}: {'·'.join(miss)} 없음")
        if 'op' in need and v.get('op') not in OPS:
            bad.append(f'{ty}: op 틀림')
        if ty == 'rev' and v.get('want') not in ('up', 'down'):
            bad.append('rev: want는 up|down')
        if ty == 'released' and not (re.match(r'^[a-z]+:\S+$', str(v.get('series'))) and re.match(r'^\d{4}-\d\d-\d\d$', str(v.get('period')))):
            bad.append('released: series는 fred:이름, period는 YYYY-MM-DD')
        if ty == 'released' and v.get('due'):
            try:
                due_ts(v)
            except (TypeError, ValueError):
                bad.append('released: due 날짜가 틀림')
        if ty == 'ind' and v.get('series') not in IND_KO:
            bad.append('ind: 모르는 지표')
        odd = sorted(k for k in v if ty in ('any', 'all') and k not in ('type', 'of', 'text', 'note'))
        if odd:   # 안에 든 조건을 다른 칸에 적으면 아무도 못 봄(12/23 페이블)
            bad.append(f"{ty}: 모르는 칸 {'·'.join(odd)}")
        for s in v.get('of') or []:
            walk(s)
    items = x.get('verify')
    if not isinstance(items, list) or not items:
        return ['verify 칸 없음 — 매수·매도 알림으로 나갈 수 없음']
    for v in items:
        walk(v)
    text = ' '.join(str(x.get(k) or '') for k in ('action', 'label')) + ' ' + str((x.get('cond') or {}).get('text') if isinstance(x.get('cond'), dict) else '')
    L_ = list(leaves(items))
    if not x.get('stance_gate'):
        bad.append('stance_gate 없음 — 어느 대세에서 하는 행동인지')
    if x.get('release_note') and not x.get('release_verify'):
        bad.append('풀림 조건이 글뿐 — release_verify로 적거나 지움')
    try:
        if x.get('until'):
            dt.date.fromisoformat(str(x['until'])[:10])
    except ValueError:
        bad.append('until 날짜가 틀림')
    for v in x.get('release_verify') or []:
        walk(v)
    if len({bool(_KR.match(str(v.get('ticker') or '').upper())) for v in leaves(x.get('release_verify')) if v.get('type') in PX}) > 1:   # 어느 날끼리 짝인지 정할 수 없음(12/22 아스트라 8차)
        bad.append('풀림 조건에 한국과 미국 종가가 섞임 — 트리거를 둘로 나눔')
    if est_mixed(_rel_items(x)):
        bad.append(EST_MIX)
    if any(v.get('type') == 'released' and not v.get('due') for v in leaves(x.get('release_verify'))):
        bad.append('풀림 조건의 released에 due(발표 예정 때)가 없음')
    if any(v.get('type') == 'any' and any(z.get('type') == 'released' for z in leaves(v.get('of'))) for v in leaves(x.get('release_verify'))):
        bad.append('풀림 조건 안의 또는(any)에 발표를 넣을 수 없음 — 발표마다 release_verify 한 줄씩(all로) 적음')
    for v in leaves(items):
        if v.get('type') == 'any':
            ks = {z.get('type') for z in leaves(v.get('of'))} - {'all', 'any'}
            if 'released' in ks and ks != {'released'}:   # 발표 없는 갈래가 하나라도 있으면 발표 전에 통과함
                bad.append('또는(any)의 갈래에 발표와 다른 조건을 섞음 — 발표끼리만 또는으로 묶고 다른 조건은 밖에 적거나 트리거를 나눔')
    say = x.get('say') if isinstance(x.get('say'), dict) else {}
    for k in ('hit', 'past'):   # 단계 말이 할 일과 다른 크기를 말하면 어느 쪽이 맞는지 모름
        if amounts(say.get(k)) - amounts(x.get('action')):
            bad.append(f"say.{k}의 크기가 action과 다름")
    if x.get('cond_role') != 'screen':   # '또는' 안에만 든 약속은 약속으로 치지 않음. 갈래마다 다른 약속이면 판단이 cond_role로 밝힘
        L_ = list(must(items))
    if not any(v.get('type') == 'human' for v in must(items)):   # 글에 적은 약속이 구조에 빠지면 막음(12/22 오발동의 원인). human이 있으면 어차피 늘 '모름'
        own = {norm(k) for k in re.split(r'[·,/ ]+', str(x.get('target') or '')) if k}   # 약속은 그 종목 조건에 적혀야 함 — 다른 종목의 이틀을 빌려 쓰지 않게
        px = [v for v in L_ if v.get('type') in ('close', 'ma', 'from_high', 'roll_high') and str(v.get('days') or 1).isdigit()]
        said = {k for part in ('action', 'label') for c in _clauses(x.get(part), own) if re.search(r'이틀|연속|유지|안착', c) for k in own if k.upper() in c.upper()} if len(own) > 1 else set()
        if len(own) > 1 and not said and re.search(r'이틀|\d+ ?(?:거래)?일 ?(?:연속|유지|안착)|연속', text):
            said = own   # 어느 종목의 이틀인지 안 적었으면 모두
        mine = [v for v in px if norm(v.get('ticker')) in (said or own)]   # 대상이 둘이면 '이틀'이라고 적은 그 종목. 그 종목의 가격 조건이 없으면 다른 종목 것으로 대신하지 않음
        if any(not any(norm(v.get('ticker')) == k for v in (px if len(said) < 2 else [v for v in must(items) if v.get('type') in PX])) for k in said):
            bad.append("글에는 '며칠 연속'인 종목이 있는데 그 종목의 종가 조건이 verify에 없음")
        days = min([int(v.get('days') or 1) for v in mine] or [1])
        said_n = [int(m[1]) for m in re.finditer(r'(\d+) ?(?:거래)?일 ?(?:간 |동안 )?(?:연속|연달아|유지|안착)', text)]
        said_n += [int(m[1]) for m in re.finditer(r'(?:연속|연달아) ?(\d+) ?(?:거래)?일(?!선| ?이동| ?평균| ?이평)', text)]
        said_n += [n for w, n in DAYS_KO.items() if re.search('(?<![가-힣])' + w, text)]
        want = max(said_n + [2 if re.search(r'연속|연달아', text) else 1])
        if len([1 for _ in re.finditer(r'연속|연달아', text)]) and not said_n:   # 며칠인지 모르는 '연속'은 어림하지 않음
            bad.append("글에 '연속'이 있는데 며칠인지 읽지 못함 — '종가 3일 연속'처럼 숫자로 적음")
        if days < want:
            bad.append(f"글에는 '며칠 연속'({want}일)이 있는데 verify의 종가 조건 days가 모자람")
        if re.search(r'상향|하향|추정|EPS', text) and not any(v.get('type') in ('rev', 'eps') and (norm(v.get('ticker')) in own or not own) for v in L_):
            bad.append('글에는 이익 추정 조건이 있는데 verify에 없음')
        M_ = list(must(items))   # 두 종목을 함께 말했으면 '또는' 갈래로는 둘 다 지켰다고 못 함
        parts = [str(x.get('action') or ''), str(x.get('label') or ''), str((x.get('cond') or {}).get('text') or '') if isinstance(x.get('cond'), dict) else '']
        for c in [c for p_ in parts for c in _clauses(p_, own)]:   # 칸마다 따로 — label의 약속이 action의 종목을 빌리지 않게. '하향>상향'이라고 적고 상향을 재는 것
            c_ = re.sub(r'\s', '', c).replace('상향<하향', '하향>상향').replace('하향<상향', '상향>하향')
            way = 'down' if re.search(r'하향(이|수가)?(>|상향보다많|우세)|순하향', c_) else 'up' if re.search(r'상향(이|수가)?(>|하향보다많|우세)|순상향', c_) else None
            named = {k for k in own if k in c.upper()}   # 종목을 적었으면 그 종목마다, 안 적었으면 대상 가운데
            who = named or own
            E_ = M_ if len(own) > 1 else L_
            m_ = re.search(r'(하향|상향|추정|EPS)([^0-9→,·]{0,8})(\d[\d.]*)%(?!→|씩?만?(?:줄|팔|사|담|덜|늘|매|옮))', c_.split('면')[0])   # '…이면 50% 줄이자'의 50%는 할 일의 크기
            if m_:   # 숫자와 방향까지 — '하향 −5%'라고 적고 −1%나 +5%를 재는 것
                neg, op_ = _eps_way(m_, c_.split('면')[0][m_.end():])
                if op_ is None:   # 부등호 하나만 잘못 적어도 반대로 울림 — 방향을 모르면 통과시키지 않음(12/22 아스트라 10차)
                    bad.append("글의 이익 추정 %가 오르는 쪽인지 내리는 쪽인지 읽지 못함 — '상향 5% 이상'·'하향 5% 이상'처럼 적음")
                    continue
                same = lambda v: abs(abs(float(v.get('value') or 0)) - float(m_[3].rstrip('.'))) < 1e-9 and (float(v['value']) < 0) == neg and v.get('op') in op_
                if not all(any(v.get('type') == 'eps' and norm(v.get('ticker')) == k and same(v) for v in E_) for k in who):
                    bad.append('글에는 이익 추정이 몇 % 바뀌는 조건이 있는데 같은 방향·숫자의 eps가 verify에 없음')
            if len(own) > 1 and not named and re.search(r'상향|하향|추정|EPS', c_):   # 어느 종목 이야기인지 코드는 모름 — 한 종목 것만 재고 지나가지 않게
                bad.append('대상이 둘인데 이익 추정 조건에 종목이 안 적힘 — 어느 종목의 추정인지 적음')
                continue
            if not way and '상향' in c_ and '하향' in c_:
                bad.append('글의 추정 방향을 읽지 못함 — 하향>상향 또는 상향>하향으로 적음')
            if len(own) > 1 and re.search(r'상향|하향|추정|EPS', c_) and not all(any(v.get('type') in ('rev', 'eps') and norm(v.get('ticker')) == k for v in E_) for k in named):
                bad.append('글에 적은 종목의 이익 추정 조건이 verify에 없음')
            if way and not all(any(v.get('type') == 'rev' and v.get('want') == way and norm(v.get('ticker')) == k for v in E_) for k in who):
                bad.append(f"글의 추정 방향({'하향' if way == 'down' else '상향'} 우세)과 verify의 rev가 다름")
        if re.search(r'(PCE|FOMC|실적|CPI|고용) ?(발표 )?(뒤|후)', text) and not any(v.get('type') == 'released' for v in L_):
            bad.append("글에는 '발표 뒤'가 있는데 verify에 released(실제 발표 확인)가 없음")
        if re.search(r'\d+/\d+ ?종가에', text) and not any(v.get('since') and v.get('until') for v in L_):
            bad.append("글에는 '그날 종가에'가 있는데 verify에 since·until이 둘 다 없음")
    return bad


===== _rel_items·start_ts·rel_ts·expired·_streak·covered =====
def _rel_items(x):
    """풀림 조건 전부 — release_verify와 화면용 release를 옮긴 것. released()와 rel_log()가 같은 목록을 봐야 못 적은 항목 때문에 막히지 않음(12/22 네온 8차)."""
    items = list(x.get('release_verify') or [])
    return items + [from_cond(x['release'], x.get('target')) or {'type': 'human', 'text': '풀림 조건'}] if x.get('release') else items

def made_of(x):
    """이 조건을 만든(또는 새 판단이 다시 확인한) 날 — YYYY-MM-DD."""
    c = str(x.get('confirmed_at') or x.get('made') or '')[:10]
    if re.match(r'^\d{4}-\d\d-\d\d$', c):
        return c
    m = re.match(r'^t-?(\d{4})(\d\d)(\d\d)-', str(x.get('id') or ''))
    return f'{m[1]}-{m[2]}-{m[3]}' if m else None

def made_ts(x):
    """만든 시각(분까지) — 시각이 없으면 None(같은 날 안에서는 앞뒤를 모름)."""
    c = str(x.get('confirmed_at') or x.get('made') or '')
    try:
        return dt.datetime.fromisoformat(c).astimezone(B.KST) if 'T' in c else None
    except ValueError:
        return None

def _rel(items, F):
    """꼭 필요한 발표마다 들어온 시각(안 들어왔으면 None). '또는'의 갈래가 모두 발표를 기다리면 먼저 채워진 갈래의 것 —
    둘째 발표가 나중에 와도 이미 맞은 종가를 자르지 않게(12/22 네온 5차). 갈래에 발표 말고 다른 조건이 섞이면 어느 갈래로 맞았는지 모르므로 가장 늦은 것(린트가 막음)."""
    out = []
    for v in items if isinstance(items, list) else []:
        if not isinstance(v, dict):
            continue
        if v.get('type') == 'released':
            out.append(((F.get('rel') or {}).get(v.get('series')) or {}).get(v.get('period')))
        elif v.get('type') == 'all':
            out += _rel(v.get('of'), F)
        elif v.get('type') == 'any':
            sub = v.get('of') if isinstance(v.get('of'), list) else []
            if sub and all(any(z.get('type') == 'released' for z in leaves([s])) for s in sub):
                got = [_rel([s], F) for s in sub]
                full = [max(g) for g in got if g and all(g)]
                pure = all(z.get('type') in ('released', 'all', 'any') for z in leaves(sub))
                out.append((min(full) if pure else max(z for g in got for z in g if z)) if full else None)
    return out

def _rel_early(items, F):
    """풀림에서 쓰는 발표 시각 — 받은 때가 늦어도 실제 발표 뒤의 종가를 빼먹지 않게 예정 때(발표가 밀렸으면 실제 발표된 날의 그 시각)로. 값이 들어온 것만."""
    rel = {k: dict(z) for k, z in (F.get('rel') or {}).items()}
    for v in leaves(items):
        at = rel.get(v.get('series'), {}).get(v.get('period')) if v.get('type') == 'released' else None
        if at is None or at > F['t'] or not v.get('due'):
            continue
        try:
            due = due_ts(v)
            day = ((F.get('rel_day') or {}).get(v['series']) or {}).get(v['period'])
            while day and due.astimezone(ET).date().isoformat() < day:   # 발표된 날(known_at)은 미국 날짜 — 미국 오후 발표는 한국 날짜로 하루 뒤라 어긋남
                due += dt.timedelta(days=1)
        except ValueError:
            continue
        rel[v['series']][v['period']] = min(at, due)
    return {**F, 'rel': rel}

def start_ts(x, F):
    """종가를 세기 시작하는 때 — 판단한 때와, 꼭 필요한 발표가 실제로 들어온 때 가운데 늦은 쪽."""
    d = made_of(x)
    ts = [made_ts(x) or dt.datetime.fromisoformat(d).replace(hour=23, minute=59, tzinfo=B.KST)] if d else []   # 시각이 없으면 그날 끝에 판단한 것으로
    ts += rel_ts(x.get('verify'), F)
    return max(ts) if ts else None

def rel_ts(items, F):
    return [z for z in _rel(items, F) if z]

def expired(x, F):
    """기한(until = 그 시장 거래일)이 지났나. 미국은 그날 종가가 한국 다음 날 새벽에 굳으니 다음 장이 열리기 전(밤 10시)까지 봄."""
    if not x.get('until'):
        return False
    try:
        d = dt.date.fromisoformat(str(x['until'])[:10])
    except ValueError:
        return False   # 날짜가 틀렸으면 지운 것으로 치지 않되, always()가 '모름'으로 막는다
    end = dt.datetime(d.year, d.month, d.day, tzinfo=B.KST) + (dt.timedelta(days=1) if market_of(x, F) == 'kr' else dt.timedelta(days=1, hours=22))
    return F['t'] >= end

def _streak(vals, op, lim, days, fmt):
    """vals = 최근 days개 [(날짜, 값)] → (ok, 글)."""
    ok = len(vals) >= days and all(OPS[op](v, lim) for _, v in vals)
    return ok, ' · '.join(f'{_md(d)} {fmt(v)}' for d, v in vals)

def covered(want, items):
    """화면용 선이 verify의 꼭 맞아야 하는 항목에 (같은 종류·종목·방향·값으로) 들어 있나. '또는' 안에 있으면 안 든 것."""
    if want['type'] == 'all':
        return all(covered(w, items) for w in want['of'])
    for v in must(items):
        try:
            if v.get('type') != want['type'] or norm(v.get('ticker')) != norm(want.get('ticker')) or v.get('series') != want.get('series'):
                continue
            key = 'pct' if want['type'] in ('ma', 'from_high') else 'value'
            if want['type'] != 'eps' and (int(v.get('days') or 1) < int(want.get('days') or 1) or any(v.get(z) != want.get(z) for z in ('since', 'until') if want.get(z))):
                continue
            if float(v[key]) == float(want[key]) and str(v.get('op') or '')[:1] == str(want.get('op') or '')[:1] and (len(str(v.get('op') or '')) == 1 or len(str(want.get('op') or '')) != 1) and v.get('ma') == want.get('ma') \
                    and (want['type'] != 'eps' or int(v['days']) == want['days'] and (want.get('any_period') or (v.get('period') or '+1y') == want['period'])):
                return True
        except (KeyError, TypeError, ValueError):
            continue
    return False

===== 도장 찍는 도구 stamp() =====
def stamp(L, tid, by, now=None):
    """도장 한 장. 쓴 쪽이 스스로 찍거나, 같은 이름의 장이 둘이거나, 코드가 못 내는 모양이면 막음."""
    xs = [x for x in load(L) if str(x.get('id')) == tid]
    if len(xs) != 1:
        return f'{tid}: 장이 {len(xs)}개'
    x = xs[0]
    if x.get('state') in DONE:
        return f'{tid}: 이미 끝난 장'
    if not str(x.get('by') or '').strip():
        return f'{tid}: 쓴 쪽(by)이 비어 있어 다른 자리가 읽었는지 알 수 없음 — by를 적은 뒤 다시'
    if not str(by or '').strip() or str(by).strip() == str(x.get('by') or '').strip():
        return f'{tid}: 쓴 쪽이 아닌 자리가 읽어야 함'
    path = os.path.join(L, 'wealth', 'trigger_read.json')
    book = B.load(path, {}) if os.path.exists(path) else {}
    if not isinstance(book, dict):
        return '도장 장부가 깨짐 — 고친 뒤 다시'
    if CC.hand_why(x, {'market': {}, 'read': {tid: {'sig': CC.read_sig(x)}}}):
        return f"{tid}: 코드가 내는 모양이 아님({CC.hand_why(x, {'market': {}, 'read': {tid: {'sig': CC.read_sig(x)}}})})"
    if CC.lint(x):
        return f'{tid}: 린트에 걸림 — {CC.lint(x)[0]}'
    book[tid] = {'sig': CC.read_sig(x), 'by': str(by).strip(), 'at': (now or dt.datetime.now(B.KST)).isoformat(timespec='minutes')}
    with open(path + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(book, f, ensure_ascii=False, indent=1, sort_keys=True)
    os.replace(path + '.tmp', path)
    return None

===== 보내기 직전의 문 alert_gate.passed()·push.still() =====
def passed(rec, now=None, live=None):
    """이 알림 줄의 원문이 휴대폰으로 나가도 되나 — 모르는 종류는 막는다.
    트리거: 문이 열려 있고, 보내는 순간 장부의 바로 그 트리거를 다시 재서(live(ids) → {id: (상태, 울림 번호, 확인 결과)}) 모두 '발동'이고 True일 때만.
    알림 줄에 적힌 verified·nothing·gate 표시는 믿지 않는다(손으로 적을 수 있음 — 아스트라 12/22)."""
    k = rec.get('kind')
    if k in COUNCIL:   # 문이 닫혀 있는 동안은 협의체 글도 내용 없이 '앱에서 확인'만(12/22 석스님 "이거 실수 나면 절대로 안되")
        return is_open()
    if k in SAFE:
        s = ' '.join(str(rec.get(x) or '') for x in ('title', 'push', 'tg'))
        return not _ACT.search(s) and (is_open() or not _ANY.search(s))
    if k != 'trigger' or rec.get('note') or rec.get('gate') or not is_open() or live is None:
        return False
    try:
        import datetime as dt
        age = ((now or B.now()) - dt.datetime.fromisoformat(str(rec.get('at')))).total_seconds() / 3600
    except (TypeError, ValueError):
        return False
    if rec.get('body') != B.body_sig(rec):   # 줄을 적은 뒤 글이 바뀜
        return False
    ids = ids_of(rec)
    sigs = rec.get('sigs') or {}
    if set(sigs) != set(ids):   # 묶음 구성원이 하나라도 빠졌거나 지문이 없는 줄
        return False
    if not ids or not -0.1 <= age <= FRESH_H:
        return False
    got = live(ids)
    return all(i in got and got[i]['state'] == '발동' and rec.get('id') in got[i]['fires'] and got[i]['ok'] is True and got[i].get('sig') == sigs[i] and not got[i].get('moved') and not got[i].get('acked') for i in ids)

    def still(a):   # 보낼 때마다 바로 앞에서 장부·자료·봤음을 새로 읽어 다시 확인
        if a.get('kind') != 'trigger':
            return bool(a.get('note')) or AG.passed(a, t or B.now(), live)
        lv = live_of(L, hub, t or B.now()) if fresh_live and not dry else live
        if a.get('note'):
            return not getattr(lv, 'bad', False) and not (AG.is_open() and superseded(a, lv, st))
        k = B.acks(data)
        return k is not None and AG.passed(a, t or B.now(), lv) and not entering(L, data, lv(AG.ids_of(a))) and not any(B.acked(v['x'], k) or v['x'].get('stage') == 'back' and not v['x'].get('fired_say') for v in lv(AG.ids_of(a)).values())   # 울린 뒤 선 밖으로 되돌아왔으면(화면은 '다시 닿을 때') 처음 글을 보내지도 되풀이하지도 않음

===== body_sig()·maybe() =====
def body_sig(rec):
    """휴대폰에 나갈 글의 지문 — 적을 때 글과 보낼 때 글이 한 글자라도 다르면 alert_gate.passed가 막음(12/23 아스트라)."""
    return alert_id('body', json.dumps([rec.get(k) for k in ('title', 'push', 'tg', 'do')], ensure_ascii=False), '')

===== rest_at()·stage_of()·fire_stage()·look_at()·closes_met() =====
def stage_of(x, m):
    """→ (단계, %). far·near = 선까지 남은 %, hit = 닿음(넘어선 %), past = 닿은 뒤 past_pct% 넘게 더 감,
    back = 발동했는데 지금은 선 밖으로 되돌아옴(벗어난 %), watch = 가격으로 못 잼."""
    if not isinstance(m, dict) or m.get('kind') != 'price' or m.get('now') is None or m.get('dist_pct') is None:
        return 'watch', None
    d = float(m['dist_pct'])
    r = reached(x.get('cond'), m)
    fired = '발동' in str(x.get('state') or '')
    if r:
        lv = m.get('level')
        over = 0.0 if (x.get('cond') or {}).get('type') == 'price_range' or not lv else abs(CC._pct(float(m['now']), float(lv)))
        try:
            pp = float(x.get('past_pct') or PAST_PCT)
        except (TypeError, ValueError):
            pp = PAST_PCT
        if not fired:   # 선만 닿았고 약속한 조건이 남음 — '지금'은 발동한 것만
            return 'near', round(over, 1)
        return ('past' if over >= pp else 'hit'), round(over, 1)
    if fired:
        return 'back', abs(d)
    return ('near' if abs(d) <= NEAR_PCT else 'far'), abs(d)


def rest_at(x, st):
    """지나친 단계에 판단이 따로 적은 말(쉬어라·다음 장에 등)이 있나 — 그때는 방향·비중을 앞세우지 않고 그 말만."""
    return st == 'past' and bool((x.get('say') if isinstance(x.get('say'), dict) else {}).get('past'))


def fire_stage(x, m, F):
    """울릴 때의 단계 — 조건을 확인한 바로 그 확정 종가와 지금 값 가운데 더 간 쪽. 지나쳤는지 모르는데 지나친 때의 말이 따로 있으면 None."""
    k = x.get('target')
    rows = (F.get('bars') or {}).get(k) or []
    m2 = measure(x.get('cond'), k, {'px': {k: rows[-1][1]}, 'bars': {k: [{'date': d, 'close': c, 'adjclose': c, 'volume': 1} for d, c, _ in rows]}, 'ind': {}, 'eps': {}}) if rows else {}
    got = [(*stage_of(x, z), z) for z in (m, m2)]
    got = [s for s in got if s[0] != 'watch']
    past = [s for s in got if s[0] == 'past']
    if 'alt' in F and rows and rest_at(x, 'past'):   # 지나친 때의 말이 따로 있는 장은 첫 원천·둘째 원천의 확정 종가와 지금 값이 모두 같은 쪽일 때만(12/23)
        two = CC._seen(F, k, rows).get(rows[-1][0])
        m3 = two and measure(x.get('cond'), k, {'px': {k: two}, 'bars': {k: [{'date': d, 'close': c, 'adjclose': c, 'volume': 1} for d, c, _ in rows[:-1]] + [{'date': rows[-1][0], 'close': two, 'adjclose': two, 'volume': 1}]}, 'ind': {}, 'eps': {}})
        side = {stage_of(x, z)[0] == 'past' for z in (m, m2, m3) if stage_of(x, z)[0] != 'watch'}
        if not m3 or len(side) != 1 or 'watch' in (stage_of(x, m2)[0], stage_of(x, m3)[0]):
            return None
    if past:
        return past[0]
    if not got and rest_at(x, 'past') and (x.get('cond') or {}).get('type') in ('price_above', 'price_below', 'price_range', 'ma_gap', 'from_high'):
        return None
    return next((s for s in got if s[0] == 'hit'), ('hit', 0.0, m or m2))


def look_at(x, F, trs, stale):
    """한 장 재기 — 이 장에서 무엇이 터져도 다른 장을 멈추지 않고 '모름'으로."""
    try:
        v = CC.verify(x, F, trs, stale)
        why = AX.band_gate(x, F['band']) if 'band' in F and v['ok'] is True else ''
        return {**v, 'ok': None, 'late': False, 'left': [why], 'safe': [why]} if why else v
    except Exception as e:  # noqa: BLE001
        return {'ok': None, 'late': False, 'rows': [{'text': '조건 읽기', 'ok': None, 'now': f'못 읽음({type(e).__name__})', 'asof': None}], 'at': B.stamp(F.get('t')), 'left': ['조건을 읽지 못함']}

def closes_met(x, v):
    """종가 약속은 다 맞았는데 다른 자료를 몰라 못 울리는 경우 — 장중 값이 되돌아왔어도 '확인 필요'로 드러낸다."""
    items = x.get('verify') if isinstance(x.get('verify'), list) else []
    oks = [r['ok'] or r.get('seen') for i, r in zip(items, v['rows']) if isinstance(i, dict) and i.get('type') in ('close', 'ma', 'from_high', 'roll_high', 'any', 'all')]
    return bool(items) and all(o is True for o in (oks or [r['ok'] or r.get('seen') for r in v['rows'][:len(items)]]))

===== look()·step() =====
    def look(x):   # 12/22 — 약속 전부 확인. 문이 닫혀 있으면 다 맞아도 '모름'으로 둔다
        v = look_at(x, F, trs, STALE)
        if v.get('stuck') and x.get('verify'):
            stuck[str(x.get('id'))] = False
        x['checks'] = [{k: r.get(k) for k in ('text', 'ok', 'now', 'asof')} for r in v['rows']]
        left = [r for r in v['rows'] if r.get('ok') is not True]
        told = x.get('fire_id') and not x.get('told_hold') and (LOG_ is None or x['fire_id'] in TOLD)   # 이미 매매 글이 나갔고 거두지도 않은 장은 다시 물을 것 없음. 못 나갔거나 '확인되면 다시 알려 드립니다'라고 한 장은 물음(12/22 페이블)
        if any(r.get('hand') for r in left) and all(r.get('hand') or str(r.get('text')).startswith('풀림 조건') and '코드가 잴 수 없' in str(r.get('now')) for r in left) and not told:
            hand_ask.add(str(x.get('id')))
            x['hand_ask'] = today
        else:
            x.pop('hand_ask', None)
        x.pop('stuck', None)
        if v.get('stuck') and x.get('verify'):
            x['stuck'] = v['stuck']
        return v

        rl = None
        if st not in ('해제', '만료', '대체됨', '닫음'):
            g = CC.est_log(x, F)   # 대세로 쉬거나 시세가 묵은 날에도 수집마다 적음 — 빠진 날을 건너 '이어진 두 번'이 되지 않게(12/22 아스트라 13차)
            x.pop('est_log', None) if g is None else x.update(est_log=g)
        if st in ('대기', GATED, '발동', AG.NEED):
            see_release(x, F)
            rl = CC.released(x, F)
        if st in ('발동', AG.NEED):   # 12/22 울린 뒤에도 회차마다 약속을 다시 확인 — 풀리면 되돌리고, 모르면 할 일로 말하지 않음
            v = look(x)
            if OPEN and x.get('fire_id') and v['ok'] is None and v.get('late'):   # 새 종가를 기다리는 중 — 울린 기록은 그대로, 다시 알림만 쉼
                x['checked'], x['recheck'] = B.stamp(t), '새 종가나 다음 이익 추정 수집을 기다리는 중'
                return
            x.pop('recheck', None)
            if v['ok'] is False:
                if x.get('fire_id') and (LOG_ is None or x['fire_id'] in TOLD):
                    cooled.append((x, v))   # 진짜로 알렸던 것만 '풀렸음'을 한 번 알림 — '봤음'을 눌렀어도(보고 아직 안 했을 수 있음)
                x.update(state='대기', cooled_at=B.stamp(t), cooled_why='; '.join(v['left'])[:300], unfired=x.get('fired_at'))
                for k in ('fired_at', 'fired_value', 'check_why', 'verified', 'fire_id', 'hold_sig', 'repeated', 'acked', 'told_hold'):
                    x.pop(k, None)
                st = '대기'
            elif v['ok'] is None or not OPEN or not x.get('verified'):
                if st == '발동' and x.get('fire_id') and (LOG_ is None or x['fire_id'] in TOLD) and OPEN and not B.acked(x, ack):
                    unsure.append((x, v))
                    x['told_hold'] = B.alert_id('trigger', tid, f"hold:{x.get('fire_n')}:{today}")   # '확인되면 다시 알려 드립니다'라고 했으니 다시 맞으면 새로 알림
                x['state'] = AG.NEED
                x['check_why'] = check_why(v)
                st = AG.NEED
            if st == AG.NEED:
                if not px_stale(x.get('target'), q, t.date()):
                    x['measure'] = measure(x.get('cond'), x.get('target'), q) or x.get('measure')
                x['checked'], x['stage'], x['say_now'] = B.stamp(t), 'watch', x['check_why']
                if v['ok'] is None and not v.get('late') and any(r['ok'] is None and not CC._free(r) for r in v['rows']):
                    blind.append(tid)
                if not (v['ok'] is True and OPEN):
                    return
                if LOG_ is None and x.get('told_hold'):   # 보낸 기록을 이번에 못 읽음 — '다시 알려 드립니다'라고 했는지 모르니 다음 회차에 정함
                    return
                if x.get('fire_id') and (not x.get('told_hold') or x['told_hold'] is not True and x['told_hold'] not in SENT or B.acked(x, ack)):   # 그 안내가 실제로 나간 적이 없으면(자료를 한 번 못 읽은 것) 새 번호로 또 말하지 않음. 이미 알린 할 일이 다시 확인됨 — 새로 알리지 않고 이어 감(같은 말을 두 번 하지 않게)
                    x['state'] = st = '발동'
                    x.pop('told_hold', None)
                    x.pop('check_why', None)
                else:
                    x['state'] = st = '대기'   # 이제 다 확인됨 — 아래에서 정식으로 발동
                    for k in ('told_hold', 'fire_id', 'repeated', 'acked'):
                        x.pop(k, None)
        if st in ('대기', GATED):   # 대세로 쉬는 동안에도 풀림은 봄(12/22 네온 7차). 확정 자료로만 — 장중에 잠깐 닿은 것으로 손절 선이 사라지지 않게
            x.pop('hand_rel', None)
            if rl and rl['ok'] is True and CC.HAND and not CC.expired(x, F) and (CC.released(x, F, sure=True) or {}).get('ok') is not True:
                x['hand_rel'] = today   # 닫지 않고 기다림. verify의 풀림 줄이 '아님'이라 그 사이 매매 글은 나가지 않음
                hand_rel.add(tid)
            elif rl and rl['ok'] is True and not CC.expired(x, F):
                x.update(state='해제', closed_at=B.stamp(t), closed_why=str(rl.get('now') or '')[:200])
                return
        if st in ('대기', GATED, '발동'):   # 12/18 JUDGE 17절 — 대세와 어긋난 트리거는 쉬게(알림 없음), 닿으면 재료 큐에만
            g = gate_ok(x, STANCE)
            if g is False:
                if st == '발동':   # 12/18 수신기 판정 0943-0950 ③ — 이미 발동한 것도 문 밖이면 쉼(다시 알림 멈춤, 발동 기록은 gated_from에)
                    x['gated_from'] = {'state': '발동', 'fired_at': x.get('fired_at'), 'at': B.stamp(t)}
                if st in ('대기', '발동'):
                    x.update(state=GATED, gate_why=f"지금 대세 {STANCE.get('direction')}({STANCE.get('day')}) — 이 트리거는 {', '.join(map(str, gate_list(x)))}에서만")
                hit_g, now_g = check(x.get('cond'), x.get('target'), q)
                if hit_g and x.get('gate_hit_day') != today:
                    x['gate_hit_day'] = today
                    if not dry:
                        B.append_jsonl(os.path.join(L, 'wealth', 'stance', 'queue.jsonl'),
                                       {'at': B.stamp(t), 'trigger': tid, 'target': x.get('target'), 'now': now_g,
                                        'stance': STANCE.get('direction'), 'gate': gate_list(x)})
                    gated.append(tid)
                return
            if st == GATED:
                x['state'] = st = '대기'
                x.pop('gate_why', None)
        if st == '대기':
            if set(CC.accounts_of(x)) & STALE_:
                x['port_stale'] = PORT_NOTE
            else:
                x.pop('port_stale', None)
            if CC.expired(x, F):
                x.update(state='만료', closed_at=B.stamp(t))
                return
            sd_ = px_stale(x.get('target'), q, t.date())
            if sd_:
                x['stale_px'] = sd_
                x['checked'] = B.stamp(t)
                stale.append(tid)
                return   # 묵은 시세로 발동·가까워짐을 판정하지 않는다(경보는 아래 한 번)
            x.pop('stale_px', None)
            v = look(x)
            now_s = ' · '.join(str(r['now']) for r in v['rows'][:len(x.get('verify') or [])] if r.get('now'))[:160]
            line, line_s = check(x.get('cond'), x.get('target'), q)   # 화면용 선 — 알림을 정하지 않음
            now_s = now_s or line_s
            hit = v['ok'] is True or (v['ok'] is None and (bool(line) or closes_met(x, v)))
            if v['ok'] is None and not v.get('late') and not hit and x.get('verify') and not any(r['ok'] is False for r in v['rows']):
                blind.append(tid)
            m = measure(x.get('cond'), x.get('target'), q)
            x['measure'] = m
            x['distance'] = m.get('dist_pct') if m.get('kind') == 'price' else None
            x['checked'] = B.stamp(t)
            st_, d_ = stage_of(x, m)
            x['stage'], x['say_now'] = st_, say_of(x, m, st_, d_)
            if not hit:
                # 12/15 석스님 "텔레그램 알림은 미리 주지 말고 기준선에 오면 연락" — 가까워짐은 화면 표시(near_at)만, 알림 줄·편지 없음
                if is_near(m):
                    if x.get('near_day') != today:
                        x['near_day'] = today
                        near.append(tid)
                    x['near_at'] = x.get('near_at') or B.stamp(t)
                elif x.get('near_at') and (m.get('dist_pct') is None or abs(m['dist_pct']) >= FAR_PCT):
                    x.pop('near_at', None)
                return
            alt_ = [z for r in v['rows'] if r['ok'] is None for z in CC._unk(r)]
            if v['ok'] is None and alt_ and all(CC.ALT_WAIT in str(z['now']) for z in alt_):   # 둘째 원천의 종가만 기다림(아침 8시쯤) — 곧 가려지니 '아직 사고팔지 마세요'를 먼저 보내지 않음. 늦으면 ALT_MISS가 되어 알림
                x['say_now'] = check_why(v)
                return
            fire_n = int(x.get('fire_n') or 0) + 1   # 울림 번호 — 풀렸다 다시 맞으면 새 번호라 새 알림(12/22, 전에는 같은 id라 조용히 버려짐)
            x.update(state='발동', fired_at=B.stamp(t), fired_value=now_s)
            rid = B.alert_id('trigger', tid, f"fire:{fire_n}:{sess_of(x, F)}:{CC.act_sig(x)}")   # 할 일이 바뀌면 다른 알림
            lv = {'high': 'strong'}.get(x.get('level'), x.get('level') or 'strong')
            rec = {'id': rid, 'at': B.stamp(t), 'send_at': B.stamp(t), 'src': 'trigger_watch', 'kind': 'trigger', 'target': f'trig:{tid}',
                   'trigger': tid, 'name': str(x.get('target') or ''), 'level': lv, 'loud': lv == 'strong', 'title': f'걸어 둔 트리거 발동 — {x.get("target")}',
                   'push': T.text(f'{x.get("target")} {now_s} — 미리 걸어 둔 조건에 닿음', x.get('basis') or '',
                                  '', '{do}', x.get('if_not') or '정해 둔 행동을 미루면 그 구간의 기회·방어를 놓친다'),
                   'url': f'/wealth/#trigger={tid}'}
            fs = fire_stage(x, m, F)
            if fs is None and v['ok'] is True:   # 지나친 때의 말이 따로 있는데 지나쳤는지 못 잼
                v = {**v, 'ok': None, 'late': False, 'left': ['선을 얼마나 지나쳤는지 — 시세가 모자라 못 잼'], 'safe': ['선을 얼마나 지나쳤는지 — 시세가 모자라 못 잼']}
                blind.append(tid)
            st2, d2, ms = fs or ('hit', 0.0, m)   # 발동 = 닿음(지표·EPS 조건 포함)
            if v['ok'] is not True or not OPEN:   # 확인 안 된 닿음 — 중립 문구로 한 번만, 매수·매도 문구는 held 칸에
                x.update(state=AG.NEED, stage='watch', check_why=check_why(v))
                x['say_now'] = x['check_why']
                rec['push'] = rec['push'].replace('{do}', x.get('action') or '')
                rec['tg'] = fire_tg(x, m, now_s, ma_rec(MAL, x))
                rec['left'] = v.get('safe') or []
                if tid in stuck:   # '확인이 끝나면 다시 알려 드립니다'를 지킬 수 없음 — 휴대폰 대신 판단 쪽에
                    stuck[tid] = True
                elif x.get('level') != 'low' and not dry:
                    B.queue_alert(L, {**AG.neutral(rec), 'id': B.alert_id('trigger', tid, f'need:{today}')})   # 진짜 울림과 다른 번호
                need.append(tid)
                return
            x['fire_n'], x['unsent'] = fire_n, False   # 나간 것이 보이면 지움 — 울린 직후 서버가 며칠 멈춰도 못 나간 것을 앎

