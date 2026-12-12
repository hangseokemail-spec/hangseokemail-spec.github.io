#!/usr/bin/env python3
"""드라이브 지시함 감시 — 서버 작업 drive-inbox(2분마다, 클로드 토큰 0).
주문 O-hq-드라이브감시(2026-12-01 14:49 선생님 "되는 쪽으로", 16:18 "AWS를 적극 활용하는거 처리가 되었어?"). 규칙은 core/dispatch/README.md 1-1절.

  drive_inbox.py idle --ledger . --state DIR     할 일이 없으면 0(실행기 skip_if — 건너뜀), 있으면 1
  drive_inbox.py run  --ledger . --state DIR [--dry]

  ① 드라이브 `AI/Seoks App/지시함` 바로 아래 문서('00 …' 틀·폴더 빼고)를 txt로 받아
     비공개 seoks-ledger `dispatch/<받는 곳>/<YYYYMMDD-HHMM>-<보낸 곳>-<제목>.md`(맨 위 `출처: 드라이브 지시함 <파일 ID>`)
     → 커밋·푸시 → 원본을 `지시함/전달됨`으로 rclone moveto
     → 「Seoks 신호 수신기」를 서버 signal-watch와 같은 방법(SIG_TOKEN_hq, routes.json receiver)으로 한 번 깨움.
  ② 회신: seoks-ledger `dispatch/회신/<보낸 곳>/*.md` → 드라이브 `AI/Seoks App/회신함/<보낸 곳>/`에 올리고 `sent/`로 옮김.
  · 상한·보호 창·장부는 core/dispatch/dispatch.py와 같다(하루 10회 — 같은 장부로 셈, 화~토 04:20~08:45는 옮기기만 하고 부르기는 미룸).
    장부는 허브 core/dispatch/log.jsonl(경로만 — 지시서 본문·토큰은 적지 않음).
  · 겹침: 파일 ID를 서버 장부(state/drive_inbox.json)와 seoks-ledger·허브의 `출처:` 줄로 두 번 확인 — 한 문서는 한 번만 옮긴다.
드라이브 연결은 rclone 원격 seoks-drive:(seoks 사용자 설정, 12/1 16:35)만 쓴다. 토큰 값은 출력·기록하지 않는다. 표준 라이브러리 + rclone.
"""
import argparse, datetime as dt, fcntl, glob, json, os, re, subprocess, sys, time

KST = dt.timezone(dt.timedelta(hours=9))
REMOTE = os.environ.get('DRIVE_REMOTE', 'seoks-drive:')
INBOX = os.environ.get('DRIVE_INBOX_PATH', 'AI/Seoks App/지시함')
DONE = INBOX + '/전달됨'
# 지시함은 폴더 ID로 바로 연다 — 경로(AI → Seoks App → 지시함)를 매번 찾으면 2분마다 API를 서너 번 더 불러
# 드라이브 rateLimitExceeded가 났다(12/1 16:52~16:56). ID로 열면 목록 한 번.
INBOX_ID = os.environ.get('DRIVE_INBOX_ID', '1c8vcBm13oaw0Soo6d0RdmUwXunenUdrU')
OUTBOX = os.environ.get('DRIVE_OUTBOX_PATH', 'AI/Seoks App/회신함')
RC = ['--drive-export-formats', 'txt', '--low-level-retries', '10', '--retries', '2', '--timeout', '60s', '--contimeout', '20s',
      '--tpslimit', '4']
RCI = RC + ['--drive-root-folder-id', INBOX_ID]  # 지시함 안 일(목록·받기·전달됨 옮기기)
ALIAS = {'seoks': 'pungs', '풍향계': 'pungs', '증시 풍향계': 'pungs', 'picker': '검증실', 'stock': '검증실', 'lab': '검증실',
         'guru13f': 'guru', '13f': 'guru', '지휘 본부': 'hq', '전략실': 'hq', '본부': 'hq', 'all': '전체', '전체 앱': '전체'}
