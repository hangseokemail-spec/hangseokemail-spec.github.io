#!/usr/bin/env python3
"""자료 지도 — '어디에 뭐가 있나'를 원본에서 자동으로 (O-hq-자료지도, 2026-12-03).

선생님 12/3 05:46 "새로운 정보 오는 대로 데이터 풀에 채우고 앱들에게 잘 알리고.. 새롭게 뭔가 만들 때도
어디에 뭐가 있는지를 쉽게 알 수 있게 목록 같은 거 정리도 잘 해놓고".

손으로 두 번 쓰지 않는다 — 읽는 원본:
    core/data/consumers.json      공동 풀 원천(sources)·앱 칸(consumers)·시세 풀(pool)  ← 새 원천은 여기 먼저
    core/series/registry.json     지표 등록부(fred·sec·twse·dram …)
    core/runner/jobs.json         서버 작업 시각(cron, KST)
    core/data/LEDGER.md           장부 수집기 표(feed-*)
    core/data/catalog_extra.json  위에 맞지 않는 것(토스·한투·리포트·MP·소화 카드·ETF 판·휴장일)
    각 status.json·허브 파일       마지막 갱신 시각 → 신선도(작업 cron 간격 + 3시간 넘으면 ⚠)
    core/ops/keyhealth.json·probe_*.json  키 상태(이름만)

쓰는 것:
    core/data/CATALOG.md   사람용 한 장
    core/data/catalog.json 코드용(항목 목록 — 앱·화면이 읽음, first_seen은 지난 판에서 이어 감)

    python3 core/tools/catalog.py            # 둘 다 다시 씀(허브 뿌리에서)
    python3 core/tools/catalog.py --check    # 쓰지 않고 요약만
서버 작업 `catalog`(매일 06:50·18:50)가 신선도만 새로 돌린다. 원천을 더하거나 바꾸는 주문은 마지막 단계로 이걸 돌린다
(core/data/README.md 맨 위 체크리스트 ④).
"""
import argparse, datetime as dt, glob, json, os, re, sys

HUB = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
KST = dt.timezone(dt.timedelta(hours=9))
RAW = 'https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/'

CATS = ['미국 가격', '국내 가격', 'ETF', '매크로·유동성', '심리·포지션', '원자재', '사건 확률', '실적·기업', '뉴스·리포트', '문화·콘텐츠']

APP_NAMES = {
    'wind': '증시 풍향계', 'seoks': '증시 풍향계', 'picker': "Seok's Picker", 'stock': "Seok's Stock",
    'top100': 'TOP100', 'bridge': "Seok's Bridge", 'brief': '석스 브리프', 'thesis': '논리 카드', 'radar': '실적 레이더', 'factors': '팩터 순환', 'paper': 'Paper·SEOKONOMY', 'etf': 'Active ETF',
    'etf_all': 'Active ETF', 'hq': '지휘 본부', 'guru13f': '구루 13F', 'prices_kr': '시세 풀(국내 일봉)', 'dangol': '단골 책방',
}
APP_ID = {'wind': 'seoks', 'etf_all': 'etf'}  # 우편함 이름으로 맞춤

# 원천·묶음 → 분류(원본에 분류 칸이 없어서 여기 한 번만). 키: '원천' 또는 '원천:묶음'
CAT_RULES = {
    'kiwoom': '국내 가격', 'kiwoom:kr_etf_all': 'ETF', 'kiwoom:kr_etf_nav': 'ETF', 'kiwoom:kr_flow': '심리·포지션',
    'kiwoom:us_rank': '심리·포지션', 'macro_us:odds': '사건 확률', 'macro_us:us_cot': '심리·포지션', 'macro_us:us_vol': '심리·포지션',
    'datagokr_etf': 'ETF', 'ecos': '매크로·유동성', 'alpaca': '미국 가격', 'alpaca:news': '뉴스·리포트',
    'home_pc': 'ETF', 'macro_free': '매크로·유동성', 'macro_free:event_odds': '사건 확률', 'macro_free:vix_term': '심리·포지션',
    'macro_cmdty': '원자재', 'finnhub': '실적·기업', 'finviz_insider': '실적·기업', 'eia': '원자재', 'yf_est': '실적·기업',
    'macro_more': '심리·포지션', 'macro_more:us_ratios': '매크로·유동성', 'macro_more:us_mmf': '매크로·유동성',
    'fred': '매크로·유동성', 'sec': '실적·기업', 'twse': '실적·기업', 'dramexchange': '실적·기업', 'customs': '실적·기업',
    'feed-reports': '뉴스·리포트', 'feed-blogs': '뉴스·리포트',
    'tmdb': '문화·콘텐츠', 'kobis': '문화·콘텐츠',  # 12/3 단골 책방 영상 원천
}
MODE_STATUS = {'primary': '공식', 'pool': '공식', 'shadow': '그림자', 'display': '표시 전용', 'off': '쉼'}
STATUS_RANK = {'공식': 0, '그림자': 1, '표시 전용': 2, '쉼': 3, '막힘': 4}
SRC_STATUS = {  # 원천 → (상태 파일, 그 안의 칸) — 마지막 갱신 시각·오류
    'kiwoom': ('core/data/kiwoom/status.json', None), 'alpaca': ('core/data/alpaca/status.json', None),
    'macro_free': ('core/data/macro_free/status.json', None), 'macro_more': ('core/data/macro_more/status.json', None), 'macro_us': ('core/data/macro_us_status.json', None),
    'ecos': ('core/series/ecos_status.json', None), 'datagokr_etf': ('core/data/krx_etf/status.json', None),
    'tmdb': ('core/data/tmdb/status.json', None), 'kobis': ('core/data/kobis/status.json', None),
}
TS_KEYS = ('updated', 'at', 'made', 'checked_at', 'generated', 'generated_at', 'asof_kst', 'last_ok', 'built', 'ts', 'time')


