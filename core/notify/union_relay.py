#!/usr/bin/env python3
"""연합 작전 중계 — 연합 모임 장부(구글 시트) '대화' 탭의 새 줄을 텔레그램 「연합 작전 중계」 방으로 (2026-12-13).

석스님 12/13 08:36 "너희들끼리의 일처리 과정을 너가 텔레그램에 공유해줄 수도 있나? 이건 너가 무슨 역할을 맡든 상관없이?"
       08:46 "보낼 수 있는 곳으로.. 너가 알아서.. 지금 연합 작전 중계 채널 새로 만들고 봇 넣어놨는데 작동하는지도 체크해봐"
누가 대장이든 상관없이 서버가 돈다(에이전트가 대화 탭에 쓰기만 하면 올라감).

  python3 union_relay.py find  --nd <news-data 체크아웃> --state <실행기 state> --out <장부 보고 json>
      석스님 텔레그램 세션(Paper와 같은 news-data config/tg_session.enc, 읽기만)으로 대화 목록에서 '중계'가 든 방을 찾아
      Bot API용 번호를 얻고, 봇이 그 방에 있는지 확인한 뒤 시험 한 줄을 봇으로 보낸다. 번호는 서버 state에만.
      getUpdates는 쓰지 않는다 — 서버 텔레그램 봇(seoks-agent)이 늘 받고 있어 부딪히면 그 봇이 멈출 수 있다.
  python3 union_relay.py idle  --state <state>      보낼 것이 없으면 0(실행기 skip_if, 기록 없이 건너뜀)
  python3 union_relay.py run   --state <state> --out <장부 상태 json>
      막힘·끝남은 바로, 나머지(지시·질문·공지·출석 등)는 30분마다 묶어서. 보낸 줄은 state에 표시해 다시 안 보냄.
      키·비밀번호·계좌·보유 종목으로 보이는 내용은 가린다.

작업실 지시 흐름·배포 결과도 같은 방으로: union_watch.py(12/20).
글은 plain_say.py가 석스님이 알아보시게 풀어 쓴다(12/24 석스님 "나보라고 만든 거잖아 … 조금 더 친절하고 구체적으로"). AI끼리 쓴 줄을 그대로 올리지 않는다.

  python3 union_relay.py room-idle --ledger .   보낼 답이 없으면 0
  python3 union_relay.py room --state <state> --ledger . --out command/union/room_status.json
      (12/21) 텔레그램 창구·맡은 AI가 쓴 답 seoks-ledger command/union/room_out/*.md를 바로 방으로 보내고 room_out/sent/로 옮긴다.
      첫 줄 '# 제목'은 굵은 머리 대신 '답 · 제목'으로. 3,800자 넘으면 나눠 보냄. 키·비밀번호 꼴은 가림(보유 종목은 비공개 방이라 그대로).
시트 읽기: rclone 원격(seoks-drive:) 토큰으로 ① Sheets API → ② 드라이브 xlsx 내보내기(표준 라이브러리로 풂). 값은 출력하지 않는다.
"""
import argparse, csv, glob, datetime as dt, hashlib, io, json, os, re, subprocess, sys, time, urllib.parse, urllib.request, zipfile
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
KST = dt.timezone(dt.timedelta(hours=9))
SHEET_ID = os.environ.get('UNION_SHEET_ID', '13Hq0vwWtvsoqsFElVA7ZoOoLzJBCp65gxJd7wpnpCOQ')   # AI/Seoks App/연합 모임 장부
SHEET_PARENT = os.environ.get('UNION_SHEET_PARENT', '1QpaHWZP7usi1k0UJ9KHiSQ3G-dytPGeM')   # 마지막 대비용(폴더 경로). 12/13 09:19 「AI/연합 모임」으로 옮김
XLSX_MIME = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
READ_RETRY_MIN = 10                    # 읽기 실패 뒤 다시 시도하는 간격(분)
SHEET_FILE = '연합 모임 장부'
TAB = '대화'
ROOM_WORDS = ('중계',)               # 방 제목에 이 말이 들어 있으면 후보(석스님이 만든 「연합 작전 중계」)
URGENT = ('막힘', '끝남')             # 바로 보냄
BATCH_MIN = 30
MAX_ROW_CHARS = 600
MAX_MSG = 3800
TEST_LINE = '연합 작전 중계 연결 시험'


def now():
    return dt.datetime.now(KST)


# ── 텔레그램 Bot API (sendMessage·getMe·getChat·getChatMember만 — getUpdates 안 씀) ──
def bot(method, **params):
    tok = (os.environ.get('TELEGRAM_BOT_TOKEN') or '').strip().strip('"\'')
    if not tok:
        raise RuntimeError('비밀값 TELEGRAM_BOT_TOKEN 없음')
    body = urllib.parse.urlencode({k: v for k, v in params.items() if v is not None}).encode()
    req = urllib.request.Request(f'https://api.telegram.org/bot{tok}/{method}', data=body)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode('utf-8', 'replace'))
    except urllib.error.HTTPError as e:
        try:
            return json.loads(e.read().decode('utf-8', 'replace'))
        except Exception:
            return {'ok': False, 'description': f'HTTP {e.code}'}
    except Exception as e:  # noqa: BLE001
        return {'ok': False, 'description': mask(f'{type(e).__name__}: {e}'.replace(tok, '[가림]'))}


def send(chat_id, text, state=None):
    """보내기. 그룹이 슈퍼그룹으로 바뀌었다는 답이면 새 번호로 한 번 더(state에 고쳐 적음)."""
    r = bot('sendMessage', chat_id=chat_id, text=text[:MAX_MSG], disable_web_page_preview='true')
    mig = ((r.get('parameters') or {}).get('migrate_to_chat_id')) if not r.get('ok') else None
    if mig:
        if state is not None:
            state['chat_id'] = str(mig)
        r = bot('sendMessage', chat_id=mig, text=text[:MAX_MSG], disable_web_page_preview='true')
    return r


def mask(t):
    t = re.sub(r'\d{6,}:[A-Za-z0-9_-]{20,}', '[가림]', t or '')
    return re.sub(r'[A-Za-z0-9_\-]{32,}', '[가림]', t)[:300]


