#!/usr/bin/env python3
"""규칙.md의 기계 티 셋을 잰다: 재기.py <화면 폴더> <목록.json> <결과.json>
목록은 [{"id","그림":[두 장]}]. 두 장을 폭 390으로 줄여 재고 하나라도 걸리면 걸린 것이다."""
import json, os, sys
import numpy as np
from PIL import Image

def one(p):
    im = Image.open(p).convert('RGB'); im = im.resize((390, max(1, round(im.height * 390 / im.width))), Image.BOX)
    a = np.asarray(im, dtype=np.float32) / 255
    mx, mn = a.max(2), a.min(2); d = mx - mn; L = (mx + mn) / 2
    S = np.where(d > 0, d / np.maximum(1 - np.abs(2 * L - 1), 1e-6), 0)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]; dd = np.maximum(d, 1e-6)
    H = np.where(mx == r, ((g - b) / dd) % 6, np.where(mx == g, (b - r) / dd + 2, (r - g) / dd + 4)) * 60
    purple = float(((H >= 245) & (H <= 310) & (S >= .2)).mean())
    v = (S >= .5) & (L >= .25) & (L <= .85)
    bins = [float((v & (H >= k * 30) & (H < k * 30 + 30)).mean()) for k in range(12)]
    dark = float((L < .2).mean()); neon = float(((S >= .8) & (L >= .45) & (L <= .75)).mean())
    return {'purple': purple >= .25, 'many-hues': sum(x > .015 for x in bins) >= 5, 'dark-neon': dark > .5 and neon >= .01,
            '값': [round(purple, 3), sum(x > .015 for x in bins), round(dark, 3), round(neon, 3)]}

if __name__ == '__main__':
    D, L, O = sys.argv[1:]; out = {}
    for x in json.load(open(L)):
        r = [one(os.path.join(D, f)) for f in x['그림']]
        out[x['id']] = {k: any(q[k] for q in r) for k in ('purple', 'many-hues', 'dark-neon')} | {'값': [q['값'] for q in r]}
    json.dump(out, open(O, 'w'), ensure_ascii=False, indent=0)