def now_kst():
    return dt.datetime.now(KST)


def jload(rel, default=None):
    p = os.path.join(HUB, rel)
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return default


def parse_ts(s):
    if not isinstance(s, str):
        return None
    s = s.strip()
    m = re.match(r'^(\d{4}-\d{2}-\d{2})[T ](\d{1,2}):(\d{2})(?::(\d{2}))?(?:\.\d+)?\s*(Z|[+-]\d{2}:?\d{2}|KST|UTC)?', s)
    if m:
        d, hh, mm, ss, tz = m.groups()
        base = dt.datetime.strptime(f'{d} {int(hh):02d}:{mm}:{ss or "00"}', '%Y-%m-%d %H:%M:%S')
        if tz in (None, 'KST'):
            return base.replace(tzinfo=KST)
        if tz in ('Z', 'UTC'):
            return base.replace(tzinfo=dt.timezone.utc).astimezone(KST)
        sign = 1 if tz[0] == '+' else -1
        t = tz[1:].replace(':', '')
        off = dt.timedelta(hours=int(t[:2]), minutes=int(t[2:4] or 0)) * sign
        return base.replace(tzinfo=dt.timezone(off)).astimezone(KST)
    return None


def find_ts(obj, depth=0):
    """파일 안의 '돌린 시각'(updated·at·made…) 중 가장 늦은 것. 날짜만 있는 asof는 쓰지 않는다(T+1 자료가 묵어 보임)."""
    best = None
    if depth > 2:
        return None
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in TS_KEYS:
                t = parse_ts(v)
                if t and (best is None or t > best):
                    best = t
            elif isinstance(v, dict) and depth < 2:
                t = find_ts(v, depth + 1)
                if t and (best is None or t > best):
                    best = t
    return best


def file_ts(rel):
    if not rel:
        return None
    rel = rel.strip()
    if any(c in rel for c in '*<'):
        files = sorted(glob.glob(os.path.join(HUB, re.sub(r'<[^>]+>', '*', rel))))[-3:]
    else:
        files = [os.path.join(HUB, rel)]
    best = None
    for p in files:
        if not p.endswith('.json') or not os.path.isfile(p):
            continue
        try:
            with open(p, encoding='utf-8') as f:
                t = find_ts(json.load(f))
        except Exception:
            t = None
        if t and (best is None or t > best):
            best = t
    return best


# ---------- cron(KST 5칸) ----------
def _field(spec, lo, hi):
    out = set()
    for part in spec.split(','):
        step = 1
        if '/' in part:
            part, step = part.split('/'); step = int(step)
        if part in ('*', ''):
            a, b = lo, hi
        elif '-' in part:
            a, b = map(int, part.split('-'))
        else:
            a = b = int(part)
        out.update(range(a, b + 1, step))
    return out


def cron_times(expr, start, end):
    """start~end 사이 cron이 도는 시각들(KST). 요일 0·7=일."""
    try:
        mi, hh, dom, mon, dow = expr.split()[:5]
        M, H = sorted(_field(mi, 0, 59)), sorted(_field(hh, 0, 23))
        D, MO = _field(dom, 1, 31), _field(mon, 1, 12)
        W = {d % 7 for d in _field(dow, 0, 7)}
    except Exception:
        return []
    out, day = [], start.date()
    while day <= end.date():
        wd = (day.weekday() + 1) % 7  # 월=1 … 일=0
        dom_ok = dom == '*' or day.day in D
        dow_ok = dow == '*' or wd in W
        ok = (dom_ok and dow_ok) if (dom == '*' or dow == '*') else (dom_ok or dow_ok)
        if ok and day.month in MO:
            for h in H:
                for m in M:
                    t = dt.datetime(day.year, day.month, day.day, h, m, tzinfo=KST)
                    if start <= t <= end:
                        out.append(t)
        day += dt.timedelta(days=1)
    return out


WD = ['일', '월', '화', '수', '목', '금', '토']