MAX_FIRE_TRY = 3
# 제목(파일 이름)이 이 낱말로 시작하는 문서는 지시함에서 옮기지도 깨우지도 않는다 — [Vooy일감]·[Vooy결과]·[제미나이…](12/12 19:12·19:55에 수신기 상한을 씀)
SKIP_PREFIX = ('[vooy', '[제미나이')
# 보낸 곳 이름표(12/12 — 「보낸 이: 선생님 — Claude Duet …」가 '선생님-Claude-Duet'으로 적혀 회신 폴더가 엇나감).
# 영문 짧은 이름이 맨 앞에 없으면 ① 파일 이름 'YYYYMMDD-HHMM-<이름>-…'의 <이름> ② 아래 낱말 순서로 찾는다.
SENDER_ALIAS = [('claude duet', 'duet'), ('duet', 'duet'), ('듀엣', 'duet'), ('지휘 본부', 'hq'), ('전략실', 'hq'),
                ('제미나이', 'gemini'), ('gemini', 'gemini'), ('chatgpt', 'gpt'), ('gpt', 'gpt'), ('그록', 'grok'),
                ('계정 b', 'b'), ('b 실행기', 'b')]
NOT_NAME = {'claude', 'ai', 'a', 'the'}


def now():
    return dt.datetime.now(KST)


def hub_dispatch(hub):
    sys.path.insert(0, os.path.join(hub, 'core', 'dispatch'))
    import dispatch as D  # noqa: E402 — 같은 장부·상한·보호 창·부르는 법
    return D


def rclone(args, timeout=120, text=True, rc=None):
    return subprocess.run(['rclone'] + args + (RC if rc is None else rc), capture_output=True, text=text, timeout=timeout)


MAX_MOVE_TRY = 5


def last_err(r):
    lines = [l.strip() for l in (r.stderr or '').splitlines() if l.strip()]
    return ' | '.join(lines[-2:])[:300]


def move_one(name):
    """(성공, 오류) — 지시함 → 전달됨. txt 이름으로 먼저, 안 되면 문서 기본 이름(docx)으로 한 번 더."""
    r = rclone(['moveto', REMOTE + name, REMOTE + '전달됨/' + name], timeout=120, rc=RCI)
    if r.returncode == 0:
        return True, ''
    e1 = last_err(r)
    if name.lower().endswith('.txt'):
        alt = name[:-4] + '.docx'
        rc2 = [x for x in RCI]
        rc2[rc2.index('--drive-export-formats') + 1] = 'docx'
        r2 = rclone(['moveto', REMOTE + alt, REMOTE + '전달됨/' + alt], timeout=120, rc=rc2)
        if r2.returncode == 0:
            return True, ''
        return False, 'txt: ' + e1 + ' // docx: ' + last_err(r2)
    return False, e1


