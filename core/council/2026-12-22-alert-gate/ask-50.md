저장소를 뒤지거나 명령을 돌리지 말고 아래 글만 읽고 답한다. 한국어로만. 코드를 손으로 따라가라.
너는 독립 검증자(아스트라)다. 매수·매도 휴대폰 알림의 문을 다시 열어도 되는지 정하는 검토다. 실수가 나면 이미 사고판 뒤라 되돌릴 수 없다. 편들지 말고 흠을 찾아라.

[배경] 트리거 한 장에는 약속(verify, 모두 맞아야 울림)과 풀림(release_verify, 판단 뒤 한 번이라도 닿으면 그 장은 닫히고 매수·매도 글을 멈춤)이 있다. 잰 값은 맞음(True)·아님(False)·모름(None)이고, 하나라도 모름이면 '아직 사고팔지 마세요'만 나간다. 종가는 확정된 것만 쓴다. 이익 추정(rev·eps)은 하루에 한 번쯤 수집하고, 하루 틀린 값이 들어올 수 있어 이틀 확인을 한다(est_log = 수집 날짜별 맞음·아님·못 잼(None)).

[이번 판의 큰 바뀜 — 모양을 좁힘]
앞 판들의 '꼭'은 모두 이동평균·고점·비중·지수·이익 추정·지나친 때의 말에서 나왔다. 보정식을 더 붙이는 대신, 코드가 스스로 매매 글을 내거나 장을 닫을 수 있는 조건을 아래로 좁혔다(by_hand).
- 허용된 모양: 미국 종목·ETF·^VIX의 확정 종가를 정한 가격과 견주기(연속일·since·until 가능), 보유 확인(held·not_held), 발표 확인(released), 대세(stance), 발표 기관이 하나뿐인 지표(금리·하이일드 가산금리·공포탐욕·신용잔고), 이것들의 any·all.
- 그 밖(ma·from_high·roll_high·weight·rev·eps·human·a50·지수·국내 종목)이 약속·풀림·화면용 선 어디에든 하나라도 있거나, 화면용 선을 못 읽으면 verify에 '협의체가 직접 확인'(모름) 줄이 늘 붙는다. 그래서 매매 글이 나갈 길이 없고, 나머지가 다 맞으면 '아직 사고팔지 마세요'와 협의체 일감이 나간다. 그런 풀림만으로는 장을 닫지 않고 협의체 일감(hand_rel)으로 넘긴다.
- 허용된 종가는 두 원천이 같은 답일 때만 그 답(_two). 답을 정한 날(마지막 days일, 풀림을 되짚는 날 포함)마다 둘째 종가가 꼭 있어야 한다. 분할 전 날은 비율로 나눠 견준다. 둘째 원천을 못 읽으면 모두 모름.
- ^GSPC 종가는 대세 무효선에만 쓰이고, SPY 등락 ±0.5%까지 모두 '안 닿음'일 때만 통과(가까우면 모름).
- 지나친 때의 말(say.past)이 있는 장은 첫 원천·둘째 원천의 확정 종가와 지금 값이 모두 같은 쪽일 때만 글을 내고, 하나라도 다르면 '아직 사고팔지 마세요'.
- 마지막 거래일의 둘째 종가가 아직이면(보통 한국 08:40 전) 조용히 기다리고, 마감 8시간 뒤에도 없으면 '빠짐' → '아직 사고팔지 마세요'나 자료 빔 일감. 기한은 미국 장이면 다음 날 밤 10시까지.
- 시험 953개(앞의 모든 장면을 두 원천이 같은 세상에서 다시 돌린 것 포함)와 다른 시험 모두 통과.
[이미 정한 선] 발표 기관이 하나뿐인 값, ^VIX의 CBOE 공식값, 석스님이 올린 보유, 분할 비율·날짜, 발표 날짜, 협의체가 정한 대세와 그 무효선의 50일선 위 비율은 그 값을 믿는다. 흠으로 적으려면 '켠 뒤'에 적는다.

