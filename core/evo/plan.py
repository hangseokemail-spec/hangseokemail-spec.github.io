#!/usr/bin/env python3
"""앱마다의 진화 계획표. 새 기준을 어디서 찾고, 무엇으로 시험하고, 얼마 동안 실전 기록을 보고, 언제 바꾸고, 못하면 언제 빼는지와 지금 상태.

  python3 core/evo/plan.py --hub . [--ledger <seoks-ledger>]     계획표를 JSON으로 찍는다

파일로 두지 않는다. 노선도(core/map/build.py)가 table()을 불러 30분마다 새로 만든다.
사람이 정하는 말은 plan_apps.json, 겨루는 방법과 성적과 날짜는 앱들의 기록에서 읽는다. 한 앱의 기록을 못 읽어도 나머지는 나온다."""
import argparse
import datetime as dt
import glob
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
KST = dt.timezone(dt.timedelta(hours=9))
WARM = 20                                       # 시장 앱은 이만큼 적힌 뒤부터 채점한다(arena.SLOW)
KEEP = {'now', 'prev'}
# 재료의 이름. 앱마다 같은 말이라도 뜻이 다르면 앱 이름을 앞에 붙인다
WORD = {
    'mem': '장기기억', 'all': '모든 재료를 고루',
    'brief.score': '소식 점수', 'brief.lead': '앞선 정도', 'brief.quiet': '아직 덜 알려진 정도', 'brief.fresh': '새로움', 'brief.source': '출처의 믿음', 'brief.logic': '논리의 세기', 'brief.many': '여러 곳이 다룬 정도',
    'seokonomy.price': '주가의 힘', 'seokonomy.earn': '이익 추정의 변화', 'seokonomy.spread': '예상을 넘은 회사의 비율', 'seokonomy.early': '이제 막 오르기 시작한 정도', 'seokonomy.volume': '거래대금',
    'radar.promise': '약속을 지킨 정도', 'radar.change': '좋아진 변화의 수', 'radar.guide': '회사 전망의 변화', 'radar.speed': '매출이 빨라진 정도', 'radar.clean': '경고가 적은 정도', 'radar.react': '발표 다음 날 주가',
    'etf.weight': '담은 비중', 'etf.buying': '늘린 운용사 수', 'etf.rare': '드물게 담긴 정도',
    'ports.flow': '자금의 흐름', 'ports.growth': '성장', 'ports.est': '이익 추정', 'ports.val': '값', 'ports.trend': '추세', 'ports.money': '큰손의 매매', 'ports.fit': '포트의 목적에 맞는 정도', 'ports.counter': '반대 근거', 'ports.break': '틀렸다고 볼 신호',
    'chart.strong': '시장보다 강한 정도', 'chart.template': '상승 추세의 조건', 'chart.high': '52주 고점에 가까운 정도', 'chart.dip': '눌린 정도', 'chart.far200': '200일선과의 거리',
    'top100.skill': '잘 맞힌 증권사의 의견', 'top100.turn': '최근 올린 의견과 내린 의견', 'top100.room': '목표 주가까지 남은 폭', 'top100.inside': '내부자의 매수와 매도',
    'guru.count': '산 곳과 판 곳의 수', 'guru.fresh': '새로 산 곳의 수', 'guru.skill': '성적이 좋은 열 곳의 매매', 'guru.again': '두 분기 이어 산 곳의 수',
    'pb.fund': '펀더멘털 저울', 'pb.ta': '타점',
    'wealth.earn': '실적', 'wealth.est': '이익 추정', 'wealth.val': '값', 'wealth.trend': '추세', 'wealth.money': '자금의 흐름', 'wealth.fit': '계좌에 맞는 정도',
    'gpt': '아스트라의 의견', 'gemini': '네온의 의견', 'muse': '뮤즈의 의견', 'regime': '시장국면', 'trend': '200일선', 'calm': '변동성', 'wide': '오르는 종목의 폭',
    'exit3': '3% 빠지면 나오기', 'exit5': '5% 빠지면 나오기', 'exit8': '8% 빠지면 나오기', 'slow': '5% 빠지면 나와 천천히 돌아오기', 'turn': '꼭지 점수'}


class Unread(ValueError):
    """파일이 있는데 읽을 수 없음. '없음'이나 0개와 섞지 않는다"""


