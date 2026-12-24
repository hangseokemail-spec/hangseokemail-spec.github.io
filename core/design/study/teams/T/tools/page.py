#!/usr/bin/env python3
"""T팀의 한 장(한장.html)을 만든다. 위는 같은 그림이 여덟 단계로 바뀌는 만드는 차례, 아래는 사람들이 고른 쪽."""
import os
import cards as c
from cards import INK, SEA, MID, PALE, FOAM, LAMP, GREY, svg, text

G1, G2, G3, G4 = '#2b2f33', '#6b7278', '#a5abb0', '#d9dcdf'


def man(x, y, s, body, head):
    return (f'<g transform="translate({x} {y}) scale({s})"><circle cx="6" cy="-92" r="15" fill="{head}"/><path d="M-14-72Q4-80 20-70L26-14H-18Z" fill="{body}"/>'
            f'<path d="M-6-16L-26 22M12-16L32 20" stroke="{body}" stroke-width="12" stroke-linecap="round"/><path d="M8-60L34-34" stroke="{body}" stroke-width="9" stroke-linecap="round"/></g>')


def bus(x, y, s, body, win, light):
    return (f'<g transform="translate({x} {y}) scale({s})"><path d="M-70-96H70V16H-70Z" fill="{body}"/>' + ''.join(f'<rect x="{-58+k*31}" y="-82" width="25" height="40" fill="{win}"/>' for k in range(4))
            + f'<circle cx="-40" cy="16" r="15" fill="{G1}"/><circle cx="40" cy="16" r="15" fill="{G1}"/><rect x="-76" y="-22" width="12" height="16" fill="{light}"/></g>')


def road(col, y=350, x0=158, step=24, n=12, h=12):
    return ''.join(f'<rect x="{x0+i*step}" y="{y}" width="{step-7}" height="{h}" fill="{col}"/>' for i in range(n))


def scene(p, big=True):
    sky, far, near, man_c, bus_c, win, dash, light, ink = p
    return (f'<rect width="600" height="450" fill="{sky}"/><path d="M0 268L90 268V214H150V244H226V190H292V252H372V226H436V268H600V450H0Z" fill="{far}"/><rect y="330" width="600" height="120" fill="{near}"/>'
            + road(dash) + man(112, 336, 1.08, man_c, man_c) + bus(516, 336, .98, bus_c, win, light) + (text(40, 116, '12분', 104, 800, ink, sp=-.04) if big else ''))


GREYS = ('#eceeef', G4, G3, G1, G2, '#eceeef', '#fff', G1, G1)
NIGHT = ('#12324a', '#1b4a66', '#0b2232', '#d5e8ec', '#6aa3b8', '#d5e8ec', '#d5e8ec', LAMP, '#fff')


def mini(x, inner, w=172, h=300):
    return f'<svg x="{x}" y="75" width="{w}" height="{h}" viewBox="0 0 172 300">{inner}</svg>'


def s3():
    o = mini(24, f'<rect width="172" height="300" fill="{G4}"/><circle cx="86" cy="150" r="62" fill="#fff" stroke="{G1}" stroke-width="7"/><path d="M86 150V104M86 150L122 128" stroke="{G1}" stroke-width="8" stroke-linecap="round"/>')
    o += mini(214, f'<rect width="172" height="300" fill="{G4}"/>' + text(86, 190, '12', 116, 900, G1, 'middle', -.05))
    o += mini(404, f'<rect width="172" height="300" fill="{G4}"/>' + ''.join(f'<rect x="{34+(i%3)*37}" y="{60+(i//3)*48}" width="30" height="38" fill="{G1}"/>' for i in range(12)))
    return svg(o + ''.join(f'<path d="M{x} 392L{x+130} 58" stroke="#b4472f" stroke-width="8"/>' for x in (44, 234)), '#fff')


