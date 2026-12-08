"""늦게 오는 지표 메우기 — 아침 판 기준일 값이 장부에 아직 없으면 제미나이가 공식 출처에서 찾고, 아침 수치 수집 때 같이 올린다.

석스님 2026-12-09: "너가 못 찾는건 제미나이한테 주고 매일 아침 수치 정기적으로 올릴 때 같이 올리라고 해서 넣어"
(12/9 판: 12/8 미국 하이일드 스프레드·10년물·2년물·실효금리가 FRED에 하루 늦게 올라 아침 판에 '지난 값'으로 남음.)

흐름(서버 작업 core/runner/jobs.json — 표준 라이브러리, 토큰 0):
  06:13 제미나이 정기 보고 시트(P~W 칸) → gemini-sheet-sync가 ingest_sheet로 장부에(레이어 ①)
  06:05 feed-macro(FRED 수집) → 06:30 late-fill-make: treasury(재무부 공식 CSV 직접, 코드) → make(그래도 빈 계열만 — 레이어 ②)
        verify : 지난날 제미나이 값 ↔ FRED 원본 대조(어긋나면 그 계열 끄고 전략실 편지)
        make   : 판 기준일(asof) 값이 장부에 없는 계열만 → core/agents/tasks/req/<YYYYMMDD>-gem-late-fill.json
  → agent-tasks(제미나이, 1~2분) → late-fill-collect(agent-tasks 뒤 + 06:45·07:10·07:40·08:10)
        collect: 출처 주소(hosts)·날짜·원문 한 줄 속 숫자·전날 값과의 차(max_jump)를 코드가 확인한 줄만 장부에 넣음
                 (src 'gemini:<주소>' — 저녁 FRED가 다른 값이면 장부가 rev+1로 FRED 값을 씀). 10년−2년 같은 차이 계열은 코드가 계산.
  18:45 late-fill-verify  저녁 FRED 수집 뒤 대조
기록: core/series/late_fill.json(날마다 계열별 넣음·보류·거절·대조), 대조 장부 core/ops/late_fill_check.jsonl
대상·받아 주는 출처: core/series/late_fill_targets.json (disabled에 든 계열은 묻지 않음)

  python3 core/tools/late_fill.py treasury      (재무부 공식 CSV 직접 — 10년물·2년물·3개월물, 코드)
  python3 core/tools/late_fill.py make [--asof YYYY-MM-DD] [--force] [--tag r2]
  python3 core/tools/late_fill.py collect [--check] [--date YYYYMMDD]
  python3 core/tools/late_fill.py verify [--no-net]
  python3 core/tools/late_fill.py selftest
"""
import datetime as dt
import json
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'core', 'data'))
KST = dt.timezone(dt.timedelta(hours=9))
TARGETS = os.path.join(ROOT, 'core', 'series', 'late_fill_targets.json')
STATE = os.path.join(ROOT, 'core', 'series', 'late_fill.json')
CHECKLOG = os.path.join(ROOT, 'core', 'ops', 'late_fill_check.jsonl')
REQ = os.path.join(ROOT, 'core', 'agents', 'tasks', 'req')
OUT = os.path.join(ROOT, 'core', 'agents', 'tasks', 'out')
INBOX = os.path.join(ROOT, 'core', 'signal', 'hq', 'inbox')
KEEP_DAYS = 20


def now():
    return dt.datetime.now(KST)


def arg(name, default=None):
    a = sys.argv
    return a[a.index(name) + 1] if name in a and a.index(name) + 1 < len(a) else default


