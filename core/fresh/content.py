#!/usr/bin/env python3
"""신선도 '내용 기준' 검사 (O-hq-12월2일준비 ⑤, 2026-12-01 선생님 16:39 "신선도 체크도 정확하게 하고").

12/1 사고: Paper·풍향계는 발행 날짜가 맞아 신선도 'ok'였지만 안의 숫자가 묵었다
(Paper 코스피 = 11/27 값, VIX = 06:15 최종 전 값, 풍향계 10년물 = 11/27 관측). 그래서 날짜가 아니라 지표별로 본다.

  지표      기대                                  어떻게 보나
  코스피    마지막 한국 거래일(발행 날 전날까지)   발행 값 ↔ 야후 ^KS11 그날 종가, Paper는 수집 파일(markets.json) 날짜도
  VIX       미국 장 날짜의 최종값(마감+15분 뒤)    발행 값 ↔ 야후 ^VIX 그날 종가(최종). 풍향계는 숫자판 만든 시각도 msg에
  10년물    미국 장 날짜(us_date)                 풍향계 asof.us10y, Paper markets ^TNX 날짜 + 값 ↔ 야후 ^TNX(3bp)
  S&P 500   미국 장 날짜                          값 ↔ 야후 ^GSPC(0.05%), Paper markets ^GSPC 날짜
  공포·탐욕 미국 장 날짜                          풍향계 asof.fg, Paper 매크로 'CNN' 숫자 칸의 'M/D 관측'
어긋나면 state 'warn'·sev 'high'(공포·탐욕은 ④ 규칙 — 늦으면 전날 값으로 굳히고 준비표에만 — 이라 'mid'),
msg에 지표 이름·발행 값·기대 날짜(와 기준 값, 발행 값이 어느 날 값인지).
기준 시세는 야후에서 바로(공동 시세 풀은 06:12 회차가 VIX 최종 전 봉을 담을 수 있어 쓰지 않음 — 야후가 안 되면 풀).
Bridge는 구조화된 숫자가 없어 판 글(lede·review·changes)에서 'VIX는 21.49' 꼴만 읽는다.

  python3 core/fresh/content.py [--now 2026-12-01T07:15+09:00]   표준 출력으로 시험
  from content import rows   # check.py·ready.py
"""
import datetime as dt, json, os, re, sys, urllib.parse, urllib.request
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'core', 'tools'))
sys.path.insert(0, os.path.join(ROOT, 'core', 'data'))
import ghfetch  # noqa: E402

KST, ET = ZoneInfo('Asia/Seoul'), ZoneInfo('America/New_York')
CAL = json.load(open(os.path.join(ROOT, 'core', 'calendar.json'), encoding='utf-8'))
US_CLOSED, US_HALF = set(CAL['us']['closed']), set(CAL['us'].get('half_days') or [])
KR_CLOSED = set(CAL['kr']['closed'])
OWNER = 'hangseokemail-spec'
GH = f'https://{OWNER}.github.io'

# 지표: 기준 종목, 맞음 판단(abs 또는 rel), 화면 이름
IND = {
    'spx': ('^GSPC', ('rel', 0.0005), 'S&P 500'),
    'vix': ('^VIX', ('abs', 0.06), 'VIX'),
    'us10y': ('^TNX', ('abs', 0.03), '미 10년물'),
    'kospi': ('^KS11', ('rel', 0.0005), '코스피'),
}


def us_trading(d): return d.weekday() < 5 and d.isoformat() not in US_CLOSED
def kr_trading(d): return d.weekday() < 5 and d.isoformat() not in KR_CLOSED


def prev(d, ok):
    d -= dt.timedelta(days=1)
    while not ok(d):
        d -= dt.timedelta(days=1)
    return d


def us_close(d):
    h, m = (13, 0) if d.isoformat() in US_HALF else (16, 0)
    return dt.datetime.combine(d, dt.time(h, m), ET).astimezone(KST)


def num(s):
    try:
        return float(re.sub(r'[^\d.\-]', '', str(s)))
    except ValueError:
        return None


def _get(url):
    try:
        return json.loads(ghfetch.get_bytes(url, 30, {'User-Agent': 'seoks-fresh-content', 'Cache-Control': 'no-cache'}).decode('utf-8'))
    except Exception:
        return None


