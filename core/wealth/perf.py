#!/usr/bin/env python3
"""자산관리사 성적표(내가 시장을 이기나) + 추천 모델 포트 (석스님 12/11 10:54 일감 1·2 — 서버 코드, 매일 07:50, 토큰 0).

  python3 core/wealth/perf.py run --ledger <seoks-ledger> [--hub <허브>] [--dry] [--no-fetch]
  python3 core/wealth/perf.py cal --ledger <seoks-ledger> [--hub <허브>]   # ④ 실적·결정 달력 wealth/cal.json + D-1 알림 줄

① 성적표 — 계좌별·모아보기 '보유 기준' 일간 수익률(전날 보유 × 오늘 가격 변화 → 입금·출금이 수익으로 안 잡힘) → 시간가중 누적.
   보유는 장부 wealth/db/daily/<날짜>.json(하루 한 장 — 그 날짜 장부가 그날 장부터 적용), 현금은 0% 수익으로 분모에 들어감.
   비교선: SPY·QQQ·추천 모델 포트. 기간: 1주(5거래일)·1달(21)·3달(63)·올해·시작 뒤 — 모두 같은 시작점(장부 첫날)부터 잘라 견줌.
   모아보기(all)의 원화·달러 섞기는 보는 날 환율 하나로 비중만 잡음(환율 변동은 수익에 안 넣음 — 기존 규칙).
② 모델 포트 — 사든 안 사든 추천대로 샀다면:
   picks           추천 줄의 model_action(buy/sell·ticker·weight) + 물어보기 답의 결론 '산다'/'일부' → 같은 비중(weight 있으면 그 비중)
   blank-<범위>-<방향>  판단의 model_ports(협의체 백지 포트, 12/10 18:05 판부터) — 새 판이 나오면 그날 종가로 갈아탐
   path-<계좌>-<방향>   판단의 paths(지금 포트에서 바꾸라는 대로 = '당신 길') weights_after
   체결은 추천이 나온 뒤 처음 끝나는 미국장 종가(한국 낮·미국장 닫힌 뒤면 다음 미국 거래일), 수수료 없음, 배당 재투자(조정 종가).
   시세가 없는 종목(상장 기간 짧음 등)은 그 몫을 현금(0%)으로 두고 missing에 적음.
③ 결정 채점 — 장부 wealth/actions.jsonl(12/12부터 자동 채점 auto_act.py — auto_done·auto_other·auto_none, 옛 [했음]/[안 함]도 — 트리거 target·side로 종목·방향) 마다
   '했을 때 vs 안 했을 때' 그 뒤 5·21거래일 차이(산다=종목−SPY, 판다=SPY−종목; did=false면 놓친 차이로 부호만 뒤집어 보임).

④ 추천 수익률 비교(12/14 석스님) — compare_doc: 지금 판의 모델 포트·추천 포트·개별 추천 종목·SPY·QQQ를 같은 날짜 줄 위
   지수(체결일 = 100)로 model/summary.json의 compare에 씀. 화면 추천 탭(wealth/compare.js)이 기간·켜고 끄기·SPY·QQQ 대비를 계산.

쓰는 곳(비공개 장부만): wealth/score/daily.jsonl · wealth/score/summary.json · wealth/model/<포트>/{nav,trades}.jsonl ·
wealth/model/summary.json · wealth/model/pending.jsonl(추천만, 아직 안 삼). 매 회차 장부 첫날부터 다시 계산해 통째로 씀 —
한 번 빠져도 다음 회차에 빠진 날까지 채워짐. 공개 허브에는 아무것도 안 쓰고 출력에 종목·비중·금액을 찍지 않는다.
"""
import argparse, datetime as dt, glob, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wbase as B  # noqa: E402
import trigger_axis as AX  # noqa: E402

DIR_KEY = {'공격 강화': 'atk', '방어 보강': 'def', 'MDD 낮추기': 'mdd', '편집장 포트': 'editor', '바벨': 'barbell',
           # 12/11 19:48 석스님 새 판 넷 — 공격(QQQ 이상)·방어(QQQ 이상, 낙폭 낮게)·노후(S&P 정도, 낙폭 극히 낮게)·올라운드(옛 편집장 포트 그대로). 새 기록이라 키도 새로
           '공격': 'atk2', '방어': 'def2', '노후': 'ret', '올라운드': 'allround'}
PERIODS = (('1w', 5), ('1m', 21), ('3m', 63), ('ytd', None), ('all', None))
BENCH = ('SPY', 'QQQ')
BUY_WORDS = ('산다', '일부', 'buy', 'add')
SELL_WORDS = ('뺀다', '판다', '줄인다', 'sell', 'trim')


# ───────────── 시세 ─────────────
def _px_series(hub, t):
    """허브 stock/data/px/<t>.json(d0·dd·c·dv) → {날짜: 배당 재투자 지수}."""
    o = B.load(os.path.join(hub, 'stock', 'data', 'px', f'{t}.json'))
    if not isinstance(o, dict) or not o.get('c'):
        return {}
    d = dt.date.fromisoformat(f"{str(o['d0'])[:4]}-{str(o['d0'])[4:6]}-{str(o['d0'])[6:8]}" if '-' not in str(o['d0']) else str(o['d0'])[:10])
    days = [d]
    for x in o.get('dd') or []:
        d = d + dt.timedelta(days=int(x))
        days.append(d)
    div = {}
    for dd, a in o.get('dv') or []:
        s = str(dd)
        s = f'{s[:4]}-{s[4:6]}-{s[6:8]}' if '-' not in s else s[:10]
        div[s] = div.get(s, 0) + float(a)
    out, idx, prev = {}, None, None
    for day, c in zip(days, o['c']):
        k = day.isoformat()
        c = float(c)
        if prev is None:
            idx = c
        elif prev:
            idx = idx * (c + div.get(k, 0)) / prev
        out[k] = idx
        prev = c
    if out:
        d1 = max(out)
        out.update({k: out[d1] * m for k, m in B.px_tail(t, d1).items()})
    return out


def load_prices(hub, tickers, since='2025-12-01', fetch=True):
    """{티커: {날짜: 조정 종가}} — 공동 풀(get_daily, 조정 종가) 먼저, 없으면 허브 stock/data/px(배당 재투자로 환산)."""
    tickers = sorted({t for t in tickers if t})
    out = {}
    try:
        sys.path.insert(0, os.path.join(hub, 'core', 'data'))
        import prices as P  # noqa
        r = P.get_daily(tickers, since=since, app='wealth', allow_fetch=fetch)
        for t, bars in r.items():
            s = {b['date']: (b.get('adjclose') or b.get('close')) for b in bars if (b.get('adjclose') or b.get('close'))}
            if s:
                out[t] = s
    except Exception as e:  # noqa: BLE001
        print(f'시세 풀 못 읽음: {type(e).__name__} — 허브 px로')
    for t in tickers:
        if t not in out:
            s = {k: v for k, v in _px_series(hub, t).items() if k >= since}
            if s:
                out[t] = s
    return out


