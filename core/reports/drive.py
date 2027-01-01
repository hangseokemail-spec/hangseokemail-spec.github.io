#!/usr/bin/env python3
"""경제 리포트함 한 곳에 모으기(주문 O-hq-리포트함일원화, 2026-12-01 20:27 선생님:
"텔레그램이나 네이버 증권 리서치에서 리포트 찾으면 구글 드라이브에 넣어주고.. 모든 리포트는 구글 드라이브 특정 장소에 다 모아두고..
거기에서 반영한 것들은 반영완료에 적용하면 될듯 해. 지우진 말고").

드라이브 연결: rclone 원격 seoks-drive:(서버 seoks 사용자, 12/1 16:35)를 먼저, 없으면 환경 변수 GDRIVE_RCLONE_TOKEN(값은 출력·기록하지 않음).
리포트함은 폴더 ID로 바로 연다(--drive-root-folder-id, --tpslimit 4 — drive_inbox.py와 같은 이유).
**지우기 명령(delete·purge·sync)은 쓰지 않는다** — copyto·moveto만(선생님 "지우진 말고").
예외 하나(12/12 19:04 석스님 — 11:39 '반영완료 1달 뒤 지우기'는 보류: "일단 놔둬야 링크를 달아서 보겠네.. 반영된건 그냥 놔두고..
받았는데 3주 지난거는 다 지워줘.. 3주 동안 안봤으면 앞으로도 못봐"):
`prune` — 리포트함 바로 아래와 '탈락' 폴더에서 받은 지 21일 지난(반영 안 된) 파일만 deletefile(드라이브 휴지통 — 30일 동안 되살릴 수 있음).
반영완료·브리프 선정 리포트는 지우지 않는다.

장부(비공개 seoks-ledger, 작업마다 다른 파일이라 서로 부딪히지 않음)
  reports/drive/<작업>.jsonl   올린 것 한 줄씩: at·name·md5·size·src(텔레그램/네이버/옛 자리)·key·sheet(true=시트에 적음)
  reports/drive/moved.jsonl    report-sync가 반영완료로 옮긴 것
  reports/drive/sheet_done.json 시트에 적었다고 표시한 이름(서버가 시트에 못 쓰면 앱·실행기가 `sheet-pending`을 보고 옮겨 적고 `sheet-mark`)

  python3 core/reports/drive.py sync    --ledger .                   # 서버 report-sync(30분마다)
  python3 core/reports/drive.py gather  --ledger . [--store DIR]     # 한 번 모으기(옛 자리 → 리포트함, 복사만)
  python3 core/reports/drive.py sheet-pending --ledger .             # 시트에 아직 안 적힌 줄(탭 구분)
  python3 core/reports/drive.py sheet-mark --ledger . <이름>...       # 시트에 적었다고 표시
  python3 core/reports/drive.py check                                # 연결·리포트함 목록 수만
  python3 core/reports/drive.py prune   --ledger . [--days 21] [--dry]  # 리포트함·탈락에서 받은 지 21일 지난 안 읽은 파일 → 휴지통(장부 pruned.jsonl)
"""
import argparse, datetime as dt, glob, hashlib, json, os, re, shutil, subprocess, sys, tempfile, time, urllib.request

