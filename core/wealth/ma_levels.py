#!/usr/bin/env python3
"""자산관리사 이동평균선 가격표 (석스님 12/14 11:19·11:25 — "50일선에 닿으면 가격이 얼마가 되는지 현재 가격과 차이가 얼만지",
"코드로 자동화되게 하자~ 오류 없도록") — 서버 코드, 토큰 0.

  python3 core/wealth/ma_levels.py run --ledger <seoks-ledger> [--hub <허브>] [--dry]
    매 거래일 종가 갱신 뒤(jobs.json wealth-ma-levels — 미국 07:45·국내 16:50, 포트가 바뀌면 wealth-port-sync 뒤 바로).

대상: 보유 종목 + 걸어 둔 트리거 대상(티커 모양만) + SPY·QQQ. 시세는 공동 시세 풀(core/data/prices.py)만 — 국내 6자리는 .KS → .KQ 순서로
찾고, 풀에 없으면 허브 stock/data/px(같은 풀이 만든 사본)를 읽는다. 새 복사본을 만들지 않는다.
→ 장부 wealth/ma_levels.json {made, how, tickers: {티커: {asof, close, cur, fresh, expect, warn[], ma: {"50": {level, diff, pct}|null, …(20·50·60·100·120·150·200)}}}}
   diff = 선 가격 − 현재가(종가), pct = (선 ÷ 현재가 − 1) × 100. 부호 하나로 통일: '현재가보다 −6.35달러'면 선이 지금 값보다 아래.
문구는 틀 하나(phrase·annotate) — 화면(wealth/book.js maNote)·텔레그램·판단 글이 같은 틀로 숫자를 끼운다(손으로 쓰는 숫자 0).
검증: ① 기준일이 그 시장의 마지막 거래일보다 앞서면 fresh=false → 숫자 대신 '종가 갱신 전'
      ② 거래일이 모자라 그 선을 못 내면 null → '계산 불가'  ③ 최근 200거래일 안 하루 ±25% 넘는 틈(분할·이상값 의심) → warn 'gap'
실패는 조용히 넘기지 않음: 로그 + 장부 알림(wealth/alerts.jsonl, 텔레그램 길) + 공개 hq 편지(종목 없이 개수만), 끝 코드 1.
"""
import argparse, datetime as dt, json, os, re, sys
from decimal import Decimal, ROUND_HALF_UP

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wbase as B  # noqa: E402

LINES = (20, 50, 60, 100, 120, 150, 200)
GAP_PCT = 25.0
KR6 = re.compile(r'^[0-9][0-9A-Z]{5}$')
MA_RE = re.compile(r'(?<![0-9])(20|50|60|100|120|150|200)일\s?(?:이동평균)?선(?!\s?\()')


def is_kr(t):
    t = str(t or '').upper()
    return bool(KR6.match(t)) or t.endswith(('.KS', '.KQ'))


def cur_of(t):
    return 'KRW' if is_kr(t) else 'USD'


def compute(t, bars, expect=None):
    """bars: [{date, close}] → 한 종목 기록. expect: 이 날짜보다 앞선 기준일이면 fresh=false."""
    bars = sorted((b for b in bars or [] if b.get('close') is not None and b.get('date')), key=lambda b: b['date'])
    if not bars:
        return None
    c = [float(b['close']) for b in bars]
    last, asof = c[-1], str(bars[-1]['date'])[:10]
    rec = {'asof': asof, 'close': last, 'cur': cur_of(t), 'warn': [], 'ma': {}}
    rec['expect'] = str(expect) if expect else None
    rec['fresh'] = not (expect and asof < str(expect))
    if not rec['fresh']:
        rec['warn'].append('stale')
    tail = c[-201:]
    jumps = [i for i in range(1, len(tail)) if tail[i - 1] > 0 and abs(tail[i] / tail[i - 1] - 1) * 100 > GAP_PCT]
    if jumps:
        rec['warn'].append('gap')
        rec['gap_at'] = str(bars[len(c) - len(tail) + jumps[-1]]['date'])[:10]
    dp = 0 if rec['cur'] == 'KRW' else 2
    rec['close'] = hround(last, dp)
    for n in LINES:
        if len(c) < n or last <= 0:
            rec['ma'][str(n)] = None
            continue
        lv = hround(sum(c[-n:]) / n, dp)
        # 보이는 자리에서 미리 반올림(사사오입) — 화면 JS·텔레그램이 같은 숫자를 찍고, 선 − 현재가가 보이는 두 값과 딱 맞게
        rec['ma'][str(n)] = {'level': lv, 'diff': hround(lv - rec['close'], dp), 'pct': hround((sum(c[-n:]) / n / last - 1) * 100, 1)}
    return rec


