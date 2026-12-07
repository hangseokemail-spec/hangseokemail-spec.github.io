#!/usr/bin/env python3
"""석스 브리프 검사·잠금·수정판 (계약 core/brief/CONTRACT.md, 실행서 판정 3·10·11, S2 3절).

    python3 core/brief/lock.py --pre    [--ed 2026-12-08] [--front F] [--brief B] [--soft]   # 08:05·08:12 검사 → check/<판>-<HHMM>.json
    python3 core/brief/lock.py --lock   [--ed …] [--cards am.json pm.json] [--fetch]          # 08:20 숫자 끼우고 locked/<판>.json
    python3 core/brief/lock.py --revise --what "핫이슈 3 숫자 고침" [--ed …]                  # 공개 뒤 수정판(다시 잠그고 release --revise)
    python3 core/brief/lock.py --verify [--ed …]                                              # 잠근 판이 있고 공개해도 되나(brief-switch가 씀)

검사(--pre)가 막는 것(고칠 것 = errors):
  ① 손으로 친 숫자 — 사실 칸(fact·numrow·tape)의 맨숫자(의미 칸은 경고). 숫자는 ⟦series|measure|fmt⟧ 토큰만(계약 2절)
  ② ⟦⟧ 남음 — 숫자를 끼워 본 뒤에도 남는 토큰(모양이 틀린 토큰). 잠근 판·공개 판에 ⟦가 있으면 안 됨
  ③ 금지 문장 — Front의 매수·매도·비중 권유(그 판단은 Brief 노출 칸에서만), 목표가 숫자, 계좌·보유 종목, 화면 안내 문구
  ④ 축 밖 3 — 핫이슈 중 세 축(ai·semi·cyber) 밖이 3건 이상(편협 방지 결정 11)
  ⑤ 빈 칸 — summary·오늘의 의미·핫이슈 수·핫이슈의 제목/사실/의미·반대로 보면 would_show·노출 셋
  그 밖 경고: 숫자 빠짐(풀에 없음), 의미가 사실보다 짧음, 노출 이탈 ±10%p 넘음, 증권가 반대 시각 0, 예측 줄 모양.
잠금(--lock)은 08:30을 지키려고 ①②③과 'Front 없음'만 막는다(그 밖은 checks.gaps·경고로 남기고 화면이 숨김).
판단(Brief)이 없으면 규칙값만 싣는다(by 규칙값, judgment_missing) — 문장은 코드가 쓰지 않는다(15절).
시험 모드(rehearsal/ON, today.py가 판정)면 core/brief/rehearsal/<판>/에만 읽고 쓴다(outcomes·deviation 안 건드림).
"""
import argparse, copy, datetime as dt, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
KST = dt.timezone(dt.timedelta(hours=9))
MODELS = ('Keel', 'Alpha', 'Spinnaker')
AXES = {'ai', 'semi', 'cyber'}
OPS = {'>', '>=', '<', '<='}
DEV_MAX = 10

# 금지 문장(Front) — 행동 권유는 Brief 노출 칸에서만(계약 4절). 뉴스 말('외국인 매도세')은 막지 않도록 권유 꼴만 잡는다.
BANNED_FRONT = [
    (r'(매수|매도)\s*(하라|해라|하세요|하자|합시다|추천|권유|권고|의견을|를\s*권|할\s*때|타이밍|기회|해야)', '매수·매도 권유'),
    (r'(?<![가-힣])(사라|팔아라|담아라|사세요|파세요|담으세요|사\s*모아라|팔\s*때다|살\s*때다|사\s*둘\s*만하다)(?=[\s.,!?~…」』"\')]|$)', '매수·매도 권유'),
    (r'비중(을|를)?\s*(늘려|줄여|늘리|줄이|확대|축소|높여|낮춰)', '비중 권유'),
    (r'(손절|익절)\s*(하라|하세요|해야|가|선)', '손절·익절 권유'),
    (r'목표\s*(주)?가[^.。\n]{0,10}(\d|\{\{n|⟦)', '목표가 숫자(공개는 방향·변화율만 — 판정 9)'),
]
BANNED_ALL = [
    (r'(내|우리)\s*계좌|보유\s*종목|평가\s*손익', '계좌·보유(공개 판 금지)'),
    (r'준비\s*중|곧\s*공개|업데이트\s*예정|잠시\s*후\s*공개', '화면 안내 문구(15절 — 빈 칸은 숨김)'),
]
TEXT_SKIP = {'_표본', '_설명', 'id', 'pid', 'ed', 'edition', 'asof', 'date', 'by', 'url', 'check', 'base', 'cards', 'card',
             'published_at', 'revisions', 'nums', 'checks', 'event_id', 'tok', 'thread', 'window', 'grade', 'src'}


