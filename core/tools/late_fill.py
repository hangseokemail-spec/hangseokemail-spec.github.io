"""늦게 오는 지표 메우기 — 아침 판 기준일 값이 장부에 아직 없으면 코드·제미나이가 공식 출처에서 찾아 아침 수치 수집 때 같이 올린다.

석스님 2026-12-09: "너가 못 찾는건 제미나이한테 주고 매일 아침 수치 정기적으로 올릴 때 같이 올리라고 해서 넣어"
(12/9 판: 12/8 미국 하이일드 스프레드·10년물·2년물·실효금리가 FRED에 하루 늦게 올라 아침 판에 '지난 값'으로 남음.)

레이어(서버 작업 core/runner/jobs.json — 표준 라이브러리, 토큰 0. 규칙 core/data/FRESH.md 브리프 표):
  06:05 feed-macro(FRED 수집)
  06:13 제미나이 정기 보고 시트 P~W 칸 → gemini-sheet-sync가 ingest_sheet로 장부에(①)
  06:30 late-fill-make: verify(지난날 대조) → treasury(재무부 공식 CSV 직접, ①) → make(그래도 빈 계열만 제미나이 일감, ②)
  agent-tasks 뒤 late-fill-collect: 출처 주소·날짜·원문 한 줄 속 날짜·숫자·전날 값과의 차를 코드가 확인한 줄만 장부에
  18:45·23:50 late-fill-verify: 넣은 값 ↔ FRED 원본(허용 차 넘으면 장부를 FRED로 고치고 그 계열 끔 + 전략실 편지)
장부에는 '그 날짜가 없을 때만' 넣는다(src gemini-sheet·home.treasury.gov·gemini:<주소>). 저녁 FRED가 다른 값이면 장부가 rev+1로 FRED를 쓴다.
10년−2년·10년−3개월은 장부에 두 값이 다 있으면 코드가 계산(derive).
기록 core/series/late_fill.json · 대조 장부 core/ops/late_fill_check.jsonl · 대상·출처 규칙 core/series/late_fill_targets.json

  python3 core/tools/late_fill.py treasury
  python3 core/tools/late_fill.py fred          (FRED 원본 최근 14일 — 올라오는 대로, 2시간마다 late-fill-fresh)
  python3 core/tools/late_fill.py make [--asof YYYY-MM-DD] [--force] [--tag r2]
  python3 core/tools/late_fill.py collect [--check] [--force]
  python3 core/tools/late_fill.py verify [--no-net]
  python3 core/tools/late_fill.py selftest
(12/9 두 번째 시각 GPT 검토 반영: 단위·날짜·NaN 검사, 원문 속 날짜 확인, 결과·장부 실패는 다시 시도, 기록 합치기,
 차이 계열은 장부 기준, 주소 정리, 대조 요청 수 상한, 편지 이름에 계열.)
"""
import datetime as dt
import json
import math
import os
import re
import subprocess
import sys
import tempfile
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
DONE = ('넣음', '이미 있음')


def now():
    return dt.datetime.now(KST)