def _asof(series, day):
    """day 이전(같은 날 포함) 마지막 값."""
    best = None
    for k in series:
        if k <= day and (best is None or k > best):
            best = k
    return series[best] if best else None


class Px:
    def __init__(self, prices):
        self.p = prices
        self.sorted = {t: sorted(s) for t, s in prices.items()}

    def at(self, t, day):
        s = self.sorted.get(t)
        if not s:
            return None
        lo, hi = 0, len(s)
        while lo < hi:
            m = (lo + hi) // 2
            if s[m] <= day:
                lo = m + 1
            else:
                hi = m
        return self.p[t][s[lo - 1]] if lo else None

    def has(self, t, day):
        return day in self.p.get(t, {})


# ───────────── 미국장 체결일 ─────────────
def _us_close_kst(d):
    try:
        import prices as P  # noqa
        return P.us_close_kst(d)
    except Exception:  # noqa: BLE001
        return dt.datetime(d.year, d.month, d.day, 6, 0, tzinfo=B.KST) + dt.timedelta(days=1)


def trade_day(at, us_days):
    """추천 시각(KST ISO) → 그 뒤 처음 끝나는 미국 거래일(시세에 있는 날만). 아직 없으면 None(대기)."""
    try:
        t = dt.datetime.fromisoformat(str(at))
    except ValueError:
        t = dt.datetime.fromisoformat(str(at)[:10] + 'T12:00')
    if t.tzinfo is None:
        t = t.replace(tzinfo=B.KST)
    for d in us_days:
        if _us_close_kst(dt.date.fromisoformat(d)) > t:
            return d
    return None


# ───────────── ① 성적표 ─────────────
def snapshots(L):
    """wealth/db/daily/*.json → [(날짜, {계좌: {'rows': {티커: 수량}, 'cash': {통화: 금액}, 'cur': {티커: 통화}}})] (옛 'book' 모양도 받음)."""
    out = []
    for p in sorted(glob.glob(os.path.join(L, 'wealth', 'db', 'daily', '*.json'))):
        j = B.load(p, {}) or {}
        day = str(j.get('date') or os.path.basename(p)[:10])
        accs = (j.get('book') or {}).get('accounts') if isinstance(j.get('book'), dict) else j.get('accounts')
        snap = {}
        for aid, a in (accs or {}).items():
            rows, cur = {}, {}
            for h in a.get('holdings') or a.get('rows') or []:
                t = str(h.get('ticker') or '')
                try:
                    q = float(h.get('qty') or 0)
                except (TypeError, ValueError):
                    q = 0
                if t and q > 0 and not t.upper().startswith('CASH'):
                    rows[t] = rows.get(t, 0) + q
                    cur[t] = h.get('cur') or ('KRW' if t[:1].isdigit() else 'USD')
            snap[aid] = {'rows': rows, 'cash': a.get('cash') or {}, 'cur': cur}
        out.append((day, snap))
    return out


def _fx(px, day):
    v = px.at('KRW=X', day) or px.at('FX_USDKRW', day)
    return float(v) if v else 1400.0


def late_days(snaps, px, cal, today=None):
    """그 시장이 열렸는데(core/calendar.json) 들고 있는 종목 봉이 아직 없는 날 → {날짜: [계좌]}. 그날 모아보기 수익률은 잠정 —
    봉이 오면 다음 회차가 처음부터 다시 계산해 바로잡는다. 휴장은 여기 안 들어감(직전 종가 이월이 맞는 값).
    today(기준일)를 주면 그날까지만 — 기준일 뒤 날짜가 찍힌 봉 하나에 그 사이 평일이 모두 잠정이 되지 않게(12/22 다1 세 번째)."""
    if not snaps or not isinstance(cal, dict):
        return {}
    out = {}
    held = {t for _, s in snaps for a in s.values() for t in a['rows']}
    # 12/22 다1 두 번째 — 봉이 있는 날만 훑으면 '모든 보유 종목 봉이 빠진 날'과 '이력이 통째로 없는 종목'을 놓친다 → 달력 날짜를 하루씩(끝 = 보유 종목·비교선의 마지막 봉)
    ends = [px.sorted[t][-1] for t in held | set(BENCH) if px.sorted.get(t)]
    if not ends:
        return {}
    d, end, years = dt.date.fromisoformat(snaps[0][0]), dt.date.fromisoformat(min(max(ends), str(today)[:10]) if today else max(ends)), cal.get('years')
    while d <= end:
        day = d.isoformat()
        if d.weekday() < 5 and (not years or d.year in years):   # 달력에 없는 해는 휴장을 몰라 판정 안 함
            snap = [s for x, s in snaps if x <= day][-1]
            for aid, a in snap.items():
                for t in a['rows']:
                    m = 'kr' if a['cur'].get(t) == 'KRW' else 'us'
                    if day not in ((cal.get(m) or {}).get('closed') or {}) and not px.has(t, day):
                        out.setdefault(day, []).append(aid)
                        break
        d += dt.timedelta(days=1)
    return out


def held_since(snaps):
    """→ {범위: 지금까지 끊기지 않고 이어진 보유(종목이나 현금)가 시작된 장부 날짜} — 범위 = 계좌 id들 + 'all'. 지금 빈 범위는 없음.
    기간표의 short 판정용(12/22 다1 세 번째): 한 번 비었다가 다시 채운 계좌는 첫 수익률 줄이 옛날이어도 그 사이 이력이 없다."""
    out = {}
    for day, snap in snaps:
        if not snap:   # 못 읽은 장 하나(계좌가 통째로 없음)로 이력이 끊긴 것으로 치지 않는다
            continue
        now = set()
        for aid, a in snap.items():
            cash = a['cash'].values() if isinstance(a['cash'], dict) else ()
            if a['rows'] or any(isinstance(x, (int, float)) and x > 0 for x in cash):
                now |= {aid, 'all'}
        out = {k: out.get(k, day) for k in now}
    return out