def load(p, default):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def save(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write('\n')
    os.replace(tmp, p)


def cfg():
    c = load(TARGETS, {})
    c.setdefault('targets', {})
    c.setdefault('derived', {})
    c.setdefault('disabled', {})
    return c


def today_info():
    """core/brief/tools/today.py → (asof, publish). 실패하면 (None, False)."""
    try:
        r = subprocess.run([sys.executable, os.path.join(ROOT, 'core', 'brief', 'tools', 'today.py')],
                           cwd=ROOT, capture_output=True, text=True, timeout=60)
        for line in r.stdout.splitlines():
            line = line.strip()
            if line.startswith('{'):
                d = json.loads(line)
                return d.get('asof'), bool(d.get('publish'))
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    return None, False


def ledger_mod():
    try:
        import ledger  # noqa: E402
        root = ledger.root()
        if not root or not os.path.isdir(os.path.join(root, 'series')):
            return None
        return ledger
    except Exception:  # noqa: BLE001 — 장부 없는 자리(클라우드)
        return None


def ledger_rows(L, sid, since):
    if not L:
        return []
    try:
        return L.get_series([sid], since=since).get(sid) or []
    except Exception:  # noqa: BLE001
        return []


def last_before(rows, date):
    best = None
    for r in rows:
        d = str(r.get('date') or '')
        try:
            v = float(r.get('value'))
        except (TypeError, ValueError):
            continue
        if d < date and (best is None or d > best[0]):
            best = (d, v)
    return best


def has_date(rows, date):
    for r in rows:
        if str(r.get('date') or '') == date:
            try:
                float(r.get('value'))
                return True
            except (TypeError, ValueError):
                return False
    return False


def req_id(day=None):
    return (day or now().strftime('%Y%m%d')) + '-gem-late-fill'


# ── make ──
def et_now():
    try:
        from zoneinfo import ZoneInfo
        return dt.datetime.now(ZoneInfo('America/New_York'))
    except Exception:  # noqa: BLE001
        return dt.datetime.now(dt.timezone(dt.timedelta(hours=-5)))


def prompt_for(asof, items, c):
    lines = []
    for sid in items:
        t = c['targets'][sid]
        lines.append(f'- series "{sid}" — {t["name"]}: {t["ask"]}. 받아 주는 출처 주소: {", ".join(t["hosts"])}')
    return (
        f"지금은 한국 시각 {now():%Y-%m-%d %H:%M}, 미국 동부 시각 {et_now():%Y-%m-%d %H:%M}이다 — 미국 {asof} 장은 이미 끝났다"
        f"(미 재무부 일별 수익률은 그날 장 마감 뒤 15:30~18:00 ET에 올라온다). 반드시 웹에서 직접 확인하고, 시각을 짐작해 '발표 전'이라고 하지 않는다.\n"
        f"미국 현지 날짜 {asof} 하루의 아래 지표 값을 공식·1차 출처에서 찾아라. 이 값들은 FRED에 하루 늦게 올라와 아침 판에 비어 있다.\n"
        + "\n".join(lines) + "\n\n"
        "지킬 것:\n"
        f"1. 반드시 {asof} 날짜 값만. 다른 날짜 값으로 대신하지 않는다. 그 날짜 값이 아직 발표 전이거나 받아 주는 출처에서 못 찾으면 value를 null로 두고 why에 까닭(예: '뉴욕 연은은 다음 영업일 09:00 ET에 발표')을 쓴다.\n"
        "2. value는 출처에 적힌 숫자 그대로(퍼센트 단위 숫자, 예 4.85 — 기호 없이). 반올림·어림·계산 금지.\n"
        "3. url은 그 숫자가 실제로 적힌 페이지 주소(받아 주는 출처 주소 안), quote는 그 페이지에서 날짜와 숫자가 함께 보이는 원문 한 줄(숫자를 그대로 포함).\n"
        "4. 기사·블로그·SNS에 옮겨 적힌 숫자는 쓰지 않는다.\n"
        "출력은 JSON 하나만:\n"
        '{"asof":"' + asof + '","items":[{"series":"fred:DGS10","date":"' + asof + '","value":4.85,"url":"https://…","quote":"원문 한 줄","why":""}]}'
    )


def cmd_make():
    c = cfg()
    asof = arg('--asof')
    publish = True
    if not asof:
        asof, publish = today_info()
    if not asof:
        print('기준일을 못 정함(today.py) — 할 일 없음')
        return 0
    if not publish and not arg('--asof'):
        print('오늘은 판 발행일이 아님 — 할 일 없음')
        return 0
    h = now().hour
    if not arg('--asof') and '--force' not in sys.argv and not (4 <= h < 9):
        print(f'아침 창(04~09시) 밖 {now():%H:%M} — 저녁에는 묻지 않음(미국 장이 아직 안 끝난 날짜를 묻게 됨)')
        return 0
    rid = req_id() + (('-' + arg('--tag')) if arg('--tag') else '')
    path = os.path.join(REQ, rid + '.json')
    if os.path.exists(path) and '--force' not in sys.argv:
        print(f'이미 냄: {rid}')
        return 0
    L = ledger_mod()
    since = (dt.date.fromisoformat(asof) - dt.timedelta(days=20)).isoformat()
    want = []
    for sid in c['targets']:
        if sid in c['disabled']:
            continue
        if L and has_date(ledger_rows(L, sid, since), asof):
            continue
        want.append(sid)
    st = load(STATE, {'days': {}})
    day = st['days'].setdefault(asof, {})
    day.update({'req': rid, 'asked': want, 'asked_at': now().isoformat(timespec='minutes'),
                'ledger': bool(L), 'collected': None})
    trim(st)
    save(STATE, st)
    if not want:
        print(f'{asof} 값이 장부에 모두 있음 — 제미나이에 묻지 않음')
        return 0
    req = {'id': rid, 'to': 'gemini', 'kind': 'web', 'want': 'json', 'timeout_min': 12, 'morning': True,
           'title': f'늦게 오는 지표 {asof} 값 — 공식 출처에서 찾기({len(want)}계열)',
           'use': 'core/tools/late_fill.py collect가 출처 주소·날짜·원문 속 숫자·전날 값과의 차를 확인한 줄만 서버 장부에 넣음(석스님 12/9 "못 찾는 건 제미나이한테")',
           'prompt': prompt_for(asof, want, c)}
    save(path, req)
    print(f'일감 냄: {rid} — {", ".join(want)} (장부 {"있음" if L else "없음 — 모두 물음"})')
    return 0


# ── collect ──
def host_ok(url, hosts):
    try:
        h = (urllib.parse.urlparse(url).hostname or '').lower()
    except ValueError:
        return ''
    for x in hosts:
        if h == x or h.endswith('.' + x):
            return h
    return ''


def num_in_quote(v, quote):
    """원문 한 줄에 그 숫자가 그대로 있나(4.85 · 4.850 · 485bp 꼴)."""
    q = quote.replace(',', '')
    nums = [float(x) for x in re.findall(r'-?\d+(?:\.\d+)?', q)]
    return any(abs(n - v) < 1e-9 or abs(n - v * 100) < 1e-6 for n in nums)


def check_item(it, asof, c, L):
    """→ (상태, 값 또는 None, 까닭, host)"""
    sid = str(it.get('series') or '')
    t = c['targets'].get(sid)
    if not t or sid in c['disabled']:
        return '거절', None, '대상 아님·꺼진 계열', ''
    if str(it.get('date') or '')[:10] != asof:
        return '거절', None, f'날짜 다름({it.get("date")})', ''
    v = it.get('value')
    if v is None:
        return '없음', None, str(it.get('why') or '제미나이: 못 찾음·발표 전')[:160], ''
    try:
        v = float(str(v).replace('%', '').strip())
    except ValueError:
        return '거절', None, f'숫자 아님({v})', ''
    h = host_ok(str(it.get('url') or ''), t['hosts'])
    if not h:
        return '거절', None, f'받아 주는 출처 밖({str(it.get("url"))[:80]})', ''
    if not num_in_quote(v, str(it.get('quote') or '')):
        return '거절', None, '원문 한 줄에 그 숫자 없음', h
    since = (dt.date.fromisoformat(asof) - dt.timedelta(days=20)).isoformat()
    prev = last_before(ledger_rows(L, sid, since), asof) if L else None
    if prev and abs(v - prev[1]) > float(t.get('max_jump', 0.3)):
        return '보류', v, f'전날 값({prev[0]} {prev[1]})과 차이 {abs(v - prev[1]):.2f} > {t.get("max_jump")}', h
    return '확인', v, '', h


def out_file(rid):
    p = os.path.join(OUT, rid + '.gemini.json')
    return p if os.path.exists(p) else None


def pending(st):
    """(asof, rid, out 경로) — 물었고 결과가 왔는데 아직 안 넣은 것."""
    for a, d in sorted(st.get('days', {}).items()):
        rid = d.get('req')
        if rid and d.get('asked') and not d.get('collected'):
            p = out_file(rid)
            if p:
                yield a, rid, p


def cmd_collect():
    st = load(STATE, {'days': {}})
    todo = list(pending(st))
    if '--check' in sys.argv:  # 실행기 skip_if: 할 일 없으면 0
        return 0 if not todo else 1
    if not todo:
        print('할 일 없음(물은 일감의 결과가 아직 없거나 이미 넣음)')
        return 0
    for asof, rid, p in todo:
        collect_one(st, asof, rid, p)
    return 0


def collect_one(st, asof, rid, p):
    c = cfg()
    res = load(p, {}).get('result')
    if isinstance(res, str):
        try:
            res = json.loads(res)
        except ValueError:
            res = {}
    items = (res or {}).get('items') or []
    L = ledger_mod()
    got, rows = {}, {}
    for it in items:
        if not isinstance(it, dict):
            continue
        sid = str(it.get('series') or '')
        status, v, why, h = check_item(it, asof, c, L)
        rec = {'status': status, 'value': v, 'why': why, 'host': h, 'url': it.get('url'), 'quote': str(it.get('quote') or '')[:200]}
        if status == '확인':
            rows[sid] = v
        got[sid] = rec
    for sid, d in c['derived'].items():
        a, b = d['from']
        if a in rows and b in rows and d.get('how') == 'a-b' and sid not in c['disabled']:
            rows[sid] = round(rows[a] - rows[b], 2)
            got[sid] = {'status': '확인', 'value': rows[sid], 'why': f'코드 계산 {a} − {b}', 'host': 'calc', 'url': None, 'quote': ''}
    known = now().isoformat(timespec='seconds')
    since = (dt.date.fromisoformat(asof) - dt.timedelta(days=20)).isoformat()
    for sid, v in rows.items():
        rec = got[sid]
        if not L:
            rec['status'] = '보류'
            rec['why'] = (rec['why'] + ' · ' if rec['why'] else '') + '장부 없는 자리(서버 밖)'
            continue
        if has_date(ledger_rows(L, sid, since), asof):
            rec['status'] = '이미 있음'
            continue
        try:
            n = L.put_series(sid, [{'date': asof, 'value': v, 'known_at': known, 'src': 'gemini:' + rec['host']}])
            rec['status'] = '넣음' if n else '이미 있음'
        except Exception as e:  # noqa: BLE001
            rec['status'] = '보류'
            rec['why'] = f'장부 쓰기 실패 {type(e).__name__}'
    for sid in st['days'][asof].get('asked', []):
        got.setdefault(sid, {'status': '없음', 'value': None, 'why': '제미나이 답에 없음', 'host': '', 'url': None, 'quote': ''})
    st['days'][asof].update({'collected': known, 'items': got, 'route': load(p, {}).get('route')})
    trim(st)
    save(STATE, st)
    s = {}
    for r in got.values():
        s[r['status']] = s.get(r['status'], 0) + 1
    print(f'{asof} 늦은 지표 메우기: ' + ' · '.join(f'{k} {v}' for k, v in s.items()))
    for sid, r in got.items():
        print(f'  {sid}: {r["status"]} {r["value"] if r["value"] is not None else ""} {r["why"]}')
    return 0


# ── 미 재무부 일별 수익률 CSV 직접(코드, 레이어 ①) ──
TREASURY_URL = ('https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/'
                '{y}/all?type=daily_treasury_yield_curve&field_tdr_date_value={y}&page&_format=csv')
TREASURY_COLS = {'fred:DGS10': '10 Yr', 'fred:DGS2': '2 Yr', 'fred:DGS3MO': '3 Mo'}


def treasury_rows(text):
    """CSV 글 → {계열: {날짜: 값}}"""
    import csv
    import io
    out = {}
    for r in csv.DictReader(io.StringIO(text)):
        d = _day((r.get('Date') or '').strip())
        m = re.match(r'(\d{1,2})/(\d{1,2})/(\d{4})', (r.get('Date') or '').strip())
        if m:
            d = f'{m.group(3)}-{int(m.group(1)):02d}-{int(m.group(2)):02d}'
        if not d:
            continue
        for sid, col in TREASURY_COLS.items():
            try:
                out.setdefault(sid, {})[d] = float(r.get(col))
            except (TypeError, ValueError):
                pass
    return out


def cmd_treasury():
    """재무부 공식 CSV에서 10년물·2년물·3개월물을 받아 장부에 없는 날짜만 넣음(같은 원천인 FRED DGS*는 하루 늦게 옴)."""
    y = now().year
    vals = {}
    for yy in sorted({y, (now() - dt.timedelta(days=10)).year}):
        try:
            req = urllib.request.Request(TREASURY_URL.format(y=yy), headers={'User-Agent': 'seoks-late-fill'})
            with urllib.request.urlopen(req, timeout=30) as r:
                for k, v in treasury_rows(r.read().decode('utf-8', 'replace')).items():
                    vals.setdefault(k, {}).update(v)
        except OSError as e:
            print(f'재무부 {yy} 받기 실패: {type(e).__name__}')
    if not vals:
        return 0
    rep = put_values(vals, 'home.treasury.gov', '미 재무부 Daily Treasury Par Yield Curve(코드 직접)')
    print('재무부 일별 수익률:', json.dumps(rep, ensure_ascii=False))
    return 0


def put_values(vals, host, why, days=7):
    """{계열: {날짜: 값}} → 장부에 없는 날짜만(전날 값과의 차 확인) + 차이 계열 계산 + 기록."""
    c = cfg()
    L = ledger_mod()
    rep = {'found': {k: max(v) for k, v in vals.items() if v}, 'put': [], 'hold': [], 'ledger': bool(L)}
    cut = (now().date() - dt.timedelta(days=days)).isoformat()
    st = load(STATE, {'days': {}})
    known = now().isoformat(timespec='seconds')
    put = {}
    for sid, by in vals.items():
        t = c['targets'].get(sid)
        if not t or sid in c['disabled']:
            continue
        rows_l = ledger_rows(L, sid, cut) if L else []
        for d, v in sorted(by.items()):
            if d < cut or (L and has_date(rows_l, d)):
                continue
            prev = last_before(rows_l, d)
            rec = {'value': v, 'host': host, 'url': None, 'quote': '', 'why': why}
            if prev and abs(v - prev[1]) > float(t.get('max_jump', 0.3)):
                rec.update(status='보류', why=f'전날 값({prev[0]} {prev[1]})과 차이 {abs(v - prev[1]):.2f} > {t.get("max_jump")}')
                rep['hold'].append(f'{sid} {d}')
            elif not L:
                rec.update(status='보류', why='장부 없는 자리(서버 밖)')
            else:
                try:
                    n = L.put_series(sid, [{'date': d, 'value': v, 'known_at': known, 'src': host}])
                    rec['status'] = '넣음' if n else '이미 있음'
                    if n:
                        rep['put'].append(f'{sid} {d} {v}')
                        put.setdefault(d, {})[sid] = v
                        rows_l = rows_l + [{'date': d, 'value': v}]
                except Exception as e:  # noqa: BLE001
                    rec.update(status='보류', why=f'장부 쓰기 실패 {type(e).__name__}')
            day = st['days'].setdefault(d, {})
            cur = (day.setdefault('items', {})).get(sid)
            if not cur or cur.get('status') not in ('넣음', '이미 있음'):
                day['items'][sid] = rec
    for d, got in put.items():  # 차이 계열(10년−2년 등)은 코드 계산
        for sid, dv in c['derived'].items():
            a, b = dv['from']
            if a in got and b in got and sid not in c['disabled'] and not has_date(ledger_rows(L, sid, cut), d):
                v = round(got[a] - got[b], 2)
                try:
                    if L.put_series(sid, [{'date': d, 'value': v, 'known_at': known, 'src': 'calc:' + a + '-' + b}]):
                        rep['put'].append(f'{sid} {d} {v}')
                        st['days'][d]['items'][sid] = {'status': '넣음', 'value': v, 'host': 'calc', 'why': f'코드 계산 {a} − {b}'}
                except Exception:  # noqa: BLE001
                    pass
    trim(st)
    save(STATE, st)
    return rep


# ── 제미나이 06:13 정기 보고 시트 → 장부 (sheet_sync.py가 부름) ──
SHEET_COLS = {  # 머리글 낱말(모두 들어 있어야 함, 소문자)
    'fred:DGS10': (['10년물', '수익률'], ['국채', '수익률', '기준일']),
    'fred:DGS2': (['2년물', '수익률'], ['국채', '수익률', '기준일']),
    'fred:DGS3MO': (['3개월물', '수익률'], ['국채', '수익률', '기준일']),
    'fred:DFF': (['연방기금'], ['effr', '기준일']),
    'fred:BAMLH0A0HYM2': (['하이일드', 'oas'], ['하이일드', '기준일']),
}


def _col(low, words, ban=('기준일',)):
    for i, h in enumerate(low):
        if all(w in h for w in words) and not any(b in h for b in ban if b not in words):
            return i
    return None


def _day(x):
    s = str(x or '').strip().replace('/', '-').replace('.', '-')
    m = re.match(r'(\d{4})-(\d{1,2})-(\d{1,2})', s)
    if m:
        return f'{int(m.group(1)):04d}-{int(m.group(2)):02d}-{int(m.group(3)):02d}'
    try:  # 엑셀 날짜 일련번호
        n = float(s)
        if 40000 < n < 60000:
            return (dt.date(1899, 12, 30) + dt.timedelta(days=int(n))).isoformat()
    except ValueError:
        pass
    return None


def _pct(x):
    s = str(x if x is not None else '').replace('%', '').replace(',', '').strip()
    if not s:
        return None
    try:
        v = float(s)
    except ValueError:
        return None
    return round(v * 100, 4) if 0 < abs(v) < 0.2 else v   # 퍼센트 서식(0.0485) → 4.85


def sheet_values(rows):
    """시트 줄 → {계열: {기준일: 값}} (같은 기준일은 아래 줄이 이김)."""
    if not rows:
        return {}
    low = [str(h or '').lower() for h in rows[0]]
    out = {}
    for sid, (vw, dw) in SHEET_COLS.items():
        vi, di = _col(low, vw), _col(low, dw, ban=())
        if vi is None or di is None:
            continue
        for r in rows[1:]:
            v = _pct(r[vi]) if vi < len(r) else None
            d = _day(r[di]) if di < len(r) else None
            if v is not None and d:
                out.setdefault(sid, {})[d] = v
    return out


def ingest_sheet(rows, days=7):
    """sheet_sync.py가 부름: 제미나이 시트의 늦은 지표를 장부에 없는 날짜만 넣음(전날 값과의 차 max_jump 확인). → 요약 dict"""
    vals = sheet_values(rows)
    if not vals:
        return {'found': {}, 'put': [], 'hold': []}
    return put_values(vals, 'gemini-sheet', '제미나이 06:13 정기 보고 시트', days)


# ── verify ──
def fred_value(sid, date):
    """FRED 공개 CSV(키 없음)에서 그날 값. 없으면 None."""
    code = sid.split(':', 1)[1]
    url = f'https://fred.stlouisfed.org/graph/fredgraph.csv?id={code}&cosd={date}&coed={date}'
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'seoks-late-fill'}), timeout=20) as r:
            txt = r.read().decode('utf-8', 'replace')
    except OSError:
        return None
    for line in txt.splitlines()[1:]:
        parts = line.split(',')
        if len(parts) >= 2 and parts[0] == date:
            try:
                return float(parts[1])
            except ValueError:
                return None
    return None