def et_now():
    try:
        from zoneinfo import ZoneInfo
        return dt.datetime.now(ZoneInfo('America/New_York'))
    except Exception:  # noqa: BLE001
        return dt.datetime.now(dt.timezone(dt.timedelta(hours=-5)))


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
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(p), prefix='.lf-', suffix='.tmp')
    with os.fdopen(fd, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write('\n')
    os.replace(tmp, p)


def cfg():
    c = load(TARGETS, {})
    for k in ('targets', 'derived', 'disabled'):
        c.setdefault(k, {})
    return c


def state():
    st = load(STATE, {})
    st.setdefault('days', {})
    return st


def trim(st):
    for d in sorted(st.get('days', {}))[:-KEEP_DAYS]:
        st['days'].pop(d, None)
    st['updated'] = now().isoformat(timespec='minutes')
    st['_설명'] = '늦게 오는 지표 메우기 기록(core/tools/late_fill.py) — 판 기준일마다 물은 계열·받은 값의 확인 결과(넣음·보류·거절·없음)·저녁 FRED 대조'


def save_if_changed(st, before):
    """기록(days)이 바뀌었을 때만 저장 — 같은 값이면 파일·커밋을 건드리지 않음."""
    trim(st)
    if json.dumps(st.get('days'), sort_keys=True, ensure_ascii=False) != before:
        save(STATE, st)
        return True
    return False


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


# ── 장부 ──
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


def fnum(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def last_before(rows, date):
    best = None
    for r in rows:
        d, v = str(r.get('date') or ''), fnum(r.get('value'))
        if v is not None and d < date and (best is None or d > best[0]):
            best = (d, v)
    return best


def value_on(rows, date):
    for r in rows:
        if str(r.get('date') or '') == date:
            return fnum(r.get('value'))
    return None


def has_date(rows, date):
    return value_on(rows, date) is not None


def valid_day(s):
    """YYYY-MM-DD이고 실제 날짜이며 오늘(KST)보다 늦지 않음 → 문자열, 아니면 None."""
    try:
        d = dt.date.fromisoformat(str(s)[:10])
    except ValueError:
        return None
    return d.isoformat() if d <= now().date() else None


def put_one(L, st, sid, d, v, host, why, extra=None):
    """장부에 그 날짜가 없을 때만 넣음(전날 값과의 차 확인) + 기록 합치기. → 상태"""
    c = cfg()
    t = c['targets'].get(sid)
    rec = {'value': v, 'host': host, 'why': why, 'at': now().isoformat(timespec='minutes')}
    rec.update(extra or {})
    since = (dt.date.fromisoformat(d) - dt.timedelta(days=20)).isoformat()
    rows = ledger_rows(L, sid, since)
    day = st['days'].setdefault(d, {})
    items = day.setdefault('items', {})
    cur = items.get(sid) or {}
    if cur.get('status') in DONE:
        return '이미 있음'   # 이미 넣은 기록(대조 대상)은 지우지 않고 둠
    if not t or sid in c['disabled']:
        rec.update(status='거절', why='대상 아님·꺼진 계열')
    elif not L:
        rec.update(status='보류', why='장부 없는 자리(서버 밖) — 다시 시도')
    elif has_date(rows, d):
        rec.update(status='이미 있음', value=value_on(rows, d), why='장부에 이미 있음(FRED 등)')
    else:
        prev = last_before(rows, d)
        if prev and abs(v - prev[1]) > float(t.get('max_jump', 0.3)):
            rec.update(status='보류', why=f'전날 값({prev[0]} {prev[1]})과 차이 {abs(v - prev[1]):.2f} > {t.get("max_jump")}')
        else:
            try:
                n = L.put_series(sid, [{'date': d, 'value': v, 'known_at': now().isoformat(timespec='seconds'), 'src': host}])
                rec['status'] = '넣음' if n else '이미 있음'
            except Exception as e:  # noqa: BLE001
                rec.update(status='보류', why=f'장부 쓰기 실패 {type(e).__name__} — 다시 시도')
    items[sid] = rec
    return rec['status']


def derive(L, st, dates):
    """차이 계열(10년−2년 등): 장부에 두 입력이 다 있고 결과가 없으면 코드가 계산해 넣음."""
    if not L:
        return []
    c, out = cfg(), []
    for d in sorted(set(dates)):
        since = (dt.date.fromisoformat(d) - dt.timedelta(days=5)).isoformat()
        for sid, dv in c['derived'].items():
            if sid in c['disabled'] or dv.get('how') != 'a-b':
                continue
            a, b = (value_on(ledger_rows(L, x, since), d) for x in dv['from'])
            if a is None or b is None or has_date(ledger_rows(L, sid, since), d):
                continue
            v = round(a - b, 2)
            try:
                if L.put_series(sid, [{'date': d, 'value': v, 'known_at': now().isoformat(timespec='seconds'),
                                       'src': 'calc:' + '-'.join(dv['from'])}]):
                    st['days'].setdefault(d, {}).setdefault('items', {})[sid] = {
                        'status': '넣음', 'value': v, 'host': 'calc', 'why': '코드 계산 ' + ' − '.join(dv['from'])}
                    out.append(f'{sid} {d} {v}')
            except Exception:  # noqa: BLE001
                pass
    return out


def put_values(vals, host, why, days=7):
    """{계열: {날짜: 값}} → 장부에 없는 날짜만 + 차이 계열 + 기록. → 요약"""
    L = ledger_mod()
    st = state()
    before = json.dumps(st.get('days'), sort_keys=True, ensure_ascii=False)
    cut = (now().date() - dt.timedelta(days=days)).isoformat()
    rep = {'found': {k: max(v) for k, v in vals.items() if v}, 'put': [], 'hold': [], 'ledger': bool(L)}
    touched = []
    for sid, by in vals.items():
        for d, v in sorted(by.items()):
            if d < cut:
                continue
            s = put_one(L, st, sid, d, v, host, why)
            if s == '넣음':
                rep['put'].append(f'{sid} {d} {v}')
                touched.append(d)
            elif s == '보류':
                rep['hold'].append(f'{sid} {d}')
    rep['put'] += derive(L, st, touched + list(rep['found'].values()))
    save_if_changed(st, before)
    return rep


# ── 미 재무부 일별 수익률 CSV 직접(코드, 레이어 ①) ──
TREASURY_URL = ('https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/'
                '{y}/all?type=daily_treasury_yield_curve&field_tdr_date_value={y}&page&_format=csv')
TREASURY_COLS = {'fred:DGS10': '10 Yr', 'fred:DGS2': '2 Yr', 'fred:DGS3MO': '3 Mo'}


def treasury_rows(text):
    import csv
    import io
    out = {}
    for r in csv.DictReader(io.StringIO(text)):
        m = re.match(r'(\d{1,2})/(\d{1,2})/(\d{4})$', (r.get('Date') or '').strip())
        d = valid_day(f'{m.group(3)}-{int(m.group(1)):02d}-{int(m.group(2)):02d}') if m else None
        if not d:
            continue
        for sid, col in TREASURY_COLS.items():
            v = fnum(r.get(col))
            if v is not None:
                out.setdefault(sid, {})[d] = v
    return out


def cmd_treasury():
    """재무부 공식 CSV(FRED DGS*와 같은 원천, FRED보다 하루 빠름)에서 10년물·2년물·3개월물 → 장부에 없는 날짜만."""
    vals = {}
    for yy in sorted({now().year, (now() - dt.timedelta(days=10)).year}):
        try:
            req = urllib.request.Request(TREASURY_URL.format(y=yy), headers={'User-Agent': 'seoks-late-fill'})
            with urllib.request.urlopen(req, timeout=30) as r:
                for k, v in treasury_rows(r.read().decode('utf-8', 'replace')).items():
                    vals.setdefault(k, {}).update(v)
        except OSError as e:
            print(f'재무부 {yy} 받기 실패: {type(e).__name__}')
    if vals:
        print('재무부 일별 수익률:', json.dumps(put_values(vals, 'home.treasury.gov', '미 재무부 Daily Treasury Par Yield Curve(코드 직접)'), ensure_ascii=False))
    return 0


# ── FRED 원본을 자주(레이어 ① 보강) ──
def cmd_fred():
    """대상·차이 계열의 FRED 공개 CSV(최근 14일)를 받아 장부에 그대로(같으면 건너뜀, 다르면 rev+1로 FRED가 이김).
    feed-macro(06:05·18:05)만으로는 다음 날 아침까지 비던 값(EFFR 23시 무렵·OAS·H.15 06:15 무렵)을 올라오는 대로 채운다."""
    c = cfg()
    L = ledger_mod()
    if not L:
        print('장부 없는 자리(서버 밖) — 할 일 없음')
        return 0
    d1 = now().date().isoformat()
    d0 = (now().date() - dt.timedelta(days=14)).isoformat()
    added = []
    for sid in list(c['targets']) + list(c['derived']):
        got, err = fred_range(sid, d0, d1, raw=True)
        if err:
            print(f'{sid}: FRED 받기 실패 {err}')
            continue
        rows = [{'date': d, 'value': v, 'known_at': now().isoformat(timespec='seconds'), 'src': 'fred'}
                for d, v in sorted(got.items())]
        try:
            n = L.put_series(sid, rows)
        except Exception as e:  # noqa: BLE001
            print(f'{sid}: 장부 쓰기 실패 {type(e).__name__}')
            continue
        if n:
            added.append(f'{sid} +{n}(마지막 {max(got)})')
    print('FRED 원본:', ', '.join(added) if added else '새 값 없음')
    return 0


# ── 제미나이 06:13 정기 보고 시트 → 장부 (core/data/sheet_sync.py가 부름) ──
SHEET_COLS = {  # 값 칸 낱말, 기준일 칸 낱말(소문자, 모두 들어 있어야 함). 국채 셋은 기준일 칸 하나를 함께 씀(시트 계약 — 출처 탭 14행)
    'fred:DGS10': (['10년물', '수익률'], ['국채', '수익률', '기준일']),
    'fred:DGS2': (['2년물', '수익률'], ['국채', '수익률', '기준일']),
    'fred:DGS3MO': (['3개월물', '수익률'], ['국채', '수익률', '기준일']),
    'fred:DFF': (['연방기금'], ['effr', '기준일']),
    'fred:BAMLH0A0HYM2': (['하이일드', 'oas'], ['하이일드', '기준일']),
}


def _cols(low, words, ban):
    return [i for i, h in enumerate(low) if all(w in h for w in words) and not any(b in h for b in ban)]


def _sheet_day(x):
    s = str(x or '').strip().replace('/', '-').replace('.', '-')
    m = re.match(r'(\d{4})-(\d{1,2})-(\d{1,2})', s)
    if m:
        return valid_day(f'{int(m.group(1)):04d}-{int(m.group(2)):02d}-{int(m.group(3)):02d}')
    n = fnum(s)
    if n is not None and 40000 < n < 60000:   # 엑셀 날짜 일련번호
        return valid_day((dt.date(1899, 12, 30) + dt.timedelta(days=int(n))).isoformat())
    return None


def _sheet_pct(x):
    """'4.85'·'4.85%' → 4.85. 퍼센트 서식 셀(xlsx에 0.0485로 옴, % 글자 없음·소수 셋째 자리 넘음)만 ×100."""
    s = str(x if x is not None else '').replace(',', '').strip()
    if not s:
        return None
    pct = s.endswith('%')
    v = fnum(s.rstrip('%').strip())
    if v is None:
        return None
    if not pct and 0 < abs(v) < 0.2 and len(s.split('.')[-1]) > 2:
        v = round(v * 100, 4)
    return v


def sheet_values(rows):
    """시트 줄 → ({계열: {기준일: 값}}, 막힌 칸 메모). 같은 기준일은 아래 줄이 이김."""
    if not rows:
        return {}, []
    low = [str(h or '').lower() for h in rows[0]]
    out, notes = {}, []
    for sid, (vw, dw) in SHEET_COLS.items():
        vc, dc = _cols(low, vw, ['기준일']), _cols(low, dw, [])
        if not vc or not dc:
            continue
        if len(vc) > 1 or len(dc) > 1:
            notes.append(f'{sid}: 머리글 후보가 여럿(값 {len(vc)}·기준일 {len(dc)}) — 보류')
            continue
        vi, di = vc[0], dc[0]
        for r in rows[1:]:
            v = _sheet_pct(r[vi]) if vi < len(r) else None
            d = _sheet_day(r[di]) if di < len(r) else None
            if v is not None and d:
                out.setdefault(sid, {})[d] = v
    return out, notes


def ingest_sheet(rows, days=7):
    """sheet_sync.py가 부름: 제미나이 시트의 늦은 지표를 장부에 없는 날짜만 넣음. → 요약 dict"""
    vals, notes = sheet_values(rows)
    if not vals:
        return {'found': {}, 'put': [], 'hold': [], 'notes': notes}
    rep = put_values(vals, 'gemini-sheet', '제미나이 06:13 정기 보고 시트', days)
    rep['notes'] = notes
    return rep


# ── make: 그래도 빈 계열만 제미나이(agy) 일감 ──
def req_id(day=None):
    return (day or now().strftime('%Y%m%d')) + '-gem-late-fill'


def prompt_for(asof, items, c):
    lines = [f'- series "{sid}" — {c["targets"][sid]["name"]}: {c["targets"][sid]["ask"]}. 받아 주는 출처 주소: {", ".join(c["targets"][sid]["hosts"])}'
             for sid in items]
    return (
        f"지금은 한국 시각 {now():%Y-%m-%d %H:%M}, 미국 동부 시각 {et_now():%Y-%m-%d %H:%M}이다 — 미국 {asof} 장은 이미 끝났다"
        f"(미 재무부 일별 수익률은 그날 장 마감 뒤 15:30~18:00 ET에 올라온다). 반드시 웹에서 직접 확인하고, 시각을 짐작해 '발표 전'이라고 하지 않는다.\n"
        f"미국 현지 날짜 {asof} 하루의 아래 지표 값을 공식·1차 출처에서 찾아라. 이 값들은 FRED에 하루 늦게 올라와 아침 판에 비어 있다.\n"
        + "\n".join(lines) + "\n\n"
        "지킬 것:\n"
        f"1. 반드시 {asof} 날짜 값만. 다른 날짜 값으로 대신하지 않는다. 아직 발표 전이거나 받아 주는 출처에서 못 찾으면 value를 null로 두고 why에 까닭(예: '뉴욕 연은은 다음 영업일 09:00 ET에 발표')을 쓴다.\n"
        "2. value는 출처에 적힌 숫자 그대로(퍼센트 단위 숫자, 예 4.85 — 기호 없이). 반올림·어림·계산 금지.\n"
        "3. url은 그 숫자가 실제로 적힌 페이지 주소(받아 주는 출처 주소 안), quote는 그 페이지에서 그 날짜와 숫자가 함께 보이는 원문 한 줄(날짜·숫자를 그대로 포함).\n"
        "4. 기사·블로그·SNS에 옮겨 적힌 숫자는 쓰지 않는다.\n"
        "출력은 JSON 하나만:\n"
        '{"asof":"' + asof + '","items":[{"series":"fred:DGS10","date":"' + asof + '","value":4.85,"url":"https://…","quote":"원문 한 줄","why":""}]}'
    )


def cmd_make():
    c = cfg()
    asof, publish = arg('--asof'), True
    if not asof:
        asof, publish = today_info()
    if not asof:
        print('기준일을 못 정함(today.py) — 할 일 없음')
        return 0
    if not publish and not arg('--asof'):
        print('오늘은 판 발행일이 아님 — 할 일 없음')
        return 0
    if not arg('--asof') and '--force' not in sys.argv and not (4 <= now().hour < 9):
        print(f'아침 창(04~09시) 밖 {now():%H:%M} — 묻지 않음(미국 장이 아직 안 끝난 날짜를 묻게 됨)')
        return 0
    rid = req_id() + (('-' + arg('--tag')) if arg('--tag') else '')
    path = os.path.join(REQ, rid + '.json')
    if os.path.exists(path) and '--force' not in sys.argv:
        print(f'이미 냄: {rid}')
        return 0
    L = ledger_mod()
    since = (dt.date.fromisoformat(asof) - dt.timedelta(days=20)).isoformat()
    want = [sid for sid in c['targets'] if sid not in c['disabled'] and not (L and has_date(ledger_rows(L, sid, since), asof))]
    st = state()
    st['days'].setdefault(asof, {}).update({'req': rid, 'asked': want, 'asked_at': now().isoformat(timespec='minutes'),
                                            'ledger': bool(L), 'collected': None, 'tries': 0})
    trim(st)
    save(STATE, st)
    if not want:
        print(f'{asof} 값이 장부에 모두 있음 — 제미나이에 묻지 않음')
        return 0
    save(path, {'id': rid, 'to': 'gemini', 'kind': 'web', 'want': 'json', 'timeout_min': 12, 'morning': True,
                'title': f'늦게 오는 지표 {asof} 값 — 공식 출처에서 찾기({len(want)}계열)',
                'use': 'core/tools/late_fill.py collect가 출처 주소·날짜·원문 속 날짜와 숫자·전날 값과의 차를 확인한 줄만 서버 장부에 넣음(석스님 12/9 "못 찾는 건 제미나이한테")',
                'prompt': prompt_for(asof, want, c)})
    print(f'일감 냄: {rid} — {", ".join(want)} (장부 {"있음" if L else "없음 — 모두 물음"})')
    return 0


# ── collect ──
def host_ok(url, hosts):
    try:
        u = urllib.parse.urlparse(url)
    except ValueError:
        return ''
    h = (u.hostname or '').lower()
    if u.scheme != 'https' or u.username or u.password:
        return ''
    return h if any(h == x or h.endswith('.' + x) for x in hosts) else ''


def clean_url(url):
    try:
        u = urllib.parse.urlparse(str(url or ''))
        return urllib.parse.urlunparse((u.scheme, u.hostname or '', u.path, '', '', ''))[:200]
    except ValueError:
        return ''


def num_in_quote(v, quote):
    """원문 한 줄에 그 숫자가 그대로 있나. bp로 적힌 원문(예 '363 bp')만 ×100 허용."""
    q = quote.replace(',', '')
    for m in re.finditer(r'(?<![\d/.-])(-?\d+(?:\.\d+)?)(\s*(?:bp|bps|basis))?', q, re.I):
        n = fnum(m.group(1))
        if n is None:
            continue
        if abs(n - v) < 1e-9 or (m.group(2) and abs(n - v * 100) < 1e-6):
            return True
    return False


def date_in_quote(d, quote):
    """원문 한 줄에 그 날짜가 있나(2026-12-08 · 12/08/2026 · 12/8/2026 · Dec 8, 2026 · December 8)."""
    y, m, dd = d.split('-')
    mi, di = int(m), int(dd)
    mon = dt.date(int(y), mi, 1).strftime('%b').lower()
    q = quote.lower()
    pats = [d, f'{mi:02d}/{di:02d}/{y}', f'{mi}/{di}/{y}', f'{y}/{mi:02d}/{di:02d}', f'{mon} {di}', f'{mon}. {di}',
            dt.date(int(y), mi, 1).strftime('%B').lower() + f' {di}', f'{y}년 {mi}월 {di}일']
    return any(p in q for p in pats)


def check_item(it, asof, c):
    """→ (상태, 값 또는 None, 까닭, host)"""
    sid = str(it.get('series') or '')
    t = c['targets'].get(sid)
    if not t or sid in c['disabled']:
        return '거절', None, '대상 아님·꺼진 계열', ''
    if str(it.get('date') or '')[:10] != asof:
        return '거절', None, '날짜 다름', ''
    if it.get('value') is None:
        return '없음', None, re.sub(r'https?://\S+', '', str(it.get('why') or '제미나이: 못 찾음·발표 전'))[:160], ''
    v = fnum(str(it.get('value')).replace('%', '').strip())
    if v is None:
        return '거절', None, '숫자 아님', ''
    h = host_ok(str(it.get('url') or ''), t['hosts'])
    if not h:
        return '거절', None, '받아 주는 출처 밖(https·주소 규칙)', ''
    quote = str(it.get('quote') or '')
    if not num_in_quote(v, quote):
        return '거절', None, '원문 한 줄에 그 숫자 없음', h
    if not date_in_quote(asof, quote):
        return '거절', None, '원문 한 줄에 그 날짜 없음', h
    return '확인', v, '', h


def out_file(rid):
    p = os.path.join(OUT, rid + '.gemini.json')
    return p if os.path.exists(p) else None


def pending(st):
    for a, d in sorted(st.get('days', {}).items()):
        rid = d.get('req')
        if rid and d.get('asked') and not d.get('collected') and int(d.get('tries') or 0) < 6:
            p = out_file(rid)
            if p:
                yield a, rid, p


def collect_one(st, asof, rid, p, L):
    c = cfg()
    day = st['days'][asof]
    meta = load(p, None)
    res = (meta or {}).get('result')
    if isinstance(res, str):
        try:
            res = json.loads(res)
        except ValueError:
            res = None
    items = res.get('items') if isinstance(res, dict) else None
    day['tries'] = int(day.get('tries') or 0) + 1
    if not isinstance(items, list):
        day['last_error'] = '결과 모양 이상(result.items 없음) — 다시 시도'
        print(f'{asof}: {day["last_error"]}')
        return
    seen, retry = set(), False
    for it in items:
        if not isinstance(it, dict):
            continue
        sid = str(it.get('series') or '')
        seen.add(sid)
        status, v, why, h = check_item(it, asof, c)
        extra = {'url': clean_url(it.get('url')) if h else None, 'quote': str(it.get('quote') or '')[:200] if h else ''}
        if status == '확인':
            s = put_one(L, st, sid, asof, v, 'gemini:' + h, '제미나이(agy) 일감 ' + rid, extra)
            retry = retry or s == '보류' and '다시 시도' in str((day['items'].get(sid) or {}).get('why'))
        else:
            cur = day.setdefault('items', {}).get(sid) or {}
            if cur.get('status') not in DONE:
                day['items'][sid] = {'status': status, 'value': v, 'host': h, 'why': why, 'at': now().isoformat(timespec='minutes')}
    for sid in day.get('asked', []):
        if sid not in seen and (day.setdefault('items', {}).get(sid) or {}).get('status') not in DONE:
            day['items'][sid] = {'status': '없음', 'value': None, 'host': '', 'why': '제미나이 답에 없음'}
    derive(L, st, [asof])
    day['route'] = str((meta or {}).get('route') or '')[:40]
    if not retry:
        day['collected'] = now().isoformat(timespec='seconds')
        day.pop('last_error', None)
    s = {}
    for r in day['items'].values():
        s[r['status']] = s.get(r['status'], 0) + 1
    print(f'{asof} 늦은 지표 메우기: ' + ' · '.join(f'{k} {v}' for k, v in s.items()) + ('' if not retry else ' (장부 쓰기 실패 — 다시 시도)'))
    for sid, r in day['items'].items():
        print(f'  {sid}: {r["status"]} {r["value"] if r.get("value") is not None else ""} {r.get("why", "")}')


def cmd_collect():
    st = state()
    todo = list(pending(st))
    if '--check' in sys.argv:  # 실행기 skip_if: 할 일 없으면 0
        return 0 if not todo else 1
    if not todo:
        print('할 일 없음(물은 일감의 결과가 아직 없거나 이미 넣음)')
        return 0
    L = ledger_mod()
    if not L:
        print('장부 없는 자리(서버 밖) — 넣지 않고 끝(서버 회차가 다시 함)')
        return 0
    for asof, rid, p in todo:
        collect_one(st, asof, rid, p, L)
    trim(st)
    save(STATE, st)
    return 0


# ── verify ──
def fred_range(sid, d0, d1, raw=False):
    """FRED 공개 CSV(키 없음) → ({날짜: 값}, 오류 또는 None)."""
    code = sid.split(':', 1)[1]
    url = f'https://fred.stlouisfed.org/graph/fredgraph.csv?id={code}&cosd={d0}&coed={d1}'
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'seoks-late-fill'}), timeout=20) as r:
            txt = r.read(200000).decode('utf-8', 'replace')
    except OSError as e:
        return {}, type(e).__name__
    out = {}
    for line in txt.splitlines()[1:]:
        parts = line.split(',')
        if len(parts) >= 2 and fnum(parts[1]) is not None:
            out[parts[0]] = parts[1].strip() if raw else fnum(parts[1])   # raw: feed-macro와 같은 글자 그대로(같으면 장부가 건너뜀)
    return out, None