def hround(v, dp):
    """사사오입(0.5는 0에서 먼 쪽) — 파이썬 round의 짝수 맞춤·부동소수 끝자리 차이를 없앰."""
    q = Decimal(1).scaleb(-dp)
    r = Decimal(repr(float(v))).quantize(q, rounding=ROUND_HALF_UP)
    return int(r) if dp == 0 else float(r)


def _money(v, cur):
    if cur == 'KRW':
        return f'{v:,.0f}원'
    return f'{v:,.2f}달러'


def _signed(v, cur):
    s = '+' if v > 0 else '−' if v < 0 else '±'
    return f'{s}{_money(abs(v), cur)}'


def phrase(n, rec):
    """'50일선(182.40달러, 현재가보다 −6.35달러 · −3.4%)' — 종가가 묵었거나 계산이 안 되면 숫자 대신 그 까닭."""
    n = int(n)
    if not rec:
        return f'{n}일선(시세 없음)'
    m = (rec.get('ma') or {}).get(str(n))
    if not rec.get('fresh', True):
        return f'{n}일선(종가 갱신 전 — 기준 {rec.get("asof")})'
    if not m:
        return f'{n}일선(계산 불가 — 거래일 모자람)'
    cur = rec.get('cur') or 'USD'
    p = m['pct']
    ps = f'{"+" if p > 0 else "−" if p < 0 else "±"}{abs(p):.1f}%'
    tail = ' · 이상값 의심' if 'gap' in (rec.get('warn') or []) else ''
    return f'{n}일선({_money(m["level"], cur)}, 현재가보다 {_signed(m["diff"], cur)} · {ps}{tail})'


def annotate(text, rec, asof_note=False):
    """글 속 'N일선'마다 바로 뒤에 (선 가격, 현재가 대비 차이)를 끼운다. 이미 괄호가 붙은 곳은 그대로(두 번 돌려도 같음).
    LINES 밖의 선은 rec에 없으니 '계산 불가'."""
    if not text or not rec:
        return text
    out = MA_RE.sub(lambda mo: phrase(mo.group(1), rec), str(text))
    if asof_note and out != text:
        out += f' (종가 기준 {rec.get("asof")})'
    return out


def targets(L):
    H = B.holdings(L)
    syms = set(B.held_tickers(H)) | {'SPY', 'QQQ'}
    tj = B.load(os.path.join(L, 'wealth', 'triggers.json'), {}) or {}
    for x in (tj.get('triggers') if isinstance(tj, dict) else tj) or []:
        t = str((x or {}).get('target') or '').split(':')[-1].strip()
        if t and B.TICK_RE.match(t) and t.lower() not in ('vix', 'a50', 'fg', 'top_score'):
            syms.add(t)
    return sorted(s for s in syms if B.TICK_RE.match(s))


