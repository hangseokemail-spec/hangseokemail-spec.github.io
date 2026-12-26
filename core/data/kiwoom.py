#!/usr/bin/env python3
"""키움증권 REST API — 공동 데이터 풀의 원천 하나 (O-hq-키움풀, 2026-12-03)

선생님 12/3 04:55 "키움 api도 데이터 풀에 데이터 잘 넣어주고.. 활용 잘해봐".
앱은 키움을 직접 부르지 않는다 — 이 파일이 받아 풀(서버 /srv/seoks/data/kiwoom, 허브 core/data/kiwoom)에 두고
앱은 거기서 읽는다. 규칙 원본: core/data/PRICES.md 8절 '키움 원천'.

★ 조회만 한다. 주문(kt1xxxx·ust2xxxx, /ordr)·계좌(kt0xxxx·ust21xxx, /acnt)·환전(/exchange) TR은 이 파일에 없고,
  Client.call()이 허용 목록 밖의 api-id·주소를 SystemExit으로 막는다.

쓰는 법(서버 작업표 core/runner/jobs.json):
    python3 core/data/kiwoom.py kr-shadow   # prices-kr 16:40 — ka10081 일봉을 풀(야후·네이버)과 대조(그림자)
    python3 core/data/kiwoom.py kr          # kiwoom-kr 평일 16:30 — ka40004 국내 ETF 전체시세 + ka10051·ka90009 수급
    python3 core/data/kiwoom.py us          # kiwoom-us 화~토 06:20 — 미국 순위 TR(usa24101 신고가/신저가 등, kiwoom_trs.json)
    python3 core/data/kiwoom.py probe       # 손 실행(core/kick/kiwoom.txt) — 토큰·TR마다 한 번씩, 오류 문구를 그대로 기록
다른 코드에서:
    sys.path.insert(0, '<허브>/core/data'); import kiwoom
    c = kiwoom.Client(); r = c.call('ka40003', {'stk_cd': '069500'}); rows = r.rows   # r.ok · r.rc · r.msg

키: KIWOOM_APP_KEY·KIWOOM_APP_SECRET(또는 APP_KEY·APP_SECRET — 작업표 env_map). KIWOOM_MODE=real|mock.
토큰 캐시: $KIWOOM_STATE → $RUNNER_ROOT/state/kiwoom → $RUNNER_CACHE/kiwoom (서버에만, chmod 600, 만료 10분 전까지 재사용).
값 정리: 키움 응답은 모두 문자열이고 가격에 등락 부호(+/-)가 붙는다 → px()는 절댓값, num()은 부호 유지.
  ×100 정수 칸은 TR마다 다르다(ka40003 trace_eor_rt는 ÷100, ka40004 trace_eor_rt는 그대로 %) — 각 정리 함수에 적어 둠.
"""
import argparse, datetime as dt, glob, json, os, shutil, sys, time, urllib.error, urllib.request

KST = dt.timezone(dt.timedelta(hours=9))
HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
HOSTS = {'real': 'https://api.kiwoom.com', 'mock': 'https://mockapi.kiwoom.com'}

# 조회 TR만 — api-id: 주소. 미국 TR은 kiwoom_trs.json에서 읽되 'usa'로 시작하고 아래 US_READ 주소일 때만.
READ_TRS = {
    'au10001': '/oauth2/token',      # 접근 토큰
    'ka10081': '/api/dostk/chart',   # 주식일봉차트(수정주가)
    'ka10099': '/api/dostk/stkinfo', # 종목정보 리스트(코스피·코스닥 전 종목) — kr_stocks.py(O-stock-국내개별주)
    'ka40003': '/api/dostk/etf',     # ETF일별추이(NAV·괴리율) — core/etf/kiwoom_nav.py
    'ka40004': '/api/dostk/etf',     # ETF전체시세
    'ka10051': '/api/dostk/sect',    # 업종별투자자순매수
    'ka90009': '/api/dostk/rkinfo',  # 외국인기관매매상위
}
US_READ = {'/api/us/rkinfo', '/api/us/chart', '/api/us/mrkcond', '/api/us/stkinfo', '/api/us/sect', '/api/us/invtinfo'}
FORBID_PREFIX = ('kt', 'ust')                       # 국내 주문·계좌(kt), 미국 주문·계좌·환전(ust)
FORBID_PATH = ('/acnt', '/ordr', '/exchange', '/crdordr', '/websocket')
GAP = 0.22                                          # 초당 5건 안쪽(요청 사이 최소 간격)
KEEP_DAYS = 90


def now_kst():
    return dt.datetime.now(KST)


def jload(p, default=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:
        return default


def jsave(p, obj, indent=1):
    os.makedirs(os.path.dirname(p) or '.', exist_ok=True)
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=indent, separators=None if indent else (',', ':'))
    os.replace(tmp, p)


# ───────────── 값 정리 ─────────────
def num(v):
    """'+8675' → 8675.0, '-2.06' → -2.06, '1,234' → 1234.0, '' · '-' · None → None, '-0' → 0.0"""
    if v is None:
        return None
    s = str(v).strip().replace(',', '')
    if s in ('', '-', '+', '--'):
        return None
    try:
        x = float(s)
    except ValueError:
        return None
    return 0.0 if x == 0 else x


def px(v):
    """가격 칸 — 등락 부호를 떼고 절댓값."""
    x = num(v)
    return abs(x) if x is not None else None


def ymd(s):
    s = str(s or '')
    return f'{s[:4]}-{s[4:6]}-{s[6:8]}' if len(s) >= 8 and s[:8].isdigit() else s


def first_list(j, key=None):
    if not isinstance(j, dict):
        return []
    if key and isinstance(j.get(key), list):
        return j[key]
    for v in j.values():
        if isinstance(v, list) and (not v or isinstance(v[0], dict)):
            return v
    return []


