#!/usr/bin/env python3
"""석스 브리프 아침 소화 — fast 덩이 합치기 (S2 2절 ① 2단계 · CONTRACT 10절, 2026-12-07 B 공정).

흐름(예약 ① 「석스 소화」 am):
  brief-clean(서버) → seoks-ledger digest/clean/<날짜>-am/chunk-N.jsonl(+clean.done)
  → fast 일꾼 3~4명이 덩이 하나씩 읽고 digest/day/<날짜>/triage/cls-N.tsv (`id<TAB>축<TAB>중요<TAB>주제`, 상·중·하만 — 버림은 안 적음)
  → **triage.py merge** → digest/day/<날짜>/triage/judge_input.txt(judge 1명 몫) + merged.json(select.py fringe 재료)
  → judge가 사건 카드·요지 → digest/day/<날짜>/am.json·gist.json

덩이 줄 모양(둘 다 받음): jsonl 한 줄 {id, src, ch, views, dup, text, link, url, time} · 또는 news-data shadow_triage 꼴
`id<TAB>조회<TAB>겹침<TAB>앞부분` + 같은 폴더 index.json.
축 이름: ai·semi·cyber(세 축) · macro·policy·geo·energy·consumer·bio·china·eujp(창문 8) · corp·kr·etc.

    python3 core/brief/tools/triage.py prompts --date 2026-12-08 [--root <seoks-ledger>] [--clean <폴더>]   # fast 지시문(덩이마다)
    python3 core/brief/tools/triage.py merge   --date 2026-12-08 [--root <seoks-ledger>] [--clean <폴더>] [--out <폴더>]
    python3 core/brief/tools/triage.py selftest
seoks-ledger 자리: --root > $LEDGER_DIR(lock.py와 같은 이름) > $SEOKS_LEDGER_DIR > 허브 옆 ../seoks-ledger.
중복 막기(owner.py, 12/9 석스님 15:03): job digest_classify · key <clean 폴더 이름>:chunk-N(덩이 = 카드 원천 묶음).
  prompts는 이미 cls가 있거나 끝난 장부에 든 덩이를 빼고, 지시문 머리에 take(1이면 그 덩이 안 함)·끝에 done 줄을 붙인다.
  merge는 cls가 생긴 덩이를 끝난 장부(core/ops/done/digest_classify.jsonl)에 적는다 — 세션(예약 ①)이 같은 덩이를 다시 나누지 않게.
"""
import argparse
import glob
import json
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
AXES = ('ai', 'semi', 'cyber')
WINDOWS = ('macro', 'policy', 'geo', 'energy', 'consumer', 'bio', 'china', 'eujp')
OTHER = ('corp', 'kr', 'etc')
RANKS = ('상', '중', '하')
TOPIC_MAX = 120      # judge 몫(S2 상한 am 70만) — 점수 상위 주제만
LOW_SAMPLE = 0.10    # 하·안 적힌 글 표본
URL_RE = re.compile(r'https?://\S+')
# 뇌 로직 3번(final.md 3-1) — 12/11(imp_weights.json apply_from brief)부터: 겹침 항 0·출처 0.5·min(독립 뿌리,2)·주제 안 출처 등급 순,
# judge 120자리 중 20자리는 조용한 후보(dup≤2, 상·중, 리포트·어닝콜·원자료 알림). 옛 tscore 상위 120은 merged.json shadow_old에.
QUIET_SLOTS = 20
QUIET_DUP = 2
QUIET_RE = re.compile(r'리포트|보고서|어닝\s?콜|컨퍼런스\s?콜|실적\s?발표|가이던스|공시|10-[QK]|8-K|잠정\s?실적|수출입?\s?통계|발표치|속보치|원자료|earnings call|guidance|filing', re.I)
# 논리 글·지정 방(D-hq-2026-12-09-6, 석스님 12/9 18:35·18:41 "미루지 말고 당장 내일부터") — 12/10 판부터, 뇌 로직 적용일과 따로
VIEW_FROM = '2026-12-10'
VIEW_SLOTS = 8        # judge 120자리 중 논리 글(논 2↑) 주제 보장 몫
VIEW_RE = re.compile(r'그래서|따라서|때문에|결국|그렇다면|향후|앞으로|전망|가능성|시나리오|예상|만약|것으로 보|될 것|할 것')
PICK_ROOMS = os.path.join(HUB, 'core', 'brief', 'pick_rooms.json')


def pick_rooms():
    try:
        return json.load(open(PICK_ROOMS, encoding='utf-8'))
    except (OSError, ValueError):
        return {'rooms': [], 'seats_max': 0}


