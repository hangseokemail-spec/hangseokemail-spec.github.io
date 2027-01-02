#!/usr/bin/env python3
"""신호줄 감시 — 허브 core/signal/<앱>/inbox/ 의 새 편지를 찾아 '즉시' 편지면 그 앱 예약(Claude 루틴)을 API 트리거로 깨운다.
주문 O-hq-16(2026-11-29 선생님 "일단 신호줄 만들어두고 한번만 해보면서 테스트"). 표준 라이브러리만. 감시는 코드라 토큰 0.

  signal_watch.py run  [--dry] [--hub 폴더] [--state 폴더] [--now ISO]   새 편지 처리(서버 작업 signal-watch가 부름)
  signal_watch.py idle [--hub …] [--state …]                            할 일이 없으면 0(실행기 skip_if용), 있으면 1
  signal_watch.py show [--hub …] [--state …]                            장부 요약
  core/a/LIMIT.json(계정 A 한도 표시) 중이면 A 몫(core/a/HANDOFF.json)을 B 일감으로 쓴다(편지 처리 뒤 — 다음 회차가 깨움)(a_handoff.py, 12/14).
  --ledger 폴더(seoks-ledger)를 주면 지휘 우편함 command/b-duet/inbox 의 '새편지'로 계정 B 듀엣 루틴도 깨운다(command_watch.py, 12/12).

동작(README core/signal/README.md):
  · 새 편지 = 장부(state/signal_seen.json)에 없는 core/signal/*/inbox/*.md(README.md 빼고) + 계정 B 일감 core/b/inbox/*.md(받는 곳 b, 늘 즉시 — '할 때'가 앞날이면 그때, 12/8). 장부가 처음이면 24시간 넘은 편지는 기록만.
  · 급함이 '즉시'가 아니면 '다음 정기'로 기록만(그 앱 정기 실행이 읽음).
  · '즉시'면 routes.json의 그 앱 예약을 부른다: POST https://api.anthropic.com/v1/claude_code/routines/{id}/fire,
    Authorization: Bearer <SIG_TOKEN_앱 비밀값>, 본문 {"text": 편지 경로와 한 줄 요약}.
  · 멱등 키가 없어서 서버 장부 state/signal_fired.jsonl 로 중복을 막는다: 편지 하나는 한 번만 부르고, 같은 앱은 10분에 1번·하루 상한.
  · 화~토 04:20~08:45(발행 창)이면 깨우지 않고 그 창 끝으로 미룬다(routes.json hold).
  · 실패(5xx·연결)는 2번 더 해 보고, 그래도 안 되면(또는 401·403·404·400) core/signal/hq/inbox 에 실패 편지(급함: 다음 정기).
  · 토큰이 없거나 --dry면 부르지 않고 '부를 주소·본문'만 출력(토큰이 생기면 6시간 안의 편지는 그때 부름).
  · 공개 요약 core/signal/status.json 은 편지 상태가 바뀔 때만 고친다(토큰·본문 없음).
  · 겹침 막기(O-hq-18): 한 번에 한 감시만 돈다(state/locks/signal-watch-self.lock — 실행기 job 잠금과 별도, 손으로 돌려도 막힘).
    부른 편지는 부른 즉시 장부에 적는다(도중에 죽어도 두 번 부르지 않음). 편지에 '- 처리:' 줄이 있으면 부르지 않는다(handled).
  · 묵은 편지(12/19 석스님 "이런건 빨리 처리하자"): hq 편지가 '즉시'인데 30분, '다음 정기'인데 정기 회차(12:17·21:17)가 90분 지나도록 '처리:' 줄이 없으면
    한 번에 묶어 수신기를 다시 깨운다(overdue·fire_batch, 편지마다 2번까지·60분 간격) + 작업실에 '밀린 편지 N장' 한 줄. 장부 state/signal_overdue.json.
키 값은 출력·기록하지 않는다(토큰은 환경 변수로만 받고 마지막 4자도 안 찍음).
"""
import argparse, datetime as dt, fcntl, glob, json, os, re, sys, time, urllib.error, urllib.request

KST = dt.timezone(dt.timedelta(hours=9))
API = 'https://api.anthropic.com/v1/claude_code/routines/{rid}/fire'
BETA = 'experimental-cc-routine-2026-04-01'
API_VERSION = '2023-06-01'  # 문서: 2023-06-01 뒤 모든 판을 받고 동작은 같음
FIELDS = ['보낸 곳', '받는 곳', '급함', '할 일', '읽을 파일', '마감', '회신 받을 곳', '할 때']
B_INBOX = ('core', 'b', 'inbox')  # 계정 B 일감 — 올라오면 B 실행기(즉시)를 깨움(12/8 석스님 "즉시 깨우기로 가자")
A = None


def now_kst():
    if A and A.now:
        t = dt.datetime.fromisoformat(A.now)
        return t if t.tzinfo else t.replace(tzinfo=KST)
    return dt.datetime.now(KST)


def jload(p, d):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return d


def jdump(o, p):
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(o, f, ensure_ascii=False, indent=1)
        f.write('\n')
    os.replace(tmp, p)


def say(*a):
    print(*a, flush=True)


# ───────── 편지 ─────────
def letters(hub):
    out = []
    for p in sorted(glob.glob(os.path.join(hub, 'core', 'signal', '*', 'inbox', '*.md'))):
        if os.path.basename(p).lower() == 'readme.md':
            continue
        out.append(os.path.relpath(p, hub))
    for p in sorted(glob.glob(os.path.join(hub, *B_INBOX, '*.md'))):
        if os.path.basename(p).lower() != 'readme.md':
            out.append(os.path.relpath(p, hub))
    return out