def now_kst():
    return dt.datetime.now(KST)


def P(*a):
    return os.path.join(HUB, *a)


def jload(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:
        return d


def jdump(o, p):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8').write(json.dumps(o, ensure_ascii=False, indent=1) + '\n')


def say(*a):
    print(*a, flush=True)


# ── 판·모드 ──
def decide(ed_arg):
    """{'edition','asof','mode','turn','dir'} — today.py(B)가 있으면 그 판정, 없으면 오늘 KST."""
    info = None
    if os.path.exists(os.path.join(HERE, 'today.py')):
        args = [sys.executable, os.path.join(HERE, 'today.py'), '--slot', 'lock', '--json']
        r = subprocess.run(args, capture_output=True, text=True, cwd=HUB)
        for line in (r.stdout or '').splitlines():
            if line.strip().startswith('{'):
                try:
                    info = json.loads(line)
                except ValueError:
                    pass
    if os.environ.get('REHEARSAL') == '1':
        info = dict(info or {}, mode='rehearsal', turn=True)
    info = info or {}
    ed = ed_arg or info.get('edition') or now_kst().date().isoformat()
    mode = info.get('mode', 'live')
    turn = True if ed_arg else info.get('turn', True)
    asof = info.get('asof') if info.get('edition') == ed else None
    if not asof:
        asof = (dt.date.fromisoformat(ed) - dt.timedelta(days=1)).isoformat()
    d = P('core', 'brief', 'rehearsal', ed) if mode == 'rehearsal' else None
    return {'edition': ed, 'asof': asof, 'mode': mode, 'turn': turn, 'rdir': d}


def paths(ctx):
    ed = ctx['edition']
    if ctx['mode'] == 'rehearsal':
        r = ctx['rdir']
        return {'front': os.path.join(r, 'front.json'), 'brief': os.path.join(r, 'brief.json'),
                'locked': os.path.join(r, 'locked.json'), 'check': lambda hm: os.path.join(r, f'check-{hm}.json')}
    return {'front': P('core', 'brief', 'hold', ed, 'front.json'), 'brief': P('core', 'brief', 'hold', ed, 'brief.json'),
            'locked': P('core', 'brief', 'locked', f'{ed}.json'),
            'check': lambda hm: P('core', 'brief', 'check', f'{ed}-{hm}.json')}


# ── 합치기 ──
def merge(front_doc, brief_doc, ctx):
    """대기판 둘 → 계약 3절 겉봉 하나(아직 토큰 그대로)."""
    f = front_doc or {}
    b = brief_doc or {}
    doc = {'v': 1, 'edition': ctx['edition'], 'no': f.get('no') or b.get('no'),
           'asof': f.get('asof') or b.get('asof') or ctx['asof'], 'state': 'hold',
           'published_at': None, 'revisions': [],
           'summary': f.get('summary') or b.get('summary') or '',
           'nums': {}, 'checks': {},
           'front': copy.deepcopy(f.get('front') or {}), 'brief': copy.deepcopy(b.get('brief')) if b.get('brief') else None}
    return doc


def walk_text(node, fn, path=()):
    if isinstance(node, dict):
        for k, v in node.items():
            if k not in TEXT_SKIP:
                walk_text(v, fn, path + (k,))
    elif isinstance(node, list):
        for i, v in enumerate(node):
            walk_text(v, fn, path + (i,))
    elif isinstance(node, str):
        fn(node, path)


def dotted(path):
    return '.'.join(str(p) for p in path)


# ── 검사 ──
def check(doc, ctx, min_off=3, min_hot=None, trial_fill=True, cards=None, fetch=False):
    """(errors, warnings, info) — errors는 [{'what','where','detail'}]."""
    import numfill
    errs, warns, info = [], [], {}
    E = lambda what, where='', detail='': errs.append({'what': what, 'where': where, 'detail': detail})
    W = lambda what, where='', detail='': warns.append({'what': what, 'where': where, 'detail': detail})
    front = doc.get('front') or {}
    brief = doc.get('brief')

    if not front:
        E('Front 없음', 'front', '대기판 front.json이 없거나 비었음')

    # ① 손으로 친 숫자
    for x in numfill.scan_bare({'summary': doc.get('summary', ''), 'front': front, 'brief': brief or {}}):
        (E if x['level'] == 'fail' else W)('손으로 친 숫자' + ('' if x['level'] == 'fail' else '(의미 칸 — 토큰으로 바꾸기 권함)'),
                                          x['path'], ', '.join(x['nums']))

    # ② ⟦⟧ 남음(끼워 본 뒤에도 남는 토큰 = 모양이 틀림) + 숫자 빠짐(경고)
    if trial_fill:
        out, nums, errors = numfill.fill({'summary': doc.get('summary', ''), 'front': front, 'brief': brief or {}},
                                         doc.get('asof') or ctx['asof'], cards=cards, fetch=fetch)
        left = []
        walk_text(out, lambda s, p: left.append((dotted(p), s)) if ('⟦' in s or '⟧' in s) else None)
        for where, s in left:
            E('⟦⟧ 남음(토큰 모양이 틀림)', where, re.findall(r'⟦[^⟧]*⟧?|⟧', s)[:3])
        for e in errors:
            W('숫자 빠짐(풀에 없음 — 잠금 때 [숫자 빠짐]으로 남음)', e['tok'], e['why'])
        info['nums'] = len(nums)
        info['missing_nums'] = len(errors)

    # ③ 금지 문장
    banned = 0

    def ban(s, p):
        nonlocal banned
        rules = BANNED_ALL + (BANNED_FRONT if p and p[0] in ('front', 'summary') else [])
        if len(p) > 1 and p[0] == 'front' and p[1] == 'street':  # 증권사 의견을 옮긴 칸 — 권유 규칙은 빼고 목표가 숫자만(판정 9)
            rules = BANNED_ALL + [r for r in BANNED_FRONT if r[1].startswith('목표가')]
        for pat, why in rules:
            m = re.search(pat, s)
            if m:
                banned += 1
                E('금지 문장 — ' + why, dotted(p), s[max(0, m.start() - 12): m.end() + 12])
    walk_text({'summary': doc.get('summary', ''), 'front': front}, ban)
    walk_text({'brief': brief or {}}, lambda s, p: [ban(s, p)] if any(re.search(x, s) for x, _ in BANNED_ALL) else None)
    info['banned'] = banned

    # ④ 축 밖
    hot = front.get('hot') or []
    off = 0
    for i, h in enumerate(hot):
        ax = h.get('axis') or []
        bad = [a for a in ax if a not in AXES]
        if bad:
            E('축 이름이 틀림(ai·semi·cyber만)', f'front.hot.{i}.axis', bad)
        if h.get('off_axis') and ax:
            E('off_axis인데 축이 있음', f'front.hot.{i}', ax)
        if h.get('off_axis') or not ax:
            off += 1
    info['off_axis'] = off
    if hot and off < min_off:
        E(f'축 밖 {min_off}건 미만(편협 방지)', 'front.hot', f'{off}건')

    # ⑤ 빈 칸
    gaps = []
    need_hot = min_hot if min_hot is not None else (4 if ctx['mode'] == 'rehearsal' else 8)
    if not (doc.get('summary') or '').strip():
        gaps.append(('summary', True))
    m = front.get('meaning') or {}
    if not (m.get('line') or '').strip():
        gaps.append(('front.meaning.line', True))
    if not (m.get('why') or '').strip():
        gaps.append(('front.meaning.why', False))
    if front and len(hot) < need_hot:
        gaps.append((f'front.hot({len(hot)}/{need_hot})', True))
    for i, h in enumerate(hot):
        for k in ('title', 'meaning'):
            if not (h.get(k) or '').strip():
                gaps.append((f'front.hot.{i}.{k}', True))
        if not h.get('fact'):
            gaps.append((f'front.hot.{i}.fact', True))
        fl = sum(len(x) for x in h.get('fact') or [] if isinstance(x, str))
        if h.get('meaning') and fl and len(h['meaning']) <= fl:
            W('의미가 사실보다 짧음(사실 왼쪽·의미 오른쪽이 더 길게)', f'front.hot.{i}', f'의미 {len(h["meaning"])}자 ≤ 사실 {fl}자')
    st = front.get('street') or []
    if front and not st:
        gaps.append(('front.street', False))
    diff = sum(1 for s in st if s.get('same_as_us') is False)
    info['street_diff'] = diff
    if st and not diff and not (doc.get('checks') or {}).get('street_note'):
        W('증권가 반대 시각 0편', 'front.street', 'same_as_us:false 1편↑ 또는 checks.street_note')
    c = front.get('contra') or {}
    if front and not (c.get('text') or '').strip():
        gaps.append(('front.contra.text', False))
    if front and not (c.get('would_show') or '').strip():
        gaps.append(('front.contra.would_show', True))
    if brief is None:
        W('판단(Brief) 없음 — 잠금 때 규칙값만 실음', 'brief', '')
    else:
        ex = brief.get('exposure') or {}
        for mname in MODELS:
            e = ex.get(mname)
            if not isinstance(e, dict) or not isinstance(e.get('rule'), (int, float)):
                gaps.append((f'brief.exposure.{mname}', True))
                continue
            if isinstance(e.get('brief'), (int, float)) and abs(e['brief'] - e['rule']) > DEV_MAX:
                W(f'노출 이탈 ±{DEV_MAX}%p 넘음(잠금 때 자름)', f'brief.exposure.{mname}', f"규칙 {e['rule']} → 판단 {e['brief']}")
    for g, hard in gaps:
        (E if hard else W)('빈 칸', g, '')
    info['gaps'] = [g for g, _ in gaps]

    # 예측 줄 모양
    bad_preds = 0
    for where, lst in (('front.preds', front.get('preds') or []), ('brief.preds', (brief or {}).get('preds') or [])):
        for i, pr in enumerate(lst):
            why = pred_problem(pr)
            if why:
                bad_preds += 1
                W('예측 줄 모양이 틀림(등록 안 함)', f'{where}.{i}', why)
    info['bad_preds'] = bad_preds
    return errs, warns, info


def pred_problem(pr):
    if not isinstance(pr, dict) or not pr.get('id') or not pr.get('claim'):
        return 'id·claim 없음'
    if pr.get('area') == 'explore':
        return None
    ck = pr.get('check') or {}
    miss = [k for k in ('series', 'op', 'value', 'by') if ck.get(k) in (None, '')]
    if miss:
        return 'check 칸 빠짐: ' + ','.join(miss)
    if ck['op'] not in OPS:
        return f"op {ck['op']}"
    if ck.get('measure') == 'rel' and not ck.get('vs'):
        return 'measure rel인데 vs 없음'
    try:
        dt.date.fromisoformat(str(ck['by']))
    except ValueError:
        return f"by 날짜 {ck['by']}"
    return None


def report(errs, warns, info, head):
    say(f"{head} · 고칠 것 {len(errs)} · 경고 {len(warns)} · 숫자 {info.get('nums', '-')}개(빠짐 {info.get('missing_nums', '-')}) "
        f"· 축 밖 {info.get('off_axis', '-')} · 증권가 반대 {info.get('street_diff', '-')} · 금지 {info.get('banned', 0)}")
    for e in errs:
        say(f"  [고칠 것] {e['what']} — {e['where']} {e['detail'] if e['detail'] else ''}".rstrip())
    for w in warns[:30]:
        say(f"  [경고] {w['what']} — {w['where']} {w['detail'] if w['detail'] else ''}".rstrip())


# ── 규칙값 ──
def rule_today(asof):
    """core/model/target/today.json → {모델: 노출 %} (그 날짜가 asof일 때만, 아니면 None)."""
    t = jload(P('core', 'model', 'target', 'today.json'))
    if not t or not t.get('portfolios'):
        return None, None
    out = {}
    for mname in MODELS:
        e = (t['portfolios'].get(mname) or {}).get('exposure')
        if isinstance(e, (int, float)):
            out[mname] = round(e * 100)
    return out, t.get('date')


def settle_brief(doc, ctx, warns_extra):
    """판단 칸을 정리: 규칙값 대체판·rule을 코드 값으로·dev_pp 다시 셈·±10 자름. 문장은 쓰지 않는다."""
    rules, rdate = rule_today(doc['asof'])
    use_rules = rules if rules and rdate == doc['asof'] else None
    if rules and rdate != doc['asof']:
        warns_extra.append({'what': '규칙값 날짜가 판 기준일과 다름(대기판 rule 그대로 씀)', 'where': 'core/model/target/today.json',
                            'detail': f'{rdate} ≠ {doc["asof"]}'})
    b = doc.get('brief')
    if not b:
        ex = {m: {'rule': (use_rules or rules or {}).get(m), 'sib': [], 'brief': (use_rules or rules or {}).get(m), 'dev_pp': 0,
                  'why': '', 'pid': None} for m in MODELS}
        b = {'regime': {'name': '', 'pctile': None, 'why': ''}, 'exposure': ex, 'todo': [],
             'by': '규칙값', 'fallback': False, 'judgment_missing': True, 'lock': False, 'preds': []}
        doc['brief'] = b
        return []
    clipped = []
    ex = b.setdefault('exposure', {})
    for m in MODELS:
        e = ex.get(m) if isinstance(ex.get(m), dict) else {}
        if use_rules and m in use_rules:
            e['rule'] = use_rules[m]
        if not isinstance(e.get('rule'), (int, float)) and rules and m in rules:
            e['rule'] = rules[m]
        if not isinstance(e.get('brief'), (int, float)):
            e['brief'] = e.get('rule')
            b['judgment_missing'] = True
        if isinstance(e.get('rule'), (int, float)) and isinstance(e.get('brief'), (int, float)):
            d = e['brief'] - e['rule']
            if abs(d) > DEV_MAX:
                e['brief'] = e['rule'] + (DEV_MAX if d > 0 else -DEV_MAX)
                clipped.append(m)
            e['dev_pp'] = e['brief'] - e['rule']
        e.setdefault('sib', [])
        e.setdefault('why', '')
        e.setdefault('pid', None)
        ex[m] = e
    b.setdefault('by', '의장')
    b.setdefault('lock', False)
    return clipped


def next_no(ed):
    idx = jload(P('core', 'brief', 'editions', 'index.json'), {}) or {}
    issues = idx.get('issues') or []
    for x in issues:
        if x.get('edition') == ed:
            return x.get('no')
    return len([x for x in issues if x.get('edition', '') < ed]) + 1


def upsert_jsonl(path, rows, key, mine=lambda r: True):
    """같은 열쇠의 줄(mine이 참인 줄만)은 새 줄로 바꾸고 나머지는 그대로 — 다시 잠가도 한 판에 한 줄. (바꾼 수, 더한 수)."""
    keys = {key(r) for r in rows}
    keep, replaced = [], 0
    if os.path.exists(path):
        for line in open(path, encoding='utf-8'):
            if not line.strip():
                continue
            try:
                r = json.loads(line)
            except ValueError:
                keep.append(line.rstrip('\n'))
                continue
            if mine(r) and key(r) in keys:
                replaced += 1
                continue
            keep.append(line.rstrip('\n'))
    if rows:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f:
            for l in keep:
                f.write(l + '\n')
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + '\n')
    return replaced, len(rows) - replaced


