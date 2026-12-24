#!/usr/bin/env python3
"""글로벌 리서치 폴더 받기 — 훑기·나누기·반영완료로 옮기기 (리포트함 규칙 8판, 2026-12-12 B 일감 20261212-1225).

석스님 12/12 11:39 "구글 드라이브에 있는 글로벌 리서치 리포트들도 확인하고.. 확인하면 반영완료에 넣어두고.. 확인한 내용을
석코노미, top100, 일간지 등에 활용할 수 있다면 활용해주면 됨.. 그리고 반영완료된 리서치 파일들은 1달이 지나면 지워줘".

드라이브 `AI/원장 보관/리포트/글로벌/<YYYY>/<MM>/`(피클이 올리는 「독점 글로벌 리서치」 국문판 PDF, 이름 `YYYYMMDD_증권사_제목.pdf`)를
서버 코드가 전부 훑는다 — **Claude 토큰 0**(쪽수·앞 두 쪽 글·이름만 본다).
  ① 전략·매크로물(특정 종목이 없는 글) → 원장 `reports/global/index.json`(kind macro, server_pdf) — daily10.py `from_global`이 후보로 읽어
     기존 판정·고르기 길 그대로(global, min_pages 3). PDF는 서버 share/reports/global/<YYYY-MM>/에 남긴다(카드가 읽음).
  ② 종목 노트(명부 TOP100·확장150·레이더 티커가 제목에) → 원장 `reports/global/notes/<티커>.jsonl` 한 줄 {date,broker,title,rating,target,pages,file}.
     원문 문장은 넣지 않는다(제목·숫자만). 공개 허브엔 쓰지 않는다.
  ③ 그 밖(명부 밖 종목·중국 내수 등) → 장부에 기록만.
  훑은 PDF는 rclone moveto로 리포트함 `반영완료/글로벌/<YYYY-MM>/<원래 이름>` — 장부 reports/drive/moved.jsonl(9판 12/12 19:04: 반영된 것이라 지우지 않음).
  12/13 06:24 석스님 새 흐름부터 서버는 `--no-move`로 돌린다 — 훑기만 하고 원문은 글로벌에 둔다(하루 1장이 쓴 것만 core/research/files.py가
  글로벌/반영완료로, 그 주에 못 쓴 것은 월요일에 휴지통).
  `목록.md`·구글 문서는 손대지 않는다. **지우기 명령은 쓰지 않는다**(드라이브는 moveto만, 서버 임시 파일만 정리).

  python3 "$RUNNER_HUB/core/reports/global_in.py" run --ledger . [--max 400] [--minutes 35] [--no-move] [--dry]   # 서버 report-global(원장 저장소)
  python3 core/reports/global_in.py summary --ledger <원장> --out core/reports/global_status.json [--letter core/signal/hq/inbox]  # 허브 report-global-sum
  python3 core/reports/global_in.py classify "<파일 이름>"     # 이름만으로 나누기 시험(드라이브 없이)
  python3 core/reports/global_in.py selftest
공개 쪽(global_status.json·편지)엔 숫자(편수·티커별 편수·옮긴 수)만 — 제목·원문 문장은 안 쓴다(재배포 금지 자료).
"""
import argparse, ast, collections, datetime as dt, json, os, re, shutil, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import drive  # noqa: E402  같은 폴더 — rclone 연결·lsjson·ddir(장부)·지우기 없음

KST = dt.timezone(dt.timedelta(hours=9))
GLOBAL = os.environ.get('GLOBAL_DRIVE_PATH', 'AI/원장 보관/리포트/글로벌')
BOX_PATH = os.environ.get('REPORT_BOX_PATH', 'AI/경제 리포트함')          # 리포트함(drive.BOX_ID)의 전체 경로 — box=False로 옮길 때
DONE_SUB = drive.DONE_DIR + '/글로벌'                                   # 리포트함 안 반영완료/글로벌/<YYYY-MM>
STORE = os.path.join(os.environ.get('RUNNER_ROOT', '/srv/seoks'), 'share', 'reports')   # daily10.STORE와 같음
MIN_PAGES = 3

