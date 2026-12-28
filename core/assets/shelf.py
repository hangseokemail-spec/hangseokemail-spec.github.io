#!/usr/bin/env python3
"""공용 자료실 채우기 — 힉스필드·수노로 만든 것을 목록 시트에 적고 원본을 드라이브로 (2026-12-28).

석스님 12/25 "하나하나 만드는 모든 이미지, 동작, 캐릭터 시트 음악 다 모아놓고 정리하라고 전해".
전에는 주문서 실행기의 21:17 끝 단계였는데, 토큰 한도 때문에 거의 매번 미뤄지다가 B로 넘어가며 지시문에서 빠져 12/12에 멈췄다.
그래서 Claude는 '무엇이 새로 생겼나'만 비공개 장부에 남기고, 줄 만들기와 내려받기는 서버가 한다.

  Claude(「자료실 줍기」 예약, 힉스필드·수노 연결이 있는 세션)
    python3 core/assets/shelf.py make --ledger ../seoks-ledger --hf <show_generations 결과 파일>... [--suno <줄 파일>]
      수노 줄: 날짜(YYYY-MM-DD)|앱|제목(한국어)|만든 시각(created_at)|번호   — 한 곡에 한 줄
  서버(작업 asset-shelf)
    python3 core/assets/shelf.py run --ledger DIR --hub . [--minutes 20]

    python3 core/assets/shelf.py idle --ledger DIR        # 0 = 할 일 없음

장부 seoks-ledger assets/: in/<날짜시각>.json(적을 줄) · cursor.json(어디까지 봤나, 마지막으로 본 시각) · state.json(서버가 한 일)
드라이브는 core/reports/drive.py의 연결(rclone seoks-drive:)을 쓴다. 지우는 명령은 쓰지 않는다.
서버 로그인으로는 목록 시트에 바로 못 쓴다. 서버는 「공용 자료실 서버 목록」 시트(id는 state.json의 sheet)를 새로 쓰고,
「자료실 줍기」가 시트 연결의 탭 복사로 목록에 옮긴다(README 2절 3번).
수노 원본은 내려받기 횟수가 드는 일이라 여기서 받지 않는다(README 4절).
"""
import argparse
import csv
import datetime as dt
import glob
import html
import io
import json
import os
import re
import sys
import tempfile
import time
import urllib.parse
import urllib.request
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'reports'))
import drive as D  # noqa: E402

KST = dt.timezone(dt.timedelta(hours=9))
SHEET = '1ID8gp-UO8RkPzj2PT2TNksG3lPCBx4DLswQPFoY5sUk'
ROOT_ID = '1f-FdVSNoL_HEDMih6ESdZNPUZ9dltk_y'          # 드라이브 AI/공용 자료실
HOST = 'd8j0ntlcm91z4.cloudfront.net'                  # 힉스필드 원본 주소. 다른 주소는 받지 않는다
COLS = ('no', 'kind', 'tool', 'model', 'date', 'app', 'title', 'prompt', 'url', 'place', 'used', 'public', 'memo', 'use', 'tags', 'spec')
MAX_MB, DISK_MAX, DRIVE_MIN_GB, TRIES, LATE_H = 300, 68, 20, 3, 36
TRIAL = 5                                              # 맨 처음 회차는 몇 개만 하고 멈춘다. 다음 회차부터 나머지

