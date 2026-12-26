"""화면 숫자 ↔ 공동 풀 자동 대조 (O-hq 수치 자동화 전수, 12/9 B 실행기 — 석스님 12/9 05:38 "수치들, 정량 데이터 이런 건 데이터 풀에서 자동으로 가져와서 반영하게 해.. 오류 나면 안 돼").

원칙: 숫자는 모델이 쓰지 않는다. 글에는 자리표만 — `{{series:<계열>|<measure>|<fmt>}}` 또는 브리프 토큰 `⟦<계열>|<measure>|<fmt>⟧`
(계열·measure·fmt는 core/brief/series_map.json·CONTRACT 6절과 같다. measure·fmt를 빼면 last·num2). 값은 코드가 풀에서 꽂고,
숫자마다 출처 꼬리표(src·asof·tok)를 단다. 발행 직전에 이 도구가 다시 풀어 보고 어긋나면 발행을 멈춘다(브리프는 그 칸만 '확인 중').

  python3 core/tools/numcheck.py render <원고.json> [--out 판.json] [--asof YYYY-MM-DD]
        자리표 → {{nN}} + nums.nN={v,unit,asof,src,d,fmt,tok} (값이 없으면 nums.nN.d='자료 없음', 칸은 비움)
  python3 core/tools/numcheck.py check --app brief|seokonomy|<앱> [--file 판.json] [--date YYYY-MM-DD] [--mark] [--letter] [--write]
        판의 nums를 풀 최신값으로 다시 풀어 대조. 허용 오차 = 표시 자리 한 칸(pct1 0.1, num2 0.01, bp 1 …).
        출처(src) 없는 숫자·어긋난 숫자·사실 칸 손 숫자 → 실패. --mark: 그 칸만 '확인 중'(브리프 방식) ·
        --letter: hq 편지(급함: 즉시) · --write: core/ops/numcheck/<날짜>.json에 앱별 결과를 덧붙임.
        종료 코드: 0 통과 · 2 어긋남(--mark면 표시하고 0 — 브리프는 멈추지 않고 그 칸만 숨김) · 3 판 없음
  python3 core/tools/numcheck.py xcheck <req.json>      교차 확인 요청의 항목 중 코드로 가릴 수 있는 것(series 칸)을 먼저 판정
  python3 core/tools/numcheck.py scan [--out core/ops/numcheck/inventory.json]   숫자 쓰는 자리 전수(지시문·화면 JSON)
  python3 core/tools/numcheck.py selftest

풀 읽기는 core/brief/tools/numfill.py(시세 풀 prices·장부 ledger·core/series)를 그대로 쓴다 — 계열 정의를 두 벌 두지 않는다.
표준 라이브러리만. 키·보유·비중은 읽지도 쓰지도 않는다(private_src 계열은 numfill이 거절).
"""
import datetime as dt
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
for p in (os.path.join(HUB, 'core', 'brief', 'tools'), os.path.join(HUB, 'core', 'data')):
    if p not in sys.path:
        sys.path.insert(0, p)
import numfill  # noqa: E402

KST = dt.timezone(dt.timedelta(hours=9))
OPS = os.path.join(HUB, 'core', 'ops', 'numcheck')
HQ_IN = os.path.join(HUB, 'core', 'signal', 'hq', 'inbox')
HOLD = '확인 중'
NODATA = '자료 없음'
SER_RE = re.compile(r'\{\{\s*series:([^{}]{1,160}?)\s*\}\}')
# 표시 자리 한 칸 — "허용 오차: 반올림 자리"(일감 4). 같은 풀·같은 기준일이면 0이어야 하고, 풀이 고쳐져 반올림이 한 칸 넘어가는 것까지만 봐준다.
TOL = {'pct1': 0.1, 'pct2': 0.01, 'num0': 1, 'num1': 0.1, 'num2': 0.01, 'usd': 0.01, 'krw': 0.1, 'bp': 1}
HARD_PATHS = re.compile(r'(^|\.)(fact|numrow)(\[|\.|$)')     # 사실 칸 — 손 숫자 하나면 실패(CONTRACT 6절)
ALLOW_PATHS = re.compile(r'(^|\.)(ifthen\[\d+\]\.value|check\.value)$')  # 손 숫자 허용 칸(조건판·예측 문턱)
APP_FILES = {  # 앱 → 오늘 판 경로(날짜 틀). 없는 앱은 --file로.
    'brief': ['core/brief/locked/{d}.json', 'core/brief/editions/{d}.json'],
    'brief-edition': ['core/brief/editions/{d}.json'],
    'seokonomy': ['core/seokonomy/locked/{d}.json', 'core/seokonomy/issues/{d}.json'],
}


