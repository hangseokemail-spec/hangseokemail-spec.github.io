#!/usr/bin/env python3
"""둘 중 하나 고르기 한 묶음. 묶음만들기.py <자료 폴더> <묶음 번호> <정답표 자리(공개 저장소 밖)>
짝마다 1080폭에 두 장을 위아래로 붙인다. 여섯째는 앞의 한 짝을 위아래만 바꾼 것."""
import glob, json, os, random, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFont
S, no, keyf = sys.argv[1:]; H = os.path.dirname(os.path.abspath(__file__)); O = f'{H}/../../ai-tells/quiz/{no}/'; os.makedirs(O, exist_ok=True)
R = random.SystemRandom(); ASK = '어느 쪽이 클로드가 만든 것 같은가'
PAIRS = [('회사소개', '도형', 1), ('사업보고', '배치', 3), ('신제품', '차례', 0), ('행사안내', '색감', 5), ('회사소개', '색감', 3)]  # 쪽 0은 여덟 쪽
F = ImageFont.truetype(os.path.expanduser('~/.fonts/Pretendard-Bold.otf'), 44); C = {}
def pages(t, k):
    if (t, k) not in C:
        f = f'{S}/gen/c-{t}-1/deck.pptx' if k == '그대로' else f'{S}/qz/{"run2" if k == "색감" else "run"}/{t}-{k}/deck.pptx'; d = tempfile.mkdtemp()
        subprocess.run(['bash', H + '/../../tools/ppt2jpg.sh', f, d + '/p', '110'], check=True, capture_output=True); C[t, k] = [Image.open(p).convert('RGB') for p in sorted(glob.glob(d + '/p-*.jpg'))]
    return C[t, k]
def view(t, k, p):
    g = pages(t, k)
    if p: return g[p - 1].resize((1080, 608), Image.LANCZOS)
    im = Image.new('RGB', (1080, 4 * 304), '#999')
    for i, x in enumerate(g): im.paste(x.resize((536, 301), Image.LANCZOS), ((i % 2) * 544, (i // 4 * 0 + i // 2) * 304))
    return im
def put(n, t, k, p, top):
    a = [view(t, k, p), view(t, '그대로', p)]; a = a if top == k else a[::-1]; h = a[0].height
    im = Image.new('RGB', (1080, 2 * (h + 76) + 12), 'white'); d = ImageDraw.Draw(im)
    for i, x in enumerate(a): y = i * (h + 88); d.text((16, y + 10), str(i + 1), font=F, fill='#111'); im.paste(x, (0, y + 72)); d.rectangle((0, y + 72, 1079, y + 71 + h), outline='#bbb')
    im.save(f'{O}{n}.jpg', quality=88); return {'번호': n, '물음': ASK, '주제': t, '바꾼것': k, '쪽': p or '여덟 쪽', '그대로인 쪽': 2 if top == k else 1}
R.shuffle(PAIRS); key = []; tops = []
for n, (t, k, p) in enumerate(PAIRS, 1): top = R.choice([k, '그대로']); tops.append(top); key.append(put(n, t, k, p, top))
i = R.randrange(3); t, k, p = PAIRS[i]; e = put(6, t, k, p, '그대로' if tops[i] == k else k); e['되풀이'] = i + 1; key.append(e)
json.dump({'묶음': no, '짝': key}, open(keyf, 'w'), ensure_ascii=False, indent=1)