def pick_of(it, rooms=None):
    """글(덩이 줄)이 지정 방 글이면 그 방 칸(dict), 아니면 None. 방 이름·src_key에서 찾는다."""
    rooms = (rooms if rooms is not None else pick_rooms()).get('rooms') or []
    s = ' '.join(str((it or {}).get(k) or '') for k in ('ch', 'pub', 'src_key', 'title', 'src'))
    s = ''.join(s.split())
    for r in rooms:
        if any(k and ''.join(str(k).split()) and ''.join(str(k).split()) in s for k in (r.get('match'), r.get('alias'))):   # alias도(B 검수 12/9) · 공백뿐인 이름은 무시
            return r
    return None


def view_hint(text):
    """fast 논 칸이 없을 때만 쓰는 예비 표지 — 300자↑ 글에서 논리 낱말 3개↑이면 2."""
    t = text or ''
    return 2 if len(t) >= 300 and len(VIEW_RE.findall(t)) >= 3 else 0


SRC_GRADE = {'report': 0, 'filing': 0, 'data': 0, 'hk': 1, 'news': 1, 'blog': 2, 'gmail': 2, 'yt': 3, 'youtube': 3, 'x': 3, 'tg': 4, 'telegram': 4}

FAST_PROMPT = """너는 석스 브리프 아침 소화의 1차 분류 일꾼(fast)이다. 한국어로만 쓴다.
파일 {chunk} 를 Read로 끝까지 읽는다(잘리면 offset으로 이어 읽기). 한 줄이 글 하나다(id·조회·겹침·앞부분).
줄마다 미국 주식 투자자에게 오늘 아침 브리프 핫이슈 후보로서의 가치를 매긴다:
- 축: ai · semi · cyber (세 축) / macro · policy · geo · energy · consumer · bio · china · eujp (창문) / corp(그 밖의 미국 기업) · kr(국내 주식) · etc
- 중요: 상(꼭 다룰 새 사건·숫자) / 중(다룰 만함) / 하(약함·근거 없는 감상·응원·매수 권유·오래됨 — 그래도 변방 후보) / 버림(광고·인사·잡담·무관)
- 논(0~3, 글쓴이가 자기 논리·관점을 세웠나 — 맞든 틀리든): 0 사실·시황 나열 / 1 해석 한 줄 / 2 지금 상황에서 무엇이 왜 움직이는지(기전) / 3 기전 + 앞으로 무엇이 일어날지(조건·시기·틀리는 조건 중 하나 이상). **논 2 이상이면 중요는 최소 '중'**(의견 글이라고 내리지 않음)
- 주제: 사건을 6~14자로(같은 사건이면 같은 낱말로 — 예: 마벨실적, 엔비디아청문회)
결과는 Write 한 번으로 {out} 에 탭으로 나눈 줄만: `id<TAB>축<TAB>중요<TAB>주제<TAB>논` — 상·중·하인 글만(버림은 적지 않음), 항목당 60자 안. 머리줄·설명 없이.
도구는 Read와 Write만 쓴다. 보유·비중은 묻지도 쓰지도 않는다. 답은 '완료 N줄' 한 줄만."""


def ledger_root(arg=None):
    for p in (arg, os.environ.get('LEDGER_DIR'), os.environ.get('SEOKS_LEDGER_DIR'), os.path.join(os.path.dirname(HUB), 'seoks-ledger')):
        if p and os.path.isdir(p):
            return p
    return arg or os.environ.get('SEOKS_LEDGER_DIR') or os.path.join(os.path.dirname(HUB), 'seoks-ledger')


def paths(date, root=None, clean=None, out=None):
    r = ledger_root(root)
    return (clean or os.path.join(r, 'digest', 'clean', f'{date}-am'),
            out or os.path.join(r, 'digest', 'day', date, 'triage'))


def chunk_files(clean):
    fs = sorted(glob.glob(os.path.join(clean, 'chunk-*.jsonl')) + glob.glob(os.path.join(clean, 'chunk_*.jsonl')) +
                glob.glob(os.path.join(clean, 'chunk-*.txt')) + glob.glob(os.path.join(clean, 'chunk_*.txt')))
    return fs


def _chunk_no(path):
    m = re.search(r'(?:chunk|cls)[-_](\d+)', os.path.basename(path))
    return int(m.group(1)) if m else 0