def account_returns(snaps, px, fx_view):
    """→ ({범위: [(날짜, 일간 수익률)]}, 시작일). 범위 = 계좌 id들 + 'all'."""
    if not snaps:
        return {}, None
    start = snaps[0][0]
    days = sorted({d for t in px.p for d in px.p[t] if d >= start})
    res, allr = {}, {}
    for day in days:
        snap = [s for d, s in snaps if d <= day][-1]
        tot_v, tot_pnl, any_moved = 0.0, 0.0, False
        for aid, a in snap.items():
            v0 = v1 = 0.0
            moved = False
            for t, q in a['rows'].items():
                q = q * (fx_view if a['cur'].get(t) == 'USD' else 1.0)   # 12/22 다1 두 번째 — 줄마다 그 종목 통화로 원화 환산(전엔 계좌에 환율 하나 — 원화·달러가 섞인 계좌가 틀림)
                p1 = px.p.get(t, {}).get(day)
                p0 = None
                if p1 is not None:
                    s = px.sorted[t]
                    i = s.index(day)
                    p0 = px.p[t][s[i - 1]] if i else None
                if p1 is None or p0 is None:
                    pv = px.at(t, day)
                    if pv is None:
                        continue
                    v0 += q * pv
                    v1 += q * pv
                    continue
                moved = True
                v0 += q * p0
                v1 += q * p1
            cash = sum(float(x or 0) * (fx_view if str(c).upper().startswith('USD') else 1.0) for c, x in a['cash'].items()) if isinstance(a['cash'], dict) else 0.0
            if v0 + cash <= 0:
                continue
            if moved:   # moved = 그날 봉이 있음(가격이 그대로인 보합일도 봉이 있어 0%로 남음)
                any_moved = True
                res.setdefault(aid, []).append((day, (v1 - v0) / (v0 + cash)))
            # 12/22 다1 — 쉬는 시장·시세 늦은 계좌도 모아보기 분모에(손익 0). 전에는 통째로 빠져 열린 시장 계좌 수익률이 전체 수익률로 남았다
            tot_v += v0 + cash
            tot_pnl += v1 - v0
        if any_moved and tot_v > 0:
            allr[day] = tot_pnl / tot_v
    if allr:
        res['all'] = sorted(allr.items())
    return res, start


def bench_returns(px, t, start):
    s = px.sorted.get(t) or []
    out = []
    for i, d in enumerate(s):
        if d >= start and i:
            out.append((d, px.p[t][d] / px.p[t][s[i - 1]] - 1))
    return out


def cum_rows(rows):
    c, out = 1.0, []
    for d, r in rows:
        c *= 1 + r
        out.append({'date': d, 'ret': round(r * 100, 4), 'cum': round((c - 1) * 100, 4)})
    return out


def period_table(rows, today, us_days=None, late=(), since=None):
    """[(날짜, r)] → {기간: 누적 %} (이력이 기간보다 짧으면 있는 만큼 + short 표시). late = 시세가 덜 온 날 — 그날이 기간에 들면 그 칸에 late(잠정).
    since = 지금 이어진 보유가 시작된 날(held_since) — 주면 구간 시작에 실제 이력이 있었는지는 이 날로만 본다(첫 줄 날짜는 그 시장이 쉬면 늦어진다)."""
    out = {}
    for key, n in PERIODS:
        short = False
        d0, d1 = '', '9999'   # 잠정 날을 찾는 날짜 경계 d0 <= 날 <= d1 — 수익률 줄이 없는 날(모든 보유 봉이 빠진 날)도 잡히게(12/22 다1 세 번째)
        if key == 'ytd':
            sel = [(d, r) for d, r in rows if d >= f'{today[:4]}-01-01']
            d0 = f'{today[:4]}-01-01'
        elif key == 'all' or n is None:
            sel = list(rows)
        elif not us_days:
            sel, short = list(rows)[-n:], len(rows) < n
            d0 = sel[0][0] if sel else '9999'
        else:
            # 12/22 다1 — 줄 수가 아니라 미국 거래일 날짜로 자른다: 한국만 연 날이 모아보기에 줄로 남아 '1달'이 SPY와 다른 구간이 되던 것.
            # 일간 수익률은 '앞 관측 → 그날'이라 SPY n일과 같은 구간은 (n+1번째 앞 미국 종가, 마지막 미국 종가] — 앞 끝을 d >= us_days[-n]으로 두면
            # 그 직전 한국 단독 거래일이 빠지고, 뒤 끝이 열려 있으면 미국장이 아직 안 끝난 날이 든다(12/22 두 번째)
            lo = us_days[-n - 1] if len(us_days) > n else ''
            sel = [(d, r) for d, r in rows if lo < d <= us_days[-1]]
            short = not lo or not rows or str(since or rows[0][0]) > us_days[-n]
            d0, d1 = lo + ' ', us_days[-1]   # lo 다음 날부터(lo 자신은 빼고) 마지막 미국 거래일까지
        c = 1.0
        for _, r in sel:
            c *= 1 + r
        out[key] = {'pct': round((c - 1) * 100, 2) if sel else None, 'days': len(sel), 'short': short,
                    **({'late': True} if any(d0 <= d <= d1 for d in late) else {})}
    return out


def month_pct(rows, today):
    c, n = 1.0, 0
    for d, r in rows:
        if d[:7] == today[:7]:
            c *= 1 + r
            n += 1
    return round((c - 1) * 100, 2) if n else None


# ───────────── ② 모델 포트 ─────────────
def _at_of(j, path):
    a = j.get('at') or j.get('made')
    if a:
        return str(a)
    n = os.path.basename(path)
    return f'{n[:4]}-{n[4:6]}-{n[6:8]}T{n[9:11]}:{n[11:13]}+09:00'


def _norm_w(ws):
    ws = {t: float(w) for t, w in ws.items() if t and w and float(w) > 0}
    s = sum(ws.values())
    return {t: w / s for t, w in ws.items()} if s else {}


def port_events(L):
    """장부 → {포트 id: [{'at', 'weights'|'action', 'ref', 'why'}]}, pending[], picks 원천 줄."""
    ev, pending = {}, []
    for p in sorted(glob.glob(os.path.join(L, 'wealth', 'judgments', '*', '*.json'))):
        j = B.load(p, {}) or {}
        scope = os.path.basename(os.path.dirname(p))
        at, ref = _at_of(j, p), os.path.relpath(p, L)
        for mp in j.get('model_ports') or []:
            k = DIR_KEY.get(mp.get('direction'), str(mp.get('direction') or 'x'))
            w = _norm_w({h.get('ticker'): h.get('weight') for h in mp.get('holdings') or []})
            if w:
                ev.setdefault(f'blank-{scope}-{k}', []).append({'at': str(mp.get('fill_at') or at), 'weights': w, 'ref': ref})   # fill_at: 석스님이 정한 체결 기준 시각(12/11 '어제 종가로 산 걸로')
        for pa in j.get('paths') or []:
            k = DIR_KEY.get(pa.get('direction'), str(pa.get('direction') or 'x'))
            w = _norm_w(pa.get('weights_after') or {})
            if w:
                ev.setdefault(f'path-{pa.get("account") or scope}-{k}', []).append({'at': at, 'weights': w, 'ref': ref})
        for ma in _model_actions(j):
            ev.setdefault('picks', []).append({'at': at, 'action': ma, 'ref': ref})
    for p in sorted(glob.glob(os.path.join(L, 'wealth', 'qa', '*.json'))):
        q = B.load(p, {}) or {}
        a = q.get('answer') or {}
        if q.get('status') != '답함' or not isinstance(a, dict):
            continue
        at, ref = str(q.get('answered_at') or q.get('at') or ''), os.path.relpath(p, L)
        mas = _model_actions(a)
        concl = str(a.get('conclusion') or '')
        tk = a.get('ticker') or q.get('ticker') or _guess_ticker(q.get('q'))
        if not mas and tk and any(w in concl for w in BUY_WORDS):
            w = (a.get('if_buy') or {}).get('weight_pct')
            mas = [{'action': 'buy', 'ticker': tk, 'weight': w}]
        for ma in mas:
            ev.setdefault('picks', []).append({'at': at, 'action': ma, 'ref': ref})
        if not mas:   # '기다린다' 같은 답 — 추천만, 아직 안 삼(트리거 발동 때 model_action으로 삼)
            pending.append({'at': at, 'ref': ref, 'conclusion': concl, 'ticker': tk,
                            'alts': [x.get('ticker') for x in a.get('alternatives') or [] if x.get('ticker')],
                            'state': '추천만, 아직 안 삼'})
    for k in ev:
        ev[k].sort(key=lambda e: e['at'])
    return ev, pending


