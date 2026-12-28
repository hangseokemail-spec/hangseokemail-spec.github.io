#!/usr/bin/env python3
"""자산관리사 꼭지·바닥·내 종목 신호 (2판 ②, JUDGE.md 6절 그대로 — 서버 코드, 토큰 0).

석스님 12/10: "겁내지 말고 사세요.. 너무 취하지 말고 파세요.. 이 둘이 제일 중요" · "특히 고점에 대한 변곡점 신호가 오면 강하게 알림".

  python3 core/wealth/turn_alert.py run --ledger <seoks-ledger> [--hub <허브>] [--send-at 08:00] [--dry]
      화~토 07:55(Picker 07:45·시장 폭 07:50 뒤) — 신호 계산 → 상한·쉼 거름 → 장부 wealth/alerts.jsonl에 줄(send_at 08:00, push.py가 보냄)
      울릴 때마다 장부 wealth/turn/log.jsonl(신호·점수·보낸 등급·그림자 여부·못 보낸 까닭), 켜짐·꺼짐 상태 wealth/turn/state.json.
      종목 강(P+F2)은 표결 요청: 장부 wealth/turn/vote_req/<id>.json(티커) + 공개 B inbox 일감(본문엔 '보유 종목 1개'만).

신호(문턱 기본값은 아래 TH, 과거 재생 turn_backtest.py가 장부 wealth/turn/thresholds.json에 쓰면 그 값이 이김):
  바닥 중 '팔지 마세요'   = 공포: S&P500 50일선 위 비율 ≤ 20% 또는 VIX ≥ 30 (꺼짐: 50일선 위 ≥ 30% 이고 VIX ≤ 24)
  바닥 강 '사세요'        = 최근 15거래일 안 공포 + 돌아섬(FTD 근사 · FTD 뒤 3일 안 SPY 50일선 회복 · VIX 20일 정점에서 25% 꺾임 중 need개)
  꼭지 중 '더 사지 마세요' = Picker 꼭지 점수 ≥ 60(위험·심각) (꺼짐 < 50)
  꼭지 강 '넘은 몫만 덜어 지수 ETF로' = 꼭지 중 + 갖고 있는 축 ETF 200일선 이격 과열(반도체 +40%·AI +20%·보안 +25%, 꺼짐 −10%p)
                                       — 2027-01-10까지 그림자(기록만, 1월 과거 재생으로 문턱 확정)
  내 종목 중 '추가 매수 멈춤 + 부검 3문' = 가격만(50일선 이탈·자기 평균 낙폭의 k배·52주 신저 — 경기형 k 2.5, 복리형 k 2.0)
  내 종목 강(P+F2) = 가격 + 숫자(EPS 추정 30일 하향 — 경기형 −5%·복리형 −3% / 그 축 논리 카드 닿음) → 강 + 종목 표결 일감
상한: 강 하루 1·주 3, 같은 대상 10거래일 쉼, 종목 경보 월 4. 약정은 휴대폰으로 보내지 않음(pledges.py).
"""
import argparse, datetime as dt, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wbase as B  # noqa: E402
import ma_levels as MA  # noqa: E402

TH = {
    'fear_a50_on': 20.0, 'fear_vix_on': 30.0, 'fear_a50_off': 30.0, 'fear_vix_off': 24.0,
    'turn_window': 15, 'turn_need': 3, 'ftd_gain': 1.25, 'ftd_min_day': 4, 'rec50_days': 3, 'vix_off_peak': 0.25,
    'top_on': 60, 'top_off': 50,
    'gap200': {'semi': 40.0, 'ai': 20.0, 'cyber': 25.0}, 'gap200_off': 10.0,
    'axis_etf': {'semi': 'SMH', 'ai': 'QQQ', 'cyber': 'CIBR'},
    'dd_k': {'cyc': 2.5, 'comp': 2.0}, 'eps_cut': {'cyc': -5.0, 'comp': -3.0},
    'shadow_top_until': '2027-01-10',
    'cap_strong_day': 1, 'cap_strong_week': 3, 'rest_days': 10, 'cap_stock_month': 4,
}
AXIS_KO = {'ai': 'AI·빅테크', 'semi': '반도체', 'cyber': '사이버보안', 'other': '그 밖'}
AUTOPSY = '① 산 이유가 아직 맞나 ② 오늘 처음 본다면 이 가격에 사겠나 ③ 이 돈을 지수 ETF에 두면 더 나은가'


