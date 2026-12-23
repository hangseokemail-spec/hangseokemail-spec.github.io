#!/usr/bin/env python3
"""고르기 3묶음부터: 버틴 장끼리도 붙인다. 묶음만들기3.py <묶음 번호> <정답표 자리(공개 저장소 밖)> <짝 목록.json>
짝 목록: [{"주제","가":"그림 경로","가이름","나":"그림 경로","나이름","종류":"버틴 장끼리|지침 없는 장"}] 다섯. 여섯째는 앞 셋 가운데 버틴 장끼리 붙은 한 짝을 위아래만 바꾼 것.
물음은 "어느 쪽이 더 훌륭한가", 답은 1, 2, 둘 다 별로. 무엇이 어느 쪽인지는 정답표에만 적는다."""
import json, os, random, sys
from PIL import Image, ImageDraw, ImageFont
no, keyf, lst = sys.argv[1:]; O = os.path.dirname(os.path.abspath(__file__)) + f'/../../ai-tells/quiz/{no}/'; os.makedirs(O, exist_ok=True)
R = random.SystemRandom(); P = json.load(open(lst)); assert len(P) == 5; R.shuffle(P); F = ImageFont.truetype(os.path.expanduser('~/.fonts/Pretendard-Bold.otf'), 44)
def put(n, p, up):
    a = [p['가'], p['나']] if up else [p['나'], p['가']]; im = Image.new('RGB', (1080, 1380), 'white'); d = ImageDraw.Draw(im)
    for i, f in enumerate(a):
        y = i * 696; d.text((16, y + 10), str(i + 1), font=F, fill='#111'); im.paste(Image.open(f).convert('RGB').resize((1080, 608), Image.LANCZOS), (0, y + 72)); d.rectangle((0, y + 72, 1079, y + 679), outline='#bbb')
    im.save(f'{O}{n}.jpg', quality=88); x, y = (p['가이름'], p['나이름']) if up else (p['나이름'], p['가이름'])
    return {'번호': n, '물음': '어느 쪽이 더 훌륭한가', '주제': p['주제'], '종류': p['종류'], '1': x, '2': y}
ups = [R.random() < .5 for _ in P]; K = [put(n, p, u) for n, (p, u) in enumerate(zip(P, ups), 1)]
i = R.choice([k for k in range(3) if P[k]['종류'] == '버틴 장끼리']); e = put(6, P[i], not ups[i]); e['되풀이'] = i + 1; K.append(e)
J = json.load(open(keyf)) if os.path.exists(keyf) else []
json.dump([x for x in J if str(x['묶음']) != no] + [{'묶음': no, '짝': K}], open(keyf, 'w'), ensure_ascii=False, indent=1)
print('만듦', O)
