#!/usr/bin/env python3
"""Seok's Bridge 재료 묶음 (토큰 0).

모든 앱의 공개 결과를 읽어 협의체가 읽을 묶음을 만든다.
  - core/bridge/bundle/<판 날짜>.md   사람과 AI가 읽는 요약(저장소에 남김)
  - /tmp/bridge/raw/<판 날짜>/*.json   원본(세션 안에서만, 저장소에 올리지 않음)

사용
  python3 core/bridge/bundle.py --check     자료가 다 들어왔는지만 보고, 다 왔으면 0, 아니면 1로 끝남
  python3 core/bridge/bundle.py             묶음 만들기(판 날짜는 한국 오늘)
  리허설(공개 안 함, 2026-11-30): --ed <판 날짜> --out <폴더> [--model-dir <폴더>]
    판 날짜를 정하고(미국 기준일 = 그 전 마지막 정규장), 묶음을 <폴더>/bundle.md, 원본을 /tmp/bridge/raw/<판>-rehearsal/에 쓴다.
    --model-dir가 있으면 state.json·view.json·nav.json·cards.json을 그 폴더에서 먼저 읽는다(그날 아침 상태 재현).

잠긴 앱(액티브 ETF 트래커)의 원자료는 읽지 않는다. Paper가 공개한 ETF 소식만 쓴다.
"""
import json, re, os, sys, glob, urllib.request, datetime as dt
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SITE = os.environ.get('SEOKS_SITE', 'https://seoks.app')  # 11/28 깃허브 Pages 멈춤 뒤 seoks.app(Cloudflare)을 읽는다
KST, NY = ZoneInfo('Asia/Seoul'), ZoneInfo('America/New_York')
CAL = json.load(open(os.path.join(ROOT, 'core', 'calendar.json'), encoding='utf-8'))['us']
def _arg(name):
    if name in sys.argv:
        i = sys.argv.index(name)
        return sys.argv[i + 1]
    return None


ED_ARG, OUT_DIR, MODEL_DIR = _arg('--ed'), _arg('--out'), _arg('--model-dir')
TODAY = dt.date.fromisoformat(ED_ARG) if ED_ARG else dt.datetime.now(KST).date()
ED = TODAY.isoformat()
RAW = f'/tmp/bridge/raw/{ED}' + ('-rehearsal' if OUT_DIR else '')


def mpath(name):
    """모델 파일 경로 — 리허설은 --model-dir 사본을 먼저."""
    if MODEL_DIR and os.path.exists(os.path.join(MODEL_DIR, name)):
        return os.path.join(MODEL_DIR, name)
    return os.path.join(ROOT, 'core/model', name)
os.makedirs(RAW, exist_ok=True)


def is_open(d):
    return d.weekday() < 5 and d.isoformat() not in CAL['closed']


def expected_us():
    """한국 시각 지금, 끝난 미국 정규장 중 가장 최근 날짜(--ed면 판 날짜 전 마지막 정규장)."""
    if ED_ARG:
        d = TODAY - dt.timedelta(days=1)
        while not is_open(d):
            d -= dt.timedelta(days=1)
        return d.isoformat()
    now = dt.datetime.now(NY)
    d = now.date()
    # 장 끝 문턱 = VIX 마감 16:15 ET(조기 폐장일 13:15). 예전 17시라 06:43 KST(뉴욕 16:43) 시작 때 하루 늦게 나왔다(12/2 신호 편지).
    cut = 13 * 60 + 15 if d.isoformat() in CAL.get('half_days', []) else 16 * 60 + 15
    if not (is_open(d) and now.hour * 60 + now.minute >= cut):
        d -= dt.timedelta(days=1)
        while not is_open(d):
            d -= dt.timedelta(days=1)
    return d.isoformat()


def get(path, name=None, local=None):
    try:
        if local and os.path.exists(os.path.join(ROOT, local)):
            d = json.load(open(os.path.join(ROOT, local), encoding='utf-8'))
        else:
            req = urllib.request.Request(f'{SITE}/{path}?t={int(dt.datetime.now().timestamp())}', headers={'User-Agent': 'seoks-bridge'})
            d = json.load(urllib.request.urlopen(req, timeout=40))
        if name:
            json.dump(d, open(f'{RAW}/{name}.json', 'w', encoding='utf-8'), ensure_ascii=False)
        return d
    except Exception as e:  # noqa
        return {'_error': str(e)}


US = expected_us()


