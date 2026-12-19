#!/usr/bin/env python3
"""아침 자료 준비표 + 예비 회차 + 아침 점검 (O-hq-재발방지, 2026-12-01 선생님 07:12 "내일부터 동일한 실수 없게 관리").

12/1 사고: Picker가 장중(마감 1시간 전)에 만든 판을 종가 판으로 여겨 06:35 판을 건너뛰었고, CNN 공포·탐욕(풍향계 06:55 입력)·
마감 숫자 일부가 Paper 굳힘(06:32) 뒤에 들어와 반영되지 않은 채 발행됐다. 누가 무엇을 언제 받았는지 한 표로 남기고,
정시에 안 온 것은 서버 작업을 다시 줄 세우고(예비 회차), 07:15에 점검해 문제가 있으면 지휘 본부를 바로 깨운다.

  python3 core/fresh/ready.py                준비표만 core/fresh/ready-<날짜>.json
  python3 core/fresh/ready.py --retry        + 빠진·늦은 것을 서버 작업으로 다시 줄 세움(하루 작업당 한 번)
  python3 core/fresh/ready.py --audit        + 문제가 있으면 core/signal/hq/inbox/ 에 편지(높음 = 급함: 즉시)
  --date YYYY-MM-DD  (시험용, 기본 오늘 KST)   --dry  (파일·편지·줄 세우기 없이 출력만)

표에 "handled": "<누가·무엇>"을 적어 두면(실행기·지휘 본부) 그날 점검은 편지를 다시 쓰지 않는다.
항목 상태: ok · late(왔지만 기한 뒤) · missing(아직 없음) · bad(왔지만 비었거나 오류) · skip(오늘 해당 없음)
읽기: 공개 저장소는 seoks.app → 공개 주소 → API(ghfetch), 비공개 news-data는 API(토큰). 커밋 시각은 API commits.
Paper·Bridge 제작은 이 표를 읽어 빠진 것을 판에 밝히고, 굳힘 뒤 들어온 것이 있으면 수정판을 낸다(EDITOR.md·RUN.md).
"""
import datetime as dt, json, os, subprocess, sys, urllib.parse, urllib.request
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'core', 'tools'))
import ghfetch  # noqa: E402

KST, ET = ZoneInfo('Asia/Seoul'), ZoneInfo('America/New_York')
OWNER = 'hangseokemail-spec'
CAL = json.load(open(os.path.join(ROOT, 'core', 'calendar.json'), encoding='utf-8'))['us']
CLOSED = CAL.get('closed') or {}
args = sys.argv[1:]
DRY = '--dry' in args
D = args[args.index('--date') + 1] if '--date' in args else dt.datetime.now(KST).strftime('%Y-%m-%d')
DAY = dt.date.fromisoformat(D)
NOW = dt.datetime.now(KST)


def us_open(d):
    return d.weekday() < 5 and d.isoformat() not in CLOSED


def prev_us(d):
    d -= dt.timedelta(days=1)
    while not us_open(d):
        d -= dt.timedelta(days=1)
    return d


U = prev_us(DAY)                      # 오늘 아침 판들이 다뤄야 할 미국 장 날짜
EDITION = us_open(DAY - dt.timedelta(days=1))   # Paper: 바로 전날(미국 날짜) 정규장이 열렸을 때만(화~토, edition_day.py와 같은 뜻)
close_hm = CAL.get('half_close', '13:00') if U.isoformat() in (CAL.get('half_days') or []) else CAL.get('close', '16:00')
US_CLOSE = dt.datetime.combine(U, dt.time(*map(int, close_hm.split(':'))), ET).astimezone(KST)


def at(hm):
    return dt.datetime.combine(DAY, dt.time(*map(int, hm.split(':'))), KST)


def _tok():
    return os.environ.get('GITHUB_TOKEN') or os.environ.get('GH_TOKEN') or ''


def api(path, anon=False):
    h = {'User-Agent': 'seoks-ready', 'Accept': 'application/vnd.github+json'}
    if _tok() and not anon:
        h['Authorization'] = 'Bearer ' + _tok()
    try:
        with urllib.request.urlopen(urllib.request.Request('https://api.github.com/' + path, headers=h), timeout=30) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        if e.code in (401, 403) and not anon:
            return api(path, anon=True)
        return None
    except Exception:
        return None


def raw(repo, path, ref='main'):
    """파일 내용(JSON) — 비공개도 API 토큰으로."""
    h = {'User-Agent': 'seoks-ready', 'Accept': 'application/vnd.github.raw'}
    if _tok():
        h['Authorization'] = 'Bearer ' + _tok()
    u = f'https://api.github.com/repos/{OWNER}/{repo}/contents/{urllib.parse.quote(path)}?ref={ref}'
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers=h), timeout=30) as r:
            return json.loads(r.read())
    except Exception:
        try:
            return ghfetch.get_json(f'https://raw.githubusercontent.com/{OWNER}/{repo}/{ref}/{path}')
        except Exception:
            return None


def committed(repo, path, ref='main', first=False):
    """그 파일이 오늘(KST) 마지막으로(first=True면 처음) 커밋된 시각(KST) — 없으면 None."""
    q = urllib.parse.urlencode({'path': path, 'sha': ref, 'per_page': 100 if first else 1, 'since': at('00:00').astimezone(dt.timezone.utc).isoformat()})
    c = api(f'repos/{OWNER}/{repo}/commits?{q}')
    if not c:
        return None
    return dt.datetime.fromisoformat(c[-1 if first else 0]['commit']['committer']['date'].replace('Z', '+00:00')).astimezone(KST)