# 프롬프트 맨 앞에 [앱 이름]이 없을 때 짐작하는 낱말
SAME = {'gugu81': '구구단 새 게임', '우르릉': '우르릉 사냥단', '칠교': 'chilgyo'}
RULES = [
    ('단골집', r'book cover background|film poster background|warm oak wood panel'),
    ('구구단 새 게임', r'popcorn|corn kernel|ray gun nozzle|vertical phone game screen|playground concrete'),
    ('독서기록장', r'picture.book|handmade characters photographed|technique of the heart and sun'),
    ('Nova', r'\bJiu\b'),
    ('꼬옥! 이불공방', r'plush|fabric|\bfelt\b|yarn|\bwool\b|sewing|cotton stuffing|lantern tiles|pillow|\bcloth\b|puzzle: kalimba|puzzle game about'
                 r'|frost goblin|cheerful puzzle|victory fanfare|scissors|steam iron|ice cracking|wooden toy button|winter wind|golden thread|ridge line'),
    ('비행기', r'folded.paper|faceted|shoot-em-up|shooter|pilot|flying squirrel|origami'),
    ('비트 팡팡', r'rhythm-game|same coral, shells|same snow-laden|same camp, flowers'),
    ('명화 탐정', r'museum'),
    ('우르릉 사냥단', r'3D action|action RPG|original game (hero|boss)|small game monster|acorn|badger|three heroes|folktale|painted toy style'
                r'|owl character|A-pose|hand-painted stylized game|mountain cou|boy on the rope|the boy|\bhood\b|this character sheet'
                r'|this creature|friend village|this same character|this same creature|same girl, same palette|first picture|framing, body|eyebrows'),
    ('구구탑', r'tower climbing|family adventure game'),
    ('chilgyo', r"children's puzzle game"),
    ('표지', r'magazine|book-cover illustration|burgundy|cash register|miniature|napkin|\blinen\b|registers|front row of people|editorial'
           r'|this illustration|same illustration|this scene|this exact machine|this exact scene|tabletop still lifes'),
]
KINDS = [
    ('캐릭터 시트', r'model sheet|turnaround|character sheet|creature sheet|line-up|pose sheet', '캐릭터 시트'),
    ('동작', r'sprite sheet', '동작 그림판'),
    ('아이콘·UI', r'\bicons?\b', '아이콘 그림판'),
    ('배경', r'background|texture|interior|wall inside|museum wall', '배경 그림'),
    ('표지', r'cover|poster|key art|key visual|title scene|title screen', '표지·대표 그림'),
    ('몬스터·적', r'monster|enemy|\bboss\b', '몬스터 그림'),
    ('아이템·소품', r'\bprop\b|items|object|bouquet|picture frame', '소품 그림'),
    ('삽화', r'screen|scene|screenshot|gameplay', '게임 장면 그림'),
    ('캐릭터', r'character|hero|\bboy\b|\bgirl\b|figure', '캐릭터 그림'),
]
UUID = re.compile(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}')


def now():
    return dt.datetime.now(KST)


def load(p, default):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def save(p, obj):
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    with open(p + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=0)
    os.replace(p + '.tmp', p)


# ── 줄 만들기(Claude 쪽) ─────────────────────────────────────────────────
def guess_app(item, every, depth=0):
    """(앱, 메모). 프롬프트 맨 앞 [앱] → 낱말 → 바탕이 된 그림의 앱."""
    params = item.get('params') or {}
    prompt = params.get('prompt') or ''
    m = re.match(r'\s*\[([^\]]+)\]', prompt)
    if m:
        return SAME.get(m[1], m[1]), ''
    for name, pat in RULES:
        if re.search(pat, prompt, re.I):
            return name, '앱은 프롬프트로 짐작'
    if depth < 6:
        for uid in UUID.findall(json.dumps(params)):
            if uid in every and uid != item['id']:
                app, _ = guess_app(every[uid], every, depth + 1)
                if app:
                    return app, '앱은 바탕 그림으로 짐작'
    return '', ''


def guess_kind(item):
    kind, model = item.get('type'), item.get('model') or ''
    prompt = (item.get('params') or {}).get('prompt') or ''
    if kind == '3d':
        return ('3D', '동작', '움직임용 뼈대를 넣은 3D 모델') if 'rigging' in model else ('3D', '캐릭터', '그림에서 뽑은 3D 모델')
    if kind == 'video':
        return '영상', '컷신', '영상'
    if kind == 'audio':
        if 'music' in model:
            return '음악', '배경음', '배경음악'
        return ('효과음', '효과음', '효과음') if 'sfx' in model or 'sound' in model else ('목소리', '목소리', '목소리')
    if 'background_remover' in model:
        return '그림', '캐릭터', '배경을 지운 그림'
    for use, pat, name in KINDS:
        if re.search(pat, prompt, re.I):
            return '그림', use, name
    return '그림', '삽화', '그림'