def freshness():
    """자료별 (이름, 기대, 실제, 맞음)."""
    out = []
    pi = get('news/data/index.json')
    pl = pi.get('latest')
    if ED_ARG and pl and pl > ED and ED in (pi.get('list') or [x.get('date') for x in pi.get('editions', []) if isinstance(x, dict)]):
        pl = ED  # 리허설: 그 판 날짜 호가 있으면 그것을 쓴다
    out.append(('Paper', ED, pl, pl == ED))
    w = get('seoks/data/wind.json')
    out.append(('풍향계', US, (w.get('dates') or [None])[-1], (w.get('dates') or [None])[-1] == US))
    mt = json.load(open(os.path.join(ROOT, 'chart/data/market_turn.json')))
    out.append(('Picker 꼭지·바닥', US, mt.get('asof'), mt.get('asof') == US))
    t10 = json.load(open(os.path.join(ROOT, 'chart/data/top10.json')))
    # 12/1 사고: 장중(마감 1시간 전)에 만든 판도 asof는 그날이라 통과했다 → 만든 시각(made)이 미국 마감 + 3분 뒤여야 통과(O-hq-재발방지)
    _ok = t10.get('asof') == US
    try:
        from zoneinfo import ZoneInfo as _Z
        _cal = json.load(open(os.path.join(ROOT, 'core/calendar.json'), encoding='utf-8'))['us']
        _cl = _cal.get('half_close', '13:00') if US in (_cal.get('half_days') or []) else _cal.get('close', '16:00')
        _close = dt.datetime.combine(dt.date.fromisoformat(US), dt.time(*map(int, _cl.split(':'))), _Z('America/New_York')) + dt.timedelta(minutes=3)
        if _ok and t10.get('made') and dt.datetime.fromisoformat(t10['made'].replace('Z', '+00:00')) < _close:
            _ok = False
    except Exception:
        pass
    out.append(('Picker 판정', US, f"{t10.get('asof')} (만든 때 {t10.get('made')})", _ok))
    # 모델(12/2부터 규칙 모델 셋 — core/model/target, 서버 bridge-target 06:20·06:36): 마지막 미국 거래일 마감으로 계산했나
    try:
        _tj = json.load(open(os.path.join(ROOT, 'core/model/target/today.json'), encoding='utf-8'))
    except Exception:  # noqa
        _tj = {}
    out.append(('규칙 모델', US, f"{_tj.get('date')} (만든 때 {_tj.get('made')})" if _tj.get('date') else None, _tj.get('date') == US))
    # TOP100: 일봉은 매일(신선도 감시 top100_daily), 펀더 표(top100.json snap)는 실적 갱신 화·목·토에만 바뀐다.
    # 예전에는 snap == 미국 날짜를 요구해 화요일 아침마다 '늦음'이 되었다(2026-11-30 리허설에서 고침).
    # 묶음이 쓰는 것은 top100.json(펀더·기간 수익률)뿐이라 펀더가 7일 안이면 통과. 일봉 날짜는 참고로만 보인다
    # (신선도 감시가 06:45·07:40에 돌고 TOP100 일봉은 06:52라, 일봉을 막는 조건으로 두면 07:40 전에는 늘 '늦음').
    tp = get('top100/data/top100.json')
    snap = (tp.get('snap') or '')[:10]
    try:
        fs = json.load(open(os.path.join(ROOT, 'core/fresh/status.json'), encoding='utf-8'))
        daily = next((i.get('actual') for i in fs.get('items', []) if i.get('id') == 'top100_daily'), None)
    except Exception:  # noqa
        daily = None
    fund_ok = bool(snap) and (dt.date.fromisoformat(US) - dt.date.fromisoformat(snap)).days <= 7
    out.append(('TOP100', US, f'일봉 {daily} · 펀더 {snap}', fund_ok))
    return out


def fmt(x, n=2):
    if x is None:
        return '–'
    if isinstance(x, float):
        return f'{x:,.{n}f}'
    return str(x)


XMAP = [('10년물', 'us10y'), ('VIX', 'vix'), ('S&P 500', 'spx'), ('나스닥', 'ixic'), ('달러인덱스', 'dxy'), ('코스피', 'kospi')]


def _num(x):
    m = re.search(r'[-+]?\d[\d,]*\.?\d*', str(x or ''))
    return float(m.group().replace(',', '')) if m else None


