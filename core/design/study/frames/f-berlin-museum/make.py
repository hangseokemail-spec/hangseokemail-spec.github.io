"""베를린 박물관 틀: demo.html을 만든다. 글꼴은 쓰인 글자만 잘라 안에 넣는다(Pretendard, Noto Serif CJK KR, Jua. 모두 OFL)."""
import base64, json, os, re, subprocess, tempfile
F = '/home/user/study/fonts/package/dist/public/static/Pretendard-%s.otf'


def face(name, path, text, weight=400, num=-1):
    o, t = tempfile.mktemp('.woff2'), tempfile.mktemp('.txt'); open(t, 'w').write(text + ' ')
    subprocess.run(['pyftsubset', path, f'--text-file={t}', f'--output-file={o}', '--flavor=woff2', '--layout-features=kern'] + ([f'--font-number={num}'] if num >= 0 else []), check=True)
    return f"@font-face{{font-family:'{name}';font-weight:{weight};src:url(data:font/woff2;base64,{base64.b64encode(open(o, 'rb').read()).decode()}) format('woff2')}}"


# 구름 낀 두 색 바탕(보라와 크림). 안쪽 네모는 같은 무늬를 한 번 더, 다른 씨앗으로
def sky(i, a, b):
    ch = lambda k: f'{int(a[k:k+2], 16) / 255:.3f} {int(a[k:k+2], 16) / 255:.3f} {int(b[k:k+2], 16) / 255:.3f} {int(b[k:k+2], 16) / 255:.3f}'
    f = lambda n, seed: (f'<filter id="{n}{i}" x="0" y="0" width="1" height="1" color-interpolation-filters="sRGB"><feTurbulence type="fractalNoise" baseFrequency=".0028 .0062" numOctaves="5" seed="{seed}"/>'
                         '<feColorMatrix values="2.6 0 0 0 -.8 2.6 0 0 0 -.8 2.6 0 0 0 -.8 0 0 0 0 1"/><feComponentTransfer>'
                         f'<feFuncR type="table" tableValues="{ch(1)}"/><feFuncG type="table" tableValues="{ch(3)}"/><feFuncB type="table" tableValues="{ch(5)}"/></feComponentTransfer></filter>')
    return f'{f("a", 3 + i)}{f("b", 11 + i)}<rect width="1326" height="598" filter="url(#a{i})"/><rect x="172" y="98" width="982" height="500" filter="url(#b{i})"/>'


# 1. 다섯 분기 매출. 막대는 회색 탑이고 높이가 값이다
v, n = [24.4, 32.8, 52.6, 79.3, 104.6], ['25년 3분기', '4분기', '26년 1분기', '2분기', '3분기']
s1 = '<defs><linearGradient id="g"><stop offset="0" stop-color="#8d8a8e"/><stop offset=".35" stop-color="#55525a"/><stop offset="1" stop-color="#141216"/></linearGradient></defs>' + sky(1, '#c19fce', '#fbeeb0')
for i, (a, b) in enumerate(zip(v, n)):
    x, h = 232 + i * 180, a / 104.6 * 430
    s1 += f'<rect x="{x}" y="{598 - h:.0f}" width="142" height="{h:.0f}" fill="url(#g)"/><text x="{x + 71}" y="{598 - h - 14:.0f}" class="n" text-anchor="middle">{a}</text><text x="{x + 71}" y="582" class="l" fill="#fff" text-anchor="middle">{b}</text>'
# 2. 느린 물결 위의 방추파
import math
p = []
for i in range(1327):
    t = i / 1326
    p.append(f'{i} {330 - 165 * -math.cos(2 * math.pi * t * 2) - 62 * sum(math.exp(-((t - c) / .036) ** 2) for c in (.235, .735)) * math.sin(2 * math.pi * t * 62):.1f}')
s2 = sky(2, '#f7e7a6', '#ff7a78') + f'<path d="M{"L".join(p)}" fill="none" stroke="#000" stroke-width="9" stroke-linejoin="round"/>'
s2 += '<path d="M331 92V60H470" class="c"/><text x="482" y="70" class="n">방추파</text><path d="M663 508V545H760" class="c"/><text x="772" y="556" class="n">느린 물결의 골</text>'
# 3. 노선 넷. 개편 전은 흰 선, 뒤는 검은 선 (지어낸 도시)
R = {'100': ([(480, 150), (390, 180), (440, 270), (500, 370), (455, 430), (420, 500), (500, 480), (470, 540), (530, 570), (480, 620), (430, 680), (520, 760)], [(480, 150), (440, 270), (500, 370), (455, 430), (500, 480), (530, 570), (480, 620), (520, 760)]),
     '200': ([(90, 470), (180, 560), (240, 450), (350, 470), (380, 430), (455, 430), (500, 480), (560, 510), (610, 560), (660, 480), (720, 420), (820, 460), (900, 420)], [(90, 470), (240, 450), (350, 470), (380, 430), (455, 430), (500, 480), (540, 440), (640, 430), (720, 420), (820, 460), (900, 420)]),
     '300': ([(300, 560), (350, 470), (380, 430), (410, 380), (455, 430), (500, 480), (540, 440), (640, 430), (620, 360), (560, 290), (700, 300)], [(300, 560), (420, 500), (500, 480), (540, 440), (620, 360), (700, 300)]),
     '400': ([(520, 760), (560, 690), (620, 680), (660, 770), (700, 630), (740, 540), (850, 600), (880, 520), (930, 640)], [(520, 760), (620, 680), (700, 630), (850, 600), (930, 640)])}