# ───────────── 호출기 ─────────────
class Res:
    def __init__(self, http, j, rows, pages):
        self.http, self.j, self.rows, self.pages = http, j or {}, rows, pages
        rc = self.j.get('return_code')
        self.rc = rc
        self.msg = str(self.j.get('return_msg', ''))[:200]
        self.ok = http == 200 and str(rc) in ('0', 'None')

    def brief(self):
        return {'http': self.http, 'rc': self.rc, 'msg': self.msg, 'rows': len(self.rows), 'pages': self.pages}


def state_dir():
    for p in (os.environ.get('KIWOOM_STATE'),
              os.path.join(os.environ['RUNNER_ROOT'], 'state', 'kiwoom') if os.environ.get('RUNNER_ROOT') else None,
              os.path.join(os.environ['RUNNER_CACHE'], 'kiwoom') if os.environ.get('RUNNER_CACHE') else None,
              '/srv/seoks/state/kiwoom', os.path.join(os.path.expanduser('~'), '.cache', 'kiwoom')):
        if not p:
            continue
        try:
            os.makedirs(p, exist_ok=True)
            t = os.path.join(p, '.w'); open(t, 'w').close(); os.remove(t)
            return p
        except OSError:
            continue
    return None


class Client:
    def __init__(self, mode=None):
        self.mode = (mode or os.environ.get('KIWOOM_MODE') or 'real').strip().lower()
        self.host = HOSTS.get(self.mode, HOSTS['real'])
        self.key = os.environ.get('KIWOOM_APP_KEY') or os.environ.get('APP_KEY')
        self.sec = os.environ.get('KIWOOM_APP_SECRET') or os.environ.get('APP_SECRET')
        self.calls = 0
        self._tok = None
        self._last = 0.0
        self.token_info = {}

    def has_keys(self):
        return bool(self.key and self.sec)

    @staticmethod
    def check(api_id, path):
        if api_id.lower().startswith(FORBID_PREFIX) or any(x in path for x in FORBID_PATH):
            raise SystemExit(f'막음: 주문·계좌·환전 TR은 쓰지 않음 ({api_id} {path})')
        if api_id in READ_TRS:
            if READ_TRS[api_id] != path:
                raise SystemExit(f'막음: {api_id} 주소가 다름 ({path})')
            return
        if api_id.startswith('usa') and path in US_READ:
            return
        raise SystemExit(f'막음: 허용 목록 밖 {api_id} {path}')

    def _post(self, path, api_id, body, token=None, cont=None, tries=3):
        self.check(api_id, path)
        h = {'Content-Type': 'application/json;charset=UTF-8', 'api-id': api_id}
        if token:
            h['authorization'] = 'Bearer ' + token
            h['cont-yn'] = 'Y' if cont else 'N'
            h['next-key'] = cont or ''
        last = (0, {}, {})
        for i in range(tries):
            wait = GAP - (time.time() - self._last)
            if wait > 0:
                time.sleep(wait)
            self._last = time.time()
            self.calls += 1
            req = urllib.request.Request(self.host + path, data=json.dumps(body).encode(), headers=h, method='POST')
            try:
                with urllib.request.urlopen(req, timeout=25) as r:
                    j = json.loads(r.read().decode('utf-8') or '{}')
                    hd = {k.lower(): v for k, v in r.headers.items()}
                    msg = str(j.get('return_msg', ''))
                    if str(j.get('return_code')) == '5' or '1700' in msg:   # 요청 개수 초과 — 쉬고 다시
                        last = (r.status, j, hd); time.sleep(1.5 * (i + 1)); continue
                    return r.status, j, hd
            except urllib.error.HTTPError as e:
                try:
                    j = json.loads(e.read().decode('utf-8') or '{}')
                except Exception:
                    j = {}
                last = (e.code, j, {})
                if e.code == 429 or str(j.get('return_code')) == '5':
                    time.sleep(1.5 * (i + 1)); continue
                return last
            except Exception as e:  # 네트워크
                last = (0, {'return_msg': type(e).__name__ + ': ' + str(e)[:120]}, {})
                time.sleep(1.0 * (i + 1))
        return last

    # 토큰 — 캐시(만료 10분 전까지) 먼저
    def token(self, fresh=False):
        if self._tok and not fresh:
            return self._tok
        if not self.has_keys():
            self.token_info = {'ok': False, 'why': '키 없음(KIWOOM_APP_KEY·KIWOOM_APP_SECRET)'}
            return None
        sd = state_dir()
        cp = os.path.join(sd, f'token-{self.mode}.json') if sd else None
        if cp and not fresh:
            c = jload(cp, {}) or {}
            exp = c.get('exp')
            if c.get('token') and exp and c.get('k') == self.key[-4:]:
                try:
                    if dt.datetime.fromisoformat(exp) - now_kst() > dt.timedelta(minutes=10):
                        self._tok = c['token']; self.token_info = {'ok': True, 'cached': True, 'exp': exp}
                        return self._tok
                except ValueError:
                    pass
        code, j, _ = self._post('/oauth2/token', 'au10001',
                                {'grant_type': 'client_credentials', 'appkey': self.key, 'secretkey': self.sec})
        tok = (j or {}).get('token')
        if not tok:
            self.token_info = {'ok': False, 'http': code, 'rc': (j or {}).get('return_code'),
                               'msg': str((j or {}).get('return_msg', ''))[:200]}
            return None
        e = str(j.get('expires_dt') or '')
        try:
            exp = dt.datetime.strptime(e[:14], '%Y%m%d%H%M%S').replace(tzinfo=KST)
        except ValueError:
            exp = now_kst() + dt.timedelta(hours=12)
        if cp:
            try:
                with open(cp + '.tmp', 'w') as f:
                    json.dump({'token': tok, 'exp': exp.isoformat(timespec='seconds'), 'k': self.key[-4:]}, f)
                os.chmod(cp + '.tmp', 0o600); os.replace(cp + '.tmp', cp)
            except OSError:
                pass
        self._tok = tok
        self.token_info = {'ok': True, 'cached': False, 'exp': exp.isoformat(timespec='seconds')}
        return tok

    def call(self, api_id, body, path=None, list_key=None, max_pages=1):
        """한 TR — 연속조회(cont-yn/next-key)는 max_pages까지 이어 붙인다."""
        path = path or READ_TRS.get(api_id)
        if not path:
            raise SystemExit(f'막음: 주소 모름 {api_id}')
        self.check(api_id, path)
        tok = self.token()
        if not tok:
            return Res(0, {'return_code': 'token', 'return_msg': self.token_info.get('msg') or self.token_info.get('why', '토큰 실패')}, [], 0)
        rows, cont, pages, code, j = [], None, 0, 0, {}
        while pages < max_pages:
            code, j, hd = self._post(path, api_id, body, tok, cont)
            if str((j or {}).get('return_code')) in ('3', '8005') and pages == 0:   # 토큰 무효 — 새로 받아 한 번만 다시
                tok = self.token(fresh=True)
                if not tok:
                    break
                code, j, hd = self._post(path, api_id, body, tok, cont)
            pages += 1
            rows += first_list(j, list_key)
            if code != 200 or str((j or {}).get('return_code', 0)) not in ('0', 'None'):
                break
            if (hd.get('cont-yn') or 'N').upper() != 'Y' or not hd.get('next-key'):
                break
            cont = hd.get('next-key')
        return Res(code, j, rows, pages)