# ── 명령 ──
def draft_meaning(ctx):
    """편집장 결과 draft/<판>/meaning.json = {"meaning":{…},"summary":"…","preds":[…]} (RUN-judge 27·42줄)."""
    if ctx['mode'] == 'rehearsal':
        cands = [os.path.join(ctx['rdir'], 'meaning.json'), os.path.join(ctx['rdir'], 'draft', 'meaning.json')]
    else:
        cands = [P('core', 'brief', 'draft', ctx['edition'], 'meaning.json')]
    for c in cands:
        d = jload(c)
        if isinstance(d, dict) and (d.get('meaning') or d.get('summary')):
            return d
    return None


def fold_meaning(f, dm):
    """대기판 front의 meaning·summary가 비었으면 편집장 meaning.json으로 채운다(있는 글은 덮지 않음). preds는 id가 없던 것만 더함."""
    if not dm:
        return f, False
    f = copy.deepcopy(f) if f else {}
    fr = f.setdefault('front', {})
    used = False
    if not ((fr.get('meaning') or {}).get('line') or '').strip() and isinstance(dm.get('meaning'), dict) and dm['meaning'].get('line'):
        fr['meaning'] = dm['meaning']
        used = True
    if not (f.get('summary') or '').strip() and dm.get('summary'):
        f['summary'] = dm['summary']
        used = True
    have = {x.get('id') for x in fr.get('preds') or [] if isinstance(x, dict)}
    add = [x for x in dm.get('preds') or [] if isinstance(x, dict) and x.get('id') not in have]
    if add:
        fr['preds'] = (fr.get('preds') or []) + add
        used = True
    return f, used