[물음]
허용된 모양의 장에서만 따져라. 가. fixed n=1: 허용된 모양이 아닌 장이 매매 글을 내거나 닫힐 길이 정말 없나, n=2: 허용된 모양의 장에서 틀린 종가 하나로 매매 글이 나가거나 말없이 닫히나, n=3: 지나친 때의 말. 나. 새로 만든 구멍이 있나. 다. 켜도 되나(예/아니오). '아니오'는 이것만: 고장 없이, 또는 틀린 자료 하나로 (1) 틀린 매수·매도 글이 나가거나 (2) 꼭 가야 할 글을 아무 말 없이 영영 잃는 것. 늦는 것, 협의체·확인 일감으로 넘어가는 것, 고장이 둘 넘게 겹쳐야 하는 것은 '켠 뒤'.

[출력] JSON 하나만: {"answer":"예|아니오","fixed":[{"n":1,"ok":true,"why":"…"},{"n":2,"ok":true,"why":"…"}],"must":[{"where":"함수·줄","scene":"수집·종가 차례를 구체로","result":"…","fix":"…"}],"later":[{"where":"…","what":"…"}],"unsure":["이 재료만으로 확인하지 못한 것"]}

===== JUDGE.md 9절 관련 줄 =====
- **코드가 스스로 매매 글을 내는 장은 이 모양뿐(12/23 — 아스트라·페이블 검증 뒤 정한 선)**: 약속·풀림·화면용 선의 가격 조건이 모두 **미국 종목·ETF·^VIX의 확정 종가를 정한 가격과 견주는 것**(연속일 가능)이고, 그 밖에는 보유 확인·발표 확인·대세·발표 기관이 하나뿐인 지표(금리·신용 가산금리·공포탐욕·신용잔고)만 든 장. 종가는 공동 시세 풀과 둘째 원천(미국 = 알파카, 없는 날만 키움 · ^VIX = CBOE 공식)이 선의 같은 쪽일 때만 맞음·아님이고, 답을 정한 날마다(풀림을 되짚는 날도) 둘째 종가가 있어야 한다. 아직이면 조용히 기다렸다가 아침 8시 40분 전후에 낸다. 해제도 같다.
- **이동평균·1년 고점·최고 종가 돌파·비중·지수·국내 종목·이익 추정이 하나라도 든 장은 협의체가 낸다**: 틀린 자료 하나로 답이 바뀔 수 있어 코드는 매매 글을 내지도, 그 조건만으로 닫지도 않는다. 다 맞으면(`hand_ask`) 또는 풀림에 닿으면(`hand_rel`) 휴대폰엔 '아직 사고팔지 마세요'만 가고 서버가 B 일감 `wealth-협의체확인-<날짜>`를 만든다. 협의체(Fable 최종, 아스트라 필수)가 다른 원천으로 다시 셈해, 풀림이 진짜면 '해제', 약속이 맞으면 '대체됨'으로 닫고 새 판단을 낸다. 어긋나면 `hand_note`에 이유 한 줄. **새 장은 되도록 정한 가격의 종가로 건다** — 이동평균이 기준이면 그날 선의 값을 가격으로 적고, 주간 점검 때 고쳐 적는다. 지나친 때의 말(`say.past`)이 있는 장은 두 종가와 지금 값이 모두 같은 쪽일 때만 글이 나간다.