def letter(sid, asof, v, f, tol, fixed):
    os.makedirs(INBOX, exist_ok=True)
    p = os.path.join(INBOX, f'{now():%Y%m%d-%H%M}-늦은지표-어긋남-{sid.split(":")[-1]}-{asof}.md')
    with open(p, 'w', encoding='utf-8') as fh:
        fh.write(f"# 늦은 지표 메우기 — {sid} {asof} 넣은 값이 FRED와 어긋나 그 계열을 껐다\n\n"
                 "- 보낸 곳: 서버 late-fill-verify\n- 받는 곳: hq\n- 급함: 다음 정기\n"
                 f"- 할 일: {sid} {asof} 넣은 값 {v} ↔ FRED {f}(허용 {tol}). 장부 교정 {'됨(FRED 값, rev+1)' if fixed else '실패 — 다음 대조에서 다시 시도'}. "
                 "core/series/late_fill_targets.json disabled에 넣어 내일부터 묻지 않는다. 출처 규칙(hosts·ask)을 고쳐 다시 켤지 판단.\n"
                 "- 읽을 파일: core/series/late_fill.json, core/ops/late_fill_check.jsonl, core/series/late_fill_targets.json\n"
                 "- 마감: 없음\n- 회신 받을 곳: core/signal/hq/inbox/\n\n"
                 "대안: ① 출처를 공식 페이지 하나로 좁혀 다시 켠다 ② 그 계열은 코드가 공식 파일을 직접 받게 바꾼다(국채는 이미 재무부 CSV) ③ 그대로 끄고 아침 판은 '지난 값' 표시로 둔다.\n")
    return p


