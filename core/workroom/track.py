"""작업실 '지시 흐름' — 지시 → 실행 → 결과를 한 줄로 잇는 순서 코드(모델 호출 0).

석스님 2026-12-20 06:58 "내가 지시하는 모든 라인과 실제로 행해지는 모든 라인에 대한 보고 시스템, 일처리 결과 보고 시스템 …
작업실에서 시각적으로 완벽하게 관리할 수 있도록".

한 흐름 = {id, title, project, by, at, src, state, flag?, runs[], result?, lines[]}
  state  work 일하는 중 · wait 막힘·차례 기다림 · done 끝 · flag 빨간 표시가 있음
  flag.k norun  지시는 있는데 30분 넘게 실행 줄이 없음
         late   시작했는데 시한을 넘겨 끝·결과가 없음
         nores  끝났는데 결과(파일·편지·한 줄)가 없음
         fail   맡은 동료가 '못 함'으로 답함 — 빠진 줄에 같이 보이되 빨강이 아님

지시 번호(oid): 작업실 명령 id · B 일감 파일 이름(.md 뺌) · 일감 통로 req id · 듀엣 과제 id · 스레드 id 중 하나(40자).
같은 oid를 단 한 줄(beat)·req는 그 흐름의 실행으로 붙는다. oid 없는 줄도 빠뜨리지 않고 따로 보이되('번호 없음'), 빨간 표시는 하지 않는다.

읽는 곳: ① 자료 폴더 workroom/orders(석스님 명령 — 잠금 뒤) ② 자료 폴더 workroom-beats/flow-<날짜>.jsonl(oid 달린 한 줄) ·
beat-*.json(oid 없는 줄) ③ 허브 core/workroom/flow/<날짜>.jsonl(beat.py --oid, curl이 막힌 세션) ④ core/agents/tasks/req·out
⑤ core/b/inbox·done·core/claims ⑥ gemchat/state.json·out ⑦ muse/state.json.
자료 폴더(L) 없이 부르면 공개 허브 것만 본다. 쓰는 곳 없음(note()만 자료 폴더에 한 줄 덧붙임).

  python3 core/workroom/track.py [--data <자료 폴더>] [--hub .] [--json]      눈으로 보기
  python3 core/workroom/track.py selftest
"""
import datetime as dt
import glob
import json
import os
import re
import subprocess
import sys
import time

KST = dt.timezone(dt.timedelta(hours=9))
HUB = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
NORUN_MIN = 30      # 지시 뒤 실행 줄이 없어도 되는 시간
GRACE_MIN = 10      # 시한을 넘긴 뒤 '늦음'까지 여유
KEEP_H = 24         # 화면에 두는 시간(빨간 표시는 KEEP_FLAG_H까지)
KEEP_FLAG_H = 48
LOW_SCORE = 3       # 검수 점수(agent_eval.jsonl score 1~5)가 이 아래면 '검수 미달'(12/20 연산 분배)
DROP_H = 6          # 동료 한 건(일감 통로·채팅·뮤즈)의 빨간 표시는 이만큼 지나면 '못 끝냄'으로 닫음(build_state STUCK_DROP_H와 같음)
CHAT_LIMIT = 120    # 제미나이 채팅 통로 시한(분) — 깨움 메일 5분, 안전망 매시간
MUSE_LIMIT = 240
OID_RE = re.compile(r'[^0-9A-Za-z가-힣._·-]+')
WHO_TO = {'gpt': 'astra', 'gemini': 'gem', 'claude': 'ca', 'muse': 'muse', 'grok': 'grok', 'api': 'ca'}
_git = {}


def clean_oid(v):
    """지시 번호 — 파일 이름·스레드 id를 그대로 받되 40자, 위험한 글자는 '-'."""
    v = re.sub(r'\.(md|json)$', '', os.path.basename(str(v or '').strip()))
    return OID_RE.sub('-', v).strip('-.')[:40]


def ts(x):
    try:
        t = dt.datetime.fromisoformat(str(x).replace('Z', '+00:00'))
        return (t if t.tzinfo else t.replace(tzinfo=KST)).astimezone(KST)
    except Exception:  # noqa: BLE001
        return None


def id_time(s):
    m = re.match(r'(20\d{6})-(\d{2})(\d{2})(?!\d)', s)
    if m and int(m.group(2)) < 24 and int(m.group(3)) < 60:
        return dt.datetime.strptime(m.group(1) + m.group(2) + m.group(3), '%Y%m%d%H%M').replace(tzinfo=KST)
    return None