def parse(hub, rel):
    """편지 머리의 '- 이름: 값' 줄을 읽는다. 받는 곳 = 폴더 이름(편지의 받는 곳 칸보다 폴더가 이김)."""
    txt = open(os.path.join(hub, rel), encoding='utf-8').read()
    f = {}
    for line in txt.splitlines():
        m = re.match(r'\s*[-*]\s*\**([^:*]+?)\**\s*:\s*(.*)$', line)
        if m and m.group(1).strip() in FIELDS and m.group(1).strip() not in f:
            f[m.group(1).strip()] = m.group(2).strip()
    title = next((l.lstrip('# ').strip() for l in txt.splitlines() if l.startswith('#')), os.path.basename(rel))
    f['_title'] = title
    parts = rel.replace(os.sep, '/').split('/')
    if tuple(parts[:3]) == B_INBOX:
        # 계정 B 일감: 급함 칸과 상관없이 깨운다(정기 7번을 기다리지 않게). '할 때'가 앞날이면 그때까지 미룸.
        f['_app'] = 'b'
        f['_urgent'] = True
        f['_api'] = bool(re.search(r'^\s*[-*]\s*실행\s*:\s*API', txt, re.M))   # 서버 API 실행기 몫 — B를 헛깨우지 않음(12/19)
        try:   # 서버 키가 모두 막힌 동안(api_budget.json api_down)은 API 일감도 B가 잡는다. SEC·Finviz가 필요한 것은 집 PC 길(12/25 계정 A 편지 1925)
            sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'agents'))
            import api_down
            f['_down'] = api_down.route(os.path.basename(rel), txt, path=os.path.join(hub, 'core', 'agents', 'api_budget.json')) if f['_api'] else None
        except Exception:  # noqa: BLE001
            f['_down'] = None
        if f['_down'] == 'B':
            f['_api'] = False
        try:   # 계정 A가 보낸 일감은 「계정 A 업무 이어받기」로 넘김(core/b/a_forward.py, 12/20 10:03 석스님) — B를 깨우지 않음
            sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'b'))
            import a_forward
            f['_fwd'] = a_forward.from_a(os.path.basename(rel), txt)
        except Exception:  # noqa: BLE001
            f['_fwd'] = False
        m = re.search(r'(\d{4}-\d{2}-\d{2})(?:\s*\([^)]*\))?\s+(\d{1,2}:\d{2})', f.get('할 때', ''))
        if m:
            try:
                f['_not_before'] = dt.datetime.strptime(m.group(1) + ' ' + m.group(2), '%Y-%m-%d %H:%M').replace(tzinfo=KST)
            except ValueError:
                pass
    else:
        f['_app'] = parts[2]
        f['_urgent'] = f.get('급함', '').replace(' ', '').startswith('즉시')
        # 12/9 18:47 석스님 "b한테 편지오면 … 거의 즉시" — 전략실 편지함의 계정 B 편지(-b-)는 급함 칸과 상관없이 바로 깨운다
        if parts[2] == 'hq' and re.search(r'-b-', os.path.basename(rel)):
            f['_urgent'] = True
    f['_handled'] = any(re.match(r'\s*(?:[-*>]\s*)?\**처리\**\s*:', l) for l in txt.splitlines())  # O-hq-18 겹침 규칙 ①
    return f


def backup_fired(hub):
    """Actions 예비 신호선이 깨운 편지 경로 모음(core/signal/backup_fired.jsonl)."""
    out = set()
    try:
        for line in open(os.path.join(hub, 'core', 'signal', 'backup_fired.jsonl'), encoding='utf-8'):
            try:
                r = json.loads(line)
                if r.get('status') == 'fired':
                    out.add(r.get('rel'))
            except ValueError:
                pass
    except OSError:
        pass
    return out


def stamp_of(rel):
    m = re.match(r'(\d{4}-?\d{2}-?\d{2})-(\d{4})', os.path.basename(rel))   # 실행기 실패 편지는 2026-12-21-0900-… 꼴
    if not m:
        return None
    try:
        return dt.datetime.strptime(m.group(1).replace('-', '') + m.group(2), '%Y%m%d%H%M').replace(tzinfo=KST)
    except ValueError:
        return None


# ───────── 경로표 ─────────
def routes(hub):
    return jload(os.path.join(hub, 'core', 'signal', 'routes.json'), {}) or {}


def _hm(s):
    h, m = s.split(':')
    return int(h), int(m)


def hold_end(rt, defaults, now):
    """지금이 깨우지 않는 창이면 그 창 끝 시각, 아니면 None. hold: [[요일(1=월…7=일, '2-6' 꼴), 'HH:MM', 'HH:MM'], …]"""
    for w in rt.get('hold', defaults.get('hold', [])):
        days, a, b = w
        lo, hi = (map(int, str(days).split('-')) if '-' in str(days) else (int(days), int(days)))
        if not (lo <= now.isoweekday() <= hi):
            continue
        t0 = now.replace(hour=_hm(a)[0], minute=_hm(a)[1], second=0, microsecond=0)
        t1 = now.replace(hour=_hm(b)[0], minute=_hm(b)[1], second=0, microsecond=0)
        if t0 <= now < t1:
            return t1
    return None


# ───────── 장부 ─────────
def paths(state):
    return os.path.join(state, 'signal_seen.json'), os.path.join(state, 'signal_fired.jsonl')


def fired_rows(fp):
    rows = []
    try:
        for l in open(fp, encoding='utf-8'):
            try:
                rows.append(json.loads(l))
            except ValueError:
                pass
    except OSError:
        pass
    return rows