def cmd_verify():
    c = cfg()
    st = state()
    L = ledger_mod()
    todo = {}
    for asof, d in st['days'].items():
        for sid, r in (d.get('items') or {}).items():
            need_fix = r.get('match') is False and not r.get('fixed')
            if r.get('host') == 'calc' or not str(r.get('host') or '').strip():
                continue
            if (r.get('status') == '넣음' and r.get('fred') is None) or need_fix:
                todo.setdefault(sid, []).append(asof)
    if not todo or '--no-net' in sys.argv:
        print('대조할 줄 없음' if not todo else f'대조 대기 {sum(map(len, todo.values()))}줄(--no-net)')
        return 0
    changed = False
    for sid, dates in list(todo.items())[:10]:   # 계열마다 한 번 요청(날짜 범위), 계열 10개 상한
        got, err = fred_range(sid, min(dates), max(dates))
        if err:
            print(f'{sid}: FRED 받기 실패 {err} — 다음 대조에서')
            continue
        tol = float(c['targets'].get(sid, {}).get('tol', 0.015))
        for asof in dates:
            r = st['days'][asof]['items'][sid]
            f = got.get(asof)
            if f is None:
                continue   # FRED 아직
            ok = abs(f - float(r['value'])) <= tol + 1e-9
            first = r.get('fred') is None
            r.update({'fred': f, 'match': ok, 'checked': now().isoformat(timespec='minutes')})
            changed = True
            if first:
                os.makedirs(os.path.dirname(CHECKLOG), exist_ok=True)
                with open(CHECKLOG, 'a', encoding='utf-8') as fh:
                    fh.write(json.dumps({'at': r['checked'], 'asof': asof, 'series': sid, 'value': r['value'], 'fred': f,
                                         'match': ok, 'host': r.get('host')}, ensure_ascii=False) + '\n')
            if ok:
                print(f'{asof} {sid}: {r["value"]} ↔ FRED {f} → 맞음')
                continue
            fixed = False
            if L:
                try:
                    L.put_series(sid, [{'date': asof, 'value': f, 'known_at': now().isoformat(timespec='seconds'), 'src': 'fred'}])
                    fixed = True
                except Exception:  # noqa: BLE001
                    fixed = False
            r['fixed'] = fixed
            if first:
                c['disabled'][sid] = f'{asof} 넣은 값 {r["value"]}({r.get("host")}) ↔ FRED {f} — {now():%Y-%m-%d} 자동으로 끔'
                save(TARGETS, c)
                print('편지:', letter(sid, asof, r['value'], f, tol, fixed))
            print(f'{asof} {sid}: {r["value"]} ↔ FRED {f} → 어긋남(장부 교정 {"됨" if fixed else "실패"})')
    if changed:
        trim(st)
        save(STATE, st)
    return 0


