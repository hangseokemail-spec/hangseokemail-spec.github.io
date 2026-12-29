#!/usr/bin/env python3
"""AI 연합 작업실 — 화면이 읽는 상태 파일(state.json) 만들기. 모델을 부르지 않는 순서 코드.

석스님 2026-12-18 04:54 "정말 현재 각 AI들이 뭘 하고 있는지 정확하게 알 수 있게", 05:05 "탭은 프로젝트 별로 … 얼마나 일이 남았나
… 몇 개의 일이 동시에 진행되고 있는지 한 화면에서". 읽는 곳(모두 공개 허브 안 — 비공개 장부 내용은 쓰지 않는다):
  core/agents/tasks/req/*.json · out/*      아스트라(GPT)·네온(제미나이) 일감 — 받음/끝남, 제목, 끝난 시각
  core/agents/gemchat/state.json             제미나이 채팅 통로에 보낸 일
  core/agents/grokchat/board.md              그록봇 판 — 열린 질문
  core/agents/muse/state.json                뮤즈 — 보냄/받음/깨움 대기
  core/workroom/live/<id>.json               (선택) 각 구성원이 직접 남기는 한 줄 {state, kind, task, project, at, repo?, files?[], why?, model?, use?{pct,label}}
                                             — 대장·클로드·피클·Dot·Vooy는 이 파일이 생기면 그때부터 '실제'로 보인다
  core/workroom/join/*.json                  새 계정 연결 신청(화면 '새 계정 연결' 단추가 만든 것)
  (idle_suggest.py)                          쉬는 동료 → 맡길 만한 일 — state.idle과 core/workroom/idle_suggest.json(12/19)
쓰는 곳: --out (기본 core/workroom/state.json). 바뀐 것이 없으면 쓰지 않는다(종료 코드 3).
"""
import argparse, glob, json, os, re, subprocess, sys
from datetime import datetime, timedelta, timezone

KST = timezone(timedelta(hours=9))
NOW = datetime.now(KST)
STUCK_DROP_H = 6           # 받은 지 이만큼 지나도 답 없는 일감은 '못 끝냄'으로 끝 칸(경고 띠에서 내림)
PIPE_DOWN_MIN = 60          # 통로 전체가 이만큼 결과를 못 내면 '통로 멈춤'(AI 탓 아님)
STUCK_GRACE_MIN = 10        # 일감 시한을 넘긴 뒤 '멈춤 의심'까지 여유(분) — 오르카 stuck_timeout
SLOW_CHANNEL_H = 4          # 그록봇 판·뮤즈처럼 사람이 깨우는 통로의 '무소식' 기준(시간)
STUCK_PAT = re.compile(r'로그인|login|auth|401|403|permission|권한|rclone|quota|한도|rate.?limit', re.I)   # 오르카 stuck_text_patterns
ME_PAT = re.compile(r'로그인|login|not authenticated|401|비밀번호|승인', re.I)   # 그중 석스님 손이 필요한 것만(나머지는 서버가 다시 시도)
READY_WHO = {'grok_': 'grok', 'x_hk': 'grok'}   # 아침 준비 점검 칸 → 구성원
PROJ = [  # 제목·id 낱말 → 프로젝트(탭) 이름. 위에서부터 먼저 맞는 것
    (r'상황실|작업실|workroom', '상황실'), (r'레이더|radar|어닝|earn', '실적 레이더'), (r'석코노미|seokonomy|잡지검토', '석코노미'),
    (r'브리프|brief|풍향|wind|turnpts', '석스 브리프'), (r'nova|노바', 'Nova'), (r'점선면', '점선면 개편'),
    (r'13f|guru|구루', '구루들의 생각'), (r'wealth|자산|포트|port', '자산관리사'), (r'rival|council|협의체|brain', '협의체'),
]
MEDIA = r'노래|음악|음원|작곡|작사|가사|수노|suno|멜로디|bgm|배경 ?음악|효과음|영상|쇼츠|뮤비|비디오|렌더|render|ffmpeg|자막|편집본|촬영|film|video|music|movie'
# 12/20 석스님 "영상을 만들면 음악·영상실로 가야 하는데 아무도 안 가" — media·school 줄이 앞줄 주석 안에 들어가 꺼져 있었다. 영상·음악 낱말을 맨 앞에서 본다
KIND = [(MEDIA, 'media'), (r'학교|수업|평가|출제|생기부|세특|교무|학생|공문|법률', 'school'),
        (r'전체 ?계정|모든 ?계정|전 ?계정|전체 ?공지|공지|공통 ?(규칙|원칙)|전체 ?(전달|알림)|모두에게|방송|브로드캐스트|broadcast|announce|편지|우편|우체국|수신기|신호 ?(줄|편지|통로|수신)|core/signal|일감 ?(넘|전달|줍|올리|보내)|넘겨|전달|인계|답장|회신|받은 ?편지|\bmail\b|letter|\binbox', 'post'),   # 12/19 방송실 → 우편함 (r'노래|음악|작곡|수노|suno|영상|쇼츠|music|video', 'media'), (r'학교|수업|평가|출제|생기부|세특|교무|학생|공문|법률', 'school'),
        (r'결과 ?(줍|모으|모음|모아|취합|수합)|줍기|취합|수합|동료 ?결과|결과 ?종합|교차 ?확인', 'meet'),   # 12/19 동료 결과 모으기는 회의실(작업실 점검 ② ④)
        (r'조사|research|source|수집|gaps|빈칸|chain|customs|events|검색|search|찾|리포트|report|보고서|논문|읽|\bread(ing)?\b|점검|확인|비교|대조|진단|원인|살펴|알아보|조회|검증|실측|측정|감사|로그|\blogs?\b|audit|verify|check|inspect|diagnos', 'research'),   # 12/19 점검·확인류도 리서치실
        (r'code|코드|rv-|review|검토', 'code'),
        (r'polish|윤문|글|write|잡지|summary|요약|번역|qa|풀이', 'write'), (r'그림|image|cover|표지', 'art'),
        (r'council|협의|rival|회의', 'meet'), (r'data|숫자|수치|xbrl|10k|dram|sheet', 'archive')]