def thresholds(L):
    t = json.loads(json.dumps(TH))
    j = B.load(os.path.join(L, 'wealth', 'turn', 'thresholds.json'), {}) or {}
    for k, v in (j.get('th') or {}).items():
        if k in t and isinstance(t[k], dict) and isinstance(v, dict):
            t[k].update(v)   # 축별 병합(일부 축만 덮어도 나머지 기본값 유지)
        elif k in t:
            t[k] = v
    t['_stats'] = j.get('stats') or {}
    return t


# ───────────── 계산 도우미(일봉 [{date, close, volume…}]) ─────────────
def sma(xs, n):
    return sum(xs[-n:]) / n if len(xs) >= n else None


def valid(bars):
    """종가 있는 봉만, 날짜 순 — 종가·거래량을 같은 목록에서 읽게(검토 12/10)."""
    return sorted((b for b in bars or [] if b.get('close') is not None), key=lambda b: b.get('date') or '')


def closes(bars):
    return [float(b['close']) for b in valid(bars)]


def ftd(bars, th):
    """FTD 근사 — 최근 저점 뒤 4번째 거래일 이후 +1.25% 넘게 오르고 거래량이 전날보다 많은 날. → 그날 인덱스(최근 10일 안) 또는 None."""
    bars = valid(bars)
    c = closes(bars)
    if len(c) < 30:
        return None
    n = len(c)
    lo = min(range(n - 25, n), key=lambda i: c[i])
    for i in range(n - 1, max(n - 11, 0), -1):
        if i - lo < th['ftd_min_day'] - 1 or c[i - 1] <= 0:
            continue
        g = (c[i] / c[i - 1] - 1) * 100
        v, pv = bars[i].get('volume'), bars[i - 1].get('volume')
        if g >= th['ftd_gain'] and v and pv and v > pv:
            return i
    return None


def market_state(inp, th):
    """inp: {a50, vix, vix_hist[20], spy_bars, top_score, top_band, fg, pc} → 바닥·꼭지 원재료."""
    a50, vix = inp.get('a50'), inp.get('vix')
    fear_on = (a50 is not None and a50 <= th['fear_a50_on']) or (vix is not None and vix >= th['fear_vix_on'])
    # 꺼짐은 값이 있을 때만(결측 날에 켜진 신호가 풀렸다 다시 울리지 않게 — 검토 12/10)
    fear_off = (a50 is not None or vix is not None) and (a50 is None or a50 >= th['fear_a50_off']) and (vix is None or vix <= th['fear_vix_off'])
    bars = valid(inp.get('spy_bars'))
    c = closes(bars)
    f = ftd(bars, th)
    rec50 = False
    if f is not None:
        for i in range(max(f, 1), min(f + th['rec50_days'] + 1, len(c))):
            m, pm = sma(c[:i + 1], 50), sma(c[:i], 50)
            if m and pm and c[i] > m and c[i - 1] <= pm:   # 아래에서 위로 실제 돌파
                rec50 = True
    vh = [x for x in (inp.get('vix_hist') or []) if x]
    vix_off = bool(vh and vix and vix <= max(vh) * (1 - th['vix_off_peak']))
    turn_parts = {'FTD 근사': f is not None, 'SPY 50일선 회복': rec50, 'VIX 정점에서 25% 꺾임': vix_off}
    return {'a50': a50, 'vix': vix, 'fear_on': fear_on, 'fear_off': fear_off, 'turn_parts': turn_parts, 'has_spy': len(c) >= 60,
            'turn_n': sum(turn_parts.values()), 'top_score': inp.get('top_score'), 'top_band': inp.get('top_band'),
            'fg': inp.get('fg'), 'pc': inp.get('pc')}