def have_remote():
    try:
        r = subprocess.run(['rclone', 'listremotes'], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return REMOTE in r.stdout.split()


def list_inbox():
    r = rclone(['lsjson', REMOTE, '--files-only', '--no-mimetype'], rc=RCI)
    if r.returncode != 0:
        last = ((r.stderr or '').strip().splitlines() or [''])[-1]
        raise RuntimeError('지시함 목록 실패: ' + last[:200])
    out = []
    for it in json.loads(r.stdout or '[]'):
        n = it.get('Name', '')
        if n.startswith('00') or n.lower().startswith('readme') or not re.search(r'\.(txt|md)$', n, re.I):
            continue
        if n.lstrip().lower().startswith(SKIP_PREFIX):  # 12/12 21:06 석스님 — 에이전트 일감·결과 문서는 옮기지 않음(수신기 하루 10회 상한을 씀)
            continue
        out.append(it)
    return out


def load_state(p):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def save_state(p, s):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + '.tmp'
    json.dump(s, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.replace(tmp, p)


def known_ids(ledger, hub):
    ids = set()
    pats = [os.path.join(ledger, 'dispatch', '**', '*.md')]
    if hub:
        pats.append(os.path.join(hub, 'core', 'dispatch', '**', '*.md'))
    for pat in pats:
        for fp in glob.glob(pat, recursive=True):
            try:
                with open(fp, encoding='utf-8', errors='replace') as f:
                    head = f.read(400)
            except OSError:
                continue
            m = re.search(r'출처:\s*드라이브 지시함\s+([A-Za-z0-9_-]{10,})', head)
            if m:
                ids.add(m.group(1))
    return ids


def outbox_files(ledger):
    out = []
    for fp in sorted(glob.glob(os.path.join(ledger, 'dispatch', '회신', '*', '*.md'))):
        if os.path.basename(fp).lower() != 'readme.md':
            out.append(fp)
    return out


def field(txt, name):
    for line in txt.splitlines():
        m = re.match(r'\s*(?:[-*]\s*)?\**' + re.escape(name) + r'\**\s*:\s*(.+)$', line)
        if m:
            return m.group(1).strip()
    return ''


def safe(s, n=40):
    s = re.sub(r'[\\/:*?"<>|\r\n\t#]+', ' ', s).strip()
    s = re.sub(r'[\s—–]+', '-', s)
    return s[:n].strip('-.') or '지시'


def sender_of(txt, name):
    """보낸 곳의 영문 짧은 이름(회신 폴더 dispatch/회신/<이름>/ 이 된다)."""
    raw = field(txt, '보낸 곳') or field(txt, '보낸 이')
    m = re.match(r'\s*`?([A-Za-z][A-Za-z0-9_-]{0,30})`?(?=$|[\s(·,—–:])', raw)
    if m and m.group(1).lower() not in NOT_NAME:
        return m.group(1).lower()
    m = re.match(r'\d{8}-\d{4}-([A-Za-z][A-Za-z0-9_]{0,30})-', name or '')
    if m and m.group(1).lower() not in NOT_NAME:
        return m.group(1).lower()
    low = raw.lower()
    for k, v in SENDER_ALIAS:
        if k in low:
            return v
    return raw or 'drive'


def target_of(txt, D):
    raw = field(txt, '받는 곳')
    v = raw.split('(')[0].split('·')[0].split(',')[0].strip().strip('`').lower()
    if v in D.TARGETS:
        return v, ''
    if v in ALIAS:
        return ALIAS[v], ''
    for k in list(D.TARGETS) + list(ALIAS):
        if k and k in raw.lower():
            return ALIAS.get(k, k), ''
    return 'hq', f'받는 곳을 못 읽음({raw[:30] or "빈칸"}) — hq로'


def git(args, cwd, check=True):
    r = subprocess.run(['git'] + args, cwd=cwd, capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError('git ' + ' '.join(args[:2]) + ' 실패: ' + (r.stderr or '').strip()[:200])
    return r


def push(ledger, paths, msg):
    for p in paths:
        git(['add', '-A', '--', p], ledger)
    if git(['diff', '--cached', '--quiet'], ledger, check=False).returncode == 0:
        return False
    git(['commit', '-q', '-m', msg + '\n\n(서버 drive-inbox — core/dispatch/drive_inbox.py)'], ledger)
    for i in range(4):
        if git(['pull', '-q', '--rebase', 'origin', 'main'], ledger, check=False).returncode == 0 and \
                git(['push', '-q', 'origin', 'HEAD:main'], ledger, check=False).returncode == 0:
            return True
        git(['rebase', '--abort'], ledger, check=False)
        time.sleep(5 * (i + 1))
    raise RuntimeError('seoks-ledger 올리기 4번 실패')


def fire_text(rels, metas):
    lines = ['[서브 지휘선] seoks-ledger dispatch/ 드라이브 지시서 %d장 — 규칙 허브 core/dispatch/README.md 4절(드라이브 몫은 4-1)대로 처리하세요.' % len(rels)]
    for rel in rels:
        m = metas.get(rel, {})
        lines.append(f'· seoks-ledger {rel} — 받는 곳 {m.get("to", rel.split("/")[1])} · 급함 {m.get("urgent") or "-"} · '
                     f'보낸 곳 {m.get("from") or "-"} · 제목 {m.get("title", "")[:80]}')
        if m.get('todo'):
            lines.append(f'  할 일(요약): {m["todo"][:300]}')
    lines.append('지시서마다: 받는 곳 지침대로 할 일만 하고, 지시서에 "- 처리:" 줄을 더해 seoks-ledger dispatch/<받는 곳>/done/ 으로 git mv, '
                 '회신은 seoks-ledger dispatch/회신/<보낸 곳>/ 한 장(서버가 드라이브 회신함으로 올림) 뒤 git pull --rebase·푸시하고 끝.')
    return '\n'.join(lines)[:60000]


def try_fire(D, st, new_rels, metas, dry):
    """미룬 것 + 새 것을 한 번에 부른다. 장부에는 상태가 바뀔 때만 적는다."""
    pend = st.setdefault('pending', [])
    for r in new_rels:
        if r not in pend:
            pend.append(r)
    if not pend:
        return 'none'
    t = now()
    base = {'at': t.strftime('%Y-%m-%d %H:%M'), 'run': os.environ.get('RUNNER_JOB', 'drive-inbox'), 'event': 'drive-inbox'}
    paths = ['seoks-ledger:' + r for r in pend]
    if D.in_hold(t):
        if new_rels:
            D.log(dict(base, status='deferred', paths=paths, note='발행 보호 창 — 08:45 뒤 drive-inbox가 다시 부름'))
        return 'deferred'
    R = D.rows()
    today = t.strftime('%Y-%m-%d')
    if sum(1 for r in R if r.get('status') == 'fired' and str(r.get('at', '')).startswith(today)) >= D.MAX_PER_DAY:
        if new_rels:
            D.log(dict(base, status='capped', paths=paths, note=f'하루 상한 {D.MAX_PER_DAY}회 — 주문서 실행기 정기가 줍는다'))
        return 'capped'
    if st.get('tries', 0) >= MAX_FIRE_TRY and not new_rels:
        return 'gave-up'
    rid, tname = D.receiver()
    tok = D.token(tname)
    if dry or not tok or not rid:
        stt = 'dry' if dry else ('no-token' if not tok else 'no-route')
        if stt != 'dry':
            st['tries'] = st.get('tries', 0) + 1
        if new_rels or dry:
            D.log(dict(base, status=stt, paths=paths, note={'dry': '시험 — 부르지 않음', 'no-token': f'비밀 없음({tname})',
                                                         'no-route': 'routes.json receiver 없음'}[stt]))
        if dry:
            print(fire_text(pend, metas))
        return stt
    code, d = 0, {}
    for wait in (0, 5, 15):
        time.sleep(wait)
        code, d = D.fire(rid, tok, fire_text(pend, metas))
        if code and code < 500:
            break
    if 200 <= code < 300:
        D.log(dict(base, status='fired', paths=paths, code=code,
                   session=d.get('claude_code_session_url') or d.get('claude_code_session_id') or ''))
        st['pending'], st['tries'] = [], 0
        return 'fired'
    st['tries'] = st.get('tries', 0) + 1
    et = (d.get('error') or {}).get('type', '') if isinstance(d, dict) else ''
    D.log(dict(base, status='failed', paths=paths, code=code, error=et,
               note=f'{st["tries"]}/{MAX_FIRE_TRY}번째 실패 — 다음 2분 뒤 다시, {MAX_FIRE_TRY}번이면 주문서 실행기 정기가 줍는다'))
    return 'failed'


def idle(a):
    if not have_remote():
        print('rclone 원격 없음 — 건너뜀')
        return 0
    st = load_state(os.path.join(a.state, 'drive_inbox.json'))
    seen = set(st.get('seen', {}))
    try:
        listing = list_inbox()
        items = [it for it in listing if (it.get('ID') or ('n:' + it['Name'] + '@' + it.get('ModTime', ''))) not in seen]
    except Exception as e:  # 드라이브가 잠깐 안 될 때는 다음 2분
        print('목록 실패 — 건너뜀:', str(e)[:120])
        return 0
    if items or outbox_files(a.ledger):
        return 1
    um = st.get('unmoved', {})
    for it in listing:
        f0 = it.get('ID') or ''
        if f0 and f0 in seen and um.get(f0, {}).get('tries', 0) < MAX_MOVE_TRY:
            return 1
    if st.get('pending') and st.get('tries', 0) < MAX_FIRE_TRY:
        D = hub_dispatch(a.hub)
        return 0 if D.in_hold(now()) else 1
    return 0


def run(a):
    lockf = open(os.path.join(a.state, 'drive_inbox.lock'), 'w')
    fcntl.flock(lockf, fcntl.LOCK_EX)  # 2분 작업이 겹치지 않게(실행기 줄 잠금과 별도로)
    D = hub_dispatch(a.hub)
    sp = os.path.join(a.state, 'drive_inbox.json')
    st = load_state(sp)
    seen = st.setdefault('seen', {})
    ledger = os.path.abspath(a.ledger)
    if not have_remote():
        print('rclone 원격 seoks-drive: 없음 — 할 일 없음')
        return 0
    known = known_ids(ledger, a.hub)
    new, metas, moved = [], st.setdefault('metas', {}), []
    listing = list_inbox()
    unmoved = st.setdefault('unmoved', {})
    for it in listing:  # 지난번에 못 옮긴 것(ID로 찾아 지금 이름으로)
        fid0 = it.get('ID') or ''
        if fid0 and fid0 in seen and unmoved.get(fid0, {}).get('tries', 0) < MAX_MOVE_TRY:
            moved.append((fid0, it['Name']))  # 이미 옮겼는데 아직 지시함에 남은 문서
    for it in listing:
        name = it['Name']
        fid = it.get('ID') or ('n:' + name + '@' + it.get('ModTime', ''))
        if fid in seen:
            continue
        if fid in known:  # 줍기 예약이 이미 옮긴 문서 — 장부만 맞추고 전달됨으로
            seen[fid] = 'known'
            moved.append((fid, name))
            continue
        r = rclone(['cat', REMOTE + name], timeout=120, rc=RCI)
        if r.returncode != 0:
            print('받기 실패(다음 2분에 다시):', name[:60])
            continue
        txt = r.stdout.replace('\r\n', '\n').lstrip('﻿').strip()
        to, note = target_of(txt, D)
        frm = sender_of(txt, name)
        title = next((l.lstrip('# ').strip() for l in txt.splitlines() if l.startswith('#')), re.sub(r'\.(txt|md)$', '', name))
        mt = it.get('ModTime', '')
        try:
            stamp = dt.datetime.fromisoformat(mt.replace('Z', '+00:00')).astimezone(KST)
        except ValueError:
            stamp = now()
        base = f'{stamp:%Y%m%d-%H%M}-{safe(frm.split("(")[0], 16)}-{safe(title)}'
        rel = f'dispatch/{to}/{base}.md'
        k = 2
        while os.path.exists(os.path.join(ledger, rel)):
            rel = f'dispatch/{to}/{base}-{k}.md'
            k += 1
        head = f'출처: 드라이브 지시함 {fid}\n받음: {now():%Y-%m-%d %H:%M} KST 서버 drive-inbox (원본 이름 {name})\n'
        if note:
            head += f'메모: {note}\n'
        if a.dry:
            print('[시험] 옮길 곳:', rel)
        else:
            os.makedirs(os.path.dirname(os.path.join(ledger, rel)), exist_ok=True)
            open(os.path.join(ledger, rel), 'w', encoding='utf-8').write(head + '\n' + txt + '\n')
        metas[rel] = {'to': to, 'from': frm[:40], 'title': title[:80], 'urgent': field(txt, '급함')[:20],
                      'todo': field(txt, '할 일')[:300], 'id': fid}
        new.append(rel)
        seen[fid] = rel
        moved.append((fid, name))
    # ② 회신 → 드라이브 회신함
    sent = []
    for fp in outbox_files(ledger):
        who = os.path.basename(os.path.dirname(fp))
        if a.dry:
            print('[시험] 회신 올릴 곳:', OUTBOX + '/' + who + '/' + os.path.basename(fp))
            continue
        r = rclone(['copyto', fp, REMOTE + OUTBOX + '/' + who + '/' + os.path.basename(fp)], timeout=120)
        if r.returncode != 0:
            print('회신 올리기 실패(다음 2분에 다시):', os.path.relpath(fp, ledger))
            continue
        dst = os.path.join(os.path.dirname(fp), 'sent', os.path.basename(fp))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        git(['mv', '-k', os.path.relpath(fp, ledger), os.path.relpath(dst, ledger)], ledger, check=False)
        if os.path.exists(fp):
            os.replace(fp, dst)
        sent.append(os.path.relpath(fp, ledger))
    if a.dry:
        return 0
    if new or sent:
        msg = '드라이브 지시함 → dispatch %d장' % len(new) + (f' · 회신 {len(sent)}장 → 드라이브 회신함' if sent else '')
        push(ledger, ['dispatch'], msg + ' ' + now().strftime('%Y-%m-%d %H:%M') + '(서버)')
        print('올림:', msg)
    # 올린 뒤에만 드라이브 원본을 전달됨으로(옮기기에 실패해도 ID 장부가 다시 옮기지 않게 막음)
    errs = []
    for fid, name in moved:
        ok, err = move_one(name)
        if ok:
            unmoved.pop(fid, None)
            print('전달됨으로 ·', name[:60])
            continue
        u = unmoved.setdefault(fid, {'name': name, 'tries': 0})
        u['tries'] += 1
        u['err'] = err
        print(f'전달됨 옮기기 실패 {u["tries"]}/{MAX_MOVE_TRY}(ID 장부로 다시 받지는 않음) ·', name[:60], '·', err[:200])
        errs.append({'at': now().strftime('%Y-%m-%d %H:%M'), 'what': 'move', 'id': fid, 'try': u['tries'], 'err': err})
    if errs:  # 오류는 비공개 장부에만(이름이 들 수 있어서) — 실행기가 cmd 뒤에 커밋한다
        with open(os.path.join(ledger, 'dispatch', '서버기록.jsonl'), 'a', encoding='utf-8') as f:
            for e in errs:
                f.write(json.dumps(e, ensure_ascii=False) + '\n')
    for rel in list(metas):  # 장부가 커지지 않게 — 부르기가 끝난 지시서의 요약은 지움
        if rel not in new and rel not in st.get('pending', []):
            metas.pop(rel, None)
    res = try_fire(D, st, new, metas, a.dry)
    print('수신기:', res)
    save_state(sp, st)
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['idle', 'run'])
    ap.add_argument('--ledger', default='.')
    ap.add_argument('--hub', default=os.environ.get('RUNNER_HUB', os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))))
    ap.add_argument('--state', default=os.path.join(os.environ.get('RUNNER_ROOT', '/tmp'), 'state'))
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    os.makedirs(a.state, exist_ok=True)
    return idle(a) if a.cmd == 'idle' else run(a)


if __name__ == '__main__':
    sys.exit(main())