ITEMS = []


def item(id_, app, need_by, status, detail='', got=None, retry=None, sev='high', used_by=''):
    nb = at(need_by)
    if status == 'ok' and got and got > nb + dt.timedelta(minutes=2):
        status = 'late'
    if status == 'missing' and NOW < nb:
        status = 'wait'           # 아직 기한 전
    ITEMS.append({'id': id_, 'app': app, 'need_by': need_by, 'status': status, 'detail': detail,
                  'at': got.strftime('%H:%M') if got else None, 'retry': retry, 'sev': sev, 'used_by': used_by})


def paper_items():
    if not EDITION:
        item('paper', "Seok's Paper", '07:00', 'skip', f'오늘은 발행일 아님(미국 {D} 전날 휴장)', sev='low')
        return
    rd = f'data/raw/{D}'
    tg = raw('news-data', f'{rd}/telegram.json')
    n = len((tg or {}).get('messages') or (tg or {}).get('items') or []) if isinstance(tg, dict) else (len(tg) if isinstance(tg, list) else 0)
    item('tg', '텔레그램(Paper 재료)', '04:20', 'missing' if tg is None else ('ok' if tg else 'bad'),
         f'{n}건' if n else '', committed('news-data', f'{rd}/telegram.json'), 'nd-telegram', used_by='paper')
    fv = raw('news-data', f'{rd}/finviz.json')
    item('collect', 'Finviz·시장·실적 수집', '04:45', 'missing' if fv is None else 'ok', '',
         committed('news-data', f'{rd}/finviz.json', first=True), 'nd-collect', used_by='paper')
    # 12/13 레딧 조사 없앰(D-hq-2026-12-13-4) — nd-research-gpt 꺼짐(GPT 조사원 함께), X(그록)로 대체
    item('research_gpt', 'GPT 조사원', '04:55', 'skip', '12/13 꺼짐(레딧 조사와 같은 작업 — X 그록으로 대체)', sev='low', used_by='paper')
    item('reddit', '레딧', '05:45', 'skip', '12/13 없앰(X 그록으로 대체)', sev='low', used_by='paper')
    mk = raw('news-data', f'{rd}/markets.json') or {}
    mt = (mk.get('^GSPC') or {}).get('time', '')
    got = committed('news-data', f'{rd}/markets.json')
    st = 'ok' if mt >= U.isoformat() and got and got >= US_CLOSE else ('missing' if NOW >= US_CLOSE else 'wait')
    item('close', '미국 마감 숫자(nd-close)', '06:12', st, f'S&P 기준일 {mt or "없음"} · 미국 마감 {US_CLOSE:%H:%M}', got, 'nd-close', used_by='paper')
    prev = (DAY - dt.timedelta(days=1)).isoformat()
    x = raw('news-data', f'data/raw/{prev}/x_evening.json')
    item('x_hk', 'X 그록 본판 → news-data x_evening(받기 예약 04:35, 12/12 그록 전담)', '04:50', 'ok' if x else 'missing', f'{prev} 저녁', None, None,
         sev='mid', used_by='brief 아침 소화')


def wind_items():
    try:
        lt = ghfetch.get_json('https://hangseokemail-spec.github.io/seoks/data/latest.json')
    except Exception:
        lt = None
    got = committed('seoks', 'data/latest.json', first=True)
    st = 'missing' if not lt else ('ok' if lt.get('date', '') >= U.isoformat() else 'missing')
    item('wind', '증시 풍향계 숫자판', '06:30', st, f'date {(lt or {}).get("date")}', got, None, used_by='paper,bridge')
    asof = ((lt or {}).get('asof') or {})
    fg_got = committed('seoks', 'data/manual.json')
    fg_ok = asof.get('fg', '') >= U.isoformat()
    # O-hq-12월2일준비 ④(12/1 공포·탐욕 31이 Paper 굳힘 뒤 06:55에 들어옴): 06:25까지 그날 값이 없으면 Paper·풍향계 모두 '전날 값(날짜 표기)'으로 굳힌다.
    # 늦게 오면 수정판 없이 이 표에만 남긴다 — no_rev: 수정판 후보(paper_rev)·아침 점검 편지에서 뺀다.
    late_fg = fg_ok and fg_got and fg_got > at('06:27')
    det = (f'fg {asof.get("fg")}' + (' · 06:25 뒤 도착 — 판은 전날 값(날짜 표기)으로 굳힘, 수정판 없음(준비표에만)' if late_fg else '')
           + ('' if fg_ok else ' · 그날 값 없음 → 전날 값(날짜 표기)으로 굳힘(규칙대로, 수정판 없음)'))
    item('wind_fg', 'CNN 공포·탐욕(06:25 굳힘 — 없으면 전날 값·날짜 표기)', '06:25', 'ok' if fg_ok else 'missing',
         det, fg_got if fg_ok else None, None, sev='low', used_by='paper,bridge')
    ITEMS[-1]['no_rev'] = ITEMS[-1]['table_only'] = True


