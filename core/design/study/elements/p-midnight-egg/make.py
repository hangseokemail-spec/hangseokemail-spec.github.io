#!/usr/bin/env python3
"""밤참: 함렛 900(OFL 1.1, 이름 예약 없음)의 획을 하나씩 풀어 길이만 늘린다. 굵기는 건드리지 않는다.
받침 ㅁ은 두 기둥을 벌려 속을 키우고 '참'의 속에만 반숙을 넣는다. python3 make.py -> demo.html"""
import io, os, re, subprocess, sys, urllib.parse, urllib.request
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont

H = os.path.dirname(os.path.abspath(__file__))
UA = {'User-Agent': 'Mozilla/5.0 Chrome/130 Safari/537.36'}
SIDE = ['자정이 넘은 부엌', '반숙은 육 분 삼십 초']
INK, BG = '#5c0f1b', '#f4b9a7'
UP, DOWN, GAP, OUT = 200, 208, 30, 56      # 윗몸 늘림, 받침 늘림, 사이, ㅁ 기둥 벌림


def get(u):
    return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40).read()


def contours(font, ch):
    gs = font.getGlyphSet(); pen = DecomposingRecordingPen(gs)
    gs[font.getBestCmap()[ord(ch)]].draw(pen)
    out, c = [], []
    for op, a in pen.value:
        c.append((op, a))
        if op == 'closePath':
            out.append(c); c = []
    return out


def path(c, f, ox):
    s, n = '', lambda p: '%.1f %.1f' % (f(*p)[0] + ox, -f(*p)[1])
    for op, a in c:
        if op == 'moveTo': s += 'M' + n(a[0])
        elif op == 'lineTo': s += 'L' + n(a[0])
        elif op == 'qCurveTo':
            for i in range(len(a) - 1):
                e = a[i + 1] if i == len(a) - 2 else ((a[i][0] + a[i + 1][0]) / 2, (a[i][1] + a[i + 1][1]) / 2)
                s += 'Q' + n(a[i]) + ' ' + n(e)
        else: s += 'Z'
    return s


def span(lo, hi, add, dx=0, dy=0):
    """lo 아래는 그대로, hi 위는 add만큼 올리고 그 사이만 고르게 늘린다."""
    return lambda x, y: (x + dx, y + dy + add * min(1, max(0, (y - lo) / (hi - lo))))


def move(dx, dy):
    return lambda x, y: (x + dx, y + dy)


B = GAP                                     # 윗몸 전체를 받침에서 띄우는 만큼


def mieum(top):                              # 받침 네 획: 왼 기둥, 위 가로, 아래 가로, 오른 기둥
    lo, hi = -40, top - 60
    pil = lambda dx: (lambda x, y: (x + dx, y - DOWN * min(1, max(0, (hi - y) / (hi - lo)))))
    mid = top - 60
    head = lambda x, y: (x + (OUT if x > 480 else -OUT), y + (5 if y > mid else 16))      # 위 가로는 조금 얇게
    foot = lambda x, y: (x + (OUT if x > 480 else -OUT), y - DOWN - (22 if y > -30 else 0))
    return [pil(-OUT), head, foot, pil(OUT)]


PLAN = {
    '밤': [span(350, 660, UP, 0, B), move(0, B + 26), move(0, B + UP * .62), span(350, 660, UP, 0, B),
          span(330, 720, UP, 0, B), move(0, B + UP * .5)] + mieum(240),
    '참': [lambda x, y: (x, B + 265 + (y - 265) * (1 + UP / 353)), lambda x, y: (x, B + 272 + (y - 272) * (1 + UP * .55 / 225)),
          move(0, B + UP), move(0, B + UP), span(330, 720, UP, 0, B), move(0, B + UP * .5)] + mieum(222),
}


def main():
    css = get('https://fonts.googleapis.com/css2?family=Hahmlet:wght@900&text=' + urllib.parse.quote('밤참')).decode()
    font = TTFont(io.BytesIO(get(re.search(r'url\((https:[^)]+)\)', css)[1])))
    big = ''.join(f'<path d="{path(c, f, ox)}"/>' for ch, ox in (('밤', 0), ('참', 908)) for c, f in zip(contours(font, ch), PLAN[ch]))
    face = subprocess.run([sys.executable, os.path.join(H, '../../teams/P/tools/gf.py'), 'Hahmlet', '700', ''.join(SIDE)],
                          capture_output=True, text=True, check=True).stdout
    side = ''.join(f'<p style="{'top:60px' if y else 'bottom:62px'}">{t}</p>' for y, t in zip((60, 0), SIDE))
    html = f'''<!doctype html><html lang="ko"><meta charset="utf-8"><title>밤참</title><style>
{face}*{{margin:0;box-sizing:border-box}}body{{width:1366px;height:1024px;overflow:hidden;background:{BG};position:relative;color:{INK}}}
svg{{position:absolute;inset:0}}
p{{position:absolute;right:40px;writing-mode:vertical-rl;font:700 40px/1 'Hahmlet';letter-spacing:-.1em;word-spacing:.1em;white-space:nowrap}}
</style><svg width="1366" height="1024" viewBox="0 0 1366 1024" role="img" aria-label="밤참"><defs><radialGradient id="y" cx=".42" cy=".36" r=".7"><stop offset="0" stop-color="#ffc83a"/><stop offset=".55" stop-color="#fb9414"/><stop offset="1" stop-color="#d9560c"/></radialGradient><radialGradient id="w" cx=".42" cy=".38" r=".72"><stop offset="0" stop-color="#fff"/><stop offset=".72" stop-color="#fdf6ec"/><stop offset="1" stop-color="#e2cdbd"/></radialGradient></defs>
<g fill="{INK}" transform="translate(3 755) scale(.678)">{big}</g>
<g transform="translate(EGGX EGGY) scale(1.09)"><path d="M0 -92C44 -92 78 -26 78 22C78 66 44 92 0 92C-44 92 -78 66 -78 22C-78 -26 -44 -92 0 -92Z" fill="url(#w)" transform="rotate(-8)"/><circle cx="3" cy="20" r="44" fill="url(#y)"/><path d="M-25 8A32 32 0 0 1 2 -13" fill="none" stroke="#ffe39a" stroke-width="6" stroke-linecap="round"/></g></svg>
{side}</html>'''
    x = 3 + .678 * (908 + 479); y = 755 - .678 * ((117 + 16 + 30 - 22 - DOWN) / 2)
    open(os.path.join(H, 'demo.html'), 'w', encoding='utf-8').write(html.replace('EGGX', f'{x:.1f}').replace('EGGY', f'{y:.1f}'))


main()