def proj_of(s):
    for pat, name in PROJ:
        if re.search(pat, s, re.I):
            return name
    return None   # 12/20 석스님 "그밖의 일 이런식으로 쓰지마 .. 정확하게 뭐하는지" — 묶음 이름을 만들지 않음(화면이 할 일 글로 목표를 짓는다)


def muse_title(hub, rid):
    """뮤즈에게 보낸 일 번호(m-…) → 일감 파일의 '제목'(없으면 맨 윗줄) — 번호만 띄우면 무슨 일인지 모름(12/20 석스님)"""
    try:
        with open(os.path.join(hub, 'core', 'agents', 'muse', 'req', rid + '.md'), encoding='utf-8') as f:
            head = f.read(2000).splitlines()
        for ln in head:
            m = re.match(r'-\s*제목\s*:\s*(.+)', ln)
            if m:
                h = next((x[2:].split(' — ')[0].strip() for x in head if x.startswith('# ')), '')
                return (h + ' — ' if h and h not in m.group(1) else '') + m.group(1).strip()
        for ln in head:
            if ln.startswith('# '):
                return ln[2:].strip()
    except OSError:
        pass
    return '일 내용 없음(뮤즈 일감 ' + rid + ' 파일 없음)'


def kind_of(s):
    for pat, k in KIND:
        if re.search(pat, s, re.I):
            return k
    return 'code'


SHALLOW = {}


def git_time(hub, path):
    if hub not in SHALLOW:   # 얕은 복제는 모든 파일 시각이 '받은 때'라 믿지 않는다
        r = subprocess.run(['git', '-C', hub, 'rev-parse', '--is-shallow-repository'], capture_output=True, text=True)
        SHALLOW[hub] = r.stdout.strip() == 'true'
    if SHALLOW[hub] and not os.environ.get('WORKROOM_TRUST_SHALLOW'):   # 시험용: 충분히 받아 둔 얕은 복제
        return None
    try:
        t = subprocess.run(['git', '-C', hub, 'log', '-1', '--format=%cI', '--', path], capture_output=True, text=True, timeout=20).stdout.strip()
        return datetime.fromisoformat(t).astimezone(KST) if t else None
    except Exception:
        return None


def parse_t(s):
    try:
        return datetime.fromisoformat(str(s).replace('Z', '+00:00')).astimezone(KST)
    except Exception:
        return None


def date_of_id(i):
    m = re.match(r'(20\d{6})', i)
    return datetime.strptime(m.group(1), '%Y%m%d').replace(tzinfo=KST) if m else None


