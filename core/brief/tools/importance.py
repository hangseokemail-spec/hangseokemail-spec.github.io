#!/usr/bin/env python3
"""뇌 로직 — 선행·선점 중요도 I (설계 원본 core/council/2026-12-09-brain/final.md 3-1, 결정 D-hq-2026-12-09-4).

    I = 100 · (0.30L + 0.25P + 0.15X + 0.10N + 0.10Q + 0.10R + B) · (1 − 0.4·K_eff)
    K_eff = K · (0.5 + 0.5·(1 − P_pc))        P_pc = mean(P_cons, P_price), 둘 다 없으면 0.5
    × 1.3              논리 카드 깨짐 쪽(hits.dir '-')
    max(I, 80)         잊지 않는 목록(core/thesis/memory/pinned.json) 항목 & (|z|≥2 또는 사건형) — K 면제
    빠진 항은 빼고 무게 재분배, imp.miss에 이름

토큰 0(코드만). 자료가 없는 항은 지어내지 않고 miss로 둔다(P_cons는 yf_est 이력 20일 전엔 결측).
순서에 쓰는 곳: brief_select `_rank` → core/thesis/imp_weights.py blend('brief', …) (apply_from 2026-12-11부터, 그 전엔 그림자).

    python3 core/brief/tools/importance.py compute --date YYYY-MM-DD [--kinds am,pm]   # → L/digest/day/<날짜>/imp.json {카드 id: imp}
    python3 core/brief/tools/importance.py preempt [--since 2026-12-01] [--until 오늘]     # 선점 채점·라벨 → L/digest/preempt.jsonl + core/brief/preempt_score.json(숫자만)
    python3 core/brief/tools/importance.py recall --date YYYY-MM-DD                      # 다시 꺼내기(단서 8종) → L/digest/day/<날짜>/recall.json(비공개, 지면 칸 아님)
    python3 core/brief/tools/importance.py selftest
"""
import argparse
import datetime as dt
import functools
import glob
import json
import math
import os
import re
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
THESIS = os.path.join(HUB, 'core', 'thesis')
DATA = os.path.join(HUB, 'core', 'data')
EDITIONS = os.path.join(HUB, 'core', 'brief', 'editions')
KST = dt.timezone(dt.timedelta(hours=9))
VER = 'imp-2026-12-09.2'   # .2: V·S 항(D-hq-2026-12-09-6)

# D-hq-2026-12-09-6(석스님 12/9 18:35): 논리 글 V 0.10, 나머지 ×0.9. V = 카드 view(0~3, judge)/3 — 없으면 빠진 항(재분배)
W = {'L': 0.27, 'P': 0.225, 'X': 0.135, 'N': 0.09, 'Q': 0.09, 'R': 0.09, 'V': 0.10}
PICK_ROOMS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'pick_rooms.json')


def _pick_rooms():
    try:
        return json.load(open(PICK_ROOMS, encoding='utf-8')).get('rooms') or []
    except (OSError, ValueError):
        return []


def S_term(c, rooms=None):
    """석스님 지정 방 가산(core/brief/pick_rooms.json bonus 중 최댓값) — 카드 원천 이름·src_key·ch에서 찾는다."""
    rooms = _pick_rooms() if rooms is None else rooms
    names = [c.get('src_key'), c.get('ch'), c.get('pub')]
    for x in c.get('src') or []:
        if isinstance(x, dict):
            names += [x.get('src_key'), x.get('name'), x.get('ch'), x.get('via')]
        else:
            names.append(x)
    s = ''.join(' '.join(str(n) for n in names if n).split())
    keys = lambda r: [''.join(str(x).split()) for x in (r.get('match'), r.get('alias')) if x]   # alias(예 '이은택의 그림 전략')도 — B 검수 12/9
    return max([float(r.get('bonus') or 0) for r in rooms if any(k and k in s for k in keys(r))] or [0.0])


def V_term(c):
    # 카드 맨 위 'view'는 옛 칸(의견·목표가 변화 글자, 기본 '')과 이름이 같다 — 0~3 숫자만 논리 점수로 읽는다(B 검수 12/9)
    def num(x):
        if isinstance(x, bool):
            return None
        if isinstance(x, (int, float)) and 0 <= x <= 3:
            return float(x)
        if isinstance(x, str) and x.strip() in ('0', '1', '2', '3'):
            return float(x.strip())
        return None
    v = num(c.get('view'))
    if v is None:
        v = num(c.get('view_hint'))
    return v / 3 if v is not None else None
AXIS_ETF = {'ai': ['QQQ'], 'semi': ['SMH'], 'cyber': ['CIBR', 'HACK']}
BENCH = 'SPY'
NEWS_KINDS = ('alpaca_news', 'news', 'x', 'telegram', 'hankyung')   # 사건 장부의 실제 보도 종류는 alpaca_news — 빠져 있어 P_crowd가 늘 0건→1.0이던 것(12/10 검수 8)