def load(*p, empty=None):
    """없으면 빈 것, 깨졌으면 Unread"""
    try:
        with open(os.path.join(*p), encoding='utf-8') as f:
            return json.load(f)
    except OSError:
        return {} if empty is None else empty
    except ValueError as e:
        raise Unread(os.path.basename(p[-1])) from e


UNREAD = {'name': '이 앱의 기록', 'state': '기록을 읽지 못함, 확인 필요', 'late': True, 'next': None, 'what': None}


def lines(pattern):
    out = []
    for p in sorted(glob.glob(pattern)):
        with open(p, encoding='utf-8') as f:
            out += [json.loads(x) for x in f if x.strip()]
    return out


def ahead(day, n, shut):
    """n거래일 뒤. 휴장일 표가 닿지 않는 해는 평일로 센다"""
    d = dt.date.fromisoformat(day)
    while n > 0:
        d += dt.timedelta(days=1)
        n -= d.weekday() < 5 and d.isoformat() not in shut
    return d.isoformat()


def sunday(day, months=None):
    """그날 뒤(그날 포함) 첫 '매달 첫 일요일'. months를 주면 그 달들만"""
    d = dt.date.fromisoformat(day)
    while not (d.weekday() == 6 and d.day <= 7 and (not months or d.month in months)):
        d += dt.timedelta(days=1)
    return d.isoformat()


def weekday(day, n):
    d = dt.date.fromisoformat(day)
    return (d + dt.timedelta(days=(n - d.weekday()) % 7)).isoformat()


def monthly(day, n):
    """그날 뒤(그날 포함) 첫 '매달 n일'"""
    d = dt.date.fromisoformat(day)
    while d.day != n:
        d += dt.timedelta(days=1)
    return d.isoformat()


def title(app, gene, cands):
    """방법 하나를 사람이 읽을 이름으로"""
    w = gene['w']
    word = lambda k: '지금 방법' if k == 'now' else '바꾸기 전 방법' if k == 'prev' else (cands.get(k[2:]) or {}).get('name', '새 기준') if k.startswith('x_') else WORD.get(f'{app}.{k}') or WORD.get(k) or k  # noqa: E731
    if gene['id'] == 'all':
        return WORD['all'] + ' 보기'
    keys = sorted(w, key=lambda k: -abs(w[k]))
    if len(keys) == 1:
        return f"{word(keys[0])}만 보기" if w[keys[0]] > 0 else f"{word(keys[0])} 거꾸로 보기"
    if gene['id'].startswith('now+'):
        return f"지금 방법에 {word(keys[1])} 섞기"
    return ' + '.join(word(k) + ('' if w[k] > 0 else '(거꾸로)') for k in keys[:3])


def mark(v, need):
    """지금 방법과 견준 성적 한마디"""
    if not v or not v.get('blocks'):
        return {'done': 0, 'need': need, 'say': '아직 결과 없음'}
    d = v.get('diff') or 0
    return {'done': v['blocks'], 'need': need, 'diff': d, 'say': ('지금보다 나음' if v.get('sure') else '지금보다 나음, 아직 확실하지 않음') if d > 0 else '지금보다 못함' if d < 0 else '지금과 같음'}


