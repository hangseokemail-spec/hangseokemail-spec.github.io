#!/usr/bin/env python3
"""API 카드기 자체 시험(키·API 없이) — 가짜 응답으로 코드 길·인용 대조·'사실마다 주인 한 칸'·말 맞힘·비용 기록·할 일 고르기·v2_build 합치기를 본다.

  python3 core/radar/api_card_test.py        # 통과하면 '통과 N/N'과 0으로 끝남

픽스처의 회사·발언·숫자는 모두 지어낸 짧은 가짜 문장이다(실제 녹취·인용 없음).
"""
import datetime as dt, glob, json, os, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import api_card as AC

OK, ALL = [0], [0]


def t(name, cond, info=''):
    ALL[0] += 1
    if cond:
        OK[0] += 1
    print(('  통과 ' if cond else '  실패 ') + name + ('' if cond else f' — {info}'))


# ───── 가짜 원문(지어낸 문장) ─────
P1 = 'Good afternoon and welcome to the Example Widgets fiscal fourth quarter call.'
P2 = 'Revenue was a record 10.2 billion dollars, up strongly from last year. Our widget supply is sold out through calendar 2027.'
P3 = 'For the first quarter we expect revenue between 11.0 and 11.4 billion dollars.'
Q1 = 'Can you talk about pricing for next year?'
Q2 = 'Pricing remains firm and long-term agreements now cover most of our volume.'
PRESS = 'Example Widgets reports results.\n\nGross margin was 41 percent for the quarter.'


def digest(tk, date, fq):
    return {'sym': tk, 'company': 'Example Widgets', 'fiscal_q': fq, 'call_date': date,
            'sections': {'prepared': [{'speaker': 'Ann CEO', 'role': 'CEO', 'text': P1}, {'speaker': 'Bob CFO', 'role': 'CFO', 'text': P2},
                                      {'speaker': 'Bob CFO', 'role': 'CFO', 'text': P3}],
                         'qa': [{'speaker': 'Cy Lee', 'role': 'Analyst', 'text': Q1}, {'speaker': 'Ann CEO', 'role': 'CEO', 'text': Q2}]}}


EXTRACT = {
    'facts': [
        {'id': 'f1', 'kind': 'num', 'ko': '분기 매출은 102억 달러로 사상 최대다.', 'quote': 'Revenue was a record 10.2 billion dollars', 'loc': 'P1',
         'metric': 'revenue', 'value': 10.2, 'unit': 'USD_B', 'period': 'FY2026Q4'},
        {'id': 'f2', 'kind': 'said', 'ko': '부품 공급이 2027년까지 다 팔렸다.', 'quote': 'supply is sold out until 2028', 'loc': 'P2'},
        {'id': 'f3', 'kind': 'guide', 'ko': '다음 분기 매출을 110억~114억 달러로 본다.', 'quote': 'we expect revenue between 11.0 and 11.4 billion dollars',
         'loc': 'P3', 'metric': 'revenue', 'lo': 11.0, 'hi': 11.4, 'unit': 'USD_B', 'period': 'FY2027Q1'},
        {'id': 'f4', 'kind': 'said', 'ko': '가격은 단단하다.',
         'quote': 'Pricing remains firm and long-term agreements now cover most of our volume going forward into next year', 'loc': 'Q2'},
        {'id': 'f5', 'kind': 'said', 'ko': '매출이 기록을 세웠다.', 'quote': 'revenue was a record 10.2 billion dollars', 'loc': 'P2'},
        {'id': 'f6', 'kind': 'num', 'ko': '매출총이익률은 41%다.', 'quote': 'Gross margin was 41 percent', 'loc': 'R9'},
    ],
    'changed': [{'kind': 'up', 'text': '공급 완판 기간이 길어졌다.', 'fact': 'f2'}, {'kind': 'new', 'text': '전망 범위를 처음 냈다.', 'fact': 'f3'}],
    'guide': [{'item': '다음 분기 매출', 'value': '110억~114억 달러', 'vs_prev': '올림', 'fact': 'f3', 'metric': 'revenue', 'lo': 11.0, 'hi': 11.4,
               'unit': 'USD_B', 'period': 'FY2027Q1'}],
    'said_vs_done': [{'item': '매출', 'verdict': 'beat', 'fact': 'f1'}],
}
RETRY = {'fix': [{'id': 'f2', 'quote': 'Our widget supply is sold out through calendar 2027', 'loc': 'P2'},
                 {'id': 'f4', 'quote': 'pricing is great and so on', 'loc': 'Q2'}]}