# ───────────── 자리 ─────────────
def data_root(day=None):
    root = os.environ.get('KIWOOM_DATA') or os.path.join(os.environ.get('RUNNER_ROOT', '/srv/seoks'), 'data', 'kiwoom')
    try:
        os.makedirs(root, exist_ok=True)
    except OSError:
        root = os.path.join(os.environ.get('RUNNER_CACHE') or '/tmp', 'kiwoom-data'); os.makedirs(root, exist_ok=True)
    if day:
        p = os.path.join(root, day); os.makedirs(p, exist_ok=True); return p
    return root


def prune(root, keep=KEEP_DAYS):
    """90일 지난 날짜 폴더: 드라이브 보관(archive.py)이 먼저 가져간다. 여기서는 그보다 30일 더 묵은 것만 지움(보관이 막혀도 서버가 넘치지 않게)."""
    cut = (now_kst().date() - dt.timedelta(days=keep + 30)).isoformat()
    n = 0
    for d in glob.glob(os.path.join(root, '20??-??-??')):
        if os.path.basename(d) < cut:
            shutil.rmtree(d, ignore_errors=True); n += 1
    return n


def hub_dir(hub):
    d = os.path.join(hub, 'core', 'data', 'kiwoom'); os.makedirs(d, exist_ok=True); return d


def write_part(hub, part, obj, client=None):
    """허브 core/data/kiwoom/<part>.json + status.json(모든 부분의 머리만 모은 한 장)."""
    d = hub_dir(hub)
    if client is not None:
        obj['calls'] = client.calls
        obj['token'] = client.token_info
    jsave(os.path.join(d, part + '.json'), obj)
    st = {'_설명': '키움 REST 원천 요약(O-hq-키움풀). 원본은 서버 /srv/seoks/data/kiwoom/<날짜>/ 90일 — core/data/PRICES.md 8절. 모두 그림자(점수·화면에 안 씀)',
          'updated': now_kst().isoformat(timespec='minutes'), 'parts': {}}
    for p in sorted(glob.glob(os.path.join(d, '*.json'))):
        name = os.path.basename(p)[:-5]
        if name == 'status':
            continue
        j = jload(p, {}) or {}
        st['parts'][name] = {k: j.get(k) for k in ('made', 'asof', 'ok', 'summary', 'calls', 'error') if k in j}
        if j.get('token'):
            st['parts'][name]['token_ok'] = j['token'].get('ok')
    tok = [v.get('token_ok') for v in st['parts'].values() if 'token_ok' in v]
    st['token_ok'] = all(tok) if tok else None
    jsave(os.path.join(d, 'status.json'), st)


def kst_today():
    return now_kst().date().isoformat()