def s7():
    bad = '<g opacity=".95"><rect x="300" y="34" width="262" height="104" fill="#fff" stroke="#999" stroke-width="3"/>' + ''.join(text(314, 64 + k * 26, s, 17, 400, '#555') for k, s in enumerate(('※ 막차 시각은 달라질 수', '있습니다 안내 문의 배너', '새 소식 이벤트 바로가기'))) + '</g>'
    return svg(scene(NIGHT) + bad + '<path d="M288 22L574 150M574 22L288 150" stroke="#ff8a66" stroke-width="9"/>')


def s8():
    o = mini(24, f'<rect width="172" height="300" fill="#12324a"/>' + text(14, 66, '12분', 56, 800, '#fff', sp=-.04) + ''.join(f'<rect x="{14+i*12.2}" y="206" width="8" height="8" fill="#d5e8ec"/>' for i in range(12)) + man(28, 200, .5, '#d5e8ec', '#d5e8ec') + bus(140, 202, .34, MID, '#d5e8ec', LAMP))
    o += mini(214, f'<rect width="172" height="300" fill="#fff"/>' + ''.join(f'<rect x="0" y="{i*25}" width="{172-i*13}" height="21" fill="{SEA if i<11 else LAMP}"/>' for i in range(12)) + text(160, 286, '12', 62, 900, INK, 'end', -.05))
    o += mini(404, f'<rect width="172" height="300" fill="{PALE}"/><path d="M0 300V120L60 120Q86 60 112 120H172V300Z" fill="{SEA}"/>' + bus(86, 236, .8, INK, LAMP, LAMP) + text(86, 78, '열두 걸음이면', 20, 700, INK, 'middle'))
    return svg(o, FOAM)


STEPS = [
 ('뜻을 한 문장으로', '누가 언제 볼지도 적는다. 처음 볼 표지인지 매일 볼 화면인지에 따라 답이 갈린다.', lambda: svg(text(300, 236, '막차까지 12분 남았다', 46, 700, INK, 'middle'), '#fff'), '작품'),
 ('뜻을 실을 모양 하나', '12분을 길바닥 칸 열둘로 바꾼다. 모양이 떠오르지 않으면 1로 돌아간다.', lambda: svg(road(INK, 210, 60, 40, 12, 34) + text(60, 190, '1분 = 한 칸', 26, 600), '#fff'), '작품'),
 ('여럿 그리고 버리기', '시계와 큰 숫자는 누구나 먼저 떠올린다. 첫 생각은 버리고 결이 다른 것을 남긴다.', s3, '작품'),
 ('자리와 빈 곳', '오른쪽으로 가는 사람은 왼쪽에 세우고 앞을 비운다. 끝에 붙이지 않는다.', lambda: svg(road(G3) + man(150, 336, 1.08, G1, G1) + f'<path d="M150 392V428M0 410H150" stroke="{SEA}" stroke-width="4"/>' + text(166, 420, '왼쪽에서 28~38%', 26, 700, SEA) + f'<path d="M206 236H540M518 218L542 236L518 254" stroke="{G3}" stroke-width="5" fill="none"/>', '#fff'), '사람'),
 ('색 없이 뼈대부터', '흑백에서 사람, 길, 버스가 갈리면 통과다. 여기까지 정한 자리는 움직이지 않는다.', lambda: svg(scene(GREYS)), '작품'),
 ('색은 한 갈래, 센 색은 한 곳', '밝기만 다른 파랑으로 채우고 노랑은 버스 불빛에만 준다. 뛰어난 작품의 센 색은 2% 안팎이다.', lambda: svg(scene(NIGHT)), '사람, 작품'),
 ('흠과 군더더기 없애기', '테두리 상자, 흐린 그림, 어긋난 줄, 없어도 되는 글을 지운다. 낡아 보이는 화면이 크게 깎인다.', s7, '사람'),
 ('다른 셋을 놓고 고르기', '평균은 한 사람의 고름을 셋에 둘만 맞힌다. 결이 다른 셋을 나란히 놓고 고르시게 한다.', s8, '사람'),
]