def picker_items():
    top = raw(ROOT_REPO, 'chart/data/top10.json') or {}
    made = top.get('made')
    md = dt.datetime.fromisoformat(made.replace('Z', '+00:00')).astimezone(KST) if made else None
    if top.get('asof', '') < U.isoformat():
        st, det = 'missing', f'asof {top.get("asof")}'
    elif md and md < US_CLOSE + dt.timedelta(minutes=3):
        st, det = 'bad', f'asof {top.get("asof")}인데 {md:%H:%M}(마감 {US_CLOSE:%H:%M} 전) 장중 판'
    else:
        st, det = 'ok', f'asof {top.get("asof")}'
    item('picker', 'Picker TOP10 종가 판정', '06:45', st, det, md, 'chart-daily', used_by='bridge')
    # 전 종목 기술적 분석(O-picker-전종목실시간 4, 12/2 선생님 "기술적 분석은 s&P500안의 기업 다 실시간으로"):
    # index.json 목록(전 종목 약 524)과 장중 intraday.json 목록이 모두 차 있고 기준일이 그날인가 — 묵은 종목 수를 detail에
    ix = raw(ROOT_REPO, 'chart/data/index.json') or {}
    n_ix = len(ix.get('list') or [])
    iv = raw(ROOT_REPO, 'chart/data/intraday.json') or {}
    n_iv = len(iv.get('list') or [])
    if ix.get('asof', '') < U.isoformat():
        st2 = 'missing'
    elif n_ix < 480:
        st2 = 'bad'
    else:
        st2 = 'ok'
    det2 = f'종목 {n_ix}개 기준일 {ix.get("asof")} · 장중 판 {n_iv}개({iv.get("asof")})' + (' · 전 종목이 아님(480 미만)' if st2 == 'bad' else '')
    item('picker_all', 'Picker 전 종목 기술적 분석(S&P 500 + 상위 100)', '06:45', st2, det2, md if st2 == 'ok' else None, 'chart-daily',
         sev='mid', used_by='picker 화면')


def fresh_items():
    """stock·TOP100·기타는 신선도 감시(core-fresh 06:45·07:40)의 판정을 그대로 옮긴다."""
    try:
        st = json.load(open(os.path.join(HERE, 'status.json'), encoding='utf-8'))
    except (OSError, ValueError):
        return
    for f in st.get('items') or []:
        fid = f.get('id', '')
        if fid in ('paper', 'seokonomy', 'wind', 'chart', 'picker') or fid.startswith('wind'):
            continue
        s = f.get('state', '')
        if s in ('late', 'unknown'):
            item('fresh:' + fid, f.get('app', fid), '06:55', 'missing' if s == 'late' else 'bad',
                 f'{s} · 있어야 할 날 {f.get("expected")} · 실제 {f.get("actual")} {f.get("msg", "")}'.strip(), None, None, sev='mid')


def paper_published():
    if not EDITION:
        return
    prog = raw('news-data', f'data/state/edition_progress/{D}.json') or {}
    hist = {h.get('stage'): h.get('at') for h in prog.get('history') or []}
    try:
        idx = ghfetch.get_json('https://hangseokemail-spec.github.io/news/data/index.json')
    except Exception:
        idx = {}
    ok = (idx or {}).get('latest') == D
    ed = {}
    if ok:
        try:
            ed = ghfetch.get_json(f'https://hangseokemail-spec.github.io/news/data/editions/{D}.json')
        except Exception:
            ed = {}
    upd = (ed or {}).get('updated') or ''
    st = 'ok' if ok and '비상판' not in upd else ('bad' if ok else 'missing')
    item('paper_pub', "Seok's Paper 발행", '07:00', st, f'굳힘 {str(hist.get("굳힘", ""))[11:16]} · 발행 {str(hist.get("발행", ""))[11:16]}' + (f' · {upd}' if upd else ''),
         None, None)
    # 굳힘 뒤에 들어온 재료 → 수정판 후보
    fz = hist.get('굳힘')
    if fz:
        fz = dt.datetime.fromisoformat(fz)
        after = [i for i in ITEMS if 'paper' in i['used_by'].split(',') and i['at'] and at(i['at']) > fz and not i.get('no_rev')]   # 'a·b·paper(전환 뒤)'처럼 쓰지 않는 칸은 빼고(12/1 공동 시세 풀이 수정판 후보로 잡힌 일)
        if after:
            item('paper_rev', 'Paper 수정판 후보', '07:15', 'bad',
                 '굳힘 뒤 들어온 재료: ' + ', '.join(f'{i["app"]} {i["at"]}' for i in after), None, None, sev='high')


def bridge_items():
    if NOW < at('08:35'):
        return
    hub = raw(ROOT_REPO, 'core/bridge/hub.json') or {}
    item('bridge_pub', "Seok's Bridge 발행", '08:30', 'ok' if hub.get('date') == D else 'missing', f'hub.json {hub.get("date")}', None, None)


ROOT_REPO = 'hangseokemail-spec.github.io'
BRIEF_START = '2026-12-08'


