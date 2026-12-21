#!/usr/bin/env python3
"""실적 레이더 — 검토 s5 설명 문장(배치) · MU Opus 그림자 길 (REVIEW_PIPELINE.md 4·5·6절, B 일감 20261211-0915, 12/13).

s5 설명: 일감(review/jobs/<키>.json)의 정독 결과(review/deep/<키>.json — agy 출력 모양 또는 tenq_numbers 칸)를 받아
  지시문 review/prompt_explain.md + 값 표(JSON)로 Claude API 배치를 부른다. 숫자는 모델이 치지 않는다 —
  모델은 자리표 {칸.때:모양}만 쓰고, 코드가 검사(check) 뒤 채운다(fill). 검사에 걸리면 한 번만 바로 부르기로 고쳐 받고,
  그래도 걸리면 s5를 fail로 두고 문장을 버린다(빈칸을 AI 숫자로 메우지 않음).
  등급: opus 일감 → judge, gemini 일감 → work, code 일감 → work(문턱에 걸린 칸만). 모두 배치, 칸 earnings.
  장부: CA.Meter('radar', 'review-<등급>', target=<키>, bucket='earnings'), 라벨 '<키>:s5_explain'.
  결과: review/explain/<키>.json(채운 글·검사·비용) → review_plan mark s5_explain done|fail.

그림자(6절 — MU에서 Opus 길도 한 번 같이 돌려 단가·품질 실측, 화면엔 안 올림):
  shadow-pr  <키>  — 8-K 보도자료를 judge 배치로 정독(Opus 길 s4의 보도자료 몫). 라벨 '<키>:s4_shadow_pr', job 'review-opus-shadow'.
  explain --shadow — gemini 일감의 s5를 judge로도 한 번 더('<키>:s5_explain_shadow'), 결과는 review/shadow/에만.

  python3 core/radar/review_explain.py explain MU-FY2027Q1 [--deep 파일] [--shadow] [--dry]
  python3 core/radar/review_explain.py shadow-pr MU-FY2027Q1 [--press 보도자료.htm|txt] [--work _w] [--dry]
  python3 core/radar/review_explain.py check 결과.json 값.json          # 모델 답 하나를 코드 검사만(시험)
  python3 core/radar/review_explain.py selftest                          # 자리표·검사 시험(API 0)
키는 서버 비밀값(claude_api.py가 읽음) — 어디에도 쓰지 않는다. 공개 허브에는 공식 자료(SEC) 숫자·설명·비용만.
"""
import argparse, datetime as dt, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HUB, 'core', 'tools'))
import review_plan as RP

try:
    import claude_api as CA
except Exception:  # 시험 환경
    CA = None

REVIEW = RP.REVIEW
PROMPT = os.path.join(REVIEW, 'prompt_explain.md')
BUCKET = 'earnings'
OWN_JOB = 'radar_review'          # owner.py 중복 막기 키: '<일감 키>:<단계>'
TIER_MODEL = {'opus': 'judge', 'gemini': 'work', 'code': 'work'}
MAX_TOKENS = 3000
WHENS = ('now', 'prev', 'yago', 'up', 'down', 'd_prev', 'd_yago')
SHAPES = ('usd', 'pct', 'pp', 'days', 'x', 'n')
PH = re.compile(r'\{([A-Za-z][A-Za-z0-9_]*)\.(now|prev|yago|up|down|d_prev|d_yago)(?::([a-z]+))?\}')
# 숫자로 써도 되는 것: 날짜·분기·연도·보고서 이름·8-K 항목 번호
ALLOWED_NUM = [r'\d{1,2}/\d{1,2}', r'\d{1,2}월(?:\s*\d{1,2}일)?', r'\d{1,2}일', r'(?:19|20)\d{2}년?', r'FY\s?\d{2,4}(?:Q[1-4])?',
               r'[1-4]분기', r'[1-9]년(?=\s*(?:전|째|연속))', r'[1-9]분기(?=\s*(?:전|째|연속))', r'Q[1-4]', r'10-[QK]', r'8-K', r'20-F', r'6-K', r'S&P\s?500', r'[1-9]\.\d{2}(?=\s*항목)']