===== from_cond()·leaves() =====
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
    try:
        if ty == 'all':
            sub = [from_cond(x, target) for x in c['conds']]
            return None if not sub or None in sub else {'type': 'all', 'of': sub}
        if str(k) in ('fg', 'a50', 'margin_dd'):
            return {'type': 'ind', 'series': k, 'op': c.get('op', '>='), 'value': c['value']}
        if str(k) == 'vix':
            return {'type': 'close', 'ticker': '^VIX', 'op': c.get('op', '>='), 'value': c['value']}
        if ty == 'price_above':
            return {'type': 'close', 'ticker': k, 'op': '>=', 'value': c['value']}
        if ty == 'price_below':
            return {'type': 'close', 'ticker': k, 'op': '<=', 'value': c['value']}
        if ty == 'price_range':
            return {'type': 'all', 'of': [{'type': 'close', 'ticker': k, 'op': '>=', 'value': c['lo']}, {'type': 'close', 'ticker': k, 'op': '<=', 'value': c['hi']}]}
        if ty == 'ma_gap':
            return {'type': 'ma', 'ticker': k, 'ma': c.get('ma', 200), 'op': c.get('op', '>='), 'pct': c['value']}
        if ty == 'from_high':
            return {'type': 'from_high', 'ticker': k, 'pct': c['value']}
        if ty == 'eps_cut':
            return {'type': 'eps', 'ticker': k, 'days': 30, 'op': '<=', 'value': -abs(float(c['value'])), 'period': c.get('period') or '0y', 'any_period': not c.get('period')}
    except (KeyError, TypeError, ValueError):
        pass
    return None



===== alt_closes()~closes() =====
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


SPY_GAP = .005   # SPY와 S&P500의 하루 등락 차이(배당락일 0.3%쯤)보다 넉넉하게 — 선에서 이보다 가까우면 SPY로는 못 가림


def _seen(F, k, rows, gap=0.0):
    """둘째 원천의 종가를 첫 원천과 같은 기준으로 {날짜: 값} — 분할 전 날은 분할 비율로 나눔. ^GSPC는 앞날 종가 × SPY 등락 × (1+gap)."""
    A = F['alt'].get(k) or {}
    if k == '^GSPC' and not A:
        spy = _seen(F, 'SPY', F['bars'].get('SPY') or [(d, 1, None) for d in sorted(F['alt'].get('SPY') or {})])
        return {b[0]: a[1] * spy[b[0]] / spy[a[0]] * (1 + gap) for a, b in zip(rows, rows[1:]) if a[1] and spy.get(a[0]) and spy.get(b[0])}
    out, f = {}, 1.0
    for d, _, sp in reversed(rows):
        if A.get(d):
            out[d] = A[d] / f
        if sp not in (None, 0, 1):
            f *= sp
    return out


def by_hand(v, F):
    """코드가 매매 글을 내거나 장을 닫을 만큼 믿지 못하는 조건인가 — 이런 조건이 하나라도 든 장은 협의체가 확인해 새 판단으로 냄(12/23 아스트라 21차 뒤 정한 선).
    코드가 직접 정하는 것은 미국 종목·ETF·^VIX의 확정 종가를 정한 가격과 견주는 것(두 원천 같은 답)과 보유 확인, 발표 확인, 발표 기관이 하나뿐인 지표, 대세뿐."""
    ty, k = v.get('type'), str(v.get('ticker') or '')
    if ty == 'close':
        return F['market'].get(k, 'us') != 'us' or k.startswith('^') and k != '^VIX'
    return ty not in ('any', 'all', 'held', 'not_held', 'released', 'stance', 'ind') or ty == 'ind' and v.get('series') == 'a50'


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
            return {**r, 'ok': None, 'now': f"{r['now']} — {k} {_md(miss[-1])} {ALT_WAIT if wait else ALT_MISS}"}
        q = one(v, x, {**G, 'bars': {**F['bars'], k: [(d, A.get(d, c), sp) for d, c, sp in rows]}}, floor)
        if q['ok'] is not r['ok']:
            return {**r, 'ok': None, 'now': f"{r['now']} · 둘째 원천 {q['now']} — {ALT_DIFF}"}
    return r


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



===== one() 앞부분과 종가 =====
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
                          ' / '.join(str(s['now']) for s in sub if s['now'])), 'of': sub}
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