def cron_text(exprs):
    """['36 6 * * 2-6','50 7 * * 2-6'] → '화~토 06:36·07:50'"""
    groups = {}
    for e in exprs:
        try:
            mi, hh, dom, mon, dow = e.split()[:5]
        except ValueError:
            continue
        if dow == '*':
            dw = '매일'
        else:
            ds = sorted({d % 7 for d in _field(dow, 0, 7)})
            if ds == [1, 2, 3, 4, 5]:
                dw = '평일'
            elif ds == [0, 1, 2, 3, 4, 5, 6]:
                dw = '매일'
            elif len(ds) >= 3 and ds == list(range(ds[0], ds[-1] + 1)):
                dw = f'{WD[ds[0]]}~{WD[ds[-1]]}'
            else:
                dw = '·'.join(WD[d] for d in ds)
        if dom != '*':
            dw = f'{dom}일' if dw == '매일' else f'{dom}일 {dw}'
        H, M = sorted(_field(hh, 0, 23)), sorted(_field(mi, 0, 59))
        g = groups.setdefault(dw, {'t': set(), 'x': []})
        if len(H) * len(M) > 6:
            tm = f'{len(H) * len(M)}회/일' if len(M) == 1 else f'{M[1] - M[0]}분마다'
            if hh != '*':
                tm += f'({H[0]:02d}~{H[-1]:02d}시)'
            g['x'].append(tm)
        else:
            g['t'].update((h, m) for h in H for m in M)
    return ' / '.join(f"{k} {'·'.join(v['x'] + [f'{h:02d}:{m:02d}' for h, m in sorted(v['t'])])}" for k, v in groups.items())


class Jobs:
    def __init__(self):
        d = jload('core/runner/jobs.json', {}) or {}
        self.by = {j['name']: j for j in d.get('jobs', []) if isinstance(j, dict) and j.get('name')}
        self.names = sorted(self.by, key=len, reverse=True)

    def find(self, text):
        """자유 글('macro-more-daily 화~토 06:36')에서 작업 이름들."""
        if not text:
            return []
        if isinstance(text, list):
            text = ' '.join(map(str, text))
        found = []
        for n in self.names:
            if re.search(r'(?<![\w-])' + re.escape(n) + r'(?![\w-])', text) and not any(n in f for f in found):
                found.append(n)
        return found

    def crons(self, names):
        out = []
        for n in names:
            j = self.by.get(n)
            if j and j.get('enabled', True) is not False:
                c = j.get('cron') or []
                out += [c] if isinstance(c, str) else c
        return out

    def max_gap_h(self, names, now):
        cs = self.crons(names)
        if not cs:
            return None
        ts = sorted({t for c in cs for t in cron_times(c, now - dt.timedelta(days=15), now)})
        if len(ts) < 2:
            return 24 * 40.0 if ts else None  # 한 달에 한 번 이하
        gaps = [(b - a).total_seconds() / 3600 for a, b in zip(ts, ts[1:])]
        gaps.append((now - ts[-1]).total_seconds() / 3600)
        return max(gaps)

    def on(self, names):
        return any(self.by.get(n, {}).get('enabled', True) is not False for n in names) if names else None


# ---------- 키 상태(이름만) ----------
def key_state():
    st = {}
    kh = jload('core/ops/keyhealth.json', {}) or {}
    for k, v in (kh.get('keys') or {}).items():
        st[k] = (v or {}).get('status')
    pk = jload('core/ops/probe_keys_1203.json', {}) or {}
    for sec, v in pk.items():
        if isinstance(v, dict) and v.get('verdict'):
            name = v.get('name') or {'data_go_kr': 'DATA_GO_KR_KEY'}.get(sec)
            if name and name not in st:
                st[name] = 'ok' if str(v['verdict']).startswith('됨') else 'bad'
        if isinstance(v, dict) and v.get('key_name') and v.get('key') == '있음':
            st.setdefault(v['key_name'], 'ok')
    if (jload('core/data/alpaca/status.json', {}) or {}).get('daily', {}).get('ok'):
        st.setdefault('ALPACA_API_KEY_ID', 'ok'); st.setdefault('ALPACA_API_SECRET', 'ok')
    if ((jload('core/data/kiwoom/status.json', {}) or {}).get('parts', {}).get('diag') or {}).get('token_ok'):
        st.setdefault('KIWOOM_APP_KEY', 'ok'); st.setdefault('KIWOOM_APP_SECRET', 'ok')
    for k in list(st):
        if k in ('TOSS', 'KIS'):
            for s in ('_CLIENT_ID', '_CLIENT_SECRET', '_APP_KEY', '_APP_SECRET'):
                st.setdefault(k + s, st[k])
    return st


def key_names(v):
    if not v:
        return []
    if isinstance(v, str):
        return re.findall(r'\b[A-Z][A-Z0-9_]{3,}\b', v)
    return [k for k in v if isinstance(k, str)]


# ---------- 항목 모으기 ----------
SINCE_RE = re.compile(r'(20\d\d)-(\d\d)-(\d\d)|(?<!\d)(1[0-2]|[1-9])/([1-3]?\d)(?!\d)')


def since_of(*texts):
    best = None
    for t in texts:
        for m in SINCE_RE.finditer(t or ''):
            if m.group(1):
                d = f'{m.group(1)}-{m.group(2)}-{m.group(3)}'
            else:
                mo, da = int(m.group(4)), int(m.group(5))
                if not (1 <= da <= 31) or mo not in (11, 12):
                    continue
                d = f'2026-{mo:02d}-{da:02d}'
            if best is None or d > best:
                best = d
    return best