def report_card_item():
    """12/10 렌즈 늦음(일감 20261210-1136): 어제 고른 리포트(비공개 원장 reports/daily10/<어제>.json) 중 카드가 안 된 수.
    0이 아니거나 어제 선정 기록이 없으면(report-pick 실패) bad — 렌즈가 어제 논리를 넘기기 전에 알아챈다. 제목은 쓰지 않고 수만."""
    y = (dt.date.fromisoformat(D) - dt.timedelta(days=1)).isoformat()
    day = raw('seoks-ledger', f'reports/daily10/{y}.json')
    if day is None:
        item('report_card', '리포트 카드(어제 고른 것)', '07:15', 'bad', f'reports/daily10/{y}.json 없음 — report-pick 실패·시간 초과?', None, None, sev='low', used_by='brief')
        return
    ids = [r.get('id') for r in day.get('picks', []) if r.get('id')]
    cards = (raw('seoks-ledger', 'reports/cards/index.json') or {}).get('cards', {})
    to_b = {x.get('id') for x in (raw('seoks-ledger', 'reports/cards/backlog.json') or {}).get('items', []) if x.get('handoff')}
    miss = [i for i in ids if i not in cards and i not in to_b]   # card.py --check와 같은 기준(계정 B 넘김 제외)
    nb = len([i for i in ids if i not in cards and i in to_b])
    item('report_card', '리포트 카드(어제 고른 것)', '07:15', 'bad' if miss or len(ids) < len(day.get('picks', [])) else 'ok',
         f'{y} 고름 {len(ids)}편 · 카드 안 된 것 {len(miss)}편' + (f' · 계정 B 대기 {nb}편' if nb else '') + (' · 드라이브 정리 미룸' if day.get('tidy') == 'pending' else ''), None, None, sev='low', used_by='brief')


def brief_items():
    # 석스 브리프 공개(화~토 08:30, 창간호 12/8만 마감 12:00 — core/brief/CONTRACT.md 5절)
    due = '12:00' if D == BRIEF_START else '08:30'
    hub = raw(ROOT_REPO, 'core/brief/hub.json') or {}
    # 12/10 석스님 '렌즈가 어제 판 그대로' — Lens 날짜가 오늘이 아니면 bad(서버 report-lens 00:10·03:50)
    ln = raw(ROOT_REPO, 'core/brief/lens/latest.json') or {}
    item('brief_lens', '석스 브리프 Lens', '07:15', 'ok' if ln.get('date') == D else 'bad',
         f'lens/latest.json {ln.get("date")}' + (f' (넘김 {ln.get("carried_from")})' if ln.get('carried_from') else ''), None, None, sev='low', used_by='brief')
    report_card_item()
    ok = hub.get('date') == D
    if not ok and NOW < at(due) + dt.timedelta(minutes=5):
        return   # 마감+5분 전에는 아직 안 나왔어도 문제로 치지 않음
    item('brief_pub', '석스 브리프 발행', due, 'ok' if ok else 'missing', f'hub.json {hub.get("date")} {hub.get("label", "")}'.strip(), None, None)


def feed_items():
    """항목마다 따로 — 하나가 깨져도 준비표 전체가 죽지 않게(페이블 2차 6)."""
    for f in (_feed_core, earn_judge_item, seokonomy_item):
        try:
            f()
        except Exception as e:
            item('feed:' + f.__name__.strip('_'), f'준비표 항목 검사 실패({f.__name__})', '07:15', 'bad', type(e).__name__, None, None, sev='low')


