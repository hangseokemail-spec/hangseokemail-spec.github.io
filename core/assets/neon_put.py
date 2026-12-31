#!/usr/bin/env python3
"""네온(제미나이)이 그린 그림을 드라이브에 올리고, 앱에 쓴 것만 이 컴퓨터에서 지운다.
석스님 12/31 "네온 써서 이미지 만들고 적용했으면 구글 드라이브에 업로드 하고 로컬 컴에서는 지워".

  python core/assets/neon_put.py add <파일…> --app <앱> --title <설명> [--where <쓰는 곳>]
      --where가 있으면 적용한 그림: 드라이브 파일의 지문이 같은 것을 확인한 뒤 원본을 휴지통으로.
      --where가 없으면 후보: 올리기만 하고 지우지 않는다.
  python core/assets/neon_put.py use <파일…> --where <쓰는 곳>    올려 둔 후보를 앱에 썼을 때
  python core/assets/neon_put.py sweep     기다리던 것을 마저 확인(집 PC 일꾼이 30분마다)
  python core/assets/neon_put.py list      무엇을 어디로 옮기고 지웠는지

지우지 않는 것: 구글이 만든 표시가 없는 그림, git 저장소 안의 그림, 드라이브에서 지문이 확인되지 않은 그림.
드라이브 앱이 없는 PC에서는 아무것도 하지 않는다. 장부는 seoks-hq/neon-images.json(이 컴퓨터에만)."""
import argparse, contextlib, datetime as dt, glob, hashlib, json, os, re, shutil, sqlite3, subprocess, sys, time

KST = dt.timezone(dt.timedelta(hours=9))
HOME = os.path.expanduser('~')
LEDGER = os.path.join(HOME, 'seoks-hq', 'neon-images.json')
BRAIN = os.path.join(HOME, '.gemini', 'antigravity-cli', 'brain')
MARKS = (b'Google C2PA', b'Google Generative AI', b'Made with Google AI')
SHELF = os.path.join('AI', '공용 자료실', '그림', '제미나이')


def now():
    return dt.datetime.now(KST)


def read(p):
    with open(p, 'rb') as f:
        return f.read()


def md5(p):
    return hashlib.md5(read(p)).hexdigest()


def by_google(p):
    b = read(p)
    return any(m in b for m in MARKS)


def in_repo(p):
    d = os.path.dirname(os.path.abspath(p))
    while True:
        if os.path.exists(os.path.join(d, '.git')):
            return True
        if os.path.dirname(d) == d:
            return False
        d = os.path.dirname(d)


def shelf():
    """드라이브 앱이 붙인 자리의 `그림/제미나이`. 없으면 None."""
    for c in 'GHIJKLMNOPQRSTUVWXYZDEF':
        for my in ('내 드라이브', 'My Drive'):
            root = f'{c}:\\{my}'
            if os.path.isdir(os.path.join(root, 'AI', '공용 자료실')):
                return os.path.join(root, SHELF)
    return None


def cloud_id(name, digest, size):
    """드라이브 앱의 장부에서 구름에 다 올라간 파일을 찾는다. 이름, 크기, 지문이 모두 같아야 id를 준다."""
    base = os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Google', 'DriveFS')
    for db in glob.glob(os.path.join(base, '*', 'metadata_sqlite_db')):
        uri = 'file:' + db.replace('\\', '/') + '?mode=ro'
        with contextlib.closing(sqlite3.connect(uri, uri=True, timeout=10)) as c:
            c.text_factory = bytes
            for i, proto, n in c.execute('select id, proto, file_size from items where local_title=? and is_tombstone=0 and trashed=0', (name,)):
                i = i.decode()
                if n == size and digest.encode() in (proto or b'') and re.fullmatch(r'[\w-]{25,}', i) and not i.startswith('local'):
                    return i
    return None


def trash(p):
    """휴지통으로. 석스님이 휴지통을 비우기 전에는 되살릴 수 있다."""
    env = dict(os.environ, NEON_P=os.path.abspath(p))
    subprocess.run(['powershell.exe', '-NoProfile', '-Command', "Add-Type -AssemblyName Microsoft.VisualBasic; "
                    "[Microsoft.VisualBasic.FileIO.FileSystem]::DeleteFile($env:NEON_P,'OnlyErrorDialogs','SendToRecycleBin')"],
                   env=env, check=True, capture_output=True, timeout=60, creationflags=0x08000000 if os.name == 'nt' else 0)