def stock_state(bars, style, eps_chg, axis_broken, th):
    """보유 종목 하나 → {'price': [까닭…], 'fund': [까닭…]}."""
    c = closes(bars)
    out = {'price': [], 'fund': [], 'known': len(c) >= 60, 'below50': False}
    if len(c) >= 60:
        m50 = [sma(c[:i + 1], 50) for i in range(len(c) - 6, len(c))]
        out['below50'] = bool(m50[-1] and c[-1] < m50[-1])
        if m50[-1] and c[-1] < m50[-1] and any(m and c[-6 + k] >= m for k, m in enumerate(m50[:-1])):
            out['price'].append('50일선 아래로 내려옴')
        w = c[-252:]
        dd_now = (c[-1] / max(w) - 1) * 100
        dds, hi = [], None
        for x in c[-504:]:
            hi = x if hi is None or x > hi else hi
            dds.append((x / hi - 1) * 100)
        avg = sum(dds) / len(dds) if dds else 0
        k = th['dd_k'].get(style, 2.0)
        if avg < -1 and dd_now <= avg * k:
            out['price'].append(f'1년 고점보다 {abs(dd_now):.0f}% 아래 — 자기 평균 낙폭({abs(avg):.0f}%)의 {k:g}배를 넘음')
        if len(w) >= 252 and c[-1] < min(w[:-1]):
            out['price'].append('52주 신저가')
    if eps_chg is not None and eps_chg <= th['eps_cut'].get(style, -3.0):
        out['fund'].append(f'EPS 추정치가 30일 새 {eps_chg:.1f}% 내려감')
    if axis_broken:
        out['fund'].append('이 축 논리 카드의 깨짐 조건에 닿음')
    return out


# ───────────── 상한·쉼 ─────────────
def cap_check(st, kind, target, level, today, th):
    """→ (보내도 됨, 못 보낸 까닭). st['sent']=[{day, level, kind, target}] 실제로 보낸 것만."""
    sent = st.get('sent') or []
    if kind == 'pledge':
        return True, ''
    same = [s for s in sent if s['target'] == target]
    if same:
        last = dt.date.fromisoformat(max(s['day'] for s in same))
        if B.trading_days_between(last, today) < th['rest_days']:
            return False, f'같은 대상 {th["rest_days"]}거래일 쉼'
    if level == 'strong':
        if sum(1 for s in sent if s['level'] == 'strong' and s['day'] == today.isoformat()) >= th['cap_strong_day']:
            return False, '강 하루 1통'
        wk = today - dt.timedelta(days=today.weekday())
        if sum(1 for s in sent if s['level'] == 'strong' and s['day'] >= wk.isoformat()) >= th['cap_strong_week']:
            return False, '강 주 3통'
    if kind == 'stock':
        if sum(1 for s in sent if s['kind'] == 'stock' and s['day'][:7] == today.isoformat()[:7]) >= th['cap_stock_month']:
            return False, '종목 경보 월 4회'
    return True, ''


# ───────────── 문구(무엇·왜 지금·과거·행동·안 하면) ─────────────
def text(what, why, past, act, ifnot):
    return ' · '.join(x for x in (what, f'왜 지금: {why}' if why else '', f'과거: {past}' if past else '',
                                   f'할 일: {act}' if act else '', f'안 하면: {ifnot}' if ifnot else '') if x)


def past_line(th, key, fallback):
    s = (th.get('_stats') or {}).get(key)
    return s.get('line') if isinstance(s, dict) and s.get('line') else fallback