q = lambda a: (40 + (a[0] - 60) * 1.38, 36 + (a[1] - 140) * .84); d = lambda l: 'M' + 'L'.join('%.0f %.0f' % q(a) for a in l)
s3 = sky(3, '#b7e5ff', '#e9c8dd') + ''.join(f'<path d="{d(a)}" class="r" stroke="#fff" stroke-width="7"/>' for a, b in R.values()) + ''.join(f'<path d="{d(b)}" class="r" stroke="#000" stroke-width="13"/>' for a, b in R.values())
for k, (x, y), dx in (('한빛역', (500, 480), 26), ('대학병원', (620, 360), 26), ('남부환승센터', (520, 760), -192)):
    X, Y = q((x, y)); w = len(k) * 24 + 22; s3 += f'<rect x="{X + dx:.0f}" y="{Y + 2:.0f}" width="{w}" height="36" fill="#ffd000"/><text x="{X + dx + 11:.0f}" y="{Y + 29:.0f}" class="n">{k}</text><circle cx="{X:.0f}" cy="{Y:.0f}" r="17" fill="#ffd000" stroke="#000" stroke-width="7"/>'
s3 += '<path d="M1010 60h60" class="r" stroke="#fff" stroke-width="7"/><text x="1084" y="70" class="n">개편 전</text><path d="M1010 104h60" class="r" stroke="#000" stroke-width="13"/><text x="1084" y="114" class="n">개편 뒤</text>'

D = [dict(k='실적', bg='#ff6771', a='l', b='k', t='매출 104조 6,155억 원', i='한 해 전보다 네 배 넘게 큰 분기', w='SK하이닉스', m='2026년 3분기, 단위 조 원', s=s1,
          x=['영업이익은 83조 3,338억 원이다. 매출 100원에서 80원이 남았고 한 해 전에는 47원이었다.', '순이익은 39조 7,756억 원으로 앞 분기보다 58% 줄었다.', '단위는 조 원. 출처는 회사 보도자료, 외부 감사인의 검토를 받기 전 잠정 값.']),
     dict(k='잠', bg='#b7e5ff', a='s', b='j', t='잠든 사이의 되풀이', i='낮에 켜진 세포가 다시 켜진다', w='깊은 잠', m='하룻밤의 13~28%', s=s2,
          x=['쥐의 해마 세포는 달릴 때와 같은 차례로, 약 20배 빠르게 다시 켜졌다. Lee·Wilson 2002', '느린 물결이 오를 때 방추파가 겹친다. 사람 12명의 뇌 안에서 잰 결과다. Staresina 외 2015', '이때 기억이 겉질로 옮겨 간다는 것은 아직 가설이다. 그림은 모양만 보인 것이다.']),
     dict(k='버스', bg='#ffd000', a='d', b='s', t='곧게 편 네 노선', i='같은 180대로 덜 기다린다', w='한빛시', m='기다리는 시간 10.6분에서 7.9분으로. 지어낸 예', s=s3,
          x=['간선 넷의 배차가 11~13분에서 6~7분으로 준다. 구불구불한 길을 펴서 한 바퀴가 짧아진 덕이다.', '정류장은 748곳에서 636곳으로 줄어 평균 38m를 더 걷는다.', '지어낸 예. 한빛시와 모든 숫자는 지어낸 것이다.'])]