def _feed_core():
    """12/14 금융고리 2차(석스님 09:40 "그록·리포트 읽는 정보·브리프·석코노미도 모두 연동"): 브리프·석코노미가 읽는 그록·리서치·레이더 재료와
    보유 실적 → 판단 준비를 아침 표에 올린다. 공개 표라 이름·숫자 없이 수만."""
    ymd = D.replace('-', '')
    # ① 그록 본판(허브 core/grok/inbox → 받기 예약이 done으로 옮김)
    g = raw(ROOT_REPO, f'core/grok/inbox/done/{D}.json')
    gi = None if g else raw(ROOT_REPO, f'core/grok/inbox/{D}.json')
    if g:
        st, det = 'ok', '받음' + (' · 일부(partial)' if isinstance(g, dict) and g.get('partial') else '')
    elif gi:
        st, det = 'bad', '본판은 왔는데 받기 예약(04:35)이 안 옮김 — 늦게 왔거나 예약이 놓침, 아침 소화에 X 빠짐'
    else:
        st, det = 'missing', '본판 없음 — 그록 자동화 확인'
    item('grok_main', '그록 X 본판(core/grok/inbox, 04:30까지)', '04:50', st, det, None, 'grok-main-pull' if gi else None, sev='mid', used_by='brief 아침 소화')
    # ② 그록 X 반응 묶음(grok-x-pull 05:40~06:40 — 핫이슈 '시장 반응' 후보). 06:40 회차가 '안 옴'을 써야 정상 — 파일조차 없으면 작업이 안 돈 것
    gx = raw(ROOT_REPO, f'core/agents/grokchat/x/{ymd}.json')
    if gx is None:
        st, det = 'missing', '확인 파일 없음 — grok-x-pull이 안 돌았거나 실패'
    elif not gx.get('got'):
        st, det = 'bad', str(gx.get('why') or '안 옴')[:80]
    elif not gx.get('use'):
        st, det = 'bad', '받았지만 주소 확인 실패 — 그날 그록 재료 안 씀'
    else:
        st, det = 'ok', f"게시물 {gx.get('items_with_url')}개 · 확인 통과"
    item('grok_x', '그록 X 반응(브리프 시장 반응 후보)', '06:45', st, det, None, 'grok-x-pull', sev='low', used_by='brief')
    # ③ 하루 1장 글로벌 리서치(비공개 원장 research/www/sheets/<날짜>.html — 예약 05:47, research-sync가 서버로)
    try:
        c = api(f'repos/{OWNER}/seoks-ledger/contents/research/www/sheets/{ymd}.html')
        ok = isinstance(c, dict) and c.get('type') == 'file'
    except Exception:
        ok = False
    item('research', '하루 1장 글로벌 리서치(research.seoks.app)', '06:30', 'ok' if ok else 'missing',
         '오늘 장 있음' if ok else '오늘 장 없음 — 예약 「하루 1장 글로벌 리서치」 확인', None, None, sev='mid', used_by='research 화면')
    # ④ 실적 레이더 어닝콜 묶음(radar/handoff.json — 브리프 earn·석코노미·TOP100이 읽음). 레이더가 새로 그릴 때마다 — 3일 넘게 그대로면 의심
    h = raw(ROOT_REPO, 'radar/handoff.json') or {}
    try:
        age = (NOW - dt.datetime.fromisoformat(h.get('built'))).total_seconds() / 3600
    except Exception:
        age = None
    item('radar_handoff', '실적 레이더 어닝콜 묶음(브리프 earn 재료)', '07:00',
         'missing' if age is None else ('ok' if age <= 72 else 'bad'),
         f"{age:.0f}시간 전 · {h.get('n')}곳" if age is not None else 'handoff.json 없음', None, 'radar-rebuild', sev='low', used_by='brief,seokonomy')
    # ⑤ 레이더 → 받는 곳 고리(core/radar/flow_check.py, 서버 radar-flow-check — 12/20 석스님 '고리가 매끄럽게 … 같은 오류 또 발생하지 않도록')
    fl = raw(ROOT_REPO, 'core/ops/radar_flow.json') or {}
    fbad = [c['name'] for c in fl.get('checks') or [] if c.get('state') == 'bad']
    fweak = [c['name'] for c in fl.get('checks') or [] if c.get('state') == 'warn']
    item('radar_flow', '실적 레이더 → 브리프·석코노미·TOP100 고리', '07:10',
         'missing' if not fl else ('bad' if fbad else 'ok'),
         ('점검 기록 없음' if not fl else (f"끊김 {len(fbad)}: {', '.join(fbad)[:120]}" if fbad else '모두 이어짐') + (f" · 약함 {len(fweak)}" if fweak else '')),
         None, 'radar-flow-check', sev='mid', used_by='brief,seokonomy,top100')


def seokonomy_item():
    """석코노미(토 08:35 제작 → 일 06:50 잠금 · 07:00 공개) 재료 묶음 core/seokonomy/week/<토>-pack.json — 토·일에만.
    pool(토 07:00) 뒤 다시 만들어졌는지(made ≥ 토 07:00)·빠진 재료 칸(missing) 수."""
    if DAY.weekday() not in (5, 6):
        return
    sat = DAY if DAY.weekday() == 5 else DAY - dt.timedelta(days=1)
    pk = raw(ROOT_REPO, f'core/seokonomy/week/{sat.isoformat()}-pack.json')
    if not isinstance(pk, dict):
        item('seokonomy_pack', '석코노미 재료 묶음(pack)', '08:30', 'missing', f'{sat} pack 없음 — seokonomy-pool·pack 확인', None, 'seokonomy-pack', sev='mid', used_by='seokonomy')
        return
    try:
        md = dt.datetime.fromisoformat(str(pk.get('made')))
        md = md if md.tzinfo else md.replace(tzinfo=KST)
    except Exception:
        md = None
    pool_at = dt.datetime.combine(sat, dt.time(7, 0), KST)
    miss = pk.get('missing') or []
    st = 'bad' if (md is None or md < pool_at) else 'ok'
    if st == 'bad' and NOW < at('08:30') and DAY == sat:
        st = 'wait'   # 페이블 2차 5: pool(07:00)→pack이 아직일 수 있는 토요일 아침엔 기한 전 bad로 치지 않음
    item('seokonomy_pack', '석코노미 재료 묶음(pack)', '08:30', st,
         f"만든 때 {md:%m-%d %H:%M}" if md else '만든 때 모름', None, 'seokonomy-pack', sev='mid', used_by='seokonomy')
    ITEMS[-1]['detail'] += f" · 빠진 재료 {len(miss)}칸" + (' · pool(토 07:00) 앞 묶음' if st == 'bad' else '')