def append_fired(fp, rec):
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    with open(fp, 'a', encoding='utf-8') as f:
        f.write(json.dumps(rec, ensure_ascii=False) + '\n')


FINAL = {'fired', 'failed', 'next-regular', 'no-route', 'old', 'bad', 'handled', 'mailbox'}


def todo(seen, rel, now, tok_ok):
    """이 편지를 지금 다룰 차례인가."""
    s = seen.get(rel)
    if s is None:
        return True
    st = s.get('status')
    if st in FINAL:
        return False
    if st == 'deferred':
        return now >= dt.datetime.fromisoformat(s['not_before'])
    if st in ('no-token', 'dry'):  # 토큰이 생기면 6시간 안의 편지는 그때 부름
        at = dt.datetime.fromisoformat(s.get('first_at', s.get('at')))
        return tok_ok(s.get('app')) and now - at < dt.timedelta(hours=6)
    return False


def token_name(app, rt):
    return rt.get('token_secret') or 'SIG_TOKEN_' + re.sub(r'[^A-Z0-9]', '_', app.upper())


def token_val(app, rt):
    """(이름, 값) — 비밀값 이름은 대소문자가 갈릴 수 있어(SIG_TOKEN_hq / SIG_TOKEN_HQ) 둘 다 찾아본다(O-hq-17)."""
    n = token_name(app, rt)
    for c in (n, n.upper(), n[:10] + n[10:].lower() if n.startswith('SIG_TOKEN_') else n):
        if (os.environ.get(c) or '').strip():
            return c, os.environ[c].strip()
    return n, None


def hq_route(hub, apps, now, rel=''):
    """hq 편지를 받을 루틴. 계정 A 한도 표시(core/a/LIMIT.json) 중이면 A 신호 수신기 대신 계정 B 실행기(즉시)로 —
    12/20 석스님 "계정 a가 했던 일도 여기서(계정 B 「계정 A 업무 이어받기」) 해야해.. 제한 걸리기 직전이라".
    A 수신기는 한도에 걸리면 깨워도 일을 못 하므로 편지가 묵는다. B 루틴 id가 없거나 한도 표시가 꺼졌으면 원래 길."""
    rt = apps.get('hq') or {}
    b = apps.get('b') or {}
    try:
        import a_handoff
        on = a_handoff.limit_until(hub, now)
        if not on and '-안끝남-' not in rel and not a_handoff.b_hold(hub, now):   # B가 못 끝낸 일을 알리는 편지는 A가 본다(초안 PR 합치기)
            on = a_handoff.letters_until(hub, now)
    except Exception:  # noqa: BLE001
        on = None
    if on and b.get('routine_id'):
        return dict(rt, routine_id=b['routine_id'], token_secret=b.get('token_secret') or 'SIG_TOKEN_b',
                    name='B 실행기(A 한도 대행)', a_limit=True)
    return rt


def b_held(hub, now, rel, f=None):
    """계정 B 쉼 창(core/a/LIMIT.json b_hold, 12/25 석스님) 안이라 미룰 hq·b 편지면 창 끝, 아니면 None. 석스님 편지와 '-안끝남-'은 A가 받는다."""
    try:
        import a_handoff
        f = f or parse(hub, rel)
        with open(os.path.join(hub, rel), encoding='utf-8') as fh:
            return a_handoff.hold_letter(hub, now, rel, fh.read(), f.get('급함', ''))
    except Exception:  # noqa: BLE001 — 판단이 깨지면 원래 길
        return None


# ───────── 부르기 ─────────
def fire(rid, token, text, timeout=30):
    body = json.dumps({'text': text}, ensure_ascii=False).encode('utf-8')
    req = urllib.request.Request(API.format(rid=rid), data=body, method='POST', headers={
        'Authorization': 'Bearer ' + token, 'anthropic-version': API_VERSION, 'anthropic-beta': BETA,
        'Content-Type': 'application/json', 'User-Agent': 'seoks-signal-watch/1'})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            d = json.loads(r.read().decode('utf-8') or '{}')
            return r.status, d, None
    except urllib.error.HTTPError as e:
        try:
            d = json.loads(e.read().decode('utf-8') or '{}')
        except ValueError:
            d = {}
        return e.code, d, e.headers.get('Retry-After')
    except Exception as e:  # 연결 실패 등
        return 0, {'error': {'type': e.__class__.__name__}}, None


def fire_text(rel, f, rt):
    lines = [f'[신호 편지] {rel}',
             f'받는 곳: {f["_app"]}({rt.get("name", "-")}, 원래 예약 {rt.get("home_routine") or "-"}) · 보낸 곳: {f.get("보낸 곳", "-")} · 급함: {f.get("급함", "-")}',
             f'제목: {f["_title"]}',
             f'할 일(요약): {f.get("할 일", "-")[:300]}',
             f'마감: {f.get("마감", "-")} · 회신: {f.get("회신 받을 곳", "core/signal/hq/inbox/")}',
             '이 편지 파일만 읽고 그 일만 한 뒤, 회신을 회신 받을 곳에 쓰고 끝내세요(허브 core/signal/README.md).']
    if rt.get('a_limit'):
        lines.append('[A 한도 대행] 계정 A 한도 중이라 A 신호 수신기 대신 계정 B가 받았다 — core/b/CHANNEL.md 「A 한도 중 hq 편지」 절대로 '
                     '수신기처럼 처리(claim signal-<파일 이름>, 처리: 줄, inbox/done/으로 git mv). A 예약 고치기는 하지 않고 회신에 "계정 A 몫"으로.')
    return '\n'.join(lines)[:60000]


