#!/usr/bin/env python3
"""견주기에서 쓸 만했던 벌을 색 카드로 옮긴다. 넓이는 찍은 그림(s*.jpg)의 화소를 가장 가까운 역할 색에 나눠 센 값.
   build.py --shoot 다음에 돌린다."""
import json, os, sys
import numpy as np
from PIL import Image
V = os.path.dirname(os.path.abspath(__file__)); ST = os.path.dirname(os.path.dirname(V))
sys.path.insert(0, ST + '/tools')
import color as C
P = {s['id']: s for s in json.load(open(V + '/palettes.json', encoding='utf-8'))['sets']}
XY = {1: (18, 124), 2: (692, 124), 3: (18, 592), 4: (692, 592)}
# id: 세트, 벌, 갈래, 상황, 내용, 섞는 법, 어두운 화면, 부딪힘
PICK = {
 'k-v-stage-white-bar': ('s1', 2, 'ppt', ['stage', 'report'], ['trend', 'one'], '섞지 않는다. 지난 막대는 바탕과 같은 색상에서 밝기만 올린 회청색', '이 벌이 이미 어두운 화면이다. 밝은 방으로 옮길 때는 견주기 s1의 1번 값을 쓴다', '증가 빨강과 감소 파랑의 색상은 지키고 밝기만 올렸다. 강조 막대는 흰색이라 뜻과 겹치지 않는다'),
 'k-v-overlap-orange': ('s2', 3, 'ppt', ['teach', 'persuade'], ['relation', 'process'], '주황 띠는 투명도 없이 칠한 옅은 살구색이다. 세 선은 회색의 밝기로만 나눈다', '바탕을 #0b1026 쪽으로 내리면 옅은 띠가 가장 밝은 면이 되니 띠를 어둡게 내린다(값은 재지 않은 제안)', '주황은 빨강과 가까워 오름과 내림이 나오는 차트에는 쓰지 않는다'),
 'k-v-blue-cover': ('s3', 2, 'ppt', ['stage', 'persuade'], ['text', 'place'], '섞지 않는다. 오른쪽 면은 같은 파랑에서 밝기만 낮춘 색', '바탕의 밝기를 더 낮추고 글자는 그대로 둔다(재지 않은 제안)', '내림을 파랑으로 적는 주가 화면과 투자 발표의 바탕으로 쓰지 않는다'),
 'k-v-night-stop': ('s3', 3, 'ppt', ['stage', 'persuade'], ['place', 'text'], '섞지 않는다. 주황 하나만 채도가 있다', '이 벌이 이미 어두운 화면이다', '주황빛 노랑이라 「기다리세요」의 노랑과 겹친다. 답이 나오는 화면에는 쓰지 않는다'),
 'k-v-ink-answer': ('s4', 1, 'app', ['glance', 'decide'], ['trend', 'range'], '섞지 않는다. 꾸밈은 모두 무채색', '견주기 s4의 2번 값. 노랑은 그대로 두고 오름과 내림의 밝기만 올린다', '정해진 뜻만 색으로 남긴 벌이라 부딪히지 않는다. 다른 꾸밈 색을 하나라도 더하면 답의 노랑이 혼자가 아니게 된다'),
 'k-v-noon-candy': ('s5', 1, 'game', ['play', 'glance'], ['image'], '하늘은 진한 파랑에서 밝은 하늘색으로 내려간다. 단추 아래쪽은 같은 노랑의 어두운 단계', '견주기 s5의 2번처럼 하늘을 남색으로 내리고 밝은 것을 이름과 단추 몇 곳에만 남긴다', '빨강, 노랑, 초록이 꾸밈으로 함께 나온다. 맞음과 틀림을 색으로 알려 주는 판에서는 배경의 초록과 빨강을 뺀다'),
 'k-v-two-inks': ('s6', 2, 'mag', ['stage', 'explore'], ['image', 'text'], '화면에서는 겹친 곳을 칠하지 않았다. 인쇄처럼 겹치려면 k-ink-overprint의 섞는 법을 쓴다', '종이용이라 어두운 화면으로 옮기지 않는다', '분홍빛 빨강과 파랑이 나란하다. 시세나 선거 이야기에는 쓰지 않는다'),
 'k-v-winter-path': ('s6', 4, 'mag', ['read', 'explore'], ['image', 'text'], '섞지 않는다. 건물은 같은 회청색의 밝기 단계', '뒤표지의 남색을 바탕으로 쓰고 주황 길은 그대로 둔다(재지 않은 제안)', '푸른 회색이 넓어 내림의 파랑으로 읽힐 수 있다. 금융 지면에는 쓰지 않는다'),
}
def areas(sid, no, roles):
    im = np.asarray(Image.open(f'{V}/{sid}.jpg').convert('RGB')).astype(int)
    x, y = XY[no]; px = im[y+2:y+408, x+2:x+654].reshape(-1, 3)
    R = np.array([[int(r['hex'][i:i+2], 16) for i in (1, 3, 5)] for r in roles])
    k = np.concatenate([((c[:, None] - R[None]) ** 2).sum(2).argmin(1) for c in np.array_split(px, 20)])
    return np.bincount(k, minlength=len(R)) * 100 / len(k)
for cid, (sid, no, field, sit, con, mix, dark, clash) in PICK.items():
    v = P[sid]['variants'][no - 1]; assert not v['fail']
    uniq = {}
    for r in v['roles']:
        h = r['hex'].lower(); uniq.setdefault(h, []).append(r['role'])
    roles = [{'hex': h, 'role': ', '.join(n)} for h, n in uniq.items()]
    a = [round(float(x), 1) for x in areas(sid, no, roles)]
    a[int(np.argmax(a))] += round(100 - sum(a), 1)
    for r, x in zip(roles, a): r['area'] = round(x, 1)
    var = {r['var']: r['hex'] for r in v['roles']}; bg = roles[int(np.argmax(a))]['hex']
    # 배경과 재서 읽히는 색만 글자 짝으로. 글자 대비 전체는 check.py가 화면에서 잰다
    pairs = [{'a': bg, 'b': r['hex'], 'for': '본문과 제목', 'contrast': round(C.contrast(bg, r['hex']), 2)}
             for r in roles if r['hex'] != bg and C.contrast(bg, r['hex']) >= 4.5][:4]
    json.dump({'id': cid, 'name': v['name'], 'date': '2026-12-23', 'made': {'at': None, 'how': '우리가 만든 것(색만 바꾼 견주기)'},
      'field': field, 'env': v['env'], 'image': v['image'], 'context': v['context'], 'sit': sit, 'con': con,
      'says': v['says'] + ' (우리 의견)', 'why': v['why'], 'roles': sorted(roles, key=lambda r: -r['area']), 'pairs': pairs,
      'mix': mix, 'dark': dark, 'clash': clash, 'avoid': v['avoid'], 'from': [f'견주기 {sid}-{no}'], 'seen': True,
      'measured': '넓이는 찍은 그림의 화소를 가장 가까운 역할 색에 나눠 센 값. 이어지는 색은 양 끝 가운데 가까운 쪽에 들어간다',
      'sample': f'colors/versus/{sid}.html', 'by': 'K팀 페이블2의 견주기를 팀장이 옮김'},
      open(f'{ST}/colors/{cid}.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(cid, [(r['role'][:8], r['area']) for r in roles][:7], [(p['b'], p['contrast']) for p in pairs])