def hf_row(item, every):
    p, res = item.get('params') or {}, item.get('results') or {}
    t = dt.datetime.fromtimestamp(item['createdAt'], KST)
    app, memo = guess_app(item, every)
    kind, use, name = guess_kind(item)
    sec = res.get('durationSec')
    spec = f'{round(sec)}초' if sec else '·'.join(str(x) for x in (p.get('aspect_ratio'), p.get('width')) if x)
    if p.get('background') == 'transparent' or 'background_remover' in (item.get('model') or ''):
        spec = (spec + '·투명').strip('·')
    prompt = re.sub(r'\s+', ' ', re.sub(r'^\s*\[[^\]]+\]\s*', '', p.get('prompt') or ''))[:300]
    return {'no': 'hf:' + item['id'], 'kind': kind, 'tool': '힉스필드', 'model': item.get('model') or '', 'date': f'{t:%Y-%m-%d}',
            'app': app or '팀 확인 필요', 'title': f"{'' if app == '표지' else app} {name} ({t:%m/%d %H:%M})".strip(), 'prompt': prompt, 'url': res.get('rawUrl') or '',
            'public': '가족만', 'memo': ' · '.join(x for x in ('자동으로 채운 줄', memo) if x), 'use': use, 'tags': '', 'spec': spec}


def suno_row(line):
    date, app, title, at, uid = [x.strip() for x in line.split('|')]
    if not UUID.fullmatch(uid) or not re.fullmatch(r'\d{4}-\d\d-\d\d', date):
        raise ValueError('수노 줄 모양이 다름: ' + line[:80])
    return at, {'no': 'suno:' + uid, 'kind': '음악', 'tool': '수노', 'model': '', 'date': date, 'app': SAME.get(app, app) or '팀 확인 필요',
                'title': title, 'prompt': '', 'url': 'https://suno.com/song/' + uid, 'public': '가족만',
                'memo': '자동으로 채운 줄 · 원본 올려야 함', 'use': '배경음', 'tags': '', 'spec': ''}


def cmd_make(a):
    base = os.path.join(a.ledger, 'assets')
    cur = load(os.path.join(base, 'cursor.json'), {})
    old = {r['no'] for p in glob.glob(os.path.join(base, 'in', '*.json')) for r in load(p, [])}
    every = {}
    for p in a.hf or []:
        with open(p, encoding='utf-8') as f:
            every.update({i['id']: i for i in json.load(f)['items']})
    rows, wait = [], []
    for i in sorted(every.values(), key=lambda i: i['createdAt']):
        if i.get('status', 'completed') == 'completed':
            rows.append(hf_row(i, every))
            cur['hf'] = max(cur.get('hf') or 0, i['createdAt'])
        elif i.get('status') not in ('failed', 'nsfw', 'canceled', 'cancelled'):
            wait.append(i['createdAt'])
    if wait:                                            # 아직 만드는 중인 것이 있으면 그 앞까지만 봤다고 적는다
        cur['hf'] = min(cur.get('hf') or wait[0], min(wait) - 1)
    for p in a.suno or []:
        for line in open(p, encoding='utf-8'):
            if line.strip():
                at, r = suno_row(line)
                rows.append(r)
                cur['suno'] = max(cur.get('suno') or '', at)
    rows = [r for r in {r['no']: r for r in rows}.values() if r['no'] not in old]
    if rows:
        save(os.path.join(base, 'in', f'{now():%Y%m%d-%H%M%S}.json'), rows)
    cur['seen_at'] = now().isoformat(timespec='seconds')
    save(os.path.join(base, 'cursor.json'), cur)
    count = {}
    for r in rows:
        count[r['app']] = count.get(r['app'], 0) + 1
    print(f'새 줄 {len(rows)}개', json.dumps(count, ensure_ascii=False))