def earn_judge_item():
    """⑥ 실적 → 판단 → 브리프 전 준비(12/14 아스트라 10): 보유 종목 실적(core/data/earnings_cal.json)이 지난 5일 안에 나왔으면
    서버 triggers.py가 표결 일감을 냈는지(trig_state earn_vote)·장부 표결(wealth/votes/<티커>.json)이 왔는지. 수만(티커 안 씀)."""
    port = raw('seoks-ledger', 'wealth/db/port.json')
    if not isinstance(port, dict):
        item('earn_judge', '보유 실적 → 표결 준비', '08:10', 'bad', '포트 파생본 못 읽음(비공개 장부 토큰?)', None, None, sev='low', used_by='wealth,brief')
        return
    held = set(port.get('tickers') or [])
    cal = raw(ROOT_REPO, 'core/data/earnings_cal.json') or {}
    cols = cal.get('cols') or []
    rows = [dict(zip(cols, r)) for r in cal.get('rows') or []]
    st = (raw('seoks-ledger', 'wealth/turn/trig_state.json') or {}).get('done') or {}
    soon = past = asked = late = 0
    for r in rows:
        sym, d = r.get('symbol'), r.get('date')
        if sym not in held or not d:
            continue
        try:
            gap = (DAY - dt.date.fromisoformat(str(d)[:10])).days
        except ValueError:   # 한 줄 날짜가 틀려도 검사 전체가 깨지지 않게(12/14 제미나이 두 번째 시각)
            continue
        if -2 <= gap < 0:
            soon += 1
            continue
        if not 1 <= gap <= 5:
            continue
        past += 1
        k = f'earn_vote:{sym}:{d}'
        if k in st:
            asked += 1
            v = raw('seoks-ledger', f'wealth/votes/{sym}.json') or {}
            try:
                at_k = dt.datetime.fromisoformat(str(st[k]))
                at_k = at_k if at_k.tzinfo else at_k.replace(tzinfo=KST)
            except (TypeError, ValueError):
                at_k = None
            try:
                vt = dt.datetime.fromisoformat(str(v.get('at')))
                vt = vt if vt.tzinfo else vt.replace(tzinfo=KST)
                fresh_vote = bool(at_k) and vt >= at_k - dt.timedelta(minutes=5)
            except Exception:
                fresh_vote = False
            if not fresh_vote and (at_k is None or NOW - at_k > dt.timedelta(hours=12)):
                late += 1
        elif gap >= 3:
            late += 1   # 실적 뒤 첫 종가가 지났는데 표결 일감이 안 나감(3일 — 금요일 휴장이 끼어도 오경보 없게, 페이블 2차 6)
    det = f'곧 실적 {soon} · 지난 5일 실적 {past} · 표결 일감 {asked} · 밀림 {late}'
    item('earn_judge', '보유 실적 → 종목 표결 준비(자산관리사·브리프)', '08:10', 'bad' if late else 'ok', det, None, None, sev='mid', used_by='wealth,brief')


def retry(path):
    done = set()
    try:
        done = set(json.load(open(path, encoding='utf-8')).get('retried') or [])
    except (OSError, ValueError):
        pass
    new = []
    for i in ITEMS:
        j = i.get('retry')
        # 기한(need_by) 전의 bad는 다시 줄 세우지 않는다(12/4 아침 점검: 04:53에 미국 마감 전 top100-daily를 돌려
        # daily 칸을 써 버려 06:52 정시 판이 건너뛰고, 'retried'에 들어가 기한 뒤 재시도도 막힘 — 12/3·12/4 두 번)
        if j and i['status'] in ('missing', 'bad') and j not in done and NOW >= at(i['need_by']):
            if not DRY:
                subprocess.run([sys.executable, os.path.join(os.environ.get('RUNNER_HUB', ROOT), 'core', 'runner', 'runner.py'), 'queue', j,
                                '--root', os.environ.get('RUNNER_ROOT', '/srv/seoks')])
            new.append(j)
            i['retried'] = NOW.strftime('%H:%M')
    return sorted(done | set(new)), new


def letter(rep):
    probs = [i for i in ITEMS if i['status'] in ('missing', 'bad', 'late') and not i.get('table_only')]   # table_only(공포·탐욕)는 표에만
    if not probs:
        return None
    high = [i for i in probs if i['sev'] == 'high']
    hm = NOW.strftime('%H%M')
    p = os.path.join(ROOT, 'core', 'signal', 'hq', 'inbox', f'{D.replace("-", "")}-{hm}-아침점검.md')
    rows = '\n'.join(f'- {i["app"]}: {i["status"]} — {i["detail"]}' + (f' (받은 시각 {i["at"]}, 기한 {i["need_by"]})' if i['at'] else f' (기한 {i["need_by"]})')
                     + (f' · 다시 줄 세움 {i["retried"]}' if i.get('retried') else '') for i in probs)
    if D >= BRIEF_START:   # 12/13 W50: 옛 Paper·Bridge 틀 → 브리프·석코노미 기준
        todo = ('아래 빠지거나 늦은 자료를 고친다. 석스 브리프는 08:20 잠금 전이면 원천을 고쳐 다음 회차에 들어가게 하고, 공개 뒤 판결을 바꿀 '
                '자료면 낮 개정판 규칙(core/brief/RUN-front.md — 하루 1번, 13:00 KST 전)대로, 석코노미(일 07:00)는 RUN-weekly 시각표대로 한다. '
                '아침 정시 창(08:45 전)에는 발행을 방해하지 않는 범위에서만.')
    else:
        todo = ("아래 빠지거나 늦은 자료를 고치고, 굳힘 뒤 들어온 재료가 있으면 그 판의 수정판 규칙(Paper EDITOR.md ★ 블록 '수정판', Bridge RUN.md 1절)대로 "
                '수정판을 내게 주문서 실행기를 바로 실행한다. 아침 정시 창(08:45 전)에는 발행을 방해하지 않는 범위에서만.')
    body = f"""# 아침 점검 {D} {NOW:%H:%M} — 문제 {len(probs)}건(높음 {len(high)})

- 보낸 곳: 서버 morning-audit
- 받는 곳: hq
- 급함: {'즉시' if high else '다음 정기'}
- 할 일: {todo}
- 읽을 파일: core/fresh/ready-{D}.json, core/fresh/status.json
- 마감: {D} 12:00 KST
- 회신 받을 곳: core/orders/replies/

미국 장 날짜 {U} · 미국 마감 {US_CLOSE:%H:%M} KST
{rows}
"""
    if not DRY:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'w', encoding='utf-8').write(body)
    return p, body


