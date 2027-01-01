#!/usr/bin/env python3
"""작업실 멈춤 스스로 풀기(서버 workroom-stall, 10분마다, 모델 0) — 석스님 12/20 06:57 "이런일 생기지 않게".

  python3 core/workroom/stall.py idle --data <자료 폴더> --state <state>           할 일 없으면 0(실행기 skip_if)
  python3 core/workroom/stall.py run  --data <자료 폴더> --state <state> --hub . [--dry]
  python3 core/workroom/stall.py selftest

① 일감 통로 멈춤(build_state의 pipe.down — 마지막 결과 뒤 60분 넘게 하나도 안 나옴)
   · 바로: 깨우기 파일 core/runner/kick/agent-tasks.txt를 새로 씀(60분에 한 번).
   · 깨운 지 30분이 지나도 그대로: 기다리는 일감을 API 실행기에 넘김 — core/b/inbox/<시각>-통로대신-N건.md(실행: API) 한 장에 셋까지,
     일감에는 "sub":{by,at,until}을 적어 run.py(서버·집 PC 공통 todo)가 3시간 동안 건너뛰게(겹침 막기). 3시간에 한 번.
   · 넘기지 않는 것: 다른 회사 눈이 목적인 일감(협의체 자리·코드 검토·교차 — 클로드가 대신하면 뜻이 없음), 아침 발행용, not_before 전, 집 PC가 잡은 것.
② '결과를 못 올림'으로 막힌 줄(wait + 푸시·권한·add_repo): 그 뒤 드라이브 지시함에 들어온 [보고] 문서 이름에 **그 세션 번호나 지시 번호가 있을 때만**
   '끝 — 드라이브 지시함으로 받음' 줄을 더해 닫는다(원래 줄은 안 고침). 없으면 전략실 편지 한 장(그 회차 것을 모아, 같은 줄은 한 번만) — 12시간 동안 문서는 계속 본다.
   편지는 공개 허브라 동료 이름·세션 번호만 쓰고 프로젝트·할 일 글은 쓰지 않는다.
③ '하는 중'으로 남은 줄 스스로 닫기(12/21 석스님 — 작업실 점검 빈 곳 8개 중 6개가 결과는 왔는데 끝 줄만 없던 것):
   · 결과가 왔으면 '끝': 비공개 장부 board.json 지휘 편지(to = 그 동료, 끝남·막힘·실패, 편지 id가 할 일 글에 있거나 세션 번호 앞 4자리 = 편지 시각),
     허브 core/b/results/<그날·다음날>/ 결과 파일에 세션 번호(6자↑)·지시 번호가 든 것, 같은 동료·프로젝트가 하루 안에 같은 일(할 일 앞 8자)을 '끝냄'으로 남긴 줄,
     드라이브 지시함 [보고](②와 같은 판정) 가운데 하나.
   · 하루(STALE_H) 넘게 결과도 끝 줄도 없으면 '오류로 닫음'.
   · 서버 beat 줄은 원래 줄을 두고 더 새 끝 줄(beat-<id>-stall<sid>.json)을 얹고, 허브 live/ 줄은 읽은 그대로일 때만 그 자리에서 끝으로 바꾼다.
장부: <state>/workroom_stall.json
"""
import argparse
import datetime as dt
import glob
import json
import os
import re
import sys

KST = dt.timezone(dt.timedelta(hours=9))
KICK_GAP, HAND_AFTER, HAND_GAP, SUB_H, MAX_HAND = 60, 30, 180, 3, 3
LETTERS_DAY, LETTER_ROWS = 3, 10   # 보고는 잠금 없이 받으므로, 거짓 줄이 몰려도 편지는 하루 세 장, 한 장에 열 줄까지
STALE_H = 24   # ③ 결과 없이 '하는 중'으로 이만큼 지나면 오류로 닫음
LEDGER = os.environ.get('SEOKS_LEDGER_DIR', '/srv/seoks/repos/all/seoks-ledger@main')
PUSH_PAT = re.compile(r'푸시|push|add_repo|저장소.{0,12}(권한|못|안)|권한.{0,12}(없|막|거부)|못 ?올', re.I)
PEER = re.compile(r'협의체|교차|비교|두 번째 시각|반론|검토|review|council', re.I)
MORNING = re.compile(r'polish|brief|front|judge|seokonomy|wind|fresh', re.I)
PRIV = re.compile(r'보유|비중|계좌|잔고|평단|손익|가족|아이|wealth', re.I)