def _load(p, d=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


def _clip01(v):
    return max(0.0, min(1.0, v))


def _ld(s):
    try:
        return dt.date.fromisoformat(str(s)[:10])
    except (TypeError, ValueError):
        return None


def _strs(v):
    """문자열 하나·목록 모두 → 문자열 목록(글자 단위 순회 막기)."""
    if isinstance(v, str):
        return [v] if v else []
    return [x for x in (v or []) if isinstance(x, str) and x]


def _dtm(s):
    """시각 있는 ISO 문자열 → aware datetime(시각대 없으면 KST로 봄). 날짜만이면 None."""
    s = str(s or '')
    if len(s) < 13:
        return None
    try:
        x = dt.datetime.fromisoformat(s.replace('Z', '+00:00'))
    except ValueError:
        return None
    return x if x.tzinfo else x.replace(tzinfo=KST)


def eff_date(known_at, fallback=None):
    """사건 뒤 첫 미국 마감 거래일(일봉 날짜 기준) — 뉴욕 16:00 마감 전이면 그날, 뒤면 다음 날. 시각 없으면 그 날짜."""
    x = _dtm(known_at)
    if x is None:
        return _ld(known_at) or _ld(fallback)
    try:
        from zoneinfo import ZoneInfo
        ny = x.astimezone(ZoneInfo('America/New_York'))
    except Exception:
        ny = x.astimezone(dt.timezone(dt.timedelta(hours=-5)))
    return ny.date() + dt.timedelta(days=1) if ny.hour >= 16 else ny.date()


def _before(a, b):
    """a가 b보다 앞인가(둘 다 시각 있으면 시각, 아니면 날짜 문자열)."""
    da, db = _dtm(a), _dtm(b)
    if da and db:
        return da < db
    return str(a or '')[:10] < str(b or '')[:10]


def _after(a, b):
    """a가 b보다 확실히 뒤인가 — 둘 다 시각 있으면 시각, 아니면 날짜가 더 늦을 때만."""
    da, db = _dtm(a), _dtm(b)
    if da and db:
        return da > db
    return str(a or '')[:10] > str(b or '')[:10]


CARD_IN = ('type', 'cls', 'claim', 'syms', 'stance', 'axis', 'src', 'ch', 'nums', 'hits', 'thr', 'z', 'w', 'grade', 'prior', 'lead', 'cue', 'window', 'root',
           'taint', 'views_pct', 'view', 'view_hint', 'pick', 'frames', 'via', 'items')   # I를 재는 데 쓰는 카드 칸


def card_sha(c):
    """카드에서 I에 들어가는 칸만의 지문 — 같은 id라도 글이 바뀌었으면 앞에 잰 I를 쓰지 않게(검수 2차 두 번째 시각 1)."""
    import hashlib
    return hashlib.sha1(json.dumps({k: c.get(k) for k in CARD_IN if c.get(k) is not None}, ensure_ascii=False, sort_keys=True, default=str).encode()).hexdigest()[:12]


def card_key(c):
    return c.get('id') or c.get('event_id')


def text_of(c):
    return ' '.join(str(c.get(k) or '') for k in ('title', 'claim'))


# ── 맥락(자료 읽는 곳 — 시험에선 바꿔 끼움) ──
class Ctx:
    """closes(sym) → [(date, close)] · news(syms, since, until) → [event] · eps(sym) → [(date, v)] · history(date, days) → [card]."""

    def __init__(self, date, closes=None, news=None, eps=None, history=None, hot_thr=None, series=None):
        self.date = date
        self._closes, self._news, self._eps, self._hist, self._series = closes, news, eps, history, series
        self.prior = _load(os.path.join(THESIS, 'lead_prior.json'), {}) or {}
        self.src = _load(os.path.join(THESIS, 'lead_src.json'), {}) or {}
        self.lines = _load(os.path.join(THESIS, 'lines.json'), {}) or {}
        self.pinned = (_load(os.path.join(THESIS, 'memory', 'pinned.json'), {}) or {}).get('items') or []
        self.hot_thr = hot_thr if hot_thr is not None else recent_hot_thr(date)
        self._cache = {}

    def closes(self, sym):
        if sym not in self._cache:
            try:
                self._cache[sym] = self._closes(sym) if self._closes else []
            except Exception:
                self._cache[sym] = []
        return self._cache[sym]

    def _memo(self, k, fn, dflt):
        if k not in self._cache:
            try:
                self._cache[k] = fn()
            except Exception:
                self._cache[k] = dflt
        return self._cache[k]

    def news(self, syms, since, until):
        if not self._news:
            return None
        return self._memo(('news', tuple(sorted(syms)), since, until), lambda: self._news(syms, since, until), None)

    def series(self, sid):
        return self._memo(('series', sid), lambda: sorted(self._series(sid)) if self._series else [], [])

    def eps(self, sym):
        return self._memo(('eps', sym), lambda: sorted(self._eps(sym)) if self._eps else [], [])

    def history(self, days=14):
        k = ('hist', days)
        if k not in self._cache:
            try:
                self._cache[k] = self._hist(self.date, days) if self._hist else []
            except Exception:
                self._cache[k] = []
        return self._cache[k]


def recent_hot_thr(date, n=5):
    """최근 5판 핫이슈의 thr — K(이미 알려짐) 0.7."""
    out, seen = set(), 0
    try:
        names = sorted(f for f in os.listdir(EDITIONS) if re.match(r'\d{4}-\d{2}-\d{2}\.json$', f) and f[:10] < str(date))
    except OSError:
        return out
    for f in reversed(names):
        d = _load(os.path.join(EDITIONS, f), {}) or {}
        for h in (d.get('front') or {}).get('hot') or []:
            t = h.get('thr')
            out.update([t] if isinstance(t, str) else [x for x in (t or []) if isinstance(x, str)])
        seen += 1
        if seen >= n:
            break
    out.discard('')
    return out


def server_ctx(date):
    """서버(LEDGER_DIR 있음)에서 쓰는 진짜 맥락 — 공동 시세 풀·사건 장부·yf_est 이력·지난 카드."""
    sys.path.insert(0, DATA)

    def closes(sym):
        import prices
        return _pool_closes(prices, sym)

    def news(syms, since, until):
        # 12/21 고침(brain-preempt 시간 초과 원인 — 5분 스택이 t_crowd·t_crowd_before → ledger.get_events에서 멈춤):
        # 카드마다 사건 장부 날 파일 전부를 다시 읽고 JSON을 풀던 것 → 날 파일을 한 번만 읽어 보도 종류만 들고 있음. 거르는 조건·순서는 get_events와 같음.
        import ledger
        want = set(syms or [])
        out = []
        for day, f in _news_days(ledger.root()):
            if (since and day < since) or (until and day > until):
                continue
            rows = _news_file(f)
            if want:   # 종목 색인으로 바로(12/22) — 줄 순서는 파일 순서 그대로
                idx = _NEWS_FILES[f][2] if rows else {}
                rows = [rows[i] for i in sorted({i for s in want for i in idx.get(s, ())})]
            out.extend(rows)
        return sorted(out, key=lambda e: str(e['known_at']))

    def series(sid):
        import ledger
        r = ledger.get_series([sid])
        rows = r.get(sid) if isinstance(r, dict) else None
        out = []
        for x in rows or []:
            if isinstance(x, dict):
                d, v = x.get('date'), x.get('value', x.get('v'))
            else:
                d, v = x[0], x[1]
            if d and isinstance(v, (int, float)):
                out.append((str(d)[:10], float(v)))
        return out

    def eps(sym):
        return series(f'yf_est:{sym}:eps1y')

    def history(day, days):
        import digest
        d0 = (_ld(day) - dt.timedelta(days=days)).isoformat()
        return digest.get_cards(since=d0, until=day)

    return Ctx(date, closes=closes, news=news, eps=eps, history=history, series=series)


_NEWS_FILES = {}


def _pool_closes(prices, sym):
    """풀 일봉에서 날짜·종가만 — get_daily(allow_fetch=False)와 같은 값. 여섯 칸을 모두 dict로 풀던 것이 brain-preempt 시간의 큰 몫이었다(12/22, 5분 스택 두 번 모두 read_bars)."""
    p = prices.pool_dir()
    f = os.path.join(p, 'bars', prices.fname(sym) + '.csv') if p else None
    if not f or not os.path.exists(f):
        return []
    import csv
    with open(f, encoding='utf-8', newline='') as fh:
        r = csv.reader(fh)
        head = next(r, None) or []
        if 'date' not in head or 'close' not in head:
            return []
        i, j = head.index('date'), head.index('close')
        return [(x[i], float(x[j])) for x in r if len(x) > max(i, j) and x[j] != '']


def _news_days(root):
    return [(os.path.basename(f)[:10], f) for f in sorted(glob.glob(os.path.join(root, 'events', '*.jsonl')))]


def _news_file(f):
    """사건 장부 날 파일 하나의 보도(NEWS_KINDS)만 — 한 번 돌 때 한 번만 읽음(파일 크기·시각이 바뀌면 다시)."""
    try:
        st = os.stat(f)
    except OSError:
        return []
    key = (st.st_size, st.st_mtime)
    hit = _NEWS_FILES.get(f)
    if hit and hit[0] == key:
        return hit[1]
    rows = []
    with open(f, encoding='utf-8') as fh:
        for line in fh:
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if e.get('kind') in NEWS_KINDS:
                rows.append(e)
    idx = {}
    for i, e in enumerate(rows):
        for s in set(e.get('syms') or []):
            idx.setdefault(s, []).append(i)
    _NEWS_FILES[f] = (key, rows, idx)
    return rows


def server_ready():
    """시세 풀·사건 장부가 있는 곳(서버)인가. 없으면(클라우드 세션) P_crowd·N이 1로, P_price·X가 빠져 I가 틀린다
    (12/10 같은 카드 클라우드 52.2 vs 서버 37.7 — 검수 2). 거짓이면 I를 계산하지 않고 비운다(그날 중앙값으로 섞임)."""
    if DATA not in sys.path:
        sys.path.insert(0, DATA)
    try:
        import prices
        import ledger
        return bool(prices.pool_dir()) and bool(glob.glob(os.path.join(ledger.root(), 'events', '*.jsonl')))
    except Exception:  # noqa: BLE001
        return False


# ── 항목별 ──
def _sign(c):
    st = c.get('stance')
    return 1 if st == 'bull' else -1 if st == 'bear' else 0


def _lead_sym(c):
    try:
        sys.path.insert(0, HERE)
        import rules
        s = rules.lead_of(c)
    except Exception:
        s = None
    syms = [x for x in c.get('syms') or [] if isinstance(x, str) and not x.startswith('^') and '=' not in x]
    return s or (syms[0] if syms else None)


def _bench(c):
    for a in _strs(c.get('axis')):
        if a in AXIS_ETF:
            return AXIS_ETF[a]
    return [BENCH]


def L_type(c, prior):
    t = text_of(c).lower()
    for r in prior.get('rules') or []:
        if r.get('types') and c.get('type') not in r['types']:
            continue
        if r.get('cls') and c.get('cls') not in r['cls']:
            continue
        if r.get('need_nums') and not c.get('nums'):
            continue
        kw = r.get('kw')
        if kw and not any(k.lower() in t for k in kw):
            continue
        return float(r['v']), r.get('name')
    return float(prior.get('default', 0.4)), '기본'


def L_link(c, lines):
    """고리 앞쪽 계열 1.0 / judge `lead` 칸만 0.6 / 뒤쪽만 0.3. 카드 cue·hits에 계열·고리 id가 있을 때만."""
    ser, ids = set(), set()   # 계열 단서와 고리 id 단서를 따로(검토 12/9: 섞으면 뒤쪽 적중도 앞쪽으로 셈)
    for k in ('cue', 'series'):
        for x in _strs(c.get(k)):
            (ids if x.startswith('L-') else ser).add(x)
    for h in c.get('hits') or []:
        if isinstance(h, dict):
            ser.update(str(h.get(k)) for k in ('series', 'ind') if h.get(k))
            ids.update(str(h.get(k)) for k in ('line',) if h.get(k))
    lns = lines.get('lines') or []
    if any(ln.get('from') in ser for ln in lns):
        return 1.0
    if any(ln.get('to') in ser for ln in lns):
        return 0.3
    if (isinstance(c.get('lead'), dict) and c['lead'].get('from')) or any(ln.get('id') in ids for ln in lns):
        return 0.6
    return None


def regime_on(date):
    """core/thesis/imp_weights.regime_on — 적용일 전·비상 전환 중·파일 없으면 거짓."""
    try:
        sys.path.insert(0, THESIS)
        import imp_weights
        return imp_weights.regime_on(date)
    except Exception:  # noqa: BLE001
        return False


def L_src(c, src):
    a0, b0 = (src.get('prior') or [1, 1])[:2]
    keys = [c.get('src_key')] + [x.get('src_key') for x in c.get('src') or [] if isinstance(x, dict)]
    for k in keys:
        if k and k in (src.get('src') or {}):
            a, b = src['src'][k][:2]
            return a / (a + b)
    return a0 / (a0 + b0)


ROOT_DEDUP_FROM = '2026-12-26'   # 12/25 노선도 점검: 같은 원문을 여러 방이 옮기면 방마다 한 뿌리로 세던 것 — 이 판부터 원문 주소로 묶음(평가 기간 나눔: core/thesis/CHANGES.md)
_SHORT_RE = re.compile(r'^(buly\.kr|bit\.ly|han\.gl|vo\.la|me2\.kr|t\.co|lrl\.kr|url\.kr|naver\.me)/')
_CLEAN_IDX = {}
_TRACK_Q = re.compile(r'^(utm_.*|fbclid|gclid|igshid|si|feature|ref|ref_src|from|share|shared|mc_cid|mc_eid|cmpid|ocid|spm|s_cid)$', re.I)
_TRACK_HOST = {'youtube.com': {'t', 'si', 'feature', 'pp', 'ab_channel'}, 'youtu.be': {'t', 'si', 'feature'}, 'm.youtube.com': {'t', 'si', 'feature', 'pp'}}   # 사이트마다 다른 꼬리표(t는 게시판 글 번호일 수 있어 유튜브만)
_LIST_Q = {'page', 'p', 'pg', 'q', 'query', 'keyword', 'cat', 'category', 'sort', 'order', 'section', 'sc_section_code', 'tab', 'type', 'limit', 'offset', 'view'}
_PROMO_SEG = {'join', 'subscribe', 'signup', 'invite', 'login', 'register'}
_LIST_SEG = {'news', 'list', 'lists', 'index', 'index.html', 'index.htm', 'index.php', 'main', 'home', 'articlelist.html', 'search', 'category', 'section', 'tag', 'tags'}


def _clean_idx(window, root=None):
    """소화 묶기 전 글 색인(digest/clean/<창>/index.json) — 카드 members가 가리키는 글의 원문 주소·방. 없거나 못 읽으면 {}(담아 두지 않음)."""
    if not window:
        return {}
    root = root or os.environ.get('LEDGER_DIR')
    if not root:
        return {}
    p = os.path.abspath(os.path.join(root, 'digest', 'clean', str(window), 'index.json'))
    try:
        st = os.stat(p)
    except OSError:
        return {}   # 색인이 아직 없을 수 있음 — 빈 값을 담아 두지 않음
    key = (p, st.st_mtime_ns, st.st_size)   # 파일이 바뀌면 다시 읽음
    if key not in _CLEAN_IDX:
        v = _load(p, None)
        if not isinstance(v, dict) or not v:
            return {}
        _CLEAN_IDX[key] = v
    return _CLEAN_IDX[key]


def article_key(url):
    """원문 주소를 기사 하나의 열쇠로. 호스트만 소문자·www 뺌, 경로 대소문자 그대로, 기사 번호가 든 ?뒤(idxno·v·rcpNo…)는 남기고 추적 꼬리표(utm_ 등)만 뺌.
    첫 화면·목록 주소·짧은 길·텔레그램·줄인 주소는 None(같은 사이트 다른 글이 묶이지 않게)."""
    from urllib.parse import urlsplit, parse_qsl, urlencode
    u = str(url or '').strip()
    if not u:
        return None
    if '://' not in u:
        u = 'http://' + u
    try:
        sp = urlsplit(u)
    except ValueError:
        return None
    host = (sp.hostname or '').lower()
    if host.startswith('www.'):
        host = host[4:]
    path = sp.path.rstrip('/')
    if not host or host in ('t.me', 'telegram.me', 'telegram.dog') or _SHORT_RE.match(host + '/'):
        return None   # 텔레그램 방 주소·줄인 주소는 방 기준
    drop = _TRACK_HOST.get(host, ())
    q = sorted((k, v) for k, v in parse_qsl(sp.query, keep_blank_values=True) if not _TRACK_Q.match(k) and k not in drop)
    segs = [x for x in path.split('/') if x]
    last = segs[-1].lower() if segs else ''
    if not segs or last in _PROMO_SEG:
        return None   # 첫 화면·가입·홍보 링크
    if last in _LIST_SEG and all(k.lower() in _LIST_Q for k, _ in q):
        return None   # 목록 주소(?page=·?q= 같은 목록용 칸만 있을 때) — news/index.html?mode=view&nid=… 같은 기사는 남김
    if not q and (len(path.lstrip('/')) <= 3 or (len(segs) == 1 and len(last) <= 15 and not re.search(r'\d', last))):
        return None   # 짧은 길·섹션 주소(/world 같은)
    return host + path + ('?' + urlencode(q) if q else '')


def member_roots(c, idx):
    """members 글을 원문 주소로 묶은 독립 뿌리 수 — 기사 열쇠가 없는 글(텔레그램 안 글·줄인 주소·목록)은 (출처 종류, 방)이 한 뿌리.
    글을 하나라도 못 찾거나, members가 문자열이 아니거나, 방 정보도 주소도 없는 글이 있으면 None(옛 셈)."""
    ms = c.get('members') or []
    if not ms or any(not isinstance(m, str) for m in ms):
        return None
    mem = [idx.get(m) for m in ms]
    if any(not isinstance(e, dict) for e in mem):
        return None   # 일부라도 못 찾으면 옛 셈 그대로(모르는 것을 줄이지 않음)
    g = set()
    for e in mem:
        k = article_key(e.get('url'))
        if k:
            g.add('url:' + k)
        else:
            ch = e.get('ch') or e.get('pub')
            if not ch:
                return None   # 방을 모르면 다른 방 글끼리 합쳐질 수 있음
            g.add(('ch', e.get('src'), ch))
    return len(g)


def roots_of(c, day=None, idx=None):
    """독립 뿌리 수. day가 ROOT_DEDUP_FROM 이후면 members를 원문 주소로 묶은 수와 견줘 작은 쪽(옮김 중복만 걷어냄 — 늘리지는 않음)."""
    n = _roots_raw(c)
    if day and str(day)[:10] >= ROOT_DEDUP_FROM and not c.get('root'):
        m = member_roots(c, idx if idx is not None else _clean_idx(c.get('window')))
        if m is not None and m < n:
            return max(1, m)
    return n


def _roots_raw(c):
    rs = set()
    for x in c.get('src') or []:
        if isinstance(x, dict):
            k = x.get('src_key') or x.get('name') or x.get('url')
            if k:
                rs.add(str(k))
    if c.get('src_key'):
        rs.add(c['src_key'])
    return max(1, len(rs)) if not c.get('root') else max(1, len(set(c['root'])) if isinstance(c['root'], list) else 1)


def _ret_series(rows):
    return [(rows[i][0], rows[i][1] / rows[i - 1][1] - 1) for i in range(1, len(rows)) if rows[i - 1][1]]


def _excess(ctx, c):
    sym = _lead_sym(c)
    if not sym or sym == BENCH:
        return None
    bench = _bench(c)
    if sym in bench or sym in sum(AXIS_ETF.values(), []):   # 주인공이 축 ETF 자체면 시장(SPY) 대비
        bench = [BENCH]
    return ctx._memo(('excess', sym, tuple(bench)), lambda: _excess_series(ctx, sym, bench), None)   # 카드·갈래마다 되풀이하지 않게(12/22). 받는 쪽은 읽기만


def _excess_series(ctx, sym, bench):
    a = dict(_ret_series(ctx.closes(sym)))
    if sym != BENCH and sym not in sum(AXIS_ETF.values(), []):
        ctx._cache.pop(sym, None)   # 주인공 종가는 초과수익만 남기고 놓아줌(메모리 — 서버 2GB)
    if not a:
        return None
    for b in bench:
        br = dict(_ret_series(ctx.closes(b)))
        if br:
            return sorted((d, a[d] - br[d]) for d in a if d in br)
    return None


def P_price(ctx, c, known):
    """known_at 전 20거래일 초과수익: 카드 방향(없으면 크기)으로 0.5σ 이내 1, 2σ 초과 0, 사이 선형."""
    er = _excess(ctx, c)
    if not er or not known:
        return None
    before = [v for d, v in er if d < known.isoformat()]
    if len(before) < 80:
        return None
    win, base = before[-20:], before[-80:-20]
    sd = statistics.pstdev(base)
    if not sd:
        return None
    z = sum(win) / (sd * math.sqrt(20))
    s = _sign(c)
    m = z * s if s else abs(z)
    return _clip01(1 - (m - 0.5) / 1.5) if m > 0.5 else 1.0


def X_term(ctx, c, known):
    """좋은 소식인데 첫 거래일 AR_z≤−1, 나쁜 소식인데 ≥+1 → 1, 아니면 0. 첫 거래일이 아직 없으면 결측."""
    s = _sign(c)
    er = _excess(ctx, c)
    if not s or not er or not known:
        return None
    after = [(d, v) for d, v in er if d >= known.isoformat()]
    before = [v for d, v in er if d < known.isoformat()][-60:]
    if not after or len(before) < 20:
        return None
    sd = statistics.pstdev(before)
    if not sd:
        return None
    z = after[0][1] / sd
    return 1.0 if (s > 0 and z <= -1) or (s < 0 and z >= 1) else 0.0


def _kday(e):
    """보도 한 건의 KST 날짜(YYYY-MM-DD) — known_at이 UTC 시각이면 앞 10글자가 하루 어긋남(12/11 검수 15). 시각 없으면 day 그대로."""
    k = e.get('known_at')
    d = _kst_day(k) if isinstance(k, str) else None
    return d or str(k or e.get('day') or '')[:10]


@functools.lru_cache(maxsize=50000)
def _kst_day(s):
    x = _dtm(s)
    return x.astimezone(KST).date().isoformat() if x is not None else None


CROWD_START = '2026-12-08'   # 보도 수집(알파카) 시작 — 30일 기준선이 덜 찬 동안은 이 날 뒤 날만으로 중앙값(검수 2)


def P_crowd(ctx, c, day):
    syms = _strs(c.get('syms'))
    if not syms:
        return None
    d = _ld(day)
    ev = ctx.news(syms, (d - dt.timedelta(days=33)).isoformat(), d.isoformat())
    if ev is None:
        return None
    cut = c.get('known_at') or c.get('made_at')
    own = {x for s in c.get('src') or [] if isinstance(s, dict) for x in (s.get('url'), s.get('src_key')) if x}
    cnt = {}
    for e in ev:
        if cut and _after(e.get('known_at') or e.get('day'), cut):
            continue   # 카드보다 뒤에 나온 기사는 세지 않음(그때 시점)
        if own and (e.get('url') in own or e.get('src_key') in own):
            continue   # 카드 자기 뿌리(원문)는 '퍼짐'으로 세지 않음(검수 8)
        k = _kday(e)
        if k:
            cnt[k] = cnt.get(k, 0) + 1
    if not cnt:
        return None   # 33일 보도 0건 = 잴 자료 없음 → 결측(조용함 1.0으로 세지 않음 — 검수 8)
    c72 = sum(v for k, v in cnt.items() if k > (d - dt.timedelta(days=3)).isoformat())
    # 12/11 검수 2: 72시간 1건만 있어도 0이던 것(리허설 80건 중 77건 0.0) → 평소 3일 합 대비 배수로.
    # m30 = 지난 30일(72시간 창 앞) 3일 합의 중앙값(바닥 1), 평소면 1, 평소의 3배면 0.
    sums = []
    for i in range(3, 31):
        win = [(d - dt.timedelta(days=i + j)).isoformat() for j in range(3)]
        if min(win) < CROWD_START:
            continue   # 수집 시작 전 날이 낀 창은 뺌(있는 날만으로)
        sums.append(sum(cnt.get(x, 0) for x in win))
    if not sums:
        # 12/12 API 실행기(동결 전 검수 서버 몫 3): 기준 창이 하나도 없으면(수집 시작 12/8 뒤 첫 3일 창은 12/13부터) 결측.
        # 바닥 1로 두면 12/11·12/12는 72시간 3건만 넘어도 모두 0 — 실측 12/11 판 24장 중 21장 0(검수 8 '잴 자료 없음 → 결측'과 같은 원칙)
        return None
    m30 = max(statistics.median(sums), 1.0)
    return _clip01(1 - min(1.0, max(0.0, c72 / m30 - 1) / 2))


def P_cons(ctx, c, known):
    """+1y EPS 30일 변화가 카드 방향으로 1% 이내 1, 3% 초과 0. 이력 20일 전엔 결측."""
    sym, s = _lead_sym(c), _sign(c)
    if not sym or not known:
        return None
    rows = sorted((d, v) for d, v in ctx.eps(sym) if d <= known.isoformat())   # 값이 바뀐 날만 적힌 계단 계열
    if not rows or (known - _ld(rows[0][0])).days < 20:
        return None
    lo = (known - dt.timedelta(days=30)).isoformat()
    olds = [v for d, v in rows if d <= lo]
    old = olds[-1] if olds else rows[0][1]
    base = sorted(ctx.series(f'yf_est:{sym}:base1y'))
    if base:   # 회계연도 교체가 30일 안에 있으면 비교 불가
        b0 = [v for d, v in base if d <= lo]
        b1 = [v for d, v in base if d <= known.isoformat()]
        if b0 and b1 and b0[-1] != b1[-1]:
            return None
    if not old or abs(old) < 0.05 or (old < 0) != (rows[-1][1] < 0):
        return None   # 적자 전환·극소 분모는 결측
    ch = (rows[-1][1] - old) / abs(old) * 100
    m = ch * s if s else abs(ch)
    return 1.0 if m <= 1 else 0.0 if m >= 3 else _clip01(1 - (m - 1) / 2)


def _grams(t):
    t = re.sub(r'\s+', '', t or '')
    return {t[i:i + 3] for i in range(len(t) - 2)}


def N_term(ctx, c):
    g = _grams(c.get('claim'))
    me = card_key(c)
    keys = set(_strs(c.get('syms'))) | set(_strs(c.get('thr')))
    cut = c.get('known_at') or c.get('made_at')
    jmax = 0.0
    for h in ctx.history(14):
        if card_key(h) == me or not g:
            continue
        hk = h.get('known_at') or h.get('made_at')
        if cut and hk and not _before(hk, cut) and (_dtm(hk) and _dtm(cut) or str(hk)[:10] > str(cut)[:10]):
            continue   # 이 카드 뒤에 나온 카드는 비교하지 않음(그때 시점)
        if keys and not (keys & (set(_strs(h.get('syms'))) | set(_strs(h.get('thr'))))):
            continue
        hg = _grams(h.get('claim'))
        if hg:
            jmax = max(jmax, len(g & hg) / len(g | hg))
    z = c.get('z')
    zt = min(1.0, abs(z) / 3) if isinstance(z, (int, float)) else 0.0
    return max(1 - jmax, zt)


def Q_term(c, roots):
    if c.get('taint'):
        return 0.0
    w = c.get('w') if isinstance(c.get('w'), (int, float)) else None
    a = 0.5 * min(1.0, w / 2) if w is not None else None
    b = 0.5 * min(1.0, (roots - 1) / 3)
    if a is None:
        return b / 0.5   # w 없으면 뿌리 항만으로 다시 정규화(12/11 검수 9a — 0.25 고정값 탓에 B 150/150이 0)
    return a + b


def R_term(c, lines):
    """'깨짐 지표 직접'만 1.0 — hits 중 dir '-'(깨짐 쪽)이거나 논리 줄(lines.json lines[].from·to) 지표에 바로 닿은 hit.
    그 밖의 hits는 0.7(12/10 검수 12 — 어느 지표든 hits만 있으면 1.0이던 것)."""
    hits = [h for h in c.get('hits') or [] if isinstance(h, dict)]
    line_ind = {x for ln in (lines.get('lines') or []) if isinstance(ln, dict) for x in (ln.get('from'), ln.get('to')) if isinstance(x, str)}
    if any(h.get('dir') == '-' or h.get('to') in line_ind for h in hits):
        return 1.0
    if hits:
        return 0.7
    line_thr = set()
    for fid, fr in (lines.get('frames') or {}).items():
        line_thr.update(x for x in (fr.get('thr') or []) if isinstance(x, str))
    thr = set(_strs(c.get('thr')))
    if c.get('cue') or (thr & line_thr):
        return 0.7
    if _strs(c.get('axis')):
        return 0.4
    if c.get('window') or any(str(t).startswith('win-') for t in thr):
        return 0.2
    return 0.0


def B_term(c, N, R, Q, roots):
    if c.get('taint') or not (c.get('src') or c.get('src_key')):
        return 0.0          # 원천 불명은 B=0
    has_w = isinstance(c.get('w'), (int, float))
    # w 없는 카드는 Q가 뿌리 항뿐이라 '뿌리 1~2개'와 Q≥0.5가 함께 설 수 없다 — 뿌리 조건만 본다(검수 9a)
    if not (N >= 0.5 and R is not None and R >= 0.4 and (Q >= 0.5 or not has_w) and 1 <= roots <= 2):
        return 0.0
    b = 0.0
    if c.get('type') in ('report', 'event') and c.get('nums'):
        b += 0.035          # 1차 자료
    if any(isinstance(n, dict) and n.get('u') and n.get('date') for n in c.get('nums') or []):
        b += 0.035          # 단위·기간 있는 숫자
    if c.get('type') == 'fringe' or str(c.get('grade') or '') in ('C', 'D'):
        b += 0.03           # 주류 밖
    return min(b, 0.10)


def K_term(ctx, c, roots):
    k = min(1.0, math.log2(1 + roots) / 4)
    v = c.get('views_pct')
    if isinstance(v, (int, float)):
        k = max(k, _clip01(v / 100.0))   # 0~100 백분위로 고정
    thr = set(_strs(c.get('thr')))
    if thr & ctx.hot_thr:
        k = max(k, 0.7)
    return k


def pinned_of(ctx, c):
    t = text_of(c).lower()
    for p in ctx.pinned:
        if any(k.lower() in t for k in p.get('cards') or []):
            return p.get('id')
    return None


def compute_one(ctx, c, day=None):
    day = day or ctx.date
    kt = c.get('known_at') or c.get('made_at')
    known = eff_date(kt, day)
    miss, parts = [], {}
    lt, lt_name = L_type(c, ctx.prior)
    ll = L_link(c, ctx.lines)
    ls = L_src(c, ctx.src)
    if ls is not None and regime_on(ctx.date):   # 국면 깃발(final.md 3-5): L_src를 사전값 쪽으로 30% 되돌림
        a0, b0 = (ctx.src.get('prior') or [1, 1])[:2]
        ls = ls + 0.3 * (a0 / (a0 + b0) - ls)
    lw = [(0.4, lt), (0.3, ll), (0.3, ls)]
    if ll is None:
        miss.append('L_link')
    lw = [(w, v) for w, v in lw if v is not None]
    parts['L'] = sum(w * v for w, v in lw) / sum(w for w, _ in lw)
    pc, pr, pcons = P_crowd(ctx, c, day), P_price(ctx, c, known), P_cons(ctx, c, known)
    for n, v in (('P_crowd', pc), ('P_price', pr), ('P_cons', pcons)):
        if v is None:
            miss.append(n)
    ps = [v for v in (pc, pr, pcons) if v is not None]
    parts['P'] = sum(ps) / len(ps) if ps else None
    parts['X'] = X_term(ctx, c, known)
    parts['N'] = N_term(ctx, c)
    roots = roots_of(c, day=ctx.date)
    parts['Q'] = Q_term(c, roots)
    parts['R'] = R_term(c, ctx.lines)
    parts['V'] = V_term(c)
    for k in ('P', 'X', 'V'):
        if parts[k] is None and k not in miss:
            miss.append(k)
    have = {k: v for k, v in parts.items() if v is not None}
    wsum = sum(W[k] for k in have)
    base = sum(W[k] * v for k, v in have.items()) / wsum if wsum else 0.0
    B = B_term(c, parts['N'], parts['R'], parts['Q'], roots)
    S = S_term(c)
    K = K_term(ctx, c, roots)
    pp = [v for v in (pcons, pr) if v is not None]
    p_pc = sum(pp) / len(pp) if pp else 0.5
    k_eff = K * (0.5 + 0.5 * (1 - p_pc))
    pin = pinned_of(ctx, c)
    z = c.get('z')
    pinned = bool(pin and ((isinstance(z, (int, float)) and abs(z) >= 2) or (c.get('type') in ('event', 'report') and parts['N'] >= 0.5)))
    if pinned:
        k_eff = 0.0   # K 면제
    I = 100 * (base + B) * (1 - 0.4 * k_eff)
    flags = []
    if any(isinstance(h, dict) and h.get('dir') == '-' for h in c.get('hits') or []):
        I *= 1.3
        flags.append('깨짐쪽×1.3')
    I += 100 * S * (1 - 0.4 * k_eff)   # 지정 방 가산은 깨짐쪽 ×1.3 뒤에 더함 — I를 100·bonus(최대 6점) 넘게 올리지 않음(B 검수 12/9)
    if pinned:
        I = max(I, 80.0)
        flags.append(f'잊지않음:{pin}')
    I = max(0.0, min(100.0, I))
    r = lambda v: None if v is None else round(v, 3)
    return {'I': round(I, 1), 'L': r(parts['L']), 'L_type': lt_name, 'P': r(parts['P']), 'P_crowd': r(pc), 'P_price': r(pr),
            'P_cons': r(pcons), 'X': r(parts['X']), 'N': r(parts['N']), 'Q': r(parts['Q']), 'R': r(parts['R']), 'V': r(parts['V']), 'S': r(S), 'B': r(B),
            'K': r(K), 'K_eff': r(k_eff), 'roots': roots, 'miss': miss, 'flags': flags, 'ver': VER}


def compute(ctx, cards):
    out = {}
    for c in cards:
        if isinstance(c, dict) and card_key(c):
            try:
                out[card_key(c)] = dict(compute_one(ctx, c), sha=card_sha(c), **({'at': ctx.got} if getattr(ctx, 'got', None) else {}))
            except Exception as e:   # 한 장이 틀려도 나머지는 — 그 카드는 옛 순서
                out[card_key(c)] = {'I': None, 'err': str(e)[:200], 'ver': VER, 'sha': card_sha(c)}
    return out


def attach(cards, imp):
    """카드에 imp{} 붙이기(사본 아님 — 제자리). 없는 카드는 그대로."""
    for c in cards:
        if isinstance(c, dict):
            x = imp.get(card_key(c)) or imp.get(c.get('event_id'))
            if x and x.get('I') is not None:
                c['imp'] = x
    return cards


def ledger_root():
    return os.environ.get('LEDGER_DIR')


def day_path(date, root=None):
    return os.path.join(root or ledger_root() or '', 'digest', 'day', date, 'imp.json')


def save_json(p, doc):
    """임시 파일에 쓰고 바꿔 끼움(중간에 끊겨도 반쪽 파일 없음)."""
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False)
    os.replace(tmp, p)


