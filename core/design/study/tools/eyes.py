#!/usr/bin/env python3
"""색을 가려 보기 어려운 눈으로 화면을 거르는 도구. 색 셈은 color.py의 EYES, eye, gap을 그대로 쓴다.

  eyes.py 화면.html                          1366×1024로 찍어 여섯 칸 한 장(원래, 빨강 약함, 초록 약함, 파랑 약함, 회색, 짝 표)
  eyes.py 그림.jpg -o 결과.jpg                그림 파일도 같다. -o가 없으면 지금 자리에 <이름>-eyes.jpg
  eyes.py 화면.html --mean 오름=#c62f2f --mean 내림=#2456c8     서로 다른 뜻으로 쓴 색을 이름과 함께 준다
  eyes.py 화면.html --set 답 --set 주가        정해진 뜻의 색 묶음(아래 SETS)
  eyes.py --set 답                            그림 없이 숫자만
  eyes.py --test                             color.py와 값이 같은지 시험

--mean도 --set도 없으면 화면에서 넓이 0.3%가 넘고 채도 0.06이 넘는 색을 골라 모든 짝을 본다. 이때는 뜻을 모르니
보통 눈에는 15 넘게 떨어져 있다가 다른 눈이나 회색에서 10 아래로 붙는 짝만 알린다. 숫자는 oklab 거리×100. 10 아래는 '헷갈림', 10~15는 '작으면 헷갈림'.
10은 color.py에 적힌 우리 문턱이고 사람에게 시험한 값이 아니다. 세 눈은 약함이 가장 센 경우(세기 1.0)의 어림이다.
헷갈리는 짝이 있으면 끝날 때 1을 돌려준다. 색을 못 바꾸면 글자, 모양, 자리로 뜻을 한 번 더 적는다.
"""
import argparse, itertools, os, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import color as C

SETS = {
    # core/ui/tokens.css의 밝은 화면 값
    '주가': {'오름': '#c62f2f', '내림': '#2456c8'},
    '답': {'사세요': '#2f9e57', '기다리세요': '#d98a12', '사지 마세요': '#c62f2f'},
    # core/design/review/20261223-seokscall의 값
    '석스콜': {'사세요': '#1fcf7c', '기다리세요': '#ffd02b', '사지 마세요': '#ff5c4d'},
}
BAD, SMALL = 10, 15
LOOK = ['보통 눈', *C.EYES, '회색']


def gray(h):
    return C.hexa(C.gam([C.lum(h)] * 3))


def see(h, who):
    return h if who == '보통 눈' else gray(h) if who == '회색' else C.eye(h, who)


def turn(im, who):
    """그림 전체를 그 눈으로. color.eye와 같은 셈을 화소마다 한다."""
    if who == '보통 눈':
        return im
    p = np.asarray(im, float) / 255
    p = np.where(p <= .04045, p / 12.92, ((p + .055) / 1.055) ** 2.4)
    p = np.repeat((p @ np.array([.2126, .7152, .0722]))[..., None], 3, 2) if who == '회색' else np.clip(p @ np.array(C.EYES[who]).T, 0, 1)
    p = np.where(p <= .0031308, 12.92 * p, 1.055 * p ** (1 / 2.4) - .055)
    return Image.fromarray(np.rint(np.clip(p, 0, 1) * 255).astype('uint8'))


def pairs(mean):
    """[(이름, 이름, 색, 색, {눈: 거리})] 가장 헷갈리는 짝부터"""
    out = [(a, b, x, y, {w: C.gap(see(x, w), see(y, w)) for w in LOOK}) for (a, x), (b, y) in itertools.combinations(mean, 2)]
    return sorted(out, key=lambda p: min(p[4][w] for w in LOOK[:4]))


def word(v):
    return '헷갈림' if v < BAD else '작으면 헷갈림' if v < SMALL else ''


def shoot(f, out):
    js = ("const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1366,height:1024}});"
          "await p.goto(process.argv[1]);await p.waitForTimeout(500);await p.screenshot({path:process.argv[2]});await b.close()})()")
    env = dict(os.environ)
    if not env.get('NODE_PATH'):
        env['NODE_PATH'] = '/opt/node-tools/node_modules'
    subprocess.run(['node', '-e', js, 'file://' + os.path.abspath(f), out], check=True, timeout=50, env=env)


def font(n, bold=False):
    q = subprocess.run(['fc-match', '-f', '%{file}|%{index}', 'Pretendard:lang=ko:weight=' + ('200' if bold else '80')], capture_output=True, text=True).stdout.split('|')
    try:
        return ImageFont.truetype(q[0], n, index=int(q[1]) & 0xffff)
    except (OSError, ValueError, IndexError):
        return ImageFont.load_default(n)


