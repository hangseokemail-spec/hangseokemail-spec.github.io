#!/usr/bin/env python3
"""상황실 금융 노선도가 지도와 서버 작업표를 그대로 따르는지 본다. python3 core/workroom/test_map_state.py
지도(map.json)는 비공개 장부에 있어 여기서는 모양이 같은 작은 지도를 쓴다. 장부가 곁에 있으면 진짜 지도로도 한 번 본다."""
import copy, datetime as D, json, os, sys
H = os.path.dirname(os.path.abspath(__file__)); HUB = os.path.join(H, '..', '..')
sys.path.insert(0, H)
import extra as X, map_state as M
read = lambda *p: json.load(open(os.path.join(HUB, 'core', *p), encoding='utf-8'))  # noqa: E731
JL, now = read('runner', 'jobs.json')['jobs'], D.datetime(2026, 12, 30, 5, 40, tzinfo=X.KST)
FIN = {x['name'] for x in read('ops', 'fin_stop', '20261228.json')['server']}
n_ = lambda i, name, *run: {'id': i, 'name': name, 'run': [list(r) for r in run]}  # noqa: E731
MAP = {'frame': {'mats': ['s_text', 's_rep', 's_earn', 's_px', 's_mac', 's_big'], 'apps': [{'id': i, 'name': n} for i, n in
                 (('daily', 'Seoks Daily'), ('brief', '브리프'), ('radar', '실적 레이더'), ('top100', '기업 TOP100'), ('tech', '기술적 분석'), ('wealth', '자산관리사'))]},
       'nodes': [n_('s_text', '글로 읽는 자료', ('nd-telegram', '텔레그램 글'), ('feed-blogs', '이웃 블로그의 새 글')), n_('s_rep', '리포트', ('report-pick', '하루에 읽을 리포트 고르기')),
                 n_('s_earn', '실적과 어닝콜', ('filings-pull', '미국 공시 원문'), ('yf-est', '시장 예상'), ('fh-earnings', '발표 일정')), n_('s_px', '주가', ('prices-daily', '미국 일봉')),
                 n_('s_mac', '금리·유동성·심리', ('feed-macro', '금리와 지표'), ('feed-industry', '산업 지표')), n_('s_big', '큰손의 매매', ('sec-boards', '임원 거래')),
                 n_('daily', 'Seoks Daily', ('daily-ask', '대조와 교열'), ('daily-put', '새 판 올리기')), n_('brief', '브리프', ('nd-telegram', '소재'), ('deploy-site', '올리기')),
                 n_('radar', '실적 레이더', ('filings-pull', '원문'), ('radar-rebuild', '회사별 실적 화면')), n_('top100', '기업 TOP100', ('firm-story', '회사 설명'), ('signal-ask', '회사 조사 묻기')),
                 n_('tech', '기술적 분석', ('tech-build', '주가 흐름 계산')), n_('wealth', '자산관리사', ('wealth-book', '기록 옮기기'))],
       'edges': [{'f': a, 't': b, 'w': '', 'st': 'ok'} for a, b in (('s_text', 'daily'), ('s_mac', 'daily'), ('s_earn', 'radar'), ('s_px', 'radar'), ('s_earn', 'top100'), ('s_rep', 'top100'), ('s_px', 'tech'), ('s_px', 'wealth'), ('radar', 'wealth'), ('s_rep', 'brief'))]}
mine = {r[0] for n in MAP['nodes'] for r in n['run']}
mine |= {r[0] for r in M.BOX['run']}
assert mine <= {j['name'] for j in JL}, mine - {j['name'] for j in JL}

SOJE = {'day': '2026-12-29', 'in': 31, 'read': 23, 'sent': {'daily': 18, 'radar': 7}}


def turn(names, on, base=None):
    J = copy.deepcopy(base or BASE)
    for j in J:
        if j['name'] in names:
            j['enabled'] = on
    return J