def arena(hub, root, key, span, cands, today, shut):
    """공용 틀에서 겨루는 앱: 겨루는 방법들, 바꿀 수 있는 첫날, 다음 채점일"""
    s = (load(root, 'status.json').get('apps') or {}).get(key) or {}
    log = lines(os.path.join(root, 'log', key, '*.jsonl'))
    if not log:
        return {'rows': [], 'logged': 0, 'graded': 0}
    if not s.get('rows'):
        raise Unread('status.json')                                 # 기록은 있는데 겨루기 결과가 없다
    if s.get('since'):                                              # 규칙을 바꾼 앱은 새 답으로 적은 날부터 다시 센다
        log = [x for x in log if x['asof'] >= s['since'][:10]]
    begin = max(log[0]['made'][:10], log[0]['asof']) if log else today
    if span['how'] == 'time' and len(log) <= WARM:
        begin = ahead(log[-1]['asof'] if log else today, WARM + 1 - len(log), shut)
    elif span['how'] == 'time':
        begin = log[WARM]['asof']
    out, first = [], None
    for r in s.get('rows') or []:
        if r['id'] in KEEP:
            continue
        v = r.get('versus') or {}
        need = v.get('need') or (4 if span['span'] >= 40 or any(k.startswith('x_') for k in r['w']) else 6)
        out.append({'name': title(key, r, cands), 'state': '실전에서 겨루는 중', 'new': any(k.startswith('x_') for k in r['w']) or r.get('gen', 1) > 1, **mark(v, need)})
        gap = max(span['span'], 63) if key == 'guru' else span['span']                # 큰손의 공시는 석 달에 한 번
        left, last = max(0, need - v.get('blocks', 0)), v.get('last')
        day = ahead(last, left * gap + span['span'], shut) if last else ahead(begin, (left - 1) * gap + span['span'], shut)      # 이미 지난 날을 빼지 않으면 날마다 하루씩 밀린다
        day = sunday(max(day, today))                                                 # 바꾸는 일은 매달 첫 일요일에만 한다
        first = min(first or day, day)
    if s.get('lost'):
        out.append({'name': '바꾸기 전 방법', 'state': '기록이 끊김, 늦음', 'new': True, 'done': 0, 'need': None, 'say': '되돌릴 수 있게 다시 적어야 함', 'late': True})
    out.sort(key=lambda x: (-x['done'], -(x.get('diff') or 0), not x['new']))
    graded = s.get('graded') or 0
    return {'rows': out, 'logged': s.get('logged') or len(log), 'graded': graded, 'dead': s.get('dead') or 0, 'first': first, 'grade': None if graded else max(today, ahead(begin, span['span'], shut)), 'ready': len(s.get('ready') or [])}


def hands(cfg, hub, ledger, today):
    """코드가 읽을 수 없는 후보. 결과 파일이 생기면 '결과 나옴', 날이 지나면 '늦음'"""
    out = []
    for h in cfg.get('hand') or []:
        f = h.get('done')
        p = None if not f else os.path.join(ledger, f[2:]) if f.startswith('L:') and ledger else None if f.startswith('L:') else os.path.join(hub, f)
        got = bool(p and os.path.exists(p))
        late = not got and h.get('next') and h['next'] < today
        out.append({'name': h['name'], 'state': '결과 나옴, 확인 중' if got else h['state'] + (', 늦음' if late else ''), 'late': bool(late), **({'by': h['by']} if h.get('by') else {}), 'next': h.get('next') or None, 'what': h['what']})
    return out


def chart(hub, today):
    """차트 시그널의 달마다 도는 길: 화면에 내지 않고 기록하는 신호, 판정 모델을 다시 학습한 결과"""
    reg = load(hub, 'chart/data/xsig_registry.json')
    rows = []
    for s in reg.get('signals') or []:
        if s.get('status') in ('shadow', 'shown'):
            v = s.get('live') or {}
            if s.get('track') == 'council':                                 # 서버가 채점하지 않고 회의가 판정한다
                rows.append({'name': s['name'], 'state': '화면에 내지 않고 기록 중', 'say': '공포 국면이 새로 세 번 오면 회의에서 다시 판정', 'next': None, 'what': None})
                continue
            n = v.get('n') or v.get('events') or 0
            rows.append({'name': s['name'], 'state': '화면에 표시 중' if s['status'] == 'shown' else '화면에 내지 않고 기록 중', 'done': n, 'need': 300, 'say': f"{n}건 채점" if n else '아직 결과 없음',
                         'next': str(s.get('review_after') or '')[:10] or None, 'what': '올릴지 내릴지 정함'})
    if today[8:] >= '03' and today >= '2027-01' and not isinstance(load(hub, f'chart/db/xsig/prereg/{today[:7]}.json').get('candidates'), list):
        rows.insert(0, {'name': '이번 달에 시험할 새 차트 신호', 'state': '등록되지 않았거나 비어 있음, 늦음', 'late': True, 'next': None, 'what': None})
    m = load(hub, 'chart/db/model_decisions.json', empty=[])
    changed = [{'d': x['date'], 'what': '판정 모델을 새로 학습한 것으로 바꿈' if x.get('adopted') else '다시 학습한 판정 모델이 지금보다 못해 쓰지 않음'} for x in m[-2:]]
    dead = sum(s.get('status') in ('rejected', 'retired') for s in reg.get('signals') or [])
    return rows, changed, dead, [{'d': monthly(today, 2), 'what': '새 차트 신호 고르기, 판정 모델 다시 학습'}, {'d': monthly(today, 3), 'what': '고른 신호의 과거 시험과 기록 중인 신호 채점'}]