def _guess_ticker(text):
    """물어보기 글('Csco를 매수하는 건 어때?')에서 영문 2~5자 첫 낱말 → 대문자. 없으면 None."""
    import re
    m = re.search(r'(?<![A-Za-z])([A-Za-z]{2,5})(?![A-Za-z])', str(text or ''))
    return m.group(1).upper() if m else None


def _model_actions(j):
    out = []
    for key in ('model_action', 'model_actions'):
        v = j.get(key)
        for m in (v if isinstance(v, list) else [v] if isinstance(v, dict) else []):
            act = str(m.get('action') or m.get('buy_sell') or '').lower()
            if m.get('ticker') and act in ('buy', 'sell'):
                out.append({'action': act, 'ticker': m['ticker'], 'weight': m.get('weight')})
    for s in j.get('stocks') or []:
        if isinstance(s.get('model_action'), dict):
            out += _model_actions({'model_action': s['model_action']})
    return out


def run_port(events, px, us_days, last_day, state_out=None):
    """이벤트 → (nav 줄, trades 줄, picks 줄별 성과). NAV 100에서 시작, 비중대로 사서 들고 감(다시 맞추기는 이벤트 때만).
    state_out(dict)을 주면 마지막 날 들고 있는 것 {units, cash, val, day}를 채움 — 화면이 장중 값을 얹는 데 씀(12/15)."""
    trades, pend = [], []
    sched = {}
    for e in events:
        d = trade_day(e['at'], us_days)
        if d is None:
            pend.append(e)
            continue
        sched.setdefault(d, []).append(e)
    if not sched:
        return [], trades, [], pend
    nav, units, cash, rows = 100.0, {}, 100.0, []
    target = {}
    lines = []
    first = min(sched)
    days = [d for d in us_days if first <= d <= last_day]
    missing = set()
    for d in days:
        val = cash + sum(u * (px.at(t, d) or 0) for t, u in units.items())
        if d in sched:
            for e in sched[d]:
                if 'weights' in e:
                    target = dict(e['weights'])
                    trades.append({'date': d, 'kind': 'switch', 'ref': e['ref'], 'weights': {t: round(w * 100, 2) for t, w in target.items()}})
                else:
                    ma = e['action']
                    t = ma['ticker']
                    if ma['action'] == 'buy':
                        target[t] = float(ma['weight']) if ma.get('weight') else None
                        p0 = px.at(t, d)
                        lines.append({'ticker': t, 'date': d, 'px': p0, 'ref': e['ref'], 'spy0': px.at('SPY', d)})
                    else:
                        target.pop(t, None)
                        for ln in lines:
                            if ln['ticker'] == t and not ln.get('sold'):
                                ln['sold'] = d
                                ln['px_out'] = px.at(t, d)
                                ln['spy_out'] = px.at('SPY', d)
                    trades.append({'date': d, 'kind': ma['action'], 'ticker': t, 'weight': ma.get('weight'), 'ref': e['ref']})
            # 다시 맞추기: weight 없는 줄은 남은 몫을 같은 비중으로
            fixed = {t: w for t, w in target.items() if w}
            free = [t for t, w in target.items() if not w]
            if fixed and max(fixed.values()) > 1.5:   # %로 적힌 비중
                fixed = {t: w / 100 for t, w in fixed.items()}
            rest = max(0.0, 1 - sum(fixed.values()))
            w_all = {**fixed, **{t: rest / len(free) for t in free}} if free else fixed
            s = sum(w_all.values())
            if s > 1:
                w_all = {t: w / s for t, w in w_all.items()}
            units, cash = {}, val
            for t, w in w_all.items():
                p = px.at(t, d)
                if p:
                    units[t] = val * w / p
                    cash -= val * w
                else:
                    missing.add(t)
        val = cash + sum(u * (px.at(t, d) or 0) for t, u in units.items())
        rows.append({'date': d, 'nav': round(val, 4)})
    if state_out is not None and rows:
        state_out.update(units=dict(units), cash=cash, val=val, day=rows[-1]['date'])
    for ln in lines:
        end = ln.get('sold') or last_day
        p1 = ln.get('px_out') or px.at(ln['ticker'], end)
        s1 = ln.get('spy_out') or px.at('SPY', end)
        ln['ret'] = round((p1 / ln['px'] - 1) * 100, 2) if ln.get('px') and p1 else None
        ln['spy'] = round((s1 / ln['spy0'] - 1) * 100, 2) if ln.get('spy0') and s1 else None
        ln['line'] = (f"이 추천 뒤 {ln['ret']:+.1f}% (S&P {ln['spy']:+.1f}%)" if ln['ret'] is not None and ln['spy'] is not None else '시세 기다림')
    if missing:
        trades.append({'date': days[-1] if days else last_day, 'kind': 'note', 'missing': sorted(missing), 'text': '시세 없는 종목의 비중은 현금(0%)'})
    return rows, trades, lines, pend


def nav_returns(rows):
    out = []
    for i in range(1, len(rows)):
        out.append((rows[i]['date'], rows[i]['nav'] / rows[i - 1]['nav'] - 1))
    return out