BASE = copy.deepcopy(JL)
for j in BASE:   # 시험의 바탕: 지도에 적힌 작업만 켬
    j['enabled'] = j['name'] in mine


def go(jobs=None, st=None, live=None, hours=0, m=MAP, at=None):
    t = at or now
    s = {n: {'last_status': 'ok', 'last_ok': (t - D.timedelta(minutes=5)).isoformat(), 'last_end': (t - D.timedelta(minutes=5)).isoformat()} for n in mine}
    s.update(st or {})
    return M.build(m, jobs or BASE, {'checked_at': (t - D.timedelta(hours=hours)).isoformat(), 'jobs': s}, live or {}, t, X.missed, X.cron_times, FIN, SOJE)


old = lambda t, s='ok': {'last_status': s, 'last_ok': (t - D.timedelta(days=5)).isoformat(), 'last_end': (t - D.timedelta(days=5)).isoformat()}  # noqa: E731
run = lambda t, sec, *n: {x: {'phase': 'run', 'start': (t - D.timedelta(seconds=sec)).isoformat()} for x in n}  # noqa: E731
if sys.argv[1:2] == ['show']:   # look.js가 쓰는 보기 자료: 0 셋이 도는 중, 1 실패와 늦음, 2 앱이 여섯이고 아무것도 안 도는 때
    t = D.datetime.now(X.KST)
    six = copy.deepcopy(MAP); six['frame']['apps'].append({'id': 'newapp', 'name': '새로 만든 앱'}); six['nodes'].append(n_('newapp', '새로 만든 앱', ('silicon-index', '새 앱의 일')))
    print(json.dumps([lambda: go(live=run(t, 95, 'filings-pull', 'feed-macro', 'radar-rebuild'), at=t),
                      lambda: go(st={'filings-pull': old(t, 'fail'), 'yf-est': old(t), 'tech-build': old(t)}, at=t),
                      lambda: go(turn(['silicon-index'], True), m=six, at=t)][int(sys.argv[2])](), ensure_ascii=False)); sys.exit()
ids = lambda m: [x['id'] for x in m['app']]  # noqa: E731
one = lambda m, i: next(x for x in m['src'] + m['app'] + [m['core']] if x['id'] == i)  # noqa: E731
m = go()
assert [x['id'] for x in m['src']] == MAP['frame']['mats'] + ['s_box'] and m['live']
assert [e[:2] for e in m['edges'] if 's_box' in e] == [['s_box', a] for a in ('daily', 'radar', 'top100', 'tech')] and m['want'] == [] and m['jobs']['daily-soje']['at'] == ['s_box']   # 소재함: 실제로 읽는 앱만, 작업은 소재함 자리
assert one(m, 's_box')['q'] == f"12월 29일 소재 31건, 읽은 것 23건. 갈 곳은 {M.shelf()['daily']} 18건, {M.shelf()['radar']} 7건" and M.count(None) == M.count({'day': 'x'}) == ''
assert 's_box' not in [x['id'] for x in go(turn(['daily-soje', 'soje-digest'], False))['src']] and M.boxed(M.boxed(MAP)) == M.boxed(MAP)   # 끄면 사라지고, 지도에 생기면 두 번 그리지 않는다
full = M.boxed(MAP)
for part in ({**MAP, 'nodes': full['nodes']}, {**MAP, 'frame': full['frame']}, {**MAP, 'edges': full['edges']}):   # 지도에 일부만 생겨도 나머지를 채운다
    assert [x['id'] for x in go(m=part)['src']].count('s_box') == 1 and go(m=part)['edges'].count(['s_box', 'daily', '그날의 소재']) == 1