def ta(hub, today, shut):
    b, log = load(hub, 'ta/evo/book.json'), lines(os.path.join(hub, 'ta/log/challenger-*.jsonl'))
    if not log:
        return [], [], []
    at = ahead(log[0]['d'], 60, shut)
    rows = [{'name': n, 'state': '실전 기록 중', 'done': 0, 'need': None, 'say': f'{k}일 기록', 'next': at, 'what': '첫 결과가 나옴'}
            for n, k in (('새로 낳은 사는 규칙 하나', len(log)), ('새로 낳은 규칙 열 개의 연합', len(lines(os.path.join(hub, 'ta/log/team-*.jsonl')))))]
    return rows, [{'d': x['d'], 'what': x['what']} for x in (b.get('changes') or [])[:3]], [{'d': sunday(today, (1, 4, 7, 10)), 'what': '새 지표를 넣어 규칙을 다시 낳기'}, {'d': at, 'what': '도전자의 첫 결과'}]


def fund(hub, today):
    e = load(hub, 'fund/evolve.json')
    s = e.get('sum') or {}
    n = s.get('n') or 0
    q = s.get('quarters') or 0
    return [{'name': f"자연선택으로 얻은 추정법({e.get('gen')}세대)", 'state': '실전 기록 중', 'done': q, 'need': 4, 'say': f"예측 {len(e.get('open') or {}):,}건이 실적을 기다림, {n:,}건 채점"}] if e else [], [{'d': sunday(today, (1, 4, 7, 10)), 'what': '화면이 쓰는 어림과 새 추정법 견주기'}]


def regime(hub):
    a, c = load(hub, 'regime/arena.json'), load(hub, 'core/evo/change/202612-regime.json')
    v, rows = a.get('versus') or {}, []
    for r in a.get('rows') or []:
        if r['id'] != 'now':
            x = v.get(r['id']) or {}
            rows.append({'name': r['name'], 'state': '실전에서 겨루는 중', 'new': False, 'done': a.get('done') or 0, 'need': a.get('need') or 10, 'say': '아직 결과 없음' if not a.get('done') else '지금보다 나음' if (x.get('diff') or 0) > 0 else '지금보다 못함'})
    return rows


def pbrank(hub, today, shut):
    p = load(hub, 'pb/evo.json')
    rows = [r for r in p.get('rows') or [] if not r.get('control') and r['id'] != p.get('champion')]
    n = max([(r.get('versus') or {}).get('blocks', 0) for r in rows] or [0])
    if not rows:
        return []
    return [{'name': f'펀더멘털과 타점을 섞는 비율 {len(rows)}가지', 'state': '실전에서 겨루는 중', 'new': True, 'done': n, 'need': 4, 'say': '아직 결과 없음' if not n else f"{sum((r.get('versus') or {}).get('r60', 0) > 0 for r in rows)}가지가 지금보다 나음",
             'next': sunday(max(today, ahead(p.get('since') or today, 240, shut))), 'what': '바꿀 수 있는 첫날'}]