def load_holds(a, ctx):
    pa = paths(ctx)
    f = jload(a.front or pa['front'])
    b = jload(a.brief or pa['brief'])
    f, used = fold_meaning(f, None if a.front else draft_meaning(ctx))
    if used:
        say('편집장 meaning.json을 대기판 Front에 합침(빈 칸만)')
    return f, b, pa


def cmd_pre(a, ctx):
    f, b, pa = load_holds(a, ctx)
    doc = merge(f, b, ctx)
    errs, warns, info = check(doc, ctx, a.min_off, a.min_hot, cards=load_cards(a.cards), fetch=a.fetch)
    t = now_kst()
    res = {'edition': ctx['edition'], 'mode': ctx['mode'], 'at': t.isoformat(timespec='seconds'), 'ok': not errs,
           'errors': errs, 'warnings': warns, 'info': info, 'by': 'lock.py --pre'}
    if not a.no_write:
        out = a.out or pa['check'](t.strftime('%H%M'))
        jdump(res, out)
        say('검사 결과:', os.path.relpath(out, HUB))
    report(errs, warns, info, f"검사 {ctx['edition']}({'시험' if ctx['mode'] == 'rehearsal' else '실전'})")
    return 0 if (not errs or a.soft) else 1


def load_cards(ps):
    if not ps:
        return None
    import numfill
    return numfill.load_cards([p for p in ps if os.path.exists(p)])