BANNED = ['시장 예상', '컨센서스', '애널리스트', '목표가', '매수', '매도', '그물', '등급', 'Opus', 'Gemini', '의혹 채점',
          '에 있어서', '를 통해', '을 통해', '라는 점에서', '로 인해', '중요한 전환점', '주목할 만한', '새로운 국면', '의미 있는 변화',
          '결론적으로', '요약하면', '귀추가 주목', '지켜볼 필요', '일정 부분', '어느 정도', '것으로 보인다', '!']


def jl(p, d=None):
    return RP.jl(p, d)


def jsave(p, obj):
    RP.jsave(p, obj)


def num(v):
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).replace(',', '').replace('$', '').strip()
    m = re.fullmatch(r'\(?(-?\d+(?:\.\d+)?)\)?\s*(%|bn|b|m|k)?', s, re.I)
    if not m:
        return None
    x = float(m.group(1)) * (-1 if s.startswith('(') else 1)
    u = (m.group(2) or '').lower()
    return x * {'bn': 1e9, 'b': 1e9, 'm': 1e6, 'k': 1e3}.get(u, 1)


UNIT_SHAPE = {'usd': 'usd', 'usd_b': 'usd', 'usd_m': 'usd', 'usd_k': 'usd', '$': 'usd', '%': 'pct', 'pct': 'pct', '%p': 'pp', 'pp': 'pp',
              'days': 'days', '일': 'days', 'x': 'x', '배': 'x', 'n': 'n', 'count': 'n', 'shares': 'n', '개': 'n'}
UNIT_MUL = {'usd_b': 1e9, 'usd_m': 1e6, 'usd_k': 1e3}


def values_from_deep(deep):
    """정독 결과 → 값 표 {id: {cell, name, unit, shape, now, prev, yago, up, down, where, note}}.
    agy 출력({"cells":[{id,now,prev,unit,where,note}], "concerns":[{q,metric,now,up,down}]}) 또는 같은 모양의 tenq 칸.
    같은 칸이 여러 줄이면 metric 칸으로, 없으면 id_2·id_3."""
    F = jl(os.path.join(HERE, 'review_fields.json'), {}) or {}
    names = {k: v.get('name', k) for k, v in (F.get('cells') or {}).items()}
    out, seen = {}, {}
    for c in (deep or {}).get('cells') or []:
        cell = str(c.get('id') or c.get('cell') or '').strip()
        if not cell:
            continue
        vid = re.sub(r'[^A-Za-z0-9_]', '_', str(c.get('metric') or cell)).strip('_') or cell
        if not re.match(r'[A-Za-z]', vid):
            vid = 'm_' + vid
        seen[vid] = seen.get(vid, 0) + 1
        if seen[vid] > 1:
            vid = f'{vid}_{seen[vid]}'
        unit = str(c.get('unit') or '').strip().lower()
        mul = UNIT_MUL.get(unit, 1)
        row = {'cell': cell, 'name': c.get('name') or names.get(cell, cell), 'unit': unit, 'shape': UNIT_SHAPE.get(unit, 'n'),
               'where': c.get('where'), 'note': c.get('note')}
        for w in ('now', 'prev', 'yago'):
            v = num(c.get(w))
            row[w] = None if v is None else v * mul
        out[vid] = row
    for i, q in enumerate((deep or {}).get('concerns') or [], 1):
        m = str(q.get('metric') or '').strip()
        tgt = next((k for k, r in out.items() if k == m or r['cell'] == m), None)
        if tgt:
            for w in ('up', 'down'):
                v = num(q.get(w))
                if v is not None:
                    out[tgt][w] = v * UNIT_MUL.get(out[tgt]['unit'], 1)
    return out