# ───────── 묵은 편지 다시 깨우기 (12/19) ─────────
REGULAR = ((12, 17), (21, 17))     # 주문서 실행기 정기 회차(README 2절)
LATE_MIN, SLOT_MIN, AGAIN_MIN, MAX_WAKE, OLD_H, BATCH = 30, 90, 60, 2, 48, 15


def claimed(hub, key, now):
    """그 작업키의 살아 있는 선점(core/claims)이 있나. 이름에 '· 끝남'이 붙은 선점은 만료돼도 있다고 본다(끝났고 PR 합치기만 남음, 1/1)."""
    c = jload(os.path.join(hub, 'core', 'claims', re.sub(r'(?i)\.md$', '', re.sub(r'[\\/:*?"<>|\s]+', '-', key))[:120] + '.json'), {}) or {}
    if '· 끝남' in str(c.get('by') or ''):
        return True
    try:
        return dt.datetime.fromisoformat(c['until']) > now
    except (KeyError, ValueError, TypeError):
        return False


def missed_regular(ts, now):
    """편지가 온 뒤 정기 회차가 지나고 SLOT_MIN분이 더 됐나."""
    for d in range(0, 3):
        for h, m in REGULAR:
            slot = (ts + dt.timedelta(days=d)).replace(hour=h, minute=m, second=0, microsecond=0)
            if slot > ts:
                return now >= slot + dt.timedelta(minutes=SLOT_MIN)
    return False


def overdue(hub, now, wakes, late_min=LATE_MIN, apps=None):
    """수신기가 맡는 편지함(hq, apps를 주면 깨울 길이 있는 앱의 즉시 편지도)에서 묵은 편지 [경로 …](오래된 순). wakes = {경로: {'n': 깨운 횟수, 'at': 마지막}} — 처음 깨움도 여기 넣어 준다."""
    out = []
    for rel in letters(hub):
        rel = rel.replace(os.sep, '/')
        ts, box = stamp_of(rel), rel.split('/')[2]
        rt = (apps or {}).get(box) or {}
        if not rel.startswith('core/signal/') or not (box == 'hq' or (rt.get('routine_id') and not rt.get('via'))) or ts is None or not dt.timedelta(0) <= now - ts < dt.timedelta(hours=OLD_H):
            continue
        try:
            f = parse(hub, rel)
        except (OSError, UnicodeDecodeError):
            continue
        w = wakes.get(rel) or {}
        if box == 'hq' and b_held(hub, now, rel, f):
            continue
        if f['_handled'] or w.get('n', 0) >= MAX_WAKE or claimed(hub, 'signal-' + os.path.basename(rel), now):
            continue
        if w.get('at') and now - dt.datetime.fromisoformat(w['at']) < dt.timedelta(minutes=AGAIN_MIN if w.get('n', 0) > 1 else late_min):
            continue
        urgent = f['_urgent'] and not ('회신' in f['_title'] and '선생님' not in f.get('급함', ''))
        if (now - ts >= dt.timedelta(minutes=late_min)) if urgent else box == 'hq' and missed_regular(ts, now):
            out.append(rel)
    return out


def batch_text(rels, why='서버 신호선'):
    return (f'[신호 편지] 묵은 편지 {len(rels)}장 — 받는 곳은 편지마다 폴더 이름(hq면 주문서 실행기 몫) · {why}이 다시 깨움\n'
            '아래 편지가 제때 처리되지 않았습니다. 위에서부터 한 장씩, 편지마다 선점(claim.py take signal-<편지 파일 이름>)을 먼저 걸고'
            '(1이면 건너뜀) 처리한 뒤 `처리:` 줄을 더해 done/으로 옮기세요. 결과만 알리는 편지는 읽고 닫기만 합니다.\n'
            + '\n'.join('- ' + r for r in rels) + '\n규칙: 허브 core/signal/README.md 3·6절.')[:60000]


def beat(text, phase):
    """작업실 화면 한 줄(공개 길 — 장 수만). 실패해도 그만."""
    try:
        body = json.dumps({'who': 'ca', 'phase': phase, 'project': '전략실 편지함', 'text': text}, ensure_ascii=False).encode()
        # 12/22: 기본 Python-urllib 머리는 Cloudflare가 403(error code: 1010)으로 막아 이 줄이 화면에 안 떴다
        urllib.request.urlopen(urllib.request.Request('https://seoks.app/api/workroom/beat', body, {
            'content-type': 'application/json', 'User-Agent': 'Mozilla/5.0 (seoks-signal-watch)'}), timeout=8).read()
    except Exception:
        pass