def selftest():
    c = {'targets': {'fred:DGS10': {'name': 'x', 'ask': 'x', 'hosts': ['home.treasury.gov'], 'max_jump': 0.3, 'tol': 0.015},
                     'fred:BAMLH0A0HYM2': {'name': 'x', 'ask': 'x', 'hosts': ['fred.stlouisfed.org'], 'max_jump': 0.4, 'tol': 0.02}},
         'derived': {}, 'disabled': {}}
    ok = {'series': 'fred:DGS10', 'date': '2026-12-08', 'value': 5.01, 'url': 'https://home.treasury.gov/x?a=1',
          'quote': '12/08/2026 4.29 4.32 ... 10 Yr 5.01'}
    assert check_item(ok, '2026-12-08', c)[0] == '확인'
    assert check_item(dict(ok, url='https://cnbc.com/x'), '2026-12-08', c)[0] == '거절'
    assert check_item(dict(ok, url='http://home.treasury.gov/x'), '2026-12-08', c)[0] == '거절'
    assert check_item(dict(ok, quote='12/08/2026 10 Yr 5.00'), '2026-12-08', c)[0] == '거절'
    assert check_item(dict(ok, quote='10 Yr 5.01'), '2026-12-08', c)[0] == '거절'          # 날짜 없음
    assert check_item(dict(ok, date='2026-12-07'), '2026-12-08', c)[0] == '거절'
    assert check_item(dict(ok, value=None, why='발표 전'), '2026-12-08', c)[0] == '없음'
    assert check_item(dict(ok, value='nan'), '2026-12-08', c)[0] == '거절'
    hy = {'series': 'fred:BAMLH0A0HYM2', 'date': '2026-12-08', 'value': 3.63, 'url': 'https://fred.stlouisfed.org/series/BAMLH0A0HYM2',
          'quote': 'Dec 8, 2026: 363 bp'}
    assert check_item(hy, '2026-12-08', c)[0] == '확인'
    assert check_item(dict(hy, value=0.12, quote='2026-12-08 12'), '2026-12-08', c)[0] == '거절'  # 날짜 속 12로 통과 막음
    assert clean_url('https://u:p@home.treasury.gov/a?b=1#c') == 'https://home.treasury.gov/a'
    assert _sheet_pct('4.85') == 4.85 and _sheet_pct('0.15%') == 0.15 and _sheet_pct('0.0485') == 4.85 and _sheet_pct('nan') is None
    assert _sheet_day('2026-12-99') is None and _sheet_day('2099-01-01') is None and _sheet_day('2026/12/8') == '2026-12-08'
    tv = treasury_rows('Date,"3 Mo","2 Yr","10 Yr"\n12/08/2026,4.37,4.83,5.01\n')
    assert tv['fred:DGS10']['2026-12-08'] == 5.01 and tv['fred:DGS3MO']['2026-12-08'] == 4.37
    rows = [['수집일자', '미 국채 10년물 수익률 (%)', '미 국채 2년물 수익률 (%)', '국채 수익률 기준일 (ET)', '하이일드 스프레드 OAS (%)', '하이일드 스프레드 기준일 (ET)'],
            ['2026-12-09', '5.01', '4.83', '2026-12-08', '3.63', '2026-12-07']]
    sv, notes = sheet_values(rows)
    assert sv['fred:DGS2'] == {'2026-12-08': 4.83} and sv['fred:BAMLH0A0HYM2'] == {'2026-12-07': 3.63} and not notes
    print('selftest ok')
    return 0


if __name__ == '__main__':
    sub = sys.argv[1] if len(sys.argv) > 1 else ''
    fn = {'make': cmd_make, 'collect': cmd_collect, 'verify': cmd_verify, 'treasury': cmd_treasury, 'fred': cmd_fred, 'selftest': selftest}.get(sub)
    if not fn:
        print(__doc__)
        sys.exit(2)
    sys.exit(fn())