JUDGE = {'bneck': {'sold_out': {'value': '2027년 말', 'unit': '기간', 'vs_prev': 'up', 'fact': 'f2', 'ko': '2027년까지 완판'},
                   'volume': None, 'capex': {'value': 'x', 'fact': 'f99'}, 'price': {'value': '단단', 'vs_prev': 'same', 'fact': 'f4', 'ko': '가격 유지'},
                   'lta': None},
         'left': [{'q': 'sold_out', 'eff': 'up', 'text': '위젯 마디 공급이 2027년까지 막혀 병목이 더 조였다.', 'fact': 'f2'},
                  {'q': 'price', 'eff': 'up', 'text': '가격이 단단해 공급사 쪽 힘이 세다.', 'fact': 'f4'}]}
SEEN = []


def fake_call(meter, label, model, system, blocks, max_tokens=16000, tries=6, think_budget=None):
    SEEN.append((label, model, [b if isinstance(b, str) else ('<원문>', b[1]) for b in blocks]))
    if '추출' in label:
        meter.add(model, {'input_tokens': 300, 'output_tokens': 900, 'cache_creation_input_tokens': 5000}, label)
        return '```json\n' + json.dumps(EXTRACT) + '\n```'
    if '인용 다시' in label:
        meter.add(model, {'input_tokens': 200, 'output_tokens': 100, 'cache_read_input_tokens': 5000}, label)
        return json.dumps(RETRY)
    if '병목' in label:
        meter.add(model, {'input_tokens': 1500, 'output_tokens': 600}, label)
        return '판정은 아래와 같다.\n' + json.dumps(JUDGE)
    raise AssertionError(label)