def value_of(row, when):
    if when in ('d_prev', 'd_yago'):
        a, b = row.get('now'), row.get('prev' if when == 'd_prev' else 'yago')
        if a is None or b is None:
            return None
        if row.get('shape') in ('pct', 'pp'):
            return abs(a - b)                      # %p
        return abs(a - b) / abs(b) * 100 if b else None   # % 변화
    return row.get(when)


def fmt(v, shape, when=''):
    if when in ('d_prev', 'd_yago'):
        return f'{v:.1f}%p' if shape in ('pct', 'pp') else f'{v:.1f}%'
    if shape == 'usd':
        if abs(v) >= 1e8:
            return f'{v / 1e8:,.0f}억 달러'
        return f'{v / 1e4:,.0f}만 달러'
    if shape == 'pct':
        return f'{v:.1f}%'
    if shape == 'pp':
        return f'{abs(v):.1f}%p'
    if shape == 'days':
        return f'{v:,.0f}일'
    if shape == 'x':
        return f'{v:.2f}배'
    return f'{v:,.0f}'


def texts_of(out):
    """검사할 글 조각 [(자리, 글)]."""
    t = [('head', out.get('head'))]
    t += [(f"points[{i}]", p.get('text')) for i, p in enumerate(out.get('points') or []) if isinstance(p, dict)]
    t.append(('against', out.get('against')))
    for i, n in enumerate(out.get('next') or []):
        if isinstance(n, dict):
            t += [(f'next[{i}].{k}', n.get(k)) for k in ('what', 'when', 'line') if n.get(k)]
    return t


def check(out, vals):
    """모델 답(JSON) 검사 → (errors, warnings). 숫자 자리표·직접 숫자·금지어·칸 id 노출·인용 길이·문장 길이."""
    errs, warns = [], []
    if not isinstance(out, dict):
        return ['JSON 객체 아님'], []
    for k in ('head', 'against'):
        if not isinstance(out.get(k), str) or not out.get(k).strip():
            errs.append(f'{k} 없음')
    pts = out.get('points')
    if not isinstance(pts, list) or not pts:
        errs.append('points 없음')
    nx = out.get('next')
    if not isinstance(nx, list) or not nx:
        errs.append('next 없음')
    for i, p in enumerate(pts or []):
        if isinstance(p, dict) and p.get('cell') and p['cell'] not in vals:
            errs.append(f'points[{i}].cell 모름: {p["cell"]}')
    raw_ids = set(vals) | {r['cell'] for r in vals.values()}
    for where, t in texts_of(out):
        if not isinstance(t, str):
            continue
        for m in PH.finditer(t):
            vid, when, shape = m.group(1), m.group(2), m.group(3)
            if vid not in vals:
                errs.append(f'{where}: 없는 칸 {{{vid}.{when}}}')
            elif value_of(vals[vid], when) is None:
                errs.append(f'{where}: 값 없는 자리 {{{vid}.{when}}}')
            if shape and shape not in SHAPES:
                errs.append(f'{where}: 모르는 모양 {shape}')
        rest = PH.sub(' ', t)
        if re.search(r'\{[^}]*\}', rest):
            errs.append(f'{where}: 자리표 모양 틀림 {re.search(r"{[^}]*}", rest).group(0)[:40]}')
        stripped = rest
        for pat in ALLOWED_NUM:
            stripped = re.sub(r'(?<![\d.,])' + pat, ' ', stripped)
        if re.search(r'\d', stripped):
            errs.append(f'{where}: 숫자를 직접 씀 「{re.search(r".{0,12}\d.{0,12}", stripped).group(0).strip()}」')
        for b in BANNED:
            if b in rest:
                errs.append(f'{where}: 쓰지 않는 말 「{b}」')
        for rid in raw_ids:
            if re.search(r'(?<![A-Za-z0-9_{.])' + re.escape(rid) + r'(?![A-Za-z0-9_])', rest) and '_' in rid:
                errs.append(f'{where}: 칸 id를 문장에 씀 「{rid}」')
        for q in re.findall(r'[“"]([^”"]+)[”"]', rest):
            if len(q.split()) >= 15:
                errs.append(f'{where}: 인용 15단어 넘음')
        filled = fill(t, vals, strict=False)
        for s in re.split(r'(?<=[.?다])\s+', filled):
            if len(s) > 90:
                warns.append(f'{where}: 긴 문장 {len(s)}자')
    if len(pts or []) > 6:
        warns.append(f'points {len(pts)}개(6개 안 권장)')
    return errs, warns


