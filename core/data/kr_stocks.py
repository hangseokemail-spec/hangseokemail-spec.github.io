#!/usr/bin/env python3
"""국내 개별 종목(코스피·코스닥) 시세 풀 — Seok's Stock 백테스트용 (O-stock-국내개별주, 2026-12-03)

선생님 12/3 05:23 "백테스트에 한국 개별주식도 넣을 수 있으면 넣자".
원천: 키움 REST(서버, 조회 전용 — core/data/kiwoom.py 호출기·허용 목록) — 종목 목록 ka10099, 일봉 ka10081 수정주가.
KRX 정보데이터시스템은 약관상 자동 수집 금지라 쓰지 않는다. 공공데이터 '금융위원회_주식시세정보'는 probe-datagokr로 한 번 시험만.

두는 곳(규칙 core/data/PRICES.md 11절):
  · 종목 목록  허브 core/data/kr_universe.json  (코드·이름·시장·업종·상장일·표시·채움 여부 — 화면이 읽음)
  · 가격       허브 저장소의 데이터 갈래 `stock-kr`(main과 따로, 늘 커밋 하나 — 지난 기록 없이 덮어씀)
               h/<코드>.json = 작년 말까지, y/<코드>.json = 올해. 모양 {"k","d0","dd":[날짜 간격],"c":[수정 종가],"v":[거래량]}
               배포(core/tools/deploy_cf.py EXTRA)가 seoks.app/stock/data/kr/ 로 싣는다.
  · 요약       허브 core/data/kr_stocks/status.json · shadow_log.jsonl(야후 기반 Stock 시세와 종가 대조)

쓰는 법(서버 작업표 core/runner/jobs.json):
  python3 core/data/kr_stocks.py run --site <stock-kr 갈래 폴더> --hub . --mode daily --minutes 40 --push
  python3 core/data/kr_stocks.py run --site <…> --hub . --mode fill --minutes 35 --push
  python3 core/data/kr_stocks.py probe-datagokr --hub .
  python3 core/data/kr_stocks.py selftest            # 키 없이 가짜 응답으로 모양 시험
키: KIWOOM_APP_KEY·KIWOOM_APP_SECRET(서버 비밀값만). 보유 종목·비중은 다루지 않는다.
"""
import argparse, datetime as dt, json, os, re, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kiwoom as K  # noqa: E402

START = 20000101          # 가능한 오래(최소 2010년~ 요청) — 2000년부터
MARKETS = (('0', 'KS', '코스피'), ('10', 'KQ', '코스닥'))
FIRST = (200, 150)        # 먼저 채울 시총 상위(코스피200·코스닥150 크기)
ADJ_TOL = 0.001           # 겹친 날 종가가 0.1% 넘게 바뀌면 수정주가 재계산(분할·증자) → 처음부터 다시
SHADOW_TOL = 0.005        # 야후 기반 Stock 시세와 0.5%
SHADOW_DAYS = 7           # 처음 1주는 그림자
CLOSE_HM = 2005           # 오늘 봉을 넣는 시각(KST) — 정규장 15:30, 시간외 NXT 20:00 뒤


def now_kst():
    return K.now_kst()


def jload(p, d=None):
    return K.jload(p, d)


def jsave(p, o, compact=True):
    os.makedirs(os.path.dirname(p) or '.', exist_ok=True)
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        if compact:
            json.dump(o, f, ensure_ascii=False, separators=(',', ':'))
        else:
            json.dump(o, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)


def ymd_int(s):
    s = re.sub(r'\D', '', str(s or ''))[:8]
    return int(s) if len(s) == 8 else None


