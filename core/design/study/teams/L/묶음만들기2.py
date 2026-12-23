#!/usr/bin/env python3
"""고르기 2묶음부터. 묶음만들기2.py <묶음 번호> <정답표 자리(공개 저장소 밖)> <짝 목록.json>
짝 목록: [{"주제","버틴장":"그림 경로","다른장":"그림 경로","다른쪽":"무엇인가"}] 다섯. 여섯째는 앞의 한 짝을 위아래만 바꾼 것.
물음은 "어느 쪽이 더 훌륭한가", 답은 1, 2, 둘 다 별로."""
import json, os, random, sys
from PIL import Image, ImageDraw, ImageFont
no, keyf, lst = sys.argv[1:]; O = os.path.dirname(os.path.abspath(__file__)) + f'/../../ai-tells/quiz/{no}/'; os.makedirs(O, exist_ok=True)
R = random.SystemRandom(); P = json.load(open(lst)); R.shuffle(P); F = ImageFont.truetype(os.path.expanduser('~/.fonts/Pretendard-Bold.otf'), 44)
def put(n, p, up):
    a = [p['버틴장'], p['다른장']]; a = a if up else a[::-1]; im = Image.new('RGB', (1080, 1380), 'white'); d = ImageDraw.Draw(im)
    for i, f in enumerate(a):
        y = i * 696; d.text((16, y + 10), str(i + 1), font=F, fill='#111'); im.paste(Image.open(f).convert('RGB').resize((1080, 608), Image.LANCZOS), (0, y + 72)); d.rectangle((0, y + 72, 1079, y + 679), outline='#bbb')
    im.save(f'{O}{n}.jpg', quality=88); return {'번호': n, '물음': '어느 쪽이 더 훌륭한가', '주제': p['주제'], '다른쪽': p['다른쪽'], '버틴 쪽': 1 if up else 2}
ups = [R.random() < .5 for _ in P]; K = [put(n, p, u) for n, (p, u) in enumerate(zip(P, ups), 1)]
i = R.randrange(3); e = put(6, P[i], not ups[i]); e['되풀이'] = i + 1; K.append(e)
J = json.load(open(keyf)) if os.path.exists(keyf) else []; J = J if isinstance(J, list) else [J]
json.dump([x for x in J if str(x['묶음']) != no] + [{'묶음': no, '짝': K}], open(keyf, 'w'), ensure_ascii=False, indent=1)