def fill(t, vals, strict=True):
    def rep(m):
        vid, when, shape = m.group(1), m.group(2), m.group(3)
        row = vals.get(vid)
        v = value_of(row, when) if row else None
        if v is None:
            if strict:
                raise KeyError(f'{vid}.{when}')
            return '–'
        return fmt(v, shape or row.get('shape') or 'n', when)
    return PH.sub(rep, t)


def filled(out, vals):
    o = json.loads(json.dumps(out, ensure_ascii=False))
    o['head'] = fill(o['head'], vals)
    o['against'] = fill(o['against'], vals)
    for p in o.get('points') or []:
        p['text'] = fill(p.get('text') or '', vals)
    for n in o.get('next') or []:
        for k in ('what', 'when', 'line'):
            if n.get(k):
                n[k] = fill(n[k], vals)
    return o


def user_block(job, vals, deep):
    show = {k: {kk: r.get(kk) for kk in ('name', 'unit', 'shape', 'now', 'prev', 'yago', 'up', 'down', 'where', 'note') if r.get(kk) is not None}
            for k, r in vals.items()}
    return json.dumps({
        '회사': f"{job.get('name') or job['t']}({job['t']})", '분기': job.get('label'), '보고서': (job.get('period') or {}).get('filed'),
        '이 회사에서 이 칸을 보는 까닭': job.get('cells_why'),
        'values': show,
        '바뀐 문장(직전 보고서 대비)': (deep or {}).get('changed') or [],
        '의혹 후보': (deep or {}).get('concerns') or [],
        '알림': '숫자는 values의 id로 자리표만. 값이 null인 때는 쓰지 않는다.',
    }, ensure_ascii=False, indent=1)


def load_job(key):
    return jl(os.path.join(RP.JOBS, key + '.json')) or jl(os.path.join(REVIEW, 'sim', key + '.json'))


def est_usd(chars_in, out_tokens, model_tier):
    """대략 달러(배치 반값) — 한글 약 1.5자/토큰, 영문 4자/토큰 섞어 2.5자로."""
    mid = CA.tier(model_tier) if CA else {'judge': 'claude-opus-5-6', 'work': 'claude-sonnet-5-6'}[model_tier]
    P = (CA.PRICES if CA else {}).get(mid) or {'in': 4.0, 'out': 20.0}
    return round((chars_in / 2.5 * P['in'] + out_tokens * P['out']) / 1e6 / 2, 4)