# ───────────── ③ 결정 채점 ─────────────
def _decision_rows(L):
    """장부 wealth/actions.jsonl({trigger, choice: done|skip|later, at}) + triggers.json(target·side) → 채점 줄.
    옛 모양 acks.jsonl {what:'action', did, model_action}도 받음. 'later'(나중에)는 채점 안 함."""
    tg = B.load(os.path.join(L, 'wealth', 'triggers.json'), {}) or {}
    tg = {x.get('id'): x for x in ((tg.get('triggers') if isinstance(tg, dict) else tg) or []) if isinstance(x, dict)}
    out = []
    seen = set()
    for a in B.read_jsonl(os.path.join(L, 'wealth', 'actions.jsonl')):
        # 12/12 자동 채점(auto_act.py): auto_done=했음 · auto_other(다른 종목만 바뀜)·auto_none(7거래일 그대로)=안 함. 트리거마다 첫 결정만
        if a.get('choice') not in ('done', 'skip', 'auto_done', 'auto_other', 'auto_none') or a.get('trigger') in seen:
            continue
        seen.add(a.get('trigger'))
        t = tg.get(a.get('trigger')) or {}
        ma = t.get('model_action') or {'action': t.get('side'), 'ticker': str(t.get('target') or '').split(':')[-1]}
        did = a['choice'] in ('done', 'auto_done')
        at = t.get('fired_at') if str(a['choice']).startswith('auto') else None   # 자동은 발동 시각부터 잼
        row = {'id': a.get('trigger'), 'at': at or a.get('at') or t.get('checked') or t.get('made'), 'did': did, 'model_action': ma,
               'by': a.get('by') or 'human', 'choice': a['choice']}
        if a['choice'] == 'auto_other':
            row['other'] = a.get('detail') or {}
        out.append(row)
    for a in B.read_jsonl(os.path.join(L, 'wealth', 'acks.jsonl')):
        if a.get('what') == 'action' and a.get('did') is not None:
            out.append(a)
    return out


def decisions(L, px, us_days):
    out = []
    for a in _decision_rows(L):
        ma = a.get('model_action') or {}
        t = ma.get('ticker')
        if not t or ma.get('action') not in ('buy', 'sell'):
            continue
        d = trade_day(a.get('at'), us_days) if a.get('at') else None
        r = {'id': a.get('id'), 'date': d, 'did': bool(a.get('did')), 'action': ma.get('action'), 'h': {},
             'by': a.get('by') or 'human', 'choice': a.get('choice')}
        if a.get('other') is not None:
            r['other'] = a['other']     # 무엇을 대신 샀나·팔았나(종목 이름 — 비공개 장부에만)
        if d:
            i = us_days.index(d)
            for h in (5, 21):
                if i + h < len(us_days):
                    e = us_days[i + h]
                    a0, a1, s0, s1 = px.at(t, d), px.at(t, e), px.at('SPY', d), px.at('SPY', e)
                    if a0 and a1 and s0 and s1:
                        edge = (a1 / a0 - s1 / s0) * 100 * (1 if ma.get('action') == 'buy' else -1)
                        r['h'][str(h)] = round(edge if r['did'] else -edge, 2)   # 했으면 얻은 차이, 안 했으면 놓친(−)·피한(+) 차이
        out.append(r)
    return out


# ───────────── ④ 실적·결정 달력 (일감 3) ─────────────
def _cal_tickers(L):
    """보유·추천(최신 판단 stocks·model_ports·alternatives in·paths)·물어본 기업 → {티커: [까닭…]}."""
    why = {}
    for aid, rows in B.holdings(L).items():
        for t in rows:
            why.setdefault(t, set()).add('보유')
    for d in glob.glob(os.path.join(L, 'wealth', 'judgments', '*')):
        fs = sorted(glob.glob(os.path.join(d, '*.json')))
        j = B.load(fs[-1], {}) if fs else {}
        for s in (j or {}).get('stocks') or []:
            if s.get('ticker'):
                why.setdefault(s['ticker'], set()).add('판단')
        for mp in (j or {}).get('model_ports') or []:
            for h in mp.get('holdings') or []:
                if h.get('ticker'):
                    why.setdefault(h['ticker'], set()).add('추천')
        for a in (j or {}).get('alternatives') or []:
            for t in a.get('in') or []:
                why.setdefault(t, set()).add('추천')
    for p in sorted(glob.glob(os.path.join(L, 'wealth', 'qa', '*.json')))[-40:]:
        q = B.load(p, {}) or {}
        t = (q.get('answer') or {}).get('ticker') if isinstance(q.get('answer'), dict) else None
        t = t or q.get('ticker') or _guess_ticker(q.get('q'))
        if t:
            why.setdefault(t, set()).add('물어봄')
    return {t: sorted(v) for t, v in why.items()}


def calendar(L, hub, today=None, days=30):
    """→ {made, today, events:[{date, kind, ticker?, title, hour?, est?, why?, triggers?}]} (미국 날짜 그대로, 한국 시각 안내는 화면)."""
    t0 = dt.date.fromisoformat(today) if today else B.now().date()
    t1 = t0 + dt.timedelta(days=days)
    tick = _cal_tickers(L)
    trg = B.load(os.path.join(L, 'wealth', 'triggers.json'), {}) or {}
    trg = [x for x in ((trg.get('triggers') if isinstance(trg, dict) else trg) or []) if isinstance(x, dict) and x.get('state', '대기') in ('대기', None, '')]
    ev = []
    ec = B.load(os.path.join(hub, 'core', 'data', 'earnings_cal.json'), {}) or {}
    cols = ec.get('cols') or ['date', 'symbol', 'hour', 'epsEstimate', 'revenueEstimate']
    seen = set()
    for r in ec.get('rows') or []:
        x = dict(zip(cols, r))
        tk = str(x.get('symbol') or '')
        if tk not in tick or not (t0.isoformat() <= str(x.get('date')) <= t1.isoformat()) or (tk, x['date']) in seen:
            continue
        seen.add((tk, x['date']))
        linked = [{'id': g.get('id'), 'cond': (g.get('cond') or {}).get('text') if isinstance(g.get('cond'), dict) else g.get('cond'), 'action': g.get('action')}
                  for g in trg if AX.tick(g.get('target')) == tk]
        ev.append({'date': x['date'], 'kind': 'earn', 'ticker': tk, 'hour': x.get('hour') or '', 'why': tick[tk],
                   'est': {'rev': x.get('revenueEstimate'), 'eps': x.get('epsEstimate')}, 'triggers': linked,
                   'title': f'{tk} 실적'})
    eo = B.load(os.path.join(hub, 'core', 'series', 'event_odds.json'), {}) or {}
    for k, e in (eo.get('events') or {}).items():
        if not any(w in k for w in ('fomc', 'cpi')) or not e.get('close'):
            continue
        d = str(e['close'])[:10]
        if t0.isoformat() <= d <= t1.isoformat() and not any(x['kind'] == 'macro' and x['date'] == d and x['title'][:6] == str(e.get('title'))[:6] for x in ev):
            ev.append({'date': d, 'kind': 'macro', 'title': str(e.get('title') or k), 'id': k})
    for g in trg:
        u = str(g.get('until') or '')[:10]
        if u and t0.isoformat() <= u <= t1.isoformat():
            tk_ = AX.tick(g.get('target'))   # 12/18 'MU 실적(한국 07:00)' 같은 글 대상 → 'MU'
            ev.append({'date': u, 'kind': 'trigger', 'ticker': tk_ or str(g.get('target') or ''), 'id': g.get('id'),
                       'title': '트리거 다시 볼 날', 'action': g.get('action')})
    ev.sort(key=lambda e: (e['date'], {'earn': 0, 'macro': 1, 'trigger': 2}.get(e['kind'], 3)))
    return {'v': 1, 'made': B.stamp(), 'today': t0.isoformat(), 'days': days, 'events': ev,
            'note': '실적일은 미국 날짜(장 뒤 발표는 한국 다음 날 아침). ETF 분배 기준일은 자료 출처가 없어 아직 빠짐'}