STOP = {'AI', 'US', 'USA', 'IT', 'EU', 'UK', 'ETF', 'CEO', 'CFO', 'GDP', 'CPI', 'PCE', 'PMI', 'FOMC', 'FED', 'IPO', 'EPS', 'PER', 'ROE',
        'HBM', 'DRAM', 'NAND', 'GPU', 'CPU', 'LLM', 'TOP', 'PICK', 'Q', 'YOY', 'QOQ', 'ESG', 'EV', 'OK', 'NEW', 'THE', 'AND', 'FOR',
        'ALL', 'ONE', 'NOW', 'KEY', 'BIG', 'FY', 'IN', 'ON', 'AT', 'OF', 'TO', 'BY', 'OR', 'AN', 'IS', 'IR', 'AM', 'PM', 'NA', 'GM', 'MS', 'GS',
        'JP', 'HK', 'CH', 'KS', 'KR', 'CN', 'TW', 'DC', 'SA', 'AG', 'PLC', 'INC', 'LLC', 'LTD', 'CORP', 'CO', 'API', 'SAAS', 'B2B', 'M&A'}
MACRO_RE = re.compile(r'전망|In-?depth|인뎁스|자산\s?배분|FOMC|연준|Fed\b|금리|크레딧|Credit|주간|Weekly|PMI|산업|최선호|Top\s?Pick|Outlook|'
                      r'매크로|Macro|경제|채권|인플레|달러|환율|Strategy|전략|시장|포트폴리오|Portfolio|섹터|Sector|테마|연간|월간|Monthly|'
                      r'Year Ahead|글로벌|미국 증시|밸류에이션|이익 추정|실적 시즌', re.I)
COMPANY_RE = re.compile(r'실적|어닝|목표\s?(?:주)?가|투자\s?의견|커버리지|분석\s?개시|Initiat|Earnings|컨퍼런스\s?콜|가이던스', re.I)   # 회사 노트 낱말(명부 밖이면 그 밖)
STRONG_MACRO = re.compile(r'전망|Outlook|전략|Strategy|자산\s?배분|FOMC|매크로|Macro|Year Ahead|주간|Weekly|월간|Monthly|섹터|Sector', re.I)
CHINA_RE = re.compile(r'중국|A주|홍콩|항셍|위안|본토|China|Hong\s?Kong|HSI|CSI', re.I)
WORLD_RE = re.compile(r'글로벌|미국|세계|Fed|연준|FOMC|S&P|나스닥|Global|US\b', re.I)
CODE_RE = re.compile(r'\(\s*\d{4,6}(?:\.[A-Z]{2})?\s*(?:CH|HK|JP|KS|KQ|TT|SS|SZ|CN|TW)?\s*\)|\b\d{4,6}\s?(?:CH|HK|JP|KS|TT|SS|SZ|CN|TW)\b|\b\d{4}\.HK\b')
TICK_RE = re.compile(r'(?<![A-Za-z0-9])([A-Z]{1,5}(?:[.\-][A-Z])?)(?![A-Za-z0-9])')
RATING_RE = re.compile(r'(?:투자\s?의견|Rating|등급)\s*[:：]?\s*[\(\[]?\s*(매수|비중\s?확대|중립|비중\s?축소|매도|Strong Buy|Buy|Hold|Sell|Overweight|Equal[- ]?weight|'
                       r'Underweight|Neutral|Outperform|Underperform|Market Perform|Accumulate|Reduce)', re.I)
RATING_BARE = re.compile(r'\b(Buy|Hold|Sell|Overweight|Underweight|Outperform|Underperform)\s*(?:등급|의견|유지|상향|하향|\(유지\))', re.I)
TARGET_RE = re.compile(r'(?:목표\s?(?:주|주가|가|가격)|Price\s?Target|PT)\s*[:：]?\s*((?:US)?\$?\s?[\d,]+(?:\.\d+)?\s?(?:달러|USD)?'
                       r'(?:\s*(?:→|->|에서|⇒|to)\s*(?:US)?\$?\s?[\d,]+(?:\.\d+)?\s?(?:달러|USD)?)?)', re.I)
RATING_KO = {'buy': '매수', 'strong buy': '적극 매수', 'overweight': '비중 확대', 'outperform': '시장 상회', 'accumulate': '매수', 'hold': '중립',
             'neutral': '중립', 'equal-weight': '중립', 'equal weight': '중립', 'equalweight': '중립', 'market perform': '중립', 'sell': '매도',
             'underweight': '비중 축소', 'underperform': '시장 하회', 'reduce': '비중 축소'}


def now():
    return dt.datetime.now(KST)


def jload(p, d):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return d


