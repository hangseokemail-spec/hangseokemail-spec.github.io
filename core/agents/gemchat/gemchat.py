#!/usr/bin/env python3
"""제미나이 채팅 통로(석스님 2026-12-08 16:46 "동시에 시키고 싶으면 채팅쪽으로도 시키고 … 계정 b랑 연락하는 방식으로 신호줄").

Antigravity(agy, 서버 일감 통로)와 제미나이 앱 채팅은 한도가 따로다. 채팅 몫은 이 통로로 쓴다:
  전략실(A) → 허브 core/agents/gemchat/req/<id>.md
  → 서버 gemchat push : 드라이브 `AI/Seoks App/제미나이 일감/[제미나이일감] <id>` (구글 문서로)
  → 제미나이 앱 '예약된 작업'(석스님이 한 번 붙여 넣은 프롬프트, 하루 여러 번)이 일감을 읽고
    결과 문서 `[제미나이결과] <id>`를 `AI/Seoks App/제미나이 결과/`(안 되면 내 드라이브 맨 위)에 만듦
  → 서버 gemchat pull(10분마다) : 결과를 허브 core/agents/gemchat/out/<id>.md 로, 드라이브 원본은 '받음'·'끝남'으로
  → 결과가 오면 core/signal/hq/inbox/<시각>-gemchat-결과.md 한 장(전략실 실행기·수신기가 줍는다).
토큰 0, rclone 원격 seoks-drive:(drive-inbox와 같은 설정)만 쓴다. 키·토큰은 출력하지 않는다.

  python3 core/agents/gemchat/gemchat.py push|pull|both [--dry]
  python3 core/agents/gemchat/gemchat.py daily  — daily/*.md 틀로 오늘 일감(req/<YYYYMMDD>-<틀 이름>.md)을 만듦(이미 있으면 건너뜀).
    매일 도는 일감은 결과가 와도 hq 편지를 쓰지 않음(out/에만 — 날마다 편지가 쌓이지 않게, 2026-12-09).
"""
import datetime as dt, glob, json, os, re, subprocess, sys, tempfile, time

KST = dt.timezone(dt.timedelta(hours=9))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
HERE = os.path.join(ROOT, 'core', 'agents', 'gemchat')
STATE = os.path.join(HERE, 'state.json')
REMOTE = os.environ.get('DRIVE_REMOTE', 'seoks-drive:')
INBOX = 'AI/Seoks App/제미나이 일감'
OUTBOX = 'AI/Seoks App/제미나이 결과'
# 폴더 id로 바로 읽기(경로를 한 단계씩 찾는 호출을 줄여 드라이브 한도에 덜 걸림) — 12/12 드라이브 커넥터로 확인한 id
OUTBOX_ID = os.environ.get('GEMCHAT_OUTBOX_ID', '1ugf0Nhc_tiVWqg4wka2vnezrfl8lhPPj')
SCAN_ROOT = os.environ.get('GEMCHAT_SCAN_ROOT', '0') == '1'   # 내 드라이브 맨 위 훑기는 한도를 많이 먹어 기본 끔
RC = ['--drive-export-formats', 'txt', '--low-level-retries', '5', '--retries', '2', '--timeout', '60s', '--tpslimit', '4']
STALE_H = 30
DAILY_DIR = os.path.join(HERE, 'daily')
RECOVER_D = float(os.environ.get('GEMCHAT_RECOVER_D', '4'))     # 이만큼 최근에 보낸 일감만 '받음'에서 다시 받기
RECOVER_MAX = int(os.environ.get('GEMCHAT_RECOVER_MAX', '8'))      # 한 회차에 다시 받는 최대 장 수
RECOVER_MIN = float(os.environ.get('GEMCHAT_RECOVER_MIN', '30'))  # '받음' 목록은 이 분마다 한 번만(드라이브 한도)


def daily_names():
    return [os.path.basename(p)[:-3] for p in sorted(glob.glob(os.path.join(DAILY_DIR, '*.md')))]


def is_daily(rid):
    return any(re.fullmatch(r'\d{8}-' + re.escape(n), rid) for n in daily_names())


def make_daily(dry=False):
    made = []
    day = now().strftime('%Y%m%d')
    for n in daily_names():
        out = os.path.join(HERE, 'req', f'{day}-{n}.md')
        if os.path.exists(out):
            continue
        body = open(os.path.join(DAILY_DIR, n + '.md'), encoding='utf-8').read().replace('{date}', now().strftime('%Y-%m-%d'))
        if dry:
            print('만들 일감:', os.path.basename(out)); continue
        open(out, 'w', encoding='utf-8').write(body)
        made.append(os.path.basename(out)[:-3])
    return made


def now():
    return dt.datetime.now(KST)