def short(s, n=140):
    s = re.sub(r'\s+', ' ', str(s or '')).strip()
    return s if len(s) <= n else s[:n - 1] + '…'


def hub_paths(text):
    """'core/series/a.json · b.json(설명) · core/data/x/status.json' → 허브 경로 목록(앞 경로의 폴더를 이어 받음)."""
    out, base = [], ''
    for part in re.split(r'[·,]| 및 ', str(text or '')):
        m = re.search(r'((?:core|desk|chart|stock)/[\w./<>*\-]+|[\w<>*\-]+\.json[l]?)', part)
        if not m:
            continue
        p = m.group(1)
        if p.startswith(('core/', 'desk/', 'chart/', 'stock/')):
            base = os.path.dirname(p)
        elif base:
            p = base + '/' + p
        else:
            continue
        out.append(p)
    return out


def read_hint(path):
    if not path:
        return ''
    if path.startswith('core/series/'):
        return f"json {path} (원격: {RAW}{path})"
    return f'json {path}'


def collect():
    cons = jload('core/data/consumers.json', {}) or {}
    jobs = Jobs()
    items = []

    # 1) 시세 풀(야후·네이버) — consumers.json pool
    ps = jload('core/data/prices/status.json', {}) or {}
    apps_n = ((ps.get('universe') or {}).get('apps') or {})
    pool_apps = sorted(cons.get('consumers', {}).keys())
    rounds = (cons.get('pool') or {}).get('daily_rounds_kst') or {}
    for gid, name, cat, jn, key in (
        ('us', '미국 일봉(공동 시세 풀 — 분할 반영 OHLC·조정가, 1985~)', '미국 가격', ['prices-daily'], 'us'),
        ('kr', '국내 일봉(공동 시세 풀 — 코스피·코스닥·국내 ETF)', '국내 가격', ['prices-kr'], 'kr'),
    ):
        d = (ps.get('daily') or {}).get(key) or {}
        items.append({
            'id': f'pool:{gid}_daily', 'name': name, 'cat': cat, 'source': '야후·네이버(공동 시세 풀)', 'keys': [],
            'jobs': jn, 'freq': '·'.join(rounds.get(gid, [])) or cron_text(jobs.crons(jn)),
            'where': '서버 /srv/seoks/data/prices/bars/<종목>.csv · 요약 core/data/prices/status.json',
            'hub': 'core/data/prices/status.json', 'last': d.get('at'),
            'read': "core/data/prices.py get_daily(['SPY'], since='2020-01-01')",
            'status': '공식', 'apps': [{'app': a, 'mode': (cons['consumers'][a].get('mode') if isinstance(cons['consumers'][a], dict) else None)} for a in pool_apps],
            'note': f"종목 {((ps.get('universe') or {}).get('all') or '?')}개(앱별 {', '.join(f'{k} {v}' for k, v in apps_n.items())}) · 규칙 core/data/PRICES.md",
            'since': '2026-12-01',
        })
    live = ps.get('live') or {}
    items.append({
        'id': 'pool:live', 'name': '장중 지금 가격(공동 시세 풀 quote.json)', 'cat': '미국 가격', 'source': '야후(공동 시세 풀)',
        'keys': [], 'jobs': ['prices-live'], 'freq': f"미국 장중 {(cons.get('pool') or {}).get('live_every_min', 5)}분마다",
        'where': '서버 /srv/seoks/data/prices/quote.json', 'hub': 'core/data/prices/status.json', 'last': live.get('at'),
        'read': "core/data/prices.py get_quote(['SPY'], max_age_min=10)", 'status': '공식',
        'apps': [{'app': a} for a in pool_apps if (cons['consumers'].get(a) or {}).get('live_min')] or [{'app': 'picker'}, {'app': 'top100'}],
        'note': f"종목 {live.get('got', '?')}/{live.get('asked', '?')}", 'since': '2026-12-01', 'live': True,
    })

    # 2) consumers.json sources(원천마다, 묶음마다)
    for sid, s in (cons.get('sources') or {}).items():
        if not isinstance(s, dict):
            continue
        feeds = s.get('feeds') or {}
        src_cons = s.get('consumers') or {}
        keys = key_names(s.get('keys') or s.get('key'))
        src_jobs_text = s.get('job') or s.get('jobs') or ''
        src_hub = hub_paths(s.get('hub') or s.get('where') or '')
        stat_file = (SRC_STATUS.get(sid) or (None,))[0]
        src_since = since_of(s.get('name', '')) or since_of(json.dumps(s, ensure_ascii=False))
        # 문자열 묶음이 같은 파일 하나면(예: EIA 6계열) 한 항목으로
        if feeds and all(isinstance(v, str) for v in feeds.values()) and len(src_hub) == 1 and src_hub[0].startswith('core/series/') and not glob.glob(os.path.join(HUB, 'core/series', f'{sid}_*.json')):
            feeds = {'_all': {'what': ' · '.join(f'{k} {v}' for k, v in feeds.items()), 'file': src_hub[0]}}
        if not feeds:
            feeds = {'_all': {'what': s.get('what') or s.get('name'), 'file': (src_hub or [''])[0], 'job': src_jobs_text}}
        for fid, f in feeds.items():
            if isinstance(f, str):
                f = {'what': f}
            name = f.get('what') or fid
            fpath = None
            for cand in ([f.get('file')] if f.get('file') else []) + [f'core/series/{fid}.json', f'core/series/{sid}_{fid}.json', f'core/data/{fid}.json']:
                hp = hub_paths(cand)
                if hp and os.path.exists(os.path.join(HUB, re.sub(r'<[^>]+>', 'x', hp[0]))):
                    fpath = hp[0]; break
                if hp and glob.glob(os.path.join(HUB, re.sub(r'<[^>]+>', '*', hp[0]))):
                    fpath = hp[0]; break
            if not fpath and f.get('file') and src_hub:  # 'us_rank.json'처럼 폴더 없는 이름 → 원천 허브 폴더에서
                cand = os.path.dirname(src_hub[0]) + '/' + f['file'].split('·')[0].strip()
                if os.path.exists(os.path.join(HUB, cand)):
                    fpath = cand
            if not fpath and src_hub:  # 묶음 이름이 파일 이름으로 시작(us_rank → us.json, kr_etf_all → kr_etf.json)
                stems = [(os.path.splitext(os.path.basename(h))[0], h) for h in src_hub if h.endswith('.json')]
                hit = sorted([(len(st), h) for st, h in stems if fid.startswith(st) and st not in ('status',)], reverse=True)
                if hit:
                    fpath = hit[0][1]
            fjobs = jobs.find(f.get('job') or '') or jobs.find(src_jobs_text)
            # 쓰는 앱: feeds 목록이 있으면 그 안에 든 앱만, 없으면 use 글에 묶음 이름이 있거나 아무 묶음도 안 적었으면
            apps = []
            for a, c in src_cons.items():
                if not isinstance(c, dict):
                    continue
                fl = c.get('feeds')
                if fid == '_all' or (fl and fid in fl) or (not fl and (fid in (c.get('use') or '') or not any(k in (c.get('use') or '') for k in feeds))):
                    apps.append({'app': a, 'mode': c.get('mode'), 'use': short(c.get('use'), 90)})
            st = sorted((MODE_STATUS.get(a.get('mode'), '그림자') for a in apps), key=lambda x: STATUS_RANK[x])
            status = st[0] if st else '그림자'
            where = fpath or stat_file or (src_hub[0] if src_hub else '') or s.get('where') or ''
            if s.get('server'):
                where = f"{where} · 서버 {short(s['server'], 80)}" if where else f"서버 {short(s['server'], 80)}"
            iid = sid if fid == '_all' else f'{sid}:{fid}'
            mk = re.search(r'사건 장부 kind (\w+)', name or '')
            # 12/7: 묶음마다 따로 도는 수집(예 alpaca-news → feeds/status.json 'feed-alpaca-news')은 그 칸 시각으로 — 원천 상태 파일(일봉) 시각으로 잘못 ⚠가 뜨던 것
            fst0 = jload('core/data/feeds/status.json', {}) or {}
            skey = next((k for j in fjobs for k in (f'feed-{j}', j) if isinstance(fst0.get(k), dict)), None) if fid != '_all' else None
            items.append({
                'id': iid, 'name': short(name, 120), 'cat': CAT_RULES.get(iid) or CAT_RULES.get(sid) or '매크로·유동성',
                'source': short(s.get('name'), 80), 'keys': keys, 'jobs': fjobs,
                'freq': cron_text(jobs.crons(fjobs)) or short(f.get('job') or src_jobs_text, 60) or (s.get('timing') and short(s['timing'], 60)) or '',
                'where': where, 'hub': fpath or stat_file or (src_hub[0] if src_hub else None),
                'status_file': stat_file, 'status_key': skey, 'timing': short(s.get('timing'), 120) if s.get('timing') else None,
                'read': (f"core/data/ledger.py get_events(kinds=['{mk.group(1)}'])" if mk else "core/data/prices.py get_daily(['^VIX3M'])" if 'bars' in (f.get('file') or '') else read_hint(fpath or (src_hub[0] if src_hub else ''))) + (f" · 코드 {short(s.get('code'), 60)}" if s.get('code') else ''),
                'status': status, 'apps': apps, 'note': short(f.get('src') or f.get('tr') or f.get('op') or '', 80),
                'since': src_since or since_of(name),
            })
        for k, v in (s.get('not_yet') or {}).items():
            items.append({'id': f'{sid}:{k}', 'name': f"{k} — {short(re.split(r'[(—]', v)[0], 50)}", 'cat': CAT_RULES.get(sid) or '매크로·유동성', 'source': short(s.get('name'), 80),
                          'keys': [], 'jobs': [], 'freq': '', 'where': '', 'read': '', 'status': '막힘', 'apps': [],
                          'note': short(v, 160), 'alt': short(v, 160), 'since': src_since})

    covered_jobs = {j for it in items for j in it.get('jobs', [])}

    # 3) 지표 등록부 — fred는 하나씩, 나머지는 원천 묶음
    reg = (jload('core/series/registry.json', {}) or {}).get('series') or []
    src_job = {'fred': 'feed-macro', 'sec': 'feed-sec', 'twse': 'feed-industry', 'dramexchange': 'feed-industry', 'customs': 'feed-industry'}
    ledger_rows = ledger_feeds()
    grp = {}
    for r in reg:
        src = r.get('src')
        if src in ('ecos',) or not src:
            continue  # consumers.json에서 이미
        grp.setdefault(src, []).append(r)
    for src, rows in grp.items():
        jn = [src_job[src]] if src in src_job else []
        lr = ledger_rows.get(src_job.get(src), {})
        stage = sorted({r.get('stage') for r in rows})
        base = {'cat': CAT_RULES.get(src, '실적·기업'), 'keys': {'fred': ['FRED_KEY'], 'sec': ['SEC_UA'], 'customs': ['DATA_GO_KR_KEY']}.get(src, []),
                'jobs': jn, 'freq': cron_text(jobs.crons(jn)) or lr.get('time', ''),
                'where': f'서버 /srv/seoks/data/series/{src}_<이름>.csv(장부) · 등록 core/series/registry.json',
                'hub': 'core/data/feeds/status.json', 'status_key': src_job.get(src),
                'status': '공식' if '사용' in stage else '그림자', 'apps': [], 'since': '2026-12-02'}
        if src == 'fred':
            for r in rows:
                items.append(dict(base, id=r['id'], name=f"{r.get('note') or r['id']} ({r['id']})", source='FRED(세인트루이스 연준)',
                                  read=f"core/data/ledger.py get_series(['{r['id']}'])", note=f"단계 {r.get('stage')} · {r.get('freq', '')}".strip(' ·')))
        else:
            label = {'sec': 'SEC 기업 재무(capex·매출·영업현금·원가·재고·RPO + EPS 희석·영업이익·순이익·매출총이익·희석주식수, 분기)', 'twse': '대만 AI·반도체 공급망 19사 월매출',
                     'dramexchange': 'DRAMeXchange 메모리 현물 가격', 'customs': '관세청 반도체 수출'}.get(src, src)
            ex = rows[0]['id']
            items.append(dict(base, id=f'series:{src}', name=f'{label} — {len(rows)}계열', source=src,
                              read=f"core/data/ledger.py get_series(['{ex}'])", note=f"단계 {'/'.join(s for s in stage if s)} · 예 {ex}"))
    covered_jobs |= {'feed-macro', 'feed-sec', 'feed-industry'}

    # 4) 장부 수집기 표(LEDGER.md)에서 아직 안 올라간 것
    for jn, row in ledger_rows.items():
        if jn in covered_jobs or not jn.startswith('feed-'):
            continue
        items.append({'id': f'ledger:{jn}', 'name': short(row.get('what'), 120), 'cat': CAT_RULES.get(jn, '뉴스·리포트'), 'source': short(row.get('what').split('→')[0], 60),
                      'keys': key_names(row.get('what')), 'jobs': [jn], 'freq': cron_text(jobs.crons([jn])) or row.get('time', ''),
                      'where': '서버 /srv/seoks/data/events/<날짜>.jsonl(사건 장부, 비공개)', 'hub': 'core/data/feeds/status.json', 'status_key': jn,
                      'read': "core/data/ledger.py get_events(kinds=[…])", 'status': '공식', 'apps': [], 'since': '2026-12-02'})

    # 5) catalog_extra.json
    ids = {it['id'] for it in items}
    for e in (jload('core/data/catalog_extra.json', {}) or {}).get('items', []):
        if e.get('id') in ids:
            continue
        it = dict(e)
        it['apps'] = [{'app': a} for a in e.get('apps', [])]
        it['freq'] = cron_text(jobs.crons(e.get('jobs', []))) or e.get('freq', '')
        items.append(it)

    # 6) 신선도·키
    now = now_kst()
    ks = key_state()
    series_apps = {k: v for k, v in ((jload('core/data/consumers.json', {}) or {}).get('series_apps') or {}).items() if isinstance(v, list)}
    fst = jload('core/data/feeds/status.json', {}) or {}
    for it in items:
        last = parse_ts(it.get('last')) if it.get('last') else None
        if not last and it.get('status_key') and isinstance(fst.get(it['status_key']), dict):
            last = parse_ts(fst[it['status_key']].get('at') or fst[it['status_key']].get('last_ok'))
            if fst[it['status_key']].get('fail_streak', 0) >= 3:
                it['status'] = '막힘'; it['alt'] = it.get('alt') or f"수집기 {it['status_key']} 연속 실패 {fst[it['status_key']]['fail_streak']}번 — 지휘 본부가 로그(log-tail) 확인"
        if not last:
            last = file_ts(it.get('hub'))
        if not last and it.get('status_file'):
            last = file_ts(it['status_file'])
        it['last'] = last.strftime('%Y-%m-%d %H:%M') if last else None
        gap = jobs.max_gap_h(it.get('jobs') or [], now)
        if it.get('live'):
            gap = None  # 장 밖에는 안 돎
        it['max_age_h'] = round(gap + 3, 1) if gap else None
        if jobs.on(it.get('jobs') or []) is False:
            it['fresh'] = '쉼'
        elif not last:
            it['fresh'] = '?' if it.get('hub') or it.get('jobs') else '-'
        elif gap and (now - last).total_seconds() / 3600 > gap + 3:
            it['fresh'] = '⚠'
        else:
            it['fresh'] = 'ok'
        miss = [k for k in it.get('keys') or [] if ks.get(k) == 'bad']
        unknown = [k for k in it.get('keys') or [] if k not in ks]
        it['key_bad'], it['key_unknown'] = miss, unknown
        if miss and it['status'] != '막힘':
            it['status'] = '막힘'
            it['alt'] = it.get('alt') or (f"키 {', '.join(miss)} 안 통함(승인 반영 대기 등 — core/ops/keyhealth.json)" + (f" · 그동안: {it['timing']}" if it.get('timing') else ''))
        if not it.get('apps') and it['id'] in series_apps:   # 지표 등록부·장부 묶음은 consumers.json series_apps에서(12/9 B 일감 1935)
            it['apps'] = [{'app': a['app'], 'use': short(a.get('use'), 90)} for a in series_apps[it['id']] if isinstance(a, dict) and a.get('app')]
        seen, apps = set(), []
        for x in it.get('apps', []):
            aid = APP_ID.get(x['app'], x['app'])
            if aid in seen:
                continue
            seen.add(aid)
            apps.append(dict(x, app=aid, name=APP_NAMES.get(aid, aid)))
        it['apps'] = apps
    return items


