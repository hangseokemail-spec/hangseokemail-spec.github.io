#!/usr/bin/env python3
"""주목 숫자(watch_numbers.py) 자체 시험 — 키·SEC 없이 가짜 원문·가짜 API 답으로 코드 길을 본다.

  python3 core/radar/watch_numbers_test.py        # 통과하면 '통과 N/N'과 0으로 끝남

본다: 가이던스 정규식(±%·±$·범위 표·총이익률) · KPI 정규식(ARR·순증 ARR) · API 문장 고르기 → 원문 대조(통과분만) → 숫자는 코드가 읽음
      · 위험 요인 새 문단 찾기 · 문턱 6가지 · 보유·관심 판별(목록을 쓰지 않음) · 비공개 메모·Front 재료 · 보도자료 표 숫자·단위.
픽스처의 회사·문장·숫자는 모두 지어낸 것이다.
"""
import json, os, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import watch_numbers as W
import sec_ixbrl as SX

OK, ALL = [0], [0]


def t(name, cond, info=''):
    ALL[0] += 1
    if cond:
        OK[0] += 1
    print(('  통과 ' if cond else '  실패 ') + name + ('' if cond else f' — {info}'))


R = {'R1': 'Example Widgets reports record results.',
     'R2': 'Ending ARR reaches $2.50 billion, up 30% year-over-year.',
     'R3': 'Net new ARR of $210 million was a record.',
     'R4': 'Dollar-based net retention rate was 118% as of quarter end.',
     'R5': 'Revenue is expected to be $3.0 billion, plus or minus 2%.',
     'R6': 'Customers with ARR of $1 million or more grew to 512.'}
T = {'T1': 'Total revenue | $1,000.0 - $1,020.0 million | $4,000.0 - $4,020.0 million',
     'T2': 'Gross margin | 56.0% ± 1.0% | 57.0% ± 1.0%'}

print('가이던스·KPI(코드)')
g = W.guides_by_code({'R5': R['R5']}, {})
t('매출 ±% → 중간값 30억 달러', g and g[0]['mid'] == 3.0e9 and abs(g[0]['lo'] - 2.94e9) < 1, g)
g2 = W.guides_by_code({}, T)
t('표 범위 → 첫 칸(다음 분기) 중간값', any(x['metric'] == 'revenue' and x['mid'] == 1010.0e6 for x in g2), g2)
t('표 총이익률 ±', any(x['metric'] == 'gross_margin' and x['mid'] == 56.0 for x in g2), g2)
g3 = W.guides_by_code({'R1': 'GAAP and non-GAAP gross margins are expected to be 73.5% and 74.0%, respectively, plus or minus 50 basis points.'}, {})
t('총이익률 문장(GAAP 먼저)', g3 and g3[0]['mid'] == 73.5 and g3[0]['lo'] == 73.0, g3)
k = W.kpis_by_code(R)
t('ARR(순증 아님)', any(x['metric'] == 'arr' and x['value'] == 2.5e9 for x in k), k)
t('순증 ARR', any(x['metric'] == 'net_new_arr' and x['value'] == 210e6 for x in k), k)

print('API 문장 고르기 → 원문 대조 → 코드가 숫자')
FAKE = {'items': [
    {'metric': 'nrr', 'period': '', 'quote': 'Dollar-based net retention rate was 118%', 'loc': 'R4'},
    {'metric': 'large_customers', 'period': '', 'quote': 'Customers with ARR of $1 million or more grew to 512', 'loc': 'R1'},   # 자리 틀림 → 고침
    {'metric': 'guide_eps', 'period': 'Q4', 'quote': 'EPS is expected to be $0.99', 'loc': 'R5'},   # 원문에 없음 → 버림
    {'metric': 'arr', 'period': '', 'quote': 'Ending ARR reaches ... billion', 'loc': 'R2'},          # 줄임표 → 버림
]}
CALLS = []


def fake_call(meter, label, model, system, blocks, max_tokens=0, bucket=None, **kw):
    CALLS.append({'label': label, 'model': model, 'bucket': bucket})
    if '위험' in label:
        return json.dumps({'items': [{'i': 1, 'ko': '노조 결성으로 공장이 멈출 수 있다는 위험이 새로 생겼다.'}]}, ensure_ascii=False)
    return json.dumps(FAKE)