def jsave(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + '.tmp'
    json.dump(obj, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.replace(tmp, p)


# ── 명부·이름 ───────────────────────────────────────────────────────────
def norm(t):
    return str(t or '').upper().replace('.', '-').strip()


def _py_dicts(path, names):
    """파이썬 파일에서 dict 상수만 읽음(import 하지 않음 — 부작용 없게)."""
    out = {}
    try:
        tree = ast.parse(open(path, encoding='utf-8').read())
    except (OSError, SyntaxError):
        return out
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and getattr(node.targets[0], 'id', '') in names:
            try:
                out[node.targets[0].id] = ast.literal_eval(node.value)
            except ValueError:
                pass
    return out


def names(hub=HUB):
    """(명부 티커 집합, 모든 회사 {이름: 티커}) — 명부 = core/data/tr_assets.json src(TOP100+확장150+레이더).
    이름 = companies 표(1,871곳 한글·영문 이름) + 레이더 실 이름·KO·ALIAS_KO + feed_reports.KO."""
    roster = {norm(t) for t in (jload(os.path.join(hub, 'core', 'data', 'tr_assets.json'), {}).get('src') or {})}
    nm = {}

    def add(name, t):
        name = re.sub(r'\s+', ' ', str(name or '')).strip()
        t = norm(t)
        if len(name) >= 2 and t and not re.fullmatch(r'[A-Za-z]{1,3}', name):
            nm.setdefault(name, t)

    prof = jload(os.path.join(hub, 'core', 'data', 'companies', 'us_profile.json'), {})
    cols = prof.get('cols') or []
    if 't' in cols:
        it, ik, ie = cols.index('t'), cols.index('name_ko') if 'name_ko' in cols else None, cols.index('name') if 'name' in cols else None
        for r in prof.get('rows') or []:
            if ik is not None and r[ik]:
                add(r[ik], r[it])
            if ie is not None and r[ie]:
                en = re.sub(r',?\s*(Inc\.?|Corp\.?|Corporation|Ltd\.?|Holdings?|Co\.?|plc|N\.V\.|S\.A\.|Class [A-C]|Group|Company|Technologies)$', '', str(r[ie])).strip()
                if len(en) >= 4:
                    add(en, r[it])
    ch = jload(os.path.join(hub, 'core', 'radar', 'chains.json'), {}).get('names') or {}
    for t, n in ch.items():
        if '.' not in t or t.endswith('-A'):
            add(n, t)
    d = _py_dicts(os.path.join(hub, 'core', 'radar', 'v2_build.py'), {'KO', 'ALIAS_KO'})
    for t, n in (d.get('KO') or {}).items():
        add(re.sub(r'\(.*?\)', '', n), t)
    for t, al in (d.get('ALIAS_KO') or {}).items():
        for n in al:
            add(n, t)
    for n, t in (_py_dicts(os.path.join(hub, 'core', 'data', 'feed_reports.py'), {'KO'}).get('KO') or {}).items():
        add(n, t)
    return roster, nm


PART = set('의는은가이를을와과도에로만')


def find_names(text, nm):
    """글에서 회사 이름 → 티커 집합. 이름 앞이 한글·영문이면 낱말 안(예 '모델'의 '델')이라 버림, 두 글자 이하 한글 이름은 뒤도 조사·끝만."""
    out = set()
    for n, t in nm.items():
        i = text.find(n)
        while i >= 0:
            pre = text[i - 1] if i else ' '
            post = text[i + len(n)] if i + len(n) < len(text) else ' '
            ok = not re.match(r'[가-힣A-Za-z0-9]', pre)
            if ok and re.match(r'[A-Za-z]', n[-1]) and re.match(r'[A-Za-z0-9]', post):
                ok = False
            if ok and len(n) <= 2 and re.match(r'[가-힣]', post) and post not in PART:
                ok = False
            if ok:
                out.add(t)
                break
            i = text.find(n, i + 1)
    return out


def find_ticks(text, roster, strict=True):
    """대문자 티커 낱말 중 명부에 있는 것. strict면 한 글자 티커(T·C·V)는 괄호 안·' US' 앞에서만."""
    out = set()
    for m in TICK_RE.finditer(text):
        t = m.group(1)
        if t in STOP or norm(t) not in roster:
            continue
        if strict and len(t) == 1:
            a, b = text[max(0, m.start() - 1):m.start()], text[m.end():m.end() + 3]
            if not (a == '(' or b.startswith(' US') or b.startswith(')')):
                continue
        out.add(norm(t))
    return out


def parse_name(fname, folder='', modtime=''):
    """(날짜, 증권사, 제목). 이름 날짜가 달력에 없으면 드라이브 수정일(없으면 오늘) — 두 번째 시각 12/12: 그달 1일로 두면 daily10 기한에서 빠짐."""
    stem = os.path.splitext(os.path.basename(fname))[0]
    m = re.match(r'(\d{8})_([^_]+)_(.+)', stem)
    alt = str(modtime or '')[:10] or now().strftime('%Y-%m-%d')
    if m:
        d, b, t = m.groups()
        try:
            date = dt.date(int(d[:4]), int(d[4:6]), int(d[6:])).isoformat()
        except ValueError:
            date = alt
    else:
        date, b, t = alt, '', stem
    t = re.sub(r'\s*\(\d+쪽\)$', '', t).strip()
    return date, b.strip(), t


def classify(title, head, roster, nm, broker=''):
    """('note'|'macro'|'other', 제목 명부 티커, 앞 쪽 명부 티커)."""
    t_ticks = find_ticks(title, roster, strict=True) | (find_names(title, nm) & roster)
    t_all = find_names(title, nm) | {norm(x) for x in TICK_RE.findall(title) if x not in STOP and len(x) >= 3 and re.search(r'\(\s*' + re.escape(x) + r'(?:\s+US)?\s*\)', title)}
    h_ticks = (find_ticks(head[:6000], roster, strict=True) | (find_names(head[:6000], nm) & roster)) if head else set()
    if t_ticks and len(t_ticks) >= 2 and STRONG_MACRO.search(title):   # '엔비디아·브로드컴과 2027 AI 전망' — 종목 언급일 뿐 시장 글
        return 'macro', [], sorted(h_ticks | t_ticks)
    if t_ticks:
        return 'note', sorted(t_ticks), sorted(h_ticks - t_ticks)
    if CODE_RE.search(title) or (t_all - roster):
        return 'other', [], sorted(h_ticks)
    if CHINA_RE.search(title) and not WORLD_RE.search(title):
        return 'other', [], sorted(h_ticks)
    if COMPANY_RE.search(title) and not MACRO_RE.search(title):   # 이름을 못 알아본 회사 노트(명부 밖)
        return 'other', [], sorted(h_ticks)
    return 'macro', [], sorted(h_ticks)


def rating_target(head):
    """앞 쪽 글에서 투자의견·목표가(숫자만). 못 찾으면 None."""
    r = None
    m = RATING_RE.search(head) or RATING_BARE.search(head)
    if m:
        k = re.sub(r'\s+', ' ', m.group(1).strip().lower())
        r = RATING_KO.get(k, RATING_KO.get(k.replace(' ', ''), m.group(1).strip()))
        r = {'비중확대': '비중 확대', '비중축소': '비중 축소'}.get(r.replace(' ', ''), r)
    tg = None
    m = TARGET_RE.search(head)
    if m:
        nums = [float(x.replace(',', '')) for x in re.findall(r'[\d,]+(?:\.\d+)?', m.group(1)) if x.replace(',', '').replace('.', '').isdigit()]
        nums = [x for x in nums if 0 < x < 1e6]
        if nums:
            tg = {'value': nums[-1], 'from': nums[0] if len(nums) > 1 else None, 'cur': 'USD' if re.search(r'\$|달러|USD', m.group(1)) else None}
    return r, tg


# ── 서버 일 ────────────────────────────────────────────────────────────
def pdf_pages(p):
    """쪽수, 못 읽으면 0(도구 실패·깨진 PDF)."""
    try:
        r = subprocess.run(['pdfinfo', p], capture_output=True, text=True, timeout=30)
        m = re.search(r'^Pages:\s+(\d+)', r.stdout, re.M)
        return int(m.group(1)) if r.returncode == 0 and m else 0
    except Exception:  # noqa: BLE001
        return 0


def pdf_text(p, last=2):
    """앞 쪽 글, 도구 실패면 None(빈 글 ''과 구별 — 스캔본은 '')."""
    try:
        r = subprocess.run(['pdftotext', '-layout', '-l', str(last), p, '-'], capture_output=True, text=True, timeout=120)
        return r.stdout if r.returncode == 0 else None
    except Exception:  # noqa: BLE001
        return None


def gdir(ledger):
    return os.path.join(ledger, 'reports', 'global')


def move_one(ledger, item, dry=False):
    """드라이브 글로벌 → 리포트함 반영완료/글로벌/<YYYY-MM>/(box=False 전체 경로, moveto만). 성공이면 True."""
    ym = item['date'][:7]
    to = f'{DONE_SUB}/{ym}'
    dest = item.get('dest_name') or item['name']
    if dry:
        return True
    x = drive.rclone(['moveto', '@R:' + GLOBAL + '/' + item['path'], '@R:' + BOX_PATH + '/' + to + '/' + dest], box=False, timeout=180)
    if x.returncode != 0:
        item['move_err'] = drive.err(x)[:200]
        print('옮기기 실패', item['name'][:60], item['move_err'])
        return False
    item.pop('move_err', None)
    item['moved_at'] = now().isoformat(timespec='minutes')
    with open(os.path.join(drive.ddir(ledger), 'moved.jsonl'), 'a', encoding='utf-8') as f:
        f.write(json.dumps({'at': item['moved_at'], 'name': dest, 'from': '글로벌', 'to': to}, ensure_ascii=False) + '\n')
    return True


def cmd_run(a):
    t0 = time.time()
    deadline = t0 + a.minutes * 60
    ip = os.path.join(gdir(a.ledger), 'index.json')
    if os.path.exists(ip):   # 두 번째 시각 12/12: 있는 장부를 못 읽으면 빈 장부로 덮지 않고 멈춤
        try:
            idx = json.load(open(ip, encoding='utf-8'))
            assert isinstance(idx.get('items'), dict)
        except Exception as e:  # noqa: BLE001
            print('장부 못 읽음 — 멈춤:', type(e).__name__); return 1
    else:
        idx = {'about': '글로벌 리서치 폴더 장부(core/reports/global_in.py) — md5 키. 제목·숫자만, 원문 문장 없음(비공개 원장)', 'items': {}}
    items = idx.setdefault('items', {})
    run = {'at': now().isoformat(timespec='minutes'), 'listed': 0, 'new': 0, 'kind': {'macro': 0, 'note': 0, 'other': 0},
           'moved': 0, 'move_fail': 0, 'retry_moved': 0, 'fail': 0, 'unread': 0, 'dup': 0, 'tickers': {}, 'brokers': {}, 'left': 0}
    if not drive.remote()[0]:
        print('드라이브 연결 없음 — 건너뜀'); run['err'] = '드라이브 연결 없음'
        jsave(os.path.join(gdir(a.ledger), 'last_run.json'), run); return 0
    try:
        listed = [it for it in drive.lsjson(GLOBAL, box=False, recursive=True) if it['Name'].lower().endswith('.pdf')]
    except RuntimeError as e:
        print(e); run['err'] = 'list'
        jsave(os.path.join(gdir(a.ledger), 'last_run.json'), run); return 1
    run['listed'] = len(listed)
    move_ok = not a.no_move
    if move_ok and not a.dry:   # 리포트함 전체 경로가 맞는지 먼저(틀리면 옮기지 않고 장부에 남김 — 다음 회차에 다시)
        x = drive.rclone(['lsjson', '@R:' + BOX_PATH + '/' + drive.DONE_DIR, '--dirs-only', '--max-depth', '1'], box=False, timeout=120)
        if x.returncode != 0:
            move_ok = False
            run['move_err'] = 'box_path'   # 공개 숫자판엔 고정 코드만(오류 원문은 서버 로그에)
            print('리포트함 경로 못 찾음(REPORT_BOX_PATH):', drive.err(x)[:150])
    roster, nm = names()
    if len(roster) < 50 or len(nm) < 100:
        print(f'명부·이름표가 비어 보임(명부 {len(roster)}·이름 {len(nm)}) — 멈춤'); return 1
    used = {(v['date'][:7], v.get('dest_name') or v['name']): k for k, v in items.items()}

    def save():
        if not a.dry:
            idx['updated'] = now().isoformat(timespec='minutes')
            jsave(ip, idx)
    tmp = tempfile.mkdtemp(prefix='global_in_')
    try:
        for it in sorted(listed, key=lambda x: x['Path']):
            h = (it.get('Hashes') or {})
            md5 = h.get('md5') or h.get('MD5') or f"{it['Path']}|{it.get('Size')}"
            old = items.get(md5)
            if old and old.get('kind') == 'unread' and old.get('tries', 0) < 3:
                old = None   # 못 읽은 PDF는 세 번까지 다시 받아 봄
            if old:
                if old.get('moved_at') and old.get('path') != it['Path']:   # 같은 내용의 다른 사본 → 같은 자리로(이름 겹치면 꼬리표)
                    dup = dict(old, path=it['Path'], name=it['Name'], dest_name=None, moved_at=None)
                    if (dup['date'][:7], it['Name']) in used:
                        dup['dest_name'] = os.path.splitext(it['Name'])[0] + f'_{md5[:6]}' + os.path.splitext(it['Name'])[1]
                    if move_ok and time.time() < deadline and move_one(a.ledger, dup, a.dry):
                        run['dup'] += 1
                        old.setdefault('copies', []).append({'path': it['Path'], 'moved_at': dup['moved_at']})
                        save()
                    continue
                if move_ok and not old.get('moved_at') and old.get('kind') != 'unread' and time.time() < deadline:   # 훑었는데 못 옮긴 것 → 옮기기만 다시
                    old['path'] = it['Path']
                    if move_one(a.ledger, old, a.dry):
                        run['retry_moved'] += 1
                    else:
                        run['move_fail'] += 1
                    save()
                continue
            if len(items) and run['new'] >= a.max or time.time() > deadline:
                run['left'] += 1
                continue
            date, broker, title = parse_name(it['Name'], it['Path'], it.get('ModTime'))
            ym = date[:7]
            local = os.path.join(tmp, re.sub(r'[^\w.\-]', '_', it['Name'])[-120:])
            x = drive.rclone(['copyto', '@R:' + GLOBAL + '/' + it['Path'], local], box=False, timeout=300)
            if x.returncode != 0 or not os.path.exists(local):
                run['fail'] += 1
                print('받기 실패', it['Name'][:60], drive.err(x))
                continue
            pages, head = pdf_pages(local), pdf_text(local, 2)
            prev = items.get(md5) or {}
            if not pages or head is None:   # 두 번째 시각 12/12: 못 읽은 PDF는 옮기지 않고 다음 회차에 다시(세 번까지 — 그 뒤엔 옮김)
                tries = prev.get('tries', 0) + 1
                items[md5] = {'name': it['Name'], 'path': it['Path'], 'date': date, 'broker': broker, 'title': title, 'pages': pages,
                              'kind': 'unread', 'tries': tries, 'at': now().isoformat(timespec='minutes'), 'size': it.get('Size')}
                run['unread'] += 1
                try:
                    os.remove(local)
                except OSError:
                    pass
                if tries >= 3 and move_ok:
                    items[md5]['kind'] = 'other'; items[md5]['why'] = '세 번 못 읽음'
                    move_one(a.ledger, items[md5], a.dry)
                save()
                continue
            kind, tt, ht = classify(title, head, roster, nm, broker)
            item = {'name': it['Name'], 'path': it['Path'], 'date': date, 'broker': broker, 'title': title, 'pages': pages, 'kind': kind,
                    'tickers': tt, 'mentions': ht[:12], 'at': now().isoformat(timespec='minutes'), 'size': it.get('Size'), 'scanned': not head.strip()}
            if (ym, it['Name']) in used:
                item['dest_name'] = os.path.splitext(it['Name'])[0] + f'_{md5[:6]}' + os.path.splitext(it['Name'])[1]
            used[(ym, item.get('dest_name') or it['Name'])] = md5
            if kind in ('macro', 'note', 'other'):   # 12/24: 종목 노트도 계정 B가 깊이 읽을 후보라 원문을 서버에 둔다(deep.py)
                rel = os.path.join('global', ym, md5[:8] + '_' + re.sub(r'[\\/]', ' ', it['Name']))
                dst = os.path.join(STORE, rel)
                if not a.dry:
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    shutil.copyfile(local, dst)
                item['server_pdf'] = rel
            if kind == 'note':
                rating, target = rating_target(head) if len(tt) == 1 else (None, None)   # 여러 종목이면 어느 회사 숫자인지 몰라 비움
                item['rating'], item['target'] = rating, target
                if not a.dry:
                    nd = os.path.join(gdir(a.ledger), 'notes')
                    os.makedirs(nd, exist_ok=True)
                    for t in tt:
                        np_ = os.path.join(nd, f'{t}.jsonl')
                        if os.path.exists(np_) and json.dumps(it['Name'], ensure_ascii=False) in open(np_, encoding='utf-8').read():
                            continue   # 다시 훑어도 한 줄만
                        with open(np_, 'a', encoding='utf-8') as f:
                            f.write(json.dumps({'date': date, 'broker': broker, 'title': title, 'rating': rating, 'target': target,
                                                'pages': pages, 'file': it['Name'], 'also': [x for x in tt if x != t] or None}, ensure_ascii=False) + '\n')
                for t in tt:
                    run['tickers'][t] = run['tickers'].get(t, 0) + 1
            try:
                os.remove(local)
            except OSError:
                pass
            items[md5] = item
            run['new'] += 1
            run['kind'][kind] += 1
            run['brokers'][broker or '미상'] = run['brokers'].get(broker or '미상', 0) + 1
            save()   # 두 번째 시각 12/12: 옮기기 전에 장부부터(옮긴 직후 끊겨도 훑은 기록·매크로 후보가 남게)
            if move_ok:
                if move_one(a.ledger, item, a.dry):
                    run['moved'] += 1
                else:
                    run['move_fail'] += 1
                save()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    idx['updated'] = now().isoformat(timespec='minutes')
    tot = collections.Counter(v.get('kind') for v in items.values())
    idx['count'] = dict(tot)
    run['sec'] = int(time.time() - t0)
    run['pending_move'] = sum(1 for v in items.values() if not v.get('moved_at'))
    if not a.dry and (run['new'] or run['moved'] or run['retry_moved'] or run['dup'] or run['unread'] or run['fail'] or run['move_fail'] or run.get('move_err')):
        jsave(ip, idx)   # 바뀐 게 없는 날은 원장을 건드리지 않음(빈 커밋·뒤따르는 숫자판 회차 없게)
        jsave(os.path.join(gdir(a.ledger), 'last_run.json'), run)
    print(f"글로벌 리서치: 목록 {run['listed']} · 새로 훑음 {run['new']}(전략·매크로 {run['kind']['macro']} · 종목 노트 {run['kind']['note']} · 그 밖 {run['kind']['other']})"
          f" · 옮김 {run['moved']}+{run['retry_moved']} · 옮기기 실패 {run['move_fail']} · 받기 실패 {run['fail']} · 다음 회차 {run['left']} · {run['sec']}초"
          + (' (시험)' if a.dry else ''))
    return 0


def summary_line(ledger):
    r = jload(os.path.join(gdir(ledger), 'last_run.json'), {})
    k = r.get('kind') or {}
    return (f"글로벌 리서치 {r.get('at', '')[:16]}: 새로 {r.get('new', 0)}(매크로 {k.get('macro', 0)}·종목 {k.get('note', 0)}·그 밖 {k.get('other', 0)})"
            f" 옮김 {r.get('moved', 0) + r.get('retry_moved', 0)} 남음 {r.get('pending_move', 0)}")


def cmd_summary(a):
    """원장 장부 → 공개 허브 숫자판(제목·원문 없음). 첫 회차면 hq 편지 한 장."""
    idx = jload(os.path.join(gdir(a.ledger), 'index.json'), {})
    items = (idx.get('items') or {}).values()
    run = jload(os.path.join(gdir(a.ledger), 'last_run.json'), {})
    tick = collections.Counter(t for v in items for t in v.get('tickers') or [])
    st_old = jload(a.out, {})
    st = {'about': '글로벌 리서치 폴더 훑기 숫자판(core/reports/global_in.py summary) — 편수·티커별 편수만. 제목·원문은 비공개 원장 reports/global',
          'updated': now().isoformat(timespec='minutes'), 'total': len(list(items)),
          'kind': dict(collections.Counter(v.get('kind') for v in (idx.get('items') or {}).values())),
          'moved': sum(1 for v in (idx.get('items') or {}).values() if v.get('moved_at')),
          'pending_move': sum(1 for v in (idx.get('items') or {}).values() if not v.get('moved_at')),
          'brokers': dict(collections.Counter(v.get('broker') or '미상' for v in (idx.get('items') or {}).values()).most_common(12)),
          'note_tickers_top10': dict(tick.most_common(10)),
          'last_run': dict({k: run.get(k) for k in ('at', 'listed', 'new', 'kind', 'moved', 'retry_moved', 'dup', 'unread', 'move_fail', 'fail', 'left', 'sec', 'move_err')},
                           err=('error' if run.get('err') else None)),   # 오류 원문은 공개하지 않음
          'letter_sent': st_old.get('letter_sent')}
    if a.letter and not st.get('letter_sent') and st['total']:
        t = now()
        p = os.path.join(a.letter, t.strftime('%Y%m%d-%H%M') + '-b-결과-글로벌리서치-첫회차.md')
        k = st['kind']
        lr = st['last_run']
        body = [f'# 글로벌 리서치 폴더 받기 — 서버 첫 회차 숫자 (B 일감 20261212-1225)',
                '- 보낸 곳: b(서버 report-global-sum, 코드 — 토큰 0)', '- 받는 곳: hq', '- 급함: 다음 정기', '- 종류: 결과', '',
                '## 숫자', f"- 훑음 {st['total']}편: 전략·매크로 {k.get('macro', 0)} · 종목 노트 {k.get('note', 0)} · 그 밖 {k.get('other', 0)}",
                f"- 반영완료/글로벌로 옮김 {st['moved']} · 못 옮김 {st['pending_move']}" + (" (리포트함 경로 못 찾음)" if lr.get('move_err') == 'box_path' else ''),
                f"- 종목 노트 티커별 상위 10: " + (' · '.join(f'{t} {n}' for t, n in st['note_tickers_top10'].items()) or '없음'),
                f"- 증권사별: " + ' · '.join(f'{b} {n}' for b, n in st['brokers'].items()),
                f"- 이번 회차: 목록 {lr.get('listed')} · 새로 {lr.get('new')} · 받기 실패 {lr.get('fail')} · 다음 회차로 {lr.get('left')} · {lr.get('sec')}초", '',
                '## 막힌 것과 대안', ('- 옮기기가 안 됨 — 리포트함 전체 경로(REPORT_BOX_PATH)를 서버 rclone 기준으로 맞추면 다음 회차에 장부의 못 옮긴 것부터 다시 옮김'
                                    if st['pending_move'] else '- 없음')]
        os.makedirs(a.letter, exist_ok=True)
        open(p, 'w', encoding='utf-8').write('\n'.join(body) + '\n')
        st['letter_sent'] = p
        print('편지', p)
    jsave(a.out, st)
    print(summary_line(a.ledger))


def selftest():
    roster = {'NVDA', 'AVGO', 'MU', 'T', 'COST', 'DELL', 'TSM', 'GOOGL'}
    nm = {'엔비디아': 'NVDA', '브로드컴': 'AVGO', '마이크론': 'MU', '델': 'DELL', '코스트코': 'COST', '알리바바': 'BABA', 'TSMC': 'TSM'}
    cases = [('엔비디아(NVDA): 목표주가 상향', 'note'), ('브로드컴, AI 매출 가이던스 상회', 'note'), ('2027년 미국 주식 전망', 'macro'),
             ('FOMC 리뷰: 연준의 다음 수순', 'macro'), ('알리바바(BABA) 클라우드 성장', 'other'), ('귀주모태(600519 CH) 실적', 'other'),
             ('중국 내수 소비 회복 점검', 'other'), ('AI 모델 경쟁과 데이터센터 투자', 'macro'), ('T 모바일 아님: AT&T (T) 배당', 'note'),
             ('Credit Weekly: 스프레드 축소', 'macro'), ('MU 실적 미리보기', 'note'), ('중국 경기와 글로벌 수요', 'macro'), ('Okta 3분기 실적: 가이던스 상향', 'other'), ('엔비디아·브로드컴과 2027 AI 전망', 'macro'), ('4분기 실적 시즌 점검', 'macro'), ('모델 경쟁 심화', 'macro')]
    bad = 0
    for t, want in cases:
        k, tt, _ = classify(t, '', roster, nm)
        if k != want:
            bad += 1
            print('틀림', t, k, tt, '←', want)
    r, tg = rating_target('투자의견: 매수(Buy) 유지, 목표주가 $220 → $250 상향')
    if r != '매수' or not tg or tg['value'] != 250 or tg['from'] != 220:
        bad += 1; print('의견·목표가 틀림', r, tg)
    r, tg = rating_target('Rating: Hold | Price Target: US$95')
    if r != '중립' or not tg or tg['value'] != 95:
        bad += 1; print('의견·목표가 틀림2', r, tg)
    if parse_name('20261208_스티펠_엔비디아(NVDA) 목표가 상향.pdf')[:2] != ('2026-12-08', '스티펠'):
        bad += 1; print('이름 틀림')
    print('셀프테스트', '통과' if not bad else f'실패 {bad}')
    return bad


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run'); r.add_argument('--ledger', required=True); r.add_argument('--max', type=int, default=400)
    r.add_argument('--minutes', type=float, default=35); r.add_argument('--no-move', action='store_true'); r.add_argument('--dry', action='store_true')
    s = sub.add_parser('summary'); s.add_argument('--ledger', required=True); s.add_argument('--out', required=True); s.add_argument('--letter', default='')
    c = sub.add_parser('classify'); c.add_argument('names', nargs='+')
    sub.add_parser('selftest')
    sub.add_parser('line').add_argument('--ledger', required=True)
    a = ap.parse_args()
    if a.cmd == 'run':
        sys.exit(cmd_run(a))
    if a.cmd == 'summary':
        cmd_summary(a)
    elif a.cmd == 'line':
        print(summary_line(a.ledger))
    elif a.cmd == 'classify':
        roster, nm = names()
        for n in a.names:
            d, b, t = parse_name(n)
            print(classify(t, '', roster, nm, b), '|', d, b, t)
    else:
        sys.exit(1 if selftest() else 0)


if __name__ == '__main__':
    main()
