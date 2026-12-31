#!/usr/bin/env python3
"""판정을 보류한 회사의 설명(engine/held.py). 만들어 둔 화면 자료(fund/index.json, g0~g7.json)로 본다."""
import glob, json, os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R + '/engine')
import held
IX = json.load(open(R + '/index.json')); G = {}
for f in glob.glob(R + '/g[0-7].json'): G.update(json.load(open(f)))
n = 0
def ok(x, what):
    global n; n += 1
    if not x: raise SystemExit('실패: ' + what)
for r in IX['rows']:
    o = G.get(r['t']); h = o.get('hold') if o else r.get('h')
    if r.get('sb') is not None: ok(not h, r['t'] + ': 답이 있는 회사에 보류 설명이 붙음'); continue
    ok(h and h['head'] and h['need'] and h['when'], r['t'] + ': 보류한 까닭 없이 비어 있음')
    ok(h['head'] != '빠진 자료가 확인되면 답이 나옵니다', r['t'] + ': 새 보류 이유를 held.py에 적을 것 — ' + r['r'])
    if o: ok(all(c['st'] == 'na' and c['ok'] is None for c in o['checks'] if c['id'] in h['off']), r['t'] + ': 믿을 수 없는 숫자에 도장이 찍힘')
x = held.explain(dict(kind='hold', reason='새 기준으로 나온 분기가 최근 여덟 분기 가운데 6개뿐입니다'), '2027-02-10', True)
ok('2번' in x['head'] and '2027년 5월' in x['when'], '남은 분기와 날짜')
ok('1월' not in held.explain(dict(kind='loss', m=.01, mb=.05, end='2026-11-30'), '2026-12-28', True)['when'] and '3월' in held.explain(dict(kind='loss', m=.01, mb=.05, end='2026-11-30'), '2026-12-28', True)['when'], '방금 나온 실적을 다음 실적이라고 하지 않음')
print('보류 설명', n, '가지 확인')