def load(p, d=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return d


CAP = 2400


def _txt(x):
    if isinstance(x, (dict, list)):
        x = json.dumps(x, ensure_ascii=False, indent=1)
    return str(x or '').strip()[:CAP]


def add_detail(hub, T, outs, m, mid=None):
    """잠금 뒤 서버 자료에만: 받은 지시 전문(ask)·누가 시켰나(asker)·결과 앞부분(result)."""
    rid = m.pop('rid', None)
    if rid:
        for f in glob.glob(os.path.join(T, 'req', '*.json')):
            r = load(f) or {}
            if (r.get('id') or os.path.basename(f)[:-5]) == rid:
                m.setdefault('ask', _txt(r.get('prompt')))
                if r.get('from'):
                    m['asker'] = str(r['from'])[:40]
                break
        for (k, who), f in outs.items():
            if k == rid and who == {'astra': 'gpt', 'gem': 'gemini'}.get(mid, who):
                d = load(f) if f.endswith('.json') else None
                if d is None:
                    try:
                        d = open(f, encoding='utf-8').read()
                    except Exception:
                        d = ''
                elif isinstance(d, dict):
                    d = d.get('answer') or d.get('text') or d.get('result') or d
                m['result'] = _txt(d)
                break
    for k in ('ask', 'doing', 'result'):
        if k in m:
            m[k] = _txt(m[k])


def add_orders(wdir, members):
    """석스님 명령(잠금 뒤 자료 폴더 orders/) — 맡은 대장에게 최근 3건."""
    recs = []
    for sub in ('in', 'done'):
        for f in glob.glob(os.path.join(wdir, 'orders', sub, '*.json')):
            r = load(f) or {}
            if r.get('text'):
                recs.append(r)
    recs.sort(key=lambda r: r.get('at') or '', reverse=True)
    for r in recs:
        m = members.get(r.get('lead') or 'lead')
        if m is None:
            continue
        o = m.setdefault('orders', [])
        if len(o) < 3:
            o.append({k: r.get(k) for k in ('at', 'text', 'project', 'state') if r.get(k)})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--hub', default=os.path.join(os.path.dirname(__file__), '..', '..'))
    ap.add_argument('--out', default=None)
    ap.add_argument('--days', type=int, default=3, help='프로젝트 탭에 넣는 최근 날 수')
    ap.add_argument('--ok-same', action='store_true', help='바뀐 것 없어도 0으로 끝냄(실행기)')
    ap.add_argument('--detail', action='store_true', help='받은 지시 전문·결과 앞부분까지(잠금 뒤 서버 자료 폴더에만 — 공개 허브 state.json에는 넣지 않음)')
    a = ap.parse_args()
    hub = os.path.abspath(a.hub)
    out = a.out or os.path.join(hub, 'core', 'workroom', 'state.json')
    T = os.path.join(hub, 'core', 'agents', 'tasks')
    since = NOW - timedelta(days=a.days)
    members, events, projects = {}, [], {}

    works = {}   # 한 동료가 동시에 받은 일감들 — 화면은 일 하나에 분신 하나(12/19 석스님 'GPT 2자리'가 한 명만 보이던 것)

    def busy(mid, rec):
        if rec.get('state') == 'work':
            works.setdefault(mid, []).append(rec)
        old = members.get(mid)
        if not old or (rec.get('state') == 'work' and old.get('state') != 'work') or rec.get('_t', NOW) > old.get('_t', since):
            members[mid] = rec

    # 1) 일감 통로 — GPT(아스트라)·제미나이(네온)
    outs = {}
    for f in glob.glob(os.path.join(T, 'out', '*')):
        b = os.path.basename(f)
        m = re.match(r'(.+)\.(gpt|gemini|claude)\.(md|json)$', b)
        if m:
            outs[(m.group(1), m.group(2))] = f
        m = re.match(r'(.+)\.(gpt|gemini|claude)\.err\.json$', b)   # 실패도 끝난 것(12/18 네온이 몇 시간 '일하는 중'으로 남던 탓)
        if m:
            outs.setdefault((m.group(1), m.group(2)), f)
    # 12/19 석스님 "안 멈췄는데 왜 멈췄다고 나오나 — 근원적 대책": 일감 하나하나를 그 AI의 '멈춤'으로 몰지 않는다.
    # 통로 전체가 결과를 안 내면(마지막 결과가 PIPE_DOWN_MIN분 넘게 전이고 그 뒤 받은 일감이 남아 있으면) 그건 서버 통로 멈춤 —
    # AI마다 '대기실·통로 멈춤'으로 한 줄, 일감은 '진행'(남은 일)으로 둔다. 진짜 한 일감만 늦을 때만 '멈춤 의심'.
    last_out = None   # 통로가 마지막으로 결과를 낸 시각 — git log 한 번으로(파일마다 부르면 느림)
    if outs and (not SHALLOW.get(hub) or os.environ.get('WORKROOM_TRUST_SHALLOW')) and git_time(hub, os.path.relpath(T, hub)) is not None:
        try:
            lg = subprocess.run(['git', '-C', hub, 'log', '-200', '--name-only', '--format=@%cI', '--', os.path.relpath(os.path.join(T, 'out'), hub)],
                                capture_output=True, text=True, timeout=20).stdout
            names, cur = {os.path.relpath(f, hub) for f in outs.values()}, None
            for ln in lg.splitlines():
                if ln.startswith('@'):
                    cur = ln[1:]
                elif ln.strip() in names and cur:
                    last_out = datetime.fromisoformat(cur).astimezone(KST)
                    break
        except Exception:  # noqa: BLE001
            last_out = None
    if last_out is None:
        try:
            last_out = max(datetime.fromtimestamp(os.path.getmtime(f), KST) for f in outs.values()) if outs else None
        except ValueError:
            last_out = None
    pipe = {'last_out': last_out.isoformat(timespec='minutes') if last_out else None, 'down': False, 'waiting': 0}

    def t_of(f, r, rid):
        # 받은 시각: 일감의 made(분까지) > 요청 파일 커밋 시각 > 이름 앞 날짜(자정 — 무소식 계산이 틀려 화면에서 바로 휴게실로 가던 원인, 12/19)
        return parse_t(r.get('made')) or git_time(hub, os.path.relpath(f, hub)) or date_of_id(rid)

    TASKS = sorted(glob.glob(os.path.join(T, 'req', '*.json')))
    # 통로 멈춤 판정을 먼저 한 번에: 마지막 결과 뒤에 받은 일감 중 시한+여유를 넘긴 것이 있고, 결과가 PIPE_DOWN_MIN분 넘게 하나도 없으면
    # 통로 전체가 멈춘 것. 그때는 그 뒤에 받은 일감 모두(방금 받은 것까지)를 '통로 멈춤 — 대기'로 본다. 일하는 척(work)으로 두지 않는다.
    if last_out and NOW - last_out > timedelta(minutes=PIPE_DOWN_MIN):
        for f in TASKS:
            r = load(f) or {}
            rid = r.get('id') or os.path.basename(f)[:-5]
            tos = r.get('to') if isinstance(r.get('to'), list) else [r.get('to')]
            for to in tos:
                if str(to) not in ('gpt', 'gemini') or outs.get((rid, str(to))):
                    continue
                t = t_of(f, r, rid)
                if t and not (t.hour == 0 and t.minute == 0) and t > last_out and NOW - t > timedelta(minutes=int(r.get('timeout_min') or 30) + STUCK_GRACE_MIN):
                    pipe['down'] = True
    waits = {}
    stucks = {}   # 멈춤 의심 일감 — 경고 띠와 캐릭터가 어긋나지 않게 마지막에 한 번 더 맞춤(12/19 작업실 점검 ② ⑵)

    def one_task(f, r, rid, mid):
        title = (r.get('title') or rid).strip()
        done_f = outs.get((rid, {'astra': 'gpt', 'gem': 'gemini'}[mid])) or (outs.get((rid, 'claude')) if r.get('sub') else None)   # 통로 멈춤 때 클로드가 대신 낸 답(stall.py)
        t_req = t_of(f, r, rid)
        t_done = None
        if done_f:
            d = load(done_f) if done_f.endswith('.json') else None
            t_done = parse_t((d or {}).get('finished')) or git_time(hub, os.path.relpath(done_f, hub)) or t_req
        failed = bool(done_f and done_f.endswith('.err.json'))
        latest = t_done or t_req
        if not latest or latest < since:
            return
        pname = proj_of(rid + ' ' + title)
        p = projects.setdefault(pname or '동료 AI에게 맡긴 일감', {'name': pname or '동료 AI에게 맡긴 일감', 'steps': []})
        p['steps'].append({'t': ('못 함(실패) — ' if failed else '') + title, 's': 'done' if done_f else 'doing',   # 실패도 끝 칸(남은 일에 안 셈 — 아스트라 검토)
                           'who': mid, 'at': (latest or NOW).isoformat(timespec='minutes')})
        if not done_f:
            tmo = int(r.get('timeout_min') or 30)
            stale = t_req and t_req.hour == 0 and t_req.minute == 0  # 날짜만 아는 일감
            if t_req and not stale and NOW - t_req > timedelta(hours=STUCK_DROP_H):   # 오래 묵은 멈춤은 경고에서 내림(12/19 석스님 '21시간째' 정리)
                p['steps'][-1].update(s='done', t='못 끝냄(%d시간 넘게 무소식) — ' % STUCK_DROP_H + title)
                return
            if stale and t_req.date() < NOW.date():   # 날짜만 아는 지난 일감 — 언제까지나 '일하는 중'으로 남던 것(12/19)
                p['steps'][-1].update(s='done', t='못 끝냄(받은 시각 모름, 지난날) — ' + title)
                return
            if pipe['down'] and t_req and not stale and t_req > last_out:
                pipe['waiting'] += 1   # AI 잘못 아님 — 통로가 살아나면 바로 돈다. 단계는 '진행'(남은 일)으로 둔다
                waits.setdefault(mid, []).append({'task': title, 'project': pname, 'kind': kind_of(rid + title), 't': t_req, 'rid': rid,
                                                  'model': str(r.get('model') or ('gpt' if mid == 'astra' else 'gemini'))[:40]})
            elif t_req and not stale and NOW - t_req > timedelta(minutes=tmo + STUCK_GRACE_MIN):   # 오르카 stuck_timeout — 시한+10분(12/18 협의체, 옛 ×3)
                p['steps'][-1]['s'] = 'stuck'
                over = int((NOW - t_req).total_seconds() // 60) - tmo
                srec = {'state': 'wait', 'kind': kind_of(rid + title), 'task': title, 'project': pname, 'why': '멈춤 의심',
                        'waiting_on': f'시한 {tmo}분을 {over}분 넘김', 'since': t_req.isoformat(timespec='minutes'),
                        'src': '일감 통로 — 받은 뒤 답이 늦음', 'rid': rid, '_t': t_req}
                stucks.setdefault(mid, []).append(srec)
                busy(mid, srec)
            else:
                rec = {'state': 'work', 'kind': kind_of(rid + title), 'task': title, 'project': pname, 'src': '일감 통로 req/' + rid, 'rid': rid, '_t': t_req or NOW,
                       'model': str(r.get('model') or ('gpt' if mid == 'astra' else 'gemini'))[:40]}   # 12/19 석스님 "무엇을 어떻게" — 어떤 모델로
                if t_req and not stale:
                    rec['since'] = t_req.isoformat(timespec='minutes')
                    over = int((NOW - t_req).total_seconds() // 60) - tmo
                    if over > 0:
                        rec['late'] = over   # 시한을 넘김(노랑) — +10분이면 위에서 막힘(빨강)
                    rec['limit'] = tmo
                busy(mid, rec)
        elif t_done and NOW - t_done < timedelta(minutes=20):
            busy(mid, {'state': 'rest', 'kind': 'rest', 'task': ('못 함(실패) — ' if failed else '방금 끝냄 — ') + title, 'project': pname,
                       'since': t_done.isoformat(timespec='minutes'), 'src': '일감 통로 out/' + rid, 'rid': rid, '_t': t_done})
        if t_done and t_done >= since:
            events.append({'at': t_done.isoformat(timespec='minutes'), 'who': mid, 'text': ('실패 — ' if failed else '끝냄 — ') + title})

    for f in TASKS:
        r = load(f) or {}
        rid = r.get('id') or os.path.basename(f)[:-5]
        tos = r.get('to') if isinstance(r.get('to'), list) else [r.get('to')]
        for to in tos:
            mid = {'gpt': 'astra', 'gemini': 'gem'}.get(str(to))
            if mid:
                one_task(f, r, rid, mid)


    for mid, ws in waits.items():   # 통로 멈춤: AI마다 한 줄(대기실 ⏳), 받은 일감은 also로
        ws.sort(key=lambda w: w['t'])
        w0 = ws[-1]
        rec = {'state': 'wait', 'kind': w0['kind'], 'task': w0['task'] + (' 외 %d건' % (len(ws) - 1) if len(ws) > 1 else ''), 'project': w0['project'],
               'why': '통로 멈춤', 'waiting_on': '서버 일감 통로가 %s 이후로 결과를 하나도 못 냄 — 이 AI 문제가 아님, 통로가 살아나면 받은 %d건을 바로 처리' % (last_out.strftime('%m/%d %H:%M'), len(ws)),
               'since': ws[0]['t'].isoformat(timespec='minutes'), 'src': '일감 통로 — 서버 쪽 멈춤', 'rid': w0['rid'], '_t': NOW, 'model': w0['model'],
               'also': [{'state': 'wait', 'kind': w['kind'], 'task': w['task'], 'project': w['project'], 'since': w['t'].isoformat(timespec='minutes'), 'model': w['model'], 'why': '통로 멈춤'} for w in ws[:-1]][-5:]}
        members[mid] = rec
        works.pop(mid, None)

    for mid, ws in works.items():
        m = members.get(mid)
        if m and m.get('state') == 'work':
            al = [{'state': 'work', 'kind': w['kind'], 'task': w['task'], 'project': w.get('project'), 'since': w.get('since'), 'model': w.get('model', '')}
                  for w in ws if w is not m and w.get('task') != m.get('task')]
            if al:
                m['also'] = al[:5]

    # 12/19 작업실 점검 ② ⑵: 멈춤 의심(경고 띠 빨강)이 있는 AI가 뒤에 온 '쉬는 중·방금 끝냄' 기록에 덮여 거실에 앉아 있던 것 —
    # 일하는 중이 아니면 그 AI는 대기실(wait·멈춤 의심)로, 다른 일을 하는 중이면 멈춘 일감을 also(대기실 분신)로 붙인다.
    for mid, ss in stucks.items():
        m = members.get(mid)
        if m and m.get('state') in ('work', 'meet'):
            m.setdefault('also', [])
            for x in ss:
                if not any(a.get('task') == x['task'] for a in m['also']):
                    m['also'].append({k: x[k] for k in ('state', 'kind', 'task', 'project', 'since', 'why', 'waiting_on') if k in x})
        elif not (m and m.get('state') == 'wait'):
            members[mid] = dict(ss[-1], **({'also': [{k: x[k] for k in ('state', 'kind', 'task', 'project', 'since', 'why') if k in x} for x in ss[:-1]][-5:]} if len(ss) > 1 else {}))

    # 2) 제미나이 채팅 통로
    gs = load(os.path.join(hub, 'core', 'agents', 'gemchat', 'state.json'), {}) or {}
    for k, v in (gs.get('pushed') or {}).items():
        t = parse_t(v.get('at'))
        if t and t >= since:
            events.append({'at': t.isoformat(timespec='minutes'), 'who': 'gem', 'text': '채팅 통로로 받음 — ' + (v.get('title') or k)})

    def gtime(path):   # 그 파일이 마지막으로 바뀐 커밋 시각 — 매번 NOW로 새로 고치면 무소식이 영영 안 걸린다(12/18 아스트라 검토)
        try:
            import subprocess
            t = subprocess.run(['git', '-C', hub, 'log', '-1', '--format=%cI', '--', path], capture_output=True, text=True, timeout=5).stdout.strip()
            return datetime.fromisoformat(t).astimezone(NOW.tzinfo) if t else NOW
        except Exception:  # noqa: BLE001
            return NOW

    # 3) 그록봇 판 — '열린 질문' 칸에 남은 것
    bd = os.path.join(hub, 'core', 'agents', 'grokchat', 'board.md')
    try:
        txt = open(bd, encoding='utf-8').read()
        openq = txt.split('## 닫힌 질문')[0]
        qs = re.findall(r'^### (G-\S+) (.+?)\s+\[상태: ([^\]]+)\]', openq, re.M)
        live = [q for q in qs if '답 받음' not in q[2]]
        if live:
            q = live[-1]
            qd = date_of_id(q[0][2:]) or gtime(bd)   # 물은 날. 파일이 바뀐 때로 재면 서버가 판을 만질 때마다 새로 일하는 것처럼 보였다(12/29)
            late = NOW - qd > timedelta(hours=24)
            if late:   # 그록봇은 아침 정해진 시각에만 답한다 — 늦은 건 막힘이 아니라 차례 기다림(12/19 석스님 '10시간째' 경고 정리)
                busy('grok', {'state': 'rest', 'kind': 'rest', 'task': '아침 정해진 시각에 답할 예정 — ' + q[1].strip(), 'project': proj_of(q[1]),
                              'since': qd.isoformat(timespec='minutes'), 'src': '그록봇 판 ' + q[0], '_t': qd})
                raise StopIteration
            busy('grok', {'state': 'wait' if late else 'work', **({'why': '무소식', 'waiting_on': f'판에 올린 뒤 {SLOW_CHANNEL_H}시간 넘게 답 없음'} if late else {}), 'kind': 'research', 'task': q[1].strip(), 'project': proj_of(q[1]),
                          'since': qd.isoformat(timespec='minutes'), 'src': '그록봇 판 ' + q[0], '_t': qd,
                          'ask': (re.search(r'^### ' + re.escape(q[0]) + r'.*?\n(.*?)(?=^### |\Z)', openq, re.M | re.S) or [None, ''])[1].strip()[:2000]})
    except (Exception, StopIteration):
        pass

    # 4) 뮤즈
    ms = load(os.path.join(hub, 'core', 'agents', 'muse', 'state.json'), {}) or {}
    sent, got = ms.get('sent') or {}, ms.get('got') or {}
    pend = [k for k in sent if k not in got]
    if pend:
        mt = parse_t(sent[pend[-1]]) or NOW - timedelta(days=9)   # 보낸 때(파일이 바뀐 때가 아님, 12/29)
        late = NOW - mt > timedelta(hours=SLOW_CHANNEL_H)
        if NOW - mt > timedelta(hours=STUCK_DROP_H):   # 오래 묵은 무소식은 경고에서 내림
            pend = []
    if pend:
        mtask = muse_title(hub, pend[-1])
        busy('muse', {'state': 'wait' if late else 'work', **({'why': '무소식', 'waiting_on': f'보낸 뒤 {SLOW_CHANNEL_H}시간 넘게 답 없음'} if late else {}),
                      'kind': 'write', 'task': mtask + (' 외 %d건' % (len(pend) - 1) if len(pend) > 1 else ''), 'project': proj_of(pend[-1] + ' ' + mtask),
                      'since': mt.isoformat(timespec='minutes'), 'src': '뮤즈 통로 — 보낸 일', '_t': mt})

    # 5) 각자 남기는 한 줄(선택) — core/workroom/live/<id>.json
    #    12/19 세션별 분신: live/<id>-<sid>.json(beat.py --sid) — 같은 계정 동시 세션마다 한 줄, 대표 말고는 also로
    livew = {}
    for f in sorted(glob.glob(os.path.join(hub, 'core', 'workroom', 'live', '*.json'))):
        base = os.path.basename(f)[:-5]
        mid, _, fsid = base.partition('-')
        d = load(f) or {}
        mid = d.get('who') or mid
        t = parse_t(d.get('at'))
        if not t or NOW - t > timedelta(hours=float(d.get('ttl_h') or 2)):
            continue
        rec = {k: d.get(k) for k in ('state', 'kind', 'task', 'project', 'repo', 'files', 'why', 'model', 'use', 'ask', 'asker', 'doing', 'result', 'goal') if d.get(k)}
        if isinstance(rec.get('files'), list):
            rec['files'] = [str(x)[:80] for x in rec['files'][:6]]
        if not rec.get('task'):   # 12/20 석스님 "정확하게 뭐하는지 써" — 'doing'만 온 줄(beat.py doing을 start 없이)은 그 글이 할 일, 둘 다 없으면 비었다고 드러냄
            rec['task'] = str(rec.get('doing') or '').strip()[:200] or '일 내용 없음 — 보고에 할 일이 비어 있음'
        rec.update({'since': t.isoformat(timespec='minutes'), 'src': '직접 남긴 한 줄 live/' + base, '_t': t})
        if d.get('sid') or fsid:
            rec['sid'] = str(d.get('sid') or fsid)[-8:]
        busy(mid, rec)
        if rec.get('state') in ('work', 'meet', 'wait'):
            livew.setdefault(mid, []).append(rec)
        if rec.get('project') and rec.get('task'):
            p = projects.setdefault(rec['project'], {'name': rec['project'], 'steps': []})
            quiet = NOW - t > timedelta(minutes=30)   # 12/19 점검 ③ — 30분 무소식이면 프로젝트 칸에서 '끝(무소식)'
            p['steps'].append({'t': ('끝(무소식) — ' if quiet and rec.get('state') in ('work', 'meet') else '') + rec['task'],
                               's': 'doing' if rec.get('state') in ('work', 'meet') and not quiet else 'done', 'who': mid,
                               'at': t.isoformat(timespec='minutes'), **({'goal': rec['goal']} if rec.get('goal') else {})})
        for s in d.get('steps') or []:   # 프로젝트 남은 일 목록을 통째로 주는 구성원(대장)
            pn = s.get('project') or rec.get('project') or (s.get('t') or '일 내용 없음')[:24]
            p = projects.setdefault(pn, {'name': pn, 'steps': []})
            p['steps'].append({'t': s.get('t', ''), 's': s.get('s', 'todo'), 'who': s.get('who', mid)})

    for mid, ws in livew.items():
        m = members.get(mid)
        al = [{'state': w.get('state'), 'kind': w.get('kind', 'code'), 'task': w.get('task', ''), 'project': w.get('project'), 'since': w.get('since'),
               'model': w.get('model', ''), 'sid': w.get('sid', ''), 'goal': w.get('goal', '')} for w in ws if m and w is not m]
        if m and al:
            m['also'] = ((m.get('also') or []) + al)[-5:]

    # 6) 새 계정 연결 신청
    join = []
    for f in sorted(glob.glob(os.path.join(hub, 'core', 'workroom', 'join', '*.json'))):
        d = load(f) or {}
        if d.get('id') and d.get('name'):
            join.append({k: d.get(k) for k in ('id', 'name', 'acct', 'sprite', 'tier', 'wake', 'room', 'at')})

    # 6-1) 아침 준비 점검(core/fresh/ready-<오늘>.json)의 bad·missing — 06:40 점검이 이미 아는 '안 옴'을 그 자리에서 캐릭터에(12/18 협의체 — 그록 6일 사후 인지)
    rd = load(os.path.join(hub, 'core', 'fresh', f'ready-{NOW:%Y-%m-%d}.json'), {}) or {}
    for it in rd.get('items') or []:
        mid = next((v for k, v in READY_WHO.items() if str(it.get('id', '')).startswith(k)), None)
        if not mid or it.get('status') not in ('bad', 'missing'):
            continue
        try:   # 12/19 석스님 "그록봇은 다 끝냈다는데?" — 아침 마감을 놓친 건 그날 오전(마감+4시간)까지만 막힘으로 보이고, 그 뒤엔 지난 일(기록 agent_eval에 남음)
            nb = datetime.fromisoformat(f"{NOW:%Y-%m-%d}T{it.get('need_by') or '06:40'}:00+09:00")
            if NOW - nb > timedelta(hours=4):
                continue
        except ValueError:
            pass
        det = str(it.get('detail') or '')
        need_me = bool(ME_PAT.search(det))
        why = '로그인' if need_me else ('연결 실패' if STUCK_PAT.search(det) else '안 옴')
        busy(mid, {'state': 'wait', 'kind': 'research' if mid == 'grok' else kind_of(it.get('app', '')), 'task': f"마감 {it.get('need_by') or '?'} 지남 — {it.get('app', '')[:40]}",
                   'project': proj_of(str(it.get('used_by') or '') + ' ' + str(it.get('app') or '')),
                   'why': why, 'waiting_on': ('석스님 로그인 필요 — ' if need_me else '') + re.sub(r'\[[^\]]*\]\s*', '', det)[:80],
                   'since': f"{NOW:%Y-%m-%d}T{it.get('need_by') or '06:40'}+09:00", 'src': '아침 준비 점검 ready — ' + str(it.get('id')), '_t': NOW})

    # 7) 깨우는 길이 있는 구성원은 지금 하는 일이 없어도 '휴게실 대기'(석스님 12/18 09:42 "가능한 애들이 다 휴게실에서 대기하고 있어야")
    ros = load(os.path.join(hub, 'workroom', 'roster.json'), {}) or {}
    for m in (ros.get('members') or []) + join:
        mid = m.get('id')
        if mid and mid not in members and m.get('wake'):
            members[mid] = {'state': 'rest', 'kind': 'rest', 'task': '대기 — 부르면 바로 옵니다', 'src': '깨우는 방법: ' + m['wake']}

    plist = []
    for p in projects.values():
        st = p['steps']
        st.sort(key=lambda s: s.get('at') or '')
        done = sum(1 for s in st if s['s'] == 'done')
        plist.append({'id': re.sub(r'\W+', '-', p['name']).strip('-').lower() or 'etc', 'name': p['name'], 'done': done, 'total': len(st),
                      'doing': sum(1 for s in st if s['s'] in ('doing', 'stuck')), 'steps': st[-12:]})
    plist.sort(key=lambda p: (-p['doing'], -(p['total'] - p['done']), p['name']))
    for mid, m in members.items():
        m.pop('_t', None)
        if a.detail:
            add_detail(hub, T, outs, m, mid)
        else:
            m.pop('rid', None)
    if a.detail:
        add_orders(os.path.dirname(out), members)
    events.sort(key=lambda e: e['at'], reverse=True)
    # 막힘 띠 — 지도·숫자 카드가 같은 원천을 쓰도록 사람 기준 한 줄씩(한 건을 두 번 세지 않음)
    blocked = sorted(({'who': mid, 'task': m.get('task', ''), 'why': m.get('why') or ('석스님 손' if ME_PAT.search(str(m.get('waiting_on', ''))) else '답 기다림'),
                       'waiting_on': m.get('waiting_on', ''), 'since': m.get('since', '')} for mid, m in members.items() if m.get('state') == 'wait'),
                     key=lambda b: b['since'] or '')
    # 8) 쉬는 동료 → 맡길 만한 일(12/19 석스님 20:28 "놀고 있는 동료들 … 적극적으로 활용") — 보기만, 배분은 A·코디네이터
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import idle_suggest
        idle = idle_suggest.suggest(hub, members, NOW)
    except Exception as e:   # 추천이 깨져도 상태 파일은 그대로 나가게
        idle = {'v': 1, 'rows': [], 'error': str(e)[:120]}
    # 서버(--detail)는 자료 폴더 workroom/idle_suggest.json(잠금 뒤 /api/workroom/state의 idle과 같은 것), 손으로 --out 없이 돌릴 때만 허브 core/workroom/idle_suggest.json
    for ip in sorted({os.path.join(os.path.dirname(os.path.abspath(out)), 'idle_suggest.json')} | (set() if a.detail or a.out else {os.path.join(hub, 'core', 'workroom', 'idle_suggest.json')})):
        ib = json.dumps(idle, ensure_ascii=False, indent=1, sort_keys=True)
        io = load(ip, {}) or {}
        io.pop('updated', None)
        if json.dumps(io, ensure_ascii=False, indent=1, sort_keys=True) != ib:
            with open(ip, 'w', encoding='utf-8') as f:
                json.dump({**idle, 'updated': NOW.isoformat(timespec='seconds')}, f, ensure_ascii=False, indent=1, sort_keys=True)
                f.write('\n')
    # 9) 연산 분배 판(12/20 석스님 "골고루 … 작업실이 모니터링") — AI 이름·주간 %·오늘 실행 수·몰림만, 깨져도 나머지는 그대로
    try:
        sys.path.insert(0, os.path.join(hub, 'core', 'compute'))
        import pick as compute_pick
        comp = compute_pick.status(t=NOW)
        comp.pop('at', None)   # 시각만 바뀐 상태 파일은 다시 쓰지 않게
    except Exception as e:
        comp = {'v': 1, 'rows': [], 'error': str(e)[:120]}
    state = {'v': 1, 'source': 'real', 'compute': comp, 'connected': sorted(members.keys()), 'blocked': blocked, 'idle': idle.get('rows', []),
             'about': '공개 허브 기록에서 순서 코드가 만든 상태. 비공개 장부 내용은 넣지 않는다.',
             'goals': [g for g in (load(os.path.join(hub, 'workroom', 'goals.json'), {}) or {}).get('goals') or [] if not g.get('done')],   # 새 목표가 배포를 안 기다리고 바로 화면에
             'projects': plist, 'members': members, 'events': events[:30], 'join': join, 'pipe': pipe}
    body = json.dumps(state, ensure_ascii=False, indent=1, sort_keys=True)
    old = load(out, {}) or {}
    old.pop('updated', None)
    if json.dumps(old, ensure_ascii=False, indent=1, sort_keys=True) == body:
        print('바뀐 것 없음')
        sys.exit(0 if a.ok_same else 3)
    state['updated'] = NOW.isoformat(timespec='seconds')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(state, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write('\n')
    print(f'썼음 {out} — 구성원 {len(members)}, 프로젝트 {len(plist)}, 소식 {len(events)}')


if __name__ == '__main__':
    main()