def wake_overdue(hub, state, seen, rows, apps, defaults, now, dry):
    """묵은 편지를 묶어 한 번 깨운다. 깨웠으면 True. 간격·하루 상한·발행 창은 보통 편지와 같이 지킨다."""
    op = os.path.join(state, 'signal_overdue.json')
    W = jload(op, {}) or {}
    wakes = dict(W.get('wakes', {}))
    for rel, v in seen.items():      # 보통 길로 이미 한 번 깨운 편지
        if v.get('status') == 'fired' and rel not in wakes:
            wakes[rel] = {'n': 1, 'at': v['at']}
    late = overdue(hub, now, wakes, apps=apps)
    if not late:
        if W.get('told') and not overdue(hub, now, {}, apps=apps):
            beat('묵은 편지 모두 처리됨', 'done')
            jdump(dict(W, told=None), op)
        return False
    rt = hq_route(hub, apps, now)
    rid, (tname, tval) = rt.get('routine_id'), token_val('hq', rt)
    mine = [r for r in rows if r.get('result') == 'fired' and r.get('routine') == rid]
    last = max((dt.datetime.fromisoformat(r['at']) for r in mine), default=None)
    today = sum(1 for r in mine if r['at'][:10] == now.date().isoformat())
    if hold_end(rt, defaults, now) or not rid or (last and now - last < dt.timedelta(minutes=int(defaults.get('receiver_gap_min', 3)))) \
            or today >= int(defaults.get('receiver_max_per_day', 20)):
        return False
    late = late[:BATCH]
    say(f'묵은 편지 {len(late)}장 — 묶어서 다시 깨움')
    if dry or not tval:
        say(f'  → {"--dry" if dry else "토큰 없음(" + tname + ")"}: 부르지 않음\n' + batch_text(late))
        return False
    txt = batch_text(late) + ('\n[A 한도 대행] 계정 B가 받음 — core/b/CHANNEL.md 「A 한도 중 hq 편지」 절대로.' if rt.get('a_limit') else '')
    code, d, _ = fire(rid, tval, txt)
    ok = code == 200
    for rel in late:
        wakes[rel] = {'n': (wakes.get(rel) or {}).get('n', 0) + (1 if ok else 0), 'at': now.isoformat(timespec='seconds')}
        if ok:
            seen[rel] = dict(seen.get(rel) or {'app': 'hq'}, status='fired', again=now.isoformat(timespec='seconds'), at=(seen.get(rel) or {}).get('at') or now.isoformat(timespec='seconds'))
    rec = {'at': now.isoformat(timespec='seconds'), 'app': 'hq', 'letter': f'묵은 편지 {len(late)}장', 'result': 'fired' if ok else 'failed', 'code': code,
           'routine': rid, 'session': (d or {}).get('claude_code_session_id')}
    append_fired(os.path.join(state, 'signal_fired.jsonl'), rec)
    rows.append(rec)
    jdump({'wakes': {k: v for k, v in wakes.items() if os.path.exists(os.path.join(hub, k))}, 'told': now.isoformat(timespec='seconds')}, op)
    beat(f'처리 안 된 편지 {len(late)}장이 묵어 수신기를 다시 깨움', 'wait')
    say(f'  → HTTP {code}')
    return ok


def fail_letter(hub, now, rel, f, why, tname=''):
    d = os.path.join(hub, 'core', 'signal', 'hq', 'inbox')
    os.makedirs(d, exist_ok=True)
    name = f'{now:%Y%m%d-%H%M}-신호실패-{f["_app"]}.md'
    p = os.path.join(d, name)
    n = 2
    while os.path.exists(p):
        p = os.path.join(d, name[:-3] + f'-{n}.md')
        n += 1
    with open(p, 'w', encoding='utf-8') as o:
        o.write(f'# 신호 깨우기 실패 — {f["_app"]}\n\n'
                f'- 보낸 곳: 서버 signal-watch\n- 받는 곳: hq\n- 급함: 다음 정기\n'
                f'- 할 일: {rel} 편지로 {f["_app"]} 예약을 깨우지 못함 — {why}. 예약·토큰({tname or "SIG_TOKEN_" + f["_app"].upper()})을 확인하고 필요하면 그 예약을 손으로 실행\n'
                f'- 읽을 파일: {rel}\n- 마감: 없음\n- 회신 받을 곳: core/orders/replies/\n')
    return os.path.relpath(p, hub)


def no_route_letter(hub, now, rel, app):
    """'즉시'인데 깨울 예약이 없는 편지 — 조용히 끝내지 않고 hq에 하루 한 장으로 모아 알린다(12/22)."""
    d = os.path.join(hub, 'core', 'signal', 'hq', 'inbox')
    old = sorted(glob.glob(os.path.join(d, f'{now:%Y%m%d}-*-받는길없음.md')))
    if old:
        with open(old[-1], 'a', encoding='utf-8') as o:
            o.write(f'- {app}: {rel}\n')
        return
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, f'{now:%Y%m%d-%H%M}-받는길없음.md'), 'w', encoding='utf-8') as o:
        o.write('# 즉시 편지인데 깨울 예약이 없음\n\n- 보낸 곳: 서버 signal-watch\n- 받는 곳: hq\n- 급함: 다음 정기\n'
                '- 할 일: 아래 편지는 그 앱의 다음 정기 실행까지 아무도 읽지 않는다. 급하면 직접 처리하거나 그 앱에 넘기고, 늘 있는 앱이면 routes.json에 예약 id를 넣는다\n- 마감: 없음\n\n'
                f'## 편지\n- {app}: {rel}\n')


# ───────── 실행 ─────────
def self_lock(state):
    """감시 하나만(O-hq-18). 못 잡으면 None — 다른 감시가 돌고 있으니 이번은 건너뜀."""
    os.makedirs(os.path.join(state, 'locks'), exist_ok=True)
    f = open(os.path.join(state, 'locks', 'signal-watch-self.lock'), 'w')
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return f
    except BlockingIOError:
        f.close()
        return None