# ───────────── ① 국내 일봉 그림자 (prices-kr) ─────────────
def kr_shadow(hub, limit=None):
    sys.path.insert(0, HERE)
    import prices as P
    c = Client()
    out = {'made': now_kst().isoformat(timespec='minutes'), 'ok': False, 'src': 'ka10081(주식일봉, 수정주가) vs 공동 시세 풀(야후·네이버)'}
    if not c.has_keys():
        out['error'] = '키 없음 — 건너뜀'; write_part(hub, 'kr_shadow', out); print(out['error']); return 0
    pool = P.pool_dir()
    uni = (jload(os.path.join(pool, 'universe.json'), {}) or {}).get('syms', {}) if pool else {}
    syms = sorted(s for s in uni if s.upper().endswith(('.KS', '.KQ')) and len(s.split('.')[0]) == 6)
    if limit:
        syms = syms[:limit]
    base = now_kst().strftime('%Y%m%d')
    keep, cmp_rows, diffs, adj_ok, fails, no_pool = {}, [], [], 0, [], 0
    prev_n = prev_ok = 0
    for s in syms:
        code = s.split('.')[0]
        r = c.call('ka10081', {'stk_cd': code, 'base_dt': base, 'upd_stkpc_tp': '1'}, list_key='stk_dt_pole_chart_qry')
        if not r.ok or not r.rows:
            fails.append({'sym': s, **r.brief()}); continue
        rows = sorted(r.rows, key=lambda x: str(x.get('dt', '')), reverse=True)[:5]
        keep[s] = [[ymd(x.get('dt')), px(x.get('open_pric')), px(x.get('high_pric')), px(x.get('low_pric')),
                    px(x.get('cur_prc')), num(x.get('trde_qty')), num(x.get('trde_prica'))] for x in rows]
        bars = P.read_bars(os.path.join(pool, 'bars', P.fname(s) + '.csv'))[-15:] if pool else []
        bd = {b['date']: b for b in bars}
        if len(keep[s]) > 1:  # 전날 봉 — 둘 다 확정된 값이라 '마지막 날 시각 차이'(NXT 애프터마켓 등)와 '원천 차이'를 가른다
            k1 = keep[s][1]; b1 = bd.get(k1[0])
            if b1 and b1.get('close') and k1[4]:
                prev_n += 1; prev_ok += abs(k1[4] / b1['close'] - 1) <= 0.002
        k0 = keep[s][0]
        b = bd.get(k0[0])
        if not b or not b.get('close') or not k0[4]:
            no_pool += 1; continue
        pc = b['close']; pa = b.get('adjclose') or pc
        dc = k0[4] / pc - 1; da = k0[4] / pa - 1
        cmp_rows.append(s)
        if abs(da) <= 0.002:
            adj_ok += 1
        if abs(dc) > 0.002:
            diffs.append({'sym': s, 'd': k0[0], 'kiwoom': k0[4], 'pool_close': round(pc, 2), 'pool_adj': round(pa, 2),
                          'pct': round(dc * 100, 2), 'src': b.get('src') or ''})
    n_cmp = len(cmp_rows)
    match = n_cmp - len(diffs)
    day = kst_today()
    d = data_root(day)
    jsave(os.path.join(d, 'kr_daily.json'), {'made': out['made'], 'rows': 'dt,open,high,low,close,vol,trde_prica(백만원)', 'syms': keep}, indent=None)
    jsave(os.path.join(d, 'kr_shadow.json'), {'made': out['made'], 'diffs': diffs, 'fails': fails}, indent=None)
    asof = max((v[0][0] for v in keep.values() if v), default=None)
    rate = round(match / n_cmp, 4) if n_cmp else None
    # 2주(14일) 일치율 — 허브 로그
    logp = os.path.join(hub_dir(hub), 'kr_shadow_log.jsonl')
    hist = []
    try:
        hist = [json.loads(x) for x in open(logp, encoding='utf-8') if x.strip()]
    except OSError:
        pass
    hist = [h for h in hist if h.get('day') != day] + [{'day': day, 'asof': asof, 'n': n_cmp, 'match': match, 'adj_match': adj_ok, 'fail': len(fails)}]
    hist = hist[-120:]
    with open(logp, 'w', encoding='utf-8') as f:
        for h in hist:
            f.write(json.dumps(h, ensure_ascii=False) + '\n')
    cut = (now_kst().date() - dt.timedelta(days=14)).isoformat()
    h14 = [h for h in hist if h['day'] >= cut and h.get('n')]
    n14 = sum(h['n'] for h in h14); m14 = sum(h['match'] for h in h14)
    rate14 = round(m14 / n14, 4) if n14 else None
    out.update(ok=bool(keep), asof=asof, summary={
        'universe': len(syms), 'got': len(keep), 'compared': n_cmp, 'match': match, 'match_rate': rate,
        'adj_match_rate': round(adj_ok / n_cmp, 4) if n_cmp else None, 'diff_n': len(diffs), 'no_pool_day': no_pool,
        'fail_n': len(fails), 'prev_day_compared': prev_n, 'prev_day_match_rate': round(prev_ok / prev_n, 4) if prev_n else None,
        'rate_14d': rate14, 'days_14d': len(h14),
        'switch_candidate': bool(rate14 is not None and rate14 >= 0.99 and len(h14) >= 10)},
        top_diffs=sorted(diffs, key=lambda x: -abs(x['pct']))[:12], first_fail=fails[0] if fails else None,
        rule='같은 날 종가: 키움 수정주가 vs 풀 close(분할 반영)가 0.2% 넘게 다르면 다름. adj_match는 풀 adjclose(배당까지 반영) 기준 참고')
    write_part(hub, 'kr_shadow', out, c)
    prune(data_root())
    print(f"키움 국내 그림자: 받음 {len(keep)}/{len(syms)} · 비교 {n_cmp} · 일치 {match} ({rate}) · 2주 {rate14} · 실패 {len(fails)} · 호출 {c.calls}")
    return 0