W.CALL = fake_call
picks, note = W.api_picks(R, T, None)
pm = {p['metric']: p for p in picks}
t('대조 통과 2개만 실음', note['passed'] == 2 and len(note['dropped']) == 2, note)
t('유지율 숫자는 구절에서 코드가 읽음(118%)', pm.get('nrr', {}).get('value') == 118.0, pm.get('nrr'))
t('큰 고객 수 512, 자리 R6으로 고침', pm.get('large_customers', {}).get('value') == 512 and pm['large_customers']['loc'] == 'R6', pm.get('large_customers'))
t('문장 고르기는 work 등급·report_card 칸', CALLS and CALLS[0]['model'] == 'work' and CALLS[0]['bucket'] == 'report_card', CALLS)
rp = W.read_pick({'metric': 'guide_revenue', 'quote': 'revenue in the range of $1.0 billion to $1.2 billion', 'loc': 'R9'})
t('범위 구절 → lo·hi·mid', rp and rp['lo'] == 1.0e9 and rp['hi'] == 1.2e9 and rp['mid'] == 1.1e9, rp)

print('위험 요인')
old = ['We depend on a small number of customers for a large share of revenue and the loss of any one could hurt results a great deal over time.',
       'Our manufacturing is concentrated in a few locations and any disruption at those sites could materially affect supply and our results.']
new = old[:1] + ['Certain of our employees have joined labor unions and a strike or work stoppage at our plants could interrupt production for weeks.',
                 'Our manufacturing is concentrated in a few locations and any disruption at those sites, including earthquakes, could materially affect supply.']
df = W.risk_diff(new, old)
t('같은 문단 same · 새 문단 new · 고친 문단 changed', [x['kind'] for x in df] == ['same', 'new', 'changed'], df)
sm = W.risk_summaries([new[1]], None)
t('새 문단 한 줄(가짜 API)', sm and sm[0]['ko'].startswith('노조'), sm)

print('문턱(코드)')
cur = {'revenue': 900e6, 'revenue_yoy_pct': 20.0, 'gross_margin_pct': 50.0, 'gross_margin_qoq_bp': -150, 'op_margin_pct': 10.0, 'op_margin_qoq_bp': -120,
       'dio': 130.0, 'dio_qoq_days': 12.0, 'rpo_gap_pp': -3.0, 'rpo_yoy_pct': 17.0}
prev = {'revenue_yoy_pct': 25.0, 'rpo_gap_pp': 4.0, 'gross_margin_pct': 51.5, 'op_margin_pct': 11.2}
prev2 = {'revenue_yoy_pct': 22.0}
hits = W.thresholds(cur, prev, prev2, [{'metric': 'revenue', 'mid': 850e6}], [{'metric': 'revenue', 'mid': 950e6}], {'new': 2, 'changed': 1}, 'EX')
codes = [h['code'] for h in hits]
t('문턱 6개 다 잡힘', set(codes) == {'growth_turn', 'margin_move', 'guide_lower', 'inventory_days', 'rpo_gap_flip', 'risk_new'}, codes)
t('순서: 가이던스 → 성장 → 마진', codes[:3] == ['guide_lower', 'growth_turn', 'margin_move'], codes)
mm = next(h for h in hits if h['code'] == 'margin_move')['ko']
t('마진 문장: 지난 분기→이번, 둘 다 내림', '51.5%에서 50.0%로' in mm and '영업이익률도' in mm and mm.endswith('내렸다.'), mm)
t('RPO는 처음 한 번 풀이', '(RPO)' in next(h for h in hits if h['code'] == 'rpo_gap_flip')['ko'])
t('재고일수 풀이', '재고일수' in next(h for h in hits if h['code'] == 'inventory_days')['ko'])
quiet = W.thresholds({'revenue_yoy_pct': 20.0, 'gross_margin_qoq_bp': 40, 'gross_margin_pct': 50.0, 'dio_qoq_days': 9.9}, {'revenue_yoy_pct': 18.0}, {'revenue_yoy_pct': 15.0}, [], [], None, 'EX')
t('문턱 안 넘으면 없음(9.9일·0.4%p·계속 가속)', quiet == [], quiet)
for h in hits:
    if any(w in h['ko'] for w in ('면 ', '선 장부', 'growth_turn', 'F-')):
        t('공개 문장에 설계 이름 없음', False, h['ko'])
        break