def to_day(d):
    return dt.date(d // 10000, d // 100 % 100, d % 100).toordinal()


def from_day(o):
    t = dt.date.fromordinal(o)
    return t.year * 10000 + t.month * 100 + t.day


def iv(x):
    """정수로 떨어지면 int(원화 가격·거래량), 아니면 소수 둘째 자리."""
    if x is None:
        return None
    return int(x) if abs(x - round(x)) < 1e-9 else round(x, 2)


# ───────────── 파일 모양 ─────────────
def encode(code, rows):
    rows = sorted(rows)
    if not rows:
        return None
    days = [to_day(r[0]) for r in rows]
    return {'k': code, 'd0': rows[0][0], 'dd': [days[i] - days[i - 1] for i in range(1, len(days))],
            'c': [iv(r[1]) for r in rows], 'v': [iv(r[2]) if r[2] is not None else 0 for r in rows]}


def decode(o):
    if not o or not o.get('c'):
        return []
    c = o['c']
    v = o.get('v') or [0] * len(c)
    d = to_day(o['d0'])
    out = [(o['d0'], c[0], v[0])]
    for i, gap in enumerate(o.get('dd') or []):
        d += gap
        out.append((from_day(d), c[i + 1], v[i + 1]))
    return out


class Site:
    """stock-kr 갈래 폴더: h/·y/·_state.json"""

    def __init__(self, root):
        self.root = os.path.realpath(root)
        os.makedirs(os.path.join(self.root, 'h'), exist_ok=True)
        os.makedirs(os.path.join(self.root, 'y'), exist_ok=True)
        self.state_p = os.path.join(self.root, '_state.json')
        self.state = jload(self.state_p, {}) or {}
        self.year0 = now_kst().year * 10000 + 101

    def read(self, code):
        h = jload(os.path.join(self.root, 'h', code + '.json'))
        y = jload(os.path.join(self.root, 'y', code + '.json'))
        return decode(h), decode(y)

    def write(self, code, rows, h_old=None):
        rows = sorted({r[0]: r for r in rows}.values())
        h = [r for r in rows if r[0] < self.year0]
        y = [r for r in rows if r[0] >= self.year0]
        hp, yp = os.path.join(self.root, 'h', code + '.json'), os.path.join(self.root, 'y', code + '.json')
        if h_old is None or [tuple(r) for r in h] != [tuple(r) for r in h_old]:
            if h:
                jsave(hp, encode(code, h))
            elif os.path.exists(hp):
                os.remove(hp)
        if y:
            jsave(yp, encode(code, y))
        elif os.path.exists(yp):
            os.remove(yp)
        return rows

    def save_state(self):
        jsave(self.state_p, self.state, compact=False)


# ───────────── 키움 ─────────────
def list_market(c, mrkt):
    r = c.call('ka10099', {'mrkt_tp': mrkt}, list_key='list', max_pages=20)
    return r


def flags_of(code, name, row):
    f = ''
    if re.search(r'(\d?우[A-C]?|우\(전환\))$', name) or code[-1] in '5789' or code[-1].isalpha():
        f += 'p'                      # 우선주
    if '스팩' in name:
        f += 's'                      # 스팩
    st = ' '.join(str(row.get(k) or '') for k in ('state', 'auditInfo', 'orderWarning'))
    if '관리' in st:
        f += 'w'                      # 관리종목
    if '리츠' in name or '리츠' in str(row.get('companyClassName') or ''):
        f += 'r'
    return f


def fetch_list(c, etf_codes):
    """ka10099 코스피·코스닥 → {코드: 행}. 실패하면 (None, 이유)."""
    out, notes = {}, []
    for mrkt, mk, label in MARKETS:
        r = list_market(c, mrkt)
        if not r.ok or not r.rows:
            return None, f'{label} 목록 실패 {r.brief()}'
        n = 0
        for x in r.rows:
            code = str(x.get('code') or x.get('stk_cd') or '').strip()
            name = str(x.get('name') or x.get('stk_nm') or '').strip()
            if not re.fullmatch(r'[0-9A-Z]{6}', code) or not name or code in etf_codes:
                continue
            mname = str(x.get('marketName') or '')
            if re.search(r'ETF|ETN|ELW', mname + ' ' + name) and not re.search(r'스팩', name):
                continue
            cnt = K.num(x.get('listCount')) or 0
            last = K.px(x.get('lastPrice')) or 0
            out[code] = {'k': code, 'n': name, 'm': mk, 'g': str(x.get('upName') or '').strip(),
                         's': ymd_int(x.get('regDay')), 'f': flags_of(code, name, x),
                         'mc': int(cnt * last) if cnt and last else 0}
            n += 1
        notes.append(f'{label} {n}')
    return out, ' · '.join(notes)


def fetch_chart(c, code, stop_before=None, max_pages=40):
    """ka10081 수정주가 일봉 — 최신부터 연속조회. stop_before(YYYYMMDD)보다 옛날에 닿으면 멈춤.
    돌려줌 (행 [(날짜, 종가, 거래량)], 쪽 수, 끝까지 받았나, 오류)"""
    path = K.READ_TRS['ka10081']
    tok = c.token()
    if not tok:
        return [], 0, False, 'token: ' + str(c.token_info.get('msg') or c.token_info.get('why'))
    body = {'stk_cd': code, 'base_dt': now_kst().strftime('%Y%m%d'), 'upd_stkpc_tp': '1'}
    rows, cont, pages, err, done = {}, None, 0, None, False
    while pages < max_pages:
        code_h, j, hd = c._post(path, 'ka10081', body, tok, cont)
        if str((j or {}).get('return_code')) in ('3', '8005') and pages == 0:
            tok = c.token(fresh=True)
            if not tok:
                return [], 0, False, '토큰 다시 받기 실패'
            code_h, j, hd = c._post(path, 'ka10081', body, tok, cont)
        pages += 1
        if code_h != 200 or str((j or {}).get('return_code', 0)) not in ('0', 'None'):
            err = f"http {code_h} rc {(j or {}).get('return_code')} {str((j or {}).get('return_msg', ''))[:80]}"
            break
        got = K.first_list(j, 'stk_dt_pole_chart_qry')
        oldest = None
        for x in got:
            d = ymd_int(x.get('dt'))
            p = K.px(x.get('cur_prc'))
            if not d or not p:
                continue
            rows[d] = (d, p, K.num(x.get('trde_qty')))
            oldest = d if oldest is None or d < oldest else oldest
        if not got or (stop_before and oldest and oldest < stop_before):
            done = True
            break
        if (hd.get('cont-yn') or 'N').upper() != 'Y' or not hd.get('next-key'):
            done = True
            break
        cont = hd.get('next-key')
    if stop_before:
        rows = {d: r for d, r in rows.items() if d >= stop_before}
    # 오늘 봉은 시간외(NXT 애프터마켓 20:00까지)가 끝난 뒤에만 넣는다 — 덜 끝난 봉을 넣지 않음(PRICES.md 2절)
    n = now_kst()
    if n.hour * 100 + n.minute < CLOSE_HM:
        rows.pop(int(n.strftime('%Y%m%d')), None)
    return sorted(rows.values()), pages, done, err


# ───────────── 순서 ─────────────
def priority(uni):
    live = [u for u in uni.values() if not u.get('del')]
    common = [u for u in live if 'p' not in u.get('f', '')]
    pref = [u for u in live if 'p' in u.get('f', '')]
    first = []
    for (_, mk, _), n in zip(MARKETS, FIRST):
        first += sorted([u for u in common if u['m'] == mk], key=lambda u: -u.get('mc', 0))[:n]
    seen = {u['k'] for u in first}
    rest = sorted([u for u in common if u['k'] not in seen], key=lambda u: -u.get('mc', 0))
    return [u['k'] for u in first] + [u['k'] for u in rest] + [u['k'] for u in sorted(pref, key=lambda u: -u.get('mc', 0))]


# ───────────── 그림자: 야후 기반 Stock 시세와 대조 ─────────────
def px_closes(hub, code):
    o = jload(os.path.join(hub, 'stock', 'data', 'px', code + '.json'))
    if not o or not o.get('c'):
        return {}
    d = to_day(o['d0'])
    out = {o['d0']: o['c'][0]}
    for i, gap in enumerate(o.get('dd') or []):
        d += gap
        out[from_day(d)] = o['c'][i + 1]
    return out


def shadow(hub, site, codes, day):
    n = ok = 0
    diffs = []
    for code in codes:
        _, y = site.read(code)
        if not y:
            continue
        ref = px_closes(hub, code)
        if not ref:
            continue
        for d, c, _ in y[-5:]:
            r = ref.get(d)
            if not r or not c:
                continue
            n += 1
            pct = c / r - 1
            if abs(pct) <= SHADOW_TOL:
                ok += 1
            else:
                diffs.append({'k': code, 'd': d, 'kiwoom': c, 'stock_px': r, 'pct': round(pct * 100, 2)})
    return {'day': day, 'n': n, 'match': ok, 'rate': round(ok / n, 4) if n else None,
            'diff_n': len(diffs), 'top': sorted(diffs, key=lambda x: -abs(x['pct']))[:10]}


# ───────────── 올리기(갈래 스냅숏 — 지난 기록 없이) ─────────────
def git(args, cwd, check=True):
    r = subprocess.run(['git'] + args, cwd=cwd, capture_output=True, text=True, timeout=1800)
    if check and r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args[:2])}: {(r.stderr or r.stdout).strip()[:200]}")
    return r