def xcheck(p, bd):
    """같은 지표 다른 값 — Paper 매크로 지표 ↔ 현황판 숫자판(11/30 리허설 5번 대안 ②). 값은 바꾸지 않고 묶음에 표시만."""
    ind = {m.get('label', ''): m for m in (p.get('macro') or {}).get('indicators', [])}
    bi = bd.get('indices') or {}
    out = []
    for lab, key in XMAP:
        pm = next((v for k, v in ind.items() if lab in k), None)
        bv = bi.get(key)
        if not pm or not isinstance(bv, dict):
            continue
        a, b = _num(pm.get('value')), _num(bv.get('close'))
        ca, cb = _num(pm.get('change')), _num(bv.get('chg', bv.get('chg_bp')))
        why = []
        if a and b and abs(a - b) / abs(b) > 0.003:
            why.append(f'값 Paper {a:g} ↔ 현황판 {b:g}')
        if ca and cb and (ca > 0) != (cb > 0):
            why.append(f'하루 변화 방향 반대(Paper {pm.get("change")} ↔ 현황판 {cb:g})')
        elif ca is not None and cb is not None and key != 'us10y' and abs(ca - cb) > 1.0:
            why.append(f'하루 변화 Paper {pm.get("change")} ↔ 현황판 {cb:g}%')
        if why:
            out.append(f'{lab}: ' + ', '.join(why))
    if not out:
        return '- 같은 지표 대조(Paper ↔ 현황판): 어긋난 것 없음'
    return ('- **같은 지표 다른 값**(Paper ↔ 현황판, 기준 시각이 다를 수 있음 — 본문에는 COMMITTEE.md 0절대로 금리·VIX·지수는 Paper 마감 값, '
            '현황판 값을 쓰면 날짜·출처를 붙인다): ' + ' · '.join(out))


def vix_alarm(p, bd):
    """VIX가 원천마다 다르면 묶음 머리 경고(O-hq-12월2일준비 ② — 12/1 Paper 21.49·숫자판 21.82·최종 21.96).
    VIX 최종값은 16:15 ET(겨울 06:15 KST) 뒤라 06시 초반에 받은 값은 마감 직후 값일 수 있다."""
    pm = next((m for m in (p.get('macro') or {}).get('indicators', []) if 'VIX' in str(m.get('label', ''))), None)
    vals = [('Paper 지표 칸', _num((pm or {}).get('value')), None), ('현황판 숫자판', _num(((bd.get('indices') or {}).get('vix') or {}).get('close')), bd.get('generated'))]
    db = get('seoks/data/db/vix.json', 'vix_db')
    dd, dv = (db.get('d') or [None])[-1], (db.get('v') or [None])[-1]
    if dd == US and dv is not None:
        vals.append(('풍향계 DB', float(dv), db.get('updated')))
    got = [(n, v, t) for n, v, t in vals if v]
    if len(got) < 2 or max(v for _, v, _ in got) / min(v for _, v, _ in got) - 1 <= 0.003:
        return None
    return ('> **⚠ 경고 — VIX 값이 원천마다 다름(같은 지표 다른 값)**: ' + ' · '.join(f'{n} {v:g}' + (f'({t})' if t else '') for n, v, t in got) +
            f'. VIX 최종값은 미국 {US} 16:15 ET(겨울 06:15 KST) 뒤에 나온다 — 06시 초반에 받은 값은 마감 직후 값일 수 있다. '
            '본문에 VIX를 쓰면 가장 늦게 받은 최종값(풍향계 DB가 있으면 그 값)을 쓰고 출처·시각을 붙이며, 다른 판(Paper·현황판)과 다르다는 것을 확인 못 함 항목에 남긴다.\n')