KST = dt.timezone(dt.timedelta(hours=9))
BOX_ID = os.environ.get('REPORT_BOX_ID', '1YnI5F9x7b4pO-HobYVKVgFnH6bPdyvWr')       # AI/경제 리포트함
DONE_DIR = '반영완료'                                                                # 그 안 반영완료(1EWT8G8kDJUFlleI7z2mWP0m5yeJu9KnF)
SHEET_ID = os.environ.get('REPORT_SHEET_ID', '1CDKZlexakqmmvjQT653x6ZKP8YdXcCXcE3Td6i0Iqa4')
SHEET_NAME = '반영 기록'
OLD_DRIVE = [('AI/Seoks App/리포트', None), ('AI/석스 페이퍼/리포트', '적용완료')]   # (경로, 그 안 '이미 반영' 폴더 이름)
RC = ['--low-level-retries', '10', '--retries', '2', '--timeout', '60s', '--contimeout', '20s', '--tpslimit', '4']
MOVED_MARK = '서버 옮김'
DONE_MARKS = ('완료', '서버 옮김', '옮김', '반영완료')
PICK_DIR = '브리프 선정 리포트'   # 그 안 브리프 선정(1Kh1PQGIhmhVibtXcfq0sVo6TUZtvk9aX) — 석스님 12/8 "최종 선정된 리포트는 새 폴더로 옮겨줘, 언제든 볼 수 있게"
DROP_DIR = '탈락'                 # 12/9 19:30 석스님 "탈락한거는 바로 다른 폴더로 옮기고.. 남아 있는건 앞으로 읽어야 할것,, 선정되지 않은것들만 남게" — 국내용·얕음·기한 지남
PICK_LIST = 'brief_pick.jsonl'    # 장부 reports/drive/ — 소화가 선정했는데 드라이브 연결이 옮기기를 거절한 파일 이름 {at,name,by}


def now():
    return dt.datetime.now(KST)


# ── 연결 ────────────────────────────────────────────────────────────────
_REMOTE = None


def remote():
    """(원격 이름, 환경) — seoks-drive: 먼저, 없으면 GDRIVE_RCLONE_TOKEN로 만든 gdrive:. 둘 다 없으면 (None, None)."""
    global _REMOTE
    if _REMOTE is not None:
        return _REMOTE
    _REMOTE = (None, None)
    if not shutil.which('rclone'):
        return _REMOTE
    want = os.environ.get('DRIVE_REMOTE', 'seoks-drive:')
    for wait in (0, 10, 30):   # 12/31 22:44: 서버가 바쁠 때 한 번 못 물어본 것을 「연결 없음」으로 적고 그날 글로벌 리포트를 건너뛰었다
        time.sleep(wait)
        try:
            r = subprocess.run(['rclone', 'listremotes'], capture_output=True, text=True, timeout=60)
        except (OSError, subprocess.TimeoutExpired):
            continue
        if want in r.stdout.split():
            _REMOTE = (want, dict(os.environ))
            return _REMOTE
        if r.returncode == 0:
            break
    tok = os.environ.get('GDRIVE_RCLONE_TOKEN')
    if tok:
        env = dict(os.environ, RCLONE_CONFIG_GDRIVE_TYPE='drive', RCLONE_CONFIG_GDRIVE_SCOPE='drive', RCLONE_CONFIG_GDRIVE_TOKEN=tok)
        if os.environ.get('GDRIVE_CLIENT_ID'):
            env.update(RCLONE_CONFIG_GDRIVE_CLIENT_ID=os.environ['GDRIVE_CLIENT_ID'],
                       RCLONE_CONFIG_GDRIVE_CLIENT_SECRET=os.environ.get('GDRIVE_CLIENT_SECRET', ''))
        _REMOTE = ('gdrive:', env)
    return _REMOTE


def rclone(args, box=True, timeout=300, extra=()):
    rem, env = remote()
    rc = RC + (['--drive-root-folder-id', BOX_ID] if box else []) + list(extra)
    return subprocess.run(['rclone'] + [a.replace('@R:', rem) for a in args] + rc, capture_output=True, text=True,
                          timeout=timeout, env=env)


def err(r):
    lines = [l.strip() for l in (r.stderr or '').splitlines() if l.strip()]
    return ' | '.join(lines[-2:])[:300]


def lsjson(path='', box=True, recursive=False):
    args = ['lsjson', '@R:' + path, '--files-only', '--no-mimetype', '--hash', '--hash-type', 'md5'] + (['-R'] if recursive else [])
    r = rclone(args, box=box, timeout=600)
    if r.returncode != 0:
        raise RuntimeError(f'목록 실패({path or "리포트함"}): {err(r)}')
    return json.loads(r.stdout or '[]')