def rclone(args, timeout=120):
    """12/12 11:5x 전략실(서버에서 직접 확인): rclone 기본 공용 클라이언트가 드라이브 API 'RATE_LIMIT_EXCEEDED'에 자주 걸려
    목록이 빈 채로 끝났다(오류를 안 보고 '받을 것 0') — 한도 오류면 20·40초 쉬고 다시, 시간 초과는 실패로 돌려줌."""
    r = None
    for wait in (0, 20, 40):
        if wait:
            time.sleep(wait)
        try:
            r = subprocess.run(['rclone'] + args + RC, capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return subprocess.CompletedProcess(args, 124, '', 'timeout')
        if r.returncode == 0 or not re.search(r'rateLimitExceeded|RATE_LIMIT|userRateLimit|403', r.stderr or ''):
            break
        print('rclone 드라이브 한도 — 다시', args[0], file=sys.stderr)
    if r.returncode != 0:
        print('rclone 실패', args[0], (r.stderr or '')[-200:].replace('\n', ' '), file=sys.stderr)
    return r


def load_state():
    try:
        return json.load(open(STATE, encoding='utf-8'))
    except Exception:
        return {'pushed': {}, 'got': {}, 'stale_warned': []}


def save_state(s):
    json.dump(s, open(STATE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def field(txt, key):
    m = re.search(rf'^-?\s*{re.escape(key)}\s*[:：]\s*(.+)$', txt, re.M)
    return m.group(1).strip() if m else ''


def push(st, dry=False):
    done = []
    reqs = sorted(p for p in glob.glob(os.path.join(HERE, 'req', '*.md')))
    todo = [p for p in reqs if os.path.basename(p)[:-3] not in st['pushed']]
    if not todo:
        return done
    if not dry:
        rclone(['mkdir', REMOTE + INBOX]); rclone(['mkdir', REMOTE + OUTBOX])
    for p in todo:
        rid = os.path.basename(p)[:-3]
        body = open(p, encoding='utf-8').read().strip()
        title = field(body, '제목') or rid
        text = (f'[제미나이일감] {rid}\n일감 번호: {rid}\n결과 문서 제목(정확히): [제미나이결과] {rid}\n'
                f'결과 둘 곳: 구글 드라이브 {OUTBOX} (안 되면 내 드라이브 맨 위)\n\n{body}\n')
        tmp = os.path.join(tempfile.mkdtemp(), f'[제미나이일감] {rid}.txt')
        open(tmp, 'w', encoding='utf-8').write(text)
        if dry:
            print('보낼 일감:', rid, title); continue
        r = rclone(['copyto', tmp, f'{REMOTE}{INBOX}/[제미나이일감] {rid}.txt', '--drive-import-formats', 'txt'])
        if r.returncode != 0:
            print('올리기 실패(다음에 다시):', rid, (r.stderr or '').strip().splitlines()[-1:])
            continue
        st['pushed'][rid] = {'at': now().isoformat(timespec='seconds'), 'title': title}
        done.append(rid)
    return done


def listing(path):
    if path == OUTBOX and OUTBOX_ID:
        r = rclone(['lsjson', REMOTE, '--drive-root-folder-id', OUTBOX_ID, '--files-only', '--no-mimetype', '--max-depth', '1'])
        if r.returncode == 0:
            try:
                return json.loads(r.stdout or '[]')
            except ValueError:
                return []
    r = rclone(['lsjson', REMOTE + path, '--files-only', '--no-mimetype', '--max-depth', '1'])
    if r.returncode != 0:
        return []
    try:
        return json.loads(r.stdout or '[]')
    except ValueError:
        return []


def move(src_dir, name, dst_dir):
    base = re.sub(r'\.(txt|docx)$', '', name)
    for n in (name, base + '.docx', base):
        r = rclone(['moveto', f'{REMOTE}{src_dir + "/" if src_dir else ""}{n}', f'{REMOTE}{dst_dir}/{n}'])
        if r.returncode == 0:
            return True
    return False


def recover_list(st):
    """12/12 API 실행기(일감 1135 제미나이채팅-결과받기-고침): 실행 도중 시간 초과(rc=124)·올리기 실패로
    드라이브 문서는 '받음'으로 옮겨졌는데 허브엔 결과·state got이 남지 않은 일이 42장(12/10~12) —
    '받음'만 보고 다시 안 받아 영영 빠졌다. 최근 RECOVER_D일 안에 보낸 일감인데 결과가 허브에 없으면 '받음'에서 다시 받는다.
    드라이브 한도를 아끼려 빠진 것이 있을 때만, RECOVER_MIN분에 한 번만 '받음' 목록을 본다."""
    if not OUTBOX_ID:
        return []
    miss = set()
    for rid, m in st['pushed'].items():
        if rid.startswith('c-') or is_daily(rid):
            continue
        try:
            if (now() - dt.datetime.fromisoformat(m['at'])).total_seconds() > RECOVER_D * 86400:
                continue
        except Exception:
            continue
        if rid not in st['got'] or not os.path.exists(os.path.join(HERE, 'out', f'{rid}.md')):
            miss.add(rid)
    last = st.get('recover_at')
    if not miss or (last and (now() - dt.datetime.fromisoformat(last)).total_seconds() < RECOVER_MIN * 60):
        return []
    st['recover_at'] = now().isoformat(timespec='seconds')
    r = rclone(['lsjson', REMOTE + '받음', '--drive-root-folder-id', OUTBOX_ID, '--files-only', '--no-mimetype', '--max-depth', '1'])
    try:
        items = json.loads(r.stdout or '[]') if r.returncode == 0 else []
    except ValueError:
        items = []
    out = []
    for it in items:
        m = re.match(r'^\[제미나이결과\]\s*([0-9A-Za-z가-힣_.\-]+)', it.get('Name', ''))
        if m and re.sub(r'\.(txt|docx)$', '', m.group(1)) in miss:
            out.append((OUTBOX + '/받음', it))
    return out[:RECOVER_MAX]   # 한 번에 많이 받다 8분 한도에 걸리지 않게(남은 것은 다음 회차)


def pull(st, dry=False):
    got = []
    found = [(OUTBOX, it) for it in listing(OUTBOX)] + ([('', it) for it in listing('')] if SCAN_ROOT else [])
    seen = {it.get('Name') for _, it in found}
    found += [(d, it) for d, it in recover_list(st) if it.get('Name') not in seen]
    for d, it in found:
        name = it.get('Name', '')
        m = re.match(r'^\[제미나이결과\]\s*([0-9A-Za-z가-힣_.\-]+)', name)
        if not m:
            continue
        rid = re.sub(r'\.(txt|docx)$', '', m.group(1))
        if rid.startswith('FIN-'):   # 금융 설계 협의(비공개, 12/30 FIN-1230-3). 드라이브에 그대로 두고 맡은 대화가 장부 finance-map/<번호>/로 옮김, 공개 out에 두지 않음
            continue
        if rid.startswith('c-'):   # 자산관리사 협의체(비공개) — core/agents/tasks/council.py가 장부로 받음, 공개 out에 두지 않음
            continue
        again = d.endswith('/받음')   # 다시 받기(recover_list) — 이미 '받음'에 있으니 옮기지 않음
        if rid in st['got'] and not again:
            continue
        sub = d[len(OUTBOX) + 1:] + '/' if again else ''
        r = (rclone(['cat', f'{REMOTE}{sub}{name}', '--drive-root-folder-id', OUTBOX_ID]) if d.startswith(OUTBOX) and OUTBOX_ID else None)
        if r is None or r.returncode != 0 or not r.stdout.strip():
            r = rclone(['cat', f'{REMOTE}{d + "/" if d else ""}{name}'])
        if r.returncode != 0 or not r.stdout.strip():
            continue
        txt = r.stdout.replace('\r\n', '\n').lstrip('﻿').strip()
        if dry:
            print('받을 결과:', rid, len(txt)); continue
        if rid.startswith('cards-'):   # 리서치 카드(증권사 리포트 요약)는 재배포 금지 — 공개 저장소에 쓰지 않는다. 받기 예약이 드라이브에서 직접 읽음(12/22)
            st['got'][rid] = now().isoformat(timespec='seconds')
            save_state(st)
            if not again:
                move(d, name, OUTBOX + '/받음')
                for it2 in listing(INBOX):
                    if rid in it2.get('Name', ''):
                        move(INBOX, it2['Name'], INBOX + '/끝남')
            continue
        meta = st['pushed'].get(rid, {})
        out = os.path.join(HERE, 'out', f'{rid}.md')
        open(out, 'w', encoding='utf-8').write(
            f'<!-- 제미나이 채팅 결과 · 일감 {rid} · 보냄 {meta.get("at", "?")} · 받음 {now():%Y-%m-%d %H:%M} KST · 드라이브 {name} -->\n'
            f'# {meta.get("title") or rid}\n\n{txt}\n')
        if rid.startswith('t-'):  # 일감 통로에서 넘어온 것(agy가 못 함) — 결과를 원래 자리 out/<id>.gemini.*로 되돌림
            back_to_tasks(rid[2:], txt, meta)
        # 받았다는 기록을 드라이브 옮기기보다 먼저 남긴다(옮긴 뒤 시간 초과로 죽으면 결과를 잃던 일, 12/12)
        st['got'][rid] = now().isoformat(timespec='seconds')
        save_state(st)
        if not again:
            move(d, name, OUTBOX + '/받음')
            for it2 in listing(INBOX):
                if rid in it2.get('Name', ''):
                    move(INBOX, it2['Name'], INBOX + '/끝남')
        try:
            sec = round((now() - dt.datetime.fromisoformat(meta['at'])).total_seconds()) if meta.get('at') else None
            with open(os.path.join(HERE, 'out', '_eval.jsonl'), 'a', encoding='utf-8') as f:
                f.write(json.dumps({'at': st['got'][rid], 'id': rid, 'who': 'gemchat', 'route': 'chat', 'sec': sec, 'title': meta.get('title'), 'chars': len(txt)}, ensure_ascii=False) + '\n')
        except Exception:
            pass
        got.append(rid)
    return got


def back_to_tasks(tid, txt, meta):
    """제미나이 2순위(12/10 석스님 "1순위 안티그래비티 cli, 2순위 gemini 채팅") — 채팅 결과를 일감 통로 결과 자리에."""
    tdir = os.path.join(ROOT, 'core', 'agents', 'tasks')
    try:
        req = json.load(open(os.path.join(tdir, 'req', tid + '.json'), encoding='utf-8'))
    except Exception:
        req = {}
    head = {'id': tid, 'to': 'gemini', 'title': req.get('title') or meta.get('title'), 'model': 'gemini-chat', 'route': 'chat(agy 안 됨 → 제미나이 채팅)',
            'finished': now().isoformat(timespec='seconds')}
    out = os.path.join(tdir, 'out', tid + '.gemini')
    data = None
    if req.get('want', 'json') == 'json':
        m = re.search(r'\{.*\}|\[.*\]', txt, re.S)
        try:
            data = json.loads(m.group(0)) if m else None
        except ValueError:
            data = None
    if data is not None:
        json.dump(dict(head, result=data), open(out + '.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    else:
        open(out + '.md', 'w', encoding='utf-8').write(f"<!-- 일감 {tid} · gemini 채팅 · {head['finished']} -->\n# {head['title'] or tid}\n\n{txt}\n")
    ep = out + '.err.json'
    if os.path.exists(ep):
        os.remove(ep)


def letter(kind, ids, extra=''):
    p = os.path.join(ROOT, 'core', 'signal', 'hq', 'inbox', f'{now():%Y%m%d-%H%M}-gemchat-{kind}.md')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8').write(
        f'# 제미나이 채팅 {kind}\n- 보낸 곳: gemchat(서버 gemchat pull)\n- 받는 곳: hq\n- 급함: 다음 정기\n- 종류: {kind}\n'
        f'- 비공개: 아니오\n\n' + '\n'.join(f'- {i}: core/agents/gemchat/out/{i}.md' if kind == '결과' else f'- {i}' for i in ids) + ('\n\n' + extra if extra else '') + '\n')
    return p


def main(a):
    cmd = a[0] if a else 'both'
    dry = '--dry' in a
    if cmd == 'daily':
        print('gemchat daily: 만듦', make_daily(dry))
        return
    if cmd == 'waiting':   # 실행기 skip_if(2분마다): 기다리는 일감이 없으면 0(건너뜀) — 정각부터 10분 칸은 늘 예전처럼 돎
        slot = os.environ.get('RUNNER_SLOT', '')
        w = [r for r, m in load_state()['pushed'].items() if r not in load_state()['got'] and r not in load_state().get('stale_warned', [])]
        sys.exit(1 if w or (slot and int(slot[3:]) % 10 == 0) else 0)
    st = load_state()
    pushed, got = [], []
    if cmd in ('push', 'both'):
        pushed = push(st, dry)
    if cmd in ('pull', 'both'):
        got = pull(st, dry)
        stale = [rid for rid, m in st['pushed'].items() if rid not in st['got'] and rid not in st['stale_warned']
                 and (now() - dt.datetime.fromisoformat(m['at'])).total_seconds() > STALE_H * 3600]
        if stale and not dry:
            letter('막힘', stale, f'{STALE_H}시간 넘게 결과가 없음 — 제미나이 앱 예약된 작업이 꺼졌거나 드라이브 연결이 끊겼을 수 있음. '
                   '대안: 같은 일감을 core/agents/tasks/req/(Antigravity)로 다시 보내거나, 석스님께 제미나이 앱 예약된 작업 확인 한 줄.')
            st['stale_warned'] += stale
    loud = [g for g in got if not is_daily(g)]
    if loud and not dry:
        letter('결과', loud)
    if not dry:
        save_state(st)
    print(f'gemchat: 보냄 {len(pushed)} {pushed} · 받음 {len(got)} {got}')


if __name__ == '__main__':
    main(sys.argv[1:])