# ── 거르기(키·비밀번호·계좌·보유 종목) ─────────────────────────────────
SECRET_PATS = [
    r'github_pat_[A-Za-z0-9_]{20,}', r'gh[pousr]_[A-Za-z0-9]{20,}', r'sk-[A-Za-z0-9_\-]{16,}', r'AKIA[0-9A-Z]{12,}',
    r'AIza[0-9A-Za-z_\-]{20,}', r'xox[abp]-[A-Za-z0-9\-]{10,}', r'\b\d{6,}:[A-Za-z0-9_-]{20,}\b',
    r'(?i)(bearer|token|api[_ -]?key|secret|password|passwd|pwd)\s*[:=]\s*\S+',
    r'(비밀번호|암호|비번|토큰|키 값|인증 ?코드|OTP)\s*[:=은는]?\s*[A-Za-z0-9!@#$%^&*_\-]{4,}',
    r'[A-Za-z0-9+/_\-]{40,}={0,2}',                                  # 긴 키 꼴(허용 주소는 clean이 먼저 비켜 둠)
    r'\b\d{3,6}-\d{2,6}-\d{4,8}(-\d{1,4})?\b',                       # 계좌 꼴(날짜 2026-12-13은 안 걸림, 전화는 가려도 됨)
    r'(계좌|account)\s*(번호)?\s*[:=]?\s*\d[\d\- ]{7,}',
]
HOLD_PAT = re.compile(r'보유\s*(종목|주식|수량|비중|현황)|평단|평균\s*단가|매수\s*단가|내\s*포트폴리오|포트폴리오\s*(비중|구성)|'
                      r'비중\s*\d+(\.\d+)?\s*%|\d+\s*주\s*(보유|매수|매도)|(보유|매수|매도)\s*\d+\s*주')


SAFE_URL = re.compile(r'https://(?:docs\.google\.com|drive\.google\.com|github\.com/hangseokemail-spec|[a-z0-9-]+\.seoks\.app)/[^\s?#]*')


def clean(text, limit=MAX_ROW_CHARS):
    t = str(text or '')
    if HOLD_PAT.search(t):
        return '보유 종목이나 비중이 들어 있어 이 방에는 적지 않았어요.'
    keep = []

    def hold(m):
        keep.append(m.group(0))
        return f'\x00{len(keep) - 1}\x00'
    t = SAFE_URL.sub(hold, t)
    t = re.sub(r'https?://\S+', lambda m: m.group(0).split('?')[0].split('#')[0], t)   # 다른 주소는 뒤 꼬리(토큰 낄 수 있음) 떼기
    for p in SECRET_PATS:
        t = re.sub(p, '[가림]', t)
    t = re.sub(r'\x00(\d+)\x00', lambda m: keep[int(m.group(1))], t)
    t = t.strip()
    return t if len(t) <= limit else t[:limit - 1] + '…'


# ── 시트 읽기 ─────────────────────────────────────────────────────────
def _drive():
    sys.path.insert(0, os.path.join(HERE, '..', 'reports'))
    import drive as D   # rclone 원격 찾기·토큰(값은 출력 안 함)
    return D


def read_via_api():
    D = _drive()
    tok = D._access_token()
    if not tok:
        raise RuntimeError('rclone 토큰 없음')
    rng = urllib.parse.quote(f"'{TAB}'!A1:G5000")
    req = urllib.request.Request(f'https://sheets.googleapis.com/v4/spreadsheets/{SHEET_ID}/values/{rng}'
                                 '?valueRenderOption=FORMATTED_VALUE', headers={'Authorization': 'Bearer ' + tok})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read()).get('values', [])


def _xlsx_rows(blob, want):
    z = zipfile.ZipFile(io.BytesIO(blob))
    ns = {'m': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main',
          'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
    shared = []
    if 'xl/sharedStrings.xml' in z.namelist():
        for si in ET.fromstring(z.read('xl/sharedStrings.xml')).findall('m:si', ns):
            shared.append(''.join(x.text or '' for x in si.iter('{%s}t' % ns['m'])))
    wb = ET.fromstring(z.read('xl/workbook.xml'))
    rels = ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))
    rmap = {r.get('Id'): r.get('Target') for r in rels}
    target = None
    for s in wb.find('m:sheets', ns):
        if s.get('name') == want:
            target = rmap.get(s.get('{%s}id' % ns['r']))
    if not target:
        raise RuntimeError('xlsx에 대화 탭 없음')
    target = target.lstrip('/')
    target = target if target.startswith('xl/') else 'xl/' + target
    rows = []
    for row in ET.fromstring(z.read(target)).iter('{%s}row' % ns['m']):
        vals = {}
        for c in row.findall('m:c', ns):
            ref = re.match(r'([A-Z]+)', c.get('r', 'A')).group(1)
            col = 0
            for ch in ref:
                col = col * 26 + ord(ch) - 64
            t, v = c.get('t'), c.find('m:v', ns)
            if t == 's' and v is not None:
                val = shared[int(v.text)]
            elif t == 'inlineStr':
                val = ''.join(x.text or '' for x in c.iter('{%s}t' % ns['m']))
            else:
                val = v.text if v is not None else ''
                if col == 1 and re.fullmatch(r'\d{5}(\.\d+)?', val or ''):   # 시각 칸이 날짜 일련번호면
                    d0 = dt.datetime(1899, 12, 30) + dt.timedelta(days=float(val))
                    val = f'{d0:%Y-%m-%d} {d0.hour}:{d0.minute:02d}'
            vals[col] = val
        rows.append([vals.get(i, '') for i in range(1, (max(vals) if vals else 0) + 1)])
    return rows


def read_via_export():
    """드라이브 API로 파일 id 그대로 xlsx 내보내기(석스님 계정 rclone 토큰) — 폴더를 옮겨도 안 끊김."""
    D = _drive()
    tok = D._access_token()
    if not tok:
        raise RuntimeError('rclone 토큰 없음')
    q = urllib.parse.urlencode({'mimeType': XLSX_MIME})
    req = urllib.request.Request(f'https://www.googleapis.com/drive/v3/files/{SHEET_ID}/export?{q}',
                                 headers={'Authorization': 'Bearer ' + tok})
    with urllib.request.urlopen(req, timeout=90) as r:
        blob = r.read()
    if not blob:
        raise RuntimeError('내보내기 빈 응답')
    return _xlsx_rows(blob, TAB)


