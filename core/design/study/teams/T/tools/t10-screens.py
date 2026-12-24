"""화면 그림에서 값을 잰다. 쓰기: python t10-screens.py <자료 폴더 /tmp/t/t10> <낼 폴더> <프로세스 수> [web calista rico slides]
자료마다 같은 코드. 크기를 넓이 약 40만 점으로 맞춘 뒤 잰다. 결과 csv만 남기고 그림은 저장소에 넣지 않는다."""
import glob, importlib.util, io, json, os, sys
import numpy as np, pandas as pd
from multiprocessing import Pool
from PIL import Image
s = importlib.util.spec_from_file_location('c', os.path.join(os.path.dirname(os.path.abspath(__file__)), 't10-common.py'))
c = importlib.util.module_from_spec(s); s.loader.exec_module(c)


def measure(im):
    im = im.convert('RGBA'); bg = Image.new('RGBA', im.size, 'white'); bg.alpha_composite(im); im = bg.convert('RGB')
    k = (400000 / (im.width * im.height)) ** .5; im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    b = io.BytesIO(); im.save(b, 'JPEG', quality=85); a = np.asarray(im, float) / 255; lab = c.oklab(a); L, C, H = c.lch(lab); n = L.size
    gx, gy = np.abs(np.diff(L, axis=1)), np.abs(np.diff(L, axis=0)); ex, ey = gx > .06, gy > .06
    q = np.stack([np.floor(L * 9.999), np.round(lab[..., 1] / .05) + 10, np.round(lab[..., 2] / .05) + 10], -1).astype(int); q = np.bincount((q[..., 0] * 400 + q[..., 1] * 20 + q[..., 2]).ravel()) / n
    hb = np.bincount((H[C > .05] // 30).astype(int), minlength=12) / n
    h, w = L.shape; m = 16; T = L[:h // m * m, :w // m * m].reshape(h // m, m, w // m, m); flat = T.std((1, 3)) < .01
    # 세로선 맞춤: 세로 윤곽이 있는 기둥을 많은 순서로 놓고 위 5% 기둥이 차지하는 몫
    col = np.sort(ex.sum(0))[::-1]; row = np.sort(ey.sum(1))[::-1]
    f = L[:, ::-1]; big = np.sort(q)[::-1]
    return dict(edge=float((ex[:-1] | ey[:, :-1]).mean()), jpeg_kb=len(b.getvalue()) / 1024, colors_n=int((q > .01).sum()), hues_n=int((hb > .01).sum()), C_mean=float(C.mean()), vivid=float((C > .12).mean()),
                L_mean=float(L.mean()), L_sd=float(L.std()), main_color=float(big[0]), main3=float(big[:3].sum()), blank=float(flat.mean()), align_v=float(col[:max(1, len(col) // 20)].sum() / max(1, col.sum())),
                align_h=float(row[:max(1, len(row) // 20)].sum() / max(1, row.sum())), sym_lr=float(1 - np.abs(L - f).mean()), dark=float((L < .4).mean()), white=float(((L > .95) & (C < .02)).mean()),
                warm=float((C * ((H < 110) | (H > 330))).sum() / (C.sum() + 1e-9)))


def tree(p):
    """앱 화면의 뼈대: 보이는 끝 요소의 수, 왼쪽 선의 가짓수, 요소가 덮은 넓이."""
    d = json.load(open(p)); out = []; W, H = 1440, 2560
    def go(x):
        if not x or not x.get('visible-to-user', True): return
        ch = [y for y in x.get('children') or [] if y]; b = x.get('bounds')
        if not ch and b and b[2] > b[0] and b[3] > b[1] and b[3] - b[1] < H * .95: out.append(b)
        for y in ch: go(y)
    go(d['activity']['root'])
    if not out: return dict(el_n=0, lefts=np.nan, el_cover=0., gap_px=np.nan, margin=np.nan)
    b = np.clip(np.array(out), 0, [W, H, W, H]); g = np.zeros((160, 90), bool)
    for x0, y0, x1, y1 in b // 16: g[y0:y1 + 1, x0:x1 + 1] = 1
    l = b[b[:, 0] > 0][:, 0]
    return dict(el_n=len(b), lefts=len(np.unique(np.round(b[:, 0] / 16))) / len(b) ** .5, lefts_n=len(np.unique(np.round(b[:, 0] / 16))), el_cover=float(g.mean()), margin=float(l.min() / W) if len(l) else 0.)


def one(a):
    key, p, j = a
    try:
        d = dict(key=key, **measure(Image.open(p)))
        if j: d.update(tree(j))
        return d
    except Exception as e: return dict(key=key, err=repr(e)[:80])


if __name__ == '__main__':
    R, O, N = sys.argv[1], sys.argv[2], int(sys.argv[3]); G = R + '/gh/website-aesthetics-datasets/'; nm = lambda p: os.path.splitext(os.path.basename(p))[0]
    J = dict(web=[(k + '_' + nm(p), p, None) for k in ('english', 'foreign') for p in sorted(glob.glob(f'{G}rating-based-dataset/images/{k}/*.png'))],
             calista=[(nm(p), p, None) for p in sorted(glob.glob(G + 'comparison-based-dataset/images/*.png'))],
             rico=[(nm(p), p, p[:-3] + 'json' if os.path.exists(p[:-3] + 'json') else None) for p in sorted(glob.glob(R + '/rico/*.jpg'))],
             slides=[(nm(p), p, None) for p in sorted(glob.glob(R + '/slides/img/*.jpg'))])
    for s_ in sys.argv[4:] or J:
        with Pool(N) as P: d = pd.DataFrame(P.imap(one, J[s_], 8))
        d.to_csv(f'{O}/{s_}.csv', index=False); print(s_, len(d), d.err.notna().sum() if 'err' in d else 0, flush=True)