def cmd_explain(a):
    job = load_job(a.key)
    if not job:
        sys.exit('일감 없음')
    deep = jl(a.deep or os.path.join(REVIEW, 'deep', a.key + '.json'))
    if not deep:
        sys.exit(f'정독 결과 없음 — {os.path.relpath(a.deep or os.path.join(REVIEW, "deep", a.key + ".json"), HUB)} (s4 뒤에)')
    vals = values_from_deep(deep)
    if job['tier'] == 'code':   # 31위~: 문턱에 걸린 칸만
        flagged = {str(x) for x in (deep.get('flagged') or [])}
        vals = {k: r for k, r in vals.items() if k in flagged or r['cell'] in flagged}
        if not vals:
            print('걸린 칸 없음 — s5 건너뜀')
            if not a.dry:
                _mark(job, 's5_explain', 'skip', '걸린 칸 없음')
            return
    system = open(PROMPT, encoding='utf-8').read()
    ub = user_block(job, vals, deep)
    tier = TIER_MODEL.get(job['tier'], 'work')
    items = [(f"{a.key}|s5", f'{a.key}:s5_explain', tier, [system], [ub], MAX_TOKENS)]
    if a.shadow and tier != 'judge':
        items.append((f"{a.key}|s5sh", f'{a.key}:s5_explain_shadow', 'judge', [system], [ub], MAX_TOKENS))
    if a.dry:
        for it in items:
            print(f"{it[1]}\t{it[2]}\t입력 {len(system) + len(ub)}자\t약 ${est_usd(len(system) + len(ub), 1500, it[2])}(배치)")
        print(f'값 칸 {len(vals)}: {", ".join(vals)}')
        return
    if CA is None:
        sys.exit('claude_api 없음(서버에서)')
    meter = CA.Meter('radar', f"review-{job['tier']}", target=a.key, bucket=BUCKET)
    res = CA.batch(meter, items, bucket=BUCKET, job=OWN_JOB, keys={it[0]: it[1] for it in items})
    for it in items:
        shadow = it[0].endswith('s5sh')
        out, errs, warns, fixed = None, ['답 없음(배치 실패·중복 막기)'], [], False
        if res.get(it[0]):
            try:
                out = CA.parse_json(res[it[0]])
                errs, warns = check(out, vals)
            except Exception as e:
                errs = [f'JSON 못 읽음: {e}']
        if errs and res.get(it[0]):   # 한 번만 고쳐 받기(바로 부르기 — 몇 센트)
            try:
                txt = CA.call(meter, it[1] + ':fix', it[2], [system], [ub, '앞 답이 코드 검사에 걸렸다. 아래를 고친 JSON 하나만 다시 내라.\n'
                              + '\n'.join(errs[:12]) + '\n\n앞 답:\n' + res[it[0]][:6000]], max_tokens=MAX_TOKENS, bucket=BUCKET)
                out = CA.parse_json(txt)
                errs, warns = check(out, vals)
                fixed = True
            except Exception as e:
                errs = errs + [f'고쳐 받기 실패: {type(e).__name__}']
        rec = {'key': a.key, 'step': 's5_explain' + ('_shadow' if shadow else ''), 'model': it[2], 'at': RP.now(),
               'ok': not errs, 'errors': errs, 'warnings': warns, 'fixed_by_retry': fixed,
               'text': filled(out, vals) if (out and not errs) else None, 'raw': out, 'values': vals,
               'usd_run': meter.usd}
        sub = 'shadow' if shadow else 'explain'
        jsave(os.path.join(REVIEW, sub, f"{a.key}{'-s5' if shadow else ''}.json"), rec)
        print(f"{it[1]}: {'통과' if not errs else '실패 ' + '; '.join(errs[:3])}{' (고쳐 받음)' if fixed else ''}")
        if not shadow:
            _mark(job, 's5_explain', 'done' if not errs else 'fail', '; '.join(errs[:2]) if errs else it[2])


def _mark(job, step, state, note=''):
    jp = os.path.join(RP.JOBS, job['key'] + '.json')
    if not os.path.exists(jp):     # 시험본(sim)은 표시 안 함
        return
    j = jl(jp)
    j['steps'][step]['state'] = state
    if note:
        j['steps'][step]['note'] = note[:200]
    j['updated'] = RP.now()
    jsave(jp, j)
    RP.write_index()