# ── 시트와 드라이브(서버 쪽) ────────────────────────────────────────────────
def api(url, method='GET', body=None, ctype=None):
    """드라이브 API. 서버의 rclone 로그인으로는 시트 API가 막혀 있어(403, 2026-12-28 확인) 읽기는 내보내기로, 쓰기는 따로 둔 시트로 한다."""
    req = urllib.request.Request('https://www.googleapis.com/' + url, method=method, data=body,
                                 headers={'Authorization': 'Bearer ' + (D._access_token() or ''), **({'Content-Type': ctype} if ctype else {})})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def read_list():
    """목록 시트의 첫 탭을 글자 그대로."""
    text = api(f'drive/v3/files/{SHEET}/export?mimeType=text/csv').decode('utf-8-sig')
    rows = [r + [''] * (16 - len(r)) for r in csv.reader(io.StringIO(text))]
    if not rows or rows[0][0] != '번호':
        raise RuntimeError('목록 시트 머리줄이 다름 — 손대지 않음')
    return rows


def xlsx(rows):
    """모든 칸이 글자인 엑셀 파일. 프롬프트가 수식으로, 3:4가 시각으로 바뀌지 않게 직접 쓴다."""
    def cell(v):
        v = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]', '', str(v))
        return f'<c t="inlineStr"><is><t xml:space="preserve">{html.escape(v)}</t></is></c>' if v else '<c/>'
    ns = 'http://schemas.openxmlformats.org/'
    head = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    parts = {
        '[Content_Types].xml': f'<Types xmlns="{ns}package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                               '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
                               '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>',
        '_rels/.rels': f'<Relationships xmlns="{ns}package/2006/relationships"><Relationship Id="r1" Type="{ns}officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>',
        'xl/workbook.xml': f'<workbook xmlns="{ns}spreadsheetml/2006/main" xmlns:r="{ns}officeDocument/2006/relationships"><sheets><sheet name="서버" sheetId="1" r:id="r1"/></sheets></workbook>',
        'xl/_rels/workbook.xml.rels': f'<Relationships xmlns="{ns}package/2006/relationships"><Relationship Id="r1" Type="{ns}officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>',
        'xl/worksheets/sheet1.xml': f'<worksheet xmlns="{ns}spreadsheetml/2006/main"><sheetData>'
                                    + ''.join('<row>' + ''.join(map(cell, r)) + '</row>' for r in rows) + '</sheetData></worksheet>'}
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
        for n, x in parts.items():
            z.writestr(n, head + x)
    return buf.getvalue()


def publish(st, rows):
    """서버만 쓰는 시트 「공용 자료실 서버 목록」을 통째로 새로 쓴다(첫 번에 만들고 id는 state에)."""
    kind = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    if not st.get('sheet'):
        meta = json.dumps({'name': '공용 자료실 서버 목록', 'mimeType': 'application/vnd.google-apps.spreadsheet', 'parents': [ROOT_ID]}).encode()
        b = b'shelf-part'
        body = (b'--' + b + b'\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n' + meta + b'\r\n--' + b
                + b'\r\nContent-Type: ' + kind.encode() + b'\r\n\r\n' + xlsx(rows) + b'\r\n--' + b + b'--')
        st['sheet'] = json.loads(api('upload/drive/v3/files?uploadType=multipart&fields=id', 'POST', body, 'multipart/related; boundary=shelf-part'))['id']
    else:
        api(f"upload/drive/v3/files/{st['sheet']}?uploadType=media&fields=id", 'PATCH', xlsx(rows), kind)


def wants_file(r):
    """원본이 아직 드라이브에 없는 힉스필드 줄인가(미리보기판이나 앱 저장소 사본만 있는 줄도 포함)."""
    return (r[0].startswith('hf:') and r[8].startswith(f'https://{HOST}/')
            and (not r[9].strip() or r[9].startswith(('미리보기', '저장소', '(원본은'))))


def clean(s):
    return re.sub(r'[\\/:*?"<>|\r\n\t]+', ' ', s).strip(' .')[:40] or '팀 확인 필요'


def target(r):
    app, kind = clean(r[5]), r[1]
    ext = os.path.splitext(urllib.parse.urlparse(r[8]).path)[1].lower() or '.bin'
    folder = {'음악': '음악/힉스필드', '효과음': '목소리·효과음', '목소리': '목소리·효과음', '목소리·효과음': '목소리·효과음', '영상': '영상'}.get(kind, '그림/힉스필드')
    made = re.search(r'/hf_(\d{8})_', r[8])
    return f"{folder}/{app}/{'3D/' if kind == '3D' else ''}{made[1] if made else 'hf'}_{app}_{r[0][3:11]}{ext}"