def letter(sid, asof, v, f, tol):
    os.makedirs(INBOX, exist_ok=True)
    p = os.path.join(INBOX, f'{now():%Y%m%d-%H%M}-늦은지표-어긋남.md')
    body = (f"# 늦은 지표 메우기 — {sid} 제미나이 값이 FRED와 어긋나 그 계열을 껐다\n\n"
            "- 보낸 곳: 서버 late-fill-verify\n- 받는 곳: hq\n- 급함: 다음 정기\n"
            f"- 할 일: {sid} {asof} 제미나이 값 {v} ↔ FRED {f} (허용 {tol}). 장부는 FRED 값으로 고쳤고 core/series/late_fill_targets.json disabled에 넣어 내일부터 묻지 않는다. 출처 규칙(hosts·ask)을 고쳐 다시 켤지 판단.\n"
            "- 읽을 파일: core/series/late_fill.json, core/ops/late_fill_check.jsonl, core/series/late_fill_targets.json\n"
            "- 마감: 없음\n- 회신 받을 곳: core/signal/hq/inbox/\n\n"
            "대안: ① 출처를 미 재무부·뉴욕 연은 페이지 하나로 좁혀 다시 켠다 ② 그 계열은 코드가 공식 파일(재무부 일별 수익률 XML 등)을 직접 받게 바꾼다 ③ 그대로 끄고 아침 판은 '지난 값' 표시로 둔다.\n")
    with open(p, 'w', encoding='utf-8') as fh:
        fh.write(body)
    return p