def main():
    fr = freshness()
    if '--check' in sys.argv:
        for r in fr:
            print(('O ' if r[3] else 'X ') + f'{r[0]}: 기대 {r[1]}, 실제 {r[2]}')
        sys.exit(0 if all(r[3] for r in fr) else 1)

    L = []
    A = L.append
    A(f'# Seok\'s Bridge 재료 묶음 — {ED} 판 (미국 {US} 종가 기준)\n')
    A('만든 곳: core/bridge/bundle.py (코드). 숫자는 이 묶음에서만 인용한다. 원본 JSON은 ' + RAW + '/ 에 있다.\n')
    A('## 0. 자료 신선도\n')
    for r in fr:
        A(f'- {"정상" if r[3] else "늦음"} · {r[0]}: 기대 {r[1]}, 실제 {r[2]}')
    fs = get('core/fresh/status.json', 'fresh', local='core/fresh/status.json')
    late = [i for i in fs.get('items', []) if i.get('state') != 'ok']
    A(f'- 신선도 감시(core-fresh, {fs.get("checked_at")}): ' + ('늦은 자료 없음' if not late else ', '.join(f"{i['app']}({i['state']})" for i in late)))

    # ---------------- Paper
    pi = get('news/data/index.json', 'paper_index')
    pdate = pi.get('latest')
    if ED_ARG and pdate and pdate > ED:
        pdate = ED
    p = get(f'news/data/editions/{pdate}.json', 'paper')
    PL = f'{SITE}/news/#/{pdate}'
    A(f'\n## 1. Seok\'s Paper {pdate} 제{p.get("issue")}호 — 링크 {PL}\n')
    A(f'**1면**: {p.get("lead")}\n')
    col = p.get('column') or {}
    A(f'**총평 「{col.get("title")}」** ({PL}/column): {col.get("standfirst")}')
    for c in col.get('cards', []):
        A(f'- [{c.get("tag")}] {c.get("title")} — {c.get("num")}: {c.get("text")}')
    for k in ('signals', 'actions'):
        if col.get(k):
            A(f'- {k}: ' + json.dumps(col[k], ensure_ascii=False)[:1500])
    A('\n**핫이슈**')
    for i, h in enumerate(p.get('hot', []), 1):
        keys = ', '.join(f"{x['label']} {x['value']}" for x in h.get('key', []))
        A(f'- h{i} 「{h.get("title")}」 ({PL}/hot/h{i}) {h.get("summary")} [{keys}] 종목: {",".join(h.get("tickers", []))} · 확인도 {h.get("confidence")}')
    A('\n**매크로 지표**: ' + '; '.join(f"{m['label']} {m['value']} ({m.get('change','')})" for m in (p.get('macro') or {}).get('indicators', [])))
    for i, m in enumerate((p.get('macro') or {}).get('cards', (p.get('macro') or {}).get('news', []))[:8], 1):
        if isinstance(m, dict):
            A(f'- m{i} {m.get("title") or m.get("headline")}: {(m.get("summary") or m.get("text") or "")[:300]}')
    soc = (p.get('social') or {}).get('debate') or {}
    if soc:
        A(f'\n**시장 논쟁** 「{soc.get("title")}」')
        for pos in soc.get('positions', []):
            A(f'- {pos.get("label")} ({pos.get("share")}%): {pos.get("claim")}')
    er = p.get('earnings') or {}
    A(f'\n**실적** ({er.get("range")}): {er.get("lead")} · 통계 {er.get("stats")}')
    for r in er.get('reported', [])[:20]:
        A(f'- {r.get("ticker")} {r.get("date")} {r.get("result")} EPS {r.get("epsSurprise")} 매출 {r.get("revSurprise")} 주가 {r.get("change")} {r.get("note","")}')
    up = er.get('upcoming') or []
    if up:
        A('- 다가오는 실적: ' + '; '.join(f"{u.get('ticker')} {u.get('date')}" for u in up[:25] if isinstance(u, dict)))
    A('\n**개별 기업**')
    for c in (p.get('company') or {}).get('cards', [])[:12]:
        A(f'- {c.get("ticker")} {c.get("headline")}: {(c.get("what") or "")[:260]}')
    A('\n**리포트·추천 읽을거리**')
    for c in p.get('picks', [])[:8]:
        A(f'- 「{c.get("title")}」 {(c.get("summary") or "")[:400]} 종목 {",".join(c.get("tickers", []))}')

    # ---------------- 현황판
    w = get('seoks/data/wind.json', 'wind')
    zl = w.get('zones', [])
    zone = lambda v: [z['name'] for z in zl if v >= z['from']][-1]
    A(f'\n## 2. 증시 풍향계·현황판 — 링크 {SITE}/seoks/?tab=wind\n')
    A(f'공식: {w.get("formula")}. 최근 10일(날짜 점수 백분위 심리 유동성):')
    for d, v, pc, s, q in list(zip(w['dates'], w['w'], w['pct3y'], w['sent'], w['liq']))[-10:]:
        A(f'- {d} {v} ({zone(v)}) 3년 {pc}백분위 · 심리 {s} · 유동성 {q}')
    st = (w.get('stats') or {}).get('spx', {})
    cz = zone(w['w'][-1])
    for h in ('20', '60'):
        if h in st and cz in st[h]:
            A(f'- 지금 구간 "{cz}"의 과거 S&P 500 {h}거래일 뒤: 평균 {st[h][cz]["mean"]}%, 승률 {st[h][cz]["win"]}% (n={st[h][cz]["n"]}); 전체 평균 {st[h]["전체"]["mean"]}%')
    A(f'- 앞을 맞히는 힘(순위상관, S&P 500): {w.get("lead", {}).get("spx", {}).get("fwd")}')
    cm = get(f'seoks/data/comments/{US}.json', 'wind_comment')
    ww = cm.get('wind') or {}
    if ww:
        A(f'- 현황판 코멘트: {ww.get("headline")} / {ww.get("verdict")}')
        for k, v in (ww.get('guide') or {}).items():
            A(f'  - {k}: {v}')
        for pt in ww.get('points', []):
            A(f'  - {pt.get("h")}: {pt.get("t")}')
        for sc in ww.get('scenarios', [])[:4]:
            A(f'  - 시나리오: {json.dumps(sc, ensure_ascii=False)[:300]}')
    for k in ('oneliner', 'tc_conclusion', 'lq_conclusion'):
        if cm.get(k):
            A(f'- {k}: {cm[k] if isinstance(cm[k], str) else json.dumps(cm[k], ensure_ascii=False)[:400]}')
    bd = get(f'seoks/data/board/{US}.json', 'board')
    if 'indices' in bd:
        A('- 지수: ' + '; '.join(f"{k} {v.get('close')} ({v.get('chg', v.get('chg_bp'))})" for k, v in bd['indices'].items()))
        A('- 시장 폭: ' + json.dumps(bd.get('breadth'), ensure_ascii=False))
        A('- 업종 성적: ' + json.dumps(bd.get('sector_perf'), ensure_ascii=False)[:1200])
        A('- 산업 상위: ' + json.dumps(bd.get('ind_top'), ensure_ascii=False)[:600])
        A('- 산업 하위: ' + json.dumps(bd.get('ind_bottom'), ensure_ascii=False)[:600])
        A('- 대형주: ' + json.dumps(bd.get('mega'), ensure_ascii=False)[:900])
    A(xcheck(p, bd))
    va = vix_alarm(p, bd)
    if va:
        L.insert(2, va)   # 묶음 머리(첫 절 앞) — 자리별 묶음에도 그대로 실린다
        print('주의 · ' + va[2:120])

    # ---------------- Picker
    mt = json.load(open(os.path.join(ROOT, 'chart/data/market_turn.json')))
    json.dump(mt, open(f'{RAW}/market_turn.json', 'w'), ensure_ascii=False)
    tr = mt.get('turn', {})
    A(f'\n## 3. Seok\'s Picker — 꼭지·바닥 점검 (링크 {SITE}/chart/)\n')
    A(f'- 국면 {tr.get("phase")} · SPY 고점 대비 {tr.get("spy_dd")}% · QQQ {tr.get("qqq_dd")}%')
    A(f'- 꼭지 점수 {tr.get("top_score")} ({tr.get("top_band")}) 구성 {tr.get("top_items")}')
    A(f'- 바닥 점수 {tr.get("bottom_score")} ({tr.get("bottom_band")}) 구성 {tr.get("bottom_items")}')
    A(f'- 권고 노출 {tr.get("exposure")}% (범위 {tr.get("exposure_range")}) — {tr.get("exposure_note")}')
    A(f'- 사실: {json.dumps(tr.get("facts"), ensure_ascii=False)}')
    A(f'- FTD: {json.dumps(tr.get("ftd"), ensure_ascii=False)[:500]}')
    for k in ('lead50', 'lead_bo', 'near_hi_share'):
        A(f'- {k}: {mt.get(k)}')
    t10 = json.load(open(os.path.join(ROOT, 'chart/data/top10.json')))
    A(f'- 오늘의 TOP10 종가 판정 규칙: {json.dumps(t10.get("rule"), ensure_ascii=False)[:400]}')
    A(f'- 종가 TOP 선정: {t10.get("picks_close")} · 개수 {t10.get("counts")}')
    # 사요? 마요?는 2026-12-02 폐지(O-picker-사요폐지) — 묶음에 넣지 않는다(기록 chart/data/sayo/는 그대로)

    # ---------------- 종목 표 (Picker + TOP100)
    tp = get('top100/data/top100.json', 'top100')
    rows = {r['t']: r for r in tp.get('rows', [])}
    uni = set(t10.get('picks_close') or [])
    for h in p.get('hot', []):
        uni |= set(h.get('tickers', []))
    for c in (p.get('company') or {}).get('cards', []):
        if c.get('ticker'):
            uni.add(c['ticker'])
    st_ = json.load(open(mpath('state.json'))) if os.path.exists(mpath('state.json')) else {}
    for m in (st_.get('models') or {}).values():
        uni |= set(m.get('pos', {}))
    uni |= {'NVDA', 'MSFT', 'AAPL', 'AMZN', 'GOOGL', 'META', 'AVGO', 'TSM', 'MU', 'LLY', 'CRWD', 'PANW', 'BE', 'VRT', 'ANET', 'ASML', 'ORCL', 'PLTR', 'CEG', 'GEV', 'XOM', 'CVX', 'JPM', 'V', 'COST', 'WMT', 'UNH', 'ABBV'}
    A(f'\n## 4. 종목 표 — 기술(Picker) + 펀더(TOP100, 펀더·기간 수익률 기준 {(tp.get("snap") or "")[:10]})\n')
    A('열: 종목 | 가격 1일% | Picker 국면·판정·상승확률·200일선 거리·RSI·SEPA | 지지/저항 | TOP100 1주·1달·3달·연초% | 선행PER·영업이익률·매출성장·EPS성장 | 목표가·의견·실적일 | 링크')
    for t in sorted(uni):
        f = os.path.join(ROOT, f'chart/data/t/{t}.json')
        pk = json.load(open(f)) if os.path.exists(f) else None
        r = rows.get(t)
        if not pk and not r:
            continue
        seg = [t]
        if pk:
            tr_, md = pk.get('trend', {}), pk.get('model', {})
            lv = pk.get('levels', {})
            sp = ','.join(str(x['price']) for x in lv.get('supports', [])[:2])
            rs = ','.join(str(x['price']) for x in lv.get('resistances', [])[:2])
            seg.append(f"{pk.get('price')} {pk.get('chg1d')}%")
            seg.append(f"{pk.get('phase')}·{md.get('verdict')}·상승{md.get('p_up')}%·200일 {tr_.get('dist200')}%·RSI {tr_.get('rsi14')}·SEPA {pk.get('sepa', {}).get('verdict')}")
            seg.append(f'지지 {sp} / 저항 {rs}')
        if r:
            seg.append(f"{r.get('r1w')}·{r.get('r1m')}·{r.get('r3m')}·{r.get('ytd')}")
            seg.append(f"{r.get('fpe')}·{r.get('om')}·{r.get('sg')}·{r.get('eg')}")
            seg.append(f"{r.get('tgt')}·{r.get('rec')}·{r.get('earn')}")
        seg.append(f'{SITE}/chart/#{t}' + (f' · {SITE}/top100/#co-{t.lower()}' if r else ''))
        A('- ' + ' | '.join(str(s) for s in seg))

    # ---------------- SEOKONOMY
    ski = get('news/seokonomy/data/index.json', 'seokonomy_index')
    sd = ski.get('latest')
    sk = get(f'news/seokonomy/data/{sd}.json', 'seokonomy')
    A(f'\n## 5. SEOKONOMY {sd} (주간) — 링크 {SITE}/news/seokonomy/\n')
    rd = sk.get('reading') or {}
    A(f'- 「{rd.get("title")}」 {rd.get("standfirst")}')
    for g in rd.get('glance', []):
        A(f'  - {g.get("label")}: {g.get("text")}')
    A('- 다음에 볼 것: ' + ' / '.join(rd.get('next_watch', [])))
    A('- 사볼 만한 후보: ' + '; '.join(f"{b['ticker']}(선행PER {b.get('fpe')}, 목표 여력 {b.get('upside')}%, RS {b.get('rs_rating')})" for b in sk.get('buy', [])))
    A('- 조심할 후보: ' + '; '.join(f"{b['ticker']}({b.get('change_week')})" for b in sk.get('sell', [])))

    # ---------------- 13F
    g = get('guru13f/data/stats.json', 'guru13f')
    A(f'\n## 6. 구루 13F — 링크 {SITE}/guru13f/\n')
    if isinstance(g, list) and g:
        A(f'- 최신 분기 {g[0].get("latest")}, 가격 기준 {g[0].get("price_asof")}. 분기 자료라 오늘 판단에는 배경으로만 쓴다.')
    A('\n## 7. 액티브 ETF 트래커 — 잠긴 앱이라 원자료는 쓰지 않는다. Paper의 ETF 소식만 근거로 쓸 수 있다(링크 ' + f'{PL}/etf).')

    # ---------------- 모델 포트폴리오(2026-12-02 선생님 결정: 협의체 모델 둘을 지우고 규칙 모델 셋으로 — core/model/target)
    A('\n## 8. 모델 포트폴리오 — 규칙 모델 셋 (core/model/target, 협의체는 주문하지 않는다)\n')
    try:
        tj = json.load(open(os.path.join(ROOT, 'core/model/target/today.json'), encoding='utf-8'))
        lv = json.load(open(os.path.join(ROOT, 'core/model/target/live.json'), encoding='utf-8'))
        A(f"- {tj.get('date')} 미국 마감 기준 다음 장 비중(만든 때 {tj.get('made')}). 실전 추적은 {lv.get('start')} 종가 100에서 시작.")
        for k, p in tj.get('portfolios', {}).items():
            v = p.get('validation', {}); l_ = p.get('live', {})
            A(f"- {k}: 목표 연 {p['target']:.0%}·낙폭 한도 −{p['cap']:.0%}. 로직: {p.get('logic')}")
            A(f"  - 다음 장 {p.get('holdings')} 노출 {p.get('exposure')} · 낙폭 단계 {p.get('stage')}(규칙 고점 대비 −{p.get('model_drawdown', 0):.1%}) · 실전 {l_.get('ret')} 고점 대비 −{l_.get('drawdown')}")
            A(f"  - 검증: 2007~ 연 {v.get('oos', [0, 0])[0]:.1%}·−{v.get('oos', [0, 0])[1]:.1%}, 최근 10년 연 {v.get('ten', [0, 0])[0]:.1%}·−{v.get('ten', [0, 0])[1]:.1%}")
        A(f"- 시장 신호: {tj.get('signals')}")
        if tj.get('changes'):
            A(f"- 최근 설정 변경: {tj['changes'][-1]}")
        A('- 총평 안에서는 모델 이야기를 쓰지 않는다(Model Portfolio 화면이 이 자료로 스스로 그린다). orders.json은 빈 목록으로 낸다.')
    except Exception as e:
        A(f'- 규칙 모델 자료를 읽지 못함({e})')

    # ---------------- 어제 논설과 채점할 조건
    A('\n## 9. 지난 논설과 채점할 조건\n')
    # 판 날짜보다 앞선 판만(수정판·리허설이 자기 판을 '지난 판'으로 읽지 않게 — 2026-11-30 리허설에서 고침)
    eds = sorted(f for f in glob.glob(os.path.join(ROOT, 'core/bridge/editions/2*.json')) if os.path.basename(f)[:10] < ED)
    if eds:
        e = json.load(open(eds[-1], encoding='utf-8'))
        A(f"- {e.get('edition')} 판단: {e.get('headline')} / 국면 {e.get('stance')} / 노출 {e.get('exposure')}")
        for f in e.get('falsifiers', []):
            A(f'  - 조건: {json.dumps(f, ensure_ascii=False)}')
    else:
        A('- 첫 판이라 없음')

    # ---------------- 토스증권·한국투자증권 (두 번째 원천 — core/toss/read.py로만, 없으면 건너뜀)
    try:
        sys.path.insert(0, os.path.join(ROOT, 'core', 'bridge'))
        import toss_brief
        tl = toss_brief.lines()
    except Exception as e:  # noqa — 토스·한투 때문에 묶음이 멈추면 안 된다
        tl = []
        print(f'주의 · 토스·한투 요약 못 만듦: {e}')
    if tl:
        A('\n## 9-1. 토스증권·한국투자증권 (두 번째 원천 · 첫 달은 참고만 — 근거 문장에 출처 "토스증권"·"한국투자증권")\n')
        L.extend(tl)

    # ---------------- 매크로 보조판·사건 확률판 (O-hq-핵심매크로-즉시 12/3 — 점수 밖 참고, 없으면 건너뜀)
    try:
        mb = get('core/series/us_macro_board.json', 'macro_board', local='core/series/us_macro_board.json')
        od = get('core/data/odds.json', 'odds', local='core/data/odds.json')
        ml = []
        for c in (mb.get('cards') or []):
            if c.get('lev_net_pct'):
                l, a = c['lev_net_pct'], c.get('am_net_pct') or {}
                ml.append(f"- {c.get('name')}: 헤지펀드 순포지션 {l.get('value')}%(3년 중 {l.get('pos_3y')}) · 운용사 {a.get('value')}%(3년 중 {a.get('pos_3y')}) · {c.get('report_date')} 기준")
            elif c.get('items'):
                ml.append(f"- {c.get('name')}: " + '; '.join(f"{x.get('term')} 응찰 {x.get('bid_to_cover')}배·{x.get('high_yield')}%" for x in c['items'][:4]))
            else:
                ex = ''.join(f" · {k} {c[k]}" for k in ('chg_4w', 'chg_13w_pct', 'max_60d') if c.get(k) is not None)
                ml.append(f"- {c.get('name')}: {c.get('value')} {c.get('unit') or ''} · 1주 변화 {c.get('chg_1w')} · 3년 중 위치 {c.get('pos_3y')}{ex} · {c.get('date')} 기준")
        ql = []
        for q in (od.get('questions') or []):
            d = q.get('chg_1d_pp') if q.get('unit') == '확률' else q.get('chg_1d')
            src = ' / '.join(f"{n} {(q.get(k) or {}).get('now')}" for k, n in (('kalshi', 'Kalshi'), ('poly', 'Polymarket')) if q.get(k))
            ql.append(f"- {q.get('q')}: {q.get('now')} ({'확률' if q.get('unit') == '확률' else q.get('unit')}) · 하루 변화 {d}{'%p' if q.get('unit') == '확률' else ''}{' ★크게 움직임' if q.get('big_move') else ''} · 24시간 거래 ${q.get('vol24')} · {src}")
        if ml or ql:
            A(f"\n## 9-2. 매크로 보조판·사건 확률판 (점수 밖 참고 — 12/3 시험 통과 0, 판단 재료로만 · 보조판 {mb.get('updated')} · 확률 {od.get('updated')})\n")
            L.extend(ml)
            if ql:
                A('- 사건 확률(Kalshi·Polymarket 읽기만, 24시간 2만 달러 미만 뺌):')
                L.extend('  ' + x for x in ql)
    except Exception as e:  # noqa — 보조판 때문에 묶음이 멈추면 안 된다
        print(f'주의 · 매크로 보조판 못 읽음: {e}')

    # ---------------- 원인 카드(O-hq-원인카드 12/5 — 종목 원인은 풍향계 4절이 한 번만 찾고 여기서는 읽기만)
    try:
        wc = get(f'core/data/why/{US}.json', 'why', local=f'core/data/why/{US}.json')
        if wc.get('items') or wc.get('sectors'):
            A(f"\n## 9-3. 원인 카드 — 미국 {US} (core/data/why/, 풍향계 4절이 {wc.get('made')}에 씀 · 종목 원인은 이 문장 그대로, 따로 찾지 않는다)\n")
            for it in wc.get('items') or []:
                src = ', '.join(s.split('|')[0] for s in (it.get('src') or []))
                A(f"- {it.get('t')} {fmt(it.get('chg'))}% [{it.get('kind', '기타')}·{it.get('sure', '확인')}] {it.get('why')}" + (f" — {src}" if src else ''))
            for s in wc.get('sectors') or []:
                src = ', '.join(x.split('|')[0] for x in (s.get('src') or []))
                A(f"- [섹터] {s.get('s')}: {s.get('why')}" + (f" — {src}" if src else ''))
        else:
            A(f"\n## 9-3. 원인 카드 — 미국 {US} 카드 없음(풍향계 4절 전이거나 12/8 판 전). 원인이 꼭 필요한 종목만 자리 규칙대로 찾는다.\n")
    except Exception as e:  # noqa — 카드 때문에 묶음이 멈추면 안 된다
        print(f'주의 · 원인 카드 못 읽음: {e}')

    A('\n## 10. 일정\n')
    A(f'- 미국 휴장·조기 폐장(core/calendar.json): 휴장 {[d for d in CAL["closed"] if d >= US][:4]}, 조기 폐장 {CAL.get("half_days")}')
    A('- 확인된 일정(Paper·SEOKONOMY·모델 기록): 12/9 FOMC 결과, 12/9 AVGO 실적, 12/14 ORCL 실적, 12/17 MU 실적, 12/7 LLY 이노베이션 데이')

    A('\n## 11. 깊은 링크 규칙\n')
    A(f'- Paper: {SITE}/news/#/<날짜>/<탭>/<항목> (탭 column·hot·etf·macro·company·earnings, 항목 h1·m1 …)')
    A(f'- 현황판: {SITE}/seoks/?tab=<wind|board|ind|tc|lq>&date=<미국 날짜>')
    A(f'- Picker: {SITE}/chart/#<티커> · TOP100: {SITE}/top100/#co-<소문자 티커> · Stock: {SITE}/stock/#backtest')
    A(f'- SEOKONOMY: {SITE}/news/seokonomy/ · 13F: {SITE}/guru13f/ · ETF: {SITE}/etf-tracker/#today(잠김)')

    out = os.path.join(OUT_DIR, 'bundle.md') if OUT_DIR else os.path.join(ROOT, 'core/bridge/bundle', f'{ED}.md')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print(out, len('\n'.join(L)), '자')
    write_seats('\n'.join(L), out)