def order(r):
    """앱에서 쓰는 것 → 팀이 고른 것 → 후보와 옛것."""
    return (0 if r[10].strip() else 1, 1 if '후보' in r[12] else 0)


def disk_pct():
    s = os.statvfs(tempfile.gettempdir())
    return 100 * (1 - s.f_bavail / s.f_blocks)


def drive_free_gb():
    r = D.rclone(['about', '@R:', '--json'], box=False, timeout=120)
    free = json.loads(r.stdout or '{}').get('free') if r.returncode == 0 else None
    return None if free is None else free / 1e9


def fetch(url, path):
    if urllib.parse.urlparse(url).netloc != HOST:
        raise ValueError('모르는 주소')
    n = 0
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'asset-shelf'}), timeout=60) as r, open(path, 'wb') as f:
        want = int(r.headers.get('Content-Length') or 0)
        for b in iter(lambda: r.read(1 << 18), b''):
            n += len(b)
            if n > MAX_MB << 20:
                raise ValueError(f'{MAX_MB}MB 넘음')
            f.write(b)
    if not n or (want and n != want):
        raise ValueError('덜 받음')
    return n


def put(path, dest):
    D.BOX_ID = ROOT_ID
    r = D.rclone(['copyto', path, '@R:' + dest], timeout=600)     # rclone이 올린 뒤 해시를 맞춰 본다
    if r.returncode != 0:
        raise RuntimeError(D.err(r))
    got = D.rclone(['size', '@R:' + dest, '--json'], timeout=120)  # 드라이브에 정말 있는지 다시 본 뒤에만 서버 것을 치운다
    if got.returncode != 0 or json.loads(got.stdout or '{}').get('bytes') != os.path.getsize(path):
        raise RuntimeError('드라이브에서 크기가 다름')


def hours(at):
    return (now() - dt.datetime.fromisoformat(at)).total_seconds() / 3600 if at else 999


def late_letter(hub, cur, st):
    """줍기가 LATE_H시간 넘게 없으면 전략실에 급한 편지. 하루 한 장."""
    seen = cur.get('seen_at')
    age = hours(seen)
    today = f'{now():%Y-%m-%d}'
    if age <= LATE_H or st.get('late_letter') == today:
        return False
    p = os.path.join(hub, 'core', 'signal', 'hq', 'inbox', f'{now():%Y%m%d-%H%M}-자료실-줍기-멈춤.md')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        f.write(f'# 공용 자료실에 새로 만든 그림과 음악이 {int(age)}시간째 들어오지 않습니다\n\n- 보낸 곳: 서버 asset-shelf\n- 받는 곳: hq\n- 급함: 즉시\n'
                f'- 할 일: 계정 A 예약 「자료실 줍기」의 마지막 실행을 보고, 꺼졌거나 실패했으면 고친 뒤 한 번 돌린다. 마지막으로 본 때 {seen or "없음"}.\n'
                '- 읽을 파일: core/assets/README.md 2절, core/assets/shelf.py\n- 마감: 없음\n- 회신 받을 곳: core/orders/replies/\n')
    st['late_letter'] = today
    return True


def cmd_idle(a):
    """할 일이 없으면 0(건너뜀). 팀이 시트에 직접 적은 줄도 받아야 하므로 열두 시간에 한 번은 돈다."""
    base = os.path.join(a.ledger, 'assets')
    cur, st = load(os.path.join(base, 'cursor.json'), {}), load(os.path.join(base, 'state.json'), {})
    new = {os.path.basename(p) for p in glob.glob(os.path.join(base, 'in', '*.json'))} - set(st.get('done', []))
    busy = new or st.get('error') or not st.get('trial_at') or (st.get('left') and not st.get('stop')) or hours(st.get('at')) > 12
    late = hours(cur.get('seen_at')) > LATE_H and st.get('late_letter') != f'{now():%Y-%m-%d}'
    sys.exit(1 if busy or late else 0)