def _private(repo, path):
    """비공개 저장소(news-data) 파일 — API 토큰으로. 없거나 못 읽으면 None(검사 일부만 건너뜀)."""
    tok = os.environ.get('GITHUB_TOKEN') or os.environ.get('GH_TOKEN') or ''
    if not tok:
        return None
    u = f'https://api.github.com/repos/{OWNER}/{repo}/contents/{urllib.parse.quote(path)}'
    h = {'User-Agent': 'seoks-fresh-content', 'Accept': 'application/vnd.github.raw', 'Authorization': 'Bearer ' + tok}
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers=h), timeout=30) as r:
            return json.loads(r.read())
    except Exception:
        return None


def _local_or(path, url):
    p = os.path.join(ROOT, path)
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return _get(url)


class Ref:
    """기준 시세 {종목: {날짜: 종가}} — 야후 직접(풀 대비)."""
    def __init__(self, since):
        self.px, self.src = {}, {}
        try:
            import prices as P
        except Exception:
            P = None
        for sym, _, _ in IND.values():
            rows = []
            if P:
                try:
                    rows, _ = P.yahoo_daily(sym, since)
                    self.src[sym] = 'yahoo'
                except Exception:
                    try:
                        r = P.get_daily([sym], since=since, app='fresh')
                        rows = list(r.get(sym) or [])
                        self.src[sym] = 'pool'
                    except Exception:
                        rows = []
            self.px[sym] = {x['date']: x['close'] for x in rows if x.get('close') is not None}

    def at(self, sym, d):
        return self.px.get(sym, {}).get(d.isoformat())

    def which(self, sym, val, tol):
        """발행 값이 기준 시계열의 어느 날 값인지(최근부터)."""
        for d in sorted(self.px.get(sym, {}), reverse=True):
            if same(self.px[sym][d], val, tol):
                return d
        return None


def same(a, b, tol):
    if a is None or b is None:
        return False
    kind, t = tol
    return abs(a - b) <= t if kind == 'abs' else abs(a - b) <= t * max(abs(a), 1e-9)


def fmt(v, key):
    if v is None:
        return '없음'
    return f'{v:,.2f}' if key in ('spx', 'kospi') else (f'{v:.3f}'.rstrip('0').rstrip('.') if key == 'us10y' else f'{v:.2f}')


def mk_row(app_id, app, key, state, published, expected, msg, sev='high'):
    return {'id': f'content:{app_id}:{key}', 'app': f'{app} · {IND[key][2] if key in IND else key}', 'kind': 'content',
            'state': state, 'sev': sev, 'actual': published, 'expected': expected, 'msg': msg, 'owner': app_id}


def value_rows(app_id, app, vals, U, KR, ref, now, extra=None):
    """vals {지표: 발행 값(float)} → 기준과 비교한 줄들. extra {지표: 덧붙일 말}."""
    out = []
    extra = extra or {}
    for key, v in vals.items():
        if v is None or key not in IND:
            continue
        sym, tol, name = IND[key]
        d = KR if key == 'kospi' else U
        if key == 'vix' and now < us_close(U) + dt.timedelta(minutes=20):
            out.append(mk_row(app_id, app, key, 'skip', fmt(v, key), f'{d} 최종(마감+15분 뒤)', '아직 VIX 최종 전 — 다음 회차가 봄'))
            continue
        r = ref.at(sym, d)
        if r is None:
            out.append(mk_row(app_id, app, key, 'skip', fmt(v, key), str(d), f'기준 시세({sym} {d}) 없음 — 확인 못 함'))
            continue
        if same(r, v, tol):
            out.append(mk_row(app_id, app, key, 'ok', fmt(v, key), str(d), extra.get(key, '')))
            continue
        # 10년물은 원천마다(야후 ^TNX·FRED) 값이 조금씩 달라 '어느 날 값'이 엉뚱하게 맞을 수 있다 — asof를 따로 알면 그쪽을 씀
        w = None if (key == 'us10y' and extra.get(key)) else ref.which(sym, v, tol)
        msg = f'{name} 발행 {fmt(v, key)} · 기대 {d} 값 {fmt(r, key)}'
        if w and w != d.isoformat():
            msg += f' — 발행 값은 {w} 값'
        elif key == 'vix':
            msg += ' — 최종(마감+15분) 전 값으로 보임'
        if extra.get(key):
            msg += ' · ' + extra[key]
        out.append(mk_row(app_id, app, key, 'warn', fmt(v, key), str(d), msg))
    return out