SHADOW_PR = """너는 실적 레이더의 정독 검토자다(Opus 길 시험 — 보도자료 몫). 회사: {name}({t}), 분기: {label}.
읽을 것: 아래 8-K 보도자료(EX-99.1) 전문. 10-Q가 나오기 전이라 보도자료에 있는 것만 본다. 숫자는 보도자료 표의 값만, 표·문단 위치를 함께.
볼 칸(회사마다 고른 공식 자료 칸 — 고른 까닭: {why}):
{cells}
할 일: ① 칸마다 보도자료에 있는 이번 값·직전 값(직전 분기·1년 전)·어디(표 이름·문단) — 없는 칸은 now를 null로 ② 다음 분기 가이던스 숫자(범위면 lo·hi) ③ 10-Q가 나오면 꼭 확인할 것(최대 3) — 지표·지금 값·문턱 제안.
출력 JSON: {{"cells":[{{"id","metric","now","prev","yago","unit","where","note"}}],"guide":[{{"item","lo","hi","unit","period","where"}}],"concerns":[{{"q","metric","now","up","down"}}]}}
unit은 usd|usd_m|usd_b|%|days|x|n 가운데. 한국어로, 원문 인용은 15단어 안. 추정은 [추정]. 매수·매도 의견 금지."""


def press_text(a, job):
    if a.press:
        t = open(a.press, encoding='utf-8', errors='ignore').read()
        if a.press.lower().endswith(('.htm', '.html')):
            from sec_docs import to_text
            t = to_text(t)
        return t, a.press
    import watch_numbers as WN   # 서버: SEC에서 가장 최근 실적 8-K 보도자료
    from sec_docs import to_text
    info = WN.ciks().get(job['t'])
    if not info:
        sys.exit('CIK 모름')
    sec = WN.Sec(a.work)
    ek, *_ = WN.pick_target(sec.filings(info['cik']), 'auto')
    if not ek or ek['filed'] < ((job.get('period') or {}).get('announced') or '')[:10]:
        sys.exit(f"이번 분기 실적 8-K가 아직 없음(최근 {ek and ek['filed']})")
    html, url = sec.ex99(ek)
    if not html:
        sys.exit('보도자료 첨부 못 찾음')
    return to_text(html), url


def cmd_shadow_pr(a):
    job = load_job(a.key)
    if not job:
        sys.exit('일감 없음')
    F = jl(os.path.join(HERE, 'review_fields.json'), {}) or {}
    cells = '\n'.join(f"- {c}: {F['cells'][c]['name']} ({F['cells'][c]['src']})" for c in job['cells'] if c in F.get('cells', {}))
    prompt = SHADOW_PR.format(name=job.get('name') or job['t'], t=job['t'], label=job.get('label'), why=job.get('cells_why'), cells=cells)
    if a.dry and not a.press:
        text, src = '(서버에서 SEC 보도자료를 받아 넣음 — 보통 2만~4만 자)', 'sec'
        n_in = len(prompt) + 30000
    else:
        text, src = press_text(a, job)
        n_in = len(prompt) + len(text)
    items = [(f'{a.key}|s4sh', f'{a.key}:s4_shadow_pr', 'judge', [prompt], [(text[:120000], True), '위 보도자료로 JSON 하나만.'], 6000)]
    if a.dry:
        print(f"{items[0][1]}\tjudge 배치\t입력 약 {n_in}자\t약 ${est_usd(n_in, 3000, 'judge')}\t출처 {src}")
        return
    if CA is None:
        sys.exit('claude_api 없음(서버에서)')
    meter = CA.Meter('radar', 'review-opus-shadow', target=a.key, bucket=BUCKET)
    res = CA.batch(meter, items, bucket=BUCKET, job=OWN_JOB, keys={items[0][0]: items[0][1]})
    raw = res.get(items[0][0])
    try:
        out = CA.parse_json(raw)
    except Exception as e:
        out = {'error': f'{type(e).__name__}: {str(e)[:160]}'}
    rec = {'key': a.key, 'step': 's4_shadow_pr', 'model': 'judge', 'at': RP.now(), 'src': src, 'out': out,
           'usd_run': meter.usd}
    jsave(os.path.join(REVIEW, 'shadow', f'{a.key}-s4pr.json'), rec)
    print(f"{items[0][1]}: {'받음' if raw else '답 없음'} · ${rec['usd_run']}")


