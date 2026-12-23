"""세인즈버리 박물관 틀: demo.html을 만든다. 큰 글은 한 글자가 한 칸을 차지하고, 색 판 하나와 검정 속 흰 물건이 맞붙는다."""
import base64, os, re, subprocess, tempfile
F = '/home/user/study/fonts/package/dist/public/static/Pretendard-%s.otf'


def face(path, text, weight):
    o, t = tempfile.mktemp('.woff2'), tempfile.mktemp('.txt'); open(t, 'w').write(text + ' ')
    subprocess.run(['pyftsubset', path, f'--text-file={t}', f'--output-file={o}', '--flavor=woff2', '--layout-features=kern'], check=True)
    return f"@font-face{{font-family:P;font-weight:{weight};src:url(data:font/woff2;base64,{base64.b64encode(open(o, 'rb').read()).decode()}) format('woff2')}}"


def cells(rows):
    """'글자' 줄마다 한 칸에 한 글자. ~로 감싼 낱말은 흐리게, 빈칸도 한 칸"""
    out = ''
    for r in rows:
        dim, line = False, ''
        for c in r:
            if c == '~': dim = not dim; continue
            line += f'<i{" class=d" if dim else ""}>{"" if c == " " else c}</i>'
        out += f'<span aria-hidden="true">{line}</span>'
    return f'<h2 aria-label="{" ".join(rows).replace("~", "")}">{out}</h2>'


W, G1, G2 = '#ffffff', '#c9c4be', '#7d7873'
def iso(ox, oy, u): return lambda x, y, z: f'{ox + (x - y) * .866 * u:.1f},{oy + (x + y) * .5 * u - z * u:.1f}'
def cube(p, x, y, z, a, b, c, ghost=False):
    f = [[(x, y, z + c), (x + a, y, z + c), (x + a, y + b, z + c), (x, y + b, z + c)], [(x, y + b, z), (x + a, y + b, z), (x + a, y + b, z + c), (x, y + b, z + c)], [(x + a, y, z), (x + a, y + b, z), (x + a, y + b, z + c), (x + a, y, z + c)]]
    s = 'fill="none" stroke="#8a8580" stroke-width="1.6"' if ghost else None
    return ''.join(f'<polygon points="{" ".join(p(*v) for v in q)}" {s or f"fill={chr(34)}{h}{chr(34)}"}/>' for q, h in zip(f, (W, G1, G2)))


# 1. 정육면체 100개. 한 층이 스물, 네 층이 남은 돈이고 맨 위 한 층이 비용
p = iso(395, 238, 50); g = .06
v1 = ''.join(cube(p, x + g, y + g, z + g, 1 - 2 * g, 1 - 2 * g, 1 - 2 * g, z == 4) for z in range(5) for y in range(4) for x in range(5))
v1 += '<text x="620" y="92" class="q">비용 20원</text><path d="M612 86H560" class="h"/><text x="636" y="396" class="q">남은 80원</text><path d="M628 390H588" class="h"/>'
# 2. 여덟 세포가 켜지는 차례. 위는 달릴 때, 아래는 같은 모양을 20분의 1로 줄인 것
import random
random.seed(5); sp = [(k, t) for k in range(8) for t in sorted(max(0, min(1, random.gauss((k + .5) / 8, .035))) for _ in range(9))]
X, L = 60, 640
v2 = '<text x="60" y="44" class="q">달릴 때</text>' + ''.join(f'<rect x="{X + t * L:.1f}" y="{62 + (7 - k) * 23}" width="4" height="19" fill="#fff"/>' for k, t in sp)
v2 += f'<path d="M60 262H700" class="h"/><path d="M60 254V270M700 254V270" class="h"/><path d="M60 272L364 316M700 272L396 316" class="h" stroke-dasharray="3 5"/>'
v2 += ''.join(f'<rect x="{364 + t * L / 20:.2f}" y="{318 + (7 - k) * 15}" width="1.6" height="12" fill="#fff"/>' for k, t in sp) + '<text x="420" y="372" class="q">깊은 잠에서</text><text x="420" y="406" class="q">약 20배 빠르게</text>'
# 3. 한 시간에 떠나는 100번 버스. 간격이 배차에 비례한다 (지어낸 예)
p = iso(150, 78, 9.2); v3 = ''
for lane, gap, y in ((0, 11, -7), (1, 6, 9)):
    v3 += f'<polygon points="{p(0, y - .8, 0)} {p(66, y - .8, 0)} {p(66, y + 3.4, 0)} {p(0, y + 3.4, 0)}" fill="#1f1f1f"/>'
    v3 += ''.join(cube(p, m, y, .2, 4.2, 2.6, 3.4) for m in range(1, 61, gap))