def build_locked(a, ctx, revise_what=None):
    """(잠근 판 doc 또는 None, errs, warns, info)."""
    import numfill
    f, b, pa = load_holds(a, ctx)
    if not f:
        return None, [{'what': 'Front 대기판 없음', 'where': pa['front'], 'detail': ''}], [], {}, pa
    doc = merge(f, b, ctx)
    cards = load_cards(a.cards)
    errs, warns, info = check(doc, ctx, a.min_off, a.min_hot, trial_fill=False, cards=cards, fetch=a.fetch)
    # 잠금은 ①②③·Front 없음만 막는다(08:30을 지킴) — 축 밖·빈 칸은 경고로 낮춤
    hard = [e for e in errs if e['what'].startswith(('손으로 친 숫자', '금지 문장', 'Front 없음', '축 이름이 틀림'))]
    soft = [dict(e, what=e['what'] + '(잠금은 진행)') for e in errs if e not in hard]
    warns = soft + warns
    clipped = settle_brief(doc, ctx, warns)
    filled = numfill.fill_doc(doc, doc['asof'], cards=cards, fetch=a.fetch)
    left = []
    walk_text({k: filled.get(k) for k in ('summary', 'front', 'brief')}, lambda s, p: left.append(dotted(p)) if ('⟦' in s or '⟧' in s) else None)
    for where in left:
        hard.append({'what': '⟦⟧ 남음(숫자 끼운 뒤에도 토큰이 남음)', 'where': where, 'detail': ''})
    if hard:
        return None, hard, warns, info, pa
    ck = filled['checks']
    ck.update({'off_axis': info.get('off_axis', 0), 'street_diff': info.get('street_diff', 0), 'banned': 0,
               'preds': 'ok' if not info.get('bad_preds') else f"bad:{info['bad_preds']}", 'gaps': info.get('gaps', []),
               'dev_clipped': clipped, 'warnings': len(warns), 'by': 'lock.py',
               'locked_at': now_kst().isoformat(timespec='seconds')})
    filled['state'] = 'locked'
    filled['no'] = next_no(ctx['edition'])  # 대기판의 no는 믿지 않는다(지난 호 목록에서 셈)
    if revise_what is not None:
        pub = jload(P('core', 'brief', 'editions', f"{ctx['edition']}.json")) or {}
        filled['no'] = pub.get('no') or filled['no']
        filled['published_at'] = pub.get('published_at')
        filled['revisions'] = (pub.get('revisions') or []) + [{'at': now_kst().isoformat(timespec='minutes'), 'what': revise_what}]
        filled['state'] = 'revised'
    return filled, [], warns, info, pa