def date_row(app_id, app, key, label, got, want, published='', sev='high'):
    st = 'ok' if got and got >= want.isoformat() else 'warn'
    msg = '' if st == 'ok' else f'{label} 발행 {published or "?"}(asof {got or "없음"}) · 기대 {want} 값'
    r = mk_row(app_id, app, key, st, published or got, str(want), msg, sev)
    r['app'] = f'{app} · {label}'
    return r


# ───────────── 앱별 ─────────────
def paper(ref, now):
    idx = _get(f'{GH}/news/data/index.json') or {}
    E = idx.get('latest')
    if not E:
        return [], None
    E = dt.date.fromisoformat(E)
    ed = _get(f'{GH}/news/data/editions/{E}.json') or {}
    if not ed:
        return [], E
    U, KR = prev(E, us_trading), prev(E, kr_trading)
    vals = {}
    for i in (ed.get('macro') or {}).get('indicators') or []:
        if i.get('key') in IND:
            vals[i['key']] = num(i.get('value'))
    # 수집 파일 날짜(비공개 news-data, 토큰 있을 때만) — 발행 값의 실제 기준일
    mk = _private('news-data', f'data/raw/{E}/markets.json') or {}
    extra, rows = {}, []
    for key, want in (('spx', U), ('vix', U), ('us10y', U), ('kospi', KR)):
        t = (mk.get(IND[key][0]) or {}).get('time')
        if t and t[:10] < want.isoformat():
            extra[key] = f'수집 파일 기준일 {t[:10]}'
    rows += value_rows('paper', "Seok's Paper", vals, U, KR, ref, now, extra)
    for r in rows:  # 값은 맞아도 수집 날짜가 틀리면(같은 값이 우연히) 주의
        k = r['id'].split(':')[-1]
        if r['state'] == 'ok' and k in extra:
            r.update(state='warn', msg=f'{IND[k][2]} 발행 {r["actual"]} · {extra[k]}(기대 {r["expected"]})')
    # CNN 공포·탐욕: 매크로 칸 숫자 중 'CNN' 이름 칸의 'M/D 관측'
    for it in (ed.get('macro') or {}).get('items') or []:
        for n in ((it.get('detail') or {}).get('numbers') or []):
            if 'CNN' in str(n.get('label', '')) and '공포' in str(n.get('label', '')):
                m = re.search(r'(\d{1,2})/(\d{1,2})\s*관측', str(n.get('note', '')))
                if m:
                    mo, dd = int(m.group(1)), int(m.group(2))
                    got = dt.date(E.year - (1 if mo > E.month else 0), mo, dd)
                    rows.append(date_row('paper', "Seok's Paper", 'fg', 'CNN 공포·탐욕', got.isoformat(), U, str(n.get('value', '')), sev='mid'))
                break
    return rows, E


def wind(ref, now):
    lt = _get(f'{GH}/seoks/data/latest.json') or {}
    if not lt.get('date'):
        return [], None
    U = dt.date.fromisoformat(lt['date'])
    bd = _get(f'{GH}/seoks/data/board/{U}.json') or {}
    gen = str(bd.get('generated') or lt.get('generated') or '')
    try:
        G = dt.datetime.strptime(gen[:16], '%Y-%m-%d %H:%M').replace(tzinfo=KST)
    except ValueError:
        G = None
    KR = prev((G.date() if G else U + dt.timedelta(days=1)), kr_trading)
    ind = bd.get('indices') or {}
    vals = {k: num((ind.get(k) or {}).get('close')) for k in ('spx', 'vix', 'us10y', 'kospi') if ind.get(k)}
    extra = {}
    if G and G < us_close(U) + dt.timedelta(minutes=15):
        extra['vix'] = f'숫자판 {G:%H:%M} 생성(VIX 최종 {us_close(U) + dt.timedelta(minutes=15):%H:%M} 전)'
    asof = dict(lt.get('asof') or {})
    # 숫자판에 보이는 10년물은 야후 ^TNX 그날 종가(indices.us10y.asof) — latest.asof.us10y는 점수용 FRED 관측일이라 하루 늦는 게 정상(O-seoks-지표기준, 12/2 오탐)
    if (ind.get('us10y') or {}).get('asof'):
        asof['us10y'] = ind['us10y']['asof']
    if asof.get('us10y') and asof['us10y'] < U.isoformat():
        extra['us10y'] = f'asof {asof["us10y"]}'
    rows = value_rows('wind', '증시 풍향계', vals, U, KR, ref, now, extra)
    # 10년물은 값이 비슷해도 asof가 그날이어야(O-seoks-지표기준: ^TNX·FRED 중 실제 관측일)
    for r in rows:
        if r['id'].endswith(':us10y') and r['state'] in ('ok', 'skip') and 'us10y' in extra:
            r.update(state='warn', msg=f'미 10년물 발행 {r["actual"]}(asof {asof["us10y"]}) · 기대 {U} 값' + (f' {fmt(ref.at("^TNX", U), "us10y")}' if ref.at('^TNX', U) else ''))
    if 'us10y' not in vals and asof.get('us10y'):
        rows.append(date_row('wind', '증시 풍향계', 'us10y', '미 10년물', asof['us10y'], U))
    if asof.get('fg'):
        rows.append(date_row('wind', '증시 풍향계', 'fg', 'CNN 공포·탐욕', asof['fg'], U, sev='mid'))
    return rows, U