def publish(root, msg, branch='stock-kr'):
    git(['add', '-A'], root)
    if git(['diff', '--cached', '--quiet'], root, check=False).returncode == 0:
        return '바뀐 것 없음'
    tree = git(['write-tree'], root).stdout.strip()
    commit = git(['commit-tree', tree, '-m', msg + '\n\n(서버 kr_stocks.py — 이 갈래는 늘 커밋 하나, 지난 기록 없음)'], root).stdout.strip()
    last = ''
    for i in range(3):
        r = git(['push', '-q', '-f', 'origin', f'{commit}:refs/heads/{branch}'], root, check=False)
        if r.returncode == 0:
            git(['reset', '-q', '--soft', commit], root, check=False)
            # 서버 쪽 .git이 쌓이지 않게(옛 스냅숏은 닿지 않는 개체) — 가끔 정리
            try:
                size = sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fs in os.walk(os.path.join(root, '.git')) for f in fs)
                if size > 600 * 2 ** 20:
                    git(['reflog', 'expire', '--expire=now', '--all'], root, check=False)
                    git(['gc', '-q', '--prune=now'], root, check=False)
            except OSError:
                pass
            return '올림 ' + commit[:8]
        last = (r.stderr or '').strip()[:160]
        time.sleep(15 * (i + 1))
    raise RuntimeError('stock-kr 올리기 실패: ' + last)


