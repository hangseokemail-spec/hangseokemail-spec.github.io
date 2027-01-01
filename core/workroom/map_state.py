#!/usr/bin/env python3
"""상황실 금융 노선도 칸(map). 서버 작업표(core/runner/jobs.json)와 돈 기록(core/ops/runner_status.json), 지금 도는 작업(workroom/now)에서 바로 만든다.

앱의 켜짐과 꺼짐을 글로 적어 두지 않는다. 작업을 켜거나 끄면 정거장과 길이 저절로 바뀐다(12/30 석스님 "금융노선도는 언제 붙여?").
보여 주기만 한다. 여기서 작업을 켜거나 끄지 않는다. 종목, 비중, 금액은 읽지도 쓰지도 않는다.
상태: run 도는 중, rest 켜져 있고 다음 시각을 기다림, late 정해진 차례에 안 돎, bad 마지막에 실패함, off 쉼
새 작업은 이름 앞말(OWN)로 정거장을 찾고, 못 찾은 금융 작업은 재료의 '그 밖의 자료'로 보인다. 시험: python3 core/workroom/test_map_state.py
"""
import datetime as D
import re

# 정거장: (이름표, 화면 이름, 그림, 도는 중에 보일 말, 여는 주소, 꺼져도 보이나, [(앱 이름, 작업들)])
# 첫째가 가운데, 나머지는 왼쪽 위, 오른쪽 위, 왼쪽 아래, 오른쪽 아래, 가운데 아래 차례로 놓인다
STOPS = [
    ('data', '재료', 'archive', '받는 중', '', True, [
        ('텔레그램과 블로그', 'nd-telegram feed-blogs'), ('증권사 리포트', 'report-pick'), ('공시', 'filings-pull'), ('실적 발표와 어닝콜', 'fh-earnings radar-call-chase radar-new-calls'),
        ('시장 예상', 'yf-est radar-consensus'), ('산업과 수출 숫자', 'feed-industry customs10'), ('지수 편입과 임원 매매', 'index-watch fh-weekly'), ('모은 글 읽기', 'fin-read')]),
    ('daily', 'Seoks Daily', 'write', '내는 중', '/daily/', True, [   # 화면 자리는 여섯. 멈춘 브리프 작업은 따로 칸을 두지 않고 여기에 두며, 켜면 '브리프' 줄로 나타난다
        ('소재 받기', 'daily-soje'), ('대조와 교열', 'daily-ask'), ('유동성과 심리', 'daily-flow'), ('판 놓기', 'daily-put'), ('올리기와 답', 'daily-say'),
        ('브리프', 'brief-precheck brief-lock brief-release brief-live-check')]),
    ('radar', '실적 레이더', 'research', '계산 중', '/radar/', True, [('새 실적 읽기', 'radar-api-card'), ('문답 풀이', 'radar-ko'), ('분기 숫자', 'radar-numbers'), ('화면 만들기', 'radar-rebuild')]),
    ('tech', 'Seoks Call', 'chart', '계산 중', '/tech/', True, [('주가 흐름 계산', 'tech-build'), ('지난 실적 발표일', 'earn-days'), ('사고파는 계획', 'tech-watch')]),
    ('top100', '기업 TOP100', 'desk', '계산 중', '/top100/', True, [
        ('회사 설명', 'firm-story firm-fill firm-about'), ('약속과 결과', 'firm-promises'), ('이익의 튼튼함', 'firm-strength'), ('회사 기록', 'firm-think firm-front'), ('최근 어닝콜', 'top100-call-key'), ('화면 재기', 'radar-onepage'), ('회사별 지표 묻기', 'signal-ask')]),
    ('wealth', '자산관리', 'broadcast', '계산 중', '', False, []),   # 작업이 하나라도 켜지면 저절로 나타난다
]
OWN = [('daily-', 'daily'), ('brief-', 'daily'), ('radar-', 'radar'), ('tech-', 'tech'), ('top100-', 'top100'), ('firm-', 'top100'), ('wealth-', 'wealth'), ('pb-', 'wealth')]
READS = [('data', 'daily'), ('data', 'wealth')]   # 작업표의 after에 없는 길. Daily는 소재와 지표를, 자산관리는 시세와 재료를 읽는다. 나머지 길은 after에서 저절로 읽는다
BROKEN = ('fail', 'oom')   # oom = 메모리 부족으로 끊김. 고장으로 센다
BACKUP = {'top100-daily-late': 'top100-daily'}   # 예비 작업: 놓친 차례 뒤에 본 작업이 성공했으면 늦음으로 세지 않는다