PAT = {
    'vix': r'VIX(?:는|가|도|지수는)?\s*([\d]{1,2}\.\d{1,2})(?![\d%])',
    'us10y': r'10년물(?:\s*금리)?(?:는|은|이|가|도)?\s*(\d\.\d{1,3})\s*%',
    'spx': r'S&P\s*500(?:은|이|도)?\s*([\d,]{5,6}\.\d{1,2})(?![\d%])',
    'kospi': r'코스피(?:는|가|도)?\s*([\d,]{5}\.\d{1,2})(?![\d%])',
}


def bridge(ref, now):
    idx = _local_or('core/bridge/editions/index.json', f'{GH}/core/bridge/editions/index.json') or {}
    lst = idx.get('list') or []
    E = max(((x if isinstance(x, str) else x.get('date') or x.get('edition') or '') for x in lst), default='') or idx.get('latest')
    if not E:
        return [], None
    E = dt.date.fromisoformat(str(E)[:10])
    ed = _local_or(f'core/bridge/editions/{E}.json', f'{GH}/core/bridge/editions/{E}.json') or {}
    if not ed:
        return [], E
    U = dt.date.fromisoformat(ed['asof'][:10]) if re.match(r'\d{4}-\d{2}-\d{2}', str(ed.get('asof', ''))) else prev(E, us_trading)
    KR = prev(E, kr_trading)
    text = ' '.join([str(ed.get('lede', ''))] + [str(x) for x in ed.get('review') or []] +
                    [str((c or {}).get('fact', '')) for c in ed.get('changes') or []])
    vals = {}
    for k, p in PAT.items():
        m = re.search(p, text)
        if m:
            vals[k] = num(m.group(1))
    return value_rows('bridge', "Seok's Bridge", vals, U, KR, ref, now), E


def rows(now=None):
    """세 앱의 내용 검사 줄. 각 줄 {id, app, kind:'content', state ok|warn|skip, sev, actual, expected, msg}."""
    now = now or dt.datetime.now(KST)
    ref = Ref(now.date() - dt.timedelta(days=25))
    out = []
    for f in (wind,):   # 12/8 석스 브리프 전환 — 옛 Paper·Bridge 판은 더 나오지 않아 검사에서 뺌(함수는 남김)
        try:
            r, pub = f(ref, now)
            for x in r:
                x['pub'] = pub.isoformat() if pub else None   # 그 앱 판의 날짜(Paper·Bridge = 한국 발행일, 풍향계 = 미국 장 날짜)
            out += r
        except Exception as e:  # 한 앱이 깨져도 나머지는 본다
            out.append({'id': f'content:{f.__name__}', 'app': f'{f.__name__} 내용 검사', 'kind': 'content', 'state': 'skip',
                        'sev': 'low', 'msg': f'검사 실패: {type(e).__name__} {e}'[:160]})
    return out


if __name__ == '__main__':
    a = sys.argv[1:]
    now = dt.datetime.fromisoformat(a[a.index('--now') + 1]).astimezone(KST) if '--now' in a else None
    for r in rows(now):
        print(f"{r['state']:5} {r.get('sev', ''):4} {r['app']:<26} 발행 {r.get('actual')} / 기대 {r.get('expected')} {r.get('msg', '')}")
