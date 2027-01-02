"""data.json과 회사 수가 다른 날의 예시를 만든다. python3 make.py <top100 저장소>
분기 값은 앱의 지금 자료에서 읽고, 자료 표에 아직 없는 마지막 분기는 앱 글의 값을 적어 assert로 맞춰 본다."""
import json, sys
from copy import deepcopy
from pathlib import Path

from check import num, shown

REPO, HERE = Path(sys.argv[1]), Path(__file__).parent
app = lambda t: json.loads((REPO / f'data/{t}.json').read_text())
eok = lambda v: round(v * 10, 1)
o, a, r, c, m = map(app, ('ORCL', 'AVGO', 'RY', 'COST', 'MU'))

oq = o['quarters'][-6:]                                       # 그 앞 분기는 현금이 남아서(+0.7억) 아래 막대가 없다
assert oq[-1]['end'] == '2026-08-31' and o['kpis'][2][1] == '-$24.4B' and o['results']['beat'][-2][3] == 22.09
ai = a['mix']['parts'][0]['chart']['series'][0]['values'][-6:] + [22.3]
assert ai[-2] == 16.7 and a['results']['beat'][-1][1:3] == [38.7, 37.2]
ni = {q['l']: q['ni'] for q in r['quarters']}
year = [sum(ni[f'{y} Q{i}'] for i in (1, 2, 3, 4)) for y in (2024, 2025, 2026)]
assert round(year[-1], 1) == 23.1 == round(max(year), 1)
assert '46~58배' in c['val']['lede'] and '약 49배' in c['val']['lede']
pe = {p['t']: p['pe'] for p in c['peers']}
beat = [b[3] for b in m['results']['beat'] if b[3]]
assert beat[-1] == 63.613 and len(beat) == 7


def item(t, name, d0, was, d1, now, chart, stat, when, what):
    """chart와 stat의 proves는 지금 생각에서 맡은 마디, says는 그림의 마지막 값이 가는 쪽."""
    return dict(t=t, name=name, before=dict(date=d0, text=was), now=dict(date=d1, text=now), chart=chart, stat=stat, next=dict(when=when, what=what))


items = [
    item('ORCL', '오라클', '2026-11-25', 'AI 계약은 쌓였고, 돈이 시험대다', '2026-12-14', '매출은 앞당겼고, 현금 적자는 더 깊어졌다',
         dict(kind='updown', proves=['매출은 앞당겼고', '현금 적자는 더 깊어졌다'], says=['up', 'down'], caption='석 달 합계, 달러', unit='억', upName='매출', downName=['투자하고', '남은 현금'],
              months=[q['end'][:7] for q in oq] + ['2026-11'], up=[eok(q['rev']) for q in oq] + [220.9], down=[eok(q['fcf']) for q in oq] + [-244],
              alt='매출은 221억 달러로 가장 많고, 투자하고 남은 현금은 마이너스 244억 달러로 가장 적다'),
         None, '3/11쯤', '모자란 현금이 하반기에 50억 달러쯤으로 줄어드는지',),
    item('AVGO', '브로드컴', '2026-11-24', 'AI 칩 매출은 세 배, 고객 의존은 더 깊어졌다', '2026-12-09', 'AI 칩 매출은 3.5배, 다음 분기 전망도 시장 예상을 넘었다',
         dict(kind='columns', proves=['AI 칩 매출은 3.5배'], says=['up'], caption='AI 칩 매출, 석 달 합계, 달러', unit='억', yearAgo=True, values=[eok(v) for v in ai],
              months=['2025-04', '2025-07', '2025-10', '2026-01', '2026-04', '2026-07', '2026-10'], alt='AI 칩 매출이 1년 전 65억 달러에서 223억 달러로 늘었다'),
         dict(proves='다음 분기 전망도 시장 예상을 넘었다', value='387억', words='다음 분기 전체 매출 전망. 시장 예상은 372억 달러', dir=None), '3/4쯤', '영업이익률이 회사 전망인 66%를 지키는지',),
    item('RY', '캐나다 왕립은행', '2026-11-26', '이익은 최고, 비싼 몸값이 시험대', '2026-12-03', '연간 최대 이익, 4분기는 자본시장이 발목',
         dict(kind='change', proves=['4분기는 자본시장이 발목'], says=['down'], caption='자본시장 순이익 증가율, 1년 전보다', names=['3분기', '4분기'], values=[16, -2], alt='자본시장 순이익 증가율이 16%에서 마이너스 2%로 바뀌었다'),
         dict(proves='연간 최대 이익', value=f'{year[-1] * 10:.0f}억', unit='캐나다 달러', words='한 해 순이익. 최대', dir='up'), '2/25쯤', '자본시장 순이익이 돌아오는지',),
    item('COST', '코스트코', '2026-11-24', '흔들림 없는 사업, 값은 이미 비싸다', '2026-12-10', '회원은 다시 늘었지만, 값은 여전히 비싸다',
         dict(kind='peers', proves=['값은 여전히 비싸다'], caption='주가는 한 해 이익의 몇 배', unit='배', band=[46, 58], bandName='지난 3년 대부분 46~58배',
              rows=[dict(n='코스트코', v=49), dict(n='월마트', v=pe['WMT']), dict(n="BJ's", v=pe['BJ']), dict(n='타깃', v=pe['TGT'])], alt='코스트코 주가는 이익의 49배로 월마트와 비슷하고 다른 두 곳의 두 배가 넘는다'),
         dict(proves='회원은 다시 늘었지만', value='4.0%', words='유료 회원 증가율, 1년 전보다. 앞 분기는 3.8%', dir='up'), '1월 초', '미리 사 둔 탓에 12월 매출이 줄었는지',),
    item('MU', '마이크론', '2026-11-24', '사상 최대 실적, 주가는 정점을 걱정', '2026-12-17', '또 사상 최대, 수요 경고에 주가는 주춤',
         dict(kind='columns', proves=['또 사상 최대'], says=['up'], caption='매출, 석 달 합계, 달러', unit='억', values=[eok(v) for v in beat],
              months=['2025-05', '2025-08', '2025-11', '2026-02', '2026-05', '2026-09', '2026-12'], alt='매출이 636억 달러로 또 가장 많다'),
         dict(proves='수요 경고에 주가는 주춤', value='3~6%', words='발표 뒤 시간외 거래의 주가', dir='down', arrow=True), '1/1', '고성능 메모리 새 가격이 크게 오르는지',),
]