def merge_day(date, root, cards=None, **top):
    """imp.json에 cards를 덧붙이고 최상위 칸(shadow 등)은 그대로 둔다."""
    p = day_path(date, root)
    doc = _load(p, {}) or {}
    at = dt.datetime.now(KST).isoformat(timespec='seconds')
    if cards:   # 카드마다 계산한 시각 — 비상 감시(brain_metrics c1)가 그때 장부에 들어와 있던 보도로만 다시 잰다(검수 2차 1)
        doc.setdefault('cards', {}).update({k: dict(v, at=v.get('at') or at) if isinstance(v, dict) else v for k, v in cards.items()})
        doc['cards_at'] = at
    doc.update(top)
    doc.update(date=date, ver=VER, at=at)
    save_json(p, doc)
    return doc


CUT_VER = 'v2'     # 잣대가 바뀌면 올린다 — 소급(backfill) 점수를 새 잣대로 다시 계산(검수 2차 6: v2 = pm도 그 판 날짜 06:00 + known 채우기)
SEL_HM = '06:00'   # 판 날짜 선정 시각(KST) — 그날 점수는 이 시각에 알 수 있던 자료로만(리허설 3 '새는 정보', 12/9 B)


def _last_close(cut):
    """선정 시각보다 엄격히 앞서 끝난 마지막 미국 마감 날짜 — 뉴욕 16:00 정각까지는 전날(12/10 검수 5: 겨울 06:00 KST =
    16:00 EST 정각이라 막 끝난 마감이 풀에 아직 없는데 들어가던 것)."""
    try:
        from zoneinfo import ZoneInfo
        ny = cut.astimezone(ZoneInfo('America/New_York'))
    except Exception:  # noqa: BLE001
        ny = cut.astimezone(dt.timezone(dt.timedelta(hours=-5)))
    after = (ny.hour, ny.minute, ny.second, ny.microsecond) > (16, 0, 0, 0)
    return (ny.date() if after else ny.date() - dt.timedelta(days=1)).isoformat()


def cut_mark(date):
    """imp.json의 cut 표식 — 어느 날짜·시각·잣대로 잘랐나."""
    return f'{str(date)[:10]} {SEL_HM} {CUT_VER}'


def sel_ctx(date, hm=None, base=None, cut_day=None, got=None):
    """그날 점수용 맥락 = server_ctx를 선정 시각에서 자른 것. 시세는 끝난 미국 마감까지, 보도·지난 카드는 시각까지,
    추정치·계열은 전날까지(yf-est가 07:20에 그날 줄을 씀). 12/9 리허설 1차: 소급 계산(preempt 백필)에서 X(첫 거래일 반응)가
    선정 뒤 마감으로 채워져 I가 바뀌던 것을 막는다. 결과 채점(preempt의 server_ctx(until))은 미래를 봐야 하므로 그대로.
    got: 이 시각 뒤에 장부에 들어온(got_at) 보도도 뺀다 — 밤새 나온 기사가 아침 계산 뒤(알파카 08:10·20:10)에 들어와도 그때 값을 되살릴 수 있게."""
    base = base or server_ctx(date)
    h, m = (int(x) for x in (hm or SEL_HM).split(':'))
    cut = dt.datetime.combine(_ld(cut_day or date), dt.time(h, m), KST)   # cut_day: pm 카드는 다음 날 판에서 고르므로 그날 06:00
    iso, lc, cd = cut.isoformat(timespec='minutes'), _last_close(cut), str(cut_day or date)[:10]

    def closes(sym):
        return [(d, v) for d, v in (base._closes(sym) if base._closes else []) if str(d)[:10] <= lc]

    def news(syms, since, until):
        ev = base._news(syms, since, until) if base._news else None
        return None if ev is None else [e for e in ev if not _after(e.get('known_at') or e.get('day'), iso)
                                        and not (got and e.get('got_at') and _after(e['got_at'], got))]

    def eps(sym):
        return [(d, v) for d, v in (base._eps(sym) if base._eps else []) if str(d)[:10] < cd]

    def series(sid):
        return [(d, v) for d, v in (base._series(sid) if base._series else []) if str(d)[:10] < cd]

    def history(day, days):
        return [c for c in (base._hist(day, days) if base._hist else []) if not _after(c.get('known_at') or c.get('made_at'), iso)]

    x = Ctx(base.date, closes=closes, news=news if base._news else None, eps=eps, history=history, hot_thr=set(base.hot_thr), series=series)
    x.prior, x.src, x.lines, x.pinned = base.prior, base.src, base.lines, base.pinned
    x.cut, x.got = iso, got
    return x


KNOWN_DFLT = {'am': '05:50', 'pm': '18:20'}   # 소화 묶음 끝 시각(core/data/digest.py WINDOWS) — 카드에 known_at이 없을 때


def fill_known(cards, date, kind, cut=None):
    """day/<날짜>/am·pm.json 카드에는 known_at·made_at이 없어 known이 판 날짜로 잡혔다(검수 8 — X·P의 기준일이 하루 밀림).
    없는 카드만 그 묶음 끝 시각(그때까지 알려진 것)으로 채운 얕은 사본을 돌려준다. 원본·장부는 그대로.
    cut(판의 선정 시각)이 그보다 앞이면 cut으로 — 알려진 시각이 자르는 시각보다 미래인 모순을 없앤다(검수 2차 5: 그날 판 06:00으로 재는 pm 18:20).
    지난 카드(전날 pm)는 제 날짜로 부르면 전날 18:20 그대로 남는다."""
    hm = KNOWN_DFLT.get(kind)
    if not hm:
        return list(cards or [])
    at = f'{str(date)[:10]}T{hm}:00+09:00'
    if cut and _after(at, cut):
        at = cut
    return [dict(c, known_at=at) if isinstance(c, dict) and not (c.get('known_at') or c.get('made_at')) else c for c in cards or []]


def compute_sel(date, am, pm):
    """am·pm 카드 모두 그 판 날짜(date) 06:00에서 자른 맥락으로 — 늦게·소급으로 돌려도 같은 값(12/9 GPT 검토).
    pm을 다음 날 06:00에서 자르면 하루 미래가 열려 같은 날 am과 잣대가 달랐다(12/10 검수 10). 비상 감시(brain_metrics c1)도 이 잣대."""
    got = dt.datetime.now(KST).isoformat(timespec='seconds')   # 자료를 읽기 전에 한 번 못박음 — 계산 도중 들어온 보도가 카드마다 다르게 섞이지 않고, 감시가 같은 상한으로 되잼
    base = server_ctx(date)
    ctx = sel_ctx(date, base=base, got=got)
    imp = compute(ctx, fill_known(am, date, 'am', ctx.cut)) if am else {}
    if pm:
        imp.update(compute(ctx, fill_known(pm, date, 'pm', ctx.cut)))
    return imp


def read_am(root, date):
    """am.json을 한 번만 읽어 (카드, 지문) — 읽는 사이 파일이 바뀌어도 카드와 지문이 어긋나지 않게."""
    import hashlib
    try:
        with open(os.path.join(root, 'digest', 'day', date, 'am.json'), 'rb') as f:
            raw = f.read()
        d = json.loads(raw.decode('utf-8'))
    except (OSError, ValueError):
        return [], None
    return (d.get('cards') if isinstance(d, dict) else d) or [], hashlib.sha1(raw).hexdigest()[:16]


def file_sha(p):
    """소화 카드 파일의 지문 — slate가 '지금 카드로 잰 I인가'를 시각 대신 이걸로 먼저 본다(검수 2차 2)."""
    import hashlib
    try:
        with open(p, 'rb') as f:
            return hashlib.sha1(f.read()).hexdigest()[:16]
    except OSError:
        return None


def load_day(date, root=None):
    return ((_load(day_path(date, root), {}) or {}).get('cards')) or {}


def cmd_compute(date, kinds=('am', 'pm'), root=None):
    root = root or ledger_root()
    if not root:
        print('LEDGER_DIR가 없음 — 서버에서 돌린다', file=sys.stderr)
        return 2
    by = {}
    am_cards, sha = read_am(root, date)
    old = _load(day_path(date, root), {}) or {}
    if 'am' in kinds and 'pm' not in kinds and sha and old.get('am_sha') == sha and old.get('cut') == cut_mark(date) \
            and all(isinstance(v, dict) and v.get('I') is not None for v in (old.get('cards') or {'': None}).values()):
        print(json.dumps({'date': date, 'same': True, 'cards': len(old['cards'])}, ensure_ascii=False))   # 05:42에 같은 카드로 이미 다 잼
        return 0
    for k in kinds:
        if k == 'am':
            by[k] = am_cards
            continue
        d = _load(os.path.join(root, 'digest', 'day', date, f'{k}.json'))
        by[k] = (d.get('cards') if isinstance(d, dict) else d) or []
    imp = compute_sel(date, by.get('am') or [], by.get('pm') or [])   # 선정 시각에서 자른 자료로(늦게 다시 돌려도 같은 값)
    p = day_path(date, root)
    merge_day(date, root, imp, cut=cut_mark(date), **({'am_sha': sha} if 'am' in kinds and sha else {}))
    n = sum(1 for v in imp.values() if v.get('I') is not None)
    print(json.dumps({'date': date, 'cards': len(imp), 'scored': n, 'out': p}, ensure_ascii=False))
    return 0


# ── 선점 채점(final.md 3-5) — preempt·label. 토큰 0, 전부 그때 시점 자료로(값은 장부 asof) ──
CROWD_X, CROWD_MIN, CROWD_ROOTS = 3, 5, 3
WINDOWS = {'y5': 5, 'Y4': 20, 'Y8': 40}          # 판정 창(앞보기 기본 2개월=8주 — final.md 10절, D-hq-2026-12-09-5)
MAX_WINDOWS = {'Y13': 65}                         # '최대' 칸 — 기록만, 판정엔 쓰지 않음(3개월 상한)
PREEMPT_LOG = 'preempt.jsonl'
SCORE_PUBLIC = os.path.join(HUB, 'core', 'brief', 'preempt_score.json')


def _tdays(ctx):
    return [d for d, _ in ctx.closes(BENCH)]


def _tidx(days, d):
    """d 이상인 첫 거래일 자리(없으면 None)."""
    for i, x in enumerate(days):
        if x >= d:
            return i
    return None


def _ev_root(e):
    """보도 한 건의 뿌리 — alpaca_news는 src가 모두 'alpaca'라 실제 매체(metrics.source·주소 도메인)로(검수 8)."""
    m = e.get('metrics') if isinstance(e.get('metrics'), dict) else {}
    if m.get('source'):
        return f"{e.get('src') or ''}:{m['source']}"
    u = re.match(r'https?://([^/]+)', str(e.get('url') or ''))
    if u:
        return u.group(1).lower()
    if e.get('src_key'):   # 원문 한 건의 이름일 수 있어 매체·주소가 없을 때만(검수 2차 4 — 같은 매체 여러 기사가 다른 뿌리로 세어지던 것)
        return str(e['src_key'])
    return str(e.get('src') or e.get('ch') or e.get('id'))


def t_crowd(ctx, c, start, until):
    syms = [x for x in c.get('syms') or [] if isinstance(x, str)]
    if not syms:
        return None, '결측'
    d0 = _ld(start)
    ev = ctx.news(syms, (d0 - dt.timedelta(days=30)).isoformat(), until)
    if ev is None:
        return None, '결측'
    by = {}
    for e in ev:
        k = _kday(e)   # KST 날짜로 묶음(검수 15)
        if k:
            by.setdefault(k, []).append(e)
    d = d0
    while d.isoformat() <= until:
        base = [len(by.get((d - dt.timedelta(days=i)).isoformat(), [])) for i in range(1, 31)]
        m30 = statistics.median(base)
        today = by.get(d.isoformat(), [])
        roots = {_ev_root(e) for e in today}
        if len(today) >= max(CROWD_MIN, CROWD_X * m30) and len(roots) >= CROWD_ROOTS:
            return d.isoformat(), None
        d += dt.timedelta(days=1)
    return None, '우측 검열'


PRE_DAYS = 3          # 선정 전 확산을 보는 창 — 선정 전 3일(72시간, P_crowd와 같은 창)
PRE_BASE_MIN = 7      # 그 날의 30일 기준선에 수집 시작(CROWD_START) 뒤 날이 이만큼 없으면 '미확인'(기준 창 복원 불가)


def t_crowd_before(ctx, c, t_sel):
    """선정 전에 같은 사건이 이미 퍼졌나(M1 '이미 알려짐') → (급증일, 상태). t_crowd(선정일부터 앞으로)와 문턱·뿌리 수는 같다.
    본 날 = 선정 전 PRE_DAYS일 중 카드 원천이 알려진 날(known_at·ts_pub) 하루 전부터 — 그 앞 급증은 같은 종목의 다른 사건으로 보고 세지 않는다.
    그날의 30일 기준선(수집 시작 뒤 날만)이 PRE_BASE_MIN일 안 되면 그날은 못 잼. 본 날이 모두 못 잰 날이면 '미확인'."""
    syms = [x for x in c.get('syms') or [] if isinstance(x, str)]
    if not syms or not t_sel:
        return None, '결측'
    d0 = _ld(t_sel)
    lo = d0 - dt.timedelta(days=PRE_DAYS)
    ka = c.get('known_at') or c.get('ts_pub')
    kx = _dtm(ka)
    k = kx.astimezone(KST).date() if kx else _ld(ka)   # 원천이 알려진 KST 날짜
    if k:
        lo = max(lo, k - dt.timedelta(days=1))
    if lo >= d0:
        return None, None   # 선정 당일 알려진 카드 — 앞에 볼 날이 없음(급증 없음)
    ev = ctx.news(syms, (lo - dt.timedelta(days=30)).isoformat(), (d0 - dt.timedelta(days=1)).isoformat())
    if ev is None:
        return None, '결측'
    by = {}
    for e in ev:
        kd = _kday(e)
        if kd:
            by.setdefault(kd, []).append(e)
    d, seen, hit = lo, 0, None
    while d < d0:
        days = [(d - dt.timedelta(days=i)).isoformat() for i in range(1, 31)]
        base = [len(by.get(x, [])) for x in days if x >= CROWD_START]
        if len(base) >= PRE_BASE_MIN:
            seen += 1
            m30 = statistics.median(base)
            today = by.get(d.isoformat(), [])
            if len(today) >= max(CROWD_MIN, CROWD_X * m30) and len({_ev_root(e) for e in today}) >= CROWD_ROOTS:
                hit = hit or d.isoformat()
        d += dt.timedelta(days=1)
    if hit:
        return hit, None
    return (None, None) if seen else (None, '미확인')


def t_cons(ctx, c, start, until):
    sym, sg = _lead_sym(c), _sign(c)
    if not sym or not sg:
        return None, '결측'
    eps = [(d, v) for d, v in ctx.series(f'yf_est:{sym}:eps1y') if d <= until]
    rev = [(d, v) for d, v in ctx.series(f'yf_est:{sym}:rev30') if d <= until]
    base = [v for d, v in eps if d <= start]
    if not base or (eps and (_ld(eps[0][0]) - _ld(start)).days > -20 and len(base) < 2):
        return None, '결측'      # 이력 20일 전엔 결측(설계)
    b = base[-1]
    for d, v in eps:
        if d > start and b and sg * (v / b - 1) * 100 >= 2:
            return d, None
    for d, v in rev:
        if d > start and sg * v > 3:
            return d, None
    return None, '우측 검열'


def eve_session(t_sel):
    """선정 직전 세션 — 판 날짜 06:00 KST(SEL_HM)에 이미 끝난 마지막 미국 정규장 날짜(16:00 정각 마감 포함).
    겨울엔 06:00 KST = 16:00 EST 정각이라 _last_close(풀에 아직 없는 마감은 뺌)와 하루 어긋난다(12/11 검수 3)."""
    h, m = (int(x) for x in SEL_HM.split(':'))
    cut = dt.datetime.combine(_ld(t_sel), dt.time(h, m), KST)
    try:
        from zoneinfo import ZoneInfo
        ny = cut.astimezone(ZoneInfo('America/New_York'))
    except Exception:  # noqa: BLE001
        ny = cut.astimezone(dt.timezone(dt.timedelta(hours=-5)))
    return (ny.date() if (ny.hour, ny.minute) >= (16, 0) else ny.date() - dt.timedelta(days=1)).isoformat()


def z_eve(ctx, c, t_sel):
    """선정 직전 세션의 초과수익 z(그 앞 60거래일 표준편차 기준) — 선정 전에 이미 난 반응(M1 '이미 알려짐', 검수 3). 없으면 None."""
    er = _excess(ctx, c)
    if not er or not t_sel:
        return None
    eve = eve_session(t_sel)
    row = [(d, v) for d, v in er if d <= eve]
    if not row:
        return None
    d0, v0 = row[-1]
    if d0 <= str(_ld(eve) - dt.timedelta(days=5)):
        return None   # 직전 세션 값이 없음(휴장 길게·자료 빔)
    before = [v for d, v in er if d < d0][-60:]
    if len(before) < 20:
        return None
    sd = statistics.pstdev(before)
    return round(v0 / sd, 3) if sd else None


def _er_after(ctx, c, start):
    """선정 뒤 초과수익 — 선정 직전 세션(eve_session) '다음' 세션부터(검수 3). 직전 세션은 선정 전 정보라 뒤에도 앞(sd 기준)에도 안 넣음."""
    er = _excess(ctx, c)
    if not er or not start:
        return None, None
    eve = eve_session(start)
    # 12/12 API 실행기(두 번째 시각 GPT 5·제미나이 2 받음): 월요일·휴장 다음 날은 eve가 비거래일 — 실제 직전 세션(eve 이하 마지막 관측)을 sd 기준에서 뺀다(z_eve와 같은 기준)
    last = [d for d, _ in er if d <= eve]
    cut = last[-1] if last else eve
    before = [v for d, v in er if d < cut][-60:]
    after = [(d, v) for d, v in er if d > eve]
    if len(before) < 20:
        return None, None
    return after, statistics.pstdev(before) or None


def t_px(ctx, c, start, until):
    sg = _sign(c)
    after, sd = _er_after(ctx, c, start)
    if not sg or after is None or not sd:
        return None, '결측'
    cum = 0.0
    for n, (d, v) in enumerate([x for x in after if x[0] <= until], 1):
        cum += v
        if sg * cum > 2 * sd * math.sqrt(n):
            return d, None
    return None, '우측 검열'


REMAIN_MIN_Z = 2.0          # 남은 몫 분모(t_sel−20일→창 끝 총변화)의 사전 최소 폭 — 2σ·√N(N = 20 + 창 길이). 못 넘으면 '분모 미달'(GPT 검토 결정 2, 12/13)
F_MIN_SD = 1.0              # 실물 경로: 대상 계열 변화가 주장 방향 1σ(같은 관측 수 변화의 과거 표준편차) 이상이면 적중(final.md 3-5 '실물 F')
SCORE_VER = 'preempt-2026-12-15.2'   # 채점 정의 판 — 포착/적중 분리·남은 몫 사유·Y8 창 끝·독자 리드(GPT 검토 결정 2·4·5) + 갈래별 대칭 채점·선정 전 확산(Astra 검토 ①②), 12/15 판부터


def _win_end(ctx, t_sel, until, n):
    """창 끝 날짜 — 공통 거래일 달력(BENCH)에서 선정 직전 세션 다음부터 n번째 세션. 달력이 모자라면 그 끝에서 평일로 어림(예정일).
    시장·실물 경로와 무관하게 선정일로만 정해져 다시 돌려도 밀리지 않는다(12/13 두 번째 시각 GPT·제미나이). → (날짜, 익음)"""
    eve = eve_session(t_sel)
    cal = [d for d in _tdays(ctx) if d > eve]
    if len(cal) >= n and cal[n - 1] <= until:
        return cal[n - 1], True
    have = [d for d in cal if d <= until]
    if len(have) >= n:
        return have[n - 1], True
    d = _ld(have[-1]) if have else _ld(eve)
    left = n - len(have)
    while left > 0:
        d += dt.timedelta(days=1)
        if d.weekday() < 5:
            left -= 1
    return d.isoformat(), False