def cmd_run(a):
    base = os.path.join(a.ledger, 'assets')
    cur, st = load(os.path.join(base, 'cursor.json'), {}), load(os.path.join(base, 'state.json'), {})
    st.setdefault('fail', {})
    placed = st.setdefault('placed', {})                 # 드라이브에 올렸지만 목록 시트에는 아직 안 적힌 것 {번호: 위치}
    end = time.time() + a.minutes * 60
    trial = not st.get('trial_at')
    late_letter(a.hub, cur, st)
    try:
        rows = read_list()[1:]
        have = {r[0]: r for r in rows}
        files = sorted(glob.glob(os.path.join(base, 'in', '*.json')))
        new = {r['no']: [str(r.get(c, '')) for c in COLS] for p in files for r in load(p, []) if r['no'] not in have}
        st['done'] = [os.path.basename(p) for p in files]
        for no in [n for n in placed if n in have and placed[n] in have[n][9]]:
            del placed[no]
        todo = sorted((r for r in rows + list(new.values())
                       if wants_file(r) and r[0] not in placed and st['fail'].get(r[0], {}).get('n', 0) < TRIES), key=order)
        free, stop, ups, size = drive_free_gb() if todo else None, '', set(), 0
        if free is not None and free < DRIVE_MIN_GB:
            stop = f'드라이브 남은 자리 {free:.0f}GB'
        with tempfile.TemporaryDirectory() as tmp:
            for r in todo:
                if stop or time.time() > end or (trial and len(ups) >= TRIAL):
                    break
                if disk_pct() >= DISK_MAX:
                    stop = f'서버 디스크 {DISK_MAX}%'
                    break
                path, dest = os.path.join(tmp, 'one'), target(r)
                try:
                    size += fetch(r[8], path)
                    put(path, dest)
                    placed[r[0]] = dest
                    ups.add(r[0])
                    st['fail'].pop(r[0], None)
                except Exception as e:                   # 하나가 안 되면 적어 두고 다음 것
                    f = st['fail'].setdefault(r[0], {'n': 0})
                    f.update(n=f['n'] + 1, why=str(e)[:160])
                finally:
                    if os.path.exists(path):
                        os.remove(path)
        for no, r in new.items():
            r[9] = placed.get(no, '')
        # A~P = 목록에 더할 줄, R·S = 이미 있는 줄의 번호와 '드라이브 위치' 칸에 적을 글
        old = [(n, d + (' · ' + have[n][9].strip() if have[n][9].strip() else '')) for n, d in placed.items() if n in have]
        add = list(new.values())
        table = [(add[k] if k < len(add) else [''] * 16) + [''] + (list(old[k]) if k < len(old) else ['', '']) for k in range(max(len(add), len(old)))]
        publish(st, table or [['']])
        if trial and not st['fail'] and ups:
            st['trial_at'] = now().isoformat(timespec='seconds')
        st.update(at=now().isoformat(timespec='seconds'), up=len(ups), mb=round(size / 1e6), rows_to_add=len(add), places_to_add=len(old),
                  left=sum(r[0] not in ups and st['fail'].get(r[0], {}).get('n', 0) < TRIES for r in todo), stop=stop, error='',
                  given_up=sum(f['n'] >= TRIES for f in st['fail'].values()), drive_free_gb=free and round(free))
    except Exception as e:
        st.update(at=now().isoformat(timespec='seconds'), error=str(e)[:200])
        raise
    finally:
        save(os.path.join(base, 'state.json'), st)
    print(f"올림 {len(ups)}개 {st['mb']}MB, 남음 {st['left']}개 {stop}")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('make')
    p.add_argument('--ledger', required=True)
    p.add_argument('--hf', nargs='*')
    p.add_argument('--suno', nargs='*')
    p.set_defaults(fn=cmd_make)
    p = sub.add_parser('run')
    p.add_argument('--ledger', required=True)
    p.add_argument('--hub', default='.')
    p.add_argument('--minutes', type=float, default=20)
    p.set_defaults(fn=cmd_run)
    p = sub.add_parser('idle')
    p.add_argument('--ledger', required=True)
    p.set_defaults(fn=cmd_idle)
    a = ap.parse_args()
    a.fn(a)


if __name__ == '__main__':
    main()
