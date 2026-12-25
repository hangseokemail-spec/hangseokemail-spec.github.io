#!/usr/bin/env python3
"""추천 포트 매일 아침 다시 보기 시험 — 가짜 장부로 거래일·검사·공개·회의 넘김을 본다. python3 core/wealth/test_ports_daily.py"""
import copy
import datetime as dt
import glob
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ports_daily as D  # noqa: E402

FAIL = []


def ok(c, what):
    if not c:
        FAIL.append(what)
        print('실패:', what)


def at(s):
    return dt.datetime.fromisoformat(s + '+09:00')


def verdict(sess, **st):
    return {'sess': sess, 'by': 'fable', 'at': sess, 'seats': {'gpt': '참석'}, 'first': dict.fromkeys(('공격', '방어', '노후', '올라운드'), '유지'), 'stance_used': '대세 협의체의 답은 중립이고 구성을 지키는 판단과 맞는다.', 'ports': [
        {'port': k, 'stance': st.get(k, '유지'), 'new': '새로 나온 것이 없다.', 'why': '이익 전망이 그대로이고 넣은 이유를 깨는 소식이 나오지 않았다. 지금 구성을 지킨다.',
         'watch': '이익 전망이 내려가면 다시 본다.', 'src': ['시험 자료 12/24'], 'split': []} for k in ('공격', '방어', '노후', '올라운드')]}


# 거래일 — 마감 뒤·주말·휴장·반일장
ok(D.last_session(at('2026-12-24T07:10')) == '2026-12-23', '화~금 아침은 앞날 미국 종가')
ok(D.last_session(at('2026-12-25T07:10')) == '2026-12-24', '반일장(12/24)도 거래일')
ok(D.last_session(at('2026-12-26T07:10')) == '2026-12-24', '성탄절 휴장 다음 날은 12/24 종가 그대로')
ok(D.last_session(at('2026-12-28T12:00')) == '2026-12-24', '월요일 낮까지도 12/24')
ok(D.last_session(at('2026-12-29T07:10')) == '2026-12-28', '화요일 아침은 월요일 종가')
nxt, closed = D.ahead('2026-12-24')
ok(nxt[0] == {'sess': '2026-12-28', 'due': '2026-12-29T08:30+09:00'}, '다음 볼 날과 마감')
ok(closed[:2] == ['2026-12-25', '2027-01-01'], '휴장일')

# 검사
ok(D.verdict_errors(verdict('2026-12-24'), '2026-12-24') == [], '멀쩡한 판단')
ok(D.verdict_errors(verdict('2026-12-23'), '2026-12-24'), '앞날 종가로 쓴 판단은 막음')
for what, edit in (('빠진 포트', lambda v: v['ports'].pop()), ('없는 결정', lambda v: v['ports'][0].update(stance='교체')), ('근거 자료 없음', lambda v: v['ports'][0].update(src=[])),
                   ('계좌 이야기', lambda v: v['ports'][0].update(new='내 포트에서는 이미 줄였다.')), ('빈 이유', lambda v: v['ports'][0].update(why='')),
                   ('대세 반영 여부 없음', lambda v: v.pop('stance_used')),
                   ('덜 채운 반대 의견', lambda v: v['ports'][0].update(split=[{'who': '아스트라'}]))):
    v = verdict('2026-12-24')
    edit(v)
    ok(D.verdict_errors(v, '2026-12-24'), what + '은 막아야 함')
v = verdict('2026-12-28')
ok(D.verdict_errors(v, '2026-12-28') == [], '처음 의견을 적은 판단')
v.pop('first')
ok(D.verdict_errors(v, '2026-12-28'), '다른 의견을 보기 전의 답이 없으면 막음')
ok(D.verdict_errors(None, '2026-12-24') and D.verdict_errors({'ports': 'x'}, '2026-12-24'), '깨진 파일')

# 달라진 칸
ok([f['cell'] for f in D.flips({'trend': {'level': 'y'}, 'est': {'level': 'g'}}, {'trend': {'level': 'r', 'text': 'x'}, 'est': {'level': 'g', 'text': 'y'}})] == ['추세'], '달라진 칸만')

# Stock 종가 파일이 늦은 날은 공동 풀 종가로 잇는다(그 실행 동안만)
_t = tempfile.mkdtemp()
os.makedirs(os.path.join(_t, 'stock', 'data', 'px')), os.makedirs(os.path.join(_t, 'pool', 'bars'))
json.dump({'d0': 20261222, 'dd': [1], 'c': [90, 100]}, open(os.path.join(_t, 'stock', 'data', 'px', 'AAA.json'), 'w'))
os.makedirs(os.path.join(_t, 'core')), os.symlink(os.path.join(D.B.HUB, 'core', 'data'), os.path.join(_t, 'core', 'data'))
os.environ['PRICE_POOL_DIR'] = os.path.join(_t, 'pool')
sys.path.insert(0, os.path.join(D.B.HUB, 'core', 'data'))
import prices as PR  # noqa: E402
PR.write_bars(os.path.join(_t, 'pool', 'bars', PR.fname('AAA') + '.csv'), [dict(date=d, open=c, high=c, low=c, close=c, adjclose=c, volume=1) for d, c in (('2026-12-14', 40), ('2026-12-23', 50), ('2026-12-24', 55))])
ok(D.missing_px(_t, ['AAA'], '2026-12-24') == ['AAA'], '종가 파일이 늦음을 앎')
ok(D.tail_px(_t, ['AAA'], '2026-12-24') == 1 and D.missing_px(_t, ['AAA'], '2026-12-24') == [], '풀 종가로 이음')
import port_evidence as PE  # noqa: E402
_h, PE.HUB = PE.HUB, _t
ok(abs(PE.px('AAA')[-1][1] - 110) < 1e-9, '이은 값은 오른 비율만 옮김')
ok(D.tail_px(_t, ['AAA'], '2026-12-28') == 0, '풀에도 없으면 기다림')
PE.HUB = _h
os.environ.pop('PX_TAIL', None), os.environ.pop('PRICE_POOL_DIR', None)
shutil.rmtree(_t)