# ───────────── ② 국내 ETF 전체·수급 (kiwoom-kr) ─────────────
def etf_all(c, day, hub):
    body = {'txon_type': '0', 'navpre': '0', 'mngmcomp': '0000', 'txon_yn': '0', 'trace_idex': '0', 'stex_tp': '1'}
    r = c.call('ka40004', body, list_key='etfall_mrpr', max_pages=30)
    items = {}
    for x in r.rows:
        cd = str(x.get('stk_cd', '')).strip()
        if not cd:
            continue
        cl, nv = px(x.get('close_pric')), px(x.get('nav'))
        items[cd] = {'name': str(x.get('stk_nm', '')).strip(), 'close': cl, 'nav': nv,
                     'disp': round((cl / nv - 1) * 100, 2) if cl and nv else None,   # 괴리율(%) = 장 가격 ÷ NAV − 1
                     'te': num(x.get('trace_eor_rt')),                             # ka40004는 이미 %(÷100 안 함)
                     'vol': num(x.get('trde_qty')), 'idx': str(x.get('trace_idex_nm', '')).strip(),
                     'drng': num(x.get('drng')), 'chg_pct': num(x.get('pre_rt'))}
    jsave(os.path.join(data_root(day), 'etf_all.json'), {'made': now_kst().isoformat(timespec='minutes'), 'tr': 'ka40004', 'n': len(items), 'etfs': items}, indent=None)
    board = jload(os.path.join(hub, 'core', 'etf', 'board.json'), {}) or {}
    act = [e.get('code') for e in board.get('etfs', []) if e.get('code')]
    navj = jload(os.path.join(hub, 'core', 'etf', 'nav.json'), {}) or {}
    same, cmpn = 0, 0
    for cd in act:
        a, b = (items.get(cd) or {}).get('disp'), ((navj.get('etfs') or {}).get(cd) or {}).get('disp')
        if a is not None and b is not None:
            cmpn += 1; same += abs(a - b) <= 0.1
    liq = [(cd, v) for cd, v in items.items() if v.get('disp') is not None and (v.get('vol') or 0) >= 50000]
    liq.sort(key=lambda t: t[1]['disp'])
    pick = lambda L: [{'code': cd, 'name': v['name'], 'disp': v['disp']} for cd, v in L]
    return r, {'n': len(items), 'n_nav': sum(1 for v in items.values() if v.get('nav')),
               'active_in_list': sum(1 for cd in act if cd in items), 'active_n': len(act),
               'nav_check': {'compared': cmpn, 'within_0.1pt': same, 'vs': 'core/etf/nav.json(ka40003 navetfdispty_rt)'},
               'discount_top5': pick(liq[:5]), 'premium_top5': pick(liq[::-1][:5]),
               'note': '거래량 5만 주 이상에서 장 가격이 NAV보다 가장 싸게/비싸게 끝난 ETF — 사실 기록, 투자 권유 아님'}


NET = {'ind_netprps': '개인', 'frgnr_netprps': '외국인', 'orgn_netprps': '기관계', 'invtrt_netprps': '투신',
       'samo_fund_netprps': '사모', 'insrnc_netprps': '보험', 'bank_netprps': '은행', 'endw_netprps': '연기금',
       'sc_netprps': '금융투자', 'etc_corp_netprps': '기타법인', 'natn_netprps': '국가'}


def kr_flow(c, day):
    base = now_kst().strftime('%Y%m%d')
    res, summ, briefs = {}, {}, {}
    for mk, name, tot in (('0', '코스피', '001'), ('1', '코스닥', '101')):
        r = c.call('ka10051', {'mrkt_tp': mk, 'amt_qty_tp': '0', 'base_dt': base, 'stex_tp': '1'}, list_key='inds_netprps')
        briefs[f'ka10051_{name}'] = r.brief()
        rows = [{'cd': str(x.get('inds_cd', '')).split('_')[0], 'nm': str(x.get('inds_nm', '')).strip(),
                 'chg_pct': (num(x.get('flu_rt')) or 0) / 100,   # ka10051 flu_rt는 ×100 정수('122' = 1.22%, 12/3 실측)
                 **{k: num(x.get(k)) for k in NET}} for x in r.rows]
        res[f'sect_{name}'] = rows
        t = next((x for x in rows if x['cd'] == tot), None) or next((x for x in rows if '종합' in x['nm']), None)
        if t:
            summ[name] = {NET[k]: t.get(k) for k in ('ind_netprps', 'frgnr_netprps', 'orgn_netprps', 'endw_netprps')}
            summ[name]['단위'] = '억원(금액 기준)'
    for mk, name in (('001', '코스피'), ('101', '코스닥')):
        r = c.call('ka90009', {'mrkt_tp': mk, 'amt_qty_tp': '1', 'qry_dt_tp': '1', 'date': base, 'stex_tp': '1'},
                   list_key='frgnr_orgn_trde_upper')
        briefs[f'ka90009_{name}'] = r.brief()
        res[f'top_{name}'] = r.rows[:50]
        if r.rows:
            def col(pfx):
                return [str(x.get(pfx + '_stk_nm', '')).strip() for x in r.rows[:5] if x.get(pfx + '_stk_nm')]
            summ.setdefault(name, {})['외국인_순매수_상위'] = col('for_netprps')
            summ[name]['기관_순매수_상위'] = col('orgn_netprps')
            summ[name]['상위_금액_단위'] = '백만원 추정(ka90009 *_amt, 12/3 실측 SK하이닉스 28155)'
    jsave(os.path.join(data_root(day), 'kr_flow.json'), {'made': now_kst().isoformat(timespec='minutes'), 'base_dt': base, **res}, indent=None)
    return briefs, summ


def kr(hub):
    c = Client()
    day = kst_today()
    out = {'made': now_kst().isoformat(timespec='minutes'), 'ok': False}
    if not c.has_keys():
        out['error'] = '키 없음 — 건너뜀'; write_part(hub, 'kr_etf', out); print(out['error']); return 0
    r, s = etf_all(c, day, hub)
    write_part(hub, 'kr_etf', {**out, 'ok': r.ok and s['n'] > 0, 'asof': day, 'tr': 'ka40004', 'result': r.brief(), 'summary': s}, c)
    briefs, fs = kr_flow(c, day)
    try:  # M13 시계열(O-hq-핵심매크로-보탬): 종합 줄을 core/series/kr_flow_daily.json에 하루 한 줄
        import prices as P
        row = {k: {x: v.get(x) for x in ('외국인', '기관계', '개인', '연기금')} for k, v in fs.items() if v.get('외국인') is not None}
        if row and P.market_open(day, 'kr'):   # 12/25: 못 받은 날·휴장일에 빈 줄이나 앞날 값을 오늘 날짜로 적지 않음
            _flow_put(hub, {day: row})
        else:
            print('수급 시계열 안 씀:', '휴장일' if row else '받은 값 없음')
    except Exception as e:  # noqa: BLE001
        print('수급 시계열 못 씀:', e)
    ok = any(b.get('rows') for b in briefs.values())
    write_part(hub, 'kr_flow', {'made': now_kst().isoformat(timespec='minutes'), 'ok': ok, 'asof': day, 'tr': 'ka10051·ka90009',
                                'result': briefs, 'summary': fs, 'note': 'Paper·Bridge 한국 시장 한 줄용 원자료 — 지금 화면에 안 씀'}, c)
    prune(data_root())
    print(f"키움 국내: ETF {s['n']}개(NAV {s['n_nav']}) · 수급 {json.dumps({k: v['rows'] for k, v in briefs.items()}, ensure_ascii=False)} · 호출 {c.calls}")
    return 0