def turn_stats_line(hub, band):
    j = B.load(os.path.join(hub, 'chart', 'data', 'turn_stats.json'), {}) or {}
    s = ((j.get('top') or {}).get(band) or {})
    if not s.get('n'):
        return ''
    return (f'꼭지 점수 \'{band}\'였던 {s["n"]}번(2006~), 20일 뒤 오른 때 {s["up20"]:.0f}%·평균 {s["avg20"]:+.1f}% — '
            f'다만 5% 넘게 흔들린 때 {s["dd5"]:.0f}%(평소 {j.get("all", {}).get("dd5", 0):.0f}%)')


# ───────────── 한 회차 ─────────────
def ma_expect(t, today):
    """그 종목 시장의 마지막 거래일(공동 시세 풀 달력) — 못 구하면 None(문구는 '기준일 확인 못 함')."""
    try:
        sys.path.insert(0, os.path.join(B.HUB, 'core', 'data'))
        import prices as P
        k = t + '.KS' if MA.KR6.match(str(t).upper()) else t
        return P.expected_date(k)
    except Exception:  # noqa: BLE001
        return None


def evaluate(inp, held, st, th, today, hub=B.HUB, names=None):
    """순수 계산 — inp(시장), held{티커: {axes, accts, style, bars, eps_chg, axis_broken}}, st(상태) → 울림 목록.
    상태 st는 제자리에서 고친다(켜짐·꺼짐)."""
    names = names or {}
    sig = st.setdefault('sig', {})
    rings = []
    M = market_state(inp, th)
    d = today.isoformat()

    def flip(key, on, off):
        """켜짐(조건)과 보냄(fired)을 나눔 — 켜졌는데 아직 못 보낸 신호는 다음 회차에 다시 심사(상한·그림자에 막혀도 안 잃음).
        여기서는 fired를 미리 True로 두고, run()이 못 보낸 것을 되돌린다(검토 12/10 gpt·gemini)."""
        s = sig.setdefault(key, {'on': False})
        if not s['on'] and on:
            s.update(on=True, since=d, fired=False, logged=False)
        elif s['on'] and off:
            s.update(on=False, off_at=d, fired=False, logged=False)
        s['seen'] = d
        fire = s['on'] and not s.get('fired')
        if fire:
            s['fired'] = True
        return fire, s['on']

    # 바닥
    new_fear, fear = flip('bottom_fear', M['fear_on'], M['fear_off'])
    if M['fear_on']:   # 진입 문턱을 실제로 넘은 날만(꺼짐 문턱 사이에 머문 날은 아님)
        sig['bottom_fear']['last_fear'] = d
    lf = sig.get('bottom_fear', {}).get('last_fear')
    recent = bool(lf and B.trading_days_between(dt.date.fromisoformat(lf), today) <= th['turn_window'])
    new_turn, turn = flip('bottom_turn', recent and M['turn_n'] >= th['turn_need'], not recent)
    why_f = ', '.join(x for x in ((f'50일선 위 종목 {M["a50"]:.0f}%' if M['a50'] is not None else ''),
                                  (f'VIX {M["vix"]:.1f}' if M['vix'] is not None else ''),
                                  (f'공포탐욕 {M["fg"]:.0f}' if M.get('fg') is not None else '')) if x)
    if new_turn:
        rings.append({'sig': 'bottom_turn', 'kind': 'bottom', 'target': 'market:bottom', 'level': 'strong', 'title': '겁내지 말고 사세요 — 바닥에서 반전',
                      'score': {'turn': M['turn_parts'], 'a50': M['a50'], 'vix': M['vix']},
                      'push': text('바닥 신호가 공포에서 반전으로 바뀌었다', ', '.join(k for k, v in M['turn_parts'].items() if v) + f' ({why_f})',
                                   past_line(th, 'bottom_turn', '공포 뒤 반전이 확인됐을 때는 60일 뒤 오른 경우가 많았다(과거 검증 표 참고)'),
                                   '현금 비중이 있는 계좌에서 기준 비중보다 부족한 축부터, 지수 ETF로 나눠 산다(한 번에 다 말고 2~3번)',
                                   '바닥에서 사지 못하면 반등 첫 구간을 놓친다 — 역사적으로 가장 큰 수익이 나는 구간')})
    elif new_fear:
        rings.append({'sig': 'bottom_fear', 'kind': 'bottom', 'target': 'market:fear', 'level': 'mid', 'title': '팔지 마세요 — 시장이 공포 구간',
                      'score': {'a50': M['a50'], 'vix': M['vix'], 'fg': M.get('fg')},
                      'push': text('시장 폭이 크게 위축됐다(공포)', why_f,
                                   past_line(th, 'bottom_fear', '낙폭만 보고 샀을 때는 60일 평균 −1.3% — 그래서 아직 사라고 하지 않는다'),
                                   '파는 것만 멈춘다. 반전 신호(FTD·50일선 회복·VIX 하락 전환)가 오면 다시 알린다',
                                   '공포에 판 물량은 대개 반등할 때 다시 비싸게 산다')})
    # 꼭지
    ts = M.get('top_score')
    new_top, top = flip('top_mid', ts is not None and ts >= th['top_on'], ts is not None and ts < th['top_off'])
    if new_top:
        rings.append({'sig': 'top_mid', 'kind': 'top', 'target': 'market:top', 'level': 'mid', 'title': '더 사지 마세요 — 시장 꼭지 점수 높음',
                      'score': {'top_score': ts, 'band': M.get('top_band')},
                      'push': text(f'Picker 꼭지 점수 {ts}({M.get("top_band") or ""})', '분산일·주도주 약화가 쌓임',
                                   turn_stats_line(hub, M.get('top_band') or '위험'),
                                   '새로 사는 것만 멈춘다. 갖고 있는 것은 그대로(점수대로 줄이면 연수익이 반 토막 났다)',
                                   '고점 근처에서 추격 매수하면 흔들릴 때 타격이 가장 크다')})
    held_axes = {}
    for t, h in held.items():
        for ax in h.get('axes') or []:
            held_axes.setdefault(ax, []).append(t)
    for ax, etf in th['axis_etf'].items():
        g = (inp.get('gap200') or {}).get(ax)
        lim = th['gap200'].get(ax)
        key = f'top_strong:{ax}'
        new, _ = flip(key, top and ax in held_axes and g is not None and lim is not None and g >= lim,
                      (ts is not None and not top) or (g is not None and lim is not None and g < lim - th['gap200_off']))
        if new:
            accts = sorted({a for t in held_axes[ax] for a in held[t].get('accts') or []})
            rings.append({'sig': key, 'kind': 'top', 'target': key, 'level': 'strong', 'shadow': d < th['shadow_top_until'],
                          'title': f'너무 취하지 말고 파세요 — {AXIS_KO[ax]} 과열',
                          'score': {'top_score': ts, 'gap200': g, 'etf': etf},
                          'push': text(f'꼭지 점수 {ts} + {AXIS_KO[ax]} ETF({etf}) 200일선보다 {g:+.0f}%', '시장 고점과 축 과열이 겹침',
                                       turn_stats_line(hub, M.get('top_band') or '위험'),
                                       f'{", ".join(names.get(a, a) for a in accts)}에서 {AXIS_KO[ax]} 비중 가운데 기준 비중을 넘은 만큼만 덜어 지수 ETF로(전부 팔지 않음)',
                                       '축 쏠림 그대로 조정을 맞으면 그 축 낙폭이 포트 낙폭이 된다')})
    # 내 종목
    for t, h in held.items():
        if h.get('cls') == 'etf':
            continue
        S = stock_state(h.get('bars') or [], h.get('style', 'comp'), h.get('eps_chg'), h.get('axis_broken'), th)
        # 12/14 석스님 — '50일선' 글에 그 선의 가격·현재가와의 차이(같은 틀 ma_levels.annotate, 계산은 코드)
        try:   # 설명 숫자가 깨져도 원래 알림은 그대로 보냄(12/14 두 번째 시각)
            _ma = MA.compute(t, h.get('bars') or [], ma_expect(t, today))
            S['price'] = [MA.annotate(x, _ma) for x in S['price']]
        except Exception as e:  # noqa: BLE001
            print(f'이평선 문구 못 붙임: {type(e).__name__}')
        key = f'stock:{t}'
        p_on = bool(S['price'])
        p_off = S['known'] and not S['price'] and not S['below50']   # 50일선 위로 돌아와야 꺼짐, 시세 없으면 그대로
        new_p, _ = flip(key, p_on, p_off)
        new_s, _ = flip(key + ':pf2', p_on and bool(S['fund']), p_off)
        if new_s or new_p:
            strong = bool(new_s)
            style = '경기형' if h.get('style') == 'cyc' else '복리형'
            rings.append({'sig': key + ':pf2' if strong else key, 'also': key if strong and new_p else None,
                          'kind': 'stock', 'target': key + ':pf2' if strong else key, 'level': 'strong' if strong else 'mid', 'ticker': t, 'vote': strong,
                          'title': f'{t} — ' + ('산 이유를 다시 따져 볼 때(가격+숫자)' if strong else '추가 매수 멈춤'),
                          'score': {'price': S['price'], 'fund': S['fund'], 'style': style},
                          'push': text(f'{t}({style}): ' + ', '.join(S['price'] + S['fund']),
                                       '가격과 숫자가 같이 꺾임' if strong else '가격만 꺾임 — 숫자는 아직',
                                       '가격만 꺾인 때 팔면 평균 수익이 낮았다(차트 약세만으로는 근거 없음)' if not strong else '',
                                       ('종목 표결(3명)을 바로 연다 — 결과가 \'보유 안 함\' 2표면 대안과 함께 다시 알린다' if strong
                                        else f'추가 매수만 멈추고 점검 질문 3개: {AUTOPSY}'),
                                       '산 이유가 깨진 종목을 들고 있으면 회복을 기다리는 시간이 길어진다' if strong else '')})
    return rings, M