# 공개·안건·회의 — 한 번만
asked = []
D.PC.ask = lambda L, hub, t=None, adhoc=None, **k: asked.append(adhoc)
L, hub = tempfile.mkdtemp(), tempfile.mkdtemp()
S, t = '2026-12-24', at('2026-12-25T07:40')
D.B.write(os.path.join(D.ddir(L, S), 'pack.json'), {'made': '2026-12-25T07:10+09:00', 'spy': 0.7, 'ports': []})
D.B.write(os.path.join(D.ddir(L, S), 'ask.json'), {'sess': S, 'at': '2026-12-25T07:10+09:00'})
ok(D.tick(L, hub, at('2026-12-25T07:20')) == 'waiting', '판단을 기다림')
ok(D.tick(L, hub, at('2026-12-25T07:56')) == 'again' and D.tick(L, hub, at('2026-12-25T08:01')) == 'waiting', '45분 뒤 한 번만 다시 맡김')
ok('- 실행: API' in open(glob.glob(os.path.join(hub, 'core/b/inbox/*다시*'))[0]).read(), '다시 맡길 때는 API 실행기')
ok(D.tick(L, hub, at('2026-12-25T09:15')) == 'alarm' and D.tick(L, hub, at('2026-12-25T09:25')) == 'waiting', '2시간이면 경보 한 번')
bad = verdict(S)
bad['ports'].pop()
D.B.write(os.path.join(D.ddir(L, S), 'verdict.json'), bad)
ok(D.tick(L, hub, t) == 'bad' and not os.path.exists(D.pub_path(hub)), '어긋난 판단은 화면에 안 실음')
v = verdict(S, 공격='급한 회의', 방어='토요 안건')
v['at'] = '2026-12-25T07:35+09:00'
D.B.write(os.path.join(D.ddir(L, S), 'verdict.json'), v)
ok(D.tick(L, hub, t) == 'publish', '실음')
p = json.load(open(D.pub_path(hub)))
ok(p['sess'] == S and p['at'] == v['at'] and [x['port'] for x in p['ports']] == ['공격', '방어', '노후', '올라운드'], '공개 파일')
ok(len(asked) == 1 and '공격' in asked[0] and '방어' not in asked[0], '급한 회의만 협의체를 엶')
q = D.B.read_jsonl(os.path.join(L, 'wealth/ports/council/2026-W52/queue.jsonl'))
ok([x['port'] for x in q] == ['공격', '방어'], '토요 안건에 쌓임')
ok(D.tick(L, hub, t) == 'done', '같은 종가는 한 번만')
os.remove(D.pub_path(hub))
D.tick(L, hub, t)
ok(len(asked) == 1 and len(D.B.read_jsonl(os.path.join(L, 'wealth/ports/council/2026-W52/queue.jsonl'))) == 2, '다시 실어도 회의·안건은 그대로')
D.B.write(os.path.join(L, 'wealth/ports/council/2026-W52-adhoc-12250740/ask.json'), {'at': '2026-12-25T07:40+09:00', 'adhoc': '공격 아침 판단'})
ok(D.adhoc_open(L, '공격', at('2026-12-27T07:00')) and not D.adhoc_open(L, '공격', at('2026-12-29T07:00')) and not D.adhoc_open(L, '노후', t), '사흘 안에는 같은 포트 회의를 다시 열지 않음')
os.remove(os.path.join(L, 'wealth/ports/daily', S, 'done.json')), os.remove(os.path.join(L, 'wealth/ports/council/2026-W52/queue.jsonl'))
ok(D.tick(L, hub, t) == 'done' and len(D.B.read_jsonl(os.path.join(L, 'wealth/ports/council/2026-W52/queue.jsonl'))) == 2, '화면에만 오른 날은 다음 회차가 안건을 메움')
v2 = copy.deepcopy(v)
v2['at'] = '2026-12-30T00:00+09:00'
D.publish(L, hub, S, v2, t)
ok(json.load(open(D.pub_path(hub)))['at'] == D.B.stamp(t), '앞날 시각은 믿지 않음')

# 새 추정 겹쳐 읽기
import break_rules as BR  # noqa: E402
D.B.write(os.path.join(hub, 'core/wealth/ports/est_now.json'), {'at': '2026-12-25', 'fail': [], 'data': {'A': 2}})
ok(BR.over_now(hub, {'A': 1, 'B': 1}, '2026-12-24') == ({'A': 2, 'B': 1}, '2026-12-25') and BR.over_now(hub, {'A': 1}, '2026-12-25') == ({'A': 1}, '2026-12-25'), '더 새것일 때만 겹침')
for d in (L, hub):
    shutil.rmtree(d)
print('실패', len(FAIL))
sys.exit(1 if FAIL else 0)