def mini(c):
    """달라진 회사가 없는 날에 놓는 작은 그림: 지금까지의 값과 마지막 값"""
    if c['kind'] == 'peers':
        v, at = [x['v'] for x in c['rows']], 0
        cap = f"{c['caption']}. 맨 왼쪽이 {c['rows'][0]['n']}"
    else:
        v = c['down'] if c['kind'] == 'updown' else c['values']
        at, cap = len(v) - 1, f"{' '.join(c['downName'])}, {c['caption']}" if c['kind'] == 'updown' else c['caption']
    return dict(caption=cap, values=v, at=at, label=num(v[at], c.get('unit', '%')), names=c.get('names'))


upcoming = [dict(t=x['t'], name=x['name'], when=x['next']['when'], what=x['next']['what'], now=x['now']['text'], mini=mini(x['chart']))
            for x in (items[4], items[3], items[2], items[1], items[0])]


def write(name, rows, soon=upcoming, original=None):
    for x in rows:                                                       # 출처 창의 줄은 카드에 보이는 숫자에서 뽑는다
        x['numbers'] = [dict(value=v, what=w, original=original if x['t'] == 'EX8' else None) for v, w in shown(x)]
    (HERE / name).write_text(json.dumps(dict(since='2026-12-01', items=rows, upcoming=soon), ensure_ascii=False, indent=1) + '\n')


def fake(x, i, **k):
    y = deepcopy(x)
    y.update(t=f'EX{i}', name=f'예시 회사 {i}', **k)
    if y['chart']['kind'] == 'peers':
        y['chart']['rows'][0]['n'] = y['name']
    return y


# 아래는 모양을 보려고 지어낸 회사다. 실제 회사의 임상이나 허가가 아니다
drug = item('EX8', '예시 제약', '2026-11-24', '약은 하나, 답은 3상에 있다', '2026-12-15', '3상을 넘었고, 현금은 줄었다',
            dict(kind='stages', proves=['3상을 넘었고'], says=['up'], caption='가장 앞선 약이 어디까지 왔나', steps=['1상', '2상', '3상', '허가 신청', '허가'], **{'from': 1}, to=2,
                 nowName='3상 통과', nextWhen='27년 상반기', alt='가장 앞선 약이 2상에서 3상 통과로 올라갔다'),
            dict(proves='현금은 줄었다', value='−2억', unit='달러', words='석 달 새 달라진 현금', dir='down'), '3월', '허가 신청을 예정대로 내는지')
paper = dict(doc='수시 공시(8-K) 예시', id='접수번호 0000000000-26-000000', date='2026-12-15', url='https://www.sec.gov/')
device = item('EX9', '예시 의료기기', '2026-11-26', '기계는 깔렸고, 쓰임이 시험대다', '2026-12-16', '시술은 늘었지만, 가격은 내렸다',
              dict(kind='columns', proves=['시술은 늘었지만'], says=['up'], caption='시술 건수, 석 달 합계', unit='만', yearAgo=True, values=[21, 24, 26, 31, 38, 47],
                   months=['2025-06', '2025-09', '2025-12', '2026-03', '2026-06', '2026-09'], alt='시술 건수가 47만 건으로 늘었다'),
              dict(proves='가격은 내렸다', value='−3%', words='시술 한 건의 가격, 1년 전보다', dir='down'), '2월 말', '보험 적용이 넓어지는지')

write('data.json', items)
write('예시-0곳.json', [])
write('예시-2곳.json', items[:2], upcoming[:3])
write('예시-3곳-임상.json', [drug, device, items[2]], upcoming[:2], paper)
first = [fake(items[i % 5], i + 1, before=None) for i in range(10)]
first[1]['chart'].update(values=[1190, 1287, 1353, 1502, 1633, 1763, 1967])                        # 지어낸 값. 네 자리 숫자와 붙은 숫자가 겹치지 않는지 본다
first[4]['chart'].update(values=[143, 166, 176, 191, 174, 205, 207])
first[5]['chart'].update(up=[15, 15, 16, 17, 18, 21, 24], down=[-0.2, -0.4, -0.6, -1.1, -3.8, -4.9, -8.7])
first[0]['chart'], first[5]['chart'] = first[5]['chart'], first[0]['chart']
first[6] = fake(drug, 7, before=None)
write('예시-처음10곳.json', first)
write('예시-8곳.json', items + [fake(items[2 + i], i + 1) for i in range(3)])