def pool_items():
    """공동 시세 풀(O-hq-공동시세풀, core/data/PRICES.md 7절): 일봉 asof = 마지막 미국 거래일인지·묵음·실패, 장중 마지막 시각.
    서버에서는 풀 manifest를 직접, 아니면 허브 요약(core/data/prices/status.json). 전환 전(그림자)이라 sev mid."""
    d, live = {}, {}
    try:
        man = json.load(open(os.path.join(os.environ.get('RUNNER_ROOT', '/srv/seoks'), 'data', 'prices', 'manifest.json'), encoding='utf-8'))
        d, live = (man.get('daily') or {}).get('us') or {}, man.get('live') or {}
    except (OSError, ValueError):
        st = raw(ROOT_REPO, 'core/data/prices/status.json') or {}
        d, live = (st.get('daily') or {}).get('us') or {}, st.get('live') or {}
    got = dt.datetime.fromisoformat(d['at']).astimezone(KST) if d.get('at') else None
    lv = f" · 장중 마지막 {dt.datetime.fromisoformat(live['at']).astimezone(KST):%m-%d %H:%M}" if live.get('at') else ''
    if not d:
        st_, det = 'missing', '아직 일봉 회차 없음'
    elif d.get('asof') == U.isoformat():
        st_, det = 'ok', f"asof {d['asof']} · 묵음 {d.get('stale_n', 0)} · 실패 {d.get('fail_n', 0)}{lv}"
    else:
        st_, det = 'missing', f"asof {d.get('asof')}(기대 {U.isoformat()}) · 묵음 {d.get('stale_n')} · 실패 {d.get('fail_n')}{lv}"
    item('pool', '공동 시세 풀 일봉', '06:30', st_, det, got, 'prices-daily', sev='mid', used_by='picker·stock·top100·bridge·paper·wind(전환 뒤)')
    ITEMS[-1]['no_rev'] = True   # Paper는 아직 풀을 안 씀(전환 O-hq-공동시세풀-2) — 07:40 회차가 굳힘 뒤라 Paper 수정판 후보로 잡히지 않게


def judge_items():
    """판정 앱 가격 날짜(O-hq-시세판정점검, 12/1): 판정·계산에 쓰는 가격이 마지막 미국 거래일(U)인지 앱이 남긴 검사 줄로 본다.
    Picker는 picker_items(장중 판 포함). 검사 줄이 아직 없는 앱(옛 코드로 돈 날)은 'bad'가 아니라 'ok·검사 줄 없음'으로만(첫날 오경보 막기)."""
    u = U.isoformat()
    # Stock — stock/data/meta.json us_expect(YYYYMMDD)·us_stale(미국 주식·ETF)
    m = raw(ROOT_REPO, 'stock/data/meta.json') or {}
    exp, stale = m.get('us_expect'), m.get('us_stale') or []
    if exp is None:
        st, det = ('ok', '검사 줄 없음(옛 수집) · updated ' + str(m.get('updated'))) if m else ('missing', 'meta 못 읽음')
    elif str(exp).replace('-', '') != u.replace('-', ''):
        st, det = 'bad', f'us_expect {exp}(기대 {u})'
    elif stale:
        st, det = 'bad', f'묵은 미국 종목 {len(stale)}개: ' + ', '.join(map(str, stale[:6]))
    else:
        st, det = 'ok', f'us_expect {exp} · 묵음 0'
    item('px:stock', 'Stock 백테스트 가격 날짜', '06:55', st, det, None, 'stock-data', sev='mid', used_by='stock')
    # TOP100 — data 가지 health.json(expected·late) 없으면 quotes.json px_date
    h = raw('top100', 'health.json', ref='data') or {}
    if h:
        late = h.get('late') or []
        st = 'ok' if h.get('expected') == u and len(late) <= 5 else 'bad'
        det = f'expected {h.get("expected")}(기대 {u}) · 늦음 {len(late)}' + (': ' + ', '.join(late[:6]) if late else '')
    else:
        q = raw('top100', 'quotes.json', ref='data') or {}
        pxd = q.get('px_date')
        st, det = ('ok', '검사 줄 없음(옛 수집) · asOf ' + str(q.get('asOf'))) if pxd is None else (('ok' if pxd >= u else 'bad'), f'px_date {pxd}(기대 {u})')
    item('px:top100', 'TOP100 가격 날짜', '07:05', st, det, None, 'top100-daily', sev='mid', used_by='top100,bridge')
    # Bridge 모델 엔진 — core/model/view.json asof·stale·missing_bars
    # 서버 작업 bridge-model이 꺼져 있으면(2026-12-02 협의체 모델 은퇴) 검사하지 않는다 — 12/3 거짓 경보 고침
    jobs = raw(ROOT_REPO, 'core/runner/jobs.json') or {}
    jl = jobs.get('jobs', jobs) if isinstance(jobs, dict) else jobs
    if isinstance(jl, list) and any(isinstance(j, dict) and j.get('name') == 'bridge-model' and j.get('enabled') is False for j in jl):
        return
    v = raw(ROOT_REPO, 'core/model/view.json') or {}
    miss = v.get('missing_bars') or []
    if v.get('asof') != u:
        st, det = 'missing', f'엔진 asof {v.get("asof")}(기대 {u})'
    elif v.get('stale') or miss:
        st, det = 'bad', f'가격 묵음 · 봉 없음 {", ".join(miss[:6])}'
    else:
        st, det = 'ok', f'엔진 asof {u}'
    item('px:model', 'Bridge 모델 엔진 가격 날짜', '07:35', st, det, None, 'bridge-model', sev='mid', used_by='bridge')