def load(p, d=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except Exception:  # noqa: BLE001
        return d


def read(p):
    try:
        with open(p, encoding='utf-8') as f:
            return f.read()
    except Exception:  # noqa: BLE001
        return ''


def git_added(hub):
    """최근 3일 파일이 처음 올라온 시각 {길: 시각} — git log 한 번, 2분 캐시. 얕은 사본의 맨 아래 커밋은 '받은 때'라 믿지 않는다."""
    c = _git.get(hub)
    if c and time.time() - c[0] < 120:
        return c[1]
    out = {}
    try:
        lg = subprocess.run(['git', '-c', 'safe.directory=*', '-c', 'core.quotepath=false', '-C', hub, 'log', '--since=3.days', '--diff-filter=A', '--name-only', '--no-renames',
                             '--format=@%P|%cI', '--', 'core/agents/tasks/req', 'core/agents/tasks/out', 'core/agents/gemchat/out', 'core/b/inbox'],
                            capture_output=True, text=True, timeout=20).stdout
        cur = None
        for ln in lg.splitlines():
            if ln.startswith('@'):
                par, _, t = ln[1:].partition('|')
                cur = ts(t) if par else None
            elif ln.strip() and cur:
                out[ln.strip()] = cur   # 옛것이 뒤에 와서 덮음 = 처음 올라온 때
    except Exception:  # noqa: BLE001
        pass
    _git[hub] = (time.time(), out)
    return out


def iso(t):
    return t.isoformat(timespec='seconds') if t else None


# ---------------------------------------------------------------- 쓰기
def note(bdir, rec):
    """oid 달린 한 줄을 그날 장부에 덧붙임(한 줄 쓰기라 동시에 와도 안 섞임). 7일 지난 장부는 지움."""
    day = dt.datetime.now(KST)
    with open(os.path.join(bdir, f'flow-{day:%Y%m%d}.jsonl'), 'a', encoding='utf-8') as f:
        f.write(json.dumps(rec, ensure_ascii=False) + '\n')
    for p in glob.glob(os.path.join(bdir, 'flow-*.jsonl')):
        try:
            if time.time() - os.path.getmtime(p) > 7 * 86400:
                os.remove(p)
        except OSError:
            pass


def read_lines(*pats):
    out = []
    for pat in pats:
        for p in sorted(glob.glob(pat))[-3:]:
            for ln in read(p).splitlines():
                try:
                    d = json.loads(ln)
                except ValueError:
                    continue
                if isinstance(d, dict) and d.get('oid') and ts(d.get('at')):
                    out.append(d)
    out.sort(key=lambda d: ts(d['at']))
    return out


# ---------------------------------------------------------------- 모으기
class Flows:
    def __init__(self, now):
        self.now, self.f = now, {}

    def get(self, oid, **kw):
        o = self.f.setdefault(oid, {'id': oid, 'runs': [], 'lines': []})
        for k, v in kw.items():
            if v and not o.get(k):
                o[k] = v
        return o

    def line(self, o, at, who, text):
        if at and text:
            o['lines'].append({'at': iso(at), 'who': who, 'text': str(text)[:200]})

    def run(self, o, key, **kw):
        r = next((r for r in o['runs'] if r['key'] == key), None)
        if not r:
            r = {'key': key}
            o['runs'].append(r)
        r.update({k: v for k, v in kw.items() if v is not None})
        return r


def from_orders(F, L):
    """석스님이 작업실 화면에서 낸 명령(orders/in·done)."""
    for sub in ('in', 'done'):
        for p in glob.glob(os.path.join(L, 'workroom', 'orders', sub, '*.json')):
            r = load(p) or {}
            t = ts(r.get('at'))
            if not t or not r.get('text') or F.now - t > dt.timedelta(hours=KEEP_FLAG_H):
                continue
            o = F.get(clean_oid(r.get('id')), title=str(r['text']).splitlines()[0][:90], project=r.get('project'), by='석스님', at=iso(t), src='작업실 명령', order=True)
            F.line(o, t, 'me', '지시 — ' + str(r['text'])[:180])
            if ts(r.get('sent_at')):
                F.line(o, ts(r['sent_at']), r.get('lead') or 'ca', '대장에게 전달 — ' + str(r.get('state') or ''))
            if r.get('done_at'):   # order_bridge가 장부 지시서의 '처리:' 줄을 보고 적음
                F.run(o, 'lead', who=r.get('lead') or 'ca', state='done', at=r.get('sent_at') or r['at'], end=r['done_at'])
                o['result'] = {'at': r['done_at'], 'text': str(r.get('done') or '지시서에 처리 적힘')[:200]}
                F.line(o, ts(r['done_at']), r.get('lead') or 'ca', '처리 — ' + str(r.get('done') or ''))


STEP_KO = {'start': '시작', 'doing': '진행', 'done': '끝냄', 'wait': '막힘', 'order': '지시'}


def from_lines(F, lines):
    """oid 달린 한 줄(beat API·beat.py)."""
    for d in lines:
        t, step, who = ts(d['at']), d.get('step') or 'doing', d.get('who') or ''
        if F.now - t > dt.timedelta(hours=KEEP_FLAG_H):
            continue
        o = F.get(clean_oid(d['oid']))
        if step == 'order':
            o.update({'title': d.get('task') or o.get('title'), 'by': d.get('asker') or '석스님', 'order': True})
            o['at'] = min(filter(None, (o.get('at'), iso(t))))
            o.setdefault('src', '지시 한 줄')
            o.setdefault('to', who)
            F.line(o, t, 'me' if o['by'] == '석스님' else who, f"지시 — {d.get('task', '')}")
        else:
            for k, v in (('title', d.get('task')), ('by', d.get('asker')), ('at', iso(t)), ('src', '한 줄 보고')):
                if v and not o.get(k):
                    o[k] = v
            r = F.run(o, who + '|' + str(d.get('sid') or ''), who=who, by=d.get('asker') or None, task=d.get('task'),
                      state={'start': 'work', 'doing': 'work', 'done': 'done', 'wait': 'wait'}.get(step, 'work'), last=iso(t), limit=float(d.get('ttl_h') or 2) * 60)
            r.setdefault('at', iso(t))
            if step == 'done':
                r['end'] = iso(t)
                if d.get('result'):
                    o['result'] = {'at': iso(t), 'text': str(d['result'])[:200]}
            else:
                r.pop('end', None)
            F.line(o, t, who, STEP_KO.get(step, '') + ' — ' + str(d.get('task') or '') + (' (← ' + d['asker'] + ')' if d.get('asker') else '')
                   + (' · 결과: ' + str(d['result'])[:80] if d.get('result') else ''))
        if d.get('project') and not o.get('project'):
            o['project'] = d['project']


def from_req(F, hub):
    """일감 통로 — GPT·제미나이 등에 맡긴 일."""
    T, add = os.path.join(hub, 'core', 'agents', 'tasks'), git_added(hub)
    outs = {}
    for p in glob.glob(os.path.join(T, 'out', '*')):
        m = re.match(r'(.+)\.(gpt|gemini|claude|muse|grok)(\.err)?\.(?:json|md)$', os.path.basename(p))
        if m:
            k = (m.group(1), m.group(2))
            if k not in outs or outs[k][1]:
                outs[k] = (p, bool(m.group(3)))
    rel = lambda p: os.path.relpath(p, hub).replace(os.sep, '/')   # git log는 윈도에서도 /를 쓴다
    for p in glob.glob(os.path.join(T, 'req', '*.json')):
        base = os.path.basename(p)[:-5]
        m = re.match(r'20\d{6}', base)
        if m and F.now.date() - dt.datetime.strptime(m.group(), '%Y%m%d').date() > dt.timedelta(days=3):
            continue
        r = load(p) or {}
        rid = r.get('id') or base
        t = ts(r.get('made')) or add.get(rel(p)) or id_time(rid)
        if not t or F.now - t > dt.timedelta(hours=KEEP_FLAG_H):
            continue
        parent = clean_oid(r.get('oid')) if r.get('oid') else str(r.get('handoff_of') or '')   # 다른 동료에게 넘긴 일감은 원래 흐름에 붙임
        o = F.get(parent or rid, title=str(r.get('title') or rid).strip(), by=r.get('from') or r.get('by'), at=iso(t), src='일감 통로')
        o.setdefault('goal', {'text': str(r.get('goal') or r.get('title') or rid).strip()[:120]})
        F.line(o, t, 'ca', '맡김 — ' + str(r.get('title') or rid))
        lim = int(r.get('timeout_min') or 20)   # tasks/run.py의 기본 시한
        hold = ts(r.get('not_before'))
        for to in (r['to'] if isinstance(r.get('to'), list) else [r.get('to')]):
            who = WHO_TO.get(str(to), str(to or '?'))
            h = outs.get((rid, str(to))) or outs.get((rid, 'claude'))
            sub = bool(h and h[0].endswith(('.claude.md', '.claude.json')) and to != 'claude')
            run = F.run(o, rid + '|' + str(to), who=who, at=iso(t), by=r.get('from'), task=r.get('title'), state='work', limit=lim, model=r.get('model'))
            if h:
                meta = load(h[0]) if h[0].endswith('.json') else None
                te = ts((meta or {}).get('finished')) if isinstance(meta, dict) else None
                if not te:
                    te = ts((re.search(r'finished["\s:=]+(20[\dT:+.-]+)', read(h[0])[:600]) or [0, ''])[1]) or add.get(rel(h[0])) or t
                run.update(state='fail' if h[1] else 'done', end=iso(te))
                if h[1]:
                    run['why'] = 'timeout' if (meta or {}).get('why') == 'timeout' or '시한 넘김' in str((meta or {}).get('error')) else 'error'
                    if (meta or {}).get('handoff_req'):
                        run['why'] = 'handoff'
                F.line(o, te, who, ('못 함 — ' + str((meta or {}).get('error') or '')[:90]) if h[1] else ('대신 끝냄(클로드)' if sub else '끝냄'))
                if not h[1]:
                    o['result'] = {'at': iso(te), 'text': '클로드가 대신 함' if sub else '답 받음', 'path': rel(h[0])}
            elif hold and hold > F.now:
                run.update(state='hold', hold=iso(hold))
            elif r.get('sub'):
                run.update(state='sent', note='클로드 API로 넘김')
            else:
                run['received'] = True


def b_when(txt, name):
    """B 일감의 '할 때' — (시작해도 되는 시각, 올라온 시각)."""
    m = re.search(r'할 때:\s*([^\n·]*)', txt[:3000])
    w = m.group(1) if m else ''
    d = re.search(r'(20\d\d-\d\d-\d\d)(?:\s+(\d\d:\d\d))?', w)
    return dt.datetime.fromisoformat(d.group(1) + 'T' + (d.group(2) or '00:00')).replace(tzinfo=KST) if d else None


def b_goal(txt, title):
    """B 일감의 목표 — '목표:' 줄(없으면 제목)과 '마감:' 시각(첫 판). 12/20 연산 분배(작업실이 결과까지 확인)."""
    g = re.search(r'^\s*-?\s*\**목표\**\s*:\s*(.+)$', txt, re.M)
    d = re.search(r'^\s*-?\s*\**마감\**\s*:\s*(20\d\d-\d\d-\d\d)[ T](\d\d:\d\d)', txt, re.M)
    out = {'text': (g.group(1) if g else title).strip()[:120]}
    if d:
        out['due'] = iso(ts(d.group(1) + 'T' + d.group(2)))
    return out


def evals(hub):
    """검수 점수 — core/agents/agent_eval.jsonl의 id별 마지막 줄(score·verdict)."""
    E = {}
    for ln in read(os.path.join(hub, 'core', 'agents', 'agent_eval.jsonl')).splitlines()[-400:]:
        try:
            x = json.loads(ln)
        except ValueError:
            continue
        if isinstance(x, dict) and x.get('id'):
            E[str(x['id'])] = x
    return E


def goal_check(o, now, E):
    """목표와 어긋남 — 마감 넘김(아직 안 끝남) · 검수 점수 미달(3점 아래·버림). 이미 빨간 표시가 있으면 그대로."""
    if o.get('flag') or o.get('loose'):
        return o
    g = o.get('goal') or {}
    due = ts(g.get('due'))
    if due and o['state'] != 'done' and now > due + dt.timedelta(minutes=GRACE_MIN):
        o['flag'] = {'k': 'late', 'text': '마감 넘김', 'since': iso(due)}
        return o
    ev = E.get(o['id']) or next((v for k, v in E.items() if k.startswith(o['id'] + '-') or o['id'].startswith(k + '-')), None)
    if ev and (str(ev.get('verdict')) == '버림' or (isinstance(ev.get('score'), (int, float)) and ev['score'] < LOW_SCORE)):
        o['flag'] = {'k': 'low', 'text': '검수 미달', 'since': iso(ts(ev.get('at')) or now), 'score': ev.get('score'), 'who': ev.get('who')}
    return o


def b_result(hub, txt, stem, letters):
    """결과가 실제로 있나: '결과 둘 곳'의 core/ 길이 있거나, 결과 편지가 그 일감 이름을 부르거나."""
    m = re.search(r'결과 둘 곳:\s*([^\n]+)', txt)
    for q in re.findall(r'((?:core|workroom|radar|wealth|brief)/[^\s,`()]+)', m.group(1) if m else ''):
        if '<' in q or 'signal/' in q:
            continue
        if os.path.exists(os.path.join(hub, q.rstrip('/.'))):
            return q.rstrip('/.')
    key = re.sub(r'^\d{8}-\d{4}-', '', stem)
    for p, body in letters:
        if stem in body or key in body or key in os.path.basename(p):
            return os.path.relpath(p, hub)
    return ''


class _Done:
    """'처리:' 줄 풀이 — group(1) 날짜 YYYY-MM-DD, (2) 시각 HH:MM, (3) 누가(앞 이름 포함), (4) 설명."""
    def __init__(self, g):
        self.g = g

    def group(self, i):
        return self.g[i]


DONE_LINE = re.compile(r'^(?:-\s*)?\**처리:\**[ \t]*(.+)$', re.M)


def parse_done(txt, stem):
    """B 일감의 '처리:' 줄(12/28 매일 점검 — 여러 꼴을 다 읽음): '2026-12-28 20:36 B 실행기 — …', '듀엣 A 12-26 10:08 …',
    '듀엣 B가 12/26 저녁에 …', '끝남 — 2026-12-27 16:02 듀엣 B …', '2026-12-25 해석실(B) …'. 줄 맨 앞의 처리만 센다 —
    지시문 속 인용('… '처리: A가 이미 함'으로 닫는다')은 줄 가운데라 안 셈. 날짜가 없으면 처리로 안 봄."""
    t0 = id_time(stem)
    for m in DONE_LINE.finditer(txt[:20000]):
        body = m.group(1).strip()
        body = re.sub(r'^(끝남|끝냄|끝)\s*[—–-]\s*', '', body)
        d = re.search(r'(?<![\w.])(?:(20\d\d)-)?(\d{1,2})[-/](\d{1,2})(?![\d.])(?:일)?(?:[ T]+(\d{1,2}):(\d\d))?', body)
        if not d:
            continue
        y = int(d.group(1)) if d.group(1) else (t0.year if t0 else dt.datetime.now(KST).year)
        mo, dd = int(d.group(2)), int(d.group(3))
        if not d.group(1) and t0 and mo < t0.month:
            y += 1
        if not (1 <= mo <= 12 and 1 <= dd <= 31):
            continue
        hh, mi = (int(d.group(4)), int(d.group(5))) if d.group(4) else ((t0.hour, t0.minute) if t0 and (t0.month, t0.day) == (mo, dd) else (12, 0))
        if hh > 23:
            continue
        pre, post = body[:d.start()].strip(' ,—-'), body[d.end():].strip()
        post = re.sub(r'^(KST)?[ \t,]*', '', post)
        who, _, desc = post.partition('—')
        if not desc.strip():   # 줄표 없는 설명 — 누가(앞 이름)만 따로, 나머지는 설명
            who, desc = pre, post
        else:
            who = (pre + ' ' + who).strip()
        return _Done((None, f'{y:04d}-{mo:02d}-{dd:02d}', f'{hh:02d}:{mi:02d}', who.strip(), desc.strip()))
    return None


def b_hold(hub, now):
    """계정 B 쉼 창(core/a/LIMIT.json b_hold) — 지금 안이면 끝 시각, 아니면 None."""
    h = (load(os.path.join(hub, 'core', 'a', 'LIMIT.json'), {}) or {}).get('b_hold') or {}
    a, u = ts(h.get('since')), ts(h.get('until'))
    return u if a and u and a <= now < u else None


def from_b(F, hub):
    """계정 B 일감함 — 올라옴 · 잡음(선점) · 처리 · 결과 편지."""
    B, add = os.path.join(hub, 'core', 'b', 'inbox'), git_added(hub)
    hold = b_hold(hub, F.now)
    letters = None
    for p in glob.glob(os.path.join(B, '*.md')) + glob.glob(os.path.join(B, 'done', '*.md')):
        stem, fin = os.path.basename(p)[:-3], os.sep + 'done' + os.sep in p
        t0 = id_time(stem)
        if not t0 or F.now - t0 > dt.timedelta(hours=24 * 8 if not fin else KEEP_FLAG_H):
            continue
        txt = read(p)
        # 올라온 시각: 이름의 시각이 원칙이지만 앞날 이름(이어서 할 일)은 실제 올라온 때로
        up = add.get('core/b/inbox/' + stem + '.md')
        at = min(t0, up) if up else min(t0, F.now)
        when = b_when(txt, stem)
        title = (re.search(r'^#\s+(.+)$', txt, re.M) or [0, stem])[1].strip()
        by = re.sub(r'\s*\(.*', '', (re.search(r'보낸 곳:\s*([^\n·]+)', txt) or [0, ''])[1]).strip() or 'hq'
        api = bool(re.search(r'실행:\s*API', txt[:3000]))
        dm = parse_done(txt, stem)
        cl = load(os.path.join(hub, 'core', 'claims', 'b-' + stem + '.json'))
        if not fin and not dm and when and when > F.now + dt.timedelta(minutes=1) and not cl:
            continue   # 앞날 일감은 아직 지시가 아님(때가 되면 보임)
        if dm:
            at = min(at, ts(dm.group(1) + 'T' + dm.group(2)))
        start = max(at, when) if when and not fin else at
        if not fin and F.now - start > dt.timedelta(hours=KEEP_FLAG_H):
            continue
        o = F.get(clean_oid(stem), title=title[:110], by=by, at=iso(start), src='B 일감', path=os.path.relpath(p, hub))
        o.setdefault('goal', b_goal(txt, title))   # 12/20 연산 분배 — '목표 → 지금 결과' 칸(마감이 있으면 시한으로도 봄)
        F.line(o, at, 'cb' if by in ('b', 'cb') else 'bd' if 'duet' in by else 'ca', '맡김 — ' + title)
        if dm:
            te = ts(dm.group(1) + 'T' + dm.group(2))
            sm = re.search(r'소모:[^\n]*?(\d\d):(\d\d)\s*~', txt)
            ta = te.replace(hour=int(sm.group(1)), minute=int(sm.group(2))) if sm and int(sm.group(1)) < 24 else None
            if ta and ta > te:
                ta -= dt.timedelta(days=1)
            who = 'ca' if 'API' in dm.group(3) else 'cb'
            F.run(o, 'b', who=who, name='API 실행기' if who == 'ca' else None, at=iso(max(filter(None, (ta, at)))), end=iso(te), state='done')
            F.line(o, ta, who, '시작')
            F.line(o, te, who, '처리 — ' + dm.group(4))
            if letters is None:
                letters = [(q, read(q)[:6000]) for d in ('core/signal/*/inbox', 'core/signal/*/inbox/done', 'core/signal/*/done') for q in glob.glob(os.path.join(hub, d, '20*결과*.md'))
                           if (id_time(os.path.basename(q)) or F.now - dt.timedelta(days=9)) > F.now - dt.timedelta(days=3)]
            res = b_result(hub, txt, stem, letters)
            if res or len(dm.group(4).strip()) >= 6:   # B 약속: '처리:' 한 줄이 곧 결과 보고(파일이 있으면 길도)
                o['result'] = {'at': iso(te), 'text': dm.group(4)[:200], **({'path': res} if res else {})}
        elif fin:   # done/으로 옮겼는데 '처리:' 줄이 없음 → 결과 없음으로 드러남
            F.run(o, 'b', who='cb', at=iso(start), end=iso(start), state='done')
        elif cl and ts(cl.get('at')):
            a, u = ts(cl['at']), ts(cl.get('until'))
            who = 'ca' if 'API' in str(cl.get('by')) else 'cb'
            F.run(o, 'b', who=who, name='API 실행기' if who == 'ca' else None, at=iso(a), last=iso(a), state='work', limit=(u - a).total_seconds() / 60 if u else 60)
            F.line(o, a, who, '잡음(선점)')
        elif api:
            o['note'] = '서버 API 실행기 차례'
        elif hold and not fin:   # 12/28 매일 점검 — B가 쉬는 동안은 '실행 없음' 빨강 대신 쉼 표시
            o['note'] = f'B 쉼, {hold:%m/%d %H:%M} 뒤'
            o['b_hold'] = iso(hold)


def from_chat(F, hub):
    """제미나이 채팅·뮤즈 통로."""
    gs = load(os.path.join(hub, 'core', 'agents', 'gemchat', 'state.json'), {}) or {}
    add = git_added(hub)
    for k, v in (gs.get('pushed') or {}).items():
        t = ts(v.get('at'))
        if not t or F.now - t > dt.timedelta(hours=KEEP_FLAG_H):
            continue
        par = k[2:] if k.startswith('t-') and k[2:] in F.f else k
        o = F.get(par, title=v.get('title') or k, at=iso(t), src='제미나이 채팅')
        p = os.path.join(hub, 'core', 'agents', 'gemchat', 'out', k + '.md')
        r = F.run(o, 'chat|' + k, who='gem', at=iso(t), state='work', limit=CHAT_LIMIT, name='네온(채팅)')
        F.line(o, t, 'gem', '채팅 통로로 받음')
        if os.path.exists(p):
            te = add.get(os.path.relpath(p, hub)) or t
            r.update(state='done', end=iso(te))
            F.line(o, te, 'gem', '답 받음')
            o['result'] = {'at': iso(te), 'text': '답 받음', 'path': os.path.relpath(p, hub)}
    ms = load(os.path.join(hub, 'core', 'agents', 'muse', 'state.json'), {}) or {}
    got = ms.get('got') or {}
    for k, v in (ms.get('sent') or {}).items():
        t = ts(v)
        if not t or F.now - t > dt.timedelta(hours=KEEP_FLAG_H):
            continue
        rid = k[2:] if k.startswith('m-') and k[2:] in F.f else k
        req = next((r for r in F.f.get(rid, {}).get('runs', []) if r['key'] == rid + '|muse'), None)
        if k in (ms.get('sub') or {}) and k not in got:
            if req and req['state'] == 'work':
                req.update(state='sent', note='다른 동료에게 넘김')
            continue   # 다른 동료에게 넘어간 일
        o = F.get(rid, title=re.sub(r'^(m-)?20\d{6}-(\d{4}-)?', '', k).replace('-', ' '), at=iso(t), src='뮤즈 통로')
        if req and req['state'] in ('done', 'fail', 'sent'):
            continue  # 같은 일감의 결과가 이미 있으면 보낸 기록으로 되살리지 않는다
        F.run(o, req['key'] if req else 'muse', who='muse', at=iso(t), state='done' if k in got else 'work',
              end=iso(ts(got.get(k))) if k in got else None, limit=MUSE_LIMIT, received=True)
        F.line(o, t, 'muse', '보냄')
        if k in got:
            o['result'] = {'at': iso(ts(got[k])), 'text': '답 받음'}


def from_loose(F, beats):
    """지시 번호 없는 한 줄 — 빠뜨리지 않고 보이되 빨간 표시는 하지 않는다. 하루 안 것만."""
    for b in beats:
        t = ts(b.get('at'))
        if re.match(r'\s*(<[a-zA-Z/]|요청 처리\s*$|\[Request |Caveat:)', str(b.get('task') or '')):
            continue   # AI끼리 주고받은 속 글과 이름 없는 줄은 지시가 아니다(12/30)
        if not t or b.get('oid') or F.now - t > dt.timedelta(hours=KEEP_H):
            continue
        k = 'x-' + '|'.join(str(b.get(x) or '') for x in ('who', 'project', 'sid')) + ('' if b.get('project') or b.get('sid') else str(b.get('task'))[:30])
        o = F.get(k, title=b.get('task') or b.get('project'), project=b.get('project'), by=b.get('asker'), at=iso(t), src='한 줄 보고', loose=True)
        st = {'done': 'done', 'wait': 'wait'}.get(b.get('step'), 'work')
        quiet = st != 'done' and F.now - t > dt.timedelta(minutes=30 if st == 'work' else 60)
        F.run(o, 'x', who=b.get('who'), at=iso(t), last=iso(t), state='quiet' if quiet else st, end=iso(t) if st == 'done' else None)
        if b.get('result'):
            o['result'] = {'at': iso(t), 'text': str(b['result'])[:200]}
        F.line(o, t, b.get('who'), STEP_KO.get(b.get('step'), '') + ' — ' + str(b.get('task') or ''))


# ---------------------------------------------------------------- 판정
def judge(o, now):
    """흐름 하나의 상태·빨간 표시."""
    R, at = o['runs'], ts(o.get('at')) or now
    mins = lambda a: (now - a).total_seconds() / 60   # noqa: E731
    live = [r for r in R if r['state'] in ('work', 'wait', 'hold', 'sent')]
    # 시한 뒤 경고를 띄우는 여유 시간은 작업 시간이 아니다. 한 줄 보고는 지도와 같이 30분.
    for r in live:
        if r['state'] != 'work':
            continue
        base = ts(r.get('last') or r.get('at'))
        limit = min(float(r.get('limit') or 30), 30 if r.get('last') and r.get('key') != 'b' else DROP_H * 60)
        until = base + dt.timedelta(minutes=limit) if base else None
        if not base or not base <= now < until or r.get('end'):
            r['state'] = 'quiet'
        else:
            r['until'] = iso(until)
    o.pop('flag', None)
    if o.get('loose'):
        o['state'] = 'work' if any(r['state'] == 'work' for r in R) else 'wait' if live else 'done'
        return o
    if o.get('result') and not live:
        o['state'] = 'done'
        return o
    late = []
    for r in live:
        if r['state'] == 'hold':
            continue
        base = ts(r.get('last') or r.get('at')) or at
        if mins(base) > float(r.get('limit') or 120) + GRACE_MIN:
            late.append((base + dt.timedelta(minutes=float(r.get('limit') or 120)), r))
            r['late'] = True
    if not R:
        bh = ts(o.get('b_hold'))
        if mins(at) > NORUN_MIN and not (bh and now < bh):
            o['flag'] = {'k': 'norun', 'text': '실행 없음', 'since': iso(at)}
        o['state'] = 'wait'
    elif live:
        if late:
            o['flag'] = {'k': 'late', 'text': '시한 넘김', 'since': iso(min(x[0] for x in late))}
        o['state'] = 'work' if any(r['state'] == 'work' for r in live) else 'wait'
    else:
        end = max((ts(r.get('end')) for r in R if r.get('end')), default=at)
        o['state'] = 'done'
        if all(r['state'] == 'fail' for r in R):   # 답이 아예 안 온 것(시한)과 '못 한다'는 답이 온 것을 가름(dot 12/20)
            o['flag'] = {'k': 'late', 'text': '시한 넘김', 'since': iso(end)} if any(r.get('why') == 'timeout' for r in R) else {'k': 'fail', 'text': '못 함', 'since': iso(end)}
        elif mins(end) > GRACE_MIN:
            o['flag'] = {'k': 'nores', 'text': '결과 없음', 'since': iso(end)}
    return o


def age_out(o, now):
    """석스님 지시·B 일감은 48시간까지 빨강, 동료 한 건은 6시간 뒤 '못 끝냄'(회색)으로 닫는다 — 12/19 석스님 '21시간째' 경고 정리와 같은 규칙."""
    if o.get('flag') and not o.get('order') and o.get('src') in ('일감 통로', '제미나이 채팅', '뮤즈 통로') and now - (ts(o['flag']['since']) or now) > dt.timedelta(hours=DROP_H):
        o['closed'] = '못 끝냄 — ' + o.pop('flag')['text']
        o['state'] = 'done'


def group(rows):
    """한 곳에서 같은 때 같은 이유로 걸린 자동 일감(실적 레이더 풀이 10장 등)은 한 줄로 — 제목 앞 두 낱말·보낸 길·표시가 같은 셋 이상."""
    key = lambda o: (o.get('src'), (o.get('flag') or {}).get('k') or o['state'], ' '.join(o['title'].split()[:2])) if not o.get('order') and not o.get('loose') and o.get('src') != 'B 일감' else None   # noqa: E731
    by = {}
    for o in rows:
        if key(o):
            by.setdefault(key(o), []).append(o)
    out = []
    for o in rows:
        g = by.get(key(o)) or []
        if len(g) < 3:
            out.append(o)
        elif g[0] is o:
            out.append({**o, 'title': ' '.join(o['title'].split()[:3]) + ' 외 %d건' % (len(g) - 1), 'group': [{'title': x['title'], 'at': x['at'], 'last': x['last']} for x in g]})
    return out


PRIV = re.compile(r'보유|비중|계좌|잔고|평단|매수가|손익')


def build(hub=HUB, L=None, beats=(), now=None, cap=90):
    """흐름 목록(빨강 → 하는 중 → 끝, 저마다 새것부터). 잠금 뒤 서버에서만 L·beats를 준다."""
    now = now or dt.datetime.now(KST)
    F = Flows(now)
    pats = [os.path.join(hub, 'core', 'workroom', 'flow', '20*.jsonl')]
    if L:
        from_orders(F, L)
        pats.append(os.path.join(L, 'workroom-beats', 'flow-*.jsonl'))
    from_b(F, hub)
    from_req(F, hub)
    from_chat(F, hub)
    from_lines(F, read_lines(*pats))
    from_loose(F, beats)
    E = evals(hub)
    out, cnt = [], {'flag': 0, 'work': 0, 'done': 0}
    for o in F.f.values():
        if not o.get('title') or not o.get('at'):
            continue
        o['runs'].sort(key=lambda r: r.get('at') or '')
        judge(o, now)
        goal_check(o, now, E)
        age_out(o, now)
        seen, ls = set(), []
        for x in sorted(o['lines'], key=lambda x: x['at']):
            if (x['at'], x['who'], x['text']) not in seen:
                seen.add((x['at'], x['who'], x['text']))
                ls.append(x)
        o['lines'] = ls[-16:]
        last = max([o['at']] + [x['at'] for x in ls] + [r.get('end') or '' for r in o['runs']])
        if now - (ts(last) or now) > dt.timedelta(hours=KEEP_FLAG_H if o.get('flag') else KEEP_H):
            continue
        o['last'] = last
        if not L and PRIV.search(o['title']):   # 공개 허브 것만 볼 때 한 번 더 거름
            continue
        for r in o['runs']:
            r.pop('key', None)
            r.pop('last', None)
        cnt['flag' if o.get('flag') else 'done' if o['state'] == 'done' else 'work'] += 1
        out.append(o)
    out.sort(key=lambda o: o['last'], reverse=True)
    out.sort(key=lambda o: 0 if o.get('flag') and o.get('by') == '석스님' else 1 if o.get('flag') else 4 if o['state'] == 'done' else 3 if o.get('loose') and o['state'] != 'work' else 2)
    out = group(out)
    cnt['flag'] = sum(1 for o in out if o.get('flag'))
    nd, rows = 0, []
    for o in out:   # 화면이 8초마다 받으니 가볍게 — 끝난 줄은 24개, 자세한 줄은 끝난 것 5·나머지 12
        fin = o['state'] == 'done' and not o.get('flag')
        nd += fin
        if not fin or nd <= 24:
            rows.append({**o, 'lines': o['lines'][-5 if fin else -12:]})
    return {'rows': rows[:cap], 'n': cnt, 'at': iso(now)}


def selftest():
    import shutil
    import tempfile
    H, L = tempfile.mkdtemp(), tempfile.mkdtemp()
    now = dt.datetime(2026, 12, 20, 9, 0, tzinfo=KST)
    w = lambda root, p, s: (os.makedirs(os.path.dirname(os.path.join(root, p)), exist_ok=True), open(os.path.join(root, p), 'w', encoding='utf-8').write(s if isinstance(s, str) else json.dumps(s, ensure_ascii=False)))   # noqa: E731
    at = lambda m: iso(now - dt.timedelta(minutes=m))   # noqa: E731
    w(L, 'workroom/orders/in/20261220-080000-aa.json', {'id': '20261220-080000-aa', 'at': at(60), 'text': '표지 바꿔', 'project': '브리프'})
    w(L, 'workroom/orders/done/20261220-085000-bb.json', {'id': '20261220-085000-bb', 'at': at(10), 'text': '글자 크게', 'sent_at': at(9)})
    lines = [{'oid': 'T1', 'step': 'order', 'who': 'ca', 'task': '지도 고치기', 'at': at(50)}, {'oid': 'T1', 'step': 'start', 'who': 'cb', 'asker': '클로드 A', 'task': '지도 코드', 'at': at(45), 'ttl_h': 2},
             {'oid': 'T2', 'step': 'start', 'who': 'dot', 'asker': '오퍼스 B', 'task': '점검', 'at': at(200), 'ttl_h': 2},
             {'oid': 'T3', 'step': 'start', 'who': 'cb', 'task': '글 쓰기', 'at': at(40)}, {'oid': 'T3', 'step': 'done', 'who': 'cb', 'task': '글 쓰기', 'at': at(30)},
             {'oid': 'T4', 'step': 'start', 'who': 'cb', 'task': '글 쓰기', 'at': at(40)}, {'oid': 'T4', 'step': 'done', 'who': 'cb', 'task': '글 쓰기', 'result': 'core/x.md', 'at': at(30)}]
    w(L, 'workroom-beats/flow-20261220.jsonl', '\n'.join(json.dumps(x, ensure_ascii=False) for x in lines) + '\n{깨진 줄\n')
    w(H, 'core/agents/tasks/req/20261220-0700-gpt-a.json', {'id': '20261220-0700-gpt-a', 'to': 'gpt', 'title': '늦은 일', 'timeout_min': 20})
    w(H, 'core/agents/tasks/req/20261220-0850-gem-b.json', {'id': '20261220-0850-gem-b', 'to': ['gemini', 'gpt'], 'title': '두 팀', 'timeout_min': 20, 'oid': 'T1'})
    w(H, 'core/agents/tasks/out/20261220-0850-gem-b.gemini.json', {'finished': at(5), 'answer': 'x'})
    w(H, 'core/agents/tasks/req/20261220-0855-grok.json', {'to': 'grok', 'title': '그림 확인', 'timeout_min': 10})
    w(H, 'core/agents/tasks/req/20261220-0849-grok.json', {'to': 'grok', 'title': '시한 지난 확인', 'timeout_min': 10})
    w(H, 'core/agents/tasks/req/20261220-0905-grok.json', {'to': 'grok', 'title': '나중에 할 일'})
    w(H, 'core/agents/muse/state.json', {'sent': {'m-20261220-a': at(40), 'm-20261220-b': at(3), 'm-20261220-c': at(280)}, 'got': {'m-20261220-b': at(1)}})
    w(H, 'core/agents/tasks/req/20261220-0600-gpt-c.json', {'id': '20261220-0600-gpt-c', 'to': 'gpt', 'title': '실패한 일'})
    w(H, 'core/agents/tasks/out/20261220-0600-gpt-c.gpt.err.json', {'finished': at(90), 'error': '한도'})
    w(H, 'core/b/inbox/20261220-0800-가.md', '# 가 일\n- 보낸 곳: hq(전략실)\n- 할 때: 바로\n')
    w(H, 'core/b/inbox/20261220-0801-나.md', '# 나 일\n- 할 때: 2026-12-21 09:00 KST 이후\n')
    w(H, 'core/b/inbox/20261220-0802-다.md', '# 다 일\n- 할 때: 바로\n')
    w(H, 'core/claims/b-20261220-0802-다.json', {'by': 'B 실행기', 'at': at(20), 'until': at(-40)})
    w(H, 'core/b/inbox/done/20261220-0700-라.md', '처리: 2026-12-20 08:10 B 실행기\n소모: 07:30~08:10\n\n# 라 일\n- 결과 둘 곳: core/b/results/라.md\n')
    w(H, 'core/b/inbox/done/20261220-0701-마.md', '처리: 2026-12-20 08:10 B 실행기 — 다 함\n\n# 마 일\n- 결과 둘 곳: core/b/results/마.md\n')
    w(H, 'core/b/results/마.md', 'ok')
    w(H, 'core/b/inbox/done/20261220-0702-바.md', '처리: 듀엣 A 12-20 08:30 장부 두 곳 고치고 확인함\n\n# 바 일\n')
    w(H, 'core/b/inbox/done/20261220-0703-사.md', '처리: 끝남 — 2026-12-20 08:20 듀엣 B — 결과 편지까지 보냄\n\n# 사 일\n')
    w(H, 'core/b/inbox/done/20261220-0704-아.md', "# 아 일\n1. 이미 했으면 '처리: A가 이미 함'으로 닫는다\n")
    w(H, 'core/b/inbox/done/20261220-0705-자.md', '처리: 듀엣 B가 12/20 아침에 뮤즈 답 셋을 장부로 옮김\n\n# 자 일\n')
    w(H, 'core/b/inbox/done/20261220-0706-차.md', '처리: 듀엣 A v1.5 판으로 두 곳 고침\n\n# 차 일\n')
    r = build(H, L, [{'who': 'ca', 'step': 'start', 'task': '번호 없는 일', 'project': 'P', 'at': at(90)}], now)
    g = {o['id']: o for o in r['rows']}
    fl = lambda k: (g[k].get('flag') or {}).get('k')   # noqa: E731
    want = {'20261220-080000-aa': 'norun', '20261220-085000-bb': None, 'T1': None, 'T2': 'late', 'T3': 'nores', 'T4': None, '20261220-0700-gpt-a': 'late',
            '20261220-0600-gpt-c': 'fail', '20261220-0800-가': 'norun', '20261220-0802-다': None, '20261220-0700-라': 'nores', '20261220-0701-마': None, 'x-ca|P|': None,
            '20261220-0702-바': None, '20261220-0703-사': None, '20261220-0704-아': 'nores', '20261220-0705-자': None, '20261220-0706-차': 'nores'}
    bad = [(k, v, k in g and fl(k)) for k, v in want.items() if k not in g or fl(k) != v]
    for k, state in [('20261220-0855-grok', 'work'), ('20261220-0849-grok', 'quiet'), ('20261220-0905-grok', 'quiet'),
                     ('m-20261220-a', 'work'), ('m-20261220-b', 'done'), ('m-20261220-c', 'quiet'), ('T2', 'quiet')]:
        run = g[k]['runs'][0]
        if run['state'] != state or state == 'work' and not (run.get('received') and ts(run['until']) > now):
            bad.append((k, run))
    if '20261220-0801-나' in g:
        bad.append('앞날 일감이 보임')
    if len(g['T1']['runs']) != 3 or g['T1']['by'] != '석스님' or g['T1']['state'] != 'work':
        bad.append(('T1 묶기', g['T1']))
    if r['rows'][0]['by'] != '석스님' or not r['rows'][0].get('flag'):
        bad.append('석스님 지시 빨강이 맨 앞이 아님')
    if any(o['title'] in ('표지 바꿔', '글자 크게') for o in build(H, None, (), now)['rows']):
        bad.append('자료 폴더 없이 명령 글이 보임')
    w(H, 'core/a/LIMIT.json', {'b_hold': {'since': at(600), 'until': iso(now + dt.timedelta(days=1))}})
    g2 = {o['id']: o for o in build(H, L, (), now)['rows']}
    if (g2['20261220-0800-가'].get('flag') or {}).get('k') or 'B 쉼' not in str(g2['20261220-0800-가'].get('note')):
        bad.append(('B 쉼 표시', g2['20261220-0800-가']))
    shutil.rmtree(H)
    shutil.rmtree(L)
    print('통과 %d' % (len(want) + 12) if not bad else ('틀림', bad))
    return 1 if bad else 0


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['selftest']:
        sys.exit(selftest())
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d   # noqa: E731
    res = build(os.path.abspath(opt('--hub', HUB)), opt('--data'))
    if '--json' in a:
        print(json.dumps(res, ensure_ascii=False, indent=1))
    else:
        print(res['n'])
        for o in res['rows']:
            print((o.get('flag') or {}).get('text', '') or o['state'], '|', o['at'][5:16], '|', o.get('by') or '-', '→', ', '.join((r.get('name') or r['who']) + ':' + r['state'] for r in o['runs']) or '(없음)',
                  '→', (o.get('result') or {}).get('path') or (o.get('result') or {}).get('text') or '-', '|', o['title'][:60])