# 자리별 묶음(12/1 O-hq-12월1일판단 ⑥ — 분석가마다 필요한 절만, COMMITTEE.md 1절 표). 커밋하지 않는 /tmp에 둔다.
# 전체 묶음이 원본이고(publish.py 숫자 검사도 전체 묶음), 자리 묶음에 없는 절이 필요하면 전체 묶음에서 그 절만 찾아 읽는다.
SEATS = {'A': ['0', '1', '2', '5', '8', '9', '9-1', '9-2', '9-3', '10', '11'],
         'B': ['0', '1', '3', '4', '6', '7', '8', '9', '9-3', '10', '11'],
         'C': ['0', '2', '3', '8', '9', '9-1', '9-2', '9-3', '10', '11']}


def write_seats(text, out):
    import re
    parts = re.split(r'(?m)^(?=## )', text)
    head, secs = parts[0], {}
    for sec in parts[1:]:
        m = re.match(r'## (\d+(?:-\d+)?)\.', sec)
        secs.setdefault(m.group(1) if m else sec[:12], []).append(sec)
    d = os.path.join('/tmp/bridge/seat', os.path.basename(os.path.dirname(out)) if OUT_DIR else ED)
    os.makedirs(d, exist_ok=True)
    for seat, keep in SEATS.items():
        body = head + f'> 자리 {seat} 묶음 — 전체 묶음 {out} 에서 절 {", ".join(keep)}만 뽑음. 다른 절이 필요하면 전체 묶음에서 그 절만 찾아 읽는다.\n\n'
        body += ''.join(x for k in keep for x in secs.get(k, []))
        p = os.path.join(d, f'bundle-{seat}.md')
        open(p, 'w', encoding='utf-8').write(body)
        print(p, len(body), '자')


if __name__ == '__main__':
    main()