def main():
    tmp = tempfile.mkdtemp(prefix='radar_api_test_')
    L = os.path.join(tmp, 'ledger')
    AC.RUNS = os.path.join(tmp, 'runs')
    AC.CA.LEDGER = os.path.join(tmp, 'api_ledger')  # 공용 통로 장부·경보도 임시 폴더로(진짜 장부·편지함을 더럽히지 않게)
    AC.CA.INBOX = os.path.join(tmp, 'api_inbox')
    AC.CA._alert_state_path = lambda: os.path.join(tmp, 'api_alert.json')
    AC.CALL = fake_call
    today = AC.now().date()
    d_new = (today - dt.timedelta(days=2)).isoformat()
    d_old = (today - dt.timedelta(days=95)).isoformat()
    os.makedirs(os.path.join(L, 'digest', 'calls'))
    for d, fq in ((d_new, 'FY2026Q4'), (d_old, 'FY2026Q3')):
        json.dump(digest('EXW', d, fq), open(os.path.join(L, 'digest', 'calls', f'{d}-EXW.json'), 'w'))
    json.dump(digest('NVDA', d_old, 'FY2026Q3'), open(os.path.join(L, 'digest', 'calls', f'{d_old}-NVDA.json'), 'w'))
    json.dump(digest('KO', d_old, 'FY2026Q3'), open(os.path.join(L, 'digest', 'calls', f'{d_old}-KO.json'), 'w'))
    # 지난 카드(지난 분기 전망 98억~100억 달러 → 이번 102억이면 beat)
    prev = {'ticker': 'EXW', 'call_date': d_old, 'fiscal_q': 'FY2026Q3', 'facts': [{'id': 'f1', 'kind': 'guide', 'ko': '다음 분기 98억~100억 달러'}],
            'guide': [{'item': '다음 분기 매출', 'value': '98억~100억 달러', 'metric': 'revenue', 'lo': 9.8, 'hi': 10.0, 'unit': 'USD_B',
                       'period': 'FY2026Q4', 'fact': 'f1'}],
            'bneck': {'sold_out': {'value': '2026년 말', 'fact': 'f1'}}, 'check': {'ok': True}}
    AC.jsave(AC.card_path(L, f'{d_old}-EXW'), prev)

    print('1) 인용 대조(코드)')
    turns = {'P1': P1, 'P2': P2}
    an = AC.norm(P1 + ' ' + P2)
    t('정확히 있음', AC.find_quote('Our widget supply is sold out', 'P2', turns, an)[0])
    t('위치 고침', AC.find_quote('Our widget supply is sold out', 'P1', turns, an)[1] == 'P2')
    t('곡선 따옴표·공백 맞춤', AC.find_quote('Revenue  was a record', 'P2', turns, an)[0])
    t('15단어 이상 거절', not AC.find_quote(' '.join(['word'] * 15), 'P2', turns, an)[0])
    t('줄임표 거절', not AC.find_quote('Revenue was ... record', 'P2', turns, an)[0])
    t('원문에 없음 거절', AC.find_quote('demand is collapsing everywhere now', 'P2', turns, an)[2] == '원문에 없음')

    print('2) 주인 한 칸 검사')
    bad = {'facts': [{'id': 'a', 'quote': 'one two three'}, {'id': 'b', 'quote': 'One two  three'}, {'id': 'c', 'quote': ' '.join(['w'] * 16)}],
           'left': [{'fact': 'a', 'eff': 'up', 'text': '3% 늘었다'}], 'changed': [{'fact': 'a', 'text': '3% 늘었다'}],
           'guide': [{'fact': 'zz', 'item': '3% 늘었다'}], 'said_vs_done': [], 'bneck': {'nope': None}}
    r = AC.check_card(bad)
    es = ' | '.join(r['errors'])
    t('두 칸 사실 잡음', '두 칸' in es, es)
    t('없는 사실 잡음', '없는 사실 zz' in es, es)
    t('같은 인용 잡음', '같은 인용' in es, es)
    t('15단어 인용 잡음', '15단어' in es, es)
    t('같은 숫자 3회 잡음', '같은 숫자 3%' in es, es)
    t('모르는 bneck 키 잡음', 'bneck 모르는 키' in es, es)
    s2 = {'facts': [{'id': 'x', 'kind': 'said'}, {'id': 'g', 'kind': 'guide'}],
          'left': [{'fact': 'x'}], 'changed': [{'fact': 'x'}, {'fact': 'g'}], 'guide': [{'fact': 'g'}], 'said_vs_done': []}
    AC.settle_owners(s2)
    t('정리: said→left, guide→guide', [x['fact'] for x in s2['left']] == ['x'] and s2['changed'] == [] and [x['fact'] for x in s2['guide']] == ['g'], s2)

    print('3) 할 일 고르기')
    new = AC.todo_new(L)
    t('새 콜만(14일 안)', new == [f'{d_new}-EXW'], new)
    t('--only 분기 지정', AC.pick_only(L, 'EXW:FY2026Q3,NVDA') == [f'{d_old}-EXW', f'{d_old}-NVDA'])
    ch = os.path.join(HERE, 'chains.json')
    home = (AC.jl(ch, {}) or {}).get('home') or {}
    bf = AC.todo_backfill(L, 5)
    t('메우기: 카드 있는 콜 빼고 실 회사 먼저', f'{d_old}-EXW' not in bf and (not home.get('NVDA') or bf[0].endswith('-NVDA')), bf)

    print('4) 한 장 만들기(가짜 응답)')
    live = os.path.join(L, 'digest', 'calls', 'live', f'{d_new}-EXW')
    os.makedirs(live)
    json.dump({'sym': 'EXW', 'text': PRESS}, open(os.path.join(live, 'press.json'), 'w'))
    card = AC.run_one(L, f'{d_new}-EXW')
    t('카드 만듦', card is not None)
    if not card:
        return finish(tmp)
    fs = {f['id']: f for f in card['facts']}
    t('loc 코드가 고침(P1→P2)', fs['f1']['loc'] == 'P2', fs['f1'])
    t('틀린 인용 다시 물어 고침', fs['f2']['quote'].startswith('Our widget supply') and fs['f2']['loc'] == 'P2', fs['f2'])
    t('다시도 틀리면 비움', fs['f4']['quote'] == '' and fs['f4'].get('quote_fail'), fs['f4'])
    t('같은 인용 뒤 것 비움', fs['f5']['quote'] == '', fs['f5'])
    t('보도자료 문단 위치(R)', fs['f6']['loc'] == 'R2', fs['f6'])
    q = card['check']['quotes']
    t('인용 집계(6개 중 4 통과·다시 물음 2·비움 1)', (q['n'], q['ok'], q['retried'], q['emptied']) == (6, 4, 2, 1), q)
    owners = {}
    dup = []
    for col in AC.OWNERS:
        for x in card[col]:
            if x['fact'] in owners:
                dup.append(x['fact'])
            owners[x['fact']] = col
    t('사실마다 주인 한 칸', not dup, dup)
    t('f2(said)는 left 주인', owners.get('f2') == 'left', owners)
    t('f3(guide)는 guide 주인', owners.get('f3') == 'guide', owners)
    sv = card['said_vs_done']
    t('말 맞힘 코드 계산(beat, 중간값 대비 +3.0%)', len(sv) == 1 and sv[0]['src'] == 'code' and sv[0]['verdict'] == 'beat' and sv[0]['diff'] == 3.0 and sv[0]['fact'] == 'f1', sv)
    t('bneck 없는 사실은 버림', card['bneck']['capex'] is None and card['bneck']['sold_out']['fact'] == 'f2' and set(card['bneck']) == set(AC.BQ), card['bneck'])
    t('빌드 검사 통과', card['check']['ok'], card['check'])
    t('모델 등급(work·judge)', SEEN[0][1] == AC.tier_model('work') and SEEN[-1][1] == AC.tier_model('judge'), [s[1] for s in SEEN])
    t('캐시 표시: 원문 묶음 블록', SEEN[0][2][0] == ('<원문>', True))
    t('인용 다시 물을 때는 원문 조각만', isinstance(SEEN[1][2][0], str) and SEEN[1][2][0].startswith('원문 조각'))
    c = card['cost']
    t('cost 칸(3콜·캐시 읽기·달러)', c['calls'] == 3 and c['cache_read'] == 5000 and c['usd'] > 0, c)
    runs = glob.glob(os.path.join(AC.RUNS, '*', '*.json'))
    rec = AC.jl(runs[0], {}) if runs else {}
    t('비용 기록 파일(레이더·인용 없음)', len(runs) == 1 and rec.get('app') == 'radar' and 'quote' not in json.dumps(rec), runs)
    t('오늘 사용액 합계', abs(AC.spent(AC.now().strftime('%Y-%m-%d')) - c['usd']) < 0.002)
    t('만든 뒤 새 할 일 없음', AC.todo_new(L) == [])
    open(os.path.join(live, 'prepared.txt'), 'w').write('Example Widgets prepared remarks. Demand stays ahead of supply.')
    t('IR 준비 원고가 늘면 다시 할 일', AC.todo_new(L) == [f'{d_new}-EXW'])

    print('5) 한도')
    AC.DAY_CAP = c['usd'] + 0.5
    t('하루 상한 넘으면 멈춤', not AC.budget_ok(1.0)[0])
    AC.DAY_CAP = 15.0

    print('6) v2_build 합치기')
    import v2_build as VB
    vc = AC.jl(AC.card_path(L, f'{d_new}-EXW'))
    cards = VB.api_cards(L)
    t('검사 통과 최근 카드 고름', cards.get('EXW', {}).get('call_date') == d_new, list(cards))
    v = VB.api_view(vc)
    allq = [x.get('quote') for col in ('left', 'changed', 'guide', 'said_vs_done') for x in v[col] if x.get('quote')]
    t('화면 칸 인용 한 번씩', len(allq) == len(set(allq)), allq)
    t('left 3줄 이하·글 있음', 0 < len(v['left']) <= 3 and all(x['text'] for x in v['left']))
    t('bneck 인용 없음', all('quote' not in (x or {}) for x in v['bneck'].values()))
    t('날짜 가까움', VB.near('2026-12-01', '2026-12-03') and not VB.near('2026-12-01', '2026-12-09'))

    print('7) 사용량 장부(ask_usage) 레이더 줄')
    sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
    import ask_usage as AU
    day = AC.now().strftime('%Y-%m-%d')
    hub_runs = os.path.join(AU.HUB, 'core', 'radar', 'api', 'runs')
    moved = None
    try:
        orig = AU.HUB
        AU.HUB = tmp
        os.makedirs(os.path.join(tmp, 'core', 'radar', 'api'), exist_ok=True)
        shutil.copytree(AC.RUNS, os.path.join(tmp, 'core', 'radar', 'api', 'runs'))
        rr = AU.radar_runs(day)
        t("'radar|api-card' 줄", 'radar|api-card' in rr and rr['radar|api-card']['n'] == 1, rr)
        t('레이더 경보 기준 하루 15·월 150', AU.APP_DAY.get('radar') == 15.0 and AU.APP_MONTH.get('radar') == 150.0)
    finally:
        AU.HUB = orig
    return finish(tmp)


def finish(tmp):
    shutil.rmtree(tmp, ignore_errors=True)
    print(f'통과 {OK[0]}/{ALL[0]}')
    sys.exit(0 if OK[0] == ALL[0] else 1)


if __name__ == '__main__':
    main()