def real_target(c):
    """사전 지정 실물 대상 — 카드 `target{series,dir}`가 먼저, 없으면 `lead.to` 계열 + 카드 방향(stance). → (계열, ±1) 또는 (None, 0)."""
    t = c.get('target') if isinstance(c.get('target'), dict) else None
    if t and t.get('series'):
        d = t.get('dir')
        sg = 1 if d in ('+', 1, 'up') else -1 if d in ('-', -1, 'down') else 0
        return str(t['series']), sg
    ld = c.get('lead') if isinstance(c.get('lead'), dict) else None
    if ld and ld.get('to') and ':' in str(ld['to']):
        return str(ld['to']), _sign(c)
    return None, 0


def real_F(ctx, c, t_sel, end):
    """실물 경로 — 대상 계열이 t_sel(이하 마지막 값) → 창 끝(이하 마지막 값) 사이 움직인 폭을 같은 관측 수 변화의 과거 σ로 잰다.
    → {'cap': 0|1, 'hit': 0|1|None, 'z': …} 또는 None(대상 없음·새 관측 없음·과거 짧음 = 미관측)."""
    sid, sg = real_target(c)
    if not sid:
        return None
    rows = [(d, v) for d, v in ctx.series(sid) if d <= end]
    pre = [v for d, v in rows if d <= t_sel]
    post = [(d, v) for d, v in rows if d > t_sel]
    if len(pre) < 7 or not post:
        return None
    k = len(post)
    ch = [pre[i] - pre[i - k] for i in range(k, len(pre))][-24:]
    if len(ch) < 5:
        return None
    sd = statistics.pstdev(ch)
    if not sd:
        return None
    z = (post[-1][1] - pre[-1]) / sd
    return {'cap': 1 if abs(z) >= F_MIN_SD else 0, 'hit': (1 if sg * z >= F_MIN_SD else 0) if sg else None, 'z': round(z, 3), 'series': sid}


def label(ctx, c, t_sel, until):
    """사후 중요도 — 창마다(1주·4주·8주, 13주는 out['max'] 기록만) 둘로 나눠 잰다(GPT 검토 결정 2, 12/13):
      포착 y(키 y5·Y4·Y8 그대로) = 방향 무관 — 시장(|CAR|≥2σ√n 또는 |컨센서스|≥3%) 또는 실물(대상 계열 |z|≥1σ). M4·'잘못 고름'·'늦음'에 쓴다.
      적중 hit[창]           = 사전 지정 대상·부호 일치 — 시장(카드 방향 CAR≥2σ√n 또는 방향 컨센서스≥3%) 또는 실물(방향 z≥1σ). M3·M7·채널 학습에 쓴다.
    창이 덜 차면 None(대기). end[창] = 창 끝 날짜(익지 않았으면 예정일), path[창] = 적중 경로('시장'·'실물'·'둘 다')."""
    after, sd = _er_after(ctx, c, t_sel)
    sym, sg = _lead_sym(c), _sign(c)
    eps = ctx.series(f'yf_est:{sym}:eps1y') if sym else []
    b = [v for d, v in eps if d <= t_sel]
    out, mx, hit, path, ends, F = {}, {}, {}, {}, {}, {}
    for k, n in list(WINDOWS.items()) + list(MAX_WINDOWS.items()):
        dst = mx if k in MAX_WINDOWS else out
        end, ripe = _win_end(ctx, t_sel, until, n)
        if k in WINDOWS:
            ends[k] = end
        fr = real_F(ctx, c, t_sel, end) if ripe else None
        if k in WINDOWS:
            F[k] = fr
        mcap = mhit = None
        win = [x for x in (after or []) if x[0] <= end][:n] if ripe else []
        if sd and ripe and len(win) >= n:
            car = sum(v for _, v in win)
            thr = 2 * sd * math.sqrt(n)
            mcap, mhit = abs(car) >= thr, bool(sg) and sg * car >= thr
            if b and b[-1]:
                e2 = [v for d, v in eps if d <= win[-1][0]]
                if e2:
                    chg = (e2[-1] / b[-1] - 1) * 100
                    mcap = mcap or abs(chg) >= 3
                    mhit = mhit or (bool(sg) and sg * chg >= 3)
        if mcap is None and fr is None:
            dst[k] = None
            if k in WINDOWS:
                hit[k] = None
            continue
        dst[k] = 1 if (mcap or (fr and fr['cap'])) else 0
        if k in MAX_WINDOWS:
            continue
        mh = bool(mhit) if (mcap is not None and sg) else None
        fh = fr['hit'] if fr else None
        if mh is None and fh is None:
            hit[k] = None                     # 방향 판정 불가(카드 방향 없음·대상 없음)
        else:
            hit[k] = 1 if (mh or fh) else 0
            path[k] = ('둘 다' if mh and fh else '시장' if mh else '실물' if fh else None)
    out['max'] = mx      # 13주 — 기록만(판정 제외)
    out['hit'], out['path'], out['end'] = hit, path, ends
    out['F'] = {k: v for k, v in F.items() if v} or None
    out['dir_ok'] = any(v is not None for v in hit.values())   # 방향 판정 가능 — 채널 학습(lead_src·방 성적)은 이것만
    # 남은 몫 = CAR(t_sel→창 끝)/CAR(t_sel−20일→창 끝) — 카드 방향, 창마다(remain_w). 총변화가 사전 최소 폭(2σ√N)을 넘고 카드 방향일 때만 값.
    er = _excess(ctx, c)
    rw, ww = {}, {}
    for k, n in WINDOWS.items():
        rw[k], ww[k] = _remain(er, sg, t_sel, ends[k], n, until)
    out['remain_w'], out['remain_why_w'] = rw, ww
    rem, why = rw['Y4'], ww['Y4']   # 대표(옛 칸) = 4주
    out['remain'] = rem
    out['remain_why'] = why
    return out


def _remain(er, sg, t_sel, end, n, until):
    """한 창의 남은 몫 → (값 0~1 또는 None, 사유)."""
    if not sg:
        return None, '방향 없음'
    if not er:
        return None, '시장 자료 없음'
    ds = [d for d, _ in er]
    i0 = _tidx(ds, t_sel)
    if i0 is None or i0 < 20 or end > until or i0 + n > len(ds) or ds[i0 + n - 1] > until:
        return None, '창 미완'
    j = i0 + n
    a = sum(v for _, v in er[i0:j]) * sg
    tot = sum(v for _, v in er[i0 - 20:j]) * sg
    sd0 = statistics.pstdev([v for _, v in er[max(0, i0 - 80):i0 - 20]] or [0.0])
    floor = REMAIN_MIN_Z * sd0 * math.sqrt(20 + n) if sd0 else 1e-9
    if tot < 0 and abs(tot) >= floor:
        return None, '방향 역전'
    if abs(tot) < floor:
        return None, '분모 미달'
    return round(max(0.0, min(1.0, a / tot)), 3), None


def lead_days(ctx, t_sel, times):
    """리드 = min(t_crowd, t_cons, t_px) − t_sel (거래일). → (값, 상태)"""
    got = [t for t in times if t]
    if not got:
        return None, '우측 검열'
    days = _tdays(ctx)
    a, b = _tidx(days, t_sel), _tidx(days, min(got))
    if a is None or b is None:
        return None, '결측'
    if a == b:
        return 0, '순서 미확정'
    return b - a, None


def verdict(rec, win=None):
    """판정 넷 — 포착 y(방향 무관)와 적중 hit(대상·부호)를 나눠 씀(GPT 검토 결정 2). win 없으면 Y4, 안 익었으면 y5."""
    lb = rec.get('label') or {}
    if win is None:
        win = 'Y4' if lb.get('Y4') is not None else 'y5'
    y = lb.get(win)
    h = (lb.get('hit') or {}).get(win) if isinstance(lb.get('hit'), dict) else None
    real_only = ((lb.get('path') or {}).get(win) == '실물')
    ld, rem = rec.get('lead'), lb.get('remain')
    if isinstance(rec.get('lead_w'), dict) and win in rec['lead_w']:   # 그 창 끝까지 본 리드(창 뒤 보도·반응은 안 셈)
        ld = rec['lead_w'][win]
    if isinstance(lb.get('remain_w'), dict) and win in lb['remain_w']:
        rem = lb['remain_w'][win]
    if y is None:
        return '대기'
    if rec.get('selected'):
        cens = ((rec.get('lead_w_state') or {}).get(win) if isinstance(rec.get('lead_w_state'), dict) else None) or (rec.get('state') or {}).get('lead')
        lead_ok = (ld is not None and ld >= 5) or (real_only and ld is None and cens == '우측 검열')
        rem_ok = (rem is not None and rem >= 0.5) or real_only   # 실물 경로는 t_sel 뒤 움직임만 재므로 남은 몫 대신
        if h == 1 and lead_ok and rem_ok:
            return '선점 적중'
        if y == 1 and ld is not None and ld <= 0:
            return '늦음'
        if rec.get('quiet') and (h == 0 or (h is None and y == 0)):
            return '헛짚음'
        return '보통'
    if y == 1 and ld is not None and ld >= 5:
        return '잘못 고름'
    return '보통'


def learn_ok(rec):
    """채널 학습(lead_src·방 성적) 입력 — 방향 판정이 되는 익은 줄만(GPT 검토 결정 2)."""
    lb = rec.get('label') or {}
    return bool(lb.get('dir_ok')) and any(v is not None for v in (lb.get('hit') or {}).values())


def _pub_session(ctx, ts):
    """공개 시각 → 독자가 처음 쓸 수 있는 미국 정규장 세션(장 시작 09:30 ET 전이면 그날, 뒤면 다음 세션)의 자리."""
    t = _ts(ts)
    if t is None:
        return None
    try:
        from zoneinfo import ZoneInfo
        ny = t.astimezone(ZoneInfo('America/New_York'))
    except Exception:  # noqa: BLE001
        return None   # 뉴욕 시간대를 모르면 서머타임 경계가 틀릴 수 있어 결측
    d = ny.date() if (ny.hour, ny.minute) < (9, 30) else ny.date() + dt.timedelta(days=1)
    return _tidx(_tdays(ctx), d.isoformat())


def reader_lead(ctx, t_pub, times):
    """독자 리드 = min(t_crowd, t_cons, t_px) − 최초 공개 뒤 첫 세션(거래일). 내부 t_sel은 그대로 두고 따로 잰다(GPT 검토 결정 5)."""
    if not t_pub:
        return None, '비공개'
    got = [t for t in times if t]
    if not got:
        return None, '우측 검열'
    a, b = _pub_session(ctx, t_pub), _tidx(_tdays(ctx), min(got))
    if a is None or b is None:
        return None, '결측'
    if a == b:
        return 0, '순서 미확정'
    return b - a, None


def selected_days(since, until):
    """판마다 핫이슈에 든 카드 id → 처음 든 날(t_sel)."""
    out = {}
    try:
        names = sorted(f for f in os.listdir(EDITIONS) if re.match(r'\d{4}-\d{2}-\d{2}\.json$', f))
    except OSError:
        return out
    for f in names:
        d = f[:10]
        if not (since <= d <= until):
            continue
        ed = _load(os.path.join(EDITIONS, f), {}) or {}
        for h in (ed.get('front') or {}).get('hot') or []:
            for cid in h.get('cards') or []:
                out.setdefault(cid, d)
    return out


def public_times(since, until):
    """카드 id → 최초 공개 시각(독자가 본 판의 published_at, 개정판에 더한 항목은 그 항목의 added_at). 발행 안 된 판·예행·견본은 뺀다."""
    out = {}
    try:
        names = sorted(f for f in os.listdir(EDITIONS) if re.match(r'\d{4}-\d{2}-\d{2}\.json$', f))
    except OSError:
        return out
    for f in names:
        d = f[:10]
        if not (since <= d <= until):
            continue
        ed = _load(os.path.join(EDITIONS, f), {}) or {}
        if ed.get('state') != 'published' or ed.get('rehearsal') or ed.get('sample'):
            continue
        base = _ts(ed.get('published_at'))
        for h in (ed.get('front') or {}).get('hot') or []:
            at = _ts(h.get('added_at')) or base
            if at is None:
                continue   # 공개 시각을 모르면 독자 리드 결측(가정하지 않음)
            for cid in h.get('cards') or []:
                if cid not in out or at < out[cid][0]:
                    out[cid] = (at, at.isoformat(timespec='minutes'))
    return {k: v[1] for k, v in out.items()}


def _ts(x):
    """ISO 시각 → UTC 기준 비교되는 datetime(시간대 없으면 KST). 못 읽으면 None."""
    if not x:
        return None
    try:
        t = dt.datetime.fromisoformat(str(x).replace('Z', '+00:00'))
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=KST)


ARMS = ('old', 'blend', 'new', 'used', 'pub', 'spread', 'random')   # 비교 갈래 — old 옛 순서 · blend 50:50 점수순(구제 전) · new 구제 뒤 · used slate 최종 · pub 공개 지면 · spread 확산순 · random 무작위
SHADOW_ROOT = os.path.join(HUB, 'core', 'brief', 'draft')


def front_order(ed, sh):
    """공개 지면 순서(갈래 'pub', 지표 M1~M4의 'new' 줄) — 지면 front.hot을 rank 순으로, 꼭지마다 첫 카드, 지정 꼭지(asks)는 뺀다.
    판이 없거나 카드가 안 붙은 판이면 slate 'used'에서 asks만 뺀 것."""
    asks = set((sh or {}).get('asks') or [])
    out = []
    hot = [h for h in ((ed or {}).get('front') or {}).get('hot') or [] if isinstance(h, dict)]
    for h in sorted(hot, key=lambda h: h.get('rank') or 99):
        cs = [c for c in (h.get('cards') or []) if isinstance(c, str)]
        if cs and cs[0] not in asks and cs[0] not in out:
            out.append(cs[0])
    if not out:
        out = [c for c in ((sh or {}).get('used') or []) if c and c not in asks]
    return out


def day_shadow(date, root=None, hub_draft=SHADOW_ROOT):
    """그 판의 그림자 셋 — 장부 imp.json shadow가 먼저, 없으면 허브 초안 slate.json shadow."""
    sh = (_load(day_path(date, root), {}) or {}).get('shadow') if (root or ledger_root()) else None
    if not sh:
        sh = (_load(os.path.join(hub_draft, date, 'slate.json'), {}) or {}).get('shadow')
    return sh or None


def arm_lists(date, root=None, editions=EDITIONS, hub_draft=SHADOW_ROOT):
    """그 판의 갈래별 상위 3 {갈래: [카드 id…]} — 비교 채점과 지표가 같은 목록을 쓴다. 그림자가 없으면 {}."""
    sh = day_shadow(date, root, hub_draft)
    if not sh:
        return {}
    ed = _load(os.path.join(editions, f'{date}.json'), {}) or {}
    asks = set(sh.get('asks') or [])
    out = {}
    for a in ARMS:
        ids = front_order(ed, sh) if a == 'pub' else [c for c in (sh.get(a) or []) if c and c not in asks]
        if ids:
            out[a] = list(dict.fromkeys(ids))[:3]
    return out


def _arm_rec(ctx, c, ed, until, quiet, cache):
    """한 갈래가 그 카드를 ed 판에 골랐다고 보고 채점 — 모든 갈래에 같은 함수·같은 시장 자료(선정 여부만 갈래마다)."""
    key = (card_key(c), ed)
    if key not in cache:
        tc, sc = t_crowd(ctx, c, ed, until)
        tn, sn = t_cons(ctx, c, ed, until)
        tp, sp = t_px(ctx, c, ed, until)
        ld, ls = lead_days(ctx, ed, [tc, tn, tp])
        lab = label(ctx, c, ed, until)
        lw, lws = {}, {}
        for w, e in (lab.get('end') or {}).items():
            lw[w], lws[w] = lead_days(ctx, ed, [t for t in (tc, tn, tp) if t and t <= e])
        tb, sb = t_crowd_before(ctx, c, ed)
        cache[key] = {'ed': ed, 'label': lab, 'lead': ld, 'state': {'lead': ls, 'crowd_before': sb}, 'lead_w': lw, 'lead_w_state': lws,
                      't_crowd_before': tb, 'z_eve': z_eve(ctx, c, ed)}
    r = dict(cache[key], selected=True, quiet=quiet)
    out = {k: r[k] for k in ('ed', 'lead', 't_crowd_before', 'z_eve')}
    out['state'] = r['state']
    out['y'] = {w: r['label'].get(w) for w in WINDOWS}
    out['hit'] = dict(r['label'].get('hit') or {})
    out['verdicts'] = {w: verdict(r, w) for w in WINDOWS}
    out['verdict'] = verdict(r)
    return out


def preempt(ctx, cards_by_day, imp_by_day, since, until, arms_by_day=None):
    """cards_by_day {날짜: [카드]} · imp_by_day {날짜: {id: imp}} · arms_by_day {날짜: {갈래: 상위 3}} → 채점 줄 목록.
    대상 = 판에 실린 카드 + 코드 I 상위 20 + 비교 표본(그날 어느 갈래든 상위 3에 든 카드 — Astra 검토 ①, 12/13).
    줄마다 arms{갈래: {ed, lead, y, hit, verdict(s)}} — 그 갈래가 고른 판 날짜로, 실제 선정 여부와 상관없이 같은 잣대로 채점한다.
    비교 표본으로만 든 줄(shadow_only)은 기억 강화·채널 학습(learn)에 넣지 않는다."""
    sel = selected_days(since, until)
    pub = public_times(since, until)
    arms_by_day = arms_by_day or {}
    pool = {}
    for day in sorted(cards_by_day):
        for c in cards_by_day[day]:
            if isinstance(c, dict):
                for kk in (card_key(c), c.get('event_id')):
                    if kk:
                        pool.setdefault(kk, (day, c))
    first_arm = {}   # 카드 → {갈래: 처음 든 판}
    for day in sorted(arms_by_day):
        if not (since <= day <= until):
            continue
        for a, ids in (arms_by_day.get(day) or {}).items():
            for cid in ids or []:
                first_arm.setdefault(cid, {}).setdefault(a, day)
    order = []
    for day in sorted(cards_by_day):
        imp = imp_by_day.get(day) or {}
        top20 = {k for k, _ in sorted(((k, v.get('I')) for k, v in imp.items() if v.get('I') is not None), key=lambda kv: -kv[1])[:20]}
        for c in cards_by_day[day]:
            if isinstance(c, dict):
                order.append((day, c, top20))
    for cid, arms in sorted(first_arm.items(), key=lambda kv: min(kv[1].values())):   # 지난 날 카드(recent)로 갈래에 든 것도
        if cid in pool:
            day0, c = pool[cid]
            order.append((day0, c, set()))
    recs, seen, cache = [], set(), {}
    for day, c, top20 in order:
        k = card_key(c)
        if not k or k in seen:
            continue
        eid = c.get('event_id') or k
        in_sel = sel.get(eid) or sel.get(k)
        fa = first_arm.get(eid) or first_arm.get(k) or {}
        in_top = k in top20 or eid in top20
        if not in_sel and not in_top and not fa:
            continue
        seen.add(k)
        imp = imp_by_day.get(day) or {}
        t_code = day if in_top else None
        t_sel = in_sel or t_code or (min(fa.values()) if fa else day)
        x = imp.get(k) or imp.get(eid) or {}
        if not x and fa:   # 비교 표본 카드의 I는 그 갈래 판 날짜 imp에서
            d0 = min(fa.values())
            x = (imp_by_day.get(d0) or {}).get(k) or (imp_by_day.get(d0) or {}).get(eid) or {}
        tc, sc = t_crowd(ctx, c, t_sel, until)
        tn, sn = t_cons(ctx, c, t_sel, until)
        tp, sp = t_px(ctx, c, t_sel, until)
        tb, sb = t_crowd_before(ctx, c, t_sel)
        ld, ls = lead_days(ctx, t_sel, [tc, tn, tp])
        t_pub = (pub.get(eid) or pub.get(k)) if in_sel else None
        rl, rs = reader_lead(ctx, t_pub, [tc, tn, tp])
        quiet = bool(x.get('L') is not None and x.get('P') is not None and x['L'] >= 0.6 and x['P'] >= 0.6)
        rec = {'card': k, 'day': day, 't_sel': in_sel, 't_code': t_code, 't_crowd': tc, 't_cons': tn, 't_px': tp,
               't_crowd_before': tb,   # 선정 전 3일 안 같은 사건 보도 급증(M1 '이미 알려짐' — Astra 검토 ②)
               't_pub': t_pub, 'reader_lead': rl,   # 독자 리드(최초 공개 시각 기준) — t_sel 리드와 따로(결정 5)
               'z_eve': z_eve(ctx, c, t_sel),   # 선정 직전 세션 반응(M1 '이미 알려짐')
               'state': {'crowd': sc, 'cons': sn, 'px': sp, 'lead': ls, 'reader': rs, 'crowd_before': sb}, 'lead': ld, 'selected': bool(in_sel),
               'shadow_only': not in_sel and not in_top,   # 비교 표본으로만 든 줄 — 학습·기억 강화에서 뺌
               'I': x.get('I'), 'quiet': quiet, 'K': x.get('K'), 'label': label(ctx, c, t_sel, until),
               'ver': x.get('ver') or '미상', 'ed': t_sel or day, 'score_ver': SCORE_VER}   # 판정은 선정 당시 규칙판·판 날짜에 귀속(결정 4)
        lw, lws = {}, {}
        for w, e in (rec['label'].get('end') or {}).items():
            lw[w], lws[w] = lead_days(ctx, t_sel, [t for t in (tc, tn, tp) if t and t <= e])
        rec['lead_w'], rec['lead_w_state'] = lw, lws
        rec['verdict'] = verdict(rec)
        rec['verdicts'] = {w: verdict(rec, w) for w in WINDOWS}   # 회차별 창(1회 y5 · 2회 Y4 · 3회 Y8)
        rec['learn'] = learn_ok(rec) and not rec['shadow_only']
        if fa:
            rec['arms'] = {a: _arm_rec(ctx, c, d, until, quiet, cache) for a, d in sorted(fa.items())}
        recs.append(rec)
    return recs