page = lambda i, e: f'''<section style="--c:{e['bg']}"{' class="on"' if i == 0 else ''}>
<h1 aria-label="하루 전시관"><span class="{e['a']}">하루</span><span class="{e['b']}">전시관</span></h1>
<div class="v"><svg viewBox="0 0 1326 598" role="img" aria-label="{e['t']}">{e['s']}</svg><div class="x">{''.join(f'<p>{t}</p>' for t in e['x'])}</div></div>
<h2>{e['t']}<em>{e['i']}</em></h2><p class="w"><b>{e['w']}</b>{e['m']}</p>
<div class="b"><button class="o">설명</button><button class="k">다음</button></div></section>'''
H = '''<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>하루 전시관</title><style>@@FONT
*{box-sizing:border-box;margin:0}html,body{height:100%;overflow:hidden}body{font:500 20px/1.35 P,sans-serif;color:#000;letter-spacing:-.02em;word-break:keep-all}button{font:inherit;color:inherit;border:0;cursor:pointer}
section{position:absolute;inset:0;background:var(--c);padding:20px;opacity:0;visibility:hidden;transition:opacity .6s cubic-bezier(.25,.46,.45,.94),visibility .6s}section.on{opacity:1;visibility:visible}
h1{height:175px;font-size:90px;line-height:80px;font-weight:400}h1 span{display:block;width:max-content;transform-origin:0 50%}
h1 .l{font-family:P;font-weight:250;transform:scaleX(1.5)}h1 .k{font-family:P;font-weight:900;letter-spacing:-.03em;transform:scaleX(1.62)}.s{font-family:S;font-weight:900;letter-spacing:-.05em;font-size:80px;transform:scaleX(1.5)}.j{font-family:J;transform:scale(1.5,1.02)}
.d{font-family:P;font-weight:900;letter-spacing:.01em;color:transparent;background:radial-gradient(circle at 50% 50%,#000 46%,transparent 52%) 0 0/6.4px 6.4px;transform:scaleX(1.4);-webkit-background-clip:text;background-clip:text}
nav{position:absolute;z-index:3;top:22px;right:20px;display:flex;gap:38px}nav button{background:none;padding:4px 0}nav button[aria-current=true]{box-shadow:0 2px #000}
.v{position:relative;height:calc(100vh - 426px);max-height:598px;overflow:hidden}.v svg{display:block;width:100%;height:100%}.n{font:600 26px P;letter-spacing:-.02em}.l2,text.l{font:500 19px P}.c{fill:none;stroke:#000;stroke-width:2.5}.r{fill:none;stroke-linejoin:round;stroke-linecap:round}
.x{position:absolute;right:0;top:0;bottom:0;width:44%;background:var(--c);padding:0 0 0 20px;display:flex;flex-direction:column;justify-content:flex-end;gap:16px;font-size:25px;line-height:1.36;transform:translateX(100%);transition:transform .45s cubic-bezier(.38,.005,.215,1)}.x p:last-child{font-size:18px}.t .x{transform:none}
h2{font-size:52px;line-height:1.1;font-weight:600;letter-spacing:-.045em;padding-top:11px}h2 em{display:block;font-style:normal;transform:skewX(-11deg);transform-origin:0 100%}
.w{padding-top:7px;font-size:21px}.w b{font-weight:600;font-size:35px;letter-spacing:-.03em;margin-right:18px;line-height:1.2}
.b{position:absolute;right:20px;bottom:77px;display:flex;gap:10px}.b button{font:600 20px/28px P;padding:0 13px;border-radius:4px;letter-spacing:-.02em}.o{background:#fff}.b .k{background:#000;color:#fff!important}
</style><body>@@BODY<nav>@@NAV</nav><script>
const S=[...document.querySelectorAll('section')],N=[...document.querySelectorAll('nav button')];let i=0;
const go=n=>{i=(n+S.length)%S.length;S.forEach((s,k)=>{s.classList.toggle('on',k==i);s.classList.remove('t')});N.forEach((b,k)=>b.setAttribute('aria-current',k==i));history.replaceState(0,'','#'+(i+1))};
N.forEach((b,k)=>b.onclick=()=>go(k));document.querySelectorAll('.b .k').forEach(b=>b.onclick=()=>go(i+1));document.querySelectorAll('.o').forEach(b=>b.onclick=()=>S[i].classList.toggle('t'));
addEventListener('keydown',e=>{if(e.key=='ArrowRight')go(i+1);if(e.key=='ArrowLeft')go(i-1)});go((parseInt(location.hash.slice(1))||1)-1)</script>'''
body = ''.join(page(i, e) for i, e in enumerate(D)); nav = ''.join(f'<button>{e["k"]}</button>' for e in D)
t = ''.join(sorted(set(re.sub('<[^>]+>', '', body + nav)))); logo = '하루전시관'
font = ''.join([face('P', F % 'ExtraLight', logo, '100 300'), face('P', F % 'Medium', t, '400 500'), face('P', F % 'SemiBold', t, '600 700'), face('P', F % 'Black', logo, '800 900'),
                face('S', '/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc', logo, '100 900', 1), face('J', '/root/.fonts/Jua-Regular.ttf', logo)])
open('demo.html', 'w').write(H.replace('@@FONT', font).replace('@@BODY', body).replace('@@NAV', nav)); print(os.path.getsize('demo.html') // 1024, 'KB')