# ───────────── 입력 모으기(서버) ─────────────
def gather(L, hub, H, today, th=TH):
    sys.path.insert(0, os.path.join(hub, 'core', 'data'))
    inp = {}
    br = B.load(os.path.join(hub, 'core', 'series', 'us_breadth.json'), {}) or {}
    if br.get('data'):
        last = max(br['data'])
        inp['a50'] = ((br['data'][last] or {}).get('spx') or {}).get('a50')
    mt = (B.load(os.path.join(hub, 'chart', 'data', 'market_turn.json'), {}) or {}).get('turn') or {}
    inp['top_score'], inp['top_band'] = mt.get('top_score'), mt.get('top_band')
    se = (B.load(os.path.join(hub, 'core', 'series', 'us_sentiment.json'), {}) or {}).get('data') or {}
    for k in sorted(se, reverse=True):
        if inp.get('fg') is None and se[k].get('fg') is not None:
            inp['fg'] = se[k]['fg']
        if inp.get('pc') is None and (se[k].get('pc') or {}).get('total') is not None:
            inp['pc'] = se[k]['pc']['total']
    bars = {}
    try:
        import prices as P
        syms = ['SPY', '^VIX'] + list(th['axis_etf'].values()) + [t for t in held_syms(H)]
        r = P.get_daily(syms, since=(today - dt.timedelta(days=760)).isoformat(), app='wealth', allow_fetch=False)
        bars = {t: list(r[t]) for t in r} if hasattr(r, 'keys') else {}
    except Exception as e:  # noqa: BLE001
        print(f'시세 풀 못 읽음: {type(e).__name__}')
    inp['spy_bars'] = bars.get('SPY') or []
    v = closes(bars.get('^VIX') or [])
    if v:
        inp['vix'], inp['vix_hist'] = v[-1], v[-20:]
    inp['gap200'] = {}
    for ax, etf in th['axis_etf'].items():
        c = closes(bars.get(etf) or [])
        m = sma(c, 200)
        if m:
            inp['gap200'][ax] = round((c[-1] / m - 1) * 100, 1)
    return inp, bars