def run(dry):
    hub, state = os.path.abspath(A.hub), os.path.abspath(A.state)
    lk = self_lock(state)
    if lk is None:
        say('신호줄: 다른 감시가 돌고 있음 — 이번은 건너뜀(겹침 막기)')
        return
    try:
        _run(dry, hub, state)
        try:  # A 한도 표시 중이면 A 몫을 B 일감으로 쓴다(12/14 수신기 판정 1, a_handoff.py) — _run 뒤라 커밋·푸시된 다음 회차가 B를 깨움
            import a_handoff
            a_handoff.run(hub, now_kst(), dry, say)
        except Exception as e:
            say('A한도 넘김 오류(신호줄은 계속):', e.__class__.__name__, str(e)[:160])
        if A.ledger:  # 지휘 우편함 b-duet 깨우기(12/12, command_watch.py) — 허브 편지 처리와 따로, 실패해도 신호줄은 그대로
            try:
                import command_watch
                command_watch.run(os.path.abspath(A.ledger), state, hub, now_kst(), fire, dry, say)
            except Exception as e:
                say('지휘 우편함 감시 오류(신호줄은 계속):', e.__class__.__name__, str(e)[:160])
    finally:
        lk.close()


def _run(dry, hub, state):
    sp, fp = paths(state)
    seen = jload(sp, None)
    first = seen is None
    seen = seen or {}
    R = routes(hub)
    apps, defaults = R.get('apps', {}), R.get('defaults', {})
    now = now_kst()
    tok = lambda app: bool(token_val(app, apps.get(app, {}))[1])
    rows = fired_rows(fp)
    changed = False
    found = 0
    for rel in letters(hub):
        if first and rel not in seen:
            t = stamp_of(rel)
            if t is None or now - t > dt.timedelta(hours=24):
                seen[rel] = {'status': 'old', 'at': now.isoformat(timespec='seconds')}
                changed = True
                continue
        if not todo(seen, rel, now, tok):
            continue
        found += 1
        try:
            f = parse(hub, rel)
        except Exception as e:
            seen[rel] = {'status': 'bad', 'at': now.isoformat(timespec='seconds'), 'note': e.__class__.__name__}
            changed = True
            continue
        app = f['_app']
        prev = seen.get(rel, {})
        rec = {'app': app, 'at': now.isoformat(timespec='seconds'), 'first_at': prev.get('first_at', now.isoformat(timespec='seconds'))}
        say(f'감시가 찾음: {rel} — 받는 곳 {app}, 급함 {f.get("급함", "-")}')
        if f.get('_handled'):
            rec['status'] = 'handled'
            say("  → '처리:' 줄이 있음 — 이미 처리된 편지라 부르지 않음")
        elif f.get('_fwd'):
            rec.update(status='next-regular', note='A 일감 — 「계정 A 업무 이어받기」로 넘김')
            say('  → 계정 A 일감 — a-takeover로 넘어감, B를 깨우지 않음')
        elif f.get('_api') and f.get('_down') == '집 PC':
            rec.update(status='next-regular', note='서버 키 막힘 — SEC·Finviz가 필요해 집 PC Remote Control 길(키 없음)')
            say('  → 서버 키 막힘·SEC·Finviz 필요 — 집 PC 길, B를 깨우지 않음')
        elif f.get('_api'):
            rec.update(status='next-regular', note="'실행: API' — 서버 API 실행기 몫")
            say("  → '실행: API' 일감 — B를 깨우지 않음")
        elif rel.replace(os.sep, '/') in backup_fired(hub):
            # 12/10 Actions 예비 신호선(core/signal/backup.py)이 서버 대신 이미 깨움 — 두 번 깨우지 않음
            rec['status'] = 'fired'
            rec['note'] = 'Actions 예비 신호선이 먼저 깨움'
            say('  → Actions 예비 신호선이 이미 깨운 편지 — 부르지 않음')
        elif (apps.get(app) or {}).get('via') == 'mailbox':
            # 서버 우편함 앱(O-hq-서버우편함 11/29): 계정 B 앱은 수신기가 손댈 수 없다 — mailbox-bridge가 out/<앱>/로 옮긴다
            rec['status'] = 'mailbox'
            say('  → 서버 우편함 앱(via: mailbox) — 부르지 않고 mailbox-bridge가 out/로 전달')
        elif (app == 'hq' and '-b-' in os.path.basename(rel) and (apps.get('hq') or {}).get('b_via') == 'api'
              and (stamp_of(rel) or now) + dt.timedelta(minutes=15) > now):
            # 12/9 19:09 석스님 "편지가 트리거 … 이때 api" — B 편지는 서버 hq-letter-api(Claude API)가 먼저 받는다. 15분 지나도 처리 줄이 없으면 수신기가 대신
            nb = (stamp_of(rel) or now) + dt.timedelta(minutes=15)
            rec.update(status='deferred', not_before=nb.isoformat(timespec='seconds'), note='API 먼저')
            say(f'  → 계정 B 편지 — API 처리기 먼저, {nb:%H:%M}까지 처리 줄 없으면 수신기')
        elif f['_urgent'] and '회신' in f['_title'] and '선생님' not in f.get('급함', ''):
            # 핑퐁 막기(O-hq-18 겹침 규칙 ③): 회신 편지는 '즉시'라 적혀 있어도 다음 정기로(선생님 결정이 든 회신은 급함 칸에 '즉시(선생님)'로)
            rec.update(status='next-regular', note='회신은 다음 정기')
            say("  → 회신 편지라 '다음 정기'로(핑퐁 막기) — 부르지 않음")
        elif app in ('hq', 'b') and (nb := b_held(hub, now, rel, f)):
            rec.update(status='deferred', not_before=nb.isoformat(timespec='seconds'), note='계정 B 쉼 창')
            say(f'  → 계정 B 쉼 창 — {nb:%m-%d %H:%M} 뒤로 미룸')
        elif not f['_urgent']:
            rec['status'] = 'next-regular'
            say('  → 즉시가 아님: 부르지 않고 그 앱 다음 정기 실행이 읽음')
        else:
            rt = hq_route(hub, apps, now, rel) if app == 'hq' else apps.get(app)
            rid = (rt or {}).get('routine_id')
            if not rid and app == 'b':
                # B 루틴은 석스님이 만들면 id가 채워진다 — 그 전 일감도 나중에 부를 수 있게 끝냄 처리하지 않고 미룸
                nb = now + dt.timedelta(minutes=30)
                rec.update(status='deferred', not_before=nb.isoformat(timespec='seconds'), note='B 루틴 id 대기')
                say('  → B 루틴 id가 아직 없음 — 30분 뒤 다시 봄(정기 B 실행기가 먼저 주울 수 있음)')
            elif not rid:
                rec['status'] = 'no-route'
                if app != 'a-takeover' and '공지' not in f['_title'] and '공지' not in os.path.basename(rel) and not dry:   # a-takeover는 a_forward.py net이 봄
                    no_route_letter(hub, now, rel, app)
                say('  → routes.json에 이 앱 예약 id가 없음(칸만) — 부르지 않음')
            else:
                he = hold_end(rt, defaults, now)
                gap = int(rt.get('gap_min', defaults.get('gap_min', 10)))
                cap = int(rt.get('max_per_day', defaults.get('max_per_day', 6)))
                mine = [r for r in rows if r.get('app') == app and r.get('result') == 'fired']
                last = max((dt.datetime.fromisoformat(r['at']) for r in mine), default=None)
                today = sum(1 for r in mine if r['at'][:10] == now.date().isoformat())
                # 받는 루틴 하나(신호 수신기)를 여러 앱이 함께 쓰므로 루틴 전체 하루 상한도 본다(O-hq-17)
                rcap = int(defaults.get('receiver_max_per_day', 20))
                rfired = [r for r in rows if r.get('result') == 'fired' and r.get('routine') == rid]
                rtoday = sum(1 for r in rfired if r['at'][:10] == now.date().isoformat())
                # 수신기 전체 간격(O-hq-18): 다른 앱 편지라도 수신기 세션 둘이 같은 때 허브를 고치지 않게
                rgap = int(defaults.get('receiver_gap_min', 3))
                rlast = max((dt.datetime.fromisoformat(r['at']) for r in rfired), default=None)
                url = API.format(rid=rid)
                text = fire_text(rel, f, rt)
                tname, tval = token_val(app, rt)
                nbx = f.get('_not_before')
                if nbx and now < nbx:
                    rec.update(status='deferred', not_before=nbx.isoformat(timespec='seconds'), note="일감 '할 때'")
                    say(f"  → 일감 '할 때' {nbx:%m-%d %H:%M} 뒤로 미룸")
                elif he:
                    rec.update(status='deferred', not_before=he.isoformat(timespec='seconds'), note='발행 창')
                    say(f'  → 발행 창(깨우지 않는 시간) — {he:%H:%M} 뒤로 미룸')
                elif last and now - last < dt.timedelta(minutes=gap):
                    nb = last + dt.timedelta(minutes=gap)
                    rec.update(status='deferred', not_before=nb.isoformat(timespec='seconds'), note=f'{gap}분 간격')
                    say(f'  → 같은 앱 {gap}분 간격 — {nb:%H:%M} 뒤로 미룸')
                elif rlast and now - rlast < dt.timedelta(minutes=rgap):
                    nb = rlast + dt.timedelta(minutes=rgap)
                    rec.update(status='deferred', not_before=nb.isoformat(timespec='seconds'), note=f'수신기 {rgap}분 간격')
                    say(f'  → 수신기 {rgap}분 간격(다른 앱 편지를 막 부름) — {nb:%H:%M} 뒤로 미룸')
                elif today >= cap or rtoday >= rcap:
                    cap = cap if today >= cap else rcap
                    nb = (now + dt.timedelta(days=1)).replace(hour=0, minute=5, second=0, microsecond=0)
                    rec.update(status='deferred', not_before=nb.isoformat(timespec='seconds'), note=f'하루 상한 {cap}')
                    say(f'  → 오늘 상한 {cap}번 다 씀 — 내일 00:05 뒤로 미룸')
                elif dry or not tval:
                    rec['status'] = 'dry' if dry else 'no-token'
                    say(f'  → {"--dry" if dry else "토큰 없음(" + tname + ")"}: 부르지 않음. 부를 주소·본문:')
                    say(f'     POST {url}')
                    say(f'     헤더: Authorization: Bearer <{tname}> · anthropic-version: {API_VERSION} · anthropic-beta: {BETA}')
                    say('     본문: ' + json.dumps({'text': text}, ensure_ascii=False))
                else:
                    token = tval
                    code, d, ra, tries = 0, {}, None, 0
                    for i in range(3):  # 처음 + 2번 더
                        tries += 1
                        code, d, ra = fire(rid, token, text)
                        if code == 200 or code in (400, 401, 403, 404):
                            break
                        if code == 429:
                            break
                        if i < 2:
                            time.sleep((5, 15)[i])  # 5초, 15초 뒤 다시
                    if code == 200:
                        rec.update(status='fired', session=d.get('claude_code_session_id'), url=d.get('claude_code_session_url'))
                        say(f'  → 깨움 성공({tries}번째): 세션 {d.get("claude_code_session_url")}')
                    elif code == 429:
                        sec = int(ra) if (ra or '').isdigit() else 600
                        nb = now + dt.timedelta(seconds=max(sec, 60))
                        rec.update(status='deferred', not_before=nb.isoformat(timespec='seconds'), note='429 한도')
                        say(f'  → 한도(429) — {nb:%H:%M} 뒤로 미룸')
                    else:
                        et = (d.get('error') or {}).get('type', '')
                        why = f'HTTP {code} {et}'.strip()
                        rec.update(status='failed', note=why)
                        if app != 'hq' or f.get('보낸 곳', '') != '서버 signal-watch':
                            lp = fail_letter(hub, now, rel, f, why, tname)
                            rec['fail_letter'] = lp
                            say(f'  → 실패({why}, {tries}번 시도) — 실패 편지 {lp}')
                    append_fired(fp, {'at': now.isoformat(timespec='seconds'), 'app': app, 'letter': rel,
                                      'result': rec['status'], 'code': code, 'tries': tries, 'routine': rid,
                                      'session': rec.get('session')})
                    rows.append({'at': now.isoformat(timespec='seconds'), 'app': app, 'result': rec['status'], 'routine': rid})
                    seen[rel] = rec
                    jdump(seen, sp)  # 부른 즉시 장부에(O-hq-18 — 도중에 죽어도 두 번 부르지 않음)
        seen[rel] = rec
        changed = True
    if not first and wake_overdue(hub, state, seen, rows, apps, defaults, now, dry):
        changed = True
    if (changed or first) and not dry:   # --dry는 장부·공개 상태를 건드리지 않는다(예비 신호선이 '서버가 이미 본 편지'로 읽음)
        jdump(seen, sp)
        write_status(hub, seen, now)
    say(f'신호줄: 다룬 편지 {found}장 · 장부 {len(seen)}장{" · --dry" if dry else ""}')