def ledger_feeds():
    """LEDGER.md '채우는 수집기' 표 → {작업: {time, what}}"""
    out = {}
    try:
        txt = open(os.path.join(HUB, 'core/data/LEDGER.md'), encoding='utf-8').read()
    except OSError:
        return out
    for line in txt.splitlines():
        m = re.match(r'^\|\s*`([\w-]+)`\s*\|\s*([^|]*)\|\s*(.*)\|\s*$', line)
        if m:
            out[m.group(1)] = {'time': m.group(2).strip(), 'what': re.sub(r'`', '', m.group(3)).strip()}
    return out


# ---------- 쓰기 ----------
def build(items, prev):
    today = now_kst().strftime('%Y-%m-%d')
    prev_first = {p['id']: p.get('first_seen') for p in (prev or {}).get('items', [])}
    for it in items:
        fs = prev_first.get(it['id'])
        if not fs:
            fs = it.get('since') or (today if prev else None)
        it['first_seen'] = fs
    order = {c: i for i, c in enumerate(CATS)}
    items.sort(key=lambda x: (order.get(x['cat'], 99), STATUS_RANK.get(x['status'], 9), x['id']))
    counts = {c: sum(1 for i in items if i['cat'] == c) for c in CATS}
    by_status = {s: sum(1 for i in items if i['status'] == s) for s in STATUS_RANK}
    doc = {
        '_설명': '자료 지도(코드용) — core/tools/catalog.py가 원본에서 자동으로 만든다. 손으로 고치지 않는다(원본을 고치고 다시 돌림). 사람용은 core/data/CATALOG.md',
        'updated': now_kst().strftime('%Y-%m-%dT%H:%M+09:00'),
        'counts': counts, 'by_status': by_status, 'total': len(items),
        'new_today': [i['id'] for i in items if i.get('first_seen') == today and (i.get('jobs') or i['status'] != '막힘')],
        'blocked': [{'id': i['id'], 'name': i['name'], 'alt': i.get('alt') or i.get('note')} for i in items if i['status'] == '막힘'],
        'stale': [i['id'] for i in items if i.get('fresh') == '⚠'],
        'keys_bad': sorted({k for i in items for k in i.get('key_bad', [])}),
        'keys_unknown': sorted({k for i in items for k in i.get('key_unknown', [])}),
        'items': [{k: v for k, v in i.items() if k not in ('status_file', 'status_key', 'live', 'key_bad', 'key_unknown', 'timing') and v not in (None, '', [])} for i in items],
    }
    return doc