else:
    t('공개 문장에 설계 이름 없음', True)

print('보유·관심 · 메모(임시 장부)')
L = tempfile.mkdtemp()
try:
    os.makedirs(os.path.join(L, 'wealth', 'weights'))
    json.dump({'asof': '2026-12-07', 'us': {'EXA': 12.5, 'EXB': 3.0}, 'family': [{'ticker': 'EXC', 'w': 1}]}, open(os.path.join(L, 'wealth', 'weights', 'latest.json'), 'w'))
    h = W.held_tickers(L)
    t('보유 판별(딕셔너리 키·ticker 칸)', {'EXA', 'EXB', 'EXC'} <= h and 'US' not in h, h)
    rec = {'ticker': 'EXA', 'eightk': {'accn': '0001-26-1', 'filed': '2026-12-01'}, 'periodic': None, 'numbers': {'end': '2026-10-31'}, 'guide': [{'metric': 'revenue', 'mid': 1}],
           'picked': [{'code': 'margin_move', 'ko': '매출총이익률이 올랐다.'}], 'at': '2026-12-09T05:00:00+09:00', 'basis': 'press'}
    p = W.write_memo(L, rec, 'auto')
    W.write_memo(L, dict(rec, at='2026-12-09T06:00:00+09:00'), 'auto')
    lines = [json.loads(x) for x in open(p)]
    t('같은 접수번호는 한 줄로', len(lines) == 1 and lines[0]['at'].endswith('06:00:00+09:00'), lines)
    t('직전 메모는 40일 넘게 이른 것만', W.last_memo(L, 'EXA', '2026-12-05') is None and W.last_memo(L, 'EXA', '2027-03-01')['ticker'] == 'EXA')
    fp = W.write_front(L, rec, 'auto')
    fr = json.load(open(fp))
    t('Front 재료(비공개) 한 줄', fr['items'][0]['ticker'] == 'EXA' and fr['items'][0]['lines'], fr)
    t('일요일 모음 줄', len(os.listdir(os.path.join(L, 'radar', 'memo', '_week'))) == 1)
    pub = W.public_line(rec)
    t('공개 칸엔 보유 표시·인용 없음', 'held' not in pub and 'quote' not in json.dumps(pub), pub)
finally:
    shutil.rmtree(L)

print('보도자료 표(XBRL 없음)')
HTML = """<html><body><p>Example Widgets results</p><p>($ in billions, except per share)</p><table>
<tr><td>Revenue</td><td>$</td><td>5.2</td><td>$</td><td>4.1</td></tr></table>
<p>CONDENSED STATEMENTS (In millions, except per share data)</p><table>
<tr><td>Revenue</td><td>5,210</td><td>4,105</td></tr><tr><td>Gross margin</td><td>2,605</td><td>1,900</td></tr>
<tr><td>Operating income</td><td>(120)</td><td>80</td></tr><tr><td>Diluted</td><td>$</td><td>0.45</td></tr>
<tr><td>Gross margin</td><td>51.0% ± 1.0%</td></tr></table></body></html>"""
prn, where = SX.pr_numbers(HTML)
t('표마다 단위(10억 달러 표 먼저)', prn.get('revenue') == 5.2e9 and where['revenue']['scale'] == 1e9, (prn, where.get('revenue')))
t('금액이 있으면 총이익률은 계산(50.0%)·전망 줄(±)은 건너뜀', prn.get('gross_margin_pct') == 50.1 or prn.get('gross_margin_pct') == 50.0, prn)
t('괄호는 음수', prn.get('op_income') == -120e6, prn)
t('EPS 그대로', prn.get('eps_diluted') == 0.45, prn)

print(f'\n통과 {OK[0]}/{ALL[0]}')
sys.exit(0 if OK[0] == ALL[0] else 1)