assert M.count({'day': '2027-01-01', 'in': 1, 'read': 2, 'sent': [1]}) == M.count({'day': '2027-01-01', 'in': 1e999, 'read': 2}) == M.count([1]) == ''
assert ids(m) == ['daily', 'radar', 'top100', 'tech', 'wealth'], ids(m)                          # 제 작업이 모두 꺼진 브리프는 그리지 않는다
assert 'brief' not in {t for _, t, _ in m['edges']} and 'brief' in ids(go(turn(['brief-lock'], True)))   # 켜면 저절로 나타난다
assert m['jobs']['filings-pull']['at'] == ['s_earn'] and m['jobs']['radar-rebuild']['at'] == ['radar']   # 앱 칸에도 적힌 재료 작업은 재료가 맡는다
shelf = M.shelf(); assert shelf.get('tech') and all(one(m, i)['name'] == shelf[i] for i in ('tech', 'radar', 'top100', 'daily')), shelf   # 가판대 이름을 따라감
r = go(live=run(now, 60, 'filings-pull'))
assert one(r, 's_earn')['s'] == 'run' and r['jobs']['filings-pull']['start'] and one(r, 'radar')['s'] == 'rest'
b = go(st={'filings-pull': {'last_status': 'fail', 'last_end': (now - D.timedelta(hours=1)).isoformat()}})
assert one(b, 's_earn')['s'] == 'bad' and one(b, 's_earn')['bad'] == 1
fix = go(st={'filings-pull': {'last_status': 'fail', 'last_end': (now - D.timedelta(hours=1)).isoformat()}}, live={'filings-pull': {'phase': 'ok', 'start': now.isoformat(), 'end': now.isoformat()}})
assert one(fix, 's_earn')['s'] == 'rest'                                                         # 실행기의 새 소식이 묵은 기록을 이긴다
assert one(go(st={'filings-pull': {'last_status': 'oom', 'last_end': now.isoformat()}}), 's_earn')['s'] == 'bad'
assert one(go(st={'yf-est': old(now)}), 's_earn')['late'] == 1
assert set(ids(go(turn([j['name'] for j in JL if j['name'].startswith('tech-')], False)))) == {'daily', 'radar', 'top100', 'wealth'}   # 끄면 칸과 길이 함께 사라진다
assert go(turn(['fusion-score'], True))['jobs']['fusion-score']['at'] == ['core']                # 자리가 없는 금융 작업은 몸통이 맡는다
# 아침에 보는 전날 예비 차례(1/1): daily는 그날 성공했으면 늦음이 아니고, 자정 넘어 주운 앞날 몫은 그날 성공이 아니다
at = lambda d, h, mi=0: D.datetime(2026, 12, d, h, mi, tzinfo=X.KST)
miss = lambda cron, ok: X.missed([{'name': 'a', 'daily': True, 'late_ok_min': 90, 'cron': cron}], {'a': {'last_ok': ok.isoformat(), 'last_end': ok.isoformat()}}, at(31, 9, 40))
assert not miss(['40 15 * * *', '10 18 * * *'], at(30, 15, 45))          # 그날 성공 뒤의 예비 차례
assert miss(['40 15 * * *', '10 18 * * *'], at(29, 15, 45))              # 그날 성공이 없으면 늦음
assert miss(['40 23 * * *'], at(30, 0, 10))                               # 29일 몫을 30일 0시 10분에 함
assert not go(hours=3)['live']                                                                  # 서버 기록이 끊기면 정상이라고 하지 않는다
print('통과')
real = os.path.join(os.environ.get('SEOKS_LEDGER_DIR') or os.path.join(HUB, '..', 'seoks-ledger'), 'finance-map', 'map.json')
if os.path.exists(real):
    g = M.build(json.load(open(real, encoding='utf-8')), JL, read('ops', 'runner_status.json'), {}, D.datetime.now(X.KST), X.missed, X.cron_times, FIN, read('data', 'apps', 'soje.json'))
    print('지금:', ', '.join(f"{x['name']} {x['n']}" for x in g['src'] + g['app'] + [g['core']]), '| 길', len(g['edges']))