def register(doc, ctx):
    """예측 → core/fusion/outcomes.jsonl, 노출 이탈 → core/brief/deviation.jsonl (실전만, 같은 id·판은 한 번)."""
    if ctx['mode'] == 'rehearsal':
        return (0, 0), (0, 0)
    at = now_kst().isoformat(timespec='minutes')
    preds = []
    for lst in ((doc.get('front') or {}).get('preds') or [], (doc.get('brief') or {}).get('preds') or []):
        for pr in lst:
            if not pred_problem(pr):
                preds.append(dict(pr, kind='predict', ed=ctx['edition'], at=at))
    n1 = upsert_jsonl(P('core', 'fusion', 'outcomes.jsonl'), preds, lambda r: r.get('id'),
                      mine=lambda r: r.get('kind') == 'predict' and r.get('ed') == ctx['edition'])
    rows = []
    for m, e in ((doc.get('brief') or {}).get('exposure') or {}).items():
        if isinstance(e, dict):
            rows.append({'ed': ctx['edition'], 'model': m, 'rule': e.get('rule'), 'sib': e.get('sib', []), 'brief': e.get('brief'),
                         'dev_pp': e.get('dev_pp'), 'why': e.get('why', ''), 'pid': e.get('pid'),
                         'by': (doc.get('brief') or {}).get('by', '')})
    n2 = upsert_jsonl(P('core', 'brief', 'deviation.jsonl'), rows, lambda r: (r.get('ed'), r.get('model')))
    return n1, n2