def write_status(hub, seen, now):
    """공개 요약(토큰·본문 없음). 상태가 그대로면 파일을 다시 쓰지 않아 커밋이 생기지 않는다."""
    p = os.path.join(hub, 'core', 'signal', 'status.json')
    recent = {k: {x: v.get(x) for x in ('app', 'status', 'at', 'again', 'not_before', 'note', 'url') if v.get(x)}
              for k, v in sorted(seen.items(), key=lambda x: x[1].get('at', '')) if v.get('status') not in ('old', 'next-regular', 'handled', 'mailbox')}   # 깨움과 상관있는 것만 — 공지 80장이 깨운 기록을 밀어내고 편지마다 커밋이 생기던 것(12/22) · 최근 것부터 자르게 시각순(이름순이면 hq 편지가 늘 잘려 나갔음, 12/19)
    recent = dict(list(recent.items())[-80:])
    old = jload(p, {})
    if old.get('letters') == recent:
        return
    jdump({'about': '신호줄 감시(서버 signal-watch) 편지 상태 — core/signal/README.md', 'updated': now.isoformat(timespec='seconds'),
           'letters': recent}, p)


def idle():
    """skip_if용: 할 일이 없으면 0(건너뜀), 있으면 1."""
    hub, state = os.path.abspath(A.hub), os.path.abspath(A.state)
    sp, _ = paths(state)
    seen = jload(sp, None)
    if seen is None:
        sys.exit(1)
    R = routes(hub)
    apps = R.get('apps', {})
    now = now_kst()
    tok = lambda app: bool(token_val(app, apps.get(app, {}))[1])
    if any(todo(seen, rel, now, tok) for rel in letters(hub)):
        sys.exit(1)
    W = dict((jload(os.path.join(state, 'signal_overdue.json'), {}) or {}).get('wakes', {}))
    for rel, v in seen.items():
        if v.get('status') == 'fired' and rel not in W:
            W[rel] = {'n': 1, 'at': v['at']}
    if overdue(hub, now, W, apps=apps) and not hold_end(apps.get('hq') or {}, R.get('defaults', {}), now):
        sys.exit(1)
    try:
        import a_handoff
        if a_handoff.plan(hub, now) or a_handoff.auto_check(hub, now) or a_handoff.close_due(hub, now) or a_handoff.unfinished(hub, now):  # 12/24 창 끝 마무리도 깨움  # 12/20 자동 표시(A 맥박 끊김·다시 옴)도 깨움
            sys.exit(1)
    except SystemExit:
        raise
    except Exception:
        pass
    if A.ledger:
        try:
            import command_watch
            if command_watch.todo(os.path.abspath(A.ledger), state):
                sys.exit(1)
        except Exception:
            pass
    sys.exit(0)


def show():
    sp, fp = paths(os.path.abspath(A.state))
    for k, v in (jload(sp, {}) or {}).items():
        print(f'{v.get("status", "?"):13s} {v.get("app", ""):8s} {k} {v.get("not_before", "")}')
    print(f'부른 기록 {len(fired_rows(fp))}줄')


def main():
    global A
    ap = argparse.ArgumentParser(description='신호줄 감시(O-hq-16)')
    ap.add_argument('what', nargs='?', default='run', choices=['run', 'idle', 'show'])
    ap.add_argument('--dry', action='store_true', help='부르지 않고 주소·본문만 출력')
    ap.add_argument('--hub', default='.')
    ap.add_argument('--state', default=os.path.join(os.environ.get('RUNNER_ROOT', '/srv/seoks'), 'state'))
    ap.add_argument('--now', help='시험용 지금 시각(ISO)')
    ap.add_argument('--ledger', help='seoks-ledger 체크아웃 — 있으면 지휘 우편함 command/b-duet/inbox 도 본다(command_watch.py)')
    A = ap.parse_args()
    if A.what == 'idle':
        return idle()
    if A.what == 'show':
        return show()
    run(A.dry or os.environ.get('SIGNAL_DRY') == '1')


if __name__ == '__main__':
    main()