# ───────────── ③ 미국 순위 (kiwoom-us) ─────────────
def us_compare(hub, counts):
    """신고가·신저가 개수를 풍향계(Finviz nh/nl)·Picker(hilo h≥0) 값과 나란히 — 그림자 교차 확인."""
    cmp = {}
    seoks = os.environ.get('SEOKS_DIR') or os.path.join(os.environ.get('RUNNER_TMP', '/nonexist'), 'seoks')
    for k in ('nh', 'nl'):
        j = jload(os.path.join(seoks, 'data', 'db', k + '.json'))
        if j:
            try:
                dd = json.loads(j['d']) if isinstance(j['d'], str) else j['d']
                vv = json.loads(j['v']) if isinstance(j['v'], str) else j['v']
                cmp['wind_' + k] = {'d': dd[-1], 'v': vv[-1], 'src': '풍향계 data/db (Finviz)'}
            except Exception:
                pass
    hl = jload(os.path.join(hub, 'chart', 'data', 'hilo.json'))
    if hl and isinstance(hl.get('list'), dict):
        L = hl['list'].values()
        cmp['picker_at_high'] = {'d': hl.get('asof'), 'v': sum(1 for x in L if (x.get('h') is not None and x['h'] >= -0.5)),
                                 'of': len(hl['list']), 'src': 'Picker chart/data/hilo.json(52주 고점 0.5% 안)'}
    cmp['kiwoom'] = counts
    return cmp


def us_daily(c, hub, day, spec):
    """미국 일봉(usa06012) — TOP100·Bridge 종목만, 서버 kiwoom/<날짜>/us_daily.json(prices.alt_daily 모양) + 풀 종가와 대조(그림자).
    거래소(ND 나스닥·NY 뉴욕·NA 아멕스)는 처음 한 번 차례로 시험해 서버 us_exch.json에 기억한다."""
    sys.path.insert(0, HERE)
    import prices as P
    pool = P.pool_dir()
    uni = (jload(os.path.join(pool, 'universe.json'), {}) or {}).get('syms', {}) if pool else {}
    apps = set(spec.get('apps') or ['top100', 'bridge'])
    tick = sorted(s for s, v in uni.items() if apps & set(v.get('apps', [])) and P.market_of(s) == 'us' and not s.startswith('^'))
    exp = data_root()
    exch_p = os.path.join(exp, 'us_exch.json')
    exch = jload(exch_p, {}) or {}
    body0 = dict((spec.get('bodies') or [{}])[0])
    syms, fails, ok_n, cmp_n, diffs = {}, [], 0, 0, []
    for t in tick:
        code = t.replace('-', '.')
        tried = [exch[t]] if t in exch else ['ND', 'NY', 'NA']
        got = None
        for ex in tried:
            r = c.call('usa06012', {**body0, 'stk_cd': code, 'stex_tp': ex}, path=spec.get('path', '/api/us/chart'), max_pages=1)
            if r.ok and r.rows:
                got = (ex, r.rows); break
        if not got:
            if t in exch:
                exch.pop(t, None)   # 거래소가 바뀌었을 수 있음 — 다음 번에 다시 차례로
            fails.append(t); continue
        exch[t] = got[0]
        rows = sorted(got[1], key=lambda x: str(x.get('dt', '')))[-5:]
        syms[t] = [[ymd(x.get('dt')), px(x.get('open_pric')), px(x.get('high_pric')), px(x.get('low_pric')),
                    px(x.get('cur_prc')), num(x.get('acc_trde_qty'))] for x in rows]
        ok_n += 1
        bars = {b['date']: b for b in P.read_bars(os.path.join(pool, 'bars', P.fname(t) + '.csv'))[-10:]} if pool else {}
        k = syms[t][-1]; b = bars.get(k[0])
        if b and b.get('close') and k[4]:
            cmp_n += 1
            dlt = k[4] / b['close'] - 1
            if abs(dlt) > 0.002:
                diffs.append({'sym': t, 'd': k[0], 'kiwoom': k[4], 'pool': round(b['close'], 4), 'pct': round(dlt * 100, 2)})
    jsave(exch_p, exch)
    if syms:
        jsave(os.path.join(data_root(day), 'us_daily.json'), {'feed': 'kiwoom usa06012', 'made': now_kst().isoformat(timespec='minutes'),
                                                              'rows': 'd,o,h,l,c,v', 'syms': syms}, indent=None)
    return {'universe': len(tick), 'got': ok_n, 'fail_n': len(fails), 'fails': fails[:20], 'compared': cmp_n,
            'match_rate': round((cmp_n - len(diffs)) / cmp_n, 4) if cmp_n else None, 'diff_n': len(diffs),
            'top_diffs': sorted(diffs, key=lambda x: -abs(x['pct']))[:10],
            'asof': max((v[-1][0] for v in syms.values() if v), default=None),
            'exchanges': {e: sum(1 for v in exch.values() if v == e) for e in ('ND', 'NY', 'NA')}}