def load():
    try:
        with open(LEDGER, encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return []


def save(rows):
    os.makedirs(os.path.dirname(LEDGER), exist_ok=True)
    with open(LEDGER + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)
    os.replace(LEDGER + '.tmp', LEDGER)


def copies(row):
    """지울 자리: 맡긴 파일과, 네온 작업 폴더에 남은 똑같은 그림."""
    out = [p for p in row['from'] if os.path.isfile(p)]
    for p in glob.glob(os.path.join(BRAIN, '*', '*.*')):
        if p not in out and os.path.getsize(p) == row['size'] and md5(p) == row['md5']:
            out.append(p)
    return out


def finish(row):
    """구름의 지문을 확인하고, 적용한 그림이면 원본을 치운다. 바뀐 것이 있으면 True."""
    old = json.dumps(row)
    row['id'] = cloud_id(row['name'], row['md5'], row['size'])   # 지우기 직전에 매번 다시 본다
    if row['id'] and row.get('where'):
        kept = []
        for p in copies(row):
            if in_repo(p):
                kept.append(p + ' (저장소 안)')
            elif md5(p) != row['md5']:
                kept.append(p + ' (내용이 바뀜)')
            else:
                try:
                    trash(p)
                except (OSError, subprocess.SubprocessError):
                    pass
                if os.path.exists(p):
                    kept.append(p + ' (못 지움)')
                else:
                    row['gone'].append({'path': p, 'at': now().isoformat(timespec='seconds')})
        row['kept'] = kept
        row['done'] = not any(k.endswith('(못 지움)') for k in kept)
    return json.dumps(row) != old


def sheet_line(row):
    """목록 시트 A~P. 모델, 프롬프트, 용도, 태그는 그린 쪽이 채운다."""
    return [f"drive:{row['id']}", '그림', '제미나이', row['model'], row['made'], row['app'], row['title'], row['prompt'],
            f"https://drive.google.com/file/d/{row['id']}/view", f"그림/제미나이/{row['app']}/{row['name']}", row.get('where') or '', '가족만',
            '' if row.get('where') else '후보', row['use'], row['tags'], row['spec']]


def add(a, rows):
    top = shelf()
    if not top:
        print('이 컴퓨터에는 구글 드라이브 앱이 없어 올리지 못했다. 그림은 그대로 둔다.')
        return []
    out = []
    for n, p in enumerate(a.files, 1):
        p = os.path.abspath(p)
        if not by_google(p):
            print(f'건너뜀(구글이 만든 표시가 없음): {p}')
            continue
        digest, size = md5(p), os.path.getsize(p)
        row = next((r for r in rows if r['md5'] == digest), None)
        if not row:
            made = dt.datetime.fromtimestamp(os.path.getmtime(p), KST)
            safe = re.sub(r'[\\/:*?"<>|\s]+', '-', a.title).strip('-')
            stem = f"{made:%Y%m%d}_{a.app}_{safe}" + (f'-{n}' if len(a.files) > 1 else '')
            ext, k = os.path.splitext(p)[1].lower(), 1
            os.makedirs(os.path.join(top, a.app), exist_ok=True)
            dst = os.path.join(top, a.app, stem + ext)
            while os.path.exists(dst) and md5(dst) != digest:
                k += 1
                dst = os.path.join(top, a.app, f'{stem}_{k}{ext}')
            if not os.path.exists(dst):
                shutil.copyfile(p, dst)
            row = {'name': os.path.basename(dst), 'app': a.app, 'title': a.title, 'made': f'{made:%Y-%m-%d}', 'md5': digest, 'size': size,
                   'model': a.model, 'prompt': a.prompt, 'use': a.use, 'tags': a.tags, 'spec': a.spec, 'from': [], 'gone': [], 'id': None}
            rows.append(row)
        if p not in row['from']:
            row['from'].append(p)
        if a.where:
            row.update(where=a.where, done=False)
        out.append(row)
        save(rows)
    return out


def use(a, rows):
    out = []
    for p in a.files:
        row = next((r for r in rows if r['md5'] == md5(p)), None)
        if not row:
            print(f'올린 적이 없는 그림이라 add로 올려야 한다: {p}')
            continue
        if os.path.abspath(p) not in row['from']:
            row['from'].append(os.path.abspath(p))
        row.update(where=a.where, done=False)
        out.append(row)
    return out


def wait(rows, mine, secs):
    end = time.time() + secs
    while True:
        for r in mine:
            if not r['id'] or (r.get('where') and not r.get('done')):
                finish(r)
        save(rows)
        if all(r['id'] for r in mine) or time.time() > end:
            return
        time.sleep(5)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=['add', 'use', 'sweep', 'list'])
    ap.add_argument('files', nargs='*')
    for k in ('app', 'title', 'where', 'model', 'prompt', 'use', 'tags', 'spec'):
        ap.add_argument('--' + k, default='')
    ap.add_argument('--wait', type=int, default=50, help='드라이브에 다 올라갈 때까지 기다릴 초')
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    rows = load()
    if a.cmd == 'list':
        for r in rows:
            print(f"{r['name']} | {'적용' if r.get('where') else '후보'} | 드라이브 {r['id'] or '확인 전'} | 지운 것 {[g['path'] for g in r['gone']]} | 둔 것 {r.get('kept', [])}")
        return 0
    if a.cmd == 'sweep':
        if any([finish(r) for r in rows if not r['id'] or (r.get('where') and not r.get('done'))]):
            save(rows)
        left = sum(1 for r in rows if not r['id'] or (r.get('where') and not r.get('done')))
        print(f"올린 그림 {len(rows)}장, 확인을 기다리는 것 {left}장")
        return 0
    if a.cmd == 'add' and not (a.app and a.title):
        ap.error('add에는 --app과 --title이 있어야 한다')
    if a.cmd == 'use' and not a.where:
        ap.error('use에는 --where가 있어야 한다')
    mine = (add if a.cmd == 'add' else use)(a, rows)
    wait(rows, mine, a.wait)
    for r in mine:
        print(f"{r['name']}: " + (f"드라이브에서 같은 파일을 확인함, 지운 것 {len(r['gone'])}개" if r['id'] else '아직 올라가는 중. 일꾼이 마저 확인한다'))
        for k in r.get('kept', []):
            print('  둠: ' + k)
    ready = [sheet_line(r) for r in mine if r['id']]
    if ready:
        print('목록 시트에 append_values로 넣을 줄:\n' + json.dumps(ready, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