def held_syms(H):
    return sorted(B.held_tickers(H))


def held_info(L, hub, H, bars):
    sys.path.insert(0, HERE)
    import score as W
    C = W.Classifier(hub)
    style = B.load(os.path.join(L, 'wealth', 'turn', 'style.json'), {}) or {}
    est = (B.load(os.path.join(hub, 'core', 'data', 'yf_est.json'), {}) or {}).get('data') or {}
    axes_st = (B.load(os.path.join(hub, 'core', 'thesis', 'status.json'), {}) or {}).get('axes') or {}
    out = {}
    for t, accts in B.held_tickers(H).items():
        ax = C.axis(t)
        e = ((est.get(t) or {}).get('eps_trend') or {}).get('0y') or {}
        chg = None
        if e.get('current') is not None and e.get('30daysAgo'):
            chg = round((e['current'] - e['30daysAgo']) / abs(e['30daysAgo']) * 100, 2)   # 적자 종목도 방향 그대로
        a = axes_st.get(ax) or {}
        out[t] = {'axes': [ax] if ax in ('ai', 'semi', 'cyber') else [], 'accts': accts, 'cls': C.cls(t),
                  'style': style.get(t) or ('cyc' if ax == 'semi' else 'comp'), 'bars': bars.get(t) or [],
                  'eps_chg': chg, 'axis_broken': bool(a.get('touched')) or a.get('expect') in ('닿음', '깨짐')}
    return out