def us(hub, probe=False):
    c = Client()
    day = kst_today()
    spec = jload(os.path.join(HERE, 'kiwoom_trs.json'), {}) or {}
    out = {'made': now_kst().isoformat(timespec='minutes'), 'ok': False}
    if not c.has_keys():
        out['error'] = '키 없음 — 건너뜀'; write_part(hub, 'us', out); print(out['error']); return 0
    res, saved, counts = {}, {}, {}
    daily_sum = None
    for t in spec.get('us', []):
        if not t.get('api_id') or (t.get('enabled') is False and not probe):
            continue
        if t.get('id') == 'us_daily' and t.get('enabled') and not probe:
            daily_sum = us_daily(c, hub, day, t)
            continue
        today = now_kst().strftime('%Y%m%d')
        bodies = [{k: (today if v == '__TODAY__' else v) for k, v in b.items()} for b in (t.get('bodies') or [t.get('body') or {}])]
        paths = [t.get('path')] + ([p for p in t.get('try_paths', []) if p != t.get('path')] if probe else [])
        path = None
        for pth in paths:  # 1504(이 주소에서 안 받는 API ID)면 다음 주소 — probe 때만
            r = c.call(t['api_id'], bodies[0], path=pth, list_key=t.get('list_key'), max_pages=1)
            res[t['id'] + '@' + pth] = {**r.brief(), 'body': bodies[0]}
            if '1504' not in r.msg:
                path = pth
                break
        if not path:
            continue
        for b in (bodies if probe else bodies[:1]):
            r = c.call(t['api_id'], b, path=path, list_key=t.get('list_key'), max_pages=t.get('max_pages', 3))
            k = t['id'] + ('' if b == bodies[0] else '#' + str(bodies.index(b)))
            res[k] = {**r.brief(), 'body': b, 'path': path}
            if r.rows:
                res[k]['keys'] = sorted(r.rows[0].keys())[:40]
                res[k]['first3'] = r.rows[:3]                     # 공개 시세 세 줄 — 기본값이 신고가인지·어느 거래소인지 보는 용
                res[k]['stex'] = sorted({str(x.get('stex_tp', '')) for x in r.rows})[:10]
                saved[k] = r.rows[:300]
                if t.get('count_as'):
                    counts[t['count_as']] = len(r.rows)
                break
    if saved:
        jsave(os.path.join(data_root(day), 'us_rank.json'), {'made': out['made'], **saved}, indent=None)
    ok = bool(saved)
    summ = us_compare(hub, counts)
    if daily_sum:
        summ['us_daily'] = daily_sum
        ok = ok or bool(daily_sum.get('got'))
    write_part(hub, 'us', {**out, 'ok': ok, 'asof': day, 'result': res, 'summary': summ,
                           'note': '미국 순위 TR은 규격 확인 단계(kiwoom_trs.json) — 오류 문구(rc·msg)로 본문 칸을 맞춘다. 신고가/신저가 개수는 풍향계·Picker와 교차 확인만(그림자)'}, c)
    print(f"키움 미국: {json.dumps({k: (v['rc'], v['rows']) for k, v in res.items()}, ensure_ascii=False)} · 호출 {c.calls}")
    return 0


def probe(hub):
    """손 실행 — 토큰과 TR마다 한 번씩(국내는 작은 본문), 결과 머리만 허브 probe.json에."""
    c = Client()
    out = {'made': now_kst().isoformat(timespec='minutes'), 'ok': False, 'mode': c.mode}
    if not c.has_keys():
        out['error'] = '키 없음'; write_part(hub, 'probe', out); return 0
    tok = c.token()
    out['token'] = dict(c.token_info)
    if not tok:
        write_part(hub, 'probe', out, c); return 1
    base = now_kst().strftime('%Y%m%d')
    tests = {'ka10081': ({'stk_cd': '005930', 'base_dt': base, 'upd_stkpc_tp': '1'}, 'stk_dt_pole_chart_qry', 1),
             'ka40004': ({'txon_type': '0', 'navpre': '0', 'mngmcomp': '0000', 'txon_yn': '0', 'trace_idex': '0', 'stex_tp': '1'}, 'etfall_mrpr', 1),
             'ka10051': ({'mrkt_tp': '0', 'amt_qty_tp': '0', 'base_dt': base, 'stex_tp': '1'}, 'inds_netprps', 1),
             'ka90009': ({'mrkt_tp': '001', 'amt_qty_tp': '1', 'qry_dt_tp': '1', 'date': base, 'stex_tp': '1'}, 'frgnr_orgn_trde_upper', 1)}
    res = {}
    for api, (b, lk, mp) in tests.items():
        r = c.call(api, b, list_key=lk, max_pages=mp)
        res[api] = {**r.brief(), 'keys': sorted(r.rows[0].keys())[:40] if r.rows else None,
                    'first': {k: v for k, v in list(r.rows[0].items())[:14]} if r.rows else None}
    out.update(ok=all(v['rc'] in (0, '0') for v in res.values()), result=res)
    write_part(hub, 'probe', out, c)
    print('키움 시험:', json.dumps({k: (v['rc'], v['rows'], v['msg'][:40]) for k, v in res.items()}, ensure_ascii=False))
    us(hub, probe=True)
    return 0