def cmd_lock(a, ctx, revise_what=None):
    doc, hard, warns, info, pa = build_locked(a, ctx, revise_what)
    head = f"{'수정판' if revise_what is not None else '잠금'} {ctx['edition']}({'시험' if ctx['mode'] == 'rehearsal' else '실전'})"
    if doc is None:
        report(hard, warns, info, head + ' — 막힘, 잠근 판 안 씀')
        return 1
    jdump(doc, pa['locked'])
    n1, n2 = register(doc, ctx)
    report([], warns, dict(info, nums=len(doc.get('nums') or {}), missing_nums=len(doc['checks'].get('missing_nums') or [])), head)
    say(f"잠근 판: {os.path.relpath(pa['locked'], HUB)} · 제{doc['no']}호 · 판단 {doc['brief'].get('by')}"
        f"{' (판단 빠짐)' if doc['brief'].get('judgment_missing') else ''} · 예측 장부 새 {n1[1]}·바꿈 {n1[0]} · 이탈 장부 새 {n2[1]}·바꿈 {n2[0]}"
        f"{' · 이탈 자름 ' + ','.join(doc['checks']['dev_clipped']) if doc['checks']['dev_clipped'] else ''}")
    return 0


def cmd_revise(a, ctx):
    if ctx['mode'] != 'rehearsal' and not os.path.exists(P('core', 'brief', 'editions', f"{ctx['edition']}.json")):
        say(f"공개 판 없음({ctx['edition']}) — 수정판은 공개 뒤에만. 공개 전이면 --lock")
        return 1
    rc = cmd_lock(a, ctx, revise_what=a.what or '수정')
    if rc:
        return rc
    args = [sys.executable, os.path.join(HERE, 'release.py'), ctx['edition'], '--revise']
    r = subprocess.run(args, cwd=HUB, text=True)
    return r.returncode