def sheet(im, ps, out):
    W = 680
    im = im.resize((W, round(im.height * W / im.width)), Image.LANCZOS)
    H, top, gap = im.height, 38, 20
    S = Image.new('RGB', (W * 3 + gap * 4, (H + top) * 2 + gap * 2), '#ffffff')
    d, f, fb, ink = ImageDraw.Draw(S), font(19), font(21, True), '#1b1b1b'
    at = lambda i: (gap + i % 3 * (W + gap), i // 3 * (H + top) + 4)
    for i, w in enumerate(LOOK):
        x, y = at(i)
        d.text((x, y), w, ink, fb)
        S.paste(turn(im, w), (x, y + top - 4))
    x, y = at(5)
    d.text((x, y), '뜻이 다른 색의 짝: 조각은 왼쪽부터 보통, 빨강, 초록, 파랑, 회색', ink, f)
    y += top + 4
    room = (S.height - y - gap) // 68
    for a, b, p, q, v in ps[:room]:
        t = f'{a} / {b}'
        d.text((x, y), t, ink, fb if d.textlength(t, fb) < W else f)
        for i, w in enumerate(LOOK):
            X = x + i * 136
            d.rectangle([X, y + 30, X + 33, y + 56], see(p, w)); d.rectangle([X + 34, y + 30, X + 67, y + 56], see(q, w))
            low = v[w] < BAD
            d.text((X + 73, y + 30), f'{v[w]:.0f}' + ('!' if low else ''), ink, fb if low else f)
        y += 68
    if len(ps) > room:
        d.text((x, S.height - gap - 6), f'외 {len(ps) - room}짝은 글 결과에', ink, font(15))
    S.save(out, quality=88)


def test():
    import random
    r = random.Random(3)
    hs = ['#%06x' % r.randrange(1 << 24) for _ in range(500)] + ['#000000', '#ffffff', '#c62f2f']
    im = Image.new('RGB', (len(hs), 1)); im.putdata([tuple(round(v * 255) for v in C.rgb(h)) for h in hs])
    for w in LOOK[1:]:
        g = turn(im, w)
        for i, h in enumerate(hs):
            assert max(abs(x - round(255 * y)) for x, y in zip(g.getpixel((i, 0)), C.rgb(see(h, w)))) <= 1, (w, h)
    print('통과: 화소로 바꾼 색과 color.py의 색이 같다', len(hs) * 4)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('file', nargs='?'); a.add_argument('-o'); a.add_argument('--mean', action='append', default=[], metavar='이름=#색')
    a.add_argument('--set', action='append', default=[], choices=SETS); a.add_argument('--test', action='store_true')
    a = a.parse_args()
    if a.test:
        return test()
    if not a.file and not a.mean and not a.set:
        sys.exit(__doc__)
    mean = [(k, v) for s in a.set for k, v in SETS[s].items()] + [tuple(m.rsplit('=', 1)) for m in a.mean]
    im = None
    if a.file:
        with tempfile.TemporaryDirectory() as t:
            f = a.file
            if f.lower().endswith(('.html', '.htm')):
                f = t + '/s.png'; shoot(a.file, f)
            im = Image.open(f).convert('RGB')
            if not mean:
                mean = [(h, h) for h, p in C.area([f], 14) if p >= .3 and C.oklch(h)[1] > .06]
    auto = not a.mean and not a.set
    ps = pairs(mean)
    if auto:  # 처음부터 비슷한 색(그라데이션의 이웃)은 빼고, 보통 눈에는 다른데 다른 눈에서 붙는 짝만
        ps = [q for q in ps if q[4]['보통 눈'] >= SMALL and min(q[4].values()) < BAD]
    for x, y, p, q, v in ps:
        print(f'{x} / {y}' + ('' if auto else f'  {p} {q}'))
        print('   ' + '  '.join(f'{w} {v[w]:.1f}{" " + word(v[w]) if word(v[w]) else ""}' for w in LOOK))
    bad = [p for p in ps if min(p[4][w] for w in LOOK[:4]) < BAD]
    print(f'짝 {len(ps)}개, 헷갈리는 짝 {len(bad)}개' + (f', 회색에서만 붙는 짝 {sum(p[4]["회색"] < BAD and p not in bad for p in ps)}개' if ps else ''))
    if im:
        out = a.o or os.path.splitext(os.path.basename(a.file))[0] + '-eyes.jpg'
        sheet(im, ps, out); print('저장', out)
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