def cmd_verify():
    c = cfg()
    st = load(STATE, {'days': {}})
    L = ledger_mod()
    changed = False
    for asof, d in sorted(st['days'].items()):
        for sid, r in (d.get('items') or {}).items():
            if r.get('status') != '넣음' or r.get('fred') is not None or r.get('host') == 'calc':
                continue
            f = None if '--no-net' in sys.argv else fred_value(sid, asof)
            if f is None:
                continue
            t = c['targets'].get(sid, {})
            tol = float(t.get('tol', 0.015))
            ok = abs(f - float(r['value'])) <= tol + 1e-9
            r.update({'fred': f, 'match': ok, 'checked': now().isoformat(timespec='minutes')})
            changed = True
            os.makedirs(os.path.dirname(CHECKLOG), exist_ok=True)
            with open(CHECKLOG, 'a', encoding='utf-8') as fh:
                fh.write(json.dumps({'at': r['checked'], 'asof': asof, 'series': sid, 'gemini': r['value'], 'fred': f,
                                     'match': ok, 'host': r.get('host')}, ensure_ascii=False) + '\n')
            if not ok:
                if L:
                    try:
                        L.put_series(sid, [{'date': asof, 'value': f, 'known_at': now().isoformat(timespec='seconds'), 'src': 'fred'}])
                    except Exception:  # noqa: BLE001
                        pass
                c['disabled'][sid] = f'{asof} 제미나이 {r["value"]} ↔ FRED {f} — {now():%Y-%m-%d} 자동으로 끔'
                save(TARGETS, c)
                print('편지:', letter(sid, asof, r['value'], f, tol))
            print(f'{asof} {sid}: 제미나이 {r["value"]} ↔ FRED {f} → {"맞음" if ok else "어긋남(끔)"}')
    if changed:
        save(STATE, st)
    else:
        print('대조할 줄 없음(FRED 아직 또는 넣은 값 없음)')
    return 0