def load_index(clean):
    """id → 글 {src, ch, views, dup, text, link}"""
    idx = {}
    side = os.path.join(clean, 'index.json')
    if os.path.exists(side):
        try:
            idx.update(json.load(open(side, encoding='utf-8')))
        except ValueError:
            pass
    for f in chunk_files(clean):
        for line in open(f, encoding='utf-8'):
            line = line.strip()
            if not line:
                continue
            if f.endswith('.jsonl'):
                try:
                    it = json.loads(line)
                except ValueError:
                    continue
                iid = it.get('id') or it.get('event_id')
                if iid:
                    e = idx.setdefault(iid, {})
                    full = e.get('text') or ''
                    e.update(it)
                    if len(full) > len(e.get('text') or ''):   # index.json 원문(링크 본문 포함)이 덩이 앞부분보다 길면 원문을 둔다
                        e['text'] = full
            else:
                p = line.split('\t')
                if len(p) >= 4:
                    e = idx.setdefault(p[0], {})
                    e.setdefault('views', int(p[1]) if p[1].isdigit() else 0)
                    e.setdefault('dup', int(p[2]) if p[2].isdigit() else 1)
                    e.setdefault('text', p[3])
                    e.setdefault('src', re.sub(r'\d+$', '', p[0]))
    return idx


OWN_JOB = 'digest_classify'
OWNER_PY = os.path.join(HUB, 'core', 'tools', 'owner.py')


def own_key(date, clean, f):
    b = os.path.basename(os.path.normpath(clean))
    return f'{b if date in b else date + "/" + b}:chunk-{_chunk_no(f)}'   # 날짜가 늘 들어가게(다음 날 덩이가 막히지 않게)


def _owner():
    try:
        sys.path.insert(0, os.path.join(HUB, 'core', 'tools'))
        import owner
        return owner
    except Exception:
        return None


def prompts(date, root=None, clean=None, out=None):
    clean, out = paths(date, root, clean, out)
    O = _owner()
    res = []
    for f in chunk_files(clean):
        n, k = _chunk_no(f), own_key(date, clean, f)
        if os.path.exists(os.path.join(out, f'cls-{n}.tsv')) or (O and O.is_done(OWN_JOB, k)):
            continue   # 이미 나눈 덩이 — 다시 하지 않음
        body = FAST_PROMPT.format(chunk=f, out=os.path.join(out, f'cls-{n}.tsv'))
        if O:
            body = (f'먼저 Bash로 `python3 {OWNER_PY} take {OWN_JOB} {k} --by "claude_session:fast-{n}" --any --local` — 1이면 이 덩이는 하지 말고 '
                    f"'중복 — 건너뜀' 한 줄로 끝낸다.\n" + body.replace('도구는 Read와 Write만 쓴다.', '도구는 Read·Write와 이 owner.py 두 줄(Bash)만 쓴다.')
                    + f'\n다 쓴 뒤 Bash로 `python3 {OWNER_PY} done {OWN_JOB} {k} --by "claude_session:fast-{n}" --local`.')
        res.append(body)
    return res


def _norm_axis(a):
    a = (a or '').strip().lower()
    return a if a in AXES + WINDOWS + OTHER else 'etc'


def read_cls(out, idx):
    cls = {}
    for f in sorted(glob.glob(os.path.join(out, 'cls-*.tsv')) + glob.glob(os.path.join(out, 'cls_*.tsv'))):
        for line in open(f, encoding='utf-8'):
            p = line.rstrip('\n').split('\t')
            if len(p) < 3 or (idx and p[0] not in idx):
                continue
            rank = p[2].strip()
            if rank not in RANKS:
                continue
            v = None
            if len(p) > 4:   # '2'·'논 2'·'논:2' 모두 받음(제미나이 검토 12/9 채택)
                mv = re.search(r'[0-3]', p[4])
                v = int(mv.group(0)) if mv else None
            cls[p[0]] = {'axis': _norm_axis(p[1]), 'rank': rank, 'topic': (p[3].strip()[:20] if len(p) > 3 else '') or '기타', 'view': v}
    return cls


def _view_on(date):
    return str(date) >= VIEW_FROM


def _applies(date):
    try:
        sys.path.insert(0, os.path.join(HUB, 'core', 'thesis'))
        import imp_weights
        return imp_weights.applies('brief', date)
    except Exception:
        return False


QUIET_SLOTS_REGIME = 30   # 국면 깃발이 켜진 날(final.md 3-5) — 조용한 후보 20→30자리


def _quiet_slots(date):
    try:
        sys.path.insert(0, os.path.join(HUB, 'core', 'thesis'))
        import imp_weights
        return QUIET_SLOTS_REGIME if imp_weights.regime_on(date) else QUIET_SLOTS
    except Exception:  # noqa: BLE001
        return QUIET_SLOTS