# ───────────── 한 회차 ─────────────
def run(a):
    t0 = time.time()
    deadline = t0 + a.minutes * 60
    hub = os.path.abspath(a.hub)
    site = Site(a.site)
    day = now_kst().date().isoformat()
    up = os.path.join(hub, 'core', 'data', 'kr_universe.json')
    sp = os.path.join(hub, 'core', 'data', 'kr_stocks', 'status.json')
    old = jload(up, {}) or {}
    cols = old.get('cols') or []
    uni = {}
    for r in old.get('rows') or []:
        u = dict(zip(cols, r))
        uni[u['k']] = u
    st = {'made': now_kst().isoformat(timespec='minutes'), 'mode': a.mode, 'ok': False}
    c = K.Client()
    if not c.has_keys():
        st['error'] = '키 없음(KIWOOM_APP_KEY·KIWOOM_APP_SECRET) — 건너뜀'
        jsave(sp, st, compact=False); print(st['error']); return 0

    # ① 종목 목록(하루 한 번)
    etf = set()
    try:
        ka = jload(os.path.join(hub, 'stock', 'data', 'kr_all.json'), {}) or {}
        etf = {e[0] for e in ka.get('etfs') or []}
        etf |= {i['k'] for i in (jload(os.path.join(hub, 'stock', 'data', 'universe.json'), {}) or {}).get('items', []) if i.get('t') == 'etf'}
    except Exception:  # noqa
        pass
    if old.get('list_day') != day or a.force_list or not uni:
        got, note = fetch_list(c, etf)
        st['list'] = note
        if got:
            live_before = sum(1 for u in uni.values() if not u.get('del'))
            sane = not live_before or len(got) >= 0.8 * live_before
            for k, g in got.items():
                u = uni.get(k, {})
                u.update(g)
                u.pop('del', None)
                uni[k] = u
            if sane:
                for k, u in uni.items():
                    if k not in got and not u.get('del'):
                        u['del'] = int(day.replace('-', ''))     # 상장폐지(목록에서 사라짐) — 남겨 두고 표시
            else:
                st['list'] += f' · 목록이 평소보다 적어({len(got)}/{live_before}) 상장폐지 표시 안 함'
            old['list_day'] = day
    else:
        st['list'] = '오늘 이미 받음'

    calls0 = c.calls
    stats = {'daily': 0, 'daily_new': 0, 'adjusted': 0, 'filled': 0, 'fill_rows': 0, 'pages': 0, 'fails': 0, 'skipped_time': 0}
    fails = []
    order = priority(uni)

    # ② 증분(채운 종목만 — 최신 한 쪽)
    if a.mode == 'daily':
        for k in order:
            s = site.state.get(k) or {}
            if not s.get('full') or s.get('rf'):
                continue
            if time.time() > deadline - 5:
                stats['skipped_time'] += 1; continue
            rows, pages, _, err = fetch_chart(c, k, max_pages=1)
            stats['pages'] += pages
            if err or not rows:
                stats['fails'] += 1; fails.append({'k': k, 'err': err or '빈 응답'}); continue
            h, y = site.read(k)
            have = {r[0]: r for r in h + y}
            bad = [d for d, cl, _ in rows if d in have and have[d][1] and abs(cl / have[d][1] - 1) > ADJ_TOL]
            if bad:
                s['rf'] = 1; stats['adjusted'] += 1          # 분할·증자로 지난 수정주가가 바뀜 → 처음부터 다시(채우기 회차)
                site.state[k] = s; continue
            new = [r for r in rows if r[0] not in have]
            merged = site.write(k, list(have.values()) + new, h_old=h)
            s.update(e=merged[-1][0], n=len(merged), at=day)
            site.state[k] = s
            stats['daily'] += 1; stats['daily_new'] += len(new)

    # ③ 처음 채우기·다시 채우기(남은 시간)
    todo = [k for k in order if (site.state.get(k) or {}).get('rf')] + \
           [k for k in order if not (site.state.get(k) or {}).get('full') and (site.state.get(k) or {}).get('ft', 0) < 3]
    seen = set()
    for k in todo:
        if k in seen:
            continue
        seen.add(k)
        if time.time() > deadline - 60:
            break
        rows, pages, done, err = fetch_chart(c, k, stop_before=START)
        stats['pages'] += pages
        s = site.state.get(k) or {}
        if err and not rows:
            s['ft'] = s.get('ft', 0) + 1; site.state[k] = s
            stats['fails'] += 1; fails.append({'k': k, 'err': err}); continue
        merged = site.write(k, rows)
        s = {'full': 1 if (done or not err) else 0, 'd0': merged[0][0], 'e': merged[-1][0], 'n': len(merged), 'at': day, 'pg': pages}
        site.state[k] = s
        stats['filled'] += 1; stats['fill_rows'] += len(merged)

    # ④ 목록에 채움 여부·기간
    for k, u in uni.items():
        s = site.state.get(k) or {}
        u['ready'] = 1 if s.get('full') and not s.get('rf') else 0
        if s.get('d0'):
            u['d0'] = s['d0']
        if s.get('e'):
            u['e'] = s['e']
    site.save_state()
    cols = ['k', 'n', 'm', 'g', 's', 'f', 'mc', 'ready', 'd0', 'e', 'del']
    rows = [[uni[k].get(cc) for cc in cols] for k in sorted(uni)]
    live = [u for u in uni.values() if not u.get('del')]
    ready_n = sum(1 for u in live if u.get('ready'))
    out = {'_설명': '국내 개별 종목 목록(키움 ka10099) — Seok\'s Stock 검색용. 가격은 허브 저장소 stock-kr 갈래 → seoks.app/stock/data/kr/(h·y). '
                   'f: p 우선주·s 스팩·w 관리종목·r 리츠, mc 시가총액(원, 목록 받을 때), ready 1이면 시세 채움(2000년~ 또는 상장일~), del 상장폐지 날(목록에서 사라짐). O-stock-국내개별주 — core/data/PRICES.md 11절',
           'updated': now_kst().isoformat(timespec='minutes'), 'list_day': old.get('list_day'), 'src': '키움 ka10099 · ka10081(수정주가 — 분할·증자 반영, 현금 배당은 빠짐)',
           'n': len(live), 'ready': ready_n, 'delisted': len(uni) - len(live), 'cols': cols, 'rows': rows}
    jsave(up, out)

    # ⑤ 그림자(첫 1주): 야후 기반 Stock 시세가 있는 종목과 최근 5일 종가 대조
    logp = os.path.join(hub, 'core', 'data', 'kr_stocks', 'shadow_log.jsonl')
    sh = shadow(hub, site, [k for k in order if (site.state.get(k) or {}).get('full')], day)
    hist = []
    try:
        hist = [json.loads(x) for x in open(logp, encoding='utf-8') if x.strip()]
    except OSError:
        pass
    if sh['n']:
        hist = [h for h in hist if h.get('day') != day] + [{k: sh[k] for k in ('day', 'n', 'match', 'rate', 'diff_n')}]
        os.makedirs(os.path.dirname(logp), exist_ok=True)
        with open(logp, 'w', encoding='utf-8') as f:
            for h in hist[-120:]:
                f.write(json.dumps(h, ensure_ascii=False) + '\n')
    days = [h for h in hist if h.get('n')]
    n7 = sum(h['n'] for h in days[-SHADOW_DAYS:]); m7 = sum(h['match'] for h in days[-SHADOW_DAYS:])
    rate7 = round(m7 / n7, 4) if n7 else None

    eta = None
    left = sum(1 for u in live if not u.get('ready'))
    if stats['filled'] and left:
        per_run = stats['filled']
        eta = f'남은 {left}종목 — 이 회차 속도({per_run}종목)로 채우기 회차 약 {-(-left // per_run)}번'
    st.update(ok=True, calls=c.calls - calls0, token=c.token_info, minutes=round((time.time() - t0) / 60, 1),
              universe={'live': len(live), 'ready': ready_n, 'delisted': len(uni) - len(live),
                        'common': sum(1 for u in live if 'p' not in u.get('f', '')), 'pref': sum(1 for u in live if 'p' in u.get('f', ''))},
              stats=stats, fails=fails[:12], fill_eta=eta,
              rows_per_page=round(stats['fill_rows'] / max(1, stats['pages']), 1) if stats['filled'] else None,
              shadow={'today': sh, 'days': len(days), 'rate_7d': rate7, 'tol_pct': SHADOW_TOL * 100,
                      'mode': 'shadow' if len(days) < SHADOW_DAYS else ('primary 후보' if rate7 and rate7 >= 0.99 else 'shadow(일치율 부족)')})
    if a.push:
        try:
            st['publish'] = publish(site.root, f'국내 개별 종목 시세 {day} {a.mode} — 채움 {ready_n}/{len(live)}')
        except Exception as e:  # noqa
            st['publish'] = '실패: ' + str(e)[:160]
            st['ok'] = False
    jsave(sp, st, compact=False)
    print(f"국내 개별주 {a.mode}: 목록 {len(live)}(폐지 {len(uni) - len(live)}) · 채움 {ready_n} · 증분 {stats['daily']} · 새로 채움 {stats['filled']} "
          f"· 재계산 {stats['adjusted']} · 실패 {stats['fails']} · 호출 {c.calls - calls0} · 그림자 {sh['rate']} · {st.get('publish', '')}")
    return 0 if st['ok'] else 1