def cmd_verify(a, ctx):
    pa = paths(ctx)
    d = jload(pa['locked'])
    if not d:
        say(f"잠근 판 없음({ctx['edition']})")
        return 1
    s = json.dumps({k: d.get(k) for k in ('summary', 'front', 'brief')}, ensure_ascii=False)
    bad = []
    if '⟦' in s or '⟧' in s:
        bad.append('⟦⟧ 남음')
    if not (d.get('front') or {}).get('hot'):
        bad.append('핫이슈 없음')
    if not ((d.get('front') or {}).get('meaning') or {}).get('line'):
        bad.append('오늘의 의미 없음')
    if d.get('edition') != ctx['edition']:
        bad.append(f"판 날짜 다름 {d.get('edition')}")
    if bad:
        say('잠근 판 검사 실패: ' + ', '.join(bad))
        return 1
    say(f"잠근 판 통과({ctx['edition']}, 제{d.get('no')}호, 숫자 {len(d.get('nums') or {})}개)")
    return 0


def main():
    ap = argparse.ArgumentParser(description='석스 브리프 검사·잠금·수정판')
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--pre', action='store_true')
    g.add_argument('--lock', action='store_true')
    g.add_argument('--revise', action='store_true')
    g.add_argument('--verify', action='store_true')
    ap.add_argument('--ed', help='판 날짜(기본: today.py 판정, 없으면 오늘 KST)')
    ap.add_argument('--front', help='Front 대기판 파일(기본 hold/<판>/front.json)')
    ap.add_argument('--brief', help='Brief 대기판 파일(기본 hold/<판>/brief.json)')
    ap.add_argument('--cards', nargs='*', help='카드 묶음(⟦card:…⟧용, 없는 파일은 건너뜀)')
    ap.add_argument('--fetch', action='store_true', help='풀에 없는 시세를 직접 받음(클라우드 시험용)')
    ap.add_argument('--min-off', type=int, default=3)
    ap.add_argument('--min-hot', type=int)
    ap.add_argument('--what', help='--revise: 무엇을 고쳤나(판 머리 수정판 칩)')
    ap.add_argument('--out', help='--pre 결과 파일')
    ap.add_argument('--no-write', action='store_true', help='--pre 결과 파일을 쓰지 않음')
    ap.add_argument('--soft', action='store_true', help='--pre: 고칠 것이 있어도 끝 코드 0(서버 작업용 — 결과 파일이 알림)')
    a = ap.parse_args()
    ctx = decide(a.ed)
    if not ctx['turn']:
        say(f"오늘은 브리프 판이 아님({ctx['edition']}) — 할 일 없음")
        return 0
    if a.pre:
        return cmd_pre(a, ctx)
    if a.lock:
        return cmd_lock(a, ctx)
    if a.revise:
        return cmd_revise(a, ctx)
    return cmd_verify(a, ctx)


if __name__ == '__main__':
    sys.exit(main())