def vote_task(hub, L, ticker, why, t):
    """종목 표결 요청 — 티커는 장부에만, 공개 일감엔 '보유 종목 1개'와 장부 경로만."""
    rid = B.opaque_id()   # 티커·날짜에서 유도하지 않음(공개 일감에서 거꾸로 못 찾게 — 검토 12/10)
    B.write(os.path.join(L, 'wealth', 'turn', 'vote_req', f'{rid}.json'),
            {'id': rid, 'ticker': ticker, 'why': why, 'at': B.stamp(t), 'by': 'turn_alert'}, mode=0o644)
    body = f"""# 자산관리사 종목 표결 요청 (자동 — 서버 {why['by']})
- 보낸 곳: hq(서버 코드)
- 받는 곳: b
- 급함: 즉시
- 할 때: {why.get('when') or '바로'}
- 실행: API
- 모델: judge
- 상한: 웹 검색 0회 · 계정 B 사용량 약 5% 안
- 결과 둘 곳: 비공개 장부 wealth/votes/<티커>.json (core/wealth/triggers.py가 읽음) — 공개 허브에는 '처리' 줄만
- 할 일: 보유 종목 1개 — 티커는 비공개 장부 `wealth/turn/vote_req/{rid}.json`. core/wealth/JUDGE.md 5절대로 위원 셋(실적·밸류 / 추세·수급·심리 / 반론·과거 사례)을 서로 의견을 안 보게 띄워 '보유 안 함' 확률·채점표를 받고, `wealth/votes/<티커>.json`에 {{"ticker","at","req":"{rid}","votes":[{{"who","hold":true|false,"prob":0~100,"score":{{…}}}}],"alt":"빼고 넣기 한 줄"}}로 쓴다.
- 이유: {why['text']}
- 지킬 것: 이 파일·결과 편지에 티커·보유·비중을 쓰지 않는다.
"""
    return B.task_file(hub, 'b', f'자산관리사-표결-{rid}', body, t)