def diag(hub):
    """국내 그림자에서 다른 종목 몇 개를 거래소 꼬리표별(없음·_AL 통합·_NX 넥스트레이드)로 다시 받아 풀 값과 나란히 — 원인 가르기."""
    sys.path.insert(0, HERE)
    import prices as P
    c = Client()
    ks = jload(os.path.join(hub_dir(hub), 'kr_shadow.json'), {}) or {}
    pool = P.pool_dir()
    base = now_kst().strftime('%Y%m%d')
    out = []
    for dd in (ks.get('top_diffs') or [])[:5]:
        s_ = dd['sym']; code = s_.split('.')[0]
        bars = {b['date']: b for b in P.read_bars(os.path.join(pool, 'bars', P.fname(s_) + '.csv'))[-5:]} if pool else {}
        row = {'sym': s_, 'pool': {d: bars[d]['close'] for d in sorted(bars)[-2:]}}
        for sfx in ('', '_AL', '_NX'):
            r = c.call('ka10081', {'stk_cd': code + sfx, 'base_dt': base, 'upd_stkpc_tp': '1'}, list_key='stk_dt_pole_chart_qry')
            rr = sorted(r.rows, key=lambda x: str(x.get('dt', '')), reverse=True)[:2]
            row['kw' + (sfx or '_plain')] = {ymd(x.get('dt')): px(x.get('cur_prc')) for x in rr} if r.ok else {'rc': r.rc, 'msg': r.msg[:60]}
        out.append(row)
    write_part(hub, 'diag', {'made': now_kst().isoformat(timespec='minutes'), 'ok': bool(out), 'rows': out,
                             'note': '꼬리표 없음 = 기본, _AL = KRX+NXT 통합, _NX = 넥스트레이드 — 풀(야후)과 맞는 쪽이 원인'}, c)
    print('키움 진단:', json.dumps(out, ensure_ascii=False)[:600])
    return 0


# ───────────── 국내 시장 투자자 순매수 일별 시계열(O-hq-핵심매크로-보탬 M13, 2026-12-03) ─────────────
FLOW_SERIES = 'kr_flow_daily.json'


def _flow_put(hub, rows):
    p = os.path.join(hub, 'core', 'series', FLOW_SERIES)
    try:
        old = json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        old = {}
    data = old.get('data', {}); data.update(rows)
    data = {k: data[k] for k in sorted(data)}
    jsave(p, {'what': '국내 시장(코스피·코스닥 종합) 투자자별 순매수 — 키움 ka10051 업종별투자자순매수의 종합 줄, 억원(금액 기준)',
              'cols': {'외국인': '외국인 순매수 억원', '기관계': '기관 합계', '개인': '개인', '연기금': '연기금'},
              'use': 'M13(외국인 코스피 20영업일 누적 순매수, 부호 +, KOSPI 20·60일 뒤 별도 표 — core/factors/m13_test.py) · Paper 한국면·Bridge 한국 판단 재료',
              'updated': now_kst().isoformat(timespec='minutes'), 'n': len(data), 'last': max(data) if data else None, 'data': data}, indent=None)
    return len(data)


def _flow_day(c, base, markets=(('0', '코스피', '001'), ('1', '코스닥', '101'))):
    out = {}
    for mk, name, tot in markets:
        r = c.call('ka10051', {'mrkt_tp': mk, 'amt_qty_tp': '0', 'base_dt': base, 'stex_tp': '1'}, list_key='inds_netprps')
        rows = r.rows or []
        t = next((x for x in rows if str(x.get('inds_cd', '')).split('_')[0] == tot), None) or \
            next((x for x in rows if '종합' in str(x.get('inds_nm', ''))), None)
        if t:
            out[name] = {NET[k]: num(t.get(k)) for k in ('frgnr_netprps', 'orgn_netprps', 'ind_netprps', 'endw_netprps')}
    return out


def kr_flow_hist(hub, days=1000):
    """과거 영업일을 하루씩 거꾸로(코스피 종합 줄만). base_dt를 무시하고 같은 값을 주면 3번째에서 멈추고 기록."""
    c = Client()
    if not c.has_keys():
        print('키 없음 — 건너뜀'); return 0
    d = dt.date.fromisoformat(kst_today()) if isinstance(kst_today(), str) else kst_today()
    rows, prev, same, n = {}, None, 0, 0
    while n < days:
        d -= dt.timedelta(days=1)
        if d.weekday() >= 5:
            continue
        n += 1
        v = _flow_day(c, d.strftime('%Y%m%d'), markets=(('0', '코스피', '001'),))
        if not v:
            continue
        key = json.dumps(v, sort_keys=True)
        same = same + 1 if key == prev else 0
        prev = key
        if same >= 2:
            print(f'{d}: 앞날과 같은 값 3번 — base_dt 과거 조회가 안 되는 것으로 보고 멈춤'); rows.pop(d.isoformat(), None); break
        rows[d.isoformat()] = v
        if len(rows) % 50 == 0:
            _flow_put(hub, rows); print(f'{d} 까지 {len(rows)}일')
    k = _flow_put(hub, rows)
    print(f'국내 수급 과거: {len(rows)}일 받음(호출 {c.calls}), 시계열 {k}일')
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('what', choices=['kr-shadow', 'kr', 'us', 'probe', 'diag', 'kr-flow-hist'])
    ap.add_argument('--hub', default=os.getcwd() if os.path.isdir(os.path.join(os.getcwd(), 'core', 'data')) else HUB)
    ap.add_argument('--limit', type=int)
    ap.add_argument('--days', type=int, default=1000)
    a = ap.parse_args()
    if a.what == 'kr-flow-hist':
        return kr_flow_hist(a.hub, a.days)
    if a.what == 'kr-shadow':
        return kr_shadow(a.hub, a.limit)
    if a.what == 'kr':
        return kr(a.hub)
    if a.what == 'us':
        return us(a.hub)
    if a.what == 'diag':
        return diag(a.hub)
    return probe(a.hub)


if __name__ == '__main__':
    sys.exit(main() or 0)
