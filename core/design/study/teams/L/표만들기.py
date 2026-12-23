#!/usr/bin/env python3
"""세기 결과(tells-raw.json)에 써도 되는 때와 견본을 붙여 ai-tells/tells.json을 쓴다. 표만들기.py <자료 폴더>"""
import json, os, sys
H = os.path.dirname(os.path.abspath(__file__)); O = H + '/../../ai-tells/'
T = json.load(open(sys.argv[1] + '/tells-raw.json')); E = json.load(open(H + '/덧붙인자.json'))
OK = {'cover-color': '회사 색이 정해져 있고 본문에도 그 색이 이어질 때', 'head-repeat': '여러 사람이 나눠 만드는 보고서, 찾아보는 자료처럼 자리가 같아야 빨리 찾는 때',
      'title-claim': '말하는 사람 없이 혼자 읽는 자료. 이때도 셋 가운데 하나는 짧은 이름으로 둔다', 'no-photo': '숫자만 다루는 짧은 보고. 물건, 장소, 사람을 말하는 자료라면 사진이 있어야 한다',
      'no-bullets': '항목마다 값이나 그림이 있어 표나 차트가 되는 때', 'font-one': '글이 적고 차트가 주인공인 자료. 잘 만든 사람 자료도 셋 가운데 하나는 글꼴이 하나다'}
for t in T:
    t['써도되는때'] = OK.get(t['id'], ''); d = f"demo/{t['id']}-a.pptx"; t['견본'] = d if os.path.exists(O + d) else ''; t['잰때'] = '세기 전에 정한 자'
json.dump(T, open(O + 'tells.json', 'w'), ensure_ascii=False, indent=1)
json.dump(E, open(O + 'after.json', 'w'), ensure_ascii=False, indent=1)
