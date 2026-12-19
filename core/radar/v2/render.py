#!/usr/bin/env python3
"""실적 레이더 v2 화면 만들기 — app.html에 radar.json·chains.json·chain.js를 넣어 한 장짜리 HTML로.
  python3 core/radar/v2/render.py --data radar.json [--chains chains.json] [--chainjs chain.js] --out index.html
결과에는 경영진 말 요지·짧은 인용이 들어가므로 공개 허브·seoks.app에 올리지 않는다(비공개 자리·석스님 확인용).
"""
import argparse, json, os
ap = argparse.ArgumentParser()
ap.add_argument('--data', required=True); ap.add_argument('--chains'); ap.add_argument('--chainjs'); ap.add_argument('--out', required=True)
ap.add_argument('--qa-api', default='', help='문답 풀이 API 주소(예: https://…). 비면 미리 만든 풀이만 보이고 누르기 풀이는 꺼짐')
a = ap.parse_args()
here = os.path.dirname(os.path.abspath(__file__))
tpl = open(os.path.join(here, 'app.html')).read()
js = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
data = json.load(open(a.data))
import sys; sys.path.insert(0, os.path.dirname(here))
# 0단계(12/15 개편 계획): 12/8에 뺀 판정 태그·해석 문구·늦은 컨센서스를 화면 직전에 지움.
# 12/20 P0 공개 판정 차단: 지우기가 실패하면 그리지 않고 멈춘다(전에는 실패해도 그려서 판정이 든 채 공개될 수 있었음 — 멈추면 지난 화면이 그대로 남는다).
import stage0
print('stage0', stage0.strip(data))
_left = stage0.leaks(data)
if _left:
    raise SystemExit('stage0 뒤에도 판정이 남음 — 공개 화면을 그리지 않음: ' + ', '.join(_left[:8]))
chains = json.load(open(a.chains)) if a.chains and os.path.exists(a.chains) else None
cjs = open(a.chainjs).read().replace('</script', '<\\/script') if a.chainjs and os.path.exists(a.chainjs) else ''
META = '<meta name="claude:search" content="회사를 검색하면 실에 남긴 것·숫자·달라진 말·체인 자리·얽힌 회사·다음 발표·질의응답이 한 화면에 나오는 실적 레이더">'
tpl = tpl.replace('<title>실적 레이더</title>', '<title>실적 레이더</title>\n' + META, 1)
out = tpl.replace('/*__DATA__*/{}', js(data)).replace('/*__CHAINS__*/null', js(chains)).replace('/*__CHAINJS__*/', cjs).replace("/*__QA_API__*/''", js(a.qa_api))
open(a.out, 'w').write(out)
print(a.out, os.path.getsize(a.out), 'bytes', '| chains' if chains else '| chains 없음(대체 그림)', '| chain.js' if cjs else '| chain.js 없음')