# ── 이름 ────────────────────────────────────────────────────────────────
def drive_name(date, broker, title, ext='.pdf'):
    """YYYYMMDD_증권사_제목.pdf (README 2절)."""
    d = re.sub(r'\D', '', str(date or ''))[:8] or now().strftime('%Y%m%d')
    b = re.sub(r'(금융)?투자증권$|증권$', '', (broker or '').strip()) or '증권사미상'
    t = (title or '').strip() or '제목없음'
    s = f'{d}_{b}_{t}'
    s = re.sub(r'[\\/:*?"<>|\r\n\t]+', ' ', s)
    s = re.sub(r'\s+', ' ', s).strip()
    return s[:150] + ext


def md5_of(path):
    h = hashlib.md5()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


# ── 장부 ────────────────────────────────────────────────────────────────
def ddir(ledger):
    p = os.path.join(ledger, 'reports', 'drive')
    os.makedirs(p, exist_ok=True)
    return p


def read_rows(ledger, pattern='*.jsonl'):
    out = []
    for f in sorted(glob.glob(os.path.join(ddir(ledger), pattern))):
        for l in open(f, encoding='utf-8'):
            try:
                out.append(json.loads(l))
            except ValueError:
                pass
    return out


class Box:
    """리포트함에 한 벌씩 올리기. 같은 리포트는 md5(장부·드라이브 목록)와 이름·크기로 알아보고 안 올린다."""

    def __init__(self, ledger, job):
        self.ledger, self.job = ledger, job
        self.path = os.path.join(ddir(ledger), f'{job}.jsonl')
        self.md5s, self.names = {}, {}
        for r in read_rows(ledger):
            if r.get('md5'):
                self.md5s[r['md5']] = r.get('name')
            if r.get('name'):
                self.names[r['name']] = r.get('size')
        self.listed = False
        self.ok = remote()[0] is not None
        self.n = {'up': 0, 'dup': 0, 'fail': 0}

    def _list(self):
        if self.listed:
            return
        self.listed = True
        for where in ('', DONE_DIR):
            try:
                for it in lsjson(where):
                    m = (it.get('Hashes') or {}).get('md5') or (it.get('Hashes') or {}).get('MD5')
                    if m:
                        self.md5s.setdefault(m, it['Name'])
                    self.names.setdefault(it['Name'], it.get('Size'))
            except RuntimeError as e:
                print(e)

    def known(self, md5):
        self._list()
        return md5 in self.md5s

    def put(self, path, name, src, key=None, done=False, meta=None, folder=None):
        """올린 드라이브 이름 / 이미 있으면 'dup:<이름>' / 실패·연결 없음이면 None. folder = 리포트함 안 폴더(탈락·브리프 선정 리포트)."""
        if not self.ok or not os.path.exists(path):
            return None
        self._list()
        m, size = md5_of(path), os.path.getsize(path)
        if m in self.md5s:
            self.n['dup'] += 1
            return 'dup:' + str(self.md5s[m])
        if name in self.names and self.names[name] != size:
            stem, ext = os.path.splitext(name)
            name = f'{stem}_{(key or m)[-8:].replace("/", "-")}{ext}'
        dest = (folder + '/' if folder else DONE_DIR + '/' if done else '') + name
        r = rclone(['copyto', path, '@R:' + dest])
        if r.returncode != 0:
            self.n['fail'] += 1
            print('올리기 실패', name[:60], err(r))
            return None
        self.md5s[m], self.names[name] = name, size
        self.n['up'] += 1
        row = {'at': now().isoformat(timespec='minutes'), 'name': name, 'md5': m, 'size': size, 'src': src,
               'job': self.job, 'key': key, 'folder': folder or (DONE_DIR if done else '리포트함'), 'sheet': False}
        row.update(meta or {})
        with open(self.path, 'a', encoding='utf-8') as f:
            f.write(json.dumps(row, ensure_ascii=False) + '\n')
        return dest


# ── 시트 ────────────────────────────────────────────────────────────────
def sheet_rows():
    """반영 기록 시트를 csv로(rclone 내보내기). [[칸...], ...] 머리줄 포함."""
    import csv, io
    r = rclone(['cat', '@R:' + SHEET_NAME + '.csv'], extra=['--drive-export-formats', 'csv'], timeout=120)
    if r.returncode != 0:
        raise RuntimeError('시트 읽기 실패: ' + err(r))
    return list(csv.reader(io.StringIO(r.stdout)))