def now():
    return dt.datetime.now(KST)


def ts(x):
    try:
        t = dt.datetime.fromisoformat(str(x).replace('Z', '+00:00'))
        return (t if t.tzinfo else t.replace(tzinfo=KST)).astimezone(KST)
    except Exception:  # noqa: BLE001
        return None


def load(p, d=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except Exception:  # noqa: BLE001
        return d


def save(p, o):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(o, f, ensure_ascii=False, indent=1)
    os.replace(p + '.tmp', p)


def mins(t):
    t = ts(t)
    return (now() - t).total_seconds() / 60 if t else 1e9


def pipe(data):
    """작업실 상태의 통로 칸 — 상태 파일이 15분 넘게 묵었으면 믿지 않음."""
    p = os.path.join(data, 'workroom', 'state.json')
    s = load(p, {}) or {}
    if not s or dt.datetime.now().timestamp() - os.path.getmtime(p) > 900:
        return {}
    return s.get('pipe') or {}


def closed(data):
    return {os.path.basename(p): str((load(p, {}) or {}).get('at') or '') for p in glob.glob(os.path.join(data, 'workroom-beats', 'beat-*-stall*.json'))}


def close_name(b):
    return f"beat-{b['who']}-stall{re.sub(r'[^0-9A-Za-z]', '', str(b.get('sid') or ''))[-8:]}.json"


def stuck_beats(data, hub):
    out, done = [], closed(data)
    for p in glob.glob(os.path.join(data, 'workroom-beats', 'beat-*.json')) + glob.glob(os.path.join(hub, 'core', 'workroom', 'live', '*.json')):
        b = load(p, {}) or {}
        txt = ' '.join(str(b.get(k) or '') for k in ('task', 'why', 'result', 'doing'))
        if b.get('state') == 'wait' and 10 < mins(b.get('at')) < 12 * 60 and PUSH_PAT.search(txt) and '석스님' not in txt:
            b.setdefault('who', os.path.basename(p).split('.')[0].split('-')[0])
            if not (b.get('sid') and done.get(close_name(b), '') >= str(b.get('at'))):   # 닫은 뒤 다시 막힌 줄은 새로 봄
                out.append((p, b))
    return out


def key_of(b):
    return '|'.join(str(b.get(k) or '') for k in ('who', 'project', 'sid', 'at'))


def waiting(hub):
    """통로에서 기다리는 일감 중 클로드가 대신해도 되는 것 — 오래된 것부터."""
    T, out = os.path.join(hub, 'core', 'agents', 'tasks'), []
    for p in sorted(glob.glob(os.path.join(T, 'req', '*.json'))):
        r = load(p, {}) or {}
        rid, m = r.get('id') or os.path.basename(p)[:-5], re.match(r'20\d{6}', os.path.basename(p))
        to = r.get('to')
        try:
            old = not m or (now().date() - dt.datetime.strptime(m.group(), '%Y%m%d').date()).days > 1
        except ValueError:
            continue
        if old or r.get('want', 'json') != 'md' or re.search(r'협의체|교차 ?(확인|점검|검토)|서로 안 보|독립(으로| )', str(r.get('prompt') or '')) or to not in ('gpt', 'gemini') or not r.get('prompt') or r.get('sub'):
            continue
        txt = ' '.join(str(r.get(k) or '') for k in ('id', 'title', 'kind', 'job', 'rules'))
        if PEER.search(txt) or MORNING.search(txt) or r.get('morning') or PRIV.search(txt) or (r.get('not_before') and (ts(r['not_before']) or now()) > now()):
            continue
        if glob.glob(os.path.join(glob.escape(os.path.join(T, 'out', rid)) + '.*')):
            continue
        cp = os.path.join(hub, 'core', 'claims', f'agent-task-run-{rid}-{to}.json')
        c = load(cp)
        if c is None and os.path.exists(cp):   # 선점 장부가 깨졌으면 넘기지 않음
            continue
        if c and (ts(c.get('until')) or now()) > now():
            continue
        out.append((p, r, rid, to))
    return out


def open_work(data, hub):
    """③ '하는 중' 줄 — 서버 beat와 허브 live/. 이미 스스로 닫은 줄(같은 세션 번호로 더 새 끝 줄)은 뺀다. (경로, 줄, 읽은 원본)"""
    out, done = [], closed(data)
    for p in glob.glob(os.path.join(data, 'workroom-beats', 'beat-*.json')) + glob.glob(os.path.join(hub, 'core', 'workroom', 'live', '*.json')):
        n = os.path.basename(p)[:-5]
        if '-stall' in n:
            continue
        raw = load(p, {}) or {}
        if raw.get('state') != 'work' or mins(raw.get('at')) < 30:
            continue
        b = dict(raw)
        b['who'] = b.get('who') or (n.split('-')[1] if n.startswith('beat-') else n.split('-')[0])
        if n.startswith('beat-') and done.get(close_name(b), '') >= str(b.get('at')):
            continue
        out.append((p, b, raw))
    return out


def letter_done(ledger, b):
    """비공개 장부 지휘 편지 가운데 이 줄의 결과(끝남·막힘·실패) — 편지 id."""
    L = (load(os.path.join(ledger, 'command', 'board.json'), {}) or {}).get('letters') or []
    who, txt, sid, t0 = str(b.get('who')), ' '.join(str(b.get(k) or '') for k in ('task', 'doing', 'oid')), str(b.get('sid') or ''), ts(b.get('at'))
    hm = sid[:4] if re.fullmatch(r'\d{4}', sid[:4]) else ''
    for x in L:
        i = str(x.get('id') or '')
        if x.get('to') != who or x.get('status') not in ('끝남', '막힘', '실패') or not i:
            continue
        m = re.match(r'(\d{8})-(\d{4})-', i)
        same_day = bool(m and t0 and abs((dt.datetime.strptime(m.group(1), '%Y%m%d').date() - t0.date()).days) <= 1)
        if i in txt or (hm and m and m.group(2) == hm and same_day):
            return f"지휘 편지 {i} {x['status']}"
    return ''


def result_file(hub, b):
    """허브 B 결과 폴더(그날·다음날)에서 세션 번호·지시 번호가 든 파일."""
    t0 = ts(b.get('at'))
    ids = [x for x in (str(b.get('sid') or ''), str(b.get('oid') or '')) if len(x) >= 6]
    if not t0 or not ids:
        return ''
    for d in (t0, t0 + dt.timedelta(days=1)):
        for p in sorted(glob.glob(os.path.join(hub, 'core', 'b', 'results', f'{d:%Y%m%d}', '*.md'))):
            try:
                body = open(p, encoding='utf-8', errors='ignore').read(200000)
            except OSError:
                continue
            if any(x in body or x in os.path.basename(p) for x in ids):
                return 'B 결과 ' + os.path.relpath(p, hub)
    return ''


def inbox_done(hub, b):
    """B 일감함 done(core/b/inbox/done)에 '처리:' 줄이 든, 같은 일 이름(띄어쓰기·줄표 빼고)의 일감 — 하루 앞뒤(12/25 점검: 「디자인 연구 마지막 정리」가 done에 있는데 '오류로 닫음')."""
    t0 = ts(b.get('at'))
    name = re.sub(r'[\s\-—·_]+', '', re.sub(r'^(끝냄|끝남|끝|오류로 닫음)\s*[—-]\s*', '', str(b.get('task') or '')))
    ids = [x for x in (str(b.get('sid') or ''), str(b.get('oid') or '')) if len(x) >= 6]
    if not t0 or (len(name) < 6 and not ids):
        return ''
    for p in sorted(glob.glob(os.path.join(hub, 'core', 'b', 'inbox', 'done', '*.md'))):
        n = os.path.basename(p)[:-3]
        m = re.match(r'(\d{8})-\d{4}-(?:b-)?(.+)$', n)
        if not m:
            continue
        try:
            if abs((dt.datetime.strptime(m.group(1), '%Y%m%d').date() - t0.date()).days) > 1:
                continue
            head_txt = open(p, encoding='utf-8', errors='ignore').read(4000)
        except (OSError, ValueError):
            continue
        if not re.search(r'^-?\s*처리:', head_txt, re.M):
            continue
        stem = re.sub(r'[\s\-—·_]+', '', m.group(2))
        if (len(name) >= 6 and (name in stem or stem in name)) or any(x in n or x in head_txt for x in ids):
            return 'B 일감 끝 ' + n
    return ''


def head(t):
    return re.sub(r'^(끝냄|끝남|끝)\s*[—-]\s*', '', str(t or '')).strip()[:8]


def later_done(data, hub, b):
    """같은 동료·같은 프로젝트가 그 뒤 하루 안에 같은 일(할 일 글 앞 8자)을 '끝냄'으로 남긴 줄."""
    t0, h = ts(b.get('at')), head(b.get('task'))
    if not t0 or len(h) < 6:
        return ''
    for p in glob.glob(os.path.join(data, 'workroom-beats', 'beat-*.json')) + glob.glob(os.path.join(hub, 'core', 'workroom', 'live', '*.json')):
        x = load(p, {}) or {}
        t = ts(x.get('at'))
        n = os.path.basename(p)[:-5]
        who = x.get('who') or (n.split('-')[1] if n.startswith('beat-') else n.split('-')[0])
        if x.get('state') == 'rest' and who == b.get('who') and x.get('project') == b.get('project') and t and t0 < t < t0 + dt.timedelta(hours=24) and head(x.get('task')) == h:
            return '같은 일 끝 줄 ' + os.path.basename(p)
    return ''


def finish_rows(a):
    """③ 닫을 줄 — (경로, 줄, 근거, 오류?)."""
    rows = []
    for p, b, raw in open_work(a.data, a.hub):
        why = letter_done(a.ledger, b) or result_file(a.hub, b) or inbox_done(a.hub, b) or later_done(a.data, a.hub, b) or (('드라이브 ' + got_by_drive(a, b)) if got_by_drive(a, b) else '')
        if why:
            rows.append((p, b, raw, why, False))
        elif mins(b.get('at')) >= STALE_H * 60:
            rows.append((p, b, raw, f'{STALE_H}시간 넘게 결과·끝 줄 없음', True))
    return rows


def letter(hub, name, title, body):
    p = os.path.join(hub, 'core', 'signal', 'hq', 'inbox', f'{now():%Y%m%d-%H%M}-workroom-{name}.md')
    with open(p, 'w', encoding='utf-8') as f:
        f.write(f'# {title}\n- 보낸 곳: workroom(서버 workroom-stall)\n- 받는 곳: hq\n- 급함: 다음 정기\n- 종류: 알림\n\n{body}\n')
    return os.path.relpath(p, hub)


def plan(a, st):
    """지금 할 일 — idle과 run이 같은 판정을 쓴다."""
    P, do = pipe(a.data), []
    if P.get('down') and mins(P.get('last_out')) >= 60:
        if mins(st.get('kick')) >= KICK_GAP:
            do.append('kick')
        if st.get('kick0') and st.get('kick_for') == P.get('last_out') and mins(st.get('kick0')) >= HAND_AFTER and mins(st.get('hand')) >= HAND_GAP and waiting(a.hub):
            do.append('hand')
    seen = st.get('push') or {}
    rows = [(p, b, got_by_drive(a, b)) for p, b in stuck_beats(a.data, a.hub)]
    rows = [x for x in rows if x[2] or key_of(x[1]) not in seen]   # 편지를 보낸 줄도 문서는 계속 봄
    if rows:
        do.append('push')
    if finish_rows(a):
        do.append('finish')
    return P, do, rows


def got_by_drive(a, b):
    """그 줄 뒤에 드라이브 지시함에서 들어온 [보고] 문서 가운데 이름에 세션 번호·지시 번호가 든 것(drive-inbox 장부 seen{id: dispatch/…/<시각>-…보고….md})."""
    s, t0 = load(os.path.join(a.state, 'drive_inbox.json'), {}) or {}, ts(b.get('at'))
    ids = [x for x in (str(b.get('sid') or '')[-8:], str(b.get('oid') or '')) if len(x) >= 6]
    for rel in (s.get('seen') or {}).values():
        n = os.path.basename(str(rel))
        try:
            t = dt.datetime.strptime(n[:13], '%Y%m%d-%H%M').replace(tzinfo=KST)
        except ValueError:
            continue
        if '보고' in n and t0 and t >= t0 - dt.timedelta(minutes=1) and any(x in n for x in ids):
            return n
    return ''


def run(a):
    sp = os.path.join(a.state, 'workroom_stall.json')
    st = load(sp, {}) or {}
    P, do, rows = plan(a, st)
    t, log = now(), []
    iso = t.isoformat(timespec='seconds')
    if 'kick' in do:
        log.append('통로 깨움')
        if st.get('kick_for') != P.get('last_out'):
            st.update(kick_for=P.get('last_out'), kick0=iso)
        st['kick'] = iso
        if not a.dry:
            with open(os.path.join(a.hub, 'core', 'runner', 'kick', 'agent-tasks.txt'), 'a', encoding='utf-8') as f:
                f.write(f'{iso} 일감 통로 {int(mins(P.get("last_out")))}분째 결과 없음 — 서버 workroom-stall이 깨움\n')
    if 'hand' in do:
        W = waiting(a.hub)[:MAX_HAND]
        if W:
            st['hand'] = iso
            stem = f'{t:%Y%m%d-%H%M}-통로대신-{len(W)}건'
            log.append(f'API 실행기로 {len(W)}건')
            if not a.dry:
                for p, r, rid, to in W:
                    r['sub'] = {'by': 'api', 'at': iso, 'until': (t + dt.timedelta(hours=SUB_H)).isoformat(timespec='seconds'), 'task': stem}
                    save(p, r)
                with open(os.path.join(a.hub, 'core', 'b', 'inbox', stem + '.md'), 'w', encoding='utf-8') as f:
                    f.write(f'# 일감 통로가 멈춰 클로드가 대신 — {len(W)}건\n- 보낸 곳: 서버 workroom-stall\n- 할 때: 바로\n- 급함: 즉시\n- 실행: API\n- 모델: work\n- 상한: 웹 검색 0 · API 2달러 안\n'
                            '- 결과 둘 곳: core/agents/tasks/out/<id>.claude.md\n'
                            '- 할 일: 아래 일감마다 `core/agents/tasks/req/<id>.json`의 prompt(와 files)대로 답을 만들어 `core/agents/tasks/out/<id>.claude.md`에 쓴다. 첫 줄은 `<!-- 클로드가 대신 함: 통로 멈춤, finished: <시각> -->`. '
                            '이미 `out/<id>.*`가 있으면 건너뛴다(통로가 살아난 것). GPT·제미나이 이름으로 쓰지 않는다.\n' + ''.join(f'  - {rid} ({to}) {r.get("title", "")}\n' for _, r, rid, to in W)
                            + '- 지킬 것: 보유 종목·계좌·가족·키 0.\n')
    miss = []
    for _, b, n in rows if 'push' in do else []:
        log.append('드라이브로 받음' if n else '못 올림 편지')
        if not n:
            miss.append(b)
        elif not a.dry:   # 원래 줄은 그대로 두고 더 새 '끝' 줄을 얹음 — 그사이 세션이 새로 쓴 줄을 덮지 않게
            save(os.path.join(a.data, 'workroom-beats', close_name(b)), {'phase': 'beat', 'who': b['who'], 'step': 'done', 'state': 'rest', 'kind': 'rest', 'task': str(b.get('task') or '')[:140],
                 'project': b.get('project') or '', 'result': '드라이브 지시함으로 받음', 'at': iso, 'ttl_h': 0.5, 'auto': False, 'sid': b.get('sid') or '', **({'oid': b['oid']} if b.get('oid') else {})})
    for p, b, raw, why, bad in finish_rows(a) if 'finish' in do else []:
        log.append(('오류로 닫음 ' if bad else '끝 줄 ') + f"{b['who']}-{str(b.get('sid') or '')[-8:]}")
        if a.dry:
            continue
        task = str(b.get('task') or b.get('doing') or '')[:120]
        end = {'state': 'rest', 'step': 'done', 'kind': 'rest', 'ttl_h': 0.5, 'at': iso, 'auto': True,
               'task': ('오류로 닫음 — ' if bad else '끝냄 — ') + task, 'result': ('오류 — ' if bad else '') + why + ' (서버 workroom-stall이 닫음)',
               **({'error': True} if bad else {})}
        if os.path.basename(p).startswith('beat-'):   # 서버 줄은 그대로 두고 더 새 끝 줄을 얹음
            save(os.path.join(a.data, 'workroom-beats', close_name(b)), {'phase': 'beat', 'who': b['who'], 'project': b.get('project') or '', 'sid': b.get('sid') or '',
                 **({'oid': b['oid']} if b.get('oid') else {}), **end})
        elif load(p, {}) == raw:   # 허브 live/ — 읽은 그대로일 때만(그사이 세션이 새로 쓴 줄은 덮지 않음)
            save(p, {**{k: v for k, v in raw.items() if k not in ('doing', 'step')}, **end})
    sent = [x for x in st.get('letters') or [] if mins(x) < 24 * 60]
    miss = miss[:LETTER_ROWS] if len(sent) < LETTERS_DAY else []   # 못 적은 줄은 기록하지 않아 다음에 다시 봄
    if miss and not a.dry:
        st['letters'] = sent + [iso]
        letter(a.hub, '결과-못올림', f'작업실 — 결과를 못 올리고 멈춘 세션 {len(miss)}개',
               ''.join(f"- {b['who']} · 세션 {str(b.get('sid') or '번호 없음')[-8:]} · {str(b.get('at'))[:16]}부터\n" for b in miss)
               + '- 드라이브 지시함에 그 세션 번호가 든 [보고] 문서가 아직 없음. 무슨 일인지는 작업실 화면(잠금 뒤)에 있음\n- 대안: 그 세션이 같은 내용을 드라이브 지시함에 `[보고] <일 이름> <날짜> <세션 8자>`로 남기고 done(스킬 seoks-workroom-beat). 세션이 이미 끝났으면 다음 회차 지시문에 그 줄을 넣는다.')
    for b in miss:
        st.setdefault('push', {})[key_of(b)] = iso
    st['push'] = dict(sorted((st.get('push') or {}).items(), key=lambda x: x[1])[-60:])
    if not a.dry:
        save(sp, st)
    print(' · '.join(log) or '할 일 없음')
    return 0


def selftest():
    import tempfile
    global now
    D, H, S = (tempfile.mkdtemp() for _ in range(3))
    real, box = now, {'t': now()}
    now = lambda: box['t']   # noqa: E731
    w = lambda p, o: (os.makedirs(os.path.dirname(p), exist_ok=True), save(p, o))   # noqa: E731
    for d in ('core/runner/kick', 'core/b/inbox', 'core/signal/hq/inbox', 'core/agents/tasks/out', 'core/claims'):
        os.makedirs(os.path.join(H, d))
    at = lambda m: (box['t'] - dt.timedelta(minutes=m)).isoformat(timespec='seconds')   # noqa: E731
    day = f"{box['t']:%Y%m%d}"
    sp = os.path.join(D, 'workroom', 'state.json')
    w(sp, {'pipe': {'down': True, 'last_out': at(70)}})
    for n, x in (('a', {'title': '자료 정리'}), ('b', {'title': '협의체 자리'}), ('c', {'title': '자료 둘'}), ('d', {'title': '자료 셋'})):
        w(os.path.join(H, f'core/agents/tasks/req/{day}-{n}.json'), {'id': f'{day}-{n}', 'to': 'gpt', 'want': 'md', 'prompt': 'p', **x})
    save(os.path.join(H, f'core/claims/agent-task-run-{day}-d-gpt.json'), {'by': 'home-x', 'until': at(-120)})
    a = argparse.Namespace(data=D, state=S, hub=H, dry=False, ledger=os.path.join(S, 'no-ledger'))
    ok = []
    ok.append(plan(a, {})[1] == ['kick'])
    run(a)
    ok.append(plan(a, load(S + '/workroom_stall.json'))[1] == [])
    box['t'] += dt.timedelta(minutes=35)
    ok.append(plan(a, load(S + '/workroom_stall.json'))[1] == ['hand'])
    run(a)
    L = glob.glob(H + '/core/b/inbox/*.md')
    ok.append(len(L) == 1 and f'{day}-a' in open(L[0]).read() and f'{day}-b' not in open(L[0]).read() and f'{day}-d' not in open(L[0]).read())
    ok.append(bool(load(H + f'/core/agents/tasks/req/{day}-a.json').get('sub')) and plan(a, load(S + '/workroom_stall.json'))[1] == [])
    w(sp, {'pipe': {'down': False}})
    W = lambda n, who, sid, pj: w(D + f'/workroom-beats/beat-{n}.json', {'who': who, 'state': 'wait', 'task': pj + ' — 허브 푸시 권한 없음', 'project': pj, 'sid': sid, 'at': at(20)})   # noqa: E731
    W('ca-x', 'ca', 'aaaa1111', '비밀 조사')
    W('cb-y', 'cb', 'bbbb2222', '비밀 조사')
    W('cb-z', 'cb', 'cccc3333', '앨범')
    di = lambda *n: save(S + '/drive_inbox.json', {'seen': {str(i): f"dispatch/hq/{box['t']:%Y%m%d-%H%M}-{x}.md" for i, x in enumerate(n)} | {'bad': 'dispatch/hq/20260230-9999-보고-aaaa1111.md'}})   # noqa: E731
    di('ca-보고-비밀-조사-aaaa1111', 'ca-보고-앨범-비밀-조사')
    run(a)
    L = glob.glob(H + '/core/signal/hq/inbox/*.md')
    ok += [os.path.exists(D + '/workroom-beats/beat-ca-stallaaaa1111.json'), load(D + '/workroom-beats/beat-ca-x.json')['state'] == 'wait', len(L) == 1,
           'bbbb2222' in open(L[0]).read() and 'cccc3333' in open(L[0]).read() and '비밀' not in open(L[0]).read(), plan(a, load(S + '/workroom_stall.json'))[1] == []]
    box['t'] += dt.timedelta(minutes=10)
    di('cb-보고-비밀-조사-bbbb2222')
    run(a)
    ok += [os.path.exists(D + '/workroom-beats/beat-cb-stallbbbb2222.json'), len(glob.glob(H + '/core/signal/hq/inbox/*.md')) == 1]
    w(sp, {'pipe': {'down': True, 'last_out': None}})
    ok.append(plan(a, {'push': load(S + '/workroom_stall.json')['push']})[1] == ['kick'])
    # ③ '하는 중' 줄 스스로 닫기
    w(sp, {'pipe': {'down': False}})
    LV = H + '/core/workroom/live/'
    t26 = box['t'] - dt.timedelta(hours=26)
    w(LV + 'dot-0545dotf.json', {'state': 'work', 'who': 'dot', 'sid': '0545dotf', 'task': '금융 점검', 'at': t26.isoformat(timespec='seconds'), 'ttl_h': 2})
    w(a.ledger + '/command/board.json', {'letters': [{'id': f'{t26:%Y%m%d}-0545-dot-점검', 'to': 'dot', 'status': '끝남'}, {'id': f'{t26:%Y%m%d}-0545-muse-점검', 'to': 'muse', 'status': '보류'}]})
    w(LV + 'muse-0545musf.json', {'state': 'work', 'who': 'muse', 'sid': '0545musf', 'task': '금융 점검', 'at': at(60), 'ttl_h': 2})
    w(LV + 'cb-8z9hk2.json', {'state': 'work', 'who': 'cb', 'sid': '8z9hk2', 'task': '새 모델 점검', 'at': at(120), 'ttl_h': 2, 'step': 'start'})
    os.makedirs(H + f"/core/b/results/{box['t']:%Y%m%d}", exist_ok=True)
    open(H + f"/core/b/results/{box['t']:%Y%m%d}/newmodel.md", 'w').write('세션 8z9hk2 결과')
    w(LV + 'pickle-ckle.json', {'state': 'work', 'who': 'pickle', 'sid': 'ckle', 'task': '지휘큐', 'at': at(25 * 60), 'ttl_h': 2})
    w(LV + 'ca.json', {'state': 'work', 'task': '작업실 전체 점검 — 총동원', 'project': 'Claude', 'at': at(30 * 60)})
    w(LV + 'ca-x9.json', {'state': 'rest', 'task': '끝냄 — 작업실 전체 점검 — 1차 끝', 'project': 'Claude', 'at': at(29 * 60)})
    w(D + '/workroom-beats/beat-cb-q.json', {'state': 'work', 'who': 'cb', 'sid': 'qqqq9999', 'task': '옛 일', 'at': at(30 * 60)})
    w(LV + 'cb-5wFwCy00.json', {'state': 'work', 'who': 'cb', 'sid': '5wFwCy00', 'task': '디자인 연구 마지막 정리', 'project': 'B 실행기', 'at': at(26 * 60)})
    os.makedirs(H + '/core/b/inbox/done', exist_ok=True)
    open(H + f"/core/b/inbox/done/{box['t'] - dt.timedelta(hours=27):%Y%m%d}-1755-b-디자인연구-마지막정리.md", 'w').write('처리: 끝냄\n# 디자인 연구 마지막 정리\n')
    ok.append('finish' in plan(a, load(S + '/workroom_stall.json'))[1])
    run(a)
    L = lambda n: load(LV + n)   # noqa: E731
    ok += [L('dot-0545dotf.json')['state'] == 'rest' and not L('dot-0545dotf.json').get('error') and '지휘 편지' in L('dot-0545dotf.json')['result'],
           L('cb-8z9hk2.json')['state'] == 'rest' and 'step' in L('cb-8z9hk2.json') and L('cb-8z9hk2.json')['step'] == 'done' and 'B 결과' in L('cb-8z9hk2.json')['result'],
           not L('ca.json').get('error') and '같은 일' in L('ca.json')['result'],
           L('pickle-ckle.json').get('error') is True and L('pickle-ckle.json')['state'] == 'rest',
           L('muse-0545musf.json')['state'] == 'work',
           load(D + '/workroom-beats/beat-cb-q.json')['state'] == 'work' and load(D + '/workroom-beats/beat-cb-stallqqqq9999.json').get('error') is True,
           not L('cb-5wFwCy00.json').get('error') and 'B 일감 끝' in L('cb-5wFwCy00.json')['result'],
           'finish' not in plan(a, load(S + '/workroom_stall.json'))[1]]
    now = real
    print('통과 %d' % len(ok) if all(ok) else ('틀림', ok))
    return 0 if all(ok) else 1


def main():
    if sys.argv[1:] == ['selftest']:
        return selftest()
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['idle', 'run'])
    ap.add_argument('--data', required=True)
    ap.add_argument('--state', required=True)
    ap.add_argument('--hub', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
    ap.add_argument('--ledger', default=LEDGER)
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    if a.cmd == 'idle':
        return 1 if plan(a, load(os.path.join(a.state, 'workroom_stall.json'), {}) or {})[1] else 0
    return run(a)


if __name__ == '__main__':
    sys.exit(main())