SPLIT = [
 ('결론', '첫머리에 크게', '보고, 매일 여는 앱', '뒤로 미루고 먼저 보게', '수업, 놀이, 발표의 첫 장'),
 ('새로움', '익숙한 꼴에 새것 하나', '매일 쓰는 화면', '낯선 것을 앞에', '눌러 보게 할 표지'),
 ('빈 곳', '비우고 값 하나만', '숫자를 읽는 화면', '화면을 가득 채움', '멈춰 세우는 포스터'),
 ('색', '한 갈래에 센 색 한 점', '여러 사람이 볼 화면', '먼 색 두셋을 넓게', '아이 놀이, 색을 즐기는 사람'),
 ('효과', '짧고 작게', '늘 누르는 단추', '맞혔을 때 크게', '게임과 퀴즈'),
 ('여러 장', '같은 틀로 이어 간다', '넘겨 가며 찾는 자료', '거의 빈 장과 빽빽한 장을 섞는다', '발표, 잡지, 이야기'),
 ('고르는 눈', '보통 사람에게 묻는다', '알아보기와 편함', '배운 사람에게 묻는다', '새로움과 만듦새'),
]
MYTH = [('황금비가 가장 아름답다', '10개 나라에서 솟은 곳이 없다'), ('삼분할이 정답이다', '물체 하나면 가운데에 크게 진다'), ('보색이 가장 어울린다', '바로 옆 각도의 색과 점수가 같다'),
        ('단추를 둥글리면 55% 더 누른다', '큰 시험 셋에서 1%도 늘지 않았다'), ('아이용은 머리와 눈을 키운다', '만 4~10세는 머리를 키운 쪽을 덜 골랐다'), ('읽기 어려운 글꼴이 기억을 돕는다', '되풀이 시험에서 오히려 덜 외웠다')]
LOST = [('재질이 생각을 대신했다', '숲, 뜨개, 얼음으로 만든 글자는 세 판을 모두 졌다. 재질을 걷어 내도 생각이 남아야 한다.'),
        ('같은 말을 두 번 했다', '비라는 글자 옆에 우산을 또 그렸다. 글자가 말한 것은 그리지 않는다.'),
        ('주인공이 작고 나머지가 많았다', '심판이 가장 자주 짚은 둘이다. 하나를 키우려면 다른 것을 줄여야 한다.'),
        ('모든 장을 같은 양으로 채웠다', '빽빽한 장이 잡지에는 36%, 지침 없이 만든 클로드 자료에는 하나도 없었다.')]
# 움직임의 시간(ms): 이름, 시작, 끝, 막대 옆 글, 누구에게. 근거는 teams/Q/근거.md 1, 2, 3, 6절
TIME = [('누른 단추가 답하기', 0, 85, '85ms 안', '24명'), ('부딪힌 소리가 늦기', 0, 125, '125ms 안', '방송 기준'),
        ('나타나고 밀려오기', 150, 600, '고른 길이 150~600ms', '25명'), ('마지막 한 방의 멈춤', 370, 390, '가장 즐거운 때 380ms, 540ms부터 답답함', '16명과 15명')]


def timeline():
    x = lambda ms: 300 + ms * 1.1
    o = ''.join(f'<path d="M{x(t)} 34V300" stroke="#d5dde1" stroke-width="2"/>' + text(x(t), 22, f'{t}ms' if t else '누름', 16, 500, '#6a767e', 'middle') for t in (0, 200, 400, 600))
    for k, (name, a, b, say, who) in enumerate(TIME):
        y = 52 + k * 64
        o += text(0, y + 21, name, 21, 700, INK) + text(0, y + 43, who, 15, 400, '#6a767e') + f'<rect x="{x(a)}" y="{y}" width="{(b - a) * 1.1}" height="30" fill="{LAMP if k == 3 else SEA}"/>' + text(x(b) + 12, y + 21, say, 18, 600, INK)
    return f'<svg viewBox="0 0 1278 304" role="img" aria-label="움직임마다 알맞은 시간">{o}</svg>'