v3 += '<text x="372" y="72" class="q">지금은 11분마다</text><text x="70" y="352" class="q">개편 뒤 6분마다</text>'

m = lambda b: f'<svg viewBox="0 0 290 118" preserveAspectRatio="none">{b}</svg>'
bar = lambda v, hi: m(''.join(f'<rect x="{18 + i * 52}" y="{118 - a * 104:.0f}" width="44" height="{a * 104:.0f}" fill="{"var(--c)" if i in hi else "#9a9a9a"}"/>' for i, a in enumerate(v)))
two = lambda a, b: m(f'<rect x="18" y="{118 - a * 100:.0f}" width="122" height="{a * 100:.0f}" fill="#9a9a9a"/><rect x="150" y="{118 - b * 100:.0f}" width="122" height="{b * 100:.0f}" fill="var(--c)"/>')
import math
wave = lambda fn: m('<path d="M' + 'L'.join(f'{x} {59 - fn(x / 290):.1f}' for x in range(291)) + '" fill="none" stroke="var(--c)" stroke-width="5" stroke-linejoin="round"/>')
D = [dict(n='실적', c='#fe0137', tag='SK하이닉스 2026년 3분기', q=['~백 원을~ 팔아', '얼마를', '   ~남겼을까~?'], d='7월~9월', t='80원이다. 한 해 전에는 47원이었다. 그사이 매출은 328% 늘고 비용은 63% 늘었다.', v=v1,
          o=('세 숫자', '회사가 낸 잠정 값이다. 외부 감사인의 검토는 아직 받지 않았다. 비용은 매출에서 영업이익을 뺀 계산값.'),
          k=[('매출', '104조 6,155억', '한 해 전보다 328% 늘었다. 다섯 분기 내리 올랐다.', bar([.233, .314, .503, .758, 1], [4])), ('영업이익', '83조 3,338억', '한 해 전 11조 원에서 632% 늘었다.', bar([.137, .23, .451, .727, 1], [4])), ('순이익', '39조 7,756억', '앞 분기 94조 원에서 58% 줄었다.', bar([.134, .162, .43, 1, .423], [4]))]),
     dict(n='잠', c='#2340ff', tag='잠과 기억', q=['~잠든 사이~', '뇌는 무엇을', '    ~되틀까~?'], d='깊은 잠', t='낮에 달린 길이다. 쥐의 해마 세포는 달릴 때와 같은 차례로 다시 켜졌고, 훨씬 빨랐다.', v=v2,
          o=('세 물결', '깊은 잠에서 서로 겹친다. 사람 12명의 뇌 안에서 쟀다. 그림은 모양만 보인 것이다.'),
          k=[('가장 느리다', '느린 물결', '1초에 한 번 안팎. 나머지 둘이 이 오르막에 얹힌다.', wave(lambda t: 40 * math.sin(t * 9.4))), ('가운데', '방추파', '짧게 부풀었다 꺼지는 떨림이다.', wave(lambda t: 46 * math.exp(-((t - .5) / .2) ** 2) * math.sin(t * 95))), ('가장 빠르다', '잔물결', '해마에서 나온다. 방추파의 골에 들어앉는다.', wave(lambda t: 34 * math.exp(-((t - .5) / .055) ** 2) * math.sin(t * 420)))]),
     dict(n='버스', c='#00813f', tag='한빛시, 지어낸 예', q=['~버스를~ 그대로', '두고 덜', '   ~기다릴까~?'], d='2027년', t='그렇다. 굽은 길을 펴면 같은 180대가 더 자주 온다. 기다리는 시간의 합이 10.6분에서 7.9분이 된다.', v=v3,
          o=('바꾸는 것', '한빛시와 이 화면의 모든 숫자는 지어낸 것이다.'),
          k=[('노선', '24개에서 20개', '겹치는 넷을 합치고 간선 넷을 곧게 편다.', two(1, .833)), ('정류장', '748곳에서 636곳', '평균 38m, 걸어서 34초쯤 더 걷는다.', two(1, .85)), ('타는 횟수', '1.3번에서 1.5번', '갈아타는 사람이 는다. 반대 의견에서 가장 많은 이유다.', two(.867, 1))])]