def _px_file(hub, t):
    f = B.load(os.path.join(hub, 'stock', 'data', 'px', f'{t}.json'))
    if not isinstance(f, dict) or not f.get('c'):
        return []
    d0 = int(f['d0'])
    d = dt.date(d0 // 10000, d0 // 100 % 100, d0 % 100)
    out = [{'date': d.isoformat(), 'close': float(f['c'][0])}]
    for step, c in zip(f.get('dd') or [], f['c'][1:]):
        d = d + dt.timedelta(days=int(step))
        out.append({'date': d.isoformat(), 'close': float(c)})
    return out


def fetch(hub, syms, t):
    """→ {티커: (bars, 풀 기호)} — 풀 먼저(국내 6자리는 .KS·.KQ), 없으면 허브 px 사본."""
    sys.path.insert(0, os.path.join(hub, 'core', 'data'))
    import prices as P
    ask = []
    for s in syms:
        ask += [s + '.KS', s + '.KQ'] if KR6.match(s.upper()) else [s]
    got = {}
    try:
        r = P.get_daily(sorted(set(ask)), since=(t.date() - dt.timedelta(days=420)).isoformat(), app='wealth', allow_fetch=False)
        got = {k: list(v) for k, v in (r or {}).items() if v}
    except Exception as e:  # noqa: BLE001
        print(f'시세 풀 못 읽음: {type(e).__name__}')
    out = {}
    for s in syms:
        for k in ([s + '.KS', s + '.KQ'] if KR6.match(s.upper()) else [s]):
            if got.get(k):
                out[s] = (got[k], k)
                break
        else:
            b = _px_file(hub, s)
            if b:
                out[s] = (b, s)
    return out, P


def run(L, hub, dry=False, t=None, data=None):
    """data: 시험용 {티커: bars} (주면 풀을 안 부름)."""
    t = t or B.now()
    syms = targets(L)
    P = None
    if data is None:
        got, P = fetch(hub, syms, t)
    else:
        got = {k: (v, k) for k, v in data.items()}
    tick, miss = {}, []
    for s in syms:
        if s not in got:
            miss.append(s)
            continue
        bars, key = got[s]
        exp = None
        if P is not None:
            try:
                exp = P.expected_date(key if not KR6.match(s.upper()) else s + '.KS', t)
            except Exception:  # noqa: BLE001
                exp = None
        r = compute(s, bars, exp)
        if r:
            tick[s] = r
        else:
            miss.append(s)
    stale = [s for s, r in tick.items() if not r['fresh']]
    gap = [s for s, r in tick.items() if 'gap' in r['warn']]
    nocalc = [s for s, r in tick.items() if r['ma'].get('50') is None]
    doc = {'made': B.stamp(t), 'how': '단순 이동평균 20·50·60·100·120·150·200일, 종가 기준 — diff = 선 − 현재가, pct = 선/현재가 − 1 (core/wealth/ma_levels.py)',
           'lines': list(LINES), 'tickers': tick,
           'check': {'n': len(syms), 'ok': len(tick) - len(stale), 'stale': len(stale), 'gap': len(gap), 'no_50': len(nocalc), 'missing': len(miss)}}
    bad = (not tick) or stale or miss
    if not dry:
        B.write(os.path.join(L, 'wealth', 'ma_levels.json'), doc, mode=0o644)
    print(f'자산관리사 이평선 가격표: {len(tick)}/{len(syms)}종목 · 묵음 {len(stale)} · 이상값 {len(gap)} · 50일선 불가 {len(nocalc)} · 시세 없음 {len(miss)}(이름 안 찍음)')
    if bad and not dry:
        warn(L, hub, doc['check'], stale + miss, t)
    return doc, (1 if not tick else 0)


def warn(L, hub, chk, names, t):
    """조용히 넘기지 않음 — 장부 알림(텔레그램 길, 종목 이름은 비공개 쪽만) + 공개 hq 편지(개수만), 하루 한 번."""
    day = f'{t:%Y-%m-%d}'
    B.queue_alert(L, {'id': B.alert_id('ma_levels', 'check', day + ('-am' if t.hour < 12 else '-pm')), 'src': 'ma_levels', 'kind': 'system', 'level': 'mid',
                      'title': '이평선 가격표 — 종가 갱신 전·시세 없음 종목이 있어요',
                      'push': f'이평선 가격표: 묵은 종가 {chk["stale"]} · 시세 없음 {chk["missing"]} — 그 종목은 숫자 대신 "종가 갱신 전"으로 보여요',
                      'tg': '이평선 가격표 점검\n  묵은 종가·시세 없음: ' + ', '.join(names[:12]), 'url': '/wealth/#act'})
    B.task_file(hub, 'hq', f'wealth-이평선-점검-{day}{"-am" if t.hour < 12 else "-pm"}', f"""# 자산관리사 이평선 가격표 점검 (자동 — 서버 wealth-ma-levels)
- 보낸 곳: wealth(서버 코드) · 받는 곳: hq · 급함: 다음 정기 · 종류: 경보
- 대상 {chk['n']} · 정상 {chk['ok']} · 묵은 종가 {chk['stale']} · 시세 없음 {chk['missing']} · 이상값 {chk['gap']} · 50일선 불가 {chk['no_50']}
- 화면·알림은 그 종목에 숫자 대신 '종가 갱신 전'·'계산 불가'를 보인다(옛 값을 최신인 척 쓰지 않음). 종목 이름은 비공개 장부 wealth/ma_levels.json.

## 막힌 것
- 공동 시세 풀 갱신(07:40 예비·국내 16:30)이 늦었는지 core/data 신선도 감시부터 본다.
""", t)


def load(L):
    return (B.load(os.path.join(L, 'wealth', 'ma_levels.json'), {}) or {}).get('tickers') or {}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['run'])
    ap.add_argument('--ledger', default='.')
    ap.add_argument('--hub', default=B.HUB)
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    _, code = run(os.path.abspath(a.ledger), os.path.abspath(a.hub), a.dry)
    sys.exit(code)


if __name__ == '__main__':
    main()