def read_via_xlsx():
    D = _drive()
    rem, env = D.remote()
    if not rem:
        raise RuntimeError('rclone 원격 없음')
    r = subprocess.run(['rclone', 'cat', f'{rem}{SHEET_FILE}.xlsx', '--drive-root-folder-id', SHEET_PARENT,
                        '--drive-export-formats', 'xlsx', '--timeout', '60s', '--retries', '2'],
                       capture_output=True, timeout=180, env=env)
    if r.returncode != 0 or not r.stdout:
        tail = (r.stderr or b'').decode('utf-8', 'replace').strip().splitlines()
        raise RuntimeError('xlsx 내보내기 실패: ' + mask(tail[-1] if tail else f'rc={r.returncode}'))
    return _xlsx_rows(r.stdout, TAB)


def read_rows():
    errs = []
    for how, fn in (('api', read_via_api), ('export', read_via_export), ('xlsx', read_via_xlsx)):
        try:
            return how, fn()
        except Exception as e:  # noqa: BLE001
            errs.append(f'{how}: {type(e).__name__}: {mask(str(e))[:120]}')
    raise RuntimeError(' | '.join(errs))


def parse(rows):
    """[{n(시트 줄 번호), key, at, op, frm, to, kind, text, link}] — 머리줄 빼고, 빈 줄 빼고."""
    out = []
    for i, r in enumerate(rows[1:], start=2):
        r = (list(r) + [''] * 7)[:7]
        if not any(str(x).strip() for x in r):
            continue
        at, op, frm, to, kind, text, link = (str(x).strip() for x in r)
        # 줄 번호+내용(시각 칸은 빼서 읽는 길(api·xlsx)에 따라 날짜 모양이 달라도 같은 줄로 봄) — 대화 탭은 덧붙이기만
        if link.startswith('텔레그램 #'):   # 석스님이 방에 직접 쓴 말(union_listen이 적은 줄) — 방에 되울리지 않음
            continue
        key = hashlib.sha1('\x1f'.join([str(i), op, frm, to, kind, text]).encode('utf-8')).hexdigest()[:16]
        out.append({'n': i, 'key': key, 'at': at, 'op': op, 'frm': frm, 'to': to, 'kind': kind, 'text': text, 'link': link})
    return out


# ── 상태 ──────────────────────────────────────────────────────────────
def state_path(sd):
    return os.path.join(sd, 'union_relay.json')