def run(L, hub, send_at='08:00', dry=False, t=None):
    t = t or B.now()
    today = t.date()
    th = thresholds(L)
    H = B.holdings(L)
    inp, bars = gather(L, hub, H, today, th)
    held = held_info(L, hub, H, bars)
    stp = os.path.join(L, 'wealth', 'turn', 'state.json')
    st = B.load(stp, {}) or {}
    rings, M = evaluate(inp, held, st, th, today, hub, B.account_names(L))
    sa = f'{today.isoformat()}T{send_at}+09:00'
    n_sent, loud = 0, []
    for r in rings:
        ok, why = cap_check(st, r['kind'], r['target'], r['level'], today, th)
        if r.get('shadow'):
            ok, why = False, '그림자(첫 한 달 기록만)'
        rid = B.alert_id(r['kind'], r['target'], today.isoformat())
        sg = st['sig'].get(r['sig']) or {}
        log = {'at': B.stamp(t), 'id': rid, 'kind': r['kind'], 'target': r['target'], 'level': r['level'],
               'score': r.get('score'), 'shadow': bool(r.get('shadow')), 'sent': ok, 'why_not': why}
        if not ok:
            # 못 보낸 신호는 켜진 채 다음 회차에 다시 심사(그림자 끝·상한 풀림 뒤 보냄). 기록은 한 번만.
            sg['fired'] = False
            if r.get('also'):
                (st['sig'].get(r['also']) or {})['fired'] = False
            if not dry and not sg.get('logged'):
                B.append_jsonl(os.path.join(L, 'wealth', 'turn', 'log.jsonl'), log)
            sg['logged'] = True
            continue
        if not dry:
            B.queue_alert(L, {'id': rid, 'at': B.stamp(t), 'send_at': sa, 'src': 'turn', 'kind': r['kind'], 'target': r['target'],
                              'level': r['level'], 'title': r['title'], 'push': r['push'], 'url': '/wealth/#alerts',
                              'loud': r['kind'] in ('bottom', 'top') and r['level'] == 'strong'})
            if r['kind'] in ('bottom', 'top') and r['level'] == 'strong':
                loud.append(rid)
            st.setdefault('sent', []).append({'day': today.isoformat(), 'level': r['level'], 'kind': r['kind'], 'target': r['target']})
            if r.get('vote'):
                vote_task(hub, L, r['ticker'], {'by': 'turn_alert', 'text': '내 종목 가격과 숫자가 같이 꺾임(P+F2)'}, t)
            B.append_jsonl(os.path.join(L, 'wealth', 'turn', 'log.jsonl'), log)   # 줄에 넣은 뒤 기록
        n_sent += 1
    if loud and not dry:   # 세 곳 알림 ③ — 여기(Claude 앱): 수신기를 깨워 PushNotification(JUDGE 9절)
        B.hq_action_letter(hub, loud, 'wealth-turn', t)
    st['sent'] = [s for s in st.get('sent', []) if s['day'] >= (today - dt.timedelta(days=60)).isoformat()]
    st['last'] = {'at': B.stamp(t), 'a50': M['a50'], 'vix': M['vix'], 'top': M['top_score'], 'turn_n': M['turn_n']}
    if not dry:
        B.write(stp, st, mode=0o644)
    print(f'자산관리사 신호 {today}: 울림 {len(rings)} · 보냄 줄 {n_sent} · 보유 종목 {len(held)}개(이름 안 찍음)')
    return rings


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['run'])
    ap.add_argument('--ledger', default='.')
    ap.add_argument('--hub', default=B.HUB)
    ap.add_argument('--send-at', default='08:00')
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    run(os.path.abspath(a.ledger), os.path.abspath(a.hub), a.send_at, a.dry)


if __name__ == '__main__':
    main()