def cal_run(L, hub, dry=False, today=None):
    L, hub = os.path.realpath(L), os.path.realpath(hub)
    c = calendar(L, hub, today)
    tom = (dt.date.fromisoformat(c['today']) + dt.timedelta(days=1)).isoformat()
    n = 0
    for e in c['events']:
        if e['kind'] == 'earn' and e['date'] == tom and not dry:
            n += B.queue_alert(L, {'id': B.alert_id('cal', e['ticker'], e['date']), 'kind': 'cal', 'level': 'info',
                                   'title': '내일 실적 일정', 'push': f"내일 {e['ticker']} 실적 — 볼 숫자 2개는 앱 행동 요령 탭에",
                                   'url': '/wealth/#act', 'target': e['ticker']})
    if not dry:
        B.write(os.path.join(L, 'wealth', 'cal.json'), c, mode=0o644)
    print(f"자산관리사 달력: {len(c['events'])}건(실적 {sum(e['kind'] == 'earn' for e in c['events'])}) · 내일 알림 {n}")
    return c



# ───────────── ④ 추천 수익률 비교(12/14 석스님 — 추천끼리 + S&P500·나스닥100, 화면 추천 탭 칩) ─────────────
CMP_BACK = 63      # 3달(PERIODS '3m')까지 비교선이 닿게 기준일 앞으로 더 둠


def _latest_judgment(L, scope='all'):
    fs = sorted(glob.glob(os.path.join(L, 'wealth', 'judgments', scope, '*.json')))
    for f in reversed(fs):
        j = B.load(f, {}) or {}
        if isinstance(j, dict) and (j.get('model_ports') or j.get('picks')):
            return j, f
    return {}, None


def _next_close_kst(asof):
    """asof 다음 미국 거래일 마감 시각(KST ISO) — 화면이 이 시각을 넘겼는데 숫자가 그대로면 '종가 갱신 전'."""
    try:
        sys.path.insert(0, os.path.join(HERE, '..', 'data'))
        import prices as PR  # noqa
        d = dt.date.fromisoformat(asof)
        for _ in range(10):
            d += dt.timedelta(days=1)
            if PR.us_open(d):
                return PR.us_close_kst(d).isoformat(timespec='minutes')
    except Exception:  # noqa: BLE001
        pass
    return None   # 달력을 못 읽으면 모름 — 화면은 서버 fresh만 봄(어림 시각으로 하루 일찍 '갱신 전'을 띄우지 않게, 12/14 두 번째 시각)


def _expect_us(now=None):
    try:
        sys.path.insert(0, os.path.join(HERE, '..', 'data'))
        import prices as PR  # noqa
        return PR.expected_date('SPY', now).isoformat()
    except Exception:  # noqa: BLE001
        return None


def _safe_compare(*a):
    try:
        return compare_doc(*a)
    except Exception as e:  # noqa: BLE001 — 비교가 깨져도 성적표·모델 포트는 그대로
        print(f'추천 수익률 비교 못 만듦: {type(e).__name__}')
        return None