# ───────────── 공공데이터 주식시세 한 번 시험 ─────────────
def probe_datagokr(a):
    import feed_krx_etf as F
    base = 'apis.data.go.kr/1160100/GetStockSecuritiesInfoService_V2'  # 12/8: 새 판 주소(/service 없음, _V2)

    class Api(F.Api):
        def _url(self, scheme, op, key, params):
            import urllib.parse
            q = urllib.parse.urlencode(dict(params, resultType='json'))
            return f'{scheme}://{base}/{op}?serviceKey={key}&{q}'

    out = {'made': now_kst().isoformat(timespec='minutes'), 'service': '금융위원회_주식시세정보 getStockPriceInfo', 'key': 'DATA_GO_KR_KEY ' + ('있음' if F.key_forms() else '없음')}
    if not F.key_forms():
        out.update(ok=False, why='키 없음')
    else:
        api = Api(['getStockPriceInfo_V2', 'getStockPriceInfo'])
        r = api.call(numOfRows=3, pageNo=1, likeSrtnCd='005930')
        if r:
            it = r['items'][:1]
            out.update(ok=True, total=r['total'], key_form=api.key_form, fields=sorted(it[0].keys()) if it else [],
                       sample={k: it[0].get(k) for k in ('basDt', 'srtnCd', 'itmsNm', 'clpr', 'trqu', 'mrktCtg')} if it else None)
            r2 = api.call(numOfRows=1, pageNo=1, basDt='20100104', likeSrtnCd='005930')
            out['since_2010'] = bool(r2 and r2['items'])
        else:
            out.update(ok=False, errors=api.errors[:6],
                       why='SERVICE_KEY_IS_NOT_REGISTERED이면 공공데이터포털에서 이 API(금융위원회_주식시세정보) 활용신청이 따로 필요'
                       if any('NOT_REGISTERED' in e for e in api.errors) else '오류 문구 참고')
    p = os.path.join(a.hub, 'core', 'ops', 'probe_datagokr_stock.json')
    jsave(p, out, compact=False)
    print(json.dumps({k: v for k, v in out.items() if k != 'errors'}, ensure_ascii=False))
    return 0


