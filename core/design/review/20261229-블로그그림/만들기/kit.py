"""블로그 그림 도구. 크기는 늘 1720×1290, 왼쪽 위가 (0, 0)이다. 쓰는 법은 README.md, 예는 본보기.py."""
import json, math, os, random, subprocess
from pathlib import Path
import cv2, numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
W, H = 1720, 1290
RED, BLU, INK = '#d7141f', '#0b4fc4', '#17141c'   # 오름, 내림, 글자
OUT = Path('.')
_rng = np.random.default_rng(7)

def start(folder):
    """그림을 만들 폴더. 맨 먼저 부른다."""
    global OUT; OUT = Path(folder).resolve(); OUT.mkdir(parents=True, exist_ok=True)

# ---- 종이 ----
def _noise(s):
    n = cv2.GaussianBlur(_rng.normal(size=(H, W)).astype(np.float32), (0, 0), s); return n / n.std()
def paper(color):
    """그 색 종이의 주소. 한 번 만든 색은 다시 만들지 않는다."""
    f = OUT / f'종이{color[1:]}.png'
    if not f.exists():
        t = _noise(.7) * 2.2 + _noise(2.2) * 1.6 + _noise(70) * 2; g = np.zeros((H, W), np.float32)
        for _ in range(W * H // 9000):
            l = _rng.uniform(8, 30)
            cv2.ellipse(g, (int(_rng.integers(0, W)), int(_rng.integers(0, H))), (int(l), int(l * _rng.uniform(.2, .8))), _rng.uniform(0, 360), 0, int(_rng.uniform(40, 120)), float(_rng.choice([-1, 1])), 1, cv2.LINE_AA)
        c = np.array([int(color[i:i + 2], 16) for i in (5, 3, 1)], np.float32)
        a = np.clip(c + (t + g * 3.2)[..., None], 0, 255).astype(np.uint8)
        f.write_bytes(cv2.imencode('.png', a)[1].tobytes())
    return f.as_uri()
def bg(color): return f'<img src="{paper(color)}" style="left:0;top:0">'
def tear(points, j=2.5, step=14, seed=1):
    r = random.Random(seed); q = []
    for a, b in zip(points, points[1:] + points[:1]):
        n = max(1, int(math.dist(a, b) // step))
        q += [(a[0] + (b[0] - a[0]) * i / n + (r.uniform(-j, j) if i else 0), a[1] + (b[1] - a[1]) * i / n + (r.uniform(-j, j) if i else 0)) for i in range(n)]
    return q
def cut(color, points, shadow=True):
    """색종이를 점들 모양으로 자른다."""
    s = ','.join(f'{x:.0f}px {y:.0f}px' for x, y in points)
    return f'<div class="{"sh" if shadow else ""}" style="position:absolute;inset:0"><img src="{paper(color)}" style="left:0;top:0;clip-path:polygon({s})"></div>'
def box(color, x0, y0, x1, y1, torn=True, shadow=True):
    """찢은 종이 네모. 막대나 판에 쓴다."""
    p = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    return cut(color, tear(p, seed=int(x0 + y0)) if torn else p, shadow)

# ---- 글자. at은 x가 글자의 왼쪽(l), 가운데(c), 오른쪽(r) 가운데 어디인지 ----
def _p(cls, s, x, y, size, color, rot, at):
    t = {'l': '0', 'c': '-50%', 'r': '-100%'}[at]
    return f'<p class="{cls}" style="left:{x:.0f}px;top:{y:.0f}px;font-size:{size}px;color:{color};translate:{t} 0;transform:rotate({rot}deg)">{s}</p>'
def title(s, x, y, size, color=INK, rot=0, at='l'): return _p('k sh', s, x, y, size, color, rot, at)   # 제목. 그림자 있음
def num(s, x, y, size, color=INK, rot=0, at='l'): return _p('k', s, x, y, size, color, rot, at)          # 큰 숫자
def hand(s, x, y, size, color=INK, rot=0, at='l'): return _p('h', s, x, y, size, color, rot, at)         # 손글씨
def note(s, x, y, rot=-3): return _p('h t', s, x, y, 78, INK, rot, 'l')                                   # 흰 쪽지

# ---- 사진, 선, 빨간 펜 ----
_used, _made = [], {}
def _author(q):
    """사진 옆 사진목록.json에서 작가를 찾는다. 오린 사진의 이름은 받은 이름과 같아야 한다."""
    j = q.parent / '사진목록.json'; L = json.loads(j.read_text(encoding='utf-8')) if j.exists() else {}
    return L.get(q.stem, {}).get('작가')
def _uri(f):
    f = Path(f)
    for q in (f, OUT / f, HERE / '사진' / f):
        if q.exists(): _used.append(q.resolve()); return q.resolve().as_uri()
    raise FileNotFoundError(f'사진이 없다: {f}')
def photo(f, x, y, w, rot=0): return f'<img class="sp" src="{_uri(f)}" style="left:{x}px;top:{y}px;width:{w}px;transform:rotate({rot}deg)">'
def photobar(f, x, top, w, bottom):
    """사진을 막대로 쓴다. 사진이 막대보다 짧으면 저절로 늘려 덮는다."""
    return f'<div class="sh" style="position:absolute;inset:0"><img src="{_uri(f)}" style="left:{x}px;top:{top:.1f}px;width:{w}px;height:{bottom - top:.1f}px;object-fit:cover;object-position:right bottom"></div>'
def svg(s): return f'<svg width="{W}" height="{H}" style="left:0;top:0" fill="none" stroke-linecap="round" stroke-linejoin="round">{s}</svg>'
def line(points, color=INK, w=8, dash=''): return svg(f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in points)}" stroke="{color}" stroke-width="{w}" stroke-dasharray="{dash}"/>')
def dot(x, y, color, r=20): return svg(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}"/>')
def pen(cx, cy, rx, ry, w=15, seed=1):
    """손으로 그린 빨간 동그라미. 한 글에 한 번만."""
    g = np.random.default_rng(seed); a, b, _ = g.uniform(0, 6, 3); q = []
    for t in np.linspace(0, 2 * math.pi * 1.12, 90):
        k = 1 + .035 * math.sin(2 * t + a) + .02 * math.sin(3 * t + b) + .05 * (t / (2 * math.pi) - .5)
        q.append((cx + rx * k * math.cos(t - 2.2), cy + ry * k * math.sin(t - 2.2)))
    return line(q, RED, w)
def penline(x0, y0, x1, y1): return svg(f'<path d="M{x0} {y0}Q{x1} {y0} {x1} {y1}" stroke="{RED}" stroke-width="13"/>')

# ---- 저장과 검사 ----
CSS = '*{margin:0;box-sizing:border-box}body{width:1720px;height:1290px;position:relative;overflow:hidden;background:#fff}p,img,svg{position:absolute;white-space:nowrap;line-height:1}.h{font-family:Heejoy;-webkit-text-stroke:2px currentColor}.k{font-family:"Black Han Sans"}.sh{filter:drop-shadow(3px 4px 2px #0005) drop-shadow(12px 16px 14px #0006)}.sp{filter:drop-shadow(8px 14px 14px #0008)}.t{padding:12px 26px 14px;background:#fffdf6;box-shadow:3px 6px 10px #0007}'
_names = []
def save(name, body):
    """이름은 1-무엇(대표 그림), 2-무엇, 3-무엇."""
    F = HERE / '글꼴'
    (OUT / f'{name}.html').write_text(f'<!doctype html><meta charset="utf-8"><link rel="stylesheet" href="{(F / "blackhansans/400.css").as_uri()}"><style>@font-face{{font-family:Heejoy;src:url("{(F / "heejoy.woff2").as_uri()}")}}{CSS}</style>{body}', encoding='utf-8'); _names.append(name)
    _made[name] = {'사진': sorted({_author(q) or f'모름:{q.name}' for q in _used})}; _used.clear()
def finish():
    """그림을 찍고 검사한다. 눈으로 볼 한 장(보기.jpg)도 만든다. 고칠 것이 있으면 1로 끝난다."""
    r = subprocess.run(['node', str(HERE / '찍기.js'), str(OUT), *_names]).returncode
    if r > 1: raise SystemExit(r)
    (OUT / '그림.json').write_text(json.dumps(_made, ensure_ascii=False, indent=1), encoding='utf-8')   # 글검사.js가 그림 설명과 맞춰 본다
    for k, v in _made.items():
        for a in v['사진']:
            if a.startswith('모름:'): r = 1; print('고칠 것', k, f'\n  - 누구 사진인지 모른다: {a[3:]}. 오린 이름을 사진목록.json의 이름과 같게 한다')
        if v['사진']: print('그림 설명에 적을 이름', k, ', '.join(v['사진']))
    n = len(_names); S = Image.new('RGB', (max(n * 400, 330), 910), 'white')
    for i, k in enumerate(_names):
        a = Image.open(OUT / f'{k}.jpg'); S.paste(a.resize((390, 292), Image.LANCZOS), (i * 400, 0))          # 휴대폰에서 보이는 크기
        if k.startswith('1-'): S.paste(a.crop((215, 0, 1505, 1290)).resize((320, 320), Image.LANCZOS), (i * 400, 310)); S.paste(a.crop((0, 72, 1720, 1218)).resize((390, 260), Image.LANCZOS), (i * 400, 640))  # 블로그 목록의 정사각형, 휴대폰 목록의 3:2
    S.save(OUT / '보기.jpg', quality=92); print('눈으로 볼 것:', OUT / '보기.jpg'); raise SystemExit(r)