def compare_doc(L, ports, trades_all, port_lines, px, us_days, last_us, today, now=None, judgment=None, states=None):
    """추천 탭 '추천 수익률 비교' 자료 — 같은 날짜 줄(dates) 위에 항목마다 시작 칸(i0)과 지수(시작 = 100).
    항목: 지금 판의 모델 포트(blank-all-<방향>) · 추천 포트(picks) · 개별 추천 종목(포트에 담긴 것·추천 줄 ticker/in·물어보기 '산다') · SPY·QQQ.
    시작 = perf 체결 규칙(추천 뒤 처음 끝나는 미국장 종가). 시세 없으면 missing에 까닭. 화면이 기간·켜고 끄기를 계산한다."""
    j = judgment if judgment is not None else _latest_judgment(L)[0]
    items, missing = [], []
    dirs = []
    for x in list(j.get('model_ports') or []) + list(j.get('picks') or []):
        d = x.get('direction') or x.get('title')
        if d and d in DIR_KEY and d not in dirs:
            dirs.append(d)
    stock_start = {}

    def want(t, d):
        """개별 추천 종목 — 여러 곳에서 나오면 가장 이른 체결일. d None = 아직 체결 전."""
        t = str(t or '').strip().upper()
        if not t or t in BENCH or not B.TICK_RE.match(t) or t.startswith('CASH'):
            return
        if t not in stock_start or (d and (stock_start[t] is None or d < stock_start[t])):
            stock_start[t] = d

    cur_w = {}
    for x in j.get('model_ports') or []:
        d = x.get('direction')
        if d in DIR_KEY:
            cur_w[d] = _norm_w({h.get('ticker'): h.get('weight') for h in x.get('holdings') or []})
    for d in dirs:
        pid = f'blank-all-{DIR_KEY[d]}'
        rows = ports.get(pid) or []
        if not rows:
            missing.append({'id': pid, 'name': d, 'kind': 'port', 'why': '미국장 종가 기다림(아직 매수 안 함)'})
            continue
        sw = [t for t in trades_all.get(pid) or [] if t.get('kind') == 'switch']
        last = set((sw[-1].get('weights') or {}) if sw else {})
        now_t = set(cur_w.get(d) or last)
        wait = bool(now_t - last)   # 지금 판 구성이 아직 체결 전(새 판이 장 마감 전에 나옴) — 옛 구성 성적은 그대로 두고 표시만
        items.append({'id': pid, 'name': d + (' · 새 구성 종가 기다림' if wait else ''), 'kind': 'port', 'start': rows[0]['date'], 'nav': rows})
        for t in now_t:
            want(t, sw[-1]['date'] if sw and t in last else None)
    if ports.get('picks'):
        items.append({'id': 'picks', 'name': '추천 포트(물어보기)', 'kind': 'port', 'start': ports['picks'][0]['date'], 'nav': ports['picks']})
    for ln in port_lines:
        if ln.get('port') == 'picks' and not ln.get('sold'):
            want(ln.get('ticker'), ln.get('date'))
    jd = trade_day(j.get('at'), us_days) if j.get('at') else None
    for p in j.get('picks') or []:
        for t in [p.get('ticker')] + list(p.get('in') or []):
            if isinstance(t, dict):
                t = t.get('ticker')
            if t:
                want(t, jd)
    for t, d in sorted(stock_start.items()):
        if d is None:
            missing.append({'id': t, 'name': t, 'kind': 'stock', 'why': '미국장 종가 기다림(아직 매수 안 함)'})
            continue
        if not px.sorted.get(t):
            missing.append({'id': t, 'name': t, 'kind': 'stock', 'why': '시세 없음(공동 풀·허브 px 둘 다 없음)'})
            continue
        items.append({'id': t, 'name': t, 'kind': 'stock', 'start': d})
    starts = [it['start'] for it in items]
    ytd0 = [d for d in us_days if d < f'{last_us[:4]}-01-01']
    cands = starts + ([ytd0[-1]] if ytd0 else []) + ([us_days[-1 - CMP_BACK]] if len(us_days) > CMP_BACK else us_days[:1])
    d0 = min(cands) if cands else last_us
    dates = [d for d in us_days if d0 <= d <= last_us]
    out_items = []
    for it in items + [{'id': b, 'name': {'SPY': 'S&P500(SPY)', 'QQQ': '나스닥100(QQQ)'}[b], 'kind': 'bench', 'start': dates[0] if dates else None} for b in BENCH]:
        if not dates or it['start'] is None or it['start'] not in dates:
            if it['kind'] == 'bench':
                missing.append({'id': it['id'], 'name': it['name'], 'kind': 'bench', 'why': '시세 없음'})
            elif it['start'] not in dates:
                missing.append({'id': it['id'], 'name': it['name'], 'kind': it['kind'], 'why': '시작일 시세 없음'})
            continue
        i0 = dates.index(it['start'])
        if it['kind'] == 'port':
            nv = {r['date']: r['nav'] for r in it['nav']}
            raw = [nv.get(d) for d in dates[i0:]]
            last_real = max((d for d in dates[i0:] if d in nv), default=it['start'])
        else:
            raw = [px.at(it['id'], d) for d in dates[i0:]]
            last_real = max((d for d in dates[i0:] if px.has(it['id'], d)), default=None)
        if not raw or not raw[0]:
            missing.append({'id': it['id'], 'name': it['name'], 'kind': it['kind'], 'why': '시작일 시세 없음'})
            continue
        base, v, prev = raw[0], [], raw[0]
        for x in raw:
            prev = x if x else prev   # 빈 날은 앞 값(쉬는 날·늦은 봉)
            v.append(round(prev / base * 100, 3))
        row = {'id': it['id'], 'name': it['name'], 'kind': it['kind'], 'start': it['start'], 'i0': i0, 'v': v,
               'asof': last_real or it['start']}
        row.update(live_basis(it, row['asof'], px, (states or {}).get(it['id'])))
        out_items.append(row)
    expect = _expect_us(now)
    return {'v': 1, 'made': B.stamp(), 'asof': last_us, 'expect': expect,
            'fresh': bool(expect) and last_us >= expect, 'next_close': _next_close_kst(last_us) if last_us else None,
            'dates': dates, 'items': out_items, 'missing': missing,
            'how': '추천 뒤 처음 끝나는 미국장 종가 = 0%(perf 체결 규칙), 모델 포트는 NAV·종목은 배당 재투자 종가, SPY·QQQ도 같은 날부터 다시 0%'}

def live_basis(it, asof, px, st=None):
    """화면이 장중·마감 직후 값을 얹을 바탕(12/15 석스님 "추천 수익률 … 시세 빠르게") — lw = 기준일(asof) 종가 기준 비중(현금 몫은 1−합),
    lp = 기준일 종가. 화면(wealth/compare.js liveDoc)이 v 끝값 × (현금 몫 + Σ lw × 지금 값/lp)으로 오늘 점을 더한다. 못 구하면 빈 dict."""
    try:
        if it['kind'] in ('stock', 'bench'):
            p0 = px.at(it['id'], asof)
            return {'lw': {it['id']: 1.0}, 'lp': {it['id']: round(p0, 4)}} if p0 else {}
        if not st or not st.get('val') or st.get('day') != asof:
            return {}
        lw, lp = {}, {}
        for t, u in (st.get('units') or {}).items():
            p0 = px.at(t, asof)
            if p0 and u:
                lw[t], lp[t] = round(u * p0 / st['val'], 6), round(p0, 4)
        return {'lw': lw, 'lp': lp} if lw else {}
    except Exception:  # noqa: BLE001
        return {}