def _access_token():
    """서버 rclone 원격의 접근 토큰(시트 쓰기용). 출력·기록하지 않는다. 못 얻으면 None."""
    rem, env = remote()
    if not rem:
        return None
    try:
        rclone(['about', '@R:'], box=False, timeout=60)  # 토큰 새로 고침
        if rem == 'gdrive:':
            tok = env.get('RCLONE_CONFIG_GDRIVE_TOKEN', '')
        else:
            dump = json.loads(subprocess.run(['rclone', 'config', 'dump'], capture_output=True, text=True, timeout=30, env=env).stdout)
            tok = dump.get(rem.rstrip(':'), {}).get('token', '')
        return json.loads(tok).get('access_token') if tok else None
    except Exception:
        return None


def sheets_api(method, path, body=None):
    tok = _access_token()
    if not tok:
        raise RuntimeError('토큰 없음')
    req = urllib.request.Request(f'https://sheets.googleapis.com/v4/spreadsheets/{SHEET_ID}/{path}', method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={'Authorization': 'Bearer ' + tok, 'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read() or b'{}')


def sheet_line(r):
    """시트 한 줄: 받은 날·파일 이름·증권사·출처·넣은 곳·반영한 날·반영한 앱·어디에 썼나·옮김."""
    src = r.get('src', '')
    return [r.get('at', '')[:10], r.get('name', ''), ' · '.join(x for x in (r.get('broker'), src) if x),
            '서버(' + r.get('job', '') + ')', r.get('applied_at', ''), r.get('applied_by', ''), r.get('where', ''),
            r.get('moved', '')]


def sheet_done(ledger):
    p = os.path.join(ddir(ledger), 'sheet_done.json')
    try:
        return set(json.load(open(p, encoding='utf-8')).get('names', [])), p
    except (OSError, ValueError):
        return set(), p


def save_sheet_done(p, names):
    json.dump({'about': '반영 기록 시트에 적은 이름(core/reports/drive.py)', 'updated': now().isoformat(timespec='minutes'),
               'names': sorted(names)}, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)


def pending(ledger, present=()):
    done, _ = sheet_done(ledger)
    seen, out = set(present) | done, []
    for r in read_rows(ledger):
        if r.get('name') and r.get('job') and r['name'] not in seen and not r.get('sheet'):
            seen.add(r['name'])
            out.append(r)
    return out


def flush_sheet(ledger, present):
    """시트에 아직 없는 줄을 서버가 직접 적어 본다. 안 되면 그대로 두고(앱·실행기가 sheet-pending으로 옮김) 이유만 돌려준다."""
    done, p = sheet_done(ledger)
    mine = {r.get('name') for r in read_rows(ledger)}
    if (set(present) & mine) - done:  # 시트에 이미 적힌 이름(앱·실행기가 옮겨 적음)은 다 됨으로
        done |= set(present) & mine
        save_sheet_done(p, done)
    rows = pending(ledger, present)
    if not rows:
        return 0, ''
    try:
        sheets_api('POST', 'values/A1:H1:append?valueInputOption=RAW&insertDataOption=INSERT_ROWS',
                   {'values': [sheet_line(r) for r in rows[:200]]})
    except Exception as e:
        return 0, f'시트 쓰기 안 됨({type(e).__name__}: {str(e)[:80]}) — 장부 {len(rows)}줄 대기'
    save_sheet_done(p, done | {r['name'] for r in rows[:200]})
    return min(len(rows), 200), ''


# ── 명령 ────────────────────────────────────────────────────────────────
def move_in_box(ledger, name, to, frm=''):
    """리포트함 안에서 옮기기(지우지 않음). 성공하면 새 경로, 실패면 None. 장부 moved.jsonl."""
    src = (frm + '/' if frm else '') + name
    x = rclone(['moveto', '@R:' + src, '@R:' + to + '/' + name], timeout=180)
    if x.returncode != 0:
        print('옮기기 실패', name[:60], '→', to, err(x))
        return None
    with open(os.path.join(ddir(ledger), 'moved.jsonl'), 'a', encoding='utf-8') as f:
        f.write(json.dumps({'at': now().isoformat(timespec='minutes'), 'name': name, 'from': frm or '리포트함', 'to': to}, ensure_ascii=False) + '\n')
    return to + '/' + name


def tidy_root(ledger, keep, picked=(), deadline=None):
    """12/9 19:30 석스님: 리포트함 바로 아래에는 '앞으로 읽을 것(선별 통과·아직 안 고른 것)'만 남긴다.
    서버 작업이 올린 파일(장부에 있는 이름) 중 keep(대기열)에 없는 것 → 탈락 폴더로. 석스님이 직접 넣은 파일·해설 문서는 손대지 않는다."""
    ours = {r['name'] for r in read_rows(ledger) if r.get('name') and r.get('md5') and r.get('folder') in (None, '리포트함')}
    moved = 0
    try:
        root = [it['Name'] for it in lsjson('')]
    except RuntimeError as e:
        print(e); return 0
    for name in root:
        if name in keep or name not in ours or '(해설)' in name:
            continue
        if deadline and time.time() > deadline:   # 12/10: 정리는 다음 회차로(report-pick 시간 초과 막기)
            print('리포트함 정리: 시간 상한 — 남은 것은 다음 회차'); break
        if move_in_box(ledger, name, PICK_DIR if name in picked else DROP_DIR):
            moved += 1
    return moved


def move_picks(ledger, box):
    """brief_pick.jsonl에 적힌(아직 안 옮긴) 파일을 리포트함(또는 반영완료) → 브리프 선정 리포트로 moveto. 지우지 않는다."""
    p = os.path.join(ddir(ledger), PICK_LIST)
    if not os.path.exists(p):
        return 0, 0
    moved_p = os.path.join(ddir(ledger), 'moved.jsonl')
    done = {r.get('name') for r in read_rows(ledger, 'moved.jsonl') if r.get('to') == PICK_DIR}
    want = [r['name'] for r in read_rows(ledger, PICK_LIST) if r.get('name') and r['name'] not in done]
    done_box = None
    n, fail = 0, 0
    for name in dict.fromkeys(want):
        if name in box:
            src = name
        else:
            if done_box is None:
                done_box = {it['Name'] for it in lsjson(DONE_DIR)}
            if name not in done_box:
                continue  # 이미 옮겼거나 이름이 다름 — 손대지 않음
            src = DONE_DIR + '/' + name
        x = rclone(['moveto', '@R:' + src, '@R:' + PICK_DIR + '/' + name], timeout=180)
        if x.returncode != 0:
            fail += 1
            print('선정 옮기기 실패', name[:60], err(x))
            continue
        n += 1
        box.pop(name, None)
        with open(moved_p, 'a', encoding='utf-8') as f:
            f.write(json.dumps({'at': now().isoformat(timespec='minutes'), 'name': name, 'to': PICK_DIR}, ensure_ascii=False) + '\n')
    return n, fail


def cmd_sync(a):
    """반영 기록에 '반영한 앱'이 적힌 줄(또는 '드라이브 거절')의 파일을 리포트함 → 반영완료로 moveto. 지우지 않는다."""
    if not remote()[0]:
        print('드라이브 연결 없음 — 건너뜀')
        return
    rows = sheet_rows()
    head, body = (rows[0] if rows else []), rows[1:]
    present = {r[1].strip() for r in body if len(r) > 1 and r[1].strip()}
    box = {it['Name']: it for it in lsjson('')}
    n_pick, f_pick = move_picks(a.ledger, box)   # 브리프 선정 먼저 — 그 뒤 반영완료 옮기기는 남은 것만
    moved_p = os.path.join(ddir(a.ledger), 'moved.jsonl')
    marks, n_move, n_fail, n_gone = [], 0, 0, 0
    for i, r in enumerate(body, start=2):
        r = r + [''] * (8 - len(r))
        name, app, mv = r[1].strip(), r[5].strip(), r[7].strip()
        if not name or not (app or '거절' in mv) or mv in DONE_MARKS:
            continue
        cand = [name] if name in box else [n for n in box if os.path.splitext(n)[0] == os.path.splitext(name)[0]]
        if not cand:
            n_gone += 1  # 이미 반영완료에 있거나 이름이 다름 — 손대지 않음
            continue
        src = cand[0]
        x = rclone(['moveto', '@R:' + src, '@R:' + DONE_DIR + '/' + src], timeout=180)
        if x.returncode != 0:
            n_fail += 1
            print('옮기기 실패', src[:60], err(x))
            continue
        n_move += 1
        marks.append((i, src))
        with open(moved_p, 'a', encoding='utf-8') as f:
            f.write(json.dumps({'at': now().isoformat(timespec='minutes'), 'name': src, 'row': i, 'app': app,
                                'before': mv}, ensure_ascii=False) + '\n')
    note = ''
    if marks:
        try:
            sheets_api('POST', 'values:batchUpdate', {'valueInputOption': 'RAW',
                       'data': [{'range': f'H{i}', 'values': [[MOVED_MARK]]} for i, _ in marks]})
        except Exception as e:
            note = f' · 옮김 칸 쓰기 안 됨({type(e).__name__}) — moved.jsonl에만'
    k, why = flush_sheet(a.ledger, present)
    print(f'브리프 선정으로 옮김 {n_pick} · 실패 {f_pick} · 시트 {len(body)}줄 · 반영완료로 옮김 {n_move} · 실패 {n_fail} · 리포트함에 없음 {n_gone} · 시트 새 줄 {k}{note}'
          + (' · ' + why if why else ''))


def broker_map(ledger):
    """텔레그램 @getfeed 글에서 nid → 증권사(글의 '증권사(날짜) [링크]' 차례로)."""
    out = {}
    for f in sorted(glob.glob(os.path.join(ledger, 'reports', 'telegram', 'getfeed', '20*.jsonl'))):
        for l in open(f, encoding='utf-8'):
            try:
                p = json.loads(l)
            except ValueError:
                continue
            for nid, b in brokers_of(p):
                out.setdefault(nid, b)
    return out


def brokers_of(post):
    """한 글의 (nid, 증권사) 짝. 리서치 링크 수와 '증권사(YYYY-MM-DD) [링크]' 수가 같을 때만."""
    nids = [m.group(1) for u in post.get('links', []) for m in [re.search(r'stock\.naver\.com/research/\w+/(\d+)', u)] if m]
    bs = re.findall(r'([^\n]+?)\(\d{4}-\d{2}-\d{2}\)\s*\[링크\]', post.get('text', ''))
    if not nids or len(nids) != len(bs):
        return []
    return [(n, b.strip()) for n, b in zip(nids, bs)]


def cmd_gather(a):
    """한 번 모으기 — 옛 자리 원문을 리포트함으로 **복사**(옛 자리는 그대로). 같은 md5면 건너뜀."""
    if not remote()[0]:
        print('드라이브 연결 없음 — 건너뜀')
        return
    box = Box(a.ledger, 'gather')
    count = {}
    links = {}
    try:
        links = json.load(open(os.path.join(a.ledger, 'reports', 'telegram', 'getfeed', 'links.json'), encoding='utf-8'))
    except (OSError, ValueError):
        pass
    bmap = broker_map(a.ledger)
    by_pdf = {v.get('pdf'): v for v in links.values() if v.get('pdf')}

    def tally(src, res):
        c = count.setdefault(src, {'올림': 0, '이미 있음': 0, '실패': 0})
        c['올림' if res and not res.startswith('dup:') else '이미 있음' if res else '실패'] += 1

    # 1) seoks-ledger reports/<YYYY-MM>/ (텔레그램 원문)
    for f in sorted(glob.glob(os.path.join(a.ledger, 'reports', '20??-??', '*.pdf'))):
        rel = os.path.relpath(f, os.path.join(a.ledger, 'reports'))
        v = by_pdf.get(rel, {})
        nid = v.get('nid') or (re.match(r'\d{4}-\d{2}-\d{2}_\w+?_(\d+)_', os.path.basename(f)) or [None, None])[1]
        title = v.get('title') or re.sub(r'^\d{4}-\d{2}-\d{2}_\w+?_\d+_', '', os.path.splitext(os.path.basename(f))[0]).replace('_', ' ')
        name = drive_name(v.get('day') or os.path.basename(f)[:10], v.get('broker') or bmap.get(nid), title)
        tally('seoks-ledger reports', box.put(f, name, '텔레그램', key=f"{v.get('cat')}/{nid}", meta={'broker': v.get('broker') or bmap.get(nid, '')}))
    # 2) 서버 share/reports/keep (네이버 보관)
    idx = {}
    try:
        idx = json.load(open(os.path.join(a.ledger, 'reports', 'keep', 'index.json'), encoding='utf-8')).get('kept', {})
    except (OSError, ValueError):
        pass
    by_server = {r.get('server_pdf'): (k, r) for k, r in idx.items() if r.get('server_pdf')}
    if a.store and os.path.isdir(a.store):
        for f in sorted(glob.glob(os.path.join(a.store, '*', '*', '*.pdf'))):
            k, r = by_server.get(os.path.relpath(f, a.store), (None, {}))
            parts = os.path.basename(f)[:-4].split('_', 2) + ['', '']  # keep.py 이름: 날짜_증권사_제목
            name = drive_name(r.get('date') or parts[0], r.get('broker') or parts[1], r.get('title') or parts[2].replace('_', ' '))
            tally('서버 share/reports/keep', box.put(f, name, '네이버', key=k, meta={'broker': r.get('broker', ''), 'kind': r.get('kind')}))
    # 3) 드라이브 옛 자리(목록에 md5가 있으니 이미 있는 것은 받지 않음)
    tmp = tempfile.mkdtemp(prefix='rgather-')
    for base, done_sub in OLD_DRIVE:
        try:
            items = lsjson(base, box=False, recursive=True)
        except RuntimeError as e:
            print(e)
            count[base] = {'목록 실패': 1}
            continue
        for it in items:
            if not it['Name'].lower().endswith('.pdf'):
                continue
            m = (it.get('Hashes') or {}).get('md5')
            to_done = bool(done_sub) and it['Path'].split('/')[0] == done_sub
            if m and box.known(m):
                tally(base, 'dup:')
                continue
            t = os.path.join(tmp, 'x.pdf')
            r = rclone(['copyto', '@R:' + base + '/' + it['Path'], t], box=False)
            if r.returncode != 0:
                tally(base, None)
                print('받기 실패', it['Path'][:60], err(r))
                continue
            name = it['Name']
            mm = re.match(r'(\d{4}-\d{2}-\d{2})_(\w+?)_(\d+)_(.+)\.pdf$', name)
            if mm:  # 텔레그램이 올렸던 이름 → 새 이름
                v = links.get(f'{mm.group(2)}/{mm.group(3)}', {})
                name = drive_name(mm.group(1), v.get('broker') or bmap.get(mm.group(3)), v.get('title') or mm.group(4).replace('_', ' '))
            res = box.put(t, name, '옛 자리 ' + base, done=to_done,
                          meta={'moved': ('옛 반영(' + done_sub + ')') if to_done else ''})
            tally(base + ('/' + done_sub if to_done else ''), res)
            os.remove(t)
    shutil.rmtree(tmp, ignore_errors=True)
    out = {'at': now().isoformat(timespec='minutes'), 'count': count, 'total': box.n}
    json.dump(out, open(os.path.join(ddir(a.ledger), 'gather.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('한 번 모으기:', json.dumps(count, ensure_ascii=False), '· 합계', box.n)


def cmd_pending(a):
    for r in pending(a.ledger):
        print('\t'.join(sheet_line(r)))


def cmd_mark(a):
    done, p = sheet_done(a.ledger)
    save_sheet_done(p, done | set(a.names))
    print(f'표시 {len(a.names)}줄')


def cmd_check(a):
    rem = remote()[0]
    print('원격', rem or '없음')
    if rem:
        print('리포트함', len(lsjson('')), '· 반영완료', len(lsjson(DONE_DIR)))


def cmd_prune(a):
    """12/12 19:04 석스님(11:39 '반영완료 1달 뒤 지우기'를 보류하고 바꿈): "반영된건 그냥 놔두고.. 받았는데 3주 지난거는 다 지워줘..
    3주 동안 안봤으면 앞으로도 못봐". 지우는 곳 = 리포트함 바로 아래(대기열·석스님이 넣은 것)와 '탈락' 폴더(하위 포함)뿐.
    반영완료·브리프 선정 리포트는 손대지 않는다(링크를 달아 다시 보는 곳). 해설 문서·지금 대기열·선정 대기(brief_pick) 이름은 건너뜀.
    받은 날 = 장부(올린 줄의 at, 가장 이른 것), 없으면 드라이브 수정 시각. 지우기는 deletefile → 드라이브 휴지통(30일 동안 되살림)."""
    if not remote()[0]:
        print('드라이브 연결 없음 — 건너뜀'); return
    cut = now() - dt.timedelta(days=a.days)
    got = {}
    for r in read_rows(a.ledger):
        n, at = r.get('name'), str(r.get('at') or '')
        if n and r.get('md5') and at and r.get('folder') in (None, '리포트함', DROP_DIR):
            got[n] = min(got.get(n, at), at)
    keep_names = {r.get('name') for r in read_rows(a.ledger, PICK_LIST) if r.get('name')}
    st = os.path.join(a.ledger, 'reports', 'daily10', 'state.json')
    try:
        for c in json.load(open(st, encoding='utf-8')).get('pool', {}).values():
            keep_names.add(os.path.basename(str(c.get('drive') or '')))
    except (OSError, ValueError):
        pass
    gone, keep = [], 0
    for where, rec in (('', False), (DROP_DIR, True)):
        try:
            items = lsjson(where, recursive=rec)
        except RuntimeError as e:
            print(e); continue
        for it in items:
            n, path = it['Name'], (where + '/' if where else '') + it['Path']
            if '(해설)' in n or n in keep_names:
                keep += 1; continue
            at = got.get(n) or it.get('ModTime') or ''
            try:
                t = dt.datetime.fromisoformat(str(at).replace('Z', '+00:00'))
                if t.tzinfo is None:
                    t = t.replace(tzinfo=KST)
            except ValueError:
                keep += 1; continue
            if t >= cut:
                keep += 1; continue
            if a.dry:
                gone.append(path); continue
            x = rclone(['deletefile', '@R:' + path], timeout=120)
            if x.returncode != 0:
                print('지우기 실패', path[:60], err(x)); continue
            gone.append(path)
            with open(os.path.join(ddir(a.ledger), 'pruned.jsonl'), 'a', encoding='utf-8') as f:
                f.write(json.dumps({'at': now().isoformat(timespec='minutes'), 'path': path, 'got': str(at)[:16],
                                    'why': f'받고 {a.days}일 안 읽음', 'to': '휴지통'}, ensure_ascii=False) + '\n')
    print(f"안 읽은 리포트 정리: {'(시험) ' if a.dry else ''}{len(gone)}개 휴지통 · {keep}개 남김(받은 지 {a.days}일 안·대기열·해설) · 반영완료·선정 폴더는 그대로")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    for c in ('sync', 'gather', 'sheet-pending', 'sheet-mark', 'check', 'prune'):
        s = sub.add_parser(c)
        s.add_argument('--ledger', default='.')
        if c == 'gather':
            s.add_argument('--store', default=os.path.join(os.environ.get('RUNNER_ROOT', '/srv/seoks'), 'share', 'reports', 'keep'))
        if c == 'prune':
            s.add_argument('--days', type=int, default=21)
            s.add_argument('--dry', action='store_true')
        if c == 'sheet-mark':
            s.add_argument('names', nargs='+')
    a = ap.parse_args()
    {'sync': cmd_sync, 'gather': cmd_gather, 'sheet-pending': cmd_pending, 'sheet-mark': cmd_mark, 'check': cmd_check, 'prune': cmd_prune}[a.cmd](a)


if __name__ == '__main__':
    main()