===== released() =====
def released(x, F, sure=False):
    """풀림 조건에 판단 뒤 한 번이라도 닿았나 → 줄(ok True = 풀림) 또는 None(풀림 조건 없음).
    가장 최근 종가만 보면, 닿은 날 자료가 늦었거나 대세로 쉬는 사이 닿았다가 되돌아온 것을 잊고 나중에 울린다(12/22 네온 7차).
    sure = 협의체가 볼 조건(by_hand)이 든 항목을 빼고 봄 — 장을 닫는 것은 코드가 믿고 잴 수 있는 것으로만(12/23 페이블)."""
    items = _rel_items(x)
    if sure:
        items = [v for v in items if not any(by_hand(z, F) for z in leaves([v]))]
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
                        if not all('모자람' in z or '첫 종가를 기다림' in z or z == '조건 모양 틀림' for z in why):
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



===== verify() =====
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
    line = from_cond(x.get('cond'), x.get('target'))   # 화면용 선이 추정인 것도(12/22 페이블)
    if HAND and (any(by_hand(v, F) for k in (items, _rel_items(x), [line] if line else []) for v in leaves(k)) or not line and (x.get('cond') or {}).get('type') not in (None, 'manual')):
        # 이익 추정은 원천이 하나고, 이동평균·고점·비중은 옛 일봉 하나나 여러 종목의 종가에 걸려 있어 틀린 자료 하나로 답이 바뀔 수 있음(12/22~23 아스트라 17~21차)
        # → 이런 장은 코드가 매매 글을 내지 않는다. 나머지가 다 맞으면 협의체에 넘기고, 협의체가 확인해 정한 가격의 새 장·새 판단으로 낸다. 장에 적힌 어떤 표시도 이 줄을 열지 못함
        rows.append({'text': '협의체가 직접 확인', 'ok': None, 'now': EST_ASK, 'asof': None, 'hand': True})
    oks = [r['ok'] for r in rows]
    ok = False if False in oks else True if oks and all(o is True for o in oks) else None
    unk = [r for r in rows if r['ok'] is None]
    late = ok is None and all(any(w in str(z['now']) for w in LATE) for r in unk for z in _unk(r))
    return {'ok': ok, 'late': late, 'stuck': [r['text'] for r in rows if r.get('stuck')], 'rows': rows, 'at': B.stamp(F['t']), 'left': [f"{r['text']} — {r['now']}" for r in rows if r['ok'] is not True],
            'safe': [SAY_LINT if r['text'].startswith('글과 확인') else '사람이 확인할 조건이 남음' if _free(r) else f"{r['text']} — {r['now']}" for r in rows if r['ok'] is not True]}



===== fire_stage() =====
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
        if not m3 or len(side) != 1:
            return None
    if past:
        return past[0]
    if not got and rest_at(x, 'past') and (x.get('cond') or {}).get('type') in ('price_above', 'price_below', 'price_range', 'ma_gap', 'from_high'):
        return None
    return next((s for s in got if s[0] == 'hit'), ('hit', 0.0, m or m2))



===== look()와 step()의 대기 처리 =====
    def look(x):   # 12/22 — 약속 전부 확인. 문이 닫혀 있으면 다 맞아도 '모름'으로 둔다
        v = look_at(x, F, trs, STALE)
        if v.get('stuck') and x.get('verify'):
            stuck[str(x.get('id'))] = False
        x['checks'] = [{k: r.get(k) for k in ('text', 'ok', 'now', 'asof')} for r in v['rows']]
        left = [r for r in v['rows'] if r.get('ok') is not True]
        told = x.get('fire_id') and not x.get('told_hold') and (LOG_ is None or x['fire_id'] in TOLD)   # 이미 매매 글이 나갔고 거두지도 않은 장은 다시 물을 것 없음. 못 나갔거나 '확인되면 다시 알려 드립니다'라고 한 장은 물음(12/22 페이블)
        if left and all(r.get('hand') for r in left) and not told:
            hand_ask.add(str(x.get('id')))
            x['hand_ask'] = today
        else:
            x.pop('hand_ask', None)
        x.pop('stuck', None)
        if v.get('stuck') and x.get('verify'):
            x['stuck'] = v['stuck']
        return v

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

