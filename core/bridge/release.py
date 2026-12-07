#!/usr/bin/env python3
"""Bridge 대기판 정시 공개 (2026-12-02 선생님 "미리 준비했다가 시간 되면 내보내는 형식").

아침 예약이 `publish.py <판> --hold`로 검사를 통과한 완성본을 core/bridge/hold/<판>.json에 두면,
서버 작업 bridge-release(화~토 08:27 KST)가 이 파일로 공개 칸을 쓴다 — publish.py --write의 쓰기와 같다.
  editions/<판>.json · editions/index.json · hub.json(가판대 카드) · summaries.json(bridge 한 줄) · desk/data/port_table.json
대기판이 없거나 이미 공개됐으면 아무것도 하지 않는다(늦은 판은 예약이 --write로 직접 낸다).
코드 자동판은 만들지 않는다.

    python3 core/bridge/release.py            # 오늘(KST) 판
    python3 core/bridge/release.py 2026-12-03 # 날짜 지정
"""
import datetime as dt
import json
import os
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
KST = dt.timezone(dt.timedelta(hours=9))
ED = sys.argv[1] if len(sys.argv) > 1 else dt.datetime.now(KST).date().isoformat()

# 2026-12-07 21:04 석스님 "예전 판 발행은 다 꺼" — 옛 Bridge 공개 폐지. 새 판(석스 브리프)이 깨져도 옛 판으로 돌아가지 않는다.
if os.environ.get('BRIDGE_OLD_OK') != '1':
    print('옛 Bridge 공개는 폐지됨(석스님 12/7 21:04) — 아무것도 안 함. 새 판은 core/brief/tools/release.py')
    sys.exit(0)


def P(*a):
    return os.path.join(ROOT, *a)


def J(p, d=None):
    try:
        return json.load(open(P(p), encoding='utf-8'))
    except Exception:  # noqa
        return d


hold = J(f'core/bridge/hold/{ED}.json')
if not hold:
    print(f'대기판 없음({ED}) — 할 일 없음')
    sys.exit(0)
if os.path.exists(P(f'core/bridge/editions/{ED}.json')):
    print(f'이미 공개됨({ED}) — 할 일 없음')
    sys.exit(0)
for k in ('headline', 'review', 'card_summary', 'needles'):
    if not hold.get(k):
        print(f'대기판에 {k}가 없음 — 공개하지 않음(예약이 --write로 다시 낼 것)')
        sys.exit(1)

now = dt.datetime.now(KST)
hold['published'] = now.isoformat(timespec='minutes')
os.makedirs(P('core/bridge/editions'), exist_ok=True)
json.dump(hold, open(P(f'core/bridge/editions/{ED}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
idx = J('core/bridge/editions/index.json', {'list': []})
idx['list'] = sorted(set(idx.get('list', [])) | {ED})
idx['latest'] = idx['list'][-1]
json.dump(idx, open(P('core/bridge/editions/index.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
hub = {'key': ED, 'date': ED, 'label': f"{int(ED[5:7])}/{int(ED[8:10])} 총평", 'title': hold['headline'],
       'summary': hold['card_summary'], 'link': '/desk/',
       'publishedAt': now.astimezone(dt.timezone.utc).isoformat(timespec='seconds')}
json.dump(hub, open(P('core/bridge/hub.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
sp = P('summaries.json')
sm = json.load(open(sp, encoding='utf-8'))
sm.setdefault('bridge', {})[ED] = hold['card_summary']
open(sp, 'w', encoding='utf-8').write(json.dumps(sm, ensure_ascii=False, indent=2) + '\n')
pt = subprocess.run([sys.executable, P('core/bridge/port_table.py')], capture_output=True, text=True, cwd=ROOT)
print('포트 변화 표 ·', 'ok' if pt.returncode == 0 else '못 만듦(판은 냄): ' + (pt.stderr or pt.stdout).strip()[-200:])
print(f'공개 · {ED} 판을 공개 칸으로 옮김 {now:%H:%M}')