def now():
    return dt.datetime.now(KST)


def jload(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return d


def jsave(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + '.tmp'
    json.dump(obj, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.replace(tmp, p)


# ── 자리표 ──
def norm_tok(body):
    """'spx' → 'spx|last|num2', 'spx|d1' → 'spx|d1|num2'(numfill과 같은 기본)."""
    parts = [x.strip() for x in body.split('|')]
    if body.strip().startswith('card:'):
        return body.strip()
    if len(parts) == 1:
        parts += ['last', 'num2']
    elif len(parts) == 2:
        parts.append('num2')
    return '|'.join(parts)


def series_to_tok(text):
    """{{series:X|m|f}} → ⟦X|m|f⟧ (브리프 numfill이 그대로 받게)."""
    return SER_RE.sub(lambda m: '⟦' + norm_tok(m.group(1)) + '⟧', text) if isinstance(text, str) else text


def _walk(x, fn, path=''):
    if isinstance(x, dict):
        return {k: (v if k in numfill.SKIP_KEYS or k.startswith('_') else _walk(v, fn, f'{path}.{k}' if path else k)) for k, v in x.items()}
    if isinstance(x, list):
        return [_walk(v, fn, f'{path}[{i}]') for i, v in enumerate(x)]
    if isinstance(x, str):
        return fn(x, path)
    return x


def render(doc, asof, cards=None):
    """자리표를 풀 값으로. → (새 doc, 못 찾은 [{tok,path,why}]). 못 찾은 자리는 '자료 없음'(칸은 비우되 글은 이어짐)."""
    doc = _walk(doc, lambda s, p: series_to_tok(s))
    out, nums, errs = numfill.fill(doc, asof, cards)
    if errs:
        def fix(s, p):
            return s.replace(numfill.MISSING, NODATA)
        out = _walk(out, fix)
    for k, v in nums.items():
        if isinstance(v, dict):
            v.setdefault('known_at', now().isoformat(timespec='minutes'))
    return out, errs


# ── 대조 ──
LIVE = ('btc', 'eth', 'px:BTC-USD', 'px:ETH-USD')  # 24시간 거래 — 그날 일봉이 잠근 뒤에도 움직임(xcheck 비트코인 허용 1.5%와 같게)


def tol_of(n, pool=None):
    base = TOL.get(n.get('fmt') or (n.get('tok') or '').split('|')[-1], 0.01)
    if (n.get('tok') or '').split('|')[0] in LIVE:
        meas = ((n.get('tok') or '').split('|') + ['', ''])[1]
        return max(base, abs(pool or 0) * 0.015) if meas == 'last' else max(base, 1.5)
    return base


def _num(x):
    if isinstance(x, bool):
        return None
    if isinstance(x, (int, float)):
        return float(x)
    try:
        return float(str(x).replace(',', ''))
    except (TypeError, ValueError):
        return None


def texts(doc):
    out = []
    _walk(doc, lambda s, p: out.append((p, s)) or s)
    return out


def hand_ok(doc, app):
    """석스님이 '이번 호만' 허락한 석코노미 판인가 — token_rule.json hand_ok {"<판>": {"by", "at", "why"}}. 토큰 규칙은 그대로고 적힌 판에만 듣는다."""
    if app != 'seokonomy':
        return False
    r = (jload(os.path.join(HUB, 'core', 'seokonomy', 'token_rule.json'), {}) or {}).get('hand_ok') or {}
    return bool(isinstance(r.get(str(doc.get('date') or '')), dict) and r[doc['date']].get('by') == '석스님')


def check_doc(doc, app='brief', asof=None, cards=None):
    """→ 결과 dict. rows: 칸마다 {k, tok, label, shown, pool, asof_shown, asof_pool, verdict(맞음·어긋남·출처 없음·풀에 없음·카드 확인 못 함)}"""
    asof = asof or doc.get('asof') or now().date().isoformat()
    idx = numfill.card_index(cards if cards is not None else doc.get('cards'))
    rows, nums = [], doc.get('nums') or {}
    hand = hand_ok(doc, app)
    for k in sorted(nums, key=lambda x: int(x[1:]) if re.fullmatch(r'n\d+', x) else 10 ** 6):
        n = nums[k]
        if not isinstance(n, dict):
            rows.append({'k': k, 'verdict': '출처 없음', 'why': 'nums 칸이 객체가 아님'})
            continue
        r = {'k': k, 'tok': n.get('tok'), 'label': n.get('label'), 'shown': n.get('v'), 'asof_shown': n.get('asof'), 'src': n.get('src')}
        if n.get('hold'):
            r.update(verdict='확인 중', why=n.get('why'))
        elif hand and n.get('src') and n.get('asof') and not n.get('tok'):
            r.update(verdict='손 숫자', why='토큰 없음, 원고에 출처와 기준일 있음 — 석스님이 이 판만 허락(token_rule.json hand_ok)')
        elif not n.get('src') or not n.get('tok'):
            r.update(verdict='출처 없음', why='src·tok 꼬리표 없음 — 코드가 풀에서 꽂지 않은 숫자')
        elif n['tok'].startswith('card:') and not idx:
            r.update(verdict='카드 확인 못 함', why='카드(비공개 소화물)가 이 자리에 없음 — 서버 lock에서 대조')
        else:
            got, err = numfill.resolve(n['tok'], asof, idx)
            if err:
                r.update(verdict='풀에 없음', why=err)
            else:
                a, b = _num(n.get('v')), _num(got.get('v'))
                r.update(pool=got.get('v'), asof_pool=got.get('asof'), d_pool=got.get('d'))
                if n.get('fmt') == 'date' or (n.get('tok') or '').split('|')[1:2] == ['date']:
                    ok = str(got.get('asof')) == str(n.get('asof'))
                elif a is None or b is None:
                    ok = str(n.get('v')) == str(got.get('v'))
                else:
                    ok = abs(a - b) <= tol_of(n, b) + 1e-9
                same_day = str(got.get('asof')) == str(n.get('asof'))
                r['verdict'] = '맞음' if ok and same_day else '어긋남'
                if not same_day:
                    r['why'] = f'기준일 다름 {n.get("asof")} → 풀 {got.get("asof")}'
                elif not ok:
                    r['why'] = f'값 다름 {n.get("v")} → 풀 {got.get("v")} (허용 {round(tol_of(n, b), 4)})'
        rows.append(r)
    bare = []
    for path, s in texts(doc):
        if numfill.LINT_META.search(path) or ALLOW_PATHS.search(path):
            continue
        b = numfill.bare_numbers(s)
        if b:
            bare.append({'path': path, 'nums': b[:6], 'hard': bool(HARD_PATHS.search(path))})
    cnt = {}
    for r in rows:
        cnt[r['verdict']] = cnt.get(r['verdict'], 0) + 1
    bad = [r for r in rows if r['verdict'] in ('어긋남', '출처 없음', '풀에 없음')]
    hard_bare = [b for b in bare if b['hard']]
    return {'app': app, 'asof': asof, 'at': now().isoformat(timespec='minutes'), 'total': len(rows), 'count': cnt,
            'bad': len(bad), 'bare': len(bare), 'bare_hard': len(hard_bare), 'ok': not bad and not hard_bare,
            'rows': rows, 'bare_rows': bare}


def mark(doc, res):
    """어긋난·출처 없는 칸만 '확인 중'(값을 지우고 표시 글만) — 브리프 방식. → 표시한 키 목록."""
    nums, done = doc.get('nums') or {}, []
    for r in res['rows']:
        if r['verdict'] in ('어긋남', '출처 없음', '풀에 없음') and isinstance(nums.get(r['k']), dict):
            n = nums[r['k']]
            nums[r['k']] = dict(n, v=None, d=HOLD, hold=True, was=n.get('v'), why=r.get('why'), held_at=now().isoformat(timespec='minutes'))
            done.append(r['k'])
        elif r['verdict'] in ('어긋남', '출처 없음', '풀에 없음') and r['k'] in nums:
            nums[r['k']] = {'v': None, 'd': HOLD, 'hold': True, 'why': r.get('why')}
            done.append(r['k'])
    if done:
        ch = dict(doc.get('checks') or {})
        ch['numcheck'] = {'held': done, 'at': now().isoformat(timespec='minutes')}
        doc['checks'] = ch
    return done


def letter(res, path, held=(), stopped=False):
    """hq 편지(급함: 즉시) 한 장 — 어긋난 칸 목록. 같은 앱·같은 날 편지가 이미 있으면 덮어씀(되풀이 금지)."""
    d = now()
    bad = [r for r in res['rows'] if r['verdict'] in ('어긋남', '출처 없음', '풀에 없음')]
    old = [p for p in glob.glob(os.path.join(HQ_IN, f'{d:%Y%m%d}-*-numcheck-{res["app"]}.md'))]
    p = old[0] if old else os.path.join(HQ_IN, f'{d:%Y%m%d-%H%M}-numcheck-{res["app"]}.md')
    lines = [f'# 숫자 대조 어긋남 — {res["app"]} {res["asof"]}', '',
             f'- 보낸 곳: 서버 numcheck', '- 받는 곳: hq', '- 급함: 즉시', '- 종류: 경보',   # '처리:'로 쓰면 신호선이 '이미 처리된 편지'로 읽어 아무도 안 깨운다
             f'- 판: {path}',
             f'- 조치: ' + ('발행 멈춤' if stopped else f'그 칸만 \'{HOLD}\'로 바꿔 발행({len(held)}칸)' if held else '기록만'),
             f'- 할 일: 아래 칸의 원천(풀 계열)을 확인하고, 풀이 맞으면 `lock.py --revise`로 다시 잠가 \'{HOLD}\'를 푼다. 풀이 틀렸으면 그 수집 작업을 고친다.', '',
             '| 칸 | 토큰 | 판 값(기준일) | 풀 값(기준일) | 판정 | 까닭 |', '|---|---|---|---|---|---|']
    for r in bad[:40]:
        lines.append(f'| {r["k"]} | `{r.get("tok") or ""}` | {r.get("shown")} ({r.get("asof_shown")}) | {r.get("pool")} ({r.get("asof_pool")}) | {r["verdict"]} | {r.get("why") or ""} |')
    hb = [b for b in res['bare_rows'] if b['hard']]
    if hb:
        lines += ['', '사실 칸 손 숫자(토큰 밖): ' + '; '.join(f'{b["path"]} {b["nums"]}' for b in hb[:10])]
    lines += ['', f'결과 전부: core/ops/numcheck/{d.date().isoformat()}.json']
    os.makedirs(HQ_IN, exist_ok=True)
    open(p, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    return p


def write_day(res, path):
    """core/ops/numcheck/<KST 날짜>.json — 앱·판마다 마지막 결과(행은 어긋난 것만 남김, 크기 줄임)."""
    d = now().date().isoformat()
    p = os.path.join(OPS, f'{d}.json')
    day = jload(p, {}) or {}
    day.setdefault('_설명', 'core/tools/numcheck.py — 발행 전·뒤 화면 숫자 ↔ 공동 풀 대조. rows는 어긋남·출처 없음·풀에 없음·확인 중만.')
    day['date'] = d
    runs = day.setdefault('runs', {})
    slim = dict(res)
    slim['rows'] = [r for r in res['rows'] if r['verdict'] != '맞음']
    slim['file'] = os.path.relpath(path, HUB) if os.path.isabs(path) else path
    runs[f'{res["app"]}:{os.path.basename(path)}'] = slim
    day['summary'] = {k: {'total': v['total'], 'bad': v['bad'], 'bare_hard': v['bare_hard'], 'ok': v['ok'], 'at': v['at']} for k, v in runs.items()}
    jsave(p, day)
    return p


# ── 원문 숫자 대조(풀 계열이 아닌 숫자 — 어닝콜 카드·리포트 카드에서 모델이 옮긴 것) ──
NUM_RX = re.compile(r'(?<![\w.])[+\-−]?\d[\d,]*(?:\.\d+)?')


def nums_of(text):
    out = []
    for m in NUM_RX.finditer(text or ''):
        try:
            out.append(abs(float(m.group(0).replace(',', '').replace('−', '-'))))
        except ValueError:
            pass
    return out


def _trivial(x):
    """날짜·연도·분기·작은 개수(12 이하)는 숫자 대조에서 뺀다."""
    return x == int(x) and (x <= 12 or 1990 <= x <= 2100)


def unsourced(text, source):
    """text의 숫자 중 source(모델에 준 입력)에 없는 것 → [숫자]. 같은 값·×100·÷100(비율↔%)·×10(억↔십억)·반올림 한 자리까지 같다고 본다."""
    src = nums_of(source if isinstance(source, str) else json.dumps(source, ensure_ascii=False))
    cand = set()
    for v in src:
        for f in (1, 100, 0.01, 10, 0.1, 1000, 0.001):
            cand.add(round(v * f, 6))
    bad = []
    for x in nums_of(text):
        if _trivial(x):
            continue
        if any(abs(x - c) <= max(0.051, abs(c) * 0.005) for c in cand):
            continue
        bad.append(x)
    return bad


def keep_sourced(lines, source):
    """줄 목록에서 입력에 없는 숫자를 쓴 줄을 뺀다 → (남은 줄, [(뺀 줄, 숫자들)])."""
    keep, cut = [], []
    for l in lines:
        b = unsourced(l, source)
        (cut.append((l, b)) if b else keep.append(l))
    return keep, cut


def find_file(app, date):
    for t in APP_FILES.get(app, []):
        p = os.path.join(HUB, t.format(d=date))
        if os.path.exists(p):
            return p
    return None


def cmd_check(a):
    date = arg(a, '--date') or now().date().isoformat()
    app = arg(a, '--app') or 'brief'
    path = arg(a, '--file') or find_file(app, date)
    if not path or not os.path.exists(path):
        print(f'numcheck {app}: 판 없음({date})')
        return 3
    doc = jload(path)
    res = check_doc(doc, app, arg(a, '--asof'))
    held = []
    if '--mark' in a and not res['ok']:
        held = mark(doc, res)
        if held:
            jsave(path, doc)
    if '--write' in a:
        write_day(res, path)
    if '--letter' in a and not res['ok']:
        print('편지:', os.path.relpath(letter(res, path, held, stopped='--mark' not in a), HUB))
    print(f'numcheck {app} {os.path.basename(path)} asof {res["asof"]}: 숫자 {res["total"]} · {res["count"]} · 손 숫자 {res["bare"]}(사실 칸 {res["bare_hard"]})'
          + (f' · 확인 중으로 바꿈 {held}' if held else ''))
    for r in res['rows']:
        if r['verdict'] != '맞음':
            print(f'  {r["k"]} {r.get("tok")} {r["verdict"]}: {r.get("why") or ""}')
    if res['ok']:
        return 0
    return 0 if held else 2


# ── 교차 확인(xcheck) 앞단: 코드로 가릴 수 있는 것 먼저 ──
def xcheck_code(req):
    """req.items[*]에 series(토큰 몸통, 예 'spx|last|num2' 또는 'px:^GSPC|d1|pct2')가 있으면 풀로 판정.
    → (code_rows, left_items). code_rows: {id, published, pool, pool_asof, verdict 맞음·틀림·풀에 없음}."""
    rows, left = [], []
    for it in req.get('items', []):
        s = it.get('series')
        if not s:
            left.append(it)
            continue
        asof = str(it.get('asof') or '')[:10] or now().date().isoformat()
        got, err = numfill.resolve(norm_tok(s), asof)
        if err:
            rows.append({'id': it['id'], 'published': it.get('value'), 'verdict': '풀에 없음', 'why': err})
            left.append(it)
            continue
        a, b = _num(it.get('value')), _num(got.get('v'))
        if it.get('tol_abs') is not None:
            ok = a is not None and b is not None and abs(a - b) <= float(it['tol_abs'])
        else:
            ok = a is not None and b is not None and abs(a - b) <= abs(b) * float(it.get('tol_pct') or 0.3) / 100 + 1e-9
        same = str(got.get('asof')) == asof
        rows.append({'id': it['id'], 'published': it.get('value'), 'pool': got.get('v'), 'pool_asof': got.get('asof'),
                     'verdict': '맞음' if ok and same else '틀림', 'why': None if ok and same else ('기준일 다름' if not same else '값 다름')})
        if not (ok and same):
            left.append(it)  # 코드가 틀렸다고 본 것도 웹 확인으로(풀이 틀렸을 수 있음)
    return rows, left


# ── 전수 목록(일감 1) ──
SCAN = [  # (앱, 칸, 지시문·화면 경로 glob, 지금 출처)
    ('브리프', 'Front 사실 칸·숫자 표', 'core/brief/editions/*.json', 'numfill 토큰(풀)'),
    ('석코노미', '호 원고', 'core/seokonomy/issues/*.json', 'numfill 토큰(풀) + week.py 공개 표'),
    ('실적 레이더', '카드 data', 'radar/*.json', 'sec_numbers.py(XBRL)·원문 인용'),
    ('Stock', '화면 자료', 'stock/data/*.json', '코드(시세·지표 계산)'),
]
PROMPTS = ['core/brief/RUN-*.md', 'core/radar/ko_draft.py', 'core/radar/watch_numbers.py', 'core/reports/card.py']
NO_NUM_LINE = re.compile(r'숫자를?\s*(직접\s*)?(쓰지|치지|옮겨 적지)\s*않|숫자는\s*(모두\s*)?(⟦⟧\s*)?토큰|자리표만|손 숫자 0')


def scan():
    out = {'made_at': now().isoformat(timespec='minutes'), 'screens': [], 'prompts': []}
    for app, part, pat, src in SCAN:
        files = sorted(glob.glob(os.path.join(HUB, pat)))
        files = [f for f in files if not f.endswith('index.json')][-3:]
        for f in files:
            doc = jload(f)
            if not isinstance(doc, dict):
                continue
            nums = doc.get('nums') or {}
            nosrc = sum(1 for v in nums.values() if not (isinstance(v, dict) and v.get('src')))
            bare = []
            for path, s in texts(doc):
                if numfill.LINT_META.search(path) or ALLOW_PATHS.search(path):
                    continue
                b = numfill.bare_numbers(s)
                if b:
                    bare.append(path)
            out['screens'].append({'app': app, 'part': part, 'file': os.path.relpath(f, HUB), 'src_now': src, 'nums': len(nums),
                                   'nums_nosrc': nosrc, 'bare_fields': len(bare), 'bare_paths': sorted(set(re.sub(r'\[\d+\]', '[]', x) for x in bare))[:12]})
    for pat in PROMPTS:
        for f in sorted(glob.glob(os.path.join(HUB, pat))):
            t = open(f, encoding='utf-8').read()
            out['prompts'].append({'file': os.path.relpath(f, HUB), 'no_number_rule': bool(NO_NUM_LINE.search(t)),
                                   'mentions_numbers': len(re.findall(r'숫자', t))})
    return out


def selftest():
    """풀 없이 도는 시험: 가짜 계열 하나(json:)로 render → check(맞음) → 값 바꿔 check(어긋남) → mark."""
    import tempfile
    tmp = tempfile.mkdtemp()
    sd = os.path.join(HUB, 'core', 'series')
    name = '_numcheck_selftest'
    p = os.path.join(sd, name + '.json')
    rows = [{'date': f'2026-12-0{i}', 'value': 100 + i} for i in range(1, 8)]
    jsave(p, {'rows': rows})
    try:
        numfill._CACHE.clear()
        doc = {'asof': '2026-12-07', 'front': {'hot': [{'fact': [f'시험 값은 {{{{series:json:{name}|last|num1}}}}, 하루 {{{{series:json:{name}|d1|pct2}}}}.']}],
                                             'debate': {'q': '없는 계열 {{series:json:없는것}}'}}}
        out, errs = render(doc, '2026-12-07')
        assert out['nums']['n1']['v'] == 107.0 and out['nums']['n1']['src'], out['nums']
        assert '{{n1}}' in out['front']['hot'][0]['fact'][0]
        assert NODATA in out['front']['debate']['q'] and errs, (out['front']['debate'], errs)
        r = check_doc(out, 'test')
        assert r['count'].get('맞음') == 2 and r['bad'] == 0, r
        out['nums']['n1']['v'] = 108.0
        out['nums']['n3'] = {'v': 5.5, 'unit': '%'}  # 출처 없는 손 숫자
        out['front']['hot'][0]['fact'].append('손으로 친 3.2% 상승')
        r = check_doc(out, 'test')
        assert r['bad'] == 2 and r['bare_hard'] == 1 and not r['ok'], r
        held = mark(out, r)
        assert held == ['n1', 'n3'] and out['nums']['n1']['d'] == HOLD and out['nums']['n1']['was'] == 108.0
        x, left = xcheck_code({'items': [{'id': 'a', 'series': f'json:{name}', 'asof': '2026-12-07', 'value': 107.0, 'tol_pct': 0.3},
                                         {'id': 'b', 'series': f'json:{name}', 'asof': '2026-12-07', 'value': 120, 'tol_pct': 0.3},
                                         {'id': 'c', 'label': '계열 없음', 'value': 1}]})
        assert [r['verdict'] for r in x] == ['맞음', '틀림'] and [i['id'] for i in left] == ['b', 'c'], (x, left)
        assert series_to_tok('{{series:spx}} {{series:us10y|d1|bp}}') == '⟦spx|last|num2⟧ ⟦us10y|d1|bp⟧'
        src = {'매출 성장(전년比 %)': 12.4, '이익률 변화(bp)': -35, '가이던스': ['FY27 PCL: 32~36bp'], 'gm': 0.62}
        k, c = keep_sourced(['매출이 12.4% 늘고 총이익률 62%, 2027년 가이던스 32~36bp.', '이익률이 35bp 줄었다.', '주가가 7.5% 뛰었다.'], src)
        assert len(k) == 2 and c[0][1] == [7.5], (k, c)
    finally:
        os.remove(p)
    print('numcheck selftest 통과')
    return 0


def arg(a, name, d=None):
    return a[a.index(name) + 1] if name in a and a.index(name) + 1 < len(a) else d


def main(a=None):
    a = list(sys.argv[1:] if a is None else a)
    if not a or a[0] in ('-h', '--help'):
        print(__doc__)
        return 0
    c = a[0]
    if c == 'selftest':
        return selftest()
    if c == 'check':
        return cmd_check(a)
    if c == 'render':
        src = a[1]
        doc = jload(src)
        asof = arg(a, '--asof') or doc.get('asof') or now().date().isoformat()
        out, errs = render(doc, asof)
        jsave(arg(a, '--out') or src, out)
        print(f'render: 숫자 {len(out.get("nums") or {})} · 자료 없음 {len(errs)}')
        for e in errs:
            print('  자료 없음', e['tok'], e['why'])
        return 0
    if c == 'xcheck':
        req = jload(a[1], {})
        rows, left = xcheck_code(req)
        print(json.dumps({'code': rows, 'left': [i['id'] for i in left]}, ensure_ascii=False, indent=1))
        return 0
    if c == 'scan':
        out = scan()
        p = arg(a, '--out')
        if p:
            jsave(os.path.join(HUB, p) if not os.path.isabs(p) else p, out)
        print(json.dumps(out, ensure_ascii=False, indent=1)[:6000])
        return 0
    print(__doc__)
    return 1


if __name__ == '__main__':
    sys.exit(main())