def content_items():
    """내용 기준 검사(O-hq-12월2일준비 ⑤, core/fresh/content.py): 오늘 판의 지표별 값·asof가 기대 날짜와 맞나.
    오늘 판만(Paper·Bridge = 오늘 발행, 풍향계 = 오늘 다룰 미국 장 U) — 지난 판의 문제로 오늘 편지를 다시 쓰지 않게.
    warn → bad(sev는 content가 정함: 숫자 high, 공포·탐욕 mid — ④ 늦으면 전날 값으로 굳히고 준비표에만)."""
    try:
        sys.path.insert(0, HERE)
        import content
        rows = content.rows(NOW)
    except Exception as e:
        item('content', '내용 검사', '07:15', 'bad', f'검사 실패: {type(e).__name__}', None, None, sev='low')
        return
    want = {'paper': D, 'bridge': D, 'wind': U.isoformat()}
    need = {'paper': '07:00', 'bridge': '08:30', 'wind': '06:30'}
    for r in rows:
        own = r.get('owner')
        if own not in want or r.get('pub') != want[own] or r.get('state') == 'skip':
            continue
        if own == 'bridge' and '--audit' not in args:
            continue
        item(r['id'], r['app'], need[own], 'ok' if r['state'] == 'ok' else 'bad',
             r.get('msg') or f'발행 {r.get("actual")} · 기대 {r.get("expected")}', None, None, sev=r.get('sev', 'high'), used_by=own)
        if r['id'].endswith(':fg'):   # ④ 공포·탐욕은 늦으면 전날 값으로 굳히고 표에만(편지·수정판 후보에서 뺌)
            ITEMS[-1]['no_rev'] = ITEMS[-1]['table_only'] = True


FEED_ONLY = ('grok_main', 'grok_x', 'research')   # 일·월 가벼운 회차(12/14 A인계 ④-3 — 준비표 매일로, 그록·리서치만)


def main():
    if '--only' in args and args[args.index('--only') + 1:args.index('--only') + 2] == ['feed']:
        try:
            _feed_core()
        except Exception as e:  # noqa: BLE001
            item('feed:core', '준비표 항목 검사 실패(_feed_core)', '07:15', 'bad', type(e).__name__, None, None, sev='low')
        ITEMS[:] = [i for i in ITEMS if i.get('id') in FEED_ONLY or str(i.get('id', '')).startswith('feed:')]
        return finish()
    paper_items()
    wind_items()
    picker_items()
    fresh_items()
    pool_items()
    judge_items()
    feed_items()
    content_items()
    if '--audit' in args:
        if D >= BRIEF_START:   # 12/8 석스 브리프 전환 — 옛 Paper·Bridge는 내지 않으니 브리프 공개만 본다(RUNBOOK 맨 위 결정)
            brief_items()
        else:
            paper_published()
            bridge_items()
    return finish()


def finish():
    path = os.path.join(HERE, f'ready-{D}.json')
    rep = {'date': D, 'us_date': U.isoformat(), 'us_close_kst': US_CLOSE.strftime('%H:%M'), 'edition': EDITION,
           'made': NOW.strftime('%Y-%m-%d %H:%M KST'), 'items': ITEMS}
    try:
        old = json.load(open(path, encoding='utf-8'))
        rep['runs'] = (old.get('runs') or [])[-20:]
        rep['retried'] = old.get('retried') or []
        if old.get('handled'):
            rep['handled'] = old['handled']   # 지휘 본부·실행기가 이미 맡았으면 편지를 다시 쓰지 않는다
    except (OSError, ValueError):
        rep['runs'], rep['retried'] = [], []
    if '--retry' in args:
        rep['retried'], new = retry(path)
        if new:
            print('다시 줄 세움:', ', '.join(new))
    cnt = {}
    for i in ITEMS:
        cnt[i['status']] = cnt.get(i['status'], 0) + 1
    rep['summary'] = ' · '.join(f'{k} {v}' for k, v in sorted(cnt.items()))
    rep['runs'].append({'at': NOW.strftime('%H:%M'), 'mode': 'audit' if '--audit' in args else ('retry' if '--retry' in args else 'ready'), 'summary': rep['summary']})
    if '--audit' in args and rep.get('handled'):
        print('이미 맡음:', rep['handled'])
    elif '--audit' in args:
        r = letter(rep)
        if r:
            rep['letter'] = os.path.relpath(r[0], ROOT)
            print(r[1])
    if not DRY:
        json.dump(rep, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for i in ITEMS:
        print(f'{i["status"]:7} {i["app"]} — {i["detail"]} (받음 {i["at"]}, 기한 {i["need_by"]})')
    print('요약:', rep['summary'])


if __name__ == '__main__':
    main()