def score_summary(recs, until):
    """공개 허브 요약 — 숫자만(카드·종목 이름 없음)."""
    v = {}
    for r in recs:
        v[r['verdict']] = v.get(r['verdict'], 0) + 1
    sel = [r for r in recs if r['selected'] and r['verdict'] != '대기']
    lead = sorted(r['lead'] for r in recs if r['lead'] is not None and (r['label'].get('Y4') or r['label'].get('y5')))
    return {'asof': until, 'n': len(recs), 'selected': sum(1 for r in recs if r['selected']), 'verdict': v,
            'hit_rate_selected': round(sum(1 for r in sel if r['verdict'] == '선점 적중') / len(sel), 3) if sel else None,
            'median_lead_y1': lead[len(lead) // 2] if lead else None, 'ver': VER, 'score_ver': SCORE_VER,
            'median_reader_lead_sel': (lambda v: v[len(v) // 2] if v else None)(sorted(r['reader_lead'] for r in recs if r.get('reader_lead') is not None)),
            'remain_why': {w: sum(1 for r in recs if r['label'].get('remain_why') == w) for w in ('방향 역전', '분모 미달')},
            'learn_n': sum(1 for r in recs if r.get('learn')),
            'shadow_only': sum(1 for r in recs if r.get('shadow_only')), 'arms_n': sum(1 for r in recs if r.get('arms')),
            '_설명': '뇌 로직 선점 채점 요약(importance.py preempt) — 화면 미사용. 줄별 기록은 비공개 L/digest/preempt.jsonl. 판정은 포착(방향 무관)·적중(대상·부호) 분리, 독자 리드는 최초 공개 시각 기준, 비교 갈래(옛 순서·점수순·구제 뒤·공개 지면·확산순·무작위)는 같은 잣대로 따로 채점(arms), 비교 표본으로만 든 줄(shadow_only)은 학습에서 뺌.'}


def cmd_preempt(since, until, root=None):
    root = root or ledger_root()
    if not root:
        print('LEDGER_DIR가 없음 — 서버에서 돌린다', file=sys.stderr)
        return 2
    # 12/21 고침(brain-preempt 네 번 연속 시간 초과 — 출력 한 줄 없이 끊겨 어디서 멈췄는지 몰랐다):
    # ① 5분마다 멈춘 자리(스택)를 로그에 ② 날마다 걸린 초를 한 줄 ③ 소급 계산은 PREEMPT_BACKFILL_SEC(기본 600초)까지만 —
    # 넘으면 남은 날은 이번에 건너뛰고(그날은 채점에서 빠짐) 끝까지 가서 커밋, 다음 회차가 이어서 채움(실패하면 장부가 되돌아가 영영 못 끝내던 고리 끊기)
    import faulthandler
    import time
    if os.environ.get('RUNNER_ROOT'):
        faulthandler.dump_traceback_later(300, repeat=True, file=sys.stderr)
    t0 = time.time()
    budget = float(os.environ.get('PREEMPT_BACKFILL_SEC') or 600)
    skipped = []
    print(f'preempt 시작 {since}~{until} 서버맥락={server_ready()}', file=sys.stderr, flush=True)
    cards_by_day, imp_by_day = {}, {}
    d = _ld(since)
    while d.isoformat() <= until:
        day = d.isoformat()
        t1 = time.time()
        cs, kk = [], {}
        for k in ('am', 'pm'):
            x = _load(os.path.join(root, 'digest', 'day', day, f'{k}.json'))
            kk[k] = (x.get('cards') if isinstance(x, dict) else x) or []
            cs += kk[k]
        if cs:
            cards_by_day[day] = cs
            doc = _load(day_path(day, root), {}) or {}
            imp = doc.get('cards') or {}
            if (not imp or (doc.get('backfill') and doc.get('cut') != cut_mark(day))) and time.time() - t0 > budget:
                skipped.append(day)           # 시간 한도 — 다음 회차에
                d += dt.timedelta(days=1)
                continue
            if not imp or (doc.get('backfill') and doc.get('cut') != cut_mark(day)):   # 소급(옛 백필은 자르지 않은 맥락이었으니 다시)
                imp = compute_sel(day, kk['am'], kk['pm'])   # 선정 시각에서 자름(12/9 리허설 3 — 소급 계산이 선정 뒤 마감을 쓰던 버그)
                merge_day(day, root, imp, backfill=True, cut=cut_mark(day))
                print(f'  소급 {day}: 카드 {len(cs)}장 {time.time() - t1:.0f}초', file=sys.stderr, flush=True)
            else:   # 일부만 있으면 빠진 카드만 같은 잣대로 메움 — 나머지가 영영 I 없이 남던 것(12/10 검수 7)
                has = lambda c: (imp.get(card_key(c)) or imp.get(c.get('event_id')) or {}).get('I') is not None
                ma = [c for c in kk['am'] if isinstance(c, dict) and card_key(c) and not has(c)]
                mp = [c for c in kk['pm'] if isinstance(c, dict) and card_key(c) and not has(c)]
                if ma or mp:
                    add = {k: v for k, v in compute_sel(day, ma, mp).items() if v.get('I') is not None}
                    if add:
                        imp = dict(imp, **add)
                        merge_day(day, root, add)
            imp_by_day[day] = imp
        d += dt.timedelta(days=1)
    print(f'preempt 카드 읽기 끝 {time.time() - t0:.0f}초' + (f' · 소급 미룸 {len(skipped)}일 {skipped}' if skipped else ''), file=sys.stderr, flush=True)
    arms_by_day = {}
    d = _ld(since)
    while d.isoformat() <= until:   # 비교 표본(Astra 검토 ①) — 판마다 갈래별 상위 3
        a = arm_lists(d.isoformat(), root)
        if a:
            arms_by_day[d.isoformat()] = a
        d += dt.timedelta(days=1)
    print(f'preempt 갈래 읽기 끝 {time.time() - t0:.0f}초', file=sys.stderr, flush=True)
    recs = preempt(server_ctx(until), cards_by_day, imp_by_day, since, until, arms_by_day)
    print(f'preempt 채점 끝 {time.time() - t0:.0f}초 · 줄 {len(recs)}', file=sys.stderr, flush=True)
    faulthandler.cancel_dump_traceback_later()
    with open(os.path.join(root, 'digest', PREEMPT_LOG), 'w', encoding='utf-8') as f:
        for r in recs:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    sm = score_summary(recs, until)
    save_json(SCORE_PUBLIC, sm)
    print(json.dumps({k: sm[k] for k in ('asof', 'n', 'selected', 'verdict')}, ensure_ascii=False))
    return 0


# ── 다시 꺼내기(final.md 3-3, 일감 6) — recall. 토큰 0. 출구는 입력뿐(judge_input 끝·slate 항목 recall[]·lines.py week --recall), 화면 칸 없음 ──
RECALL_DAYS = 365          # cue 겹침을 보는 기간
RECALL_MAX = 3             # 활성도 순 최대 3장 + 반대 방향 1장 강제
REAPPEAR_GAP = 3           # 재등장은 다른 뿌리 & 직전 관측에서 3일 이상
LEAD_MAX_D = 92            # 앞보기 상한 3개월(final.md 10절)
DUE_MARKS = (7, 30, 90)    # 약속 만기 점검일
DUE_WIN = 3                # lead.lag 도래 뒤 며칠까지 꺼내나(검수 14 — [lag, lag+3])
IND_DAYS = 180             # 지표 '-' 카드는 180일
PATTERNS = [{'id': 'PAT-ddr5-spot-4w', 'series': 'dram:ddr5_16gb_2gx8_4800_5600', 'cue': 'dram:ddr5_16gb_spot', 'weeks': 4, 'pct': -10.0,
             'name': '서버 DDR5 현물 4주 −10%'}]   # 닮은 무늬(첫 무늬 — final.md 3-3). 늘리면 전략실 결정
RECALL_KINDS = ('crowd', 'cons', 'line', 'indicator', 'x', 'due', 'fix', 'pattern', 'reappear')
REAPPEAR_MAX_TRIG = 40     # 재등장 단서는 오늘 카드의 종목·실 묶음마다 하나 — 하루 상한(같은 묶음은 한 번)
RECALL_LOG = 'recall.json'


_MEMO = {'cues': {}, 'grams': {}, 'A': {}, 'known': {}}   # recall 한 번 도는 동안만 — 값과 함께 카드 객체를 쥐어 id 재사용을 막음


def _memo(kind, c, fn):
    k = id(c)
    hit = _MEMO[kind].get(k)
    if hit is not None and hit[0] is c:
        return hit[1]
    v = fn(c)
    _MEMO[kind][k] = (c, v)
    return v


def _m_cues(c):
    return _memo('cues', c, cues_of)


def _m_grams(c):
    return _memo('grams', c, lambda x: _grams(x.get('claim')))


def _m_known(c):
    return _memo('known', c, lambda x: eff_known(x) or '')


def cues_of(c):
    """카드의 단서 — 종목·실(thr)·지표(hits.to)·계열·고리 id·lead 앞뒤. 축(axis)은 너무 넓어 넣지 않는다."""
    out = set(_strs(c.get('syms'))) | set(_strs(c.get('thr'))) | set(_strs(c.get('cue'))) | set(_strs(c.get('series')))
    for h in c.get('hits') or []:
        if isinstance(h, dict):
            out.update(str(h.get(k)) for k in ('to', 'series', 'ind', 'line') if h.get(k))
    ld = c.get('lead')
    if isinstance(ld, dict):
        out.update(str(ld.get(k)) for k in ('from', 'to') if ld.get(k))
    out.discard('')
    return out


def _root_set(c):
    r = c.get('root')
    if isinstance(r, list) and r:
        return {str(x) for x in r}
    rs = {str(x.get('src_key') or x.get('url') or x.get('name')) for x in c.get('src') or [] if isinstance(x, dict)}
    if c.get('src_key'):
        rs.add(str(c['src_key']))
    rs.discard('None')
    return rs or {str(card_key(c))}


def eff_known(c):
    """카드가 알려진 날(KST 날짜 문자열) — known_at > made_at."""
    x = _dtm(c.get('known_at') or c.get('made_at'))
    if x:
        return x.astimezone(KST).date().isoformat()
    d = _ld(c.get('known_at') or c.get('made_at'))
    return d.isoformat() if d else None


def _same_point(a, b):
    """b가 a의 재등장인가 — 같은 lead 쌍, 또는 단서 하나 이상 겹치고 claim 3-그램 자카드 ≥ 0.2."""
    la, lb = a.get('lead'), b.get('lead')
    if isinstance(la, dict) and isinstance(lb, dict) and la.get('from') and (la.get('from'), la.get('to')) == (lb.get('from'), lb.get('to')):
        return True
    if not (_m_cues(a) & _m_cues(b)):
        return False
    ga, gb = _m_grams(a), _m_grams(b)
    return bool(ga and gb) and len(ga & gb) / len(ga | gb) >= 0.2


def observations(c, later, asof):
    """t_j 날짜들 — 첫 등장 + (다른 뿌리 & 직전 관측 3일 이상 & asof 이전) 재등장만. 조회·같은 뿌리 반복은 0."""
    d0 = eff_known(c)
    if not d0 or d0 > asof:
        return []
    obs, roots = [d0], set(_root_set(c))
    kn = _m_known
    for b in sorted((x for x in later if x is not c and d0 < kn(x) <= asof), key=kn):
        db = kn(b)
        if not db or db <= obs[-1] or db > asof or b.get('taint'):
            continue
        if (_ld(db) - _ld(obs[-1])).days < REAPPEAR_GAP:
            continue
        rb = _root_set(b)
        if rb & roots or not _same_point(c, b):
            continue
        obs.append(db)
        roots |= rb
    return obs


def _near(keys, idx):
    """단서(keys)가 하나라도 겹치는 카드만(재등장 후보) — 색인 {단서: [카드]}로 빠르게."""
    if idx is None:
        return None
    out, seen = [], set()
    for k in keys:
        for b in idx.get(k, ()):
            if id(b) not in seen:
                seen.add(id(b))
                out.append(b)
    return out


def cue_index(cards):
    idx = {}
    for c in cards:
        for k in _m_cues(c):
            idx.setdefault(k, []).append(c)
    return idx


def activation(c, later, asof, idx=None):
    """A = ln Σ t_j^(−0.5) + ln(I/50). t_j = 관측부터 asof까지 날 수(같은 날은 0.5일). I 없으면 50.
    idx(cue_index)를 주면 단서 겹치는 카드만 재등장 후보로 본다(1년 치 카드에서도 빠르게)."""
    if idx is not None:
        hit = _MEMO['A'].get((id(c), asof))
        if hit is not None and hit[0] is c:
            return hit[1]
    near = _near(_m_cues(c), idx)
    obs = observations(c, near if near is not None else later, asof)
    if not obs:
        return None
    a = _ld(asof)
    s = sum(max(0.5, (a - _ld(d)).days) ** -0.5 for d in obs)
    imp = c.get('imp') if isinstance(c.get('imp'), dict) else {}
    I = imp.get('I') if isinstance(imp.get('I'), (int, float)) else 50.0
    A = round(math.log(s) + math.log(max(1.0, I) / 50.0), 4)
    if idx is not None:
        _MEMO['A'][(id(c), asof)] = (c, A)
    return A


def _brief(c, A, why, opp=False):
    imp = c.get('imp') if isinstance(c.get('imp'), dict) else {}
    return {'card': card_key(c), 'date': eff_known(c), 'claim': str(c.get('claim') or c.get('title') or '')[:120], 'stance': c.get('stance'),
            'A': A, 'I': imp.get('I'), 'why': why, 'opposite': opp, 'cues': sorted(cues_of(c))[:12]}


def recall_for(trig, history, asof, cache=None):
    """단서 하나 → 꺼낼 옛 카드. trig = {kind, cues[], dir(+1/−1/0), …kind별 칸}. history = 지난 카드(asof 앞만 씀).
    활성도 A 순 최대 3장 + 반대 방향 1장 강제(없으면 opposite_none). 뒤 정보 금지: asof 뒤에 알려진 카드는 보지 않는다."""
    kind = trig.get('kind')
    cues = set(_strs(trig.get('cues')))
    lo = (_ld(asof) - dt.timedelta(days=RECALL_DAYS)).isoformat()
    cache = cache if cache is not None else {}
    if cache.get('key') != (id(history), asof):
        base = [c for c in history if isinstance(c, dict) and not c.get('taint') and not c.get('void')
                and eff_known(c) and lo <= eff_known(c) <= asof]
        for v in _MEMO.values():
            v.clear()
        cache.update(key=(id(history), asof), base=base, idx=cue_index(base))
    ex = set(_strs(trig.get('exclude')))
    # 12/12 B 진단: 오늘 카드는 am.json에선 event_id만, 장부 카드는 id(card_id) — 둘 다로 빼야 자기 카드를 '옛 기억'으로 꺼내지 않음
    pool = [c for c in cache['base'] if card_key(c) not in ex and c.get('event_id') not in ex] if ex else cache['base']
    idx = cache['idx']
    ok = {id(c) for c in pool}
    by_cue = [c for c in _near(sorted(cues), idx) if id(c) in ok] if cues else []
    sel = by_cue
    force_first = None
    if kind == 'crowd':                       # 그 주제에서 처음 잡은 카드
        sel = sorted(by_cue, key=lambda c: (eff_known(c), str(card_key(c))))
        force_first = sel[0] if sel else None
    elif kind == 'cons':                      # 같은 종목의 앞선 L 높은 카드
        syms = set(_strs(trig.get('syms'))) or cues
        sel = [c for c in pool if set(_strs(c.get('syms'))) & syms]
        hi = [c for c in sel if ((c.get('imp') or {}).get('L') or 0) >= 0.6]
        sel = hi or sel
    elif kind == 'line':                      # 고리 앞쪽 계열 카드(+ 고리 id 단서)
        front = set(_strs(trig.get('from'))) | {x for x in cues if str(x).startswith('L-')}
        sel = [c for c in pool if cues_of(c) & front] or by_cue
    elif kind == 'indicator':                 # 그 지표·축에 '-'로 닿은 180일 카드
        lo2 = (_ld(asof) - dt.timedelta(days=IND_DAYS)).isoformat()
        sel = [c for c in pool if eff_known(c) >= lo2 and any(isinstance(h, dict) and h.get('dir') == '-' and str(h.get('to')) in cues
                                                                for h in c.get('hits') or [])]
    elif kind == 'x':                         # 가격이 예상과 역행 — 잠든 반례·맞수 설명(카드 방향과 반대 쪽)
        d0 = trig.get('dir') or 0
        sel = [c for c in by_cue if d0 and _sign(c) == -d0]
    elif kind == 'due':                       # 약속 만기 — lead.lag 도래 또는 7·30·90일
        sel = []
        for c in pool:
            ld = c.get('lead') if isinstance(c.get('lead'), dict) else None
            if not ld or not ld.get('from'):
                continue
            age = (_ld(asof) - _ld(eff_known(c))).days
            lag = ld.get('lag_d')
            # 12/11 검수 14: lag 당일 하루만 보면 그날 판이 없거나(주말·휴장) 늦으면 영영 놓침 → [lag, lag+3] 창,
            # 앞선 날 이미 꺼낸 카드(trig 'done' {card: 꺼낸 날})는 다시 꺼내지 않는다(같은 날 두 번째 실행은 그대로).
            done = trig.get('done') or {}
            # 12/12 API 실행기(두 번째 시각 제미나이 1 받음): 그 lag 창 안에서 꺼낸 것만 막는다 — 7·30·90일 점검 때 먼저 꺼낸 기록이 제 lag 창을 막지 않게
            dk = done.get(card_key(c))
            lag_start = (_ld(eff_known(c)) + dt.timedelta(days=lag)).isoformat() if isinstance(lag, int) else None
            fresh = not (dk and lag_start and lag_start <= dk < asof)
            if (isinstance(lag, int) and lag <= LEAD_MAX_D and lag <= age <= lag + DUE_WIN and fresh) or age in DUE_MARKS:
                sel.append(c)
    elif kind == 'fix':                       # 원천 정정 — 그 자료를 쓴 판정·예측
        rs = set(_strs(trig.get('roots')))
        sel = [c for c in pool if _root_set(c) & rs]
    elif kind == 'reappear':                  # 재등장(12/12 B — 재료가 쌓이기 전에도 기억이 돌게): 오늘 카드의 종목·실이 지난 카드에 있으면.
        rs = set(_strs(trig.get('roots')))     # 같은 뿌리(같은 원문의 되풀이)는 기억이 아님 — 다른 뿌리만
        sel = [c for c in by_cue if not (rs and _root_set(c) & rs)]
    elif kind == 'pattern':                   # 닮은 무늬 — 그 직전 국면(지난 발생일 앞 28일)의 기록
        sel = []
        for pd in _strs(trig.get('prev')):
            a0 = (_ld(pd) - dt.timedelta(days=28)).isoformat()
            sel += [c for c in by_cue if a0 <= eff_known(c) <= pd and c not in sel]
    scored = []
    for c in sel:
        A = activation(c, pool, asof, idx)
        if A is not None:
            scored.append((A, c))
    scored.sort(key=lambda x: (-x[0], str(card_key(x[1]))))
    pick = scored[:RECALL_MAX]
    if force_first is not None:                # 처음 잡은 카드는 맨 앞(나머지는 활성도 순)
        A0 = activation(force_first, pool, asof, idx)
        pick = [(A0, force_first)] + [x for x in scored if x[1] is not force_first][:RECALL_MAX - 1]
    out = [_brief(c, A, kind) for A, c in pick]
    # 반대 방향 1장 강제 — 단서 방향(없으면 고른 카드 다수 방향)의 반대
    d0 = trig.get('dir') or (1 if sum(_sign(c) for _, c in pick) > 0 else -1 if sum(_sign(c) for _, c in pick) < 0 else 0)
    opp_none = False
    if pick and d0 and not any(_sign(c) == -d0 for _, c in pick):
        have = {id(c) for _, c in pick}
        cand = [c for c in (by_cue or sel) if id(c) not in have and _sign(c) == -d0]   # 단서에 닿는 카드 안에서만
        best = sorted(((activation(c, pool, asof, idx), c) for c in cand), key=lambda x: (-(x[0] if x[0] is not None else -99), str(card_key(x[1]))))
        if best and best[0][0] is not None:
            out.append(_brief(best[0][1], best[0][0], kind, opp=True))
        else:
            opp_none = True
    res = {'kind': kind, 'cues': sorted(cues), 'why': trig.get('why'), 'cards': out, 'opposite_none': opp_none}
    res.update({k: trig[k] for k in ('line', 'frame') if trig.get(k)})
    return res


def _chg_pct(rows, d, weeks):
    rows = [(x, v) for x, v in rows if x <= d]
    if not rows:
        return None
    lo = (_ld(d) - dt.timedelta(weeks=weeks)).isoformat()
    old = [v for x, v in rows if x <= lo]
    if not old or not old[-1]:
        return None
    return (rows[-1][1] / old[-1] - 1) * 100


def pattern_hits(rows, pat, asof):
    """무늬 발생일 목록(켜짐이 시작된 날만 — 전날 꺼짐·오늘 켜짐). asof까지."""
    ds = [x for x, _ in rows if x <= asof]
    on, prev = [], False
    for d in ds:
        ch = _chg_pct(rows, d, pat['weeks'])
        now = ch is not None and ch <= pat['pct']
        if now and not prev:
            on.append(d)
        prev = now
    return on


def triggers_for_day(ctx, date, today_cards, lines_doc=None, changes=None, status=None, prev_status=None):
    """그날 단서 8종을 코드로 찾는다(값은 그날까지만). 반환 [trig]. 자료가 없는 단서는 조용히 건너뜀."""
    trig = []
    syms = sorted({s for c in today_cards for s in _strs(c.get('syms')) if not s.startswith('^')})
    for s in syms:                                                   # ① 보도 급증 시작 · ② 컨센서스 수정 시작
        tc, _ = t_crowd(ctx, {'syms': [s]}, date, date)
        if tc == date:
            trig.append({'kind': 'crowd', 'cues': [s], 'syms': [s], 'why': f'{s} 보도 급증 시작'})
        eps = ctx.series(f'yf_est:{s}:eps1y')
        if eps:
            c1, c0 = _chg_pct(eps, date, 4), _chg_pct(eps, (_ld(date) - dt.timedelta(days=1)).isoformat(), 4)
            if c1 is not None and abs(c1) >= 2 and not (c0 is not None and abs(c0) >= 2):
                trig.append({'kind': 'cons', 'cues': [s], 'syms': [s], 'dir': 1 if c1 > 0 else -1, 'why': f'{s} 이익 추정치 수정 시작'})
    lns = {ln.get('id'): ln for ln in (lines_doc or {}).get('lines') or []}
    for ch in changes or []:                                         # ③ 고리 켜짐·꺼짐
        ln = lns.get(ch.get('line'))
        if not ln:
            continue
        trig.append({'kind': 'line', 'cues': [ln['id'], ln.get('from'), ln.get('to')], 'from': [ln.get('from')], 'line': ln['id'],
                     'frame': ln.get('frame'), 'dir': 1 if ch.get('after') == '켜짐' else -1, 'why': f"{ln['id']} {ch.get('after')}"})
    for ax, a in ((status or {}).get('axes') or {}).items():          # ④ 논리 카드 지표 상태 변화
        for ind in a.get('indicators') or []:
            k = f"{ax}.{ind.get('id')}"
            old = (prev_status or {}).get(k)
            if old is not None and old != ind.get('status'):
                trig.append({'kind': 'indicator', 'cues': [k, ind.get('id')], 'dir': -1, 'why': f'{k} {old}→{ind.get("status")}'})
    for c in today_cards:                                             # ⑤ 가격 역행(X=1) · ⑧-원천 정정
        x = (c.get('imp') or {}).get('X') if isinstance(c.get('imp'), dict) else None
        if x is None:   # 판 I의 X는 선정 시각에 잘려 늘 결측 — 다시 꺼내기에만 자르지 않은 사후값(12/11 검수 9b, I엔 안 씀)
            try:
                x = X_term(ctx, c, eff_date(c.get('known_at') or c.get('made_at'), date))
            except Exception:  # noqa: BLE001
                x = None
        if x == 1:
            trig.append({'kind': 'x', 'cues': sorted(cues_of(c)), 'dir': _sign(c), 'exclude': [card_key(c)], 'why': '가격이 카드 방향과 반대로'})
        if c.get('correction') or re.search(r'정정|수정\s?발표|하향\s?수정된\s?원자료|revis(?:ed|ion)|restat', str(c.get('claim') or '') + str(c.get('title') or ''), re.I) and c.get('type') == 'event' and c.get('nums'):
            trig.append({'kind': 'fix', 'cues': sorted(cues_of(c)), 'roots': sorted(_root_set(c)), 'exclude': [card_key(c)], 'why': '원천 정정'})
    seen_q = set()                                                    # ⑨ 재등장(12/12 B): 오늘 카드의 종목·실이 지난 365일 카드에 다시 나옴
    for c in today_cards:
        if not isinstance(c, dict) or len(seen_q) >= REAPPEAR_MAX_TRIG:
            continue
        q = sorted({s for s in _strs(c.get('syms')) if not s.startswith('^')} | {t for t in _strs(c.get('thr')) if not t.startswith('win-')})
        key = (tuple(q), tuple(sorted(_root_set(c))), _sign(c))   # 두 번째 시각: 같은 종목·실이라도 뿌리·방향이 다르면 따로(순서에 따라 기억이 빠지지 않게)
        if not q or key in seen_q:
            continue
        seen_q.add(key)
        trig.append({'kind': 'reappear', 'cues': q, 'dir': _sign(c), 'roots': sorted(_root_set(c)),
                     'exclude': [k for k in (card_key(c), c.get('event_id')) if k], 'why': '오늘 재료의 종목·실이 지난 카드에 다시 나옴'})
    trig.append({'kind': 'due', 'cues': [], 'why': '약속 만기(lead.lag·7·30·90일)'})   # ⑥ 매일
    for p in PATTERNS:                                                # ⑦ 닮은 무늬
        rows = ctx.series(p['series'])
        hits = pattern_hits(rows, p, date) if rows else []
        if hits and hits[-1] == date:
            trig.append({'kind': 'pattern', 'cues': [p['series'], p['cue']], 'prev': hits[:-1], 'dir': -1, 'why': p['name']})
    return trig


def recall_run(ctx, date, today_cards, history, due_done=None, **kw):
    mine = [k for c in today_cards if isinstance(c, dict) for k in (card_key(c), c.get('event_id'))]   # 오늘 재료 자신은 '옛 기억'이 아님
    out = []
    cache = {}
    for t in triggers_for_day(ctx, date, today_cards, **kw):
        if t['kind'] == 'due' and due_done:
            t['done'] = due_done
        t['exclude'] = sorted(set(_strs(t.get('exclude'))) | set(k for k in mine if k))
        r = recall_for(t, history, date, cache)
        if r['cards'] or t['kind'] != 'due':
            out.append(r)
    return out


def recall_lines(recs, limit=12):
    """judge_input 끝에 붙일 줄(카드 id·날·한 줄). 화면 칸 아님 — 재료."""
    lines = []
    for r in recs:
        if not r['cards']:
            continue
        lines.append(f"- 단서 {r['kind']}: {r.get('why') or ''}")
        for x in r['cards']:
            lines.append(f"  · {x['card']} ({x['date']}{'·반대' if x['opposite'] else ''}) {x['claim'][:90]}")
        if len(lines) >= limit * 4:
            break
    return lines


def for_item(item, recs, n=RECALL_MAX):
    """slate 항목 하나에 닿는 꺼낸 카드(단서 겹침) — 활성도 순 최대 3 + 반대 1. 자기 카드는 뺌."""
    cs = set(_strs(item.get('syms'))) | set(_strs(item.get('thr'))) | set(_strs(item.get('cues')))
    if isinstance(item.get('lead'), str) and item.get('lead'):
        cs.add(item['lead'])
    seen, main, opp = {item.get('card')}, [], []
    for r in recs:
        for x in r['cards']:
            if x['card'] in seen or not (cs & (set(x.get('cues') or []) | set(r.get('cues') or []))):
                continue
            seen.add(x['card'])
            (opp if x['opposite'] else main).append(x)
    main.sort(key=lambda x: -(x['A'] if x['A'] is not None else -99))
    return main[:n] + opp[:1]


def recall_path(date, root=None):
    return os.path.join(root or ledger_root() or '', 'digest', 'day', date, RECALL_LOG)


def recall_day(date, root=None, ctx=None, save=True):
    """서버: 그날(어제 pm + 오늘 am 카드)의 단서로 꺼내기 → L/digest/day/<날짜>/recall.json(비공개). 반환 recs."""
    root = root or ledger_root()
    if not root:
        raise RuntimeError('LEDGER_DIR가 없음 — 서버에서 돌린다')
    ctx = ctx or server_ctx(date)
    prev = (_ld(date) - dt.timedelta(days=1)).isoformat()
    today = []
    for d, k in ((prev, 'pm'), (date, 'am')):
        x = _load(os.path.join(root, 'digest', 'day', d, f'{k}.json'))
        today += (x.get('cards') if isinstance(x, dict) else x) or []
    hist = ctx.history(RECALL_DAYS)
    enrich_today(today, root, prev, date)
    imp = {}
    for d in sorted({eff_known(c) for c in hist + today if isinstance(c, dict) and eff_known(c)} | {date, prev}):
        imp.update(load_day(d, root))   # 그날 imp.json(없으면 I=50으로 봄 — 다시 계산하지 않음)
    attach(today, imp)
    attach(hist, imp)
    chp = os.path.join(THESIS, 'changes', f'{date}.json')
    changes = (_load(chp, {}) or {}).get('changes') or []
    st_path = os.path.join(root, 'digest', 'recall_state.json')
    st0 = _load(st_path, {}) or {}
    prev_st = st0.get('ind') or None
    if st0.get('date') == date:   # 같은 날 두 번째 실행(05:48, 검수 14) — 지표 비교 기준은 그 전날 것을 그대로
        prev_st = st0.get('ind_prev', prev_st)
    due_done = {k: v for k, v in (st0.get('due_done') or {}).items() if v >= (_ld(date) - dt.timedelta(days=DUE_WIN + 7)).isoformat()}
    status = _load(os.path.join(THESIS, 'status.json'), {}) or {}
    recs = recall_run(ctx, date, today, hist, due_done=due_done, lines_doc=ctx.lines, changes=changes, status=status, prev_status=prev_st)
    if save:
        save_json(recall_path(date, root), {'date': date, 'ver': VER, 'recs': recs,
                                            '_설명': '비공개 — 다시 꺼낸 옛 카드(importance.py recall). 지면 칸 아님, judge·기자·석코노미 재료.'})
        cur = {f"{ax}.{ind.get('id')}": ind.get('status') for ax, a in (status.get('axes') or {}).items() for ind in a.get('indicators') or []}
        for r in recs:   # 꺼낸 기록(약속 만기) — 다음 날부터 같은 카드는 창 안이라도 다시 안 꺼냄
            if r.get('kind') == 'due':
                for x in r.get('cards') or []:
                    if x.get('card'):
                        due_done[x['card']] = date   # 마지막으로 꺼낸 날(제미나이 1 — 옛 점검일이 lag 창 기록을 가리지 않게)
        save_json(st_path, {'date': date, 'ind': cur, 'ind_prev': prev_st, 'due_done': due_done})
    return recs


ENRICH = {'ok': None, 'matched': 0}


def enrich_today(today, root, d0, d1):
    """am.json·pm.json 카드엔 known_at·root·cue·id가 없다(의미 쓰기 세션이 쓴 그대로 — digest.py sync가 서버 자료 창고
    cards/<날>.jsonl(core/data/ledger.root(), 원장 저장소 아님)에 넣을 때 채움). 12/12 B 진단 3: 같은 event_id의 창고 카드에서 빈 칸만 채운다."""
    by = {}
    ENRICH.update(ok=True, matched=0)
    try:
        if DATA not in sys.path:
            sys.path.insert(0, DATA)
        import digest
        hi = (_ld(d1) + dt.timedelta(days=1)).isoformat()
        for x in digest.get_cards(since=d0, until=hi):
            if isinstance(x, dict) and x.get('event_id'):
                by[x['event_id']] = x
    except Exception:  # noqa: BLE001
        ENRICH['ok'] = False   # 진단에 '조회 실패'로만(예외 원문은 안 냄)
    n = 0
    for c in today:
        x = by.get(c.get('event_id')) if isinstance(c, dict) else None
        if not x:
            continue
        ENRICH['matched'] += 1
        got = False
        for k in ('known_at', 'root', 'cue', 'made_at', 'id', 'taint'):
            if c.get(k) in (None, '', []) and x.get(k) not in (None, '', []):
                c[k] = x[k]
                got = True
        n += got
    return n


def recall_diag(date, root, slate_path=None):
    """숫자만(공개 허브에 둘 수 있게 — 카드 글·종목 이름 없음): 단서 종류마다 켜진 수·꺼낸 장수, 안 켜진 까닭의 재료 수, slate 항목별 recall 장수."""
    ctx = server_ctx(date)
    prev = (_ld(date) - dt.timedelta(days=1)).isoformat()
    today = []
    for d, k in ((prev, 'pm'), (date, 'am')):
        x = _load(os.path.join(root, 'digest', 'day', d, f'{k}.json'))
        today += (x.get('cards') if isinstance(x, dict) else x) or []
    today = [c for c in today if isinstance(c, dict)]
    raw = {k: sum(1 for c in today if c.get(k)) for k in ('known_at', 'root', 'cue', 'lead', 'syms', 'thr')}
    hist = ctx.history(RECALL_DAYS)
    filled = enrich_today(today, root, prev, date)
    after = {k: sum(1 for c in today if c.get(k)) for k in ('known_at', 'root', 'cue')}
    hcues = sum(1 for c in hist if cues_of(c))
    hlead = sum(1 for c in hist if isinstance(c.get('lead'), dict) and c['lead'].get('from'))
    hdays = sorted({eff_known(c) for c in hist if eff_known(c)})
    syms = sorted({s for c in today for s in _strs(c.get('syms')) if not s.startswith('^')})
    eps_n = sum(1 for s in syms if len(ctx.series(f'yf_est:{s}:eps1y')) >= 2)
    eps_4w = sum(1 for s in syms if _chg_pct(ctx.series(f'yf_est:{s}:eps1y'), date, 4) is not None)
    news_ok = ctx.news(syms[:1], date, date) is not None if syms else None
    chp = os.path.join(THESIS, 'changes', f'{date}.json')
    changes = (_load(chp, {}) or {}).get('changes') or []
    st0 = _load(os.path.join(root, 'digest', 'recall_state.json'), {}) or {}
    status = _load(os.path.join(THESIS, 'status.json'), {}) or {}
    pat_rows = {p['id']: len(ctx.series(p['series'])) for p in PATTERNS}
    imp = {}
    for d in sorted(set(hdays) | {date, prev}):   # 운영 recall_day와 같은 입력(두 번째 시각) — 저장만 안 함
        imp.update(load_day(d, root))
    attach(today, imp)
    attach(hist, imp)
    prev_st = (st0.get('ind_prev', st0.get('ind')) if st0.get('date') == date else st0.get('ind')) or None
    due_done = {k: v for k, v in (st0.get('due_done') or {}).items() if v >= (_ld(date) - dt.timedelta(days=DUE_WIN + 7)).isoformat()}
    trig = triggers_for_day(ctx, date, today, lines_doc=ctx.lines, changes=changes, status=status, prev_status=prev_st)
    tk = {}
    for t in trig:
        tk[t['kind']] = tk.get(t['kind'], 0) + 1
    recs = recall_run(ctx, date, today, hist, due_done=due_done, lines_doc=ctx.lines, changes=changes, status=status, prev_status=prev_st)
    ck = {}
    for r in recs:
        ck[r['kind']] = ck.get(r['kind'], 0) + len(r['cards'])
    old = (_load(recall_path(date, root), {}) or {}).get('recs') or []
    items = []
    sl = _load(slate_path, {}) if slate_path else {}
    for i, it in enumerate((sl or {}).get('items') or []):
        if isinstance(it, dict) and it.get('card'):
            items.append({'n': i + 1, 'before': len(it.get('recall') or []), 'after': len(for_item(it, recs))})
    why = {'crowd': f'보도 급증 시작 판정 — 오늘 종목 {len(syms)}곳, 사건 장부 읽힘 {news_ok}',
           'cons': f'이익 추정치 4주 변화 — 이력 2줄↑ {eps_n}곳 · 4주 전 값 있는 곳 {eps_4w}곳(문턱 ±2%)',
           'line': f'고리 켜짐·꺼짐 파일 core/thesis/changes/{date}.json 변화 {len(changes)}건',
           'indicator': f"지표 상태 비교 기준(recall_state) {'있음' if (st0.get('ind_prev') or st0.get('ind')) else '없음'} · 지금 지표 {sum(len(a.get('indicators') or []) for a in (status.get('axes') or {}).values())}개",
           'x': '가격 역행(X=1) — 카드 방향과 반대로 움직인 카드 수',
           'due': f'약속 만기 — 지난 카드 중 lead(from) 있는 것 {hlead}장',
           'fix': '원천 정정 낱말이 든 사건 카드',
           'pattern': f'닮은 무늬 계열 줄 수 {pat_rows}',
           'reappear': '오늘 카드 종목·실이 지난 365일 카드에 다시 나옴(12/12 새로)'}
    return {'date': date, 'today_cards': len(today), 'raw_fields': raw, 'filled_from_ledger': filled, 'after_fill': after,
            'store_ok': ENRICH.get('ok'), 'store_matched': ENRICH.get('matched'),
            'history': {'cards': len(hist), 'with_cues': hcues, 'with_lead': hlead, 'days': len(hdays), 'first': hdays[0] if hdays else None},
            'triggers': tk, 'cards': ck, 'saved_before': {'recs': len(old), 'cards': sum(len(r.get('cards') or []) for r in old)},
            'why': why, 'items': items}


def diag_md(d):
    L = [f"# 다시 꺼내기 진단 {d['date']} (서버 recall-diag, 숫자만 — 카드 글·종목 이름 없음)", '',
         f"- 오늘 재료 카드(전날 pm + 오늘 am) {d['today_cards']}장 — am/pm.json에 칸이 있던 수: " + ' · '.join(f'{k} {v}' for k, v in d['raw_fields'].items()),
         f"- 서버 자료 창고 cards/<날>.jsonl 조회 {'됨' if d.get('store_ok') else '실패'} · event_id 맞는 카드 {d.get('store_matched')}장 · 칸을 하나 이상 채운 카드 {d['filled_from_ledger']}장 → " + ' · '.join(f'{k} {v}' for k, v in d['after_fill'].items()),
         f"- ctx.history({RECALL_DAYS}) {d['history']['cards']}장(단서 있는 카드 {d['history']['with_cues']} · lead 있는 카드 {d['history']['with_lead']} · {d['history']['days']}일 치, 첫날 {d['history']['first']})",
         f"- 저장돼 있던 recall.json: 단서 {d['saved_before']['recs']} · 카드 {d['saved_before']['cards']}", '',
         '| 방아쇠 | 켜진 수 | 꺼낸 장수 | 재료(안 켜진 까닭) |', '|---|---|---|---|']
    for k in RECALL_KINDS:
        L.append(f"| {k} | {d['triggers'].get(k, 0)} | {d['cards'].get(k, 0)} | {d['why'].get(k, '')} |")
    if d['items']:
        L += ['', '## slate 항목별 recall 장수(고치기 전 → 고친 코드로 다시)', '', '| 순번 | 전 | 후 |', '|---|---|---|']
        L += [f"| {x['n']} | {x['before']} | {x['after']} |" for x in d['items']]
    return '\n'.join(L) + '\n'


def load_recall(date, root=None):
    return ((_load(recall_path(date, root), {}) or {}).get('recs')) or None


def cmd_recall(date, root=None):
    root = root or ledger_root()
    if not root:
        print('LEDGER_DIR가 없음 — 서버에서 돌린다', file=sys.stderr)
        return 2
    recs = recall_day(date, root)
    kinds = {}
    for r in recs:
        kinds[r['kind']] = kinds.get(r['kind'], 0) + len(r['cards'])
    print(json.dumps({'date': date, 'triggers': len(recs), 'cards_by_kind': kinds}, ensure_ascii=False))   # 숫자만
    return 0


def selftest_recall():
    """단서 8종 각각 + 활성도·반대 1장·뒤 정보 금지."""
    asof = '2026-12-09'
    D = lambda n: (_ld(asof) - dt.timedelta(days=n)).isoformat()
    def card(i, days, syms=(), claim='메모리 재고가 줄어 계약값이 오른다', stance='bull', root='news:a', **kw):
        c = {'id': f'c{i}', 'known_at': D(days), 'syms': list(syms), 'claim': claim, 'stance': stance, 'root': [root]}
        c.update(kw)
        return c
    H = [card(1, 200, ['MU'], root='news:a'), card(2, 120, ['MU'], root='report:b', imp={'I': 80, 'L': 0.8}),
         card(3, 60, ['MU'], claim='메모리 재고가 줄어 계약값이 오른다 다시 확인', root='news:c'),
         card(4, 30, ['MU'], claim='메모리 값 고점 지나 내린다', stance='bear', root='news:d'),
         card(5, 10, ['MU'], claim='HBM 수주 늘어 실적 개선', root='news:e', imp={'I': 30, 'L': 0.2}),
         card(6, 400, ['MU'], root='news:f'),                                         # 365일 밖
         card(7, -1, ['MU'], root='news:g'),                                          # 뒤 정보(내일) — 보면 안 됨
         card(8, 50, ['SMH'], thr=['ai-capex'], hits=[{'to': 'semi.dram', 'dir': '-'}], stance='bear', root='news:h'),
         card(9, 90, ['SMH'], lead={'from': 'dram:ddr5_16gb_spot', 'to': 'dram:contract', 'sign': '+', 'lag_d': 90}, root='news:i'),
         card(10, 7, ['NVDA'], lead={'from': 'a', 'to': 'b', 'sign': '+', 'lag_d': 60}, root='news:j'),
         card(11, 40, ['NVDA'], claim='엔비디아 수출 통계', root='src:kita'),
         card(12, 35, [], cue=['dram:ddr5_16gb_spot'], claim='현물 하락 국면 시작', stance='bear', root='news:k'),
         card(13, 20, ['MU'], taint=1, root='brief:x')]                               # 우리 산출물 — 안 꺼냄
    # 활성도: 재등장(다른 뿌리·3일 이상·같은 점)이 있는 c1 > 없는 같은 나이 카드
    a1 = activation(H[0], H, asof)
    lone = card(99, 200, ['MU'], claim='전혀 다른 이야기 하나', root='news:z')
    assert a1 > activation(lone, H + [lone], asof), (a1,)
    assert observations(H[0], H, asof) == [D(200), D(120), D(60)], observations(H[0], H, asof)   # 다른 뿌리·같은 점 재등장만(c4·c5는 다른 점)
    same_root = [H[0], dict(H[2], root=['news:a'])]
    assert observations(H[0], same_root, asof) == [D(200)]                          # 같은 뿌리 반복은 0
    ids = lambda r: [x['card'] for x in r['cards']]
    r = recall_for({'kind': 'crowd', 'cues': ['MU']}, H, asof)
    assert ids(r)[0] == 'c1' and 'c6' not in ids(r) and 'c7' not in ids(r) and 'c13' not in ids(r), ids(r)   # 처음 잡은 카드 먼저, 365일·뒤 정보·오염 뺌
    assert len([x for x in r['cards'] if not x['opposite']]) <= 3 and any(x['stance'] == 'bear' for x in r['cards']), r   # 반대 방향 1장
    r = recall_for({'kind': 'cons', 'cues': ['MU'], 'syms': ['MU'], 'dir': 1}, H, asof)
    assert ids(r)[0] == 'c2' and 'c5' not in ids(r)[:1], ids(r)                       # L 높은 앞선 카드
    r = recall_for({'kind': 'line', 'cues': ['L-mem-6', 'dram:ddr5_16gb_spot'], 'from': ['dram:ddr5_16gb_spot'], 'dir': 1}, H, asof)
    assert 'c9' in ids(r) and 'c12' in ids(r), ids(r)                                 # 고리 앞쪽 계열 카드
    r = recall_for({'kind': 'indicator', 'cues': ['semi.dram'], 'dir': -1}, H, asof)
    assert ids(r)[:1] == ['c8'], ids(r)                                               # 그 지표에 '-'로 닿은 카드
    r = recall_for({'kind': 'x', 'cues': ['MU'], 'dir': 1}, H, asof)
    assert ids(r) and all(x['stance'] == 'bear' for x in r['cards'] if not x['opposite']), r   # 잠든 반례(반대 쪽)
    r = recall_for({'kind': 'due', 'cues': []}, H, asof)
    assert set(ids(r)[:3]) >= {'c9', 'c10'}, ids(r)                                   # lag 90일 도래·7일 점검
    H2 = [card(21, 62, ['AMD'], lead={'from': 'a', 'to': 'b', 'sign': '+', 'lag_d': 60}, root='news:z')]   # 검수 14: lag+2일도 꺼냄
    assert ids(recall_for({'kind': 'due', 'cues': []}, H2, asof)) == ['c21']
    assert ids(recall_for({'kind': 'due', 'cues': [], 'done': {'c21': D(1)}}, H2, asof)) == []       # 어제 꺼냈으면 다시 안 꺼냄
    assert ids(recall_for({'kind': 'due', 'cues': [], 'done': {'c21': asof}}, H2, asof)) == ['c21']  # 같은 날 두 번째 실행은 그대로
    assert ids(recall_for({'kind': 'due', 'cues': [], 'done': {'c21': D(32)}}, H2, asof)) == ['c21']  # 30일 점검 때 꺼낸 기록은 lag 창을 막지 않음(12/12 제미나이 1)
    assert ids(recall_for({'kind': 'due', 'cues': []}, [card(22, 64, ['AMD'], lead={'from': 'a', 'lag_d': 60}, root='news:y')], asof)) == []   # 창 밖
    r = recall_for({'kind': 'fix', 'cues': [], 'roots': ['src:kita']}, H, asof)
    assert ids(r)[:1] == ['c11'], ids(r)                                              # 그 원천을 쓴 카드
    r = recall_for({'kind': 'pattern', 'cues': ['dram:ddr5_16gb_spot'], 'prev': [D(30)], 'dir': -1}, H, asof)
    assert ids(r)[:1] == ['c12'], ids(r)                                              # 지난 무늬 직전 국면
    r = recall_for({'kind': 'reappear', 'cues': ['MU'], 'roots': ['news:a'], 'dir': 1, 'exclude': ['c2']}, H, asof)   # 12/12 재등장: 다른 뿌리만·최대 3+반대 1
    assert ids(r) and 'c1' not in ids(r) and 'c2' not in ids(r) and 'c7' not in ids(r) and len([x for x in r['cards'] if not x['opposite']]) <= 3, ids(r)
    assert recall_for({'kind': 'crowd', 'cues': ['ZZZ'], 'dir': 1}, H, asof)['cards'] == []
    # 단서 찾기(코드): 무늬 켜짐 시작일·고리 변화·지표 상태 변화·X=1·정정·추정치 수정
    days = [(_ld(asof) - dt.timedelta(days=i)).isoformat() for i in range(120, -1, -1)]
    vals = [100.0] * 121
    for i in range(50, 60):
        vals[i] = 100 - (i - 49) * 1.5          # 지난번 무늬(약 60일 전)
    for i in range(60, 121):
        vals[i] = 100.0
    vals[120] = 85.0                            # 오늘 다시 4주 −15%
    rows = list(zip(days, vals))
    p = PATTERNS[0]
    hits = pattern_hits(rows, p, asof)
    assert hits[-1] == asof and len(hits) == 2, hits
    eps = [(D(60), 10.0), (D(1), 10.0), (asof, 10.5)]
    ctx = Ctx(asof, closes=lambda s: [], news=lambda syms, a, b: [{'known_at': asof, 'src_key': f'n{i}'} for i in range(9)] if 'MU' in syms else [],
              series=lambda sid: rows if sid == p['series'] else eps if sid == 'yf_est:MU:eps1y' else [], hot_thr=set())
    today = [dict(card(20, 0, ['MU'], claim='메모리 수출 원자료 정정 발표', type='event', nums=[{'v': 1}], root='src:kita'), imp={'X': 1})]
    lines_doc = {'lines': [{'id': 'L-mem-6', 'frame': 'F-mem-cycle', 'from': 'dram:ddr5_16gb_spot', 'to': 'dram:contract'}]}
    status = {'axes': {'semi': {'indicators': [{'id': 'dram', 'status': '근처'}]}}}
    tr = triggers_for_day(ctx, asof, today, lines_doc=lines_doc, changes=[{'line': 'L-mem-6', 'after': '켜짐'}], status=status, prev_status={'semi.dram': '멀음'})
    got = {t['kind'] for t in tr}
    assert got == set(RECALL_KINDS), got
    recs = recall_run(ctx, asof, today, H, lines_doc=lines_doc, changes=[{'line': 'L-mem-6', 'after': '켜짐'}], status=status, prev_status={'semi.dram': '멀음'})
    assert recall_lines(recs) and all('c7' not in [x['card'] for x in r['cards']] for r in recs)
    it = for_item({'card': 'c20', 'syms': ['MU'], 'thr': []}, recs)
    assert 0 < len(it) <= 4 and 'c20' not in [x['card'] for x in it], it
    return len(RECALL_KINDS)



# ── 시험 ──
def _selftest_roots():
    """12/25 노선도 점검 — 같은 원문을 세 방이 옮긴 카드는 뿌리 1(12/26 판부터), 그 전 판은 옛 셈 그대로."""
    c = {'src': [{'src_key': 'tg:가방'}, {'src_key': 'tg:나방'}, {'src_key': 'tg:다방'}], 'members': ['tg1', 'tg2', 'tg3'], 'window': 'w'}
    idx = {'tg1': {'src': 'tg', 'ch': '가방', 'url': 'https://www.Reuters.com/world/abc?utm_source=tg&fbclid=9'}, 'tg2': {'src': 'tg', 'ch': '나방', 'url': 'http://reuters.com/world/abc'},
           'tg3': {'src': 'tg', 'ch': '다방', 'url': 'https://reuters.com/world/abc/'}}
    assert roots_of(c) == 3 and roots_of(c, day='2026-12-25', idx=idx) == 3, '평가 기간 앞 판은 옛 셈'
    assert roots_of(c, day='2026-12-26', idx=idx) == 1, '같은 원문 세 방 → 한 뿌리'
    idx2 = dict(idx, tg3={'src': 'tg', 'ch': '다방', 'url': 'https://t.me/dabang/9'})
    assert roots_of(c, day='2026-12-26', idx=idx2) == 2, '텔레그램 안 글은 방이 뿌리'
    idx3 = dict(idx, tg2={'src': 'tg', 'ch': '나방', 'url': 'https://buly.kr/AbC'}, tg3={'src': 'tg', 'ch': '다방', 'url': 'https://bit.ly/Q'})
    assert roots_of(c, day='2026-12-26', idx=idx3) == 3, '줄인 주소는 묶지 않음'
    assert roots_of(c, day='2026-12-26', idx={'tg1': idx['tg1']}) == 3, '글을 다 못 찾으면 옛 셈'
    home = {k: dict(v, url='https://hankyung.com/') for k, v in idx.items()}
    assert roots_of(c, day='2026-12-26', idx=home) == 3, '사이트 첫 화면 주소는 묶지 않음'
    assert roots_of(dict(c, src=[{'src_key': 'tg:가방'}]), day='2026-12-26', idx=dict(idx, tg2=idx2['tg3'])) == 1, '늘리지는 않음'
    # 12/25 아스트라 검토 반영: ?뒤 기사 번호는 남김 · 경로 대소문자 그대로 · 목록 주소·방 모르는 글·문자열 아닌 members는 옛 셈
    art = {k: dict(v, url=f'https://news.einfomax.co.kr/news/articleView.html?idxno={i}') for i, (k, v) in enumerate(idx.items())}
    assert roots_of(c, day='2026-12-26', idx=art) == 3, '?뒤 기사 번호가 다르면 다른 기사'
    yt = {k: dict(v, url='https://youtube.com/watch?v=' + ('aB' if k != 'tg3' else 'Ab')) for k, v in idx.items()}
    assert roots_of(c, day='2026-12-26', idx=yt) == 2, '?뒤 값 대소문자는 그대로'
    case = dict(idx, tg2=dict(idx['tg2'], url='http://reuters.com/World/ABC'))
    assert roots_of(c, day='2026-12-26', idx=case) == 2, '경로 대소문자는 그대로'
    lst = {k: dict(v, url='https://hankyung.com/news/') for k, v in idx.items()}
    assert roots_of(c, day='2026-12-26', idx=lst) == 3, '목록 주소는 방 기준'
    noch = dict(idx2, tg3={'src': 'tg', 'url': 'https://t.me/dabang/9'})
    assert roots_of(c, day='2026-12-26', idx=noch) == 3, '방을 모르면 옛 셈'
    assert roots_of(dict(c, members=['tg1', 'tg2', 3]), day='2026-12-26', idx=idx) == 3, '문자열 아닌 members면 옛 셈'
    assert article_key('https://dart.fss.or.kr/dsaf001/main.do?rcpNo=1') != article_key('https://dart.fss.or.kr/dsaf001/main.do?rcpNo=2')
    assert article_key('https://forum.x.com/viewtopic.php?t=101') != article_key('https://forum.x.com/viewtopic.php?t=102'), '게시판 t는 글 번호'
    assert article_key('https://youtube.com/watch?v=aB&t=30') == article_key('https://www.youtube.com/watch?v=aB&si=zz')
    assert article_key('https://hankyung.com/news?page=1') is None and article_key('https://x.com/search?q=nvda') is None and article_key('https://reuters.com/world') is None
    assert article_key('https://yakup.com/news/index.html?mode=view&nid=336470') is not None
    assert article_key('https://telegram.me/growth_semi') is None and article_key('https://muse.ai/join') is None


def selftest():
    _selftest_roots()
    days = [(dt.date(2026, 6, 1) + dt.timedelta(days=i)) for i in range(200)]
    days = [d.isoformat() for d in days if d.weekday() < 5]
    import random
    rnd = random.Random(7)
    spy = [100.0]
    for _ in days[1:]:
        spy.append(spy[-1] * (1 + rnd.gauss(0, 0.01)))
    quiet = [v * 1.0 for v in spy]                      # 시장과 똑같이 — 초과수익 0
    hot = [v * (1 + 0.006 * max(0, i - (len(days) - 21))) for i, v in enumerate(spy)]   # 끝 20일 크게 앞섬
    series = {'SPY': list(zip(days, spy)), 'QQQ': list(zip(days, spy)), 'SMH': list(zip(days, spy)),
              'QUIET': list(zip(days, [q * (1 + rnd.gauss(0, 0.002)) for q in quiet])), 'HOT': list(zip(days, [x * (1 + rnd.gauss(0, 0.002)) for x in hot]))}
    day = days[-1]
    # 조용한 글: 3주 전 보도 몇 건뿐(최근 72시간 0) → P_crowd 1.0. 33일 보도 0건이면 결측(검수 8)
    news = {'QUIET': [{'known_at': (_ld(day) - dt.timedelta(days=20)).isoformat()} for _ in range(3)], 'HOT': [{'known_at': day} for _ in range(30)]}
    ctx = Ctx(day, closes=lambda s: series.get(s, []), news=lambda syms, a, b: sum((news.get(s, []) for s in syms), []),
              eps=lambda s: [], history=lambda d, n: [{'id': 'old', 'claim': '메모리 현물 가격이 4주 연속 내렸다', 'syms': ['HOT']}],
              hot_thr={'ai-capex'})
    q = {'id': 'q', 'type': 'report', 'cls': '산업', 'claim': '서버 고객사 재고가 2분기째 줄어 수주가 다시 늘기 시작했다', 'syms': ['QUIET'],
         'stance': 'bull', 'axis': ['semi'], 'src': [{'src_key': 'report:가'}], 'w': 1.6, 'nums': [{'v': 3, 'u': '%', 'date': day}],
         'known_at': day}
    h = {'id': 'h', 'type': 'event', 'cls': '기업', 'claim': '메모리 현물 가격이 4주 연속 내렸다 주가 급등', 'syms': ['HOT'], 'stance': 'bull',
         'axis': ['semi'], 'thr': ['ai-capex'], 'src': [{'src_key': f'news:{i}'} for i in range(6)], 'w': 1.0, 'known_at': day}
    a, b = compute_one(ctx, q), compute_one(ctx, h)
    assert a['I'] > b['I'], (a, b)                      # 조용한 선행 글 > 이미 퍼지고 오른 글
    assert a['P_crowd'] == 1.0 and b['P_crowd'] == 0.0, (a['P_crowd'], b['P_crowd'])
    assert P_crowd(Ctx(day, news=lambda syms, x, y: []), q, day) is None            # 33일 0건 → 결측
    own = dict(h, src=[{'url': 'u:me', 'src_key': 'news:me'}])
    assert P_crowd(Ctx(day, news=lambda syms, x, y: [{'known_at': day, 'url': 'u:me'}] * 9 + [{'known_at': (_ld(day) - dt.timedelta(days=9)).isoformat()}]), own, day) == 1.0   # 자기 원문은 퍼짐으로 안 셈
    # 12/11 검수 2: 72시간 1건만으로 0이 되지 않음 — 평소 3일 합(바닥 1) 대비 배수: 평소 1, 2배 0.5, 3배↑ 0
    dd = '2026-12-31'

    def _nw(k72, per_day):
        base = [{'known_at': (_ld(dd) - dt.timedelta(days=i)).isoformat() + 'T12:00:00+09:00'} for i in range(3, 33) for _ in range(per_day)]
        return Ctx(dd, news=lambda syms, x, y: base + [{'known_at': dd + 'T09:00:00+09:00'}] * k72)
    qq = dict(q, known_at=dd + 'T23:00:00+09:00')
    assert P_crowd(_nw(1, 0), qq, dd) == 1.0 and P_crowd(_nw(3, 1), qq, dd) == 1.0 and P_crowd(_nw(6, 1), qq, dd) == 0.5 and P_crowd(_nw(9, 1), qq, dd) == 0.0
    # 12/12 API 실행기: 기준 창이 없는 날(12/12 — 첫 창은 12/13부터)은 결측(바닥 1로 0이 되지 않게)
    e12 = '2026-12-12'
    assert P_crowd(Ctx(e12, news=lambda syms, x, y: [{'known_at': e12 + 'T09:00:00+09:00'}] * 9), dict(q, known_at=e12 + 'T23:00:00+09:00'), e12) is None
    # 검수 3: 겨울 06:00 KST = 16:00 EST 정각 — 그 세션은 선정 직전(이미 끝남), 여름도 전날 세션
    assert eve_session('2026-12-11') == '2026-12-10' and eve_session('2026-07-10') == '2026-07-09' and eve_session('2026-12-15') == '2026-12-14'
    # 검수 9a: w 없는 카드 — Q는 뿌리 항만(뿌리 4개↑ 1), B는 뿌리 1~2개 조건만 보고 Q≥0.5는 안 봄
    nw_ = {'type': 'event', 'src': [{'src_key': 'a'}], 'nums': [{'v': 1, 'u': '%', 'date': '2026-12-01'}]}
    assert Q_term(nw_, 1) == 0.0 and Q_term(nw_, 4) == 1.0 and Q_term(dict(nw_, w=2.0), 1) == 0.5
    assert B_term(nw_, 0.6, 0.7, Q_term(nw_, 1), 1) == 0.07 and B_term(dict(nw_, w=0.2), 0.6, 0.7, Q_term(dict(nw_, w=0.2), 1), 1) == 0.0
    # 검수 15: UTC 시각의 보도는 KST 날짜로 묶음(12/10 20:00 UTC = 12/11 KST)
    assert _kday({'known_at': '2026-12-10T20:00:00+00:00'}) == '2026-12-11' and _kday({'day': '2026-12-10'}) == '2026-12-10'
    assert fill_known([{'id': 'k'}], '2026-12-10', 'am')[0]['known_at'] == '2026-12-10T05:50:00+09:00' and fill_known([{'id': 'k', 'known_at': 'x'}], '2026-12-10', 'am')[0]['known_at'] == 'x'
    assert _ev_root({'src': 'alpaca', 'metrics': {'source': 'fiscal.ai'}}) == 'alpaca:fiscal.ai' and _ev_root({'url': 'https://www.Reuters.com/a'}) == 'www.reuters.com'
    assert len({_ev_root({'src': 'alpaca', 'src_key': f'n{i}', 'metrics': {'source': 'benzinga'}}) for i in range(5)}) == 1   # 같은 매체 5건 = 뿌리 1
    _c = '2026-12-10T06:00+09:00'
    assert fill_known([{'id': 'k'}], '2026-12-10', 'pm', _c)[0]['known_at'] == _c and fill_known([{'id': 'k'}], '2026-12-09', 'pm', _c)[0]['known_at'] == '2026-12-09T18:20:00+09:00'
    assert fill_known([{'id': 'k'}], '2026-12-10', 'am', _c)[0]['known_at'] == '2026-12-10T05:50:00+09:00'
    _b = Ctx('2026-12-10', news=lambda syms, x, y: [{'id': 1, 'known_at': '2026-12-10T01:00+09:00', 'got_at': '2026-12-10T08:10+09:00'}, {'id': 2, 'known_at': '2026-12-09T20:00+09:00', 'got_at': '2026-12-09T20:10+09:00'}])
    assert len(sel_ctx('2026-12-10', base=_b)._news(['A'], '2026-11-07', '2026-12-10')) == 2
    assert [e['id'] for e in sel_ctx('2026-12-10', base=_b, got='2026-12-10T05:42+09:00')._news(['A'], '2026-11-07', '2026-12-10')] == [2]   # 아침 계산 뒤 들어온 밤 기사는 뺌
    assert a['P_price'] is not None and b['P_price'] is not None and a['P_price'] > b['P_price'], (a['P_price'], b['P_price'])
    assert a['L_type'] == '어닝콜 수주·재고·가이던스' and b['L_type'] == '시황·주가 해설'
    assert 'P_cons' in a['miss'] and 'L_link' in a['miss']
    assert b['K'] >= 0.7 and b['N'] < 0.5
    p = {'id': 'p', 'type': 'event', 'cls': '매크로', 'claim': '미 상무부 반도체 수출통제 확대', 'syms': [], 'src': [{'src_key': 'news:1'}], 'known_at': day}
    assert compute_one(ctx, p)['I'] >= 80                 # 잊지 않는 목록(수출통제) 사건형
    br = dict(q, id='br', hits=[{'id': 'x', 'dir': '-'}])
    assert compute_one(ctx, br)['I'] >= a['I']            # 깨짐 쪽 가산
    bad = compute(ctx, [{'id': 'bad', 'claim': None, 'syms': 5}])
    assert bad['bad'].get('I') is None or isinstance(bad['bad']['I'], float)
    cs = [dict(q), dict(h)]
    attach(cs, compute(ctx, cs))
    assert all('imp' in c for c in cs)
    # 검토 12/9 반영: 시각대(뉴욕 마감 전후)·계단 계열 P_cons·문자열 thr
    assert eff_date('2026-12-09T03:00+09:00') == dt.date(2026, 12, 8)     # 뉴욕 12/8 13시 — 장중
    assert eff_date('2026-12-09T07:30+09:00') == dt.date(2026, 12, 9)     # 뉴욕 12/8 17:30 — 마감 뒤 → 다음 날
    assert eff_date('2026-12-09') == dt.date(2026, 12, 9)
    k0 = dt.date(2026, 12, 9)
    step = Ctx('2026-12-09', eps=lambda s: [('2026-10-01', 10.0), ('2026-12-08', 12.5)], hot_thr=set())
    assert P_cons(step, {'syms': ['A'], 'stance': 'bull'}, k0) == 0.0          # 어제 +25% 상향 → 이미 반영
    flat = Ctx('2026-12-09', eps=lambda s: [('2026-10-01', 10.0)], hot_thr=set())
    assert P_cons(flat, {'syms': ['A'], 'stance': 'bull'}, k0) == 1.0          # 두 달 무변동 → 미반영
    assert _bench({'axis': 'semi'}) == ['SMH'] and R_term({'axis': 'ai'}, {}) == 0.4
    # 선점 채점: 조용히 고른 날 뒤에 값이 카드 방향으로 크게 움직이고, 보도가 나중에 몰림 → 리드>0
    sel_day = days[-30]
    up = [v * (1 + (0.02 * (i - (len(days) - 25)) if i >= len(days) - 25 else 0)) * (1 + rnd.gauss(0, 0.002)) for i, v in enumerate(spy)]
    series['UP'] = list(zip(days, up))
    burst = days[-15]
    news['UP'] = [{'known_at': burst, 'src_key': f'n{i}'} for i in range(8)]
    cu = {'id': 'u', 'event_id': 'u', 'type': 'report', 'cls': '산업', 'claim': '재고 감소로 수주 회복', 'syms': ['UP'], 'stance': 'bull',
          'axis': ['semi'], 'src': [{'src_key': 'report:가'}], 'known_at': sel_day}
    tc, _ = t_crowd(ctx, cu, sel_day, day)
    tp, _ = t_px(ctx, cu, sel_day, day)
    assert tc == burst and tp and tp > sel_day, (tc, tp)
    ld, st = lead_days(ctx, sel_day, [tc, tp])
    assert ld and ld >= 5, (ld, st)
    lb = label(ctx, cu, sel_day, day)
    assert lb['y5'] in (0, 1) and lb['Y4'] == 1 and lb['Y8'] is None and lb['max']['Y13'] is None and 'Y13' not in lb, lb
    rec = {'selected': True, 'lead': ld, 'label': dict(lb, remain=0.8), 'quiet': True}
    assert verdict(rec) == '선점 적중' and verdict(dict(rec, lead=0)) == '늦음' and verdict(dict(rec, selected=False)) == '잘못 고름'
    assert verdict({'selected': True, 'lead': None, 'label': {'Y4': 0}, 'quiet': True}) == '헛짚음'
    # GPT 검토 결정 2(12/13): 포착/적중 분리 — ① 방향 반전 ② 분모 0 ③ 실물만 적중
    assert lb['hit']['Y4'] == 1 and lb['path']['Y4'] == '시장' and lb['dir_ok'] and lb['end']['Y4'] <= day and lb['end']['Y8'] > day
    cb = dict(cu, id='ub', event_id='ub', stance='bear')                       # ① 오른 종목에 '내림' 전망
    lbb = label(ctx, cb, sel_day, day)
    assert lbb['Y4'] == 1 and lbb['hit']['Y4'] == 0 and lbb['remain'] is None and lbb['remain_why'] == '방향 역전', lbb
    rb_ = {'selected': True, 'lead': 7, 'label': lbb, 'quiet': True}
    assert verdict(rb_) == '헛짚음' and verdict(dict(rb_, quiet=False)) == '보통'   # 사건은 잡았으나(포착) 방향이 틀림 — 적중 아님
    series['FLAT'] = list(zip(days, spy))                                      # ② 지수와 똑같이 — 초과수익 0, 분모 0
    cf = dict(cu, id='uf', event_id='uf', syms=['FLAT'])
    lbf = label(ctx, cf, sel_day, day)
    assert lbf['remain'] is None and lbf['remain_why'] == '분모 미달' and lbf['Y4'] is None and not lbf['dir_ok'], lbf   # σ=0이라 시장 라벨도 미정
    i_sel = days.index(sel_day)
    real = [100 + rnd.gauss(0, 0.05) + (0.4 * (i - i_sel) if i > i_sel else 0) for i in range(len(days))]   # ③ 대상 계열만 뒤에 오름
    ctx3 = Ctx(day, closes=lambda s: series.get(s, []), news=lambda syms, a, b: [], eps=lambda s: [], history=lambda d, n: [], hot_thr=set(),
               series=lambda sid: list(zip(days, real)) if sid == 'dram:x' else [])
    cr = dict(cf, id='ur', event_id='ur', lead={'from': 'dram:spot', 'to': 'dram:x', 'sign': '+', 'lag': '6주'})
    lbr = label(ctx3, cr, sel_day, day)
    assert lbr['Y4'] == 1 and lbr['hit']['Y4'] == 1 and lbr['path']['Y4'] == '실물' and lbr['F']['Y4']['hit'] == 1, lbr
    rr_ = {'selected': True, 'lead': None, 'state': {'lead': '우측 검열'}, 'label': lbr, 'quiet': True}
    assert verdict(rr_) == '선점 적중' and learn_ok(rr_)
    cn = dict(cr, id='un', event_id='un', syms=[])                             # 종목·가격 없는 업황 카드도 실물만으로 창이 익음(두 번째 시각)
    lbn0 = label(ctx3, cn, sel_day, day)
    assert lbn0['Y4'] == 1 and lbn0['hit']['Y4'] == 1 and lbn0['remain_why'] == '시장 자료 없음', lbn0
    assert label(ctx, cu, sel_day, days[-3])['end'] == lb['end'] or label(ctx, cu, sel_day, days[-3])['end']['Y4'] == lb['end']['Y4']   # 창 끝은 평가일에 안 밀림
    l5a, l5b = label(ctx, cu, sel_day, lb['end']['y5']), lb
    assert l5a['y5'] == l5b['y5'] and l5a['remain_w']['y5'] == l5b['remain_w']['y5']   # 5일 창 결과는 뒤 자료가 붙어도 그대로
    lbn = label(ctx3, dict(cr, stance=None), sel_day, day)
    assert lbn['Y4'] == 1 and lbn['hit']['Y4'] is None and lbn['remain_why'] == '방향 없음'   # 방향 없는 카드 — 포착만, 적중은 판정 불가
    assert not learn_ok({'label': {'Y4': 1, 'hit': {'Y4': None}, 'dir_ok': False}})        # 방향 판정 불가 → 채널 학습에서 뺌
    # 결정 5: 독자 리드 — 공개 08:30 KST(전날 18:30 ET) → 그날 세션, 13:00 KST 개정판 → 같은 세션
    assert _pub_session(ctx, sel_day + 'T08:30+09:00') == _tidx(_tdays(ctx), sel_day)
    rl_, rs_ = reader_lead(ctx, sel_day + 'T08:30+09:00', [tc, tp])
    assert rl_ == ld and rs_ is None and reader_lead(ctx, None, [tc])[1] == '비공개'
    assert '2026-12-12T00:00Z' < '2026-12-12T08:30+09:00' and _ts('2026-12-12T00:00Z') > _ts('2026-12-12T08:30+09:00') and _ts('2026-12-11T23:00:00Z') > _ts('2026-12-12T07:30+09:00')   # 표기가 달라도 UTC로 비교
    recs = preempt(ctx, {sel_day: [cu]}, {sel_day: {'u': {'I': 90, 'L': 0.8, 'P': 0.7}}}, sel_day, day)
    assert len(recs) == 1 and recs[0]['t_code'] == sel_day and not recs[0]['selected'], recs
    assert score_summary(recs, day)['n'] == 1
    # Astra 검토 ①(12/13): 비교 채점은 갈래마다 대칭 — (가) 같은 상위 3이면 성적 차이 0 (나) I 21위·옛 순서에만 든 카드도 채점
    # (다) 옛 순서에만 든 적중 카드도 옛 갈래의 선점 판정을 받는다('잘못 고름'이 아님) (라) 비교 표본으로만 든 줄은 학습에서 뺌
    many = {f'z{i}': {'I': 95 - i} for i in range(20)}                         # I 상위 20을 다른 카드가 차지
    cw = dict(cu, id='w', event_id='w')
    imp_w = dict(many, w={'I': 40, 'L': 0.8, 'P': 0.7})
    zc = [dict(cu, id=k, event_id=k, syms=['FLAT']) for k in many]
    ra = preempt(ctx, {sel_day: zc + [cw]}, {sel_day: imp_w}, sel_day, day, {sel_day: {'old': ['w'], 'pub': ['z0']}})
    rw = next(r for r in ra if r['card'] == 'w')
    assert rw['shadow_only'] and not rw['selected'] and not rw['learn'] and 'old' in rw['arms'] and 'pub' not in rw['arms'], rw
    assert rw['arms']['old']['verdict'] != '잘못 고름' and rw['arms']['old']['y']['Y4'] == 1
    rb2 = preempt(ctx, {sel_day: [cw]}, {sel_day: {'w': {'I': 40, 'L': 0.8, 'P': 0.7}}}, sel_day, day, {sel_day: {'old': ['w'], 'pub': ['w']}})[0]
    assert rb2['arms']['old'] == rb2['arms']['pub'], rb2['arms']                  # 같은 목록 → 같은 성적
    assert rb2['arms']['old']['verdict'] == verdict(dict(rb2['arms']['old'], selected=True, quiet=True, label=label(ctx, cw, sel_day, day),
                                                         lead_w=rb2['lead_w'], lead_w_state=rb2['lead_w_state']))   # 실제로 고른 것과 같은 판정
    # Astra 검토 ②: 선정 전 3일 안 같은 사건 보도 급증 → t_crowd_before(옛 t_crowd는 선정일부터만 봐서 못 잡음)
    global CROWD_START
    keep_cs = CROWD_START
    CROWD_START = '2026-01-01'
    try:
        pre = days[days.index(sel_day) - 2]
        nb = [{'known_at': pre, 'src_key': f'p{i}'} for i in range(8)] + [{'known_at': d_, 'src_key': 'base'} for d_ in days[-80:-40]]
        cpre = dict(cu, known_at=days[days.index(sel_day) - 3])
        cx = Ctx(day, closes=lambda s: series.get(s, []), news=lambda syms, a_, b_: [e for e in nb if a_ <= e['known_at'] <= b_], eps=lambda s: [], hot_thr=set())
        assert t_crowd_before(cx, cpre, sel_day) == (pre, None), t_crowd_before(cx, cpre, sel_day)
        assert t_crowd(cx, cpre, sel_day, day)[0] != pre                        # 앞으로만 보는 t_crowd는 못 잡던 것
        assert t_crowd_before(cx, dict(cpre, known_at=sel_day), sel_day) == (None, None)   # 선정 당일 알려진 카드 — 앞은 다른 사건
        sd_ = _ld(sel_day)
        nb3 = [{'known_at': (sd_ - dt.timedelta(days=3)).isoformat(), 'src_key': f'p{i}'} for i in range(8)] + nb[8:]
        cx3 = Ctx(day, closes=lambda s: series.get(s, []), news=lambda syms, a_, b_: [e for e in nb3 if a_ <= e['known_at'] <= b_], eps=lambda s: [], hot_thr=set())
        assert t_crowd_before(cx3, dict(cpre, known_at=(sd_ - dt.timedelta(days=1)).isoformat()), sel_day) == (None, None)   # 원천 하루 전부터만 — 사흘 전 급증은 다른 사건
        assert t_crowd_before(cx3, dict(cpre, known_at=(sd_ - dt.timedelta(days=3)).isoformat()), sel_day)[0] == (sd_ - dt.timedelta(days=3)).isoformat()
    finally:
        CROWD_START = keep_cs
    assert t_crowd_before(Ctx(day, news=lambda s, a_, b_: []), cpre, sel_day) == (None, '미확인')   # 기준 창을 복원 못 함
    # D-hq-2026-12-09-6: ① 논리 글 view 3 > view 0 ② 지정 방 가산 ≤ 6점(깨짐쪽 ×1.3이어도) ③ 조회·겹침이 커도 I가 오르지 않음
    v3, v0 = compute_one(ctx, dict(q, id='v3', view=3)), compute_one(ctx, dict(q, id='v0', view=0))
    assert v3['I'] > v0['I'] and v3['V'] == 1.0 and v0['V'] == 0.0, (v3['I'], v0['I'])
    assert 'V' in a['miss'] and a['V'] is None                                 # view 없으면 빠진 항(재분배)
    assert compute_one(ctx, dict(q, id='vs', view='상향'))['V'] is None and compute_one(ctx, dict(q, id='ve', view=''))['V'] is None   # 옛 글자 칸
    vh = compute_one(ctx, dict(q, id='vh', view_hint=2))
    assert abs(vh['V'] - 2 / 3) < 1e-3
    for base_c in (q, br):
        plain = compute_one(ctx, dict(base_c, id='s0'))
        for nm, bonus in (('루팡', 0.06), ('이은택의 그림 전략', 0.06), ('카리스석스의 주식 이야기 Chat', 0.03)):
            pk = compute_one(ctx, dict(base_c, id='s1', src=[dict(x, name=nm) for x in base_c['src']]))   # 원천 수는 그대로, 이름만 지정 방
            assert pk['S'] == bonus and 0 < pk['I'] - plain['I'] <= 6.0 + 1e-6, (nm, pk['I'], plain['I'], pk['S'])
    assert S_term({'src': [{'name': '아무 방'}]}) == 0.0
    lo = compute_one(ctx, dict(q, id='lo', views_pct=0.1, dup=1))
    for extra in ({'views_pct': 0.99}, {'dup': 40}, {'views_pct': 0.99, 'dup': 40, 'views': 500000}):
        hi = compute_one(ctx, dict(q, id='hi', **extra))
        assert hi['I'] <= lo['I'] + 1e-6, (extra, hi['I'], lo['I'])
    nk = selftest_recall()
    print(f"importance selftest 통과 — 다시 꺼내기 단서 {nk}종 · 조용한 선행 I={a['I']} · 퍼진 글 I={b['I']} · 수출통제 {compute_one(ctx, p)['I']}")
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    c = sub.add_parser('compute'); c.add_argument('--date', required=True); c.add_argument('--kinds', default='am,pm')
    pr = sub.add_parser('preempt'); pr.add_argument('--since', default='2026-12-01'); pr.add_argument('--until')
    rc = sub.add_parser('recall'); rc.add_argument('--date', required=True)
    rd = sub.add_parser('recall-diag'); rd.add_argument('--date', required=True); rd.add_argument('--out'); rd.add_argument('--slate')
    sub.add_parser('selftest')
    a = ap.parse_args()
    if a.cmd == 'selftest':
        return selftest()
    if a.cmd == 'recall':
        return cmd_recall(a.date)
    if a.cmd == 'recall-diag':   # 12/12 B 일감 1235 — 저장 없이 숫자만(공개 허브 결과 파일에 둘 수 있게)
        root = ledger_root()
        if not root:
            print('LEDGER_DIR가 없음 — 서버에서 돌린다', file=sys.stderr)
            return 2
        md = diag_md(recall_diag(a.date, root, a.slate or os.path.join(HUB, 'core', 'brief', 'draft', a.date, 'slate.json')))
        if a.out:
            os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True)
            open(a.out, 'w', encoding='utf-8').write(md)
        print(md)
        return 0
    if a.cmd == 'preempt':
        return cmd_preempt(a.since, a.until or dt.datetime.now(KST).strftime('%Y-%m-%d'))
    return cmd_compute(a.date, tuple(x for x in a.kinds.split(',') if x))


if __name__ == '__main__':
    sys.exit(main())