def table(hub, ledger=None, now=None, history=()):
    """노선도에 실을 계획표. history = 노선도의 바뀐 기록 [{at, id, kind, what}]"""
    now = now or dt.datetime.now(KST)
    today = now.date().isoformat()
    cfg = load(HERE, 'plan_apps.json')
    S = cfg['shared']
    out, bad, torn = {}, [], False
    try:
        book = load(hub, 'core/evo/find/book.json').get('cands')
        torn = not isinstance(book, dict)
    except Unread:
        torn = True
    book = {} if torn else book
    shut = set((load(hub, 'core/calendar.json').get('us') or {}).get('closed') or {})
    spans, track = settings(hub)
    pub, prv = os.path.join(hub, 'core/evo'), os.path.join(ledger or '', 'wealth/evo')
    wait = {}
    for c in book.values():
        if not c.get('first'):
            wait.setdefault(c['track'], []).append(c['name'])
    sat, sun, top = weekday(today, 5), weekday(today, 6), sunday(today)
    for app, c in cfg['apps'].items():
        try:
            out[app] = one(app, c, S, book, spans, track, wait, hub, ledger, pub, prv, today, shut, sat, sun, top, history)
        except Exception as e:  # noqa: BLE001 — 한 앱의 자료 모양이 바뀌어도 나머지는 보인다
            bad.append(app)
            out[app] = {'judge': c.get('judge'), 'bad': f'기록을 읽지 못함({type(e).__name__})', 'cands': [dict(UNREAD)], 'next': [], 'changed': []}
    if torn:
        bad.append('book')
        for x in out.values():
            if 'waiting' in x:                                      # 새 기준을 찾는 앱은 후보가 0개인 것이 아니라 모르는 것이다
                x['cands'].insert(0, {**UNREAD, 'name': '새로 찾은 기준'})
    return {'made': now.isoformat(timespec='minutes'), 'apps': out, 'bad': bad,
            'sum': {**({'bad': '새 기준 장부를 읽지 못해 시험한 수를 알 수 없음'} if torn else {}), 'tried': sum(1 for c in book.values() if c.get('first')), 'passed': sum(1 for c in book.values() if (c.get('final') or {}).get('ok')), 'waiting': sum(map(len, wait.values())),
                    'live': sum(x.get('live_n', 0) for x in out.values()), 'late': sum(k.get('late', False) for x in out.values() for k in x['cands'])}}


def settings(hub):
    """공용 틀의 기간과 갈래. 코드가 정한 값을 그대로 쓴다"""
    import sys
    for p in (os.path.join(HERE, 'find'), HERE):
        if p not in sys.path:
            sys.path.insert(0, p)
    import apps
    import find
    return apps.APPS, find.APPS