# ───────────── 키 없이 모양 시험 ─────────────
def selftest(_a):
    import tempfile
    tmp = tempfile.mkdtemp()
    hub, root = os.path.join(tmp, 'hub'), os.path.join(tmp, 'site')
    os.makedirs(os.path.join(hub, 'stock', 'data', 'px'))
    # 야후 기반 Stock 시세 한 종목(그림자 대조용)

    days = []
    d = dt.date(1999, 12, 1)
    while d <= now_kst().date():
        if d.weekday() < 5:
            days.append(d.strftime('%Y%m%d'))
        d += dt.timedelta(days=1)
    days.reverse()                     # 키움은 최신부터
    price = {'005930': 100.0, '000660': 50.0, '123450': 9.0, '005935': 80.0}
    lists = {'0': [{'code': '005930', 'name': '삼성전자', 'listCount': '0000005846278604', 'lastPrice': '00000104', 'regDay': '19750611', 'upName': '전기전자', 'state': '증거금20%', 'marketName': '거래소'},
                   {'code': '005935', 'name': '삼성전자우', 'listCount': '802371141', 'lastPrice': '80', 'regDay': '19890925', 'upName': '전기전자', 'state': '', 'marketName': '거래소'},
                   {'code': '069500', 'name': 'KODEX 200', 'listCount': '1', 'lastPrice': '1', 'regDay': '20021014', 'marketName': 'ETF'}],
             '10': [{'code': '000660', 'name': '하이닉스테스트', 'listCount': '100', 'lastPrice': '50', 'regDay': '19961226', 'upName': '반도체', 'state': '관리종목', 'marketName': '코스닥'},
                    {'code': '123450', 'name': '가나스팩1호', 'listCount': '10', 'lastPrice': '9', 'regDay': '20240102', 'upName': '금융', 'marketName': '코스닥'}]}

    class Fake(K.Client):
        def has_keys(self):
            return True

        def token(self, fresh=False):
            self.token_info = {'ok': True, 'fake': True}
            return 'T'

        def _post(self, path, api_id, body, token=None, cont=None, tries=3):
            self.check(api_id, path)
            self.calls += 1
            if api_id == 'ka10099':
                return 200, {'return_code': 0, 'list': lists[body['mrkt_tp']]}, {'cont-yn': 'N'}
            code = body['stk_cd']
            i0 = int(cont or 0)
            ds = days[i0:i0 + 600]
            base = price[code]
            if code == '123450':
                ds = [x for x in ds if x >= '20240102']
            rows = [{'dt': x, 'cur_prc': f'+{base:.0f}' if x != days[0] else f'-{base:.0f}', 'trde_qty': '1000'} for x in ds]
            nxt = i0 + 600
            more = nxt < len(days) and (code != '123450' or days[nxt] >= '20240102')
            return 200, {'return_code': 0, 'stk_dt_pole_chart_qry': rows}, ({'cont-yn': 'Y', 'next-key': str(nxt)} if more else {'cont-yn': 'N'})

    K.Client = Fake
    rec = sorted(int(x) for x in days[1:6])          # 오늘 봉은 시각 규칙에 따라 빠질 수 있어 어제부터
    jsave(os.path.join(hub, 'stock', 'data', 'px', '005930.json'),
          {'k': '005930', 'd0': rec[0], 'dd': [to_day(rec[i]) - to_day(rec[i - 1]) for i in range(1, 5)], 'c': [100.0, 100.2, 100.0, 103.0, 100.0]})
    ns = argparse.Namespace(site=root, hub=hub, mode='fill', minutes=5, push=False, force_list=False)
    run(ns)
    u = json.load(open(os.path.join(hub, 'core', 'data', 'kr_universe.json')))
    assert u['n'] == 4 and u['ready'] == 4, u
    rows = {r[0]: dict(zip(u['cols'], r)) for r in u['rows']}
    assert rows['005935']['f'] == 'p' and rows['000660']['f'] == 'w' and rows['123450']['f'] == 's', rows
    assert '069500' not in rows
    h = json.load(open(os.path.join(root, 'h', '005930.json')))
    assert h['d0'] >= START and h['d0'] < 20000110, h['d0']
    h2 = json.load(open(os.path.join(root, 'h', '123450.json')))
    assert h2['d0'] == 20240102, h2['d0']
    # 증분: 같은 값이면 그대로, 값이 바뀌면 재계산 표시
    ns.mode = 'daily'
    run(ns)
    s = json.load(open(os.path.join(root, '_state.json')))
    assert not s['005930'].get('rf')
    price['000660'] = 25.0            # 분할처럼 지난 수정주가가 바뀜
    ns.mode = 'daily'
    ns.minutes = 1                    # 채우기까지 가지 않게(채우기는 남은 1분 넘을 때만)
    run(ns)
    s = json.load(open(os.path.join(root, '_state.json')))
    assert s['000660'].get('rf') == 1, s['000660']
    ns.mode = 'fill'; ns.minutes = 5
    run(ns)
    s = json.load(open(os.path.join(root, '_state.json')))
    assert not s['000660'].get('rf') and s['000660']['full'] == 1
    y = json.load(open(os.path.join(root, 'y', '000660.json')))
    assert y['c'][-1] == 25, y['c'][-3:]
    # 상장폐지: 목록에서 사라지면 del
    lists['10'] = lists['10'][:1] + [{'code': '654321', 'name': '새종목', 'listCount': '1', 'lastPrice': '1', 'regDay': '20261201', 'marketName': '코스닥'}]
    price['654321'] = 1.0
    ns.force_list = True
    run(ns)
    u = json.load(open(os.path.join(hub, 'core', 'data', 'kr_universe.json')))
    rows = {r[0]: dict(zip(u['cols'], r)) for r in u['rows']}
    assert rows['123450']['del'] and rows['654321']['ready'] == 1, rows['123450']
    stt = json.load(open(os.path.join(hub, 'core', 'data', 'kr_stocks', 'status.json')))
    print('selftest 통과 —', json.dumps({k: stt[k] for k in ('universe', 'stats', 'rows_per_page')}, ensure_ascii=False))
    print('그림자:', stt['shadow']['today'])
    assert stt['shadow']['today']['n'] >= 4 and stt['shadow']['today']['diff_n'] >= 1
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run')
    r.add_argument('--site', required=True)
    r.add_argument('--hub', default='.')
    r.add_argument('--mode', choices=['daily', 'fill'], default='fill')
    r.add_argument('--minutes', type=float, default=35)
    r.add_argument('--push', action='store_true')
    r.add_argument('--force-list', action='store_true')
    p = sub.add_parser('probe-datagokr')
    p.add_argument('--hub', default='.')
    sub.add_parser('selftest')
    a = ap.parse_args()
    return {'run': run, 'probe-datagokr': probe_datagokr, 'selftest': selftest}[a.cmd](a)


if __name__ == '__main__':
    sys.exit(main())