def cmd_check(a):
    out, vals = jl(a.out), jl(a.vals)
    vals = vals.get('values', vals) if isinstance(vals, dict) else {}
    if vals and 'cells' in vals:
        vals = values_from_deep(vals)
    e, w = check(out, vals)
    print(json.dumps({'errors': e, 'warnings': w, 'filled': filled(out, vals) if not e else None}, ensure_ascii=False, indent=1))


def cmd_selftest(a):
    deep = {'cells': [
        {'id': 'inv_mix', 'metric': 'inv_days', 'now': 158, 'prev': 150, 'yago': 140, 'unit': 'days', 'where': '재고 주석'},
        {'id': 'inv_mix', 'metric': 'inv_usd', 'now': 8.9, 'prev': 8.7, 'unit': 'usd_b'},
        {'id': 'conc', 'now': 18.5, 'prev': 16.0, 'unit': '%'},
        {'id': 'geo', 'now': None, 'prev': 12.0, 'unit': '%'}],
        'concerns': [{'q': '재고 일수', 'metric': 'inv_days', 'now': 158, 'up': 170, 'down': 140}]}
    v = values_from_deep(deep)
    good = {'head': '재고 일수가 {inv_days.now}로 직전 분기보다 {inv_days.d_prev} 늘어 메모리 주기 꺾임 신호가 먼저 나왔다.',
            'points': [{'cell': 'inv_days', 'text': '1년 전 {inv_days.yago}보다 길다. 평가손이 뒤따르는지가 다음 분기를 가른다.'},
                       {'cell': 'conc', 'text': '큰 고객 비중이 {conc.now}로 {conc.d_prev} 올랐다. HBM 납품이 한 곳에 몰린다는 뜻이다.'}],
            'against': '재고가 HBM 원재료 위주라면 수요 둔화가 아니라 증설 준비일 수 있다(추정).',
            'next': [{'what': '재고 일수', 'when': '2분기 10-Q', 'line': '{inv_days.up} 넘으면 경고'}]}
    bad = {'head': '재고가 158일로 컨센서스를 넘었다!', 'points': [{'cell': 'geo', 'text': 'inv_mix 칸은 {geo.now}다.'}],
           'against': '', 'next': []}
    e1, w1 = check(good, v)
    e2, _ = check(bad, v)
    assert not e1, e1
    assert any('숫자를 직접' in x for x in e2) and any('컨센서스' in x for x in e2) and any('값 없는' in x for x in e2) \
        and any('칸 id' in x for x in e2) and any('against' in x for x in e2), e2
    f = filled(good, v)
    assert '158일' in f['head'] and '5.3%' in f['head'] and '18.5%' in f['points'][1]['text'] and '2.5%p' in f['points'][1]['text'] \
        and '170일' in f['next'][0]['line'], f
    assert fmt(8.9e9, 'usd') == '89억 달러'
    print('자리표·검사 시험 통과')
    print(' 좋은 답 →', f['head'])
    print(' 나쁜 답 걸림', len(e2), '건:', '; '.join(e2[:5]))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest='cmd', required=True)
    p = sp.add_parser('explain'); p.add_argument('key'); p.add_argument('--deep'); p.add_argument('--shadow', action='store_true')
    p.add_argument('--dry', action='store_true'); p.set_defaults(f=cmd_explain)
    p = sp.add_parser('shadow-pr'); p.add_argument('key'); p.add_argument('--press'); p.add_argument('--work', default='_w')
    p.add_argument('--dry', action='store_true'); p.set_defaults(f=cmd_shadow_pr)
    p = sp.add_parser('check'); p.add_argument('out'); p.add_argument('vals'); p.set_defaults(f=cmd_check)
    p = sp.add_parser('selftest'); p.set_defaults(f=cmd_selftest)
    a = ap.parse_args()
    a.f(a)


if __name__ == '__main__':
    main()