def one(app, c, S, book, spans, track, wait, hub, ledger, pub, prv, today, shut, sat, sun, top, history):
    key, private = c.get('arena'), c.get('private') or app == 'guru'
    kind = c.get('track') or track.get(key)
    cands, nxt, changed, dead = hands(c, hub, ledger, today), [], [], 0
    r = {'judge': c['judge'], 'ask': bool(c.get('ask'))}
    for k in ('find', 'find_by', 'find_at', 'test', 'test_by', 'test_at', 'swap_by', 'back', 'drop'):
        r[k] = c.get(k) or (S['tests'][kind] if k == 'test' and kind else S.get(k))
    if c.get('ask'):
        r['swap_by'] = '석스님께 여쭌 뒤에만. ' + (c.get('swap_by') or S['swap_by'])
    a = {}
    if key:
        sp = spans[key]
        a = arena(hub, prv if private else pub, key, sp, book, today, shut) if ledger or not private else {'rows': [], 'logged': 0, 'graded': 0}
        cands += a['rows']
        dead += a.get('dead') or 0
        need = 4 if sp['span'] >= 40 else 6
        r['live'] = f"적은 날부터 {sp['span']}거래일 뒤의 결과로 채점한다. 기간이 겹치지 않는 결과 {need}번이 필요하다" + ('' if need == 4 else '(과거 시험을 끝까지 넘은 기준은 4번)')
        r['swap'] = c.get('swap') or f"겹치지 않는 결과 {need}번에서 평균이 지금 방법보다 낫고, 모든 날로 재도 나으면 바꾼다. 앞선 폭은 묻지 않는다. 다만 그 앱의 원래 방식이 절반 넘게 남는 방법만 넣는다"
        r.update(first=a.get('first'))
        if a.get('grade'):
            nxt.append({'d': a['grade'], 'what': '실전 기록의 첫 채점'})
        if a.get('first'):
            nxt.append({'d': a['first'], 'what': '바꿀 수 있는 첫날'})
    r['live'], r['swap'] = c.get('live') or r.get('live'), c.get('swap') or r.get('swap')
    for k in ('live', 'drop'):
        if c.get(k + '_more'):
            r[k] = f"{r[k]}. {c[k + '_more']}"
    if app == 'chart':
        x, changed, d, n = chart(hub, today)
        cands, dead, nxt = [h for h in cands if 'done' not in h] + x + a['rows'], dead + d, nxt + n
    elif app == 'ta':
        x, changed, n = ta(hub, today, shut)
        cands, nxt = cands + x, nxt + n
    elif app == 'fund':
        x, n = fund(hub, today)
        cands, nxt = cands + x, nxt + n
    elif app == 'regime':
        cands += regime(hub)
        cands += [{'name': x['name'], 'state': '실전에서 겨루는 중', 'new': True, 'done': 0, 'need': 10, 'say': '아직 결과 없음'} for x in book.values() if x['track'] == 'regime' and (x.get('final') or {}).get('rule') and x['final'].get('ok') and x['name'] not in {h['name'] for h in cands}]      # arena.scouts()가 이 장부에서 바로 읽는다
    elif app == 'pb':
        cands = cands[:1] + pbrank(hub, today, shut) + cands[1:]
    elif app == 'future':
        P = sorted(load(hub, 'core/future/map.json').get('pieces') or [], key=lambda x: x['check'])
        cands += [{'name': x['name'], 'state': f"확률을 잠그고 기다리는 중({x['verdict']})", 'next': x['check'], 'what': '실제 비율로 채점'} for x in P]
        nxt += [{'d': '2027-06-30', 'what': '변화 전체 중간 채점'}]
    if kind:
        w = wait.get(kind) or []
        dead += sum(1 for x in book.values() if x['track'] == kind and x.get('first') and not (x.get('final') or x['first']).get('ok'))
        r['waiting'] = w
        nxt += [{'d': sat, 'what': f"새 기준 찾기" + (f", 기다리는 기준 {len(w)}개 과거 시험" if w else '')}, {'d': sun, 'what': '받은 기준을 섞어 1차 시험'}, {'d': top, 'what': '마지막 시험, 이긴 방법으로 바꾸기'}]
    nxt += [{'d': h['next'], 'what': f"{h['name']}: {h['what']}"} for h in cands if h.get('next') and h.get('what') and h['next'] >= today and app != 'future']
    if app == 'future':
        nxt += [{'d': h['next'], 'what': f"{h['name']}: {h['what']}"} for h in cands if h.get('next') and h['next'] >= today][:3]
    for p in sorted(glob.glob(os.path.join(prv if private else pub, 'change', f"*-{'pbrank' if app == 'pb' else key or app}.json"))):
        x = load(p)
        if x:
            changed.append({'d': str(x.get('made'))[:10], 'what': {'ask': '이긴 방법을 아스트라가 확인하는 중', 'no': '이긴 방법으로 바꾸자는 제안을 아스트라가 막아 지금 방법을 둠', 'yes': '아스트라가 통과시켜 앱에 넣는 중', 'done': '이긴 방법으로 바꿈'}.get(x.get('state'), '바꾸자는 제안이 나옴')})
    changed += [{'d': h['at'][:10], 'what': h['what']} for h in history if h.get('id') == app and h.get('kind') == '알림']
    seen, keep = set(), []
    for x in sorted(nxt, key=lambda x: x['d']):
        if x['d'] >= today and (x['d'], x['what']) not in seen:
            seen.add((x['d'], x['what']))
            keep.append(x)
    r.update(cands=cands, live_n=sum(x['state'].startswith(('실전', '화면')) for x in cands), dropped=dead, logged=a.get('logged'), graded=a.get('graded'), next=keep[:6], changed=sorted(changed, key=lambda x: x['d'], reverse=True)[:5])
    return r


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--hub', default=os.path.dirname(os.path.dirname(HERE)))
    ap.add_argument('--ledger')
    ap.add_argument('--brief', action='store_true', help='앱마다 한 줄')
    o = ap.parse_args()
    t = table(o.hub, o.ledger)
    if not o.brief:
        print(json.dumps(t, ensure_ascii=False, indent=1))
        return
    print(t['sum'], t['bad'])
    for k, x in t['apps'].items():
        print(f"{k:9} 후보 {len(x['cands'])} · 뺀 것 {x.get('dropped')} · 바꿀 수 있는 첫날 {x.get('first')} · 다음 " + ' / '.join(f"{n['d'][5:]} {n['what']}" for n in x['next'][:2]) + (f" · {x['bad']}" if x.get('bad') else ''))


if __name__ == '__main__':
    main()