CSS = c.CSS + '''
body{font-size:17px;line-height:1.5}main{max-width:1366px;margin:auto;padding:0 44px 60px}
.one{padding:38px 0 0;display:flex;flex-direction:column;gap:34px}
h1{font-size:47px;line-height:1.2;letter-spacing:-.035em;font-weight:800}.lead{font-size:20px;margin-top:10px;color:#44525c}
ol{list-style:none;padding:0;display:grid;grid-template-columns:repeat(4,1fr);gap:20px 18px}ol svg{border:1px solid #d5dde1}
h3{font-size:22px;letter-spacing:-.02em;line-height:1.25;margin:9px 0 3px}h3 i{font-style:normal;color:#1d5a78;margin-right:7px}ol p{font-size:15.5px;line-height:1.45}.d tf-j{display:none}.k{white-space:nowrap;color:#6a767e;font-size:14px}
h2{font-size:36px;letter-spacing:-.03em;margin:64px 0 6px;font-weight:800}h2+p{max-width:900px;margin-bottom:24px}
.g{display:grid;grid-template-columns:repeat(3,1fr);gap:38px 26px}.g>a{color:inherit;text-decoration:none;display:block}.d{display:grid;grid-template-columns:1fr 1fr;gap:6px}.d span{display:block;font-size:14px;color:#6a767e;padding-top:4px;line-height:1.3}.d>div:last-child span,.d.two span{color:#0f2536;font-weight:700}
.g b{font-size:30px;letter-spacing:-.03em;margin-right:8px}.g em{font-style:normal;font-size:14px;color:#44525c}.g>a:focus-visible{outline:3px solid #1d5a78;outline-offset:5px}
.t{overflow-x:auto;margin-bottom:14px}.t svg{min-width:900px}table{width:100%;border-collapse:collapse}td,th{text-align:left;padding:13px 14px 13px 0;border-bottom:1px solid #d5dde1;vertical-align:top}th{width:110px;font-size:20px}td strong{display:block;font-size:19px}
.m{display:grid;grid-template-columns:1fr 1fr;gap:0 44px}.m p{border-bottom:1px solid #d5dde1;padding:12px 0}.m s{color:#6a767e;display:block}.m strong{font-size:19px}
.no li{display:list-item;list-style:disc}.no{display:block;padding-left:20px;max-width:980px}.no li{margin:7px 0}
@media(max-width:900px){main{padding:0 18px 40px}.one{gap:22px}h1{font-size:31px}ol{grid-template-columns:1fr 1fr;gap:18px 12px}h3{font-size:18px}ol p{font-size:14.5px}.g,.m{grid-template-columns:1fr}h2{font-size:28px}td,tr,th{display:block;border:0;padding:4px 0}tr{border-bottom:1px solid #d5dde1;padding:10px 0}}'''