def load_state(sd):
    try:
        return json.load(open(state_path(sd), encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def save_state(sd, st):
    os.makedirs(sd, exist_ok=True)
    p = state_path(sd)
    json.dump(st, open(p + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.replace(p + '.tmp', p)


def is_urgent(r):
    k = r['kind'].replace(' ', '')
    return any(u in k for u in URGENT)


def plan(st, rows):
    sent = set(st.get('sent', []))
    new = [r for r in rows if r['key'] not in sent]
    urgent = [r for r in new if is_urgent(r)]
    rest = [r for r in new if not is_urgent(r)]
    last = st.get('last_batch_at')
    due = bool(rest) and (not last or (now() - dt.datetime.fromisoformat(last)).total_seconds() >= BATCH_MIN * 60)
    return urgent, (rest if due else []), len(rest)


def say():
    sys.path.insert(0, HERE)
    import plain_say as S   # noqa: E402
    return S


def row_item(r):
    """장부 한 줄 → plain_say 소식."""
    ok = r['link'] and re.match(r'https://(docs|drive)\.google\.com/|https://github\.com/hangseokemail-spec/', r['link'])
    return {'kind': 'row', 'type': r['kind'], 'by': r['frm'], 'to': r['to'] or '전체', 'project': r['op'], 'text': r['text'], 'link': r['link'] if ok else ''}


def tell(st, items, urgent=False):
    """소식들을 풀어 써서 한 통으로 보낸다. 실패면 이유, 다 보냈으면 ''."""
    S = say()
    items = S.merge([x if isinstance(x, dict) else {'kind': 'raw', 'text': x} for x in items])   # 글로 쌓여 있던 옛 묶음도 받음
    says = S.write(items, clean, st)
    parts = [clean(p, 1500) for p in S.render(says, [i.get('link') for i in items])]
    for msg in chunks(S.title(urgent), parts):
        res = send(st['chat_id'], msg, st)
        if not res.get('ok'):
            return mask(res.get('description', '')) or '보내기 실패'
    return ''


def chunks(header, parts):
    out, cur = [], header
    for p in parts:
        if len(cur) + len(p) + 2 > MAX_MSG:
            out.append(cur)
            cur = header + ' (이어서)'
        cur += '\n\n' + p
    out.append(cur)
    return out


# ── 명령 ──────────────────────────────────────────────────────────────
def cmd_find(a):
    import asyncio
    rep = {'at': now().isoformat(timespec='minutes'), 'job': 'union-relay-find'}

    async def dialogs():
        sys.path.insert(0, os.path.join(a.nd, 'tools'))
        import tg_common
        tg_common.SESSION_PATH = os.path.join(a.nd, 'config', 'tg_session.enc')
        from telethon import TelegramClient, utils
        from telethon.sessions import StringSession
        api_id, api_hash = tg_common.api_credentials()
        client = TelegramClient(StringSession(tg_common.load_session()), api_id, api_hash)
        await client.connect()
        try:
            if not await client.is_user_authorized():
                raise SystemExit('텔레그램 세션 인증 안 됨')
            found = []
            async for d in client.iter_dialogs(limit=400):
                title = d.name or ''
                if any(w in title for w in ROOM_WORDS) and (d.is_group or d.is_channel):
                    e = d.entity
                    found.append({'title': title, 'chat_id': str(utils.get_peer_id(e)),
                                  'type': 'channel' if getattr(e, 'broadcast', False) else ('supergroup' if d.is_channel else 'group'),
                                  'date': (getattr(e, 'date', None) or dt.datetime(2000, 1, 1, tzinfo=dt.timezone.utc)).isoformat()})
            return found
        finally:
            await client.disconnect()

    found = asyncio.run(dialogs())
    rep['candidates'] = [{k: v for k, v in f.items() if k != 'chat_id'} for f in found]
    if not found:
        rep['result'] = "석스님 텔레그램 대화 목록에 '중계'가 든 그룹·채널이 없음"
        return finish_find(a, rep, 1)
    found.sort(key=lambda f: (('연합' in f['title']) and ('작전' in f['title']), f['date']), reverse=True)
    pick = found[0]
    me = bot('getMe')
    if not me.get('ok'):
        rep['result'] = '봇 토큰으로 getMe 실패: ' + mask(me.get('description', ''))
        return finish_find(a, rep, 1)
    rep['bot'] = '@' + (me['result'].get('username') or '?')
    mem = bot('getChatMember', chat_id=pick['chat_id'], user_id=me['result']['id'])
    status = (mem.get('result') or {}).get('status') if mem.get('ok') else None
    can_post = (mem.get('result') or {}).get('can_post_messages')
    rep['room'] = {'title': pick['title'], 'type': pick['type'], 'bot_status': status or ('확인 실패: ' + mask(mem.get('description', ''))),
                   'bot_can_post': can_post}
    st = load_state(a.state)
    st.update({'chat_id': pick['chat_id'], 'title': pick['title'], 'type': pick['type'], 'found_at': rep['at']})
    st.setdefault('sent', [])
    if pick['type'] == 'channel' and status != 'administrator':
        rep['result'] = '채널인데 봇이 관리자가 아님 — 석스님: 채널 설정 → 관리자 → 봇 추가(글 올리기 권한)'
        save_state(a.state, st)
        return finish_find(a, rep, 1)
    r = send(st['chat_id'], f"{TEST_LINE}\n{now():%m/%d %H:%M} 서버에서 보낸 시험 글이에요. 이제 AI들이 무슨 일을 하는지 이 방에서 알려 드려요. "
                            f"일이 막히거나 끝나면 바로, 나머지는 {BATCH_MIN}분마다 모아서 보내요.", st)
    rep['test'] = 'ok' if r.get('ok') else '실패 — ' + mask(r.get('description', ''))
    if r.get('ok'):
        st['test_ok_at'] = rep['at']
        rep['result'] = '시험 글 보냄'
    else:
        rep['result'] = '시험 글 실패'
    save_state(a.state, st)
    return finish_find(a, rep, 0 if r.get('ok') else 1)


def finish_find(a, rep, code):
    if a.out:
        os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True)
        json.dump(rep, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps(rep, ensure_ascii=False))
    return 0   # 결과(성공·실패 이유)는 보고 파일로 장부에 올라가게 늘 0 — 한 번짜리 작업


# ── AI 작업실 실시간(12/18 석스님 "언제나 실시간으로 … 각 계정의 연산력으로 뭘 하는지") ──────────
# 대화 탭에 계정마다 마지막으로 쓴 줄을 자료 폴더 workroom/now/say-<계정>.json에 둔다. 작업실 화면(잠금 뒤)이 몇 초마다 읽는다.
WR_WHO = {'a듀엣': 'lead', '듀엣a': 'lead', '대장': 'lead', '대장듀엣': 'lead', 'b듀엣': 'bd', '듀엣b': 'bd',
          '클로드a': 'ca', 'claudea': 'ca', '클로드b': 'cb', 'claudeb': 'cb', '계정b': 'cb', 'b계정': 'cb', '계정a': 'ca', '피클': 'pickle', 'pickle': 'pickle',
          'dot': 'dot', '닷': 'dot', 'vooy': 'vooy', '부이': 'vooy', '뮤즈': 'muse', 'muse': 'muse',
          '그록': 'grok', '그록봇': 'grok', 'grok': 'grok', 'grokbot': 'grok', '그록bot': 'grok', '아스트라': 'astra', 'gpt': 'astra', '네온': 'gem', '제미나이': 'gem', 'gemini': 'gem'}


def _wr_at(s):
    s = str(s or '').strip()
    m = re.search(r'(\d{4})\D+(\d{1,2})\D+(\d{1,2})\D+?(오전|오후)?\s*(\d{1,2}):(\d{2})', s)
    if not m:
        return None
    y, mo, d, ap, h, mi = m.groups()
    h = int(h) + (12 if ap == '오후' and int(h) < 12 else 0) - (12 if ap == '오전' and int(h) == 12 else 0)
    try:
        return dt.datetime(int(y), int(mo), int(d), h, int(mi), tzinfo=KST)
    except ValueError:
        return None


def wr_beats(sd, rows):
    try:
        d = os.path.join(sd, 'radar-data', 'workroom', 'now')
        if not os.path.isdir(os.path.dirname(d)):
            return
        os.makedirs(d, exist_ok=True)
        last = {}
        for r in rows:
            who = WR_WHO.get(re.sub(r'\s+', '', (r.get('frm') or '')).lower())
            if who:
                last[who] = r
            # 12/20 석스님 "일을 받았고 작업을 하고 있으면 작업실 모니터링에 다 잡혀야" — 지시·배정 줄은 받는 AI를 '받음(작업 중)'으로.
            # 받은 AI가 스스로 줄을 안 남겨도 보낸 쪽 줄로 상태가 바뀐다. 받는 AI가 그 뒤에 쓴 줄이 있으면 그 줄이 이김(줄 순서).
            k2 = (r.get('kind') or '').replace(' ', '')
            if any(x in k2 for x in ('지시', '배정', '요청')):
                for t in re.split(r'[,·/]', r.get('to') or ''):
                    tw = WR_WHO.get(re.sub(r'\s+', '', t).lower())
                    if tw and tw != who:
                        last[tw] = dict(r, kind='받음', key=r['key'] + '-to-' + tw,
                                        text='받음(' + (r.get('frm') or '') + ') — ' + (r.get('text') or ''))
        ad = os.path.join(os.path.dirname(d), 'assign_in')   # 종류 '배정' 줄 → 배정 다리(core/workroom/assign.py)가 동료에게 보냄
        for r in rows:
            if '배정' in (r.get('kind') or '') and '배정' in (r.get('text') or ''):
                p = os.path.join(ad, r['key'] + '.json')
                if not os.path.exists(p):
                    os.makedirs(ad, exist_ok=True)
                    m = re.search(r'wr-?(\d{8}-\d{6}-[0-9a-f]{4})', (r.get('text') or '') + ' ' + (r.get('link') or ''))
                    json.dump({'from': r.get('frm'), 'text': r.get('text'), 'oid': m.group(1) if m else None, 'at': r.get('at')},
                              open(p, 'w', encoding='utf-8'), ensure_ascii=False)
        for who, r in last.items():
            p = os.path.join(d, 'say-' + who + '.json')
            try:
                old = json.load(open(p, encoding='utf-8'))
            except (OSError, ValueError):
                old = {}
            if old.get('key') == r['key']:
                continue
            at = _wr_at(r.get('at')) or now()
            # 12/20 그록봇 줄(시각 칸 08:47, 실제로 쓴 때 09:04)이 쓰이자마자 '오래된 줄'로 숨던 것 — 처음 본 때가 5분 넘게 늦으면 본 때를 씀
            row_at = at
            if (now() - at).total_seconds() > 6 * 3600 and r.get('kind') == '받음':
                continue   # 옛 지시 줄로 지금 '작업 중'을 만들지 않음
            if (now() - at).total_seconds() > 300:
                at = now()
            rec = {'who': who, 'phase': 'say', 'key': r['key'], 'at': at.isoformat(timespec='seconds'), 'row_at': row_at.isoformat(timespec='seconds'), 'kind': r.get('kind', ''),
                   'op': r.get('op', ''), 'to': r.get('to', ''), 'text': clean(r.get('text', ''))[:1500]}
            json.dump(rec, open(p + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False)
            os.chmod(p + '.tmp', 0o664)
            os.replace(p + '.tmp', p)
    except Exception:  # noqa: BLE001 — 작업실 표시는 중계에 아무 영향도 주지 않음
        pass


# ── 작업실 지시 흐름·배포 결과(union_watch.py, 12/20 석스님 "이번 수정에 맞춰") ──
def _watch():
    sys.path.insert(0, HERE)
    import union_watch as W   # noqa: E402
    return W


def watch_look(a, st):
    """(W, 바로 글, 묶음 글, 표시, 오류) — 어느 하나가 안 돼도 장부 중계는 그대로."""
    errs = []
    try:
        W = _watch()
        hub = os.environ.get('RUNNER_HUB') or os.path.abspath(os.path.join(HERE, '..', '..'))
        flows, stamp, letters = W.look(hub, os.path.join(a.state, 'radar-data'), errs)
        if not st.get('w', {}).get('primed'):
            return W, None, [], None, errs, (flows, stamp, letters)
        u, b, m = W.plan(st.get('w', {}), flows, stamp, letters)
        return W, u, b, m, errs, None
    except Exception as e:  # noqa: BLE001
        return None, [], [], None, errs + [f'작업실 보기: {type(e).__name__}'], None


# ── 승인실 질문 → 텔레그램(12/21 석스님 "작업실에 승인 받으러 오는 애들 … 텔레그램에도 동일한 메세지 … 거기서 선택하면 너한테 전달") ──
# 질문 파일은 qa_api 자료 폴더 radar-data/workroom-asks/<번호>.json(읽기만). 보기 단추는 주소 단추 → seoks.app/workroom/?ask=<번호>&pick=<A~D>
# (잠금 쿠키가 있는 석스님 기기에서만 답이 들어감, getUpdates·콜백 안 씀 — 서버 봇과 안 부딪힘). 답은 앱이든 텔레그램이든 같은 /api/workroom/answer
# 한 곳으로 가고 이미 답한 건은 그 답을 돌려주므로 두 번 처리되지 않음. 답이 생기면 텔레그램 글의 단추를 지우고 '고름' 줄로 바꿈.
# 12/21 석스님 "텔레그램에서 선택하면 바로 적용되야지..링크를 다시 띄울 이유가 없지" → 주소 단추를 버리고 '답 단추'(reply keyboard)로.
# 누르면 석스님 계정의 글 'A. 보기 · 승인ab12cd'가 방에 올라가고, union-listen(석스님 세션으로 읽음, 2분)이 그 글을 보고
# order_api.answer()로 바로 적용·'✓ 적용' 한 줄. 이 글에 답장으로 A~D만 써도 되고, 열린 질문이 하나면 A~D 한 글자도 됨.
# 콜백 단추는 getUpdates가 필요해 서버 봇(seoks-agent)과 부딪히므로 쓰지 않는다.
ASK_URL = 'https://seoks.app/workroom/'


def _asks(sd):
    d = os.path.join(sd, 'radar-data', 'workroom-asks')
    out = []
    if os.path.isdir(d):
        os.listdir(d)   # 못 읽는 폴더면 PermissionError — 조용히 0건이 되지 않게(본 작업 상태에 남음)
    for f in sorted(glob.glob(os.path.join(d, '*.json')))[-80:]:
        try:
            out.append(json.load(open(f, encoding='utf-8')))
        except PermissionError:
            raise   # 못 읽는 질문 파일 — 조용히 0건이 되지 않게(상태에 남김)
        except Exception:  # noqa: BLE001
            continue
    return out


def _ask_text(r, done=False, kb=True):
    S = say()
    who = S.who(r.get('who')) or 'AI'
    lines = ['[승인실] ' + ('답을 받았어요' if done else '석스님이 골라 주실 일이 있어요'),
             f"{S.josa(who, '이', '가')} {('「' + r['project'] + '」 ') if r.get('project') else ''}일을 하다가 {'여쭤본' if done else '여쭤보는'} 내용이에요.", '', clean(r.get('q') or '')]
    if r.get('why'):
        lines.append('이유: ' + clean(r['why']))
    lines.append('')
    for o in r.get('options') or []:
        lines.append(f"{o['k']}. {o['t']}" + (' (추천)' if o.get('rec') else ''))
    if done:
        pick = (r.get('choice') or '') + ('. ' + r['choice_text'] if r.get('choice_text') else '')
        lines.append(f"✓ 석스님 선택: {pick or '직접 적음'}" + (f" / 메모: {clean(r['note'])}" if r.get('note') else '') + f'\n{who}에게 전했어요.')
    elif r.get('state') == 'stale':
        lines.append('사흘 넘게 답이 없어 이 질문은 닫았어요.')
    else:
        lines.append('아래 단추를 누르시면 2분 안에 적용돼요. 이 글에 답장으로 A, B처럼 한 글자만 쓰셔도 돼요.' if kb else
                     f'이 글에 답장으로 A, B처럼 한 글자만 쓰시면 2분 안에 적용돼요. 답장이 아닌 새 글로 쓰실 때는 "A 승인 {ask_short(r.get("id"))}"라고 써 주세요.')
    t = '\n'.join(lines)
    for p in SECRET_PATS[:6]:   # mask()는 300자에서 잘라 보기가 빠졌음(12/24) — 키 꼴만 가림
        t = re.sub(p, '[가림]', t)
    return t[:MAX_MSG]


def ask_short(aid):
    return str(aid or '')[-6:]


def _ask_kb(r):
    """답 단추(reply keyboard) — 누르면 석스님 글로 방에 올라가 union-listen이 바로 적용. 주소·콜백 없음."""
    rows = [[{'text': f"{o['k']}. {clean(o['t'])[:40]}" + (' ★' if o.get('rec') else '') + f" · 승인{ask_short(r['id'])}"}]
            for o in r.get('options') or []]
    return json.dumps({'keyboard': rows, 'one_time_keyboard': True, 'resize_keyboard': True,
                       'input_field_placeholder': '승인 보기를 누르세요'}, ensure_ascii=False)


def _send_ask(st, text, r):
    """답 단추로 보내고, 방이 채널이라 답 단추를 못 받으면(12/22 'inline keyboard expected') 단추 없이 다시 보낸다.
    채널에서는 이 글에 답장으로 A~D만 쓰면 union-listen이 바로 적용한다."""
    if not st.get('no_kb'):
        res = bot('sendMessage', chat_id=st['chat_id'], text=text, reply_markup=_ask_kb(r), disable_web_page_preview='true')
        if res.get('ok') or 'inline keyboard expected' not in str(res.get('description', '')):
            return res
        st['no_kb'] = now().isoformat(timespec='minutes')
        text = _ask_text(r, kb=False)
    return bot('sendMessage', chat_id=st['chat_id'], text=text, disable_web_page_preview='true')


def asks_todo(sd, st):
    """보낼 새 질문, 고칠(답한·내려간) 글."""
    seen = st.get('asks') or {}
    new, fix = [], []
    for r in _asks(sd):
        aid, s = r.get('id'), r.get('state')
        if not aid:
            continue
        m = seen.get(aid)
        if not m and s == 'open':
            try:
                if (now() - dt.datetime.fromisoformat(r['at'])).total_seconds() > 3 * 86400:
                    continue
            except (KeyError, ValueError):
                pass
            new.append(r)
        elif m and m.get('msg') and not m.get('closed') and s in ('answered', 'stale'):
            fix.append((r, m))
    return new, fix


def asks_tick(sd, st):
    if not st.get('asks_primed'):   # 처음 켤 때 이미 답한·오래된 질문은 본 것으로(열린 것만 보냄)
        st['asks'] = {r['id']: {'closed': True} for r in _asks(sd) if r.get('id') and r.get('state') != 'open'}
        st['asks_primed'] = now().isoformat(timespec='minutes')
    new, fix = asks_todo(sd, st)
    seen, sent, errs = st.setdefault('asks', {}), 0, []
    for r in new:
        res = _send_ask(st, _ask_text(r, kb=not st.get('no_kb')), r)
        if res.get('ok'):
            seen[r['id']] = {'msg': res['result']['message_id'], 'at': r.get('at'), 'sent_at': now().isoformat(timespec='seconds')}
            sent += 1
        else:
            errs.append(mask(res.get('description', '')))
    for r, m in fix:
        res = bot('editMessageText', chat_id=st['chat_id'], message_id=m['msg'], text=_ask_text(r, r.get('state') == 'answered'),
                  disable_web_page_preview='true')   # reply_markup 없이 고치면 단추가 사라짐
        if res.get('ok') or 'not modified' in str(res.get('description', '')) or 'not found' in str(res.get('description', '')):
            m['closed'] = True
        else:
            errs.append(mask(res.get('description', '')))
    if new:
        st['kb_for'] = new[-1]['id']
    elif fix and st.get('kb_for') and (seen.get(st['kb_for']) or {}).get('closed'):
        # 단추가 걸린 질문이 끝났는데 다른 열린 질문이 남았으면 그 질문 단추를 다시 띄움(답 단추는 방에 하나만 걸림)
        left = [r for r in _asks(sd) if r.get('state') == 'open' and (seen.get(r.get('id')) or {}).get('msg')
                and not (seen.get(r['id']) or {}).get('closed')]
        st['kb_for'] = None
        if left:
            r = left[0]
            res = ({'ok': False, 'description': ''} if st.get('no_kb') else
                   bot('sendMessage', chat_id=st['chat_id'], text=f"남은 승인 {len(left)}건이 있어요. 먼저 골라 주실 것: " + clean(r.get('q') or '')[:300],
                       reply_markup=_ask_kb(r), reply_to_message_id=seen[r['id']]['msg'], disable_web_page_preview='true'))
            if res.get('ok'):
                st['kb_for'] = r['id']
            else:
                errs.append(mask(res.get('description', '')))
    if len(seen) > 400:
        for k in sorted(seen)[:-400]:
            seen.pop(k, None)
    return sent, len(fix), errs


def asks_board(sd, st):
    """(12/22 석스님 "승인 받을 것들이 텔레그램에 떠야 하는데 안뜨는데") 최근 3일 승인 질문마다 텔레그램에 나갔는지·걸린 시간 — 비공개 장부 상태에만."""
    seen = st.get('asks') or {}
    out = []
    for r in _asks(sd)[-30:]:
        try:
            if (now() - dt.datetime.fromisoformat(r['at'])).total_seconds() > 3 * 86400:
                continue
        except (KeyError, ValueError):
            pass
        m = seen.get(r.get('id')) or {}
        lag = None
        try:
            lag = round((dt.datetime.fromisoformat(m['sent_at']) - dt.datetime.fromisoformat(r['at'])).total_seconds() / 60, 1)
        except (KeyError, ValueError, TypeError):
            pass
        out.append({'id': r.get('id'), 'at': r.get('at'), 'who': r.get('who'), 'project': r.get('project'), 'state': r.get('state'),
                    'q': clean(r.get('q') or '')[:60], 'telegram': 'sent' if m.get('msg') else ('primed' if m.get('closed') else 'no'),
                    'lag_min': lag})
    return out


def batch_due(st):
    last = st.get('last_batch_at')
    try:
        return not last or (now() - dt.datetime.fromisoformat(last)).total_seconds() >= BATCH_MIN * 60
    except ValueError:
        return True


def cmd_idle(a):
    st = load_state(a.state)
    if not st.get('chat_id'):
        print('중계 방 번호 없음(find 먼저)')
        return 0
    try:
        an, af = asks_todo(a.state, st)
        if an or af or not st.get('asks_primed'):
            return 1
    except Exception as e:  # noqa: BLE001
        print('승인실 읽기 실패', mask(str(e)))
        try:   # 30분에 한 번은 본 작업으로 넘겨 상태(relay_status.json asks.err)에 남김
            if not st.get('asks_err_at') or (now() - dt.datetime.fromisoformat(st['asks_err_at'])).total_seconds() >= 1800:
                return 1
        except ValueError:
            return 1
    try:   # 승인 질문 표(asks.board)를 30분마다 한 번은 새로 씀 — 텔레그램에 나갔는지 늘 확인되게
        if not st.get('board_at') or (now() - dt.datetime.fromisoformat(st['board_at'])).total_seconds() >= 1800:
            return 1
    except ValueError:
        return 1
    W, wu, wb, _, _, pr = watch_look(a, st)
    if W and (pr is not None or wu or ((wb or st.get('w', {}).get('pend')) and batch_due(st))):
        return 1
    try:
        _, rows = read_rows()
    except Exception as e:  # noqa: BLE001
        print('시트 읽기 실패 — 본 작업에서 기록', mask(str(e)))
        last = st.get('read_err')
        if not last:
            return 1
        try:   # 실패가 이어지면 READ_RETRY_MIN분마다 본 작업으로 넘겨 다시 읽고 상태를 남김(조용히 멈추지 않게)
            return 1 if (now() - dt.datetime.fromisoformat(last)).total_seconds() >= READ_RETRY_MIN * 60 else 0
        except ValueError:
            return 1
    st.pop('read_err', None)
    wr_beats(a.state, parse(rows))
    urgent, batch, _ = plan(st, parse(rows))
    return 1 if (urgent or batch) else 0


def cmd_run(a):
    st = load_state(a.state)
    status = {'at': now().isoformat(timespec='minutes')}
    if not st.get('chat_id'):
        status['result'] = '중계 방 번호 없음 — union-relay-find 먼저'
        return finish_run(a, st, status, 1)
    W, wu, wb, wm, werr, pr = watch_look(a, st)
    wsent, werrs = 0, list(werr)
    try:   # 승인실 질문은 시트 읽기와 따로 — 시트가 막혀도 나감
        an, af, aerr = asks_tick(a.state, st)
        status['asks'] = {'sent': an, 'closed': af, 'errs': aerr[:3], 'board': asks_board(a.state, st)}
        st['board_at'] = now().isoformat(timespec='seconds')
        save_state(a.state, st)
    except Exception as e:  # noqa: BLE001
        status['asks'] = {'err': mask(str(e))[:200], 'dir': os.path.join(a.state, 'radar-data', 'workroom-asks')}
        st['asks_err_at'] = status['at'] if 'T' in status['at'] else now().isoformat(timespec='minutes')
        save_state(a.state, st)
    if W and pr is not None:          # 처음 켬: 지금 것은 본 것으로, 요약 한 줄
        w = st.setdefault('w', {})
        line = W.prime(w, *pr)
        res = send(st['chat_id'], line, st)
        if res.get('ok'):
            wsent += 1
        else:
            st['w'] = {}
            werrs.append(mask(res.get('description', '')))
    elif W and wm is not None:
        err = tell(st, wu, urgent=True) if wu else ''
        if err:
            werrs.append(err)
        else:
            wsent += len(wu)   # 바로 글을 다 보냈을 때만 '본 것'으로(실패면 다음 차례에 다시) — 묶음 글은 pend에 쌓아 30분 묶음 때
            w = W.apply(st.setdefault('w', {}), wm)
            w['pend'] = (w.get('pend', []) + [x for x in wb if x not in w.get('pend', [])])[-60:]
    wpend = list((st.get('w') or {}).get('pend', []))
    try:
        how, raw = read_rows()
        st.pop('read_err', None)
    except Exception as e:  # noqa: BLE001
        st['read_err'] = status['at']
        status['result'] = '시트 읽기 실패: ' + mask(str(e))
        if wpend and batch_due(st):
            if not tell(st, wpend):
                st['last_batch_at'] = status['at']
                st['w']['pend'] = []
                wsent += len(wpend)
        status['watch'] = {'sent': wsent, 'errs': werrs[:5]}
        save_state(a.state, st)
        return finish_run(a, st, status, 1)
    rows = parse(raw)
    wr_beats(a.state, rows)
    if not st.get('sent') and not st.get('primed'):
        st['primed'] = status['at']        # 첫 실행: 지금까지의 줄도 한 묶음으로 보냄(로비 공지·출석)
    urgent, batch, waiting = plan(st, rows)
    sent = set(st.get('sent', []))
    errs, n = [], 0
    if urgent:
        err = tell(st, [row_item(r) for r in urgent], urgent=True)
        if err:
            errs.append(err)
        else:
            sent |= {r['key'] for r in urgent}; n += len(urgent)
    wbatch = wpend if (wpend and (batch or batch_due(st))) else []   # 장부 묶음이 나가는 때면 작업실 묶음도 같이
    if batch or wbatch:
        err = tell(st, [row_item(r) for r in batch] + wbatch)
        if err:
            errs.append(err)
        else:
            sent |= {r['key'] for r in batch}; n += len(batch)
            st['last_batch_at'] = status['at']
            if wbatch:
                wsent += len(wbatch)
                st['w']['pend'] = []
    st['sent'] = sorted(sent)[-5000:] if len(sent) > 5000 else sorted(sent)
    status['say'] = st.get('say') or {}   # 풀어 쓴 수(gemini·틀)와 마지막으로 걸린 이유
    status['watch'] = {'sent': wsent, 'errs': werrs[:5], 'primed': (st.get('w') or {}).get('primed')}
    status.update({'read': how, 'rows': len(rows), 'sent_now': n, 'waiting_batch': waiting - (len(batch) if batch and not errs else 0),
                   'result': 'ok' if not errs else '보내기 실패: ' + ' | '.join(errs)[:300]})
    if n:
        st['last_sent_at'] = status['at']
    save_state(a.state, st)
    return finish_run(a, st, status, 0 if not errs else 1)


ROOM_DIR = os.path.join('command', 'union', 'room_out')


def load_json(p):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return {}


WHEN_PAT = re.compile(r'^\s*보낼\s*때\s*[:：]\s*(\d{4}-\d{2}-\d{2})[ T](\d{1,2}:\d{2})\s*$', re.M)


def room_due(path):
    """(12/22 석스님 "오후 7시에 알림 줘") 답 파일 머리 3줄 안에 '보낼 때: YYYY-MM-DD HH:MM'(한국 시각)이 있으면 그때까지 기다린다."""
    try:
        head = '\n'.join(open(path, encoding='utf-8').read().splitlines()[:3])
    except OSError:
        return True
    g = WHEN_PAT.search(head)
    if not g:
        return True
    try:
        at = dt.datetime.fromisoformat(f'{g.group(1)}T{g.group(2).zfill(5)}:00+09:00')
    except ValueError:
        return True
    return now() >= at


def room_files(ledger):
    d = os.path.join(ledger, ROOM_DIR)
    try:
        return sorted(f for f in os.listdir(d) if f.endswith('.md') and not f.startswith('.') and room_due(os.path.join(d, f)))
    except OSError:
        return []


def cmd_room_idle(a):
    return 1 if room_files(a.ledger) else 0


def room_msg(txt):
    lines = (txt or '').strip().splitlines()
    if lines and lines[0].startswith('#'):
        head = lines[0].lstrip('#').strip()
        lines[0] = head if head.startswith('답') else '답 · ' + head
    t = '\n'.join(lines)
    for p in SECRET_PATS:
        t = re.sub(p, '[가림]', t)
    return t


def cmd_room(a):
    st = load_state(a.state)
    status = {'at': now().isoformat(timespec='minutes'), 'job': 'union-room-out'}
    files = room_files(a.ledger)
    if not st.get('chat_id'):
        status['result'] = '중계 방 번호 없음 — union-relay-find 먼저'
        files = []
    sent, errs = [], []
    sdir = os.path.join(a.ledger, ROOM_DIR, 'sent')
    for f in files:
        src = os.path.join(a.ledger, ROOM_DIR, f)
        try:
            raw = open(src, encoding='utf-8').read()
        except OSError as e:
            errs.append(f'{f}: {e}'); continue
        # 12/21 "두 방 다 받아": 첫 줄이 '방: <열쇠>'면 union_listen이 찾아 둔 그 방으로(못 보내면 연합 방에 머리를 붙여)
        target, pre = st['chat_id'], ''
        g = re.match(r'\s*방\s*[:：]\s*(\S+)\s*\n', raw)
        if g:
            raw = raw[g.end():]
            rk = g.group(1)
            if rk != 'union':
                rm = (load_json(os.path.join(a.state, 'union_listen.json')).get('rooms') or {}).get(rk) or {}
                if rm.get('chat_id'):
                    target = rm['chat_id']
                else:
                    pre = f'[{rk} 방 답 — 그 방을 못 찾아 여기로]\n'
        raw = WHEN_PAT.sub('', raw, count=1).lstrip('\n')
        txt = room_msg(raw)
        parts = [txt[i:i + MAX_MSG] for i in range(0, len(txt), MAX_MSG)] or ['(빈 답)']
        ok = True
        for n, part in enumerate(parts):
            r = send(target, (pre if n == 0 else '') + part, None if target != st['chat_id'] else st)
            if not r.get('ok') and target != st['chat_id']:
                target, pre = st['chat_id'], '[전략실 방에 못 보내 여기로]\n'
                r = send(target, pre + part, st)
            if not r.get('ok'):
                ok = False
                errs.append(f'{f}: ' + mask(r.get('description', '')))
                break
        if ok:
            os.makedirs(sdir, exist_ok=True)
            os.replace(src, os.path.join(sdir, f))
            sent.append(f)
    save_state(a.state, st)
    status.update({'sent': sent, 'left': len(files) - len(sent), 'errs': errs[:5]})
    status.setdefault('result', 'ok' if not errs else '보내기 실패')
    if a.out:
        os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True)
        json.dump(status, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps(status, ensure_ascii=False))
    return 0 if not errs else 1


def finish_run(a, st, status, code):
    if a.out:
        os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True)
        status.update({'room': st.get('title'), 'test_ok_at': st.get('test_ok_at'), 'last_batch_at': st.get('last_batch_at'),
                       'last_sent_at': st.get('last_sent_at'), 'sent_total': len(st.get('sent', []))})
        json.dump(status, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps(status, ensure_ascii=False))
    return code


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['find', 'idle', 'run', 'room', 'room-idle'])
    ap.add_argument('--nd')
    ap.add_argument('--state')
    ap.add_argument('--ledger', default='.')
    ap.add_argument('--out')
    a = ap.parse_args()
    if a.cmd != 'room-idle' and not a.state:
        ap.error('--state 필요')
    return {'find': cmd_find, 'idle': cmd_idle, 'run': cmd_run, 'room': cmd_room, 'room-idle': cmd_room_idle}[a.cmd](a)


if __name__ == '__main__':
    sys.exit(main())