def recall_tail(date, day_dir):
    """importance.py recall 결과(L/digest/day/<날짜>/recall.json) → judge_input 끝 줄. 파일이 없고 서버(LEDGER_DIR)면 그 자리에서 만든다.
    실패해도 merge는 그대로(빈 목록)."""
    try:
        sys.path.insert(0, HERE)
        import importance
        p = os.path.join(day_dir, importance.RECALL_LOG)
        recs = None
        if os.path.exists(p):
            recs = (json.load(open(p, encoding='utf-8')) or {}).get('recs')
        elif os.environ.get('LEDGER_DIR') and os.path.abspath(day_dir) == os.path.abspath(os.path.join(os.environ['LEDGER_DIR'], 'digest', 'day', date)):
            recs = importance.recall_day(date, os.environ['LEDGER_DIR'])
        return importance.recall_lines(recs or [])
    except Exception as e:  # noqa: BLE001
        print(f'다시 꺼내기 붙이기 실패(건너뜀): {e}', file=sys.stderr)
        return []


def merge(date, root=None, clean=None, out=None, seed=None):
    clean, out = paths(date, root, clean, out)
    os.makedirs(out, exist_ok=True)
    idx = load_index(clean)
    cls = read_cls(out, idx)
    n_chunks = len(chunk_files(clean))
    done_chunks = {_chunk_no(f) for f in glob.glob(os.path.join(out, 'cls-*.tsv')) + glob.glob(os.path.join(out, 'cls_*.tsv'))}
    missing_chunks = sorted({_chunk_no(f) for f in chunk_files(clean)} - done_chunks)
    O = _owner()
    if O:   # cls가 생긴 덩이는 끝난 장부에(이미 적힌 것은 건너뜀)
        for f in chunk_files(clean):
            k = own_key(date, clean, f)
            if _chunk_no(f) in done_chunks and not O.is_done(OWN_JOB, k):
                try:
                    O.done(OWN_JOB, k, 'claude_session:triage-merge', local=True)
                except Exception:
                    pass
    vo = _view_on(date)
    PR = pick_rooms() if vo else {'rooms': []}
    if vo:   # 논 2↑·지정 방 글은 하라도 중으로(judge가 보게) — fast가 놓친 논 칸은 예비 표지로
        for iid, c in cls.items():
            it = idx.get(iid) or {}
            if c.get('view') is None:
                c['view'] = view_hint(it.get('text'))
            pr_ = pick_of(it, PR) or {}
            c['pick'] = pr_.get('match')
            c['pick_grade'] = pr_.get('grade')
            if c['rank'] == '하' and ((c['view'] or 0) >= 2 or c['pick']):
                c['rank'] = '중'
    by_topic = {}
    for iid, c in cls.items():
        if c['rank'] in ('상', '중'):
            by_topic.setdefault(c['topic'], []).append(iid)

    def g(i, k, d=0):
        return (idx.get(i) or {}).get(k) or d

    def tscore_old(ids):
        return sum(2 if cls[i]['rank'] == '상' else 1 for i in ids) + sum(min(g(i, 'dup', 1), 5) for i in ids) * 0.3 + \
            0.5 * len({g(i, 'src', '?') for i in ids})

    def roots(ids):   # 독립 뿌리 — 출처 종류×채널
        return len({(g(i, 'src', '?'), g(i, 'ch', '') or g(i, 'pub', '')) for i in ids})

    def tscore_new(ids):
        return sum(2 if cls[i]['rank'] == '상' else 1 for i in ids) + 0.5 * min(roots(ids), 2)

    def grade(i):
        gr = g(i, 'grade', None)
        if isinstance(gr, str) and gr[:1] and gr[:1] in 'ABCD':   # 빈 문자열이 A로 잡히지 않게(12/9 동료 검토)
            gv = 'ABCD'.index(gr[:1])
        else:
            gv = SRC_GRADE.get(str(g(i, 'src', '?')).lower(), 3)
        pg = (cls.get(i) or {}).get('pick_grade')   # 지정 방 글은 pick_rooms grade를 출처 등급으로(B 검수 12/9 — 주제 안 앞 4줄에 들게)
        return min(gv, int(pg)) if isinstance(pg, (int, float)) else gv

    def is_quiet(ids):
        return max(g(i, 'dup', 1) for i in ids) <= QUIET_DUP and any(QUIET_RE.search(g(i, 'text', '') or '') or grade(i) == 0 for i in ids)

    new = _applies(date)
    tscore0 = tscore_new if new else tscore_old

    def vmax(ids):
        return max((cls[i].get('view') or 0) for i in ids)

    def pick_bonus(ids):
        b = 0.0
        for i in ids:
            r = pick_of(idx.get(i) or {}, PR)
            if r:
                b = max(b, float(r.get('bonus') or 0) * 20)   # 0.06 → +1.2, 0.03 → +0.6 (상 하나 = 2)
        return b

    def tscore(ids):
        s = tscore0(ids)
        if vo:
            s += 0.5 * vmax(ids) + pick_bonus(ids)
        return s

    def topic_axis(ids):
        votes = {}
        for i in ids:
            votes[cls[i]['axis']] = votes.get(cls[i]['axis'], 0) + (2 if cls[i]['rank'] == '상' else 1)
        return max(votes.items(), key=lambda kv: kv[1])[0]

    shadow_old = [t for t, ids in sorted(by_topic.items(), key=lambda kv: -tscore_old(kv[1]))][:TOPIC_MAX]
    topics = sorted(by_topic.items(), key=lambda kv: -tscore(kv[1]))
    tops = []
    for t, ids in topics:
        if new:
            ids.sort(key=lambda i: (cls[i]['rank'] != '상', grade(i), -g(i, 'views')))
        else:
            ids.sort(key=lambda i: (cls[i]['rank'] != '상', -g(i, 'views')))
        ax = topic_axis(ids)
        tops.append({'topic': t, 'axis': ax, 'on_axis': ax in AXES, 'rank': '상' if any(cls[i]['rank'] == '상' for i in ids) else '중',
                     'score': round(tscore(ids), 1), 'n': len(ids), 'src_n': len({g(i, 'src', '?') for i in ids}), 'ids': ids,
                     'quiet': bool(new and is_quiet(ids)), 'view': vmax(ids) if vo else None,
                     'pick': sorted({cls[i].get('pick') for i in ids if cls[i].get('pick')}) if vo else []})
    qn = _quiet_slots(date) if new else QUIET_SLOTS
    if new and len(tops) > TOPIC_MAX:   # 120자리 중 20자리(국면 깃발 날은 30)는 조용한 후보 — 앞 100 + 그 밖의 조용한 후보 20(모자라면 점수 순으로 채움)
        head = tops[:TOPIC_MAX - qn]
        rest = tops[TOPIC_MAX - qn:]
        q = [t for t in rest if t['quiet']][:qn]
        qs = {id(t) for t in q}
        fill = [t for t in rest if id(t) not in qs][:TOPIC_MAX - len(head) - len(q)]
        tops = head + q + fill + [t for t in rest if id(t) not in qs and t not in fill]
    if vo and len(tops) > TOPIC_MAX:   # 논리 글 8자리·지정 방 자리(방마다 seats, 합계 seats_max) 보장 — 앞 120 밖이면 끝자리와 바꿈
        want, seen = [], set()
        for r in PR.get('rooms') or []:
            got = [t for t in tops if r['match'] in t['pick']][:int(r.get('seats') or 0)]
            want += [t for t in got if id(t) not in seen]
            seen.update(id(t) for t in got)
        want = want[:int(PR.get('seats_max') or 15)]
        seen = {id(t) for t in want}
        want += [t for t in tops if (t.get('view') or 0) >= 2 and id(t) not in seen
                 and max(g(i, 'dup', 1) for i in t['ids']) <= QUIET_DUP][:VIEW_SLOTS]   # 겹침 ≤2(이미 퍼진 글 말고)
        win = tops[:TOPIC_MAX]
        inwin = {id(t) for t in win}
        add = [t for t in want if id(t) not in inwin]
        if add:
            keep = {id(t) for t in want}
            # 빼는 자리는 조용한 후보가 아닌 끝자리부터(조용한 20자리를 밀어내지 않게 — B 검수 12/9), 모자라면 조용한 후보 끝자리
            cand = [t for t in reversed(win) if id(t) not in keep]
            drop = ([t for t in cand if not t.get('quiet')] + [t for t in cand if t.get('quiet')])[:len(add)]
            ds = {id(t) for t in drop}
            win = [t for t in win if id(t) not in ds] + add[:len(drop)]
            wn = {id(x) for x in win}
            tops = win + [t for t in tops if id(t) not in wn]
    # 하 + 안 적힌 글 — 변방 재료(select.py fringe)와 judge 표본
    low = []
    for i, it in idx.items():
        c = cls.get(i)
        if c and c['rank'] in ('상', '중'):
            continue
        low.append({'id': i, 'axis': c['axis'] if c else 'etc', 'topic': c['topic'] if c else '', 'rank': c['rank'] if c else '버림?',
                    'src': it.get('src'), 'ch': it.get('ch') or it.get('pub') or '', 'views': it.get('views') or 0,
                    'dup': it.get('dup') or 1, 'title': re.sub(r'\s+', ' ', URL_RE.sub('', it.get('text') or '')).strip()[:55],
                    'link': it.get('url') or it.get('link') or ''})
    mid_off = [{'id': i, 'axis': cls[i]['axis'], 'topic': cls[i]['topic'], 'rank': '중', 'src': g(i, 'src', None), 'ch': g(i, 'ch', ''),
                'views': g(i, 'views'), 'dup': g(i, 'dup', 1),
                'title': re.sub(r'\s+', ' ', URL_RE.sub('', g(i, 'text', ''))).strip()[:55], 'link': g(i, 'url', '') or g(i, 'link', '')}
               for i, c in cls.items() if c['rank'] == '중' and c['axis'] not in AXES]
    lines = [f'# 석스 브리프 아침 소화 재료 {date} — 주제 {len(tops)}개 · 상·중 글 {sum(t["n"] for t in tops)}건'
             + (f' · 빠진 덩이 {missing_chunks}' if missing_chunks else '')]
    for t in tops[:TOPIC_MAX]:
        lines.append(f'\n## {t["topic"]} ({t["axis"]}{"" if t["on_axis"] else "·축 밖"}) 글 {t["n"]} · 출처 {t["src_n"]} · 점수 {t["score"]}')
        for i in t['ids'][:4]:
            it = idx.get(i) or {}
            body = re.sub(r'\s+', ' ', URL_RE.sub('', it.get('text') or '')).strip()
            body = body[:260] if cls[i]['rank'] == '상' else body[:130]
            vtag = (f'·논{cls[i].get("view") or 0}' + ('·지정' if cls[i].get('pick') else '')) if vo else ''
            if vo and ((cls[i].get('view') or 0) >= 2 or cls[i].get('pick')):
                pr = pick_of(it, PR) or {}
                body = re.sub(r'\s+', ' ', URL_RE.sub('', it.get('text') or '')).strip()[:3500 if pr.get('links') else 420]   # 논리 글은 길게, 링크 여는 방(이그전)은 링크 본문까지 — 12/17 1500→3500(석스님 "이그전 자료 잘 받아와야 함": 블로그 본문 1.7~2.3천 자가 앞 글·링크 머리에 밀려 잘렸음)
            lines.append(f'- {i} [{cls[i]["rank"]}·{it.get("src", "?")}·조회{it.get("views", 0)}·겹침{it.get("dup", 1)}{vtag}] {body}')
        if t['n'] > 4:
            lines.append(f'- (같은 주제 {t["n"] - 4}건 더)')
    rnd = random.Random(seed or date)
    sample = rnd.sample(low, max(1, int(len(low) * LOW_SAMPLE))) if low else []
    lines.append(f'\n# 하·버림 표본 {len(sample)}건 (무작위 {int(LOW_SAMPLE * 100)}%, 전체 {len(low)}건) — 변방 5건은 select.py fringe가 따로 고름')
    for x in sample:
        lines.append(f'- {x["id"]} [{x["rank"]}·{x["src"]}·{x["axis"]}] {x["title"]}')
    rc = recall_tail(date, os.path.dirname(os.path.abspath(out))) if (_applies(date) or os.environ.get('BRAIN_FORCE')) else []   # 12/11(apply_from) 전엔 judge 재료 그대로
    if rc:   # 뇌 로직 6(final.md 3-3) — 다시 꺼낸 옛 기억은 judge 재료 끝에만(지면 칸 아님)
        lines.append(f'\n# 다시 꺼낸 옛 기억 {sum(1 for x in rc if x.startswith("  ·"))}장 — 오늘 단서에 닿는 지난 카드(재료로만, 그대로 싣지 않음)')
        lines += rc
    open(os.path.join(out, 'judge_input.txt'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    st = {'date': date, 'items': len(idx), 'classified': len(cls), 'chunks': n_chunks, 'missing_chunks': missing_chunks,
          'rank': {r: sum(1 for c in cls.values() if c['rank'] == r) for r in RANKS},
          'topics': len(tops), 'topics_off_axis': sum(1 for t in tops if not t['on_axis']), 'low': len(low),
          'judge_chars': sum(len(x) for x in lines)}
    st['tscore'] = 'new' if new else 'old'
    st['recall_lines'] = len(rc)
    st['quiet_in_judge'] = sum(1 for t in tops[:TOPIC_MAX] if t.get('quiet'))
    if vo:
        st['view_in_judge'] = sum(1 for t in tops[:TOPIC_MAX] if (t.get('view') or 0) >= 2)
        st['pick_in_judge'] = sum(1 for t in tops[:TOPIC_MAX] if t.get('pick'))
        st['view_hist'] = {str(v): sum(1 for c in cls.values() if (c.get('view') or 0) == v) for v in range(4)}
    doc = {'stats': st, 'topics': tops[:TOPIC_MAX], 'low': low, 'mid_off': mid_off, 'shadow_old': shadow_old,
           '_설명': '비공개(seoks-ledger). topics=상·중 주제 묶음(judge 재료), low=하·안 적힌 글, mid_off=축 밖 중 — select.py fringe 재료.'}
    json.dump(doc, open(os.path.join(out, 'merged.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return st


def selftest():
    """시험 사례는 옛 적용일(12/12)로 짜여 있어 시험 동안만 imp_weights 적용일을 12/12로 둔다(실제 파일은 동결 시작 12/15)."""
    sys.path.insert(0, os.path.join(HUB, 'core', 'thesis'))
    import imp_weights
    keep = imp_weights._doc
    imp_weights._doc = lambda: dict(keep(), apply_from={'brief': '2026-12-12', 'seokonomy': '2026-12-12'})
    try:
        return _selftest()
    finally:
        imp_weights._doc = keep


def _selftest():
    import tempfile
    tmp = tempfile.mkdtemp()
    clean, out = os.path.join(tmp, 'clean'), os.path.join(tmp, 'out')
    os.makedirs(clean)
    os.makedirs(out)
    O = _owner()
    if O:   # 시험은 진짜 장부(core/ops/done)에 쓰지 않게
        O.DONE = os.path.join(tmp, 'done')
    rows1 = [{'id': f'tg{i:04d}', 'src': 'tg', 'ch': f'방{i % 3}', 'views': 1000 - i, 'dup': 1 + i % 3, 'text': f'글 {i} https://x.y/{i} 내용'} for i in range(1, 11)]
    rows2 = [{'id': f'hk{i:04d}', 'src': 'hk', 'ch': '한경', 'views': 0, 'dup': 1, 'text': f'한경 기사 {i}'} for i in range(1, 6)]
    for n, rows in ((1, rows1), (2, rows2)):
        open(os.path.join(clean, f'chunk-{n}.jsonl'), 'w', encoding='utf-8').write('\n'.join(json.dumps(r, ensure_ascii=False) for r in rows) + '\n')
    open(os.path.join(out, 'cls-1.tsv'), 'w', encoding='utf-8').write(
        'tg0001\tsemi\t상\t마이크론실적\ntg0002\tsemi\t중\t마이크론실적\ntg0003\tmacro\t상\t고용지표\ntg0004\tENERGY\t중\t유가급등\n'
        'tg0005\tbio\t하\t비만약\ntg0006\tai\t버림\tx\nzzzz\tai\t상\t없는글\ntg0007\tgeo\t중\t중동\n')
    st = merge('2026-12-08', clean=clean, out=out)
    assert st['classified'] == 6 and st['missing_chunks'] == [2], st
    m = json.load(open(os.path.join(out, 'merged.json'), encoding='utf-8'))
    t0 = m['topics'][0]
    assert t0['topic'] == '마이크론실적' and t0['n'] == 2 and t0['on_axis'], t0
    assert {t['topic'] for t in m['topics'] if not t['on_axis']} == {'고용지표', '유가급등', '중동'}
    assert any(x['id'] == 'tg0005' and x['rank'] == '하' for x in m['low']) and len(m['low']) == 15 - 5
    assert {x['id'] for x in m['mid_off']} == {'tg0004', 'tg0007'}
    assert 'https' not in open(os.path.join(out, 'judge_input.txt'), encoding='utf-8').read()
    ps = prompts('2026-12-08', clean=clean, out=out)
    assert len(ps) == 1 and 'cls-2.tsv' in ps[0], '이미 나눈 덩이 1은 지시문에서 빠져야 함'
    if O:
        assert O.is_done(OWN_JOB, '2026-12-08/clean:chunk-1') and not O.is_done(OWN_JOB, '2026-12-08/clean:chunk-2'), 'merge가 덩이 1만 끝난 장부에'
        assert 'owner.py take digest_classify 2026-12-08/clean:chunk-2' in ps[0]
    assert st['tscore'] == 'old' and m['shadow_old'][0] == '마이크론실적'
    # 적용일(12/15) 뒤: 겹침 항 0 — 겹침 많은 주제가 더는 앞서지 않음, 조용한 후보 표시
    rows3 = [{'id': f'a{i}', 'src': 'tg', 'ch': '큰방', 'views': 9000, 'dup': 5, 'text': f'급등 {i}'} for i in range(3)] + \
            [{'id': 'b1', 'src': 'report', 'ch': '가증권', 'views': 10, 'dup': 1, 'text': '리포트: 서버 재고 감소'},
             {'id': 'b2', 'src': 'hk', 'ch': '한경', 'views': 5, 'dup': 1, 'text': '어닝콜 수주 증가'}]
    clean3, out3 = os.path.join(tmp, 'c3'), os.path.join(tmp, 'o3')
    os.makedirs(clean3); os.makedirs(out3)
    open(os.path.join(clean3, 'chunk-1.jsonl'), 'w', encoding='utf-8').write('\n'.join(json.dumps(r, ensure_ascii=False) for r in rows3) + '\n')
    open(os.path.join(out3, 'cls-1.tsv'), 'w', encoding='utf-8').write('a0\tai\t상\t급등주\na1\tai\t중\t급등주\na2\tai\t중\t급등주\nb1\tsemi\t상\t서버재고\nb2\tsemi\t상\t서버재고\n')
    st3 = merge('2026-12-12', clean=clean3, out=out3)
    m3 = json.load(open(os.path.join(out3, 'merged.json'), encoding='utf-8'))
    assert st3['tscore'] == 'new' and m3['topics'][0]['topic'] == '서버재고' and m3['topics'][0]['quiet'], m3['topics']
    assert m3['shadow_old'][0] == '급등주' and m3['topics'][0]['ids'][0] == 'b1'   # 옛 순서는 그림자, 주제 안은 출처 등급 순
    # 뇌 로직 6: recall.json이 있으면 judge_input 끝에 '다시 꺼낸 옛 기억'(재료만)
    json.dump({'recs': [{'kind': 'crowd', 'why': 'MU 보도 급증 시작', 'cues': ['MU'], 'cards': [
        {'card': 'card:old1', 'date': '2026-10-01', 'claim': '서버 재고가 먼저 줄었다', 'opposite': False, 'A': 0.1}]}]},
        open(os.path.join(tmp, 'recall.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    st4 = merge('2026-12-12', clean=clean3, out=os.path.join(tmp, 'o4'))
    ji = open(os.path.join(tmp, 'o4', 'judge_input.txt'), encoding='utf-8').read()
    assert st4['recall_lines'] == 2 and ji.rstrip().endswith('서버 재고가 먼저 줄었다') and '다시 꺼낸 옛 기억 1장' in ji, ji[-300:]
    # D-hq-2026-12-09-6(12/10부터): 논 칸·예비 표지·지정 방 하→중·주제 안 지정 방 앞·4칸 옛 꼴
    rows5 = [{'id': 'v1', 'src': 'tg', 'ch': '아무방', 'views': 50, 'dup': 1, 'text': '금리 동결'},
             {'id': 'v2', 'src': 'tg', 'ch': '루팡', 'views': 1, 'dup': 1, 'text': '금리 동결 해석'},
             {'id': 'v3', 'src': 'tg', 'ch': '이은택의 그림 전략', 'views': 1, 'dup': 1, 'text': '그림'},
             {'id': 'v4', 'src': 'tg', 'ch': '긴방', 'views': 1, 'dup': 1, 'text': ('그래서 결국 앞으로 전망은 이렇다. ' * 20)}]
    c5, o5 = os.path.join(tmp, 'c5'), os.path.join(tmp, 'o5')
    os.makedirs(c5); os.makedirs(o5)
    open(os.path.join(c5, 'chunk-1.jsonl'), 'w', encoding='utf-8').write('\n'.join(json.dumps(r, ensure_ascii=False) for r in rows5) + '\n')
    open(os.path.join(o5, 'cls-1.tsv'), 'w', encoding='utf-8').write('v1\tmacro\t중\t금리동결\t0\nv2\tmacro\t하\t금리동결\t1\nv3\tmacro\t하\t그림전략\t3\nv4\tetc\t하\t긴글\n')
    st5 = merge('2026-12-12', clean=c5, out=o5)
    m5 = json.load(open(os.path.join(o5, 'merged.json'), encoding='utf-8'))
    tp = {t['topic']: t for t in m5['topics']}
    assert set(tp) == {'금리동결', '그림전략', '긴글'}, tp.keys()          # 하라도 지정 방·논 2↑·예비 표지 2는 중으로
    assert tp['금리동결']['ids'][0] == 'v2' and tp['금리동결']['pick'] == ['루팡'], tp['금리동결']
    assert tp['그림전략']['pick'] == ['이그전'] and tp['그림전략']['view'] == 3 and tp['긴글']['view'] == 2
    assert st5['view_hist'] == {'0': 1, '1': 1, '2': 1, '3': 1} and st5['pick_in_judge'] == 2, st5
    assert '·논3·지정]' in open(os.path.join(o5, 'judge_input.txt'), encoding='utf-8').read()
    print('triage selftest 통과 —', json.dumps(st, ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    for name in ('merge', 'prompts'):
        p = sub.add_parser(name)
        p.add_argument('--date', required=True)
        p.add_argument('--root')
        p.add_argument('--clean')
        p.add_argument('--out')
    sub.add_parser('selftest')
    a = ap.parse_args()
    if a.cmd == 'merge':
        print(json.dumps(merge(a.date, a.root, a.clean, a.out), ensure_ascii=False))
    elif a.cmd == 'prompts':
        print(json.dumps(prompts(a.date, a.root, a.clean, a.out), ensure_ascii=False, indent=1))
    else:
        selftest()


if __name__ == '__main__':
    main()