def md(doc):
    L = []
    a = L.append
    a('# 자료 지도 — 어디에 뭐가 있나')
    a('')
    a(f"> 자동 생성 `core/tools/catalog.py` · {doc['updated'][:16].replace('T', ' ')} KST · 손으로 고치지 않는다(원본 consumers.json·series/registry.json·runner/jobs.json·LEDGER.md·catalog_extra.json을 고치고 다시 돌림). 코드용 `core/data/catalog.json`.")
    a('> **새 기능·새 앱을 만들 때는 먼저 이 지도를 본다 — 이미 있는 자료는 다시 모으지 않고 풀에서 읽는다. 없는 자료가 필요하면 전략실에 원천 요청**(허브 `core/signal/hq/inbox/`). 새 원천을 붙이는 순서는 `core/data/README.md` 맨 위.')
    a('')
    a(f"## 요약 — 모두 {doc['total']}개")
    a('| ' + ' | '.join(CATS) + ' |')
    a('|' + '---|' * len(CATS))
    a('| ' + ' | '.join(str(doc['counts'][c]) for c in CATS) + ' |')
    a('')
    a('상태: ' + ' · '.join(f'{k} {v}' for k, v in doc['by_status'].items() if v) + " — 공식 = 앱이 1순위로 씀 · 그림자 = 쌓고 비교만(점수·화면 밖) · 표시 전용 = 화면엔 보이나 점수 밖 · 막힘 = 지금 못 받음")
    a('')
    byid = {i['id']: i for i in doc['items']}
    a('### 오늘 새로 들어온 것')
    a('\n'.join(f"- `{i}` {byid[i]['name']} — {byid[i]['cat']}, {byid[i]['status']}" for i in doc['new_today']) or '- 없음')
    a('')
    a('### 막힌 것과 대안')
    a('\n'.join(f"- `{b['id']}` {b['name']} → {b.get('alt') or ''}" for b in doc['blocked']) or '- 없음')
    a('')
    a('### 늦은 것(⚠ — 작업 간격 + 3시간 넘게 안 바뀜)')
    a('\n'.join(f"- `{i}` {byid[i]['name']} — 마지막 {byid[i].get('last') or '?'}" for i in doc['stale']) or '- 없음')
    a('')
    a('### 키가 필요한데 안 통하거나 확인 기록 없는 것(이름만)')
    a(f"- 안 통함: {', '.join(doc['keys_bad']) or '없음'}")
    a(f"- 확인 기록 없음(keyhealth·시험 결과에 아직 없음 — 첫 실행 뒤 채워짐): {', '.join(doc['keys_unknown']) or '없음'}")
    a('')
    a('## 읽는 법 세 가지')
    a("- 시세: `import sys; sys.path.insert(0, '<허브>/core/data'); import prices` → `prices.get_daily(['SPY'])`, `prices.get_quote(['SPY'])` (규칙 `PRICES.md`)")
    a("- 지표·사건·일정(서버 장부): `import ledger` → `ledger.get_series(['fred:DGS10'])`, `ledger.get_events(kinds=['report'])`, `ledger.get_calendar(7)` (규칙 `LEDGER.md`)")
    a("- 허브 JSON(`core/series/*.json`·`core/data/*.json` 등): 서버·허브 작업본은 파일 그대로, 클라우드는 `" + RAW + "<경로>`. 토스·한투는 `core/toss/read.py load('<종류>')`만.")
    a('')
    for c in CATS:
        rows = [i for i in doc['items'] if i['cat'] == c]
        if not rows:
            continue
        a(f'## {c} ({len(rows)})')
        a('| 무엇 | 상태 | 원천(키 이름) | 주기(KST) | 어디에 | 읽는 법 | 쓰는 앱 | 마지막 갱신 |')
        a('|---|---|---|---|---|---|---|---|')
        for i in rows:
            keys = f" ({', '.join(i['keys'])})" if i.get('keys') else ''
            apps = ', '.join(f"{x.get('name')}" + (f"·{MODE_STATUS.get(x.get('mode'), '')}" if x.get('mode') and MODE_STATUS.get(x.get('mode')) != i['status'] else '') for x in i.get('apps', [])) or '-'
            fresh = {'⚠': ' ⚠', '쉼': ' (작업 쉼)', '?': ' ?'}.get(i.get('fresh'), '')
            st = i['status'] + (f" — {i['alt']}" if i.get('alt') and i['status'] == '막힘' else '')
            note = f"<br>{i['note']}" if i.get('note') and i['status'] != '막힘' else ''
            cell = lambda s: str(s or '').replace('|', '／')
            a(f"| `{i['id']}` {cell(i['name'])}{cell(note)} | {cell(st)} | {cell(i.get('source'))}{cell(keys)} | {cell(i.get('freq'))} | {cell(i.get('where'))} | {cell(i.get('read'))} | {cell(apps)} | {(i.get('last') or '-')}{fresh} |")
        a('')
    return '\n'.join(L) + '\n'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--hub', default=None)
    a = ap.parse_args()
    global HUB
    if a.hub:
        HUB = os.path.abspath(a.hub)
    prev = jload('core/data/catalog.json')
    doc = build(collect(), prev)
    print(f"자료 지도: {doc['total']}개 · " + ' · '.join(f'{k} {v}' for k, v in doc['counts'].items()) + f" · 막힘 {len(doc['blocked'])} · 늦음 {len(doc['stale'])} · 오늘 새로 {len(doc['new_today'])}")
    if a.check:
        return
    with open(os.path.join(HUB, 'core/data/catalog.json'), 'w', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
        f.write('\n')
    with open(os.path.join(HUB, 'core/data/CATALOG.md'), 'w', encoding='utf-8') as f:
        f.write(md(doc))


if __name__ == '__main__':
    main()