# ───────────── 실행 ─────────────
def run(L, hub, dry=False, fetch=True, today=None):
    L, hub = os.path.realpath(L), os.path.realpath(hub)
    today = today or f'{B.now():%Y-%m-%d}'
    if not dry:
        try:
            import auto_act
            auto_act.run(L)          # 12/12 행동 요령 자동 채점 — 결정 채점 전에
        except Exception as e:  # noqa: BLE001
            print(f'자동 채점 못 함 {type(e).__name__}')
    snaps = snapshots(L)
    ev, pending = port_events(L)
    held = {t for _, s in snaps for a in s.values() for t in a['rows']}
    port_t = {t for es in ev.values() for e in es for t in (e.get('weights') or {})} | {e['action']['ticker'] for e in ev.get('picks', [])}
    acts = {(a.get('model_action') or {}).get('ticker') for a in _decision_rows(L)}
    start0 = (snaps[0][0] if snaps else today)
    since = (dt.date.fromisoformat(start0) - dt.timedelta(days=15)).isoformat()
    pxd = load_prices(hub, held | port_t | set(BENCH) | {'KRW=X', 'FX_USDKRW'} | {t for t in acts if t}, since=since, fetch=fetch)
    long0 = min(f'{int(today[:4]) - 1}-12-01', (dt.date.fromisoformat(today) - dt.timedelta(days=110)).isoformat())   # 추천 수익률 비교의 올해·3달 칸 — 비교선 SPY·QQQ만 더 길게(나머지는 그대로)
    if long0 < since:
        try:
            for b, sr in load_prices(hub, set(BENCH), since=long0, fetch=fetch).items():
                if len(sr) > len(pxd.get(b) or {}):
                    pxd[b] = sr
        except Exception as e:  # noqa: BLE001
            print(f'비교선 긴 시세 못 읽음: {type(e).__name__}')
    px = Px(pxd)
    us_days = px.sorted.get('SPY') or []
    last_us = us_days[-1] if us_days else today
    fx = _fx(px, today)

    acc, start = account_returns(snaps, px, fx)
    start = start or start0
    late = late_days(snaps, px, B.load(os.path.join(hub, 'core', 'calendar.json'), {}), today)
    series = {k: v for k, v in acc.items()}
    for b in BENCH:
        series[b] = bench_returns(px, b, start)
    ports, port_lines, trades_all, pend_all = {}, [], {}, list(pending)
    states = {}
    for pid, es in sorted(ev.items()):
        rows, trades, lines, pend = run_port(es, px, us_days, last_us, state_out=states.setdefault(pid, {}))
        ports[pid] = rows
        trades_all[pid] = trades
        port_lines += [{**ln, 'port': pid} for ln in lines]
        pend_all += [{'at': e['at'], 'ref': e['ref'], 'port': pid, 'state': '미국장 종가 기다림'} for e in pend]
        series[pid] = nav_returns(rows)

    daily = []
    for scope, rows in series.items():
        for r in cum_rows(rows):
            daily.append({**r, 'scope': scope, **({'late': True} if r['date'] in late and (scope == 'all' or scope in late[r['date']]) else {})})
    daily.sort(key=lambda r: (r['date'], r['scope']))
    late_of = lambda sc: {d for d, ids in late.items() if sc == 'all' or sc in ids}   # noqa: E731  잠정 표시를 기간표·이번 달까지(12/22 두 번째)
    since = held_since(snaps)
    table = {scope: period_table(rows, today, us_days, late_of(scope), since.get(scope)) for scope, rows in series.items()}
    me = month_pct(series.get('all') or [], today)
    sp = month_pct(series.get('SPY') or [], today)
    pk = month_pct(series.get('picks') or [], today)
    if pk is None:   # picks가 아직 안 샀으면 백지 포트(모아보기) 평균으로
        bl = [month_pct(series[k], today) for k in series if k.startswith('blank-all-') and series[k]]
        bl = [x for x in bl if x is not None]
        pk_lab, pk = ('백지 포트 평균', round(sum(bl) / len(bl), 2)) if bl else ('추천 포트', None)
    else:
        pk_lab = '추천 포트'

    def f(x):
        return '—' if x is None else f'{x:+.1f}%'
    line = f'이번 달 나 {f(me)} · S&P {f(sp)} · {pk_lab} {f(pk)}'
    decs = decisions(L, px, us_days)
    sb = B.load(os.path.join(L, 'wealth', 'scoreboard.json'), {}) or {}
    curves = {}
    for scope in ['all', 'SPY', 'QQQ', 'picks'] + sorted(k for k in series if k.startswith('blank-all-')):
        if series.get(scope):
            curves[scope] = [[r['date'], r['cum']] for r in cum_rows(series[scope])]
    summary = {'v': 1, 'made': B.stamp(), 'start': start, 'asof_us': last_us, 'fx_view': round(fx, 2),
               'late': sorted(late)[-10:],   # 시세가 덜 온 날(잠정) — 오면 다음 회차에 바로잡힘
               'late_from': min(late) if late else None,   # 이날부터의 누적 곡선(curves.all)은 잠정
               'no_px': sorted({aid for aid, a in snaps[-1][1].items() for t in a['rows'] if not px.sorted.get(t)}) if snaps else [],   # 시세 이력이 통째로 없는 종목을 든 계좌 — 그 종목은 분모에서도 빠짐(평가 불가)
               'line': line, 'month': {'me': me, 'spy': sp, 'model': pk, 'model_label': pk_lab, **({'me_late': True} if any(d[:7] == today[:7] for d in late) else {})},
               'periods': table, 'curves': curves,
               'decisions': {'n': len(decs), 'scored': sum(1 for d in decs if d['h']), 'recent': decs[-30:]},
               'scoreboard_line': sb.get('line'),
               'how': 'core/wealth/perf.py — 보유 기준 일간 수익률(전날 보유×오늘 가격), 시간가중 누적, 현금 0%, 모아보기는 보는 날 환율 비중'}
    msum = {'v': 1, 'made': B.stamp(), 'asof_us': last_us,
            'ports': {pid: {'start': rows[0]['date'] if rows else None, 'nav': rows[-1]['nav'] if rows else None,
                            'periods': table.get(pid), 'holding': (trades_all[pid][-1].get('weights') if trades_all[pid] and trades_all[pid][-1].get('kind') == 'switch' else None)}
                      for pid, rows in ports.items()},
            'lines': port_lines, 'pending': pend_all,
            'compare': _safe_compare(L, ports, trades_all, port_lines, px, us_days, last_us, today, None, None, states),
            'how': '추천 뒤 처음 끝나는 미국장 종가 체결, 수수료 0, 배당 재투자, 새 버전이 나오면 그날 종가로 갈아탐'}
    if not dry:
        sd = os.path.join(L, 'wealth', 'score')
        os.makedirs(sd, exist_ok=True)
        with open(os.path.join(sd, 'daily.jsonl'), 'w', encoding='utf-8') as fh:
            for r in daily:
                fh.write(json.dumps(r, ensure_ascii=False) + '\n')
        B.write(os.path.join(sd, 'summary.json'), summary, mode=0o644)
        md = os.path.join(L, 'wealth', 'model')
        for pid, rows in ports.items():
            os.makedirs(os.path.join(md, pid), exist_ok=True)
            for name, data in (('nav.jsonl', rows), ('trades.jsonl', trades_all[pid])):
                with open(os.path.join(md, pid, name), 'w', encoding='utf-8') as fh:
                    for r in data:
                        fh.write(json.dumps(r, ensure_ascii=False) + '\n')
        with open(os.path.join(md, 'pending.jsonl'), 'w', encoding='utf-8') as fh:
            for r in pend_all:
                fh.write(json.dumps(r, ensure_ascii=False) + '\n')
        B.write(os.path.join(md, 'summary.json'), msum, mode=0o644)
    print(f'자산관리사 성적표·모델 포트: 시작 {start} · 범위 {len(acc)} · 포트 {len(ports)} · 기록 {len(daily)}줄 · 대기 {len(pend_all)} · 결정 {len(decs)}')
    return summary, msum


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['run', 'cal'])
    ap.add_argument('--ledger', default='.')
    ap.add_argument('--hub', default=B.HUB)
    ap.add_argument('--dry', action='store_true')
    ap.add_argument('--no-fetch', action='store_true')
    ap.add_argument('--today', default=None)
    a = ap.parse_args()
    if a.cmd == 'cal':
        cal_run(a.ledger, a.hub, a.dry, a.today)
    else:
        run(a.ledger, a.hub, a.dry, not a.no_fetch, a.today)


if __name__ == '__main__':
    main()