def trim(st):
    days = sorted(st.get('days', {}))
    for d in days[:-KEEP_DAYS]:
        st['days'].pop(d, None)
    st['updated'] = now().isoformat(timespec='minutes')
    st['_설명'] = '늦게 오는 지표 메우기 기록(core/tools/late_fill.py) — 판 기준일마다 물은 계열·제미나이 답의 확인 결과(넣음·보류·거절·없음)·저녁 FRED 대조'


def selftest():
    c = {'targets': {'fred:DGS10': {'name': 'x', 'ask': 'x', 'hosts': ['home.treasury.gov'], 'max_jump': 0.3, 'tol': 0.015}},
         'derived': {}, 'disabled': {}}
    ok = {'series': 'fred:DGS10', 'date': '2026-12-08', 'value': 5.01, 'url': 'https://home.treasury.gov/x',
          'quote': '12/08/2026 ... 10 Yr 5.01'}
    assert check_item(ok, '2026-12-08', c, None)[0] == '확인'
    assert check_item(dict(ok, url='https://cnbc.com/x'), '2026-12-08', c, None)[0] == '거절'
    assert check_item(dict(ok, quote='10 Yr 5.00'), '2026-12-08', c, None)[0] == '거절'
    assert check_item(dict(ok, date='2026-12-07'), '2026-12-08', c, None)[0] == '거절'
    assert check_item(dict(ok, value=None, why='발표 전'), '2026-12-08', c, None)[0] == '없음'
    assert num_in_quote(3.63, 'HY OAS 363 bp') and num_in_quote(4.85, '4.850%')
    tv = treasury_rows('Date,"3 Mo","2 Yr","10 Yr"\n12/08/2026,4.37,4.83,5.01\n')
    assert tv['fred:DGS10']['2026-12-08'] == 5.01 and tv['fred:DGS3MO']['2026-12-08'] == 4.37
    print('selftest ok')
    return 0


if __name__ == '__main__':
    sub = sys.argv[1] if len(sys.argv) > 1 else ''
    fn = {'make': cmd_make, 'collect': cmd_collect, 'verify': cmd_verify, 'treasury': cmd_treasury, 'selftest': selftest}.get(sub)
    if not fn:
        print(__doc__)
        sys.exit(2)
    sys.exit(fn())