def main():
    R = c.load()
    steps = ''.join(f'<li>{f()}<h3><i>{n}</i>{t}</h3><p>{d} <span class="k">근거: {k}</span></p></li>' for n, (t, d, f, k) in enumerate(STEPS, 1))
    pairs = ''
    for (i, name, ev, lf, lt, rf, rt, num, mean, rule, *_r) in c.C:
        two = ' two' if i == 't-want-or-wonder' else ''
        pairs += f'<a href="../../elements/{i}/demo.html"><div class="d{two}"><div>{lf()}<span>{lt}</span></div><div>{rf()}<span>{rt}</span></div></div><h3>{name}</h3><p>{rule}</p><p><b>{num}</b><em>{mean}. 증거 {R[ev]["grade"]}</em></p></a>'
    split = ''.join(f'<tr><th>{a}</th><td><strong>{b}</strong>{b2}</td><td><strong>{d}</strong>{d2}</td></tr>' for a, b, b2, d, d2 in SPLIT)
    myth = ''.join(f'<p><s>{a}</s><strong>{b}</strong></p>' for a, b in MYTH)
    lost = ''.join(f'<p><strong>{a}</strong><br>{b}</p>' for a, b in LOST)
    html = f'''<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>좋은 디자인이 나오는 차례</title><style>{CSS}</style><main class="play">
<section class="one"><header><h1>뜻 하나를 모양 하나에 싣고, 나머지는 붙들어 맨다</h1><p class="lead">같은 그림이 여덟 단계를 거친다. 차례는 전문가 작업 162곳과 열여섯 갈래의 뛰어난 작품에서, 자리와 색과 고르기는 사람 실험에서 가져왔다.</p></header><ol>{steps}</ol></section>
<section><h2>사람들이 실제로 고른 쪽</h2><p>오른쪽이 더 많이 고른 쪽이다. 그림은 견주려고 새로 그렸고 실험에 쓴 그림이 아니다. 누르면 크게 보인다.</p><div class="g">{pairs}</div></section>
<section><h2>움직임은 언제 나오는지가 먼저다</h2><p>세기보다 때가 먼저다. 누르면 바로 답하고, 큰 효과는 맞혔을 때만 준다. 표본이 작아 증거는 약한 편이다.</p><div class="t">{timeline()}</div><div class="m"><p><strong>맞혔을 때만 터뜨린다</strong><br>1,699명이 매긴 재미가 7점에 5.55점과 5.64점이었다. 보통 판은 5.23점이다.</p><p><strong>여럿이 움직이면 천천히 떠나 천천히 닿는다</strong><br>눈으로 좇다 놓친 정도가 같은 빠르기로 갈 때의 절반을 조금 넘었다. 12명을 시험했다.</p><p><strong>매일 누르는 것은 400ms를 넘기지 않는다</strong><br>전문가의 권고다. 발표와 첫 등장은 1초까지 길게 가도 된다.</p><p><strong>얼마나 튕겨야 좋은지는 모른다</strong><br>세기를 바꿔 가며 물은 실험을 찾지 못했다. 움직이는 견본 35개는 <a href="../Q/">여기</a>서 만져 볼 수 있다.</p></div></section>
<section><h2>쓰임이 바뀌면 답도 바뀐다</h2><p>한쪽만 맞는 규칙이 아니다. 만들기 전에 어느 칸인지 먼저 고른다.</p><table>{split}</table></section>
<section><h2>버려도 되는 말</h2><p>널리 퍼졌지만 큰 자료에서 서지 않았다.</p><div class="m">{myth}</div></section>
<section><h2>우리 그림이 진 이유</h2><p>우리가 만든 견본을 상 받은 작품 옆에 이름을 가리고 놓으면 대부분 졌다. 심판은 AI라서 고칠 곳을 찾는 데만 썼다.</p><div class="m">{lost}</div></section>
<section><h2>아직 모르는 것</h2><ul class="no"><li>여덟 단계를 이 차례로 하면 더 좋은 디자인이 나오는지 시험한 자료는 없다. 여러 전문가의 일하는 법에서 겹친 것을 이은 것이다.</li><li>석스님이 고르신 답은 아직 0개다. 위의 숫자는 여러 사람의 평균이다.</li><li>한국 초등학생에게 구도나 색을 직접 고르게 한 큰 자료는 서울 1,400명의 좋아하는 색 조사(2002년)뿐이었다.</li><li>색, 밝기, 자리처럼 잴 수 있는 것을 다 모아도 사진 점수의 13%만 설명됐다. 숫자는 나쁜 것을 거르는 데 쓰고, 좋은 것은 견주어 고른다.</li><li>많이 팔린 잡지와 덜 팔린 잡지는 겉모습에서 차이가 나오지 않았다. 유튜브도 되풀이해 갈린 것은 한눈에 읽히는지 하나였다. 인기만 보고 생김새를 정할 수는 없다.</li></ul></section></main>
<!-- 글자 맞춤(양쪽 정렬 + 줄마다 글자 사이 고르게) — 공용 core/ui/textfit.js, 지우지 마세요 -->
<script src="/core/ui/textfit.js?v=5" data-all data-skip=".d" defer></script></html>'''
    open(os.path.join(c.T, '한장.html'), 'w', encoding='utf-8').write(html)


if __name__ == '__main__':
    main()