def page(e):
    k = ''.join(f'<article{" class=k" if j == 0 else ""}>{b}<div><small>{s}</small><h3>{t}</h3><p>{x}</p></div></article>' for j, (s, t, x, b) in enumerate(e['k']))
    return f'''<section style="--c:{e['c']}"><div class="hero"><div class="r"><small>[{e['tag']}]</small>{cells(e['q'])}<b>{e['d']}</b><p>{e['t']}</p></div><svg viewBox="0 0 760 460" class="v">{e['v']}</svg></div>
<div class="row"><article class="o"><div><h3>{e['o'][0]}</h3><p>{e['o'][1]}</p><button>→ 다음 물음</button></div></article>{k}</div></section>'''


H = '''<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>하루 물음방</title><style>@@FONT
*{box-sizing:border-box;margin:0}html,body{height:100%;overflow:hidden;background:#000}body{font:400 17px/1.5 P,sans-serif;color:#fff;letter-spacing:-.01em;word-break:keep-all}button{font:inherit;color:inherit;background:none;border:0;padding:0;cursor:pointer}
header{position:absolute;z-index:2;left:48px;right:48px;top:24px;height:78px;display:flex;justify-content:space-between;align-items:flex-start}.g{display:grid;grid-template-columns:repeat(3,25px);font:700 21px/25px P;text-align:center}.g i{font-style:normal}.g .d{opacity:.5}
nav{display:flex;gap:22px;padding-top:44px;letter-spacing:.06em}nav button[aria-current=true]{border-bottom:2px solid #fff}
section{position:absolute;inset:0;display:none}section.on{display:block}.hero{position:absolute;top:122px;left:0;right:0;height:486px;display:flex}.r{width:44.5%;background:var(--c);padding:34px 24px 0 48px;transition:background .3s}.v{flex:1;height:100%;padding:12px 24px}
.r small,article small{display:block;letter-spacing:.06em;font-size:16px}h2{margin:16px 0 16px -5px;font-weight:500;font-size:55px;line-height:66px}h2 span{display:flex}h2 i{width:60px;text-align:center;font-style:normal}h2 .d{opacity:.58}.r b{font-weight:400;font-size:25px;letter-spacing:.08em;opacity:.8}.r p{font-size:23px;line-height:1.42;margin-top:10px;letter-spacing:-.02em}
.q{fill:#fff;font:500 22px P;letter-spacing:.02em}.h{fill:none;stroke:#fff;stroke-width:1.4}
.row{position:absolute;top:608px;left:0;right:0;bottom:0;background:#fff;color:#000;padding:44px 48px 40px;display:grid;grid-template-columns:repeat(4,1fr);gap:32px}article{background:#d9d9d9;display:flex;flex-direction:column;min-height:0}article svg{display:block;width:100%;height:118px;background:#eee}article.k{background:#000;color:#fff}.k svg{background:#2a2a2a}
article div{padding:16px 20px 18px;flex:1;display:flex;flex-direction:column}article small{opacity:.75}h3{font-weight:500;font-size:27px;line-height:1.3;letter-spacing:.01em;margin:4px 0 8px}article p{line-height:1.45}.o{background:none;border:1px solid #000}.o h3{font-size:36px;letter-spacing:.06em;margin:0 0 10px}.o button{margin-top:auto;background:#000;color:#fff;padding:9px 16px;align-self:flex-start;letter-spacing:.06em}
</style><body>@@BODY<header><div class="g" aria-label="하루 물음방"><i>하</i><i>루</i><i></i><i class="d">물</i><i class="d">음</i><i>방</i></div><nav>@@NAV</nav></header><script>
const S=[...document.querySelectorAll('section')],N=[...document.querySelectorAll('nav button')];let i=0;const go=n=>{i=(n+S.length)%S.length;S.forEach((s,k)=>s.classList.toggle('on',k==i));N.forEach((b,k)=>b.setAttribute('aria-current',k==i));history.replaceState(0,'','#'+(i+1))};
N.forEach((b,k)=>b.onclick=()=>go(k));document.querySelectorAll('.o button').forEach(b=>b.onclick=()=>go(i+1));addEventListener('keydown',e=>{if(e.key=='ArrowRight')go(i+1);if(e.key=='ArrowLeft')go(i-1)});go((parseInt(location.hash.slice(1))||1)-1)</script>'''
body = ''.join(map(page, D)); nav = ''.join(f'<button>[{e["n"]}]</button>' for e in D); t = ''.join(sorted(set(re.sub('<[^>]+>', '', body + nav + H))))
open('demo.html', 'w').write(H.replace('@@FONT', face(F % 'Regular', t, 400) + face(F % 'Medium', t, 500) + face(F % 'Bold', '하루물음방', 700)).replace('@@BODY', body).replace('@@NAV', nav)); print(os.path.getsize('demo.html') // 1024, 'KB')