def home(name, fin=()):
    """작업 → (정거장, 앱 이름). 금융 작업이 아니면 None."""
    for s in STOPS:
        for an, jobs in s[6]:
            if name in jobs.split():
                return s[0], an
    for pre, sid in OWN:
        if name.startswith(pre):
            return sid, '그 밖의 일'
    return ('data', '그 밖의 자료') if name in fin else None


def app(name, jobs, status, late, run, now, times):
    S = [status.get(j['name']) or {} for j in jobs]
    names = {j['name'] for j in jobs}
    st = 'run' if names & run else 'bad' if any(s.get('last_status') in BROKEN for s in S) else 'late' if names & late else 'rest'
    last = max((s['last_ok'] for s in S if s.get('last_ok')), default=None)
    nx = min((t for j in jobs for e in j.get('cron') or [] for t in times(e, now, now + D.timedelta(days=8)) if t > now), default=None)
    return {'name': name, 's': st, 'last': last, 'next': nx.isoformat(timespec='minutes') if nx else None}


def build(jl, rs, run, now, missed, times, fin=()):
    checked = D.datetime.fromisoformat(rs['checked_at'])
    jl = [j for j in jl if j.get('enabled', True) and (j.get('cron') or j.get('after') or j.get('watch'))]   # once만 있는 한 번짜리 작업은 뺀다
    at = {j['name']: h for j in jl if (h := home(j['name'], fin))}
    seen = [{k: v for k, v in j.items() if k not in ('skip_if', 'skip_if_pre', 'once')} for j in jl]   # 할 일이 없어 건너뛴 차례도 기록에 남으므로(12/30 작업 19개로 확인) 건너뛰는 작업의 늦음도 본다
    run, status = set(run), rs.get('jobs') or {}
    done = lambda n: (status.get(n) or {}).get('last_ok')  # noqa: E731
    late = {m['name'] for m in missed(seen, status, checked)
            if not (m['name'] in BACKUP and done(BACKUP[m['name']]) and D.datetime.fromisoformat(done(BACKUP[m['name']])) > m['slot'])}
    stops = []
    for sid, name, pic, ing, url, always, apps in STOPS:
        order, A = [a for a, _ in apps] + ['그 밖의 일', '그 밖의 자료'], []
        for an in order:
            J = [j for j in jl if at.get(j['name']) == (sid, an)]
            if J:
                A.append(app(an, J, status, late, run, now, times))
        if A or always:
            stops.append({'id': sid, 'name': name, 'pic': pic, 'ing': ing, 'url': url, 'apps': A or [{'name': name, 's': 'off', 'last': None, 'next': None}]})
    have, ways = {s['id']: {a['s'] for a in s['apps']} for s in stops}, set(READS)
    for j in jl:   # 앞 작업이 끝나면 도는 작업: 앞 작업의 정거장 → 이 작업의 정거장
        for p in j.get('after') or []:
            a, b = at.get(p.split(':')[0]), at.get(j['name'])
            if a and b and a[0] != b[0]:
                ways.add((a[0], b[0]))
        if at.get(j['name'], ('',))[0] == 'wealth' and any((c.get('repo') if isinstance(c, dict) else c) == 'top100' for c in j.get('checkouts') or []):
            ways.add(('top100', 'wealth'))   # 자산관리 작업이 TOP100 자료를 받아 쓸 때(wealth-co-need). 꺼져 있으면 길도 없다
    ids = [s['id'] for s in stops]
    ways = sorted((w for w in ways if w[0] in ids and w[1] in ids and 'off' not in have[w[0]] | have[w[1]]), key=lambda w: (ids.index(w[0]), ids.index(w[1])))
    links, bad = [], {a: {n for n, h in at.items() if h[0] == a and (status.get(n) or {}).get('last_status') in BROKEN} for a in ids}
    for a, b in ways:
        if (b, a) in ways and ids.index(a) > ids.index(b):
            continue   # 오가는 길은 한 줄로
        feeds = {p.split(':')[0] for j in jl if at.get(j['name'], ('',))[0] == b for p in j.get('after') or []}   # 받는 쪽이 실제로 기다리는 작업
        links.append([a, b, 'bad' if feeds & bad[a] else 'late' if feeds & late and any(at.get(n, ('',))[0] == a for n in feeds & late) else 'on', (b, a) in ways])
    return {'built': now.isoformat(timespec='minutes'), 'live': now - checked < D.timedelta(minutes=90), 'map_last': rs['checked_at'], 'stops': stops, 'links': links}
