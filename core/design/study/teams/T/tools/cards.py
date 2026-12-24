#!/usr/bin/env python3
"""T팀 규칙 카드 열다섯을 만든다: elements/t-*/{card.json,demo.html}. 그림은 모두 여기서 그린 SVG다.
cards.py 를 돌린 뒤 page.py(한 장), shot.js(demo.jpg) 차례로 돌린다."""
import json, math, os, glob

T = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EL = os.path.join(T, '..', '..', 'elements')
INK, SEA, MID, PALE, FOAM, LAMP = '#0f2536', '#1d5a78', '#6aa3b8', '#c9e0e6', '#eef6f7', '#ffc84a'
GREY = '#8b949b'


def svg(body, bg=FOAM):
    return f'<svg viewBox="0 0 600 450" role="img"><rect width="600" height="450" fill="{bg}"/>{body}</svg>'


def text(x, y, s, size=24, weight=600, fill=INK, anchor='start', sp=0):
    return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}" letter-spacing="{sp}em">{s}</text>'


def at(x, y, s, body):
    return f'<g transform="translate({x} {y}) scale({s})">{body}</g>'


KETTLE = (f'<ellipse cx="0" cy="92" rx="104" ry="10" fill="{PALE}"/>'
          f'<path d="M-62-20C-60-84 60-84 62-20" fill="none" stroke="{INK}" stroke-width="11" stroke-linecap="round"/>'
          f'<path d="M-52-22H52C86 10 92 60 78 88H-78C-92 60-86 10-52-22Z" fill="{SEA}"/>'
          f'<path d="M-52-22C-86 10-92 60-78 88H-40C-58 60-52 10-26-22Z" fill="{MID}"/>'
          f'<rect x="-58" y="-31" width="116" height="13" rx="6" fill="{INK}"/><circle cx="0" cy="-40" r="10" fill="{LAMP}"/>')
BIRD = (f'<path d="M-118 34L-52 2L-60 40Z" fill="{INK}"/><path d="M-70 10C-50-44 34-60 66-24C92 8 40 66-14 60C-44 56-62 40-70 10Z" fill="{SEA}"/>'
        f'<path d="M-44 4C-14-26 32-14 38 12C10 40-24 38-44 4Z" fill="{MID}"/><circle cx="66" cy="-30" r="31" fill="{SEA}"/>'
        f'<path d="M92-40L132-26L92-18Z" fill="{LAMP}"/><circle cx="76" cy="-36" r="5" fill="#fff"/>'
        f'<path d="M-8 60V96M18 58V96" stroke="{INK}" stroke-width="6" stroke-linecap="round"/>')
FISH = (f'<path d="M-130-46L-66 0L-130 46C-120 14-120-14-130-46Z" fill="{SEA}"/><path d="M-82 0C-40-74 74-70 128 0C74 70-40 74-82 0Z" fill="{MID}"/>'
        f'<path d="M-82 0C-40 74 74 70 128 0C60 26-20 26-82 0Z" fill="{SEA}"/><circle cx="82" cy="-14" r="9" fill="#fff"/><circle cx="84" cy="-14" r="5" fill="{INK}"/>')
BRANCH = f'<path d="M0 0H600" stroke="{INK}" stroke-width="9"/>'


def cup(angular):
    if angular:
        return (f'<path d="M150 40L214 22L226 96L148 118Z" fill="none" stroke="{SEA}" stroke-width="20" stroke-linejoin="miter"/>'
                f'<path d="M-150-40L150-40L118 130L-96 130Z" fill="{SEA}"/><path d="M-150-40L-70-40L-50 130L-96 130Z" fill="{MID}"/>')
    return (f'<path d="M136 0C230-10 226 110 116 92" fill="none" stroke="{SEA}" stroke-width="22" stroke-linecap="round"/>'
            f'<path d="M-150-26Q-150-40-136-40H136Q150-40 150-26C150 80 96 132 0 132S-150 80-150-26Z" fill="{SEA}"/>'
            f'<path d="M-150-26Q-150-40-136-40H-78C-82 50-58 108-22 131C-108 124-150 70-150-26Z" fill="{MID}"/>')


def waves(cols, sky):
    """색만 다른 같은 바다. cols는 먼 물결에서 가까운 물결 차례."""
    out = f'<circle cx="430" cy="112" r="38" fill="{cols[4]}"/>'
    for i, c in enumerate(cols[:4]):
        y = 178 + i * 66
        d = f'M0 {y}' + ''.join(f'q50 {-34 + i * 3} 100 0t100 0' for _ in range(3)) + 'V450H0Z'
        out += f'<path d="{d}" fill="{c}"/>'
    return svg(out, sky)


def crop(x, s):
    return svg(at(x, 225, s, FISH), PALE)


def frames_golden():
    x, y, w, h = 80, 88, 440, 272
    return svg(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#fff" stroke="{INK}" stroke-width="4"/>'
               f'<path d="M352 {y}V{y+h}M352 256H520M456 256V360M352 320H456" stroke="{GREY}" stroke-width="2"/>'
               f'<path d="M80 360A272 272 0 0 1 352 88A168 168 0 0 1 520 256A104 104 0 0 1 456 360A64 64 0 0 1 392 320" fill="none" stroke="{SEA}" stroke-width="5"/>'
               + text(300, 412, '1 : 1.618', 30, 700, INK, 'middle'))


def frames_plain():
    out = ''
    for x, w, h, n in ((42, 150, 150, '1 : 1'), (214, 160, 120, '4 : 3'), (396, 162, 108, '3 : 2')):
        out += f'<rect x="{x}" y="{270-h}" width="{w}" height="{h}" fill="{SEA}"/>' + text(x + w / 2, 318, n, 28, 700, INK, 'middle')
    return svg(out)


BUL = ['막차는 23시 40분에 떠난다', '정류장까지 걸어서 9분 걸린다', '지금 나가면 3분이 남는다']


def bullets():
    out = text(48, 84, '막차 안내', 34, 800)
    for i, s in enumerate(BUL):
        out += f'<circle cx="58" cy="{155+i*66}" r="6" fill="{INK}"/>' + text(82, 164 + i * 66, s, 27, 500)
    return svg(out)


def panels():
    out = text(48, 84, '막차 안내', 34, 800)
    for i, (a, b, c) in enumerate((('23:40', '막차가', '떠난다'), ('9분', '정류장까지', '걷는다'), ('3분', '지금 나가면', '남는다'))):
        x = 48 + i * 172
        out += f'<rect x="{x}" y="128" width="160" height="230" fill="#fff"/>' + text(x + 16, 200, a, 46, 800, SEA, sp=-.03) + text(x + 16, 286, b, 24, 500) + text(x + 16, 320, c, 24, 500)
    return svg(out)


def abstract():
    return svg(f'<path d="M0 0H250L190 210L0 260Z" fill="{SEA}"/><path d="M250 0H600V150L330 250L190 210Z" fill="{PALE}"/><path d="M0 260L190 210L330 250L260 450H0Z" fill="{MID}"/>'
               f'<path d="M330 250L600 150V450H260Z" fill="{INK}"/><circle cx="330" cy="250" r="54" fill="{LAMP}"/><path d="M60 60L170 330M420 60L520 390" stroke="#fff" stroke-width="7"/>')


def shore():
    return svg(f'<circle cx="452" cy="104" r="36" fill="{LAMP}"/><path d="M0 250L120 130L206 214L300 96L468 262L600 190V450H0Z" fill="{MID}"/><path d="M300 96L340 136L316 150L298 134L272 146L262 144Z" fill="#fff"/>'
               f'<path d="M0 262H600V450H0Z" fill="{SEA}"/><path d="M0 382C120 340 240 420 600 372V450H0Z" fill="{INK}"/>'
               f'<path d="M206 318H342L318 350H232Z" fill="#fff"/><path d="M270 308V214L334 308Z" fill="#fff"/><path d="M262 308V234L216 308Z" fill="{PALE}"/>', PALE)


def face(mix):
    sid = 'k' if mix else 'f'
    skin = 'url(#sk)' if mix else '#f0c6a2'
    out = ('<defs><radialGradient id="sk" cx=".38" cy=".3"><stop offset="0" stop-color="#ffe9d8"/><stop offset=".55" stop-color="#f0c6a2"/><stop offset="1" stop-color="#c08a68"/></radialGradient></defs>' if mix else '')
    out += f'<path d="M190 190C180 70 420 70 410 190L420 270H180Z" fill="{INK}"/><path d="M204 200C204 110 396 110 396 200C396 310 350 362 300 362S204 310 204 200Z" fill="{skin}"/>'
    if mix:
        import random
        r = random.Random(4)
        out += ''.join(f'<circle cx="{r.uniform(225,375):.0f}" cy="{r.uniform(150,335):.0f}" r="{r.uniform(.8,1.9):.1f}" fill="#6b3a26" opacity=".45"/>' for _ in range(150))
        out += '<path d="M232 254q24 13 50 2M318 256q26 11 50-2M250 330q14-8 22 4M288 262c-6 22-14 30 10 32" fill="none" stroke="#6b3a26" stroke-width="2.4" opacity=".7"/>'
        for x in (254, 346):
            out += f'<circle cx="{x}" cy="214" r="42" fill="#fff" stroke="{INK}" stroke-width="5"/><circle cx="{x}" cy="218" r="30" fill="{MID}"/><circle cx="{x}" cy="218" r="17" fill="{INK}"/><circle cx="{x-9}" cy="203" r="9" fill="#fff"/>'
        out += '<path d="M272 318Q300 334 328 318" fill="none" stroke="#7c3b34" stroke-width="7" stroke-linecap="round"/>'
    else:
        out += '<path d="M204 200C204 110 396 110 396 200C340 190 300 168 280 146C262 172 236 190 204 200Z" fill="%s"/>' % INK
        for x in (258, 342):
            out += f'<ellipse cx="{x}" cy="236" rx="13" ry="17" fill="{INK}"/><circle cx="{x-4}" cy="229" r="4.5" fill="#fff"/>'
        out += '<path d="M274 300Q300 322 326 300" fill="none" stroke="%s" stroke-width="7" stroke-linecap="round"/><circle cx="226" cy="284" r="15" fill="#e79f86"/><circle cx="374" cy="284" r="15" fill="#e79f86"/>' % INK
    return svg(out)


def cover(sp):
    return svg(f'<path d="M0 300Q150 276 300 300T600 300V450H0Z" fill="{SEA}"/><path d="M0 356Q150 334 300 356T600 356V450H0Z" fill="{INK}"/>' + text(300, 190, '조용한 바다', 64, 600, INK, 'middle', sp), PALE)


def burst(all_):
    out = ''
    for i, ok in enumerate((0, 0, 1)):
        x = 120 + i * 180
        boom = all_ or ok
        g = ''
        if boom:
            n, r0, r1 = (16, 62, 104) if all_ else (12, 62, 90)
            g = ''.join(f'<path d="M{r0*math.cos(a):.0f} {r0*math.sin(a):.0f}L{r1*math.cos(a):.0f} {r1*math.sin(a):.0f}" stroke="{LAMP}" stroke-width="9" stroke-linecap="round"/>' for a in [k * math.tau / n for k in range(n)])
        out += f'<g transform="translate({x} 205)"><g class="{"b" if boom else ""}" style="--d:{i*.7}s">{g}</g><circle class="p" style="--d:{i*.7}s" r="46" fill="{SEA if ok else MID}"/>' + (f'<path d="M-19 2L-5 17L21-14" fill="none" stroke="#fff" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/>' if ok else '') + '</g>' + text(x, 372, '맞음' if ok else '누름', 26, 700 if ok else 500, INK, 'middle')
    return svg(out)


def trio(diff):
    out = ''
    for i in range(3):
        x = 30 + i * 184
        out += f'<svg x="{x}" y="92" width="172" height="250" viewBox="0 0 172 250">'
        if not diff:
            out += f'<rect width="172" height="250" fill="{PALE}"/><rect x="{16+i*3}" y="150" width="140" height="{70+i*4}" fill="{SEA}"/>' + text(16, 60, '여름 책방', 28 + i, 800)
        elif i == 0:
            out += f'<rect width="172" height="250" fill="{INK}"/><circle cx="86" cy="170" r="60" fill="{LAMP}"/><path d="M0 170H172V250H0Z" fill="{SEA}"/>' + text(14, 48, '여름 책방', 28, 800, '#fff')
        elif i == 1:
            out += f'<rect width="172" height="250" fill="#fff"/>' + ''.join(text(14, 88 + k * 76, c, 82, 900, SEA) for k, c in enumerate(('여름', '책', '방')))
        else:
            out += f'<rect width="172" height="250" fill="{MID}"/><path d="M20 214L86 194L152 214V96L86 76L20 96Z" fill="#fff"/><path d="M86 76V194" stroke="{INK}" stroke-width="3"/><path d="M34 118L74 106M34 138L74 126M98 106L138 118M98 126L138 138" stroke="{MID}" stroke-width="4"/>' + text(86, 46, '여름 책방', 22, 700, INK, 'middle')
        out += '</svg>'
    return svg(out)


def clock(odd):
    c = '<g transform="translate(300 222)">'
    if odd:
        for i in range(12):
            a = i * math.tau / 12 - math.pi / 2
            r = 150 if i != 10 else 96
            c += f'<circle cx="{r*math.cos(a):.0f}" cy="{r*math.sin(a):.0f}" r="{11+i*1.7:.0f}" fill="{LAMP if i==10 else MID}"/>'
        c += f'<path d="M0 0C-20-40-60-50-83-48" fill="none" stroke="{INK}" stroke-width="9" stroke-linecap="round"/><circle r="15" fill="{INK}"/>'
    else:
        c += f'<circle r="160" fill="#fff" stroke="{INK}" stroke-width="12"/>'
        for i in range(12):
            a = i * math.tau / 12
            c += f'<path d="M{138*math.cos(a):.0f} {138*math.sin(a):.0f}L{(116 if i%3==0 else 126)*math.cos(a):.0f} {(116 if i%3==0 else 126)*math.sin(a):.0f}" stroke="{INK}" stroke-width="8"/>'
        c += f'<path d="M0 0L-69-40" stroke="{INK}" stroke-width="14" stroke-linecap="round"/><path d="M0 0L88-50" stroke="{SEA}" stroke-width="9" stroke-linecap="round"/><circle r="12" fill="{INK}"/>'
    return svg(c + '</g>')


def site(old):
    if old:
        return svg('<rect x="110" y="24" width="380" height="402" fill="#fff" stroke="#999" stroke-width="2"/><defs><linearGradient id="og" x2="0" y2="1"><stop stop-color="#8fb4e3"/><stop offset="1" stop-color="#2d5b9c"/></linearGradient></defs>'
                   '<rect x="112" y="26" width="376" height="54" fill="url(#og)"/>' + text(126, 62, '동네 도서관 홈페이지', 22, 700, '#fff') +
                   ''.join(f'<rect x="{118+i*73}" y="88" width="68" height="24" rx="5" fill="#ddd" stroke="#888"/>' + text(152 + i * 73, 105, s, 13, 400, '#003', 'middle') for i, s in enumerate(('처음', '소개', '자료', '알림', '찾기'))) +
                   ''.join(f'<rect x="{120+(i%2)*186}" y="{126+(i//2)*142}" width="176" height="130" fill="#f7f7f7" stroke="#aaa"/><rect x="{121+(i%2)*186}" y="{127+(i//2)*142}" width="174" height="24" fill="#c9d8ec"/>' + text(128 + (i % 2) * 186, 144 + (i // 2) * 142, s, 14, 700, '#036') + ''.join(text(128 + (i % 2) * 186, 172 + (i // 2) * 142 + k * 20, '· 게시물 제목입니다', 13, 400, '#00c') for k in range(4)) for i, s in enumerate(('공지사항', '새로 온 책', '행사', '질문과 답'))), '#e4e4e4')
    return svg(f'<path d="M250 0H600V450H250Z" fill="{PALE}"/>' + ''.join(f'<rect x="{296+i*42}" y="{150+(i*37)%70}" width="36" height="{250-(i*37)%70}" fill="{c}"/>' for i, c in enumerate((SEA, INK, MID, SEA, LAMP, INK))) + f'<rect x="270" y="400" width="310" height="8" fill="{INK}"/>' +
               text(34, 118, '오늘', 44, 800) + text(34, 168, '들어온 책', 44, 800) + text(34, 222, '여섯 권', 26, 500, SEA) + f'<rect x="34" y="340" width="150" height="52" fill="{INK}"/>' + text(109, 375, '빌리기', 24, 700, '#fff', 'middle'), '#fff')


VAL = (('월', 42), ('화', 68), ('수', 35), ('목', 90), ('금', 57))


def chart(odd):
    out = ''
    if odd:
        for i, (d, v) in enumerate(VAL):
            r = 60 + i * 29
            a = v / 100 * math.tau * .94
            out += f'<path d="M300 {225-r}A{r} {r} 0 {int(a>math.pi)} 1 {300+r*math.sin(a):.1f} {225-r*math.cos(a):.1f}" fill="none" stroke="{(SEA,MID)[i%2]}" stroke-width="20"/>' + text(290, 232 - r, d, 20, 600, INK, 'end')
    else:
        for i, (d, v) in enumerate(VAL):
            x = 70 + i * 98
            out += f'<rect x="{x}" y="{350-v*3}" width="66" height="{v*3}" fill="{SEA if v==90 else MID}"/>' + text(x + 33, 338 - v * 3, v, 26, 700, INK, 'middle') + text(x + 33, 388, d, 26, 500, INK, 'middle')
        out += f'<path d="M50 351H550" stroke="{INK}" stroke-width="3"/>'
    return svg(out)


LOUD = ['#ff4fa0', '#27d13c', '#ff7a00', '#5b2be0', '#ffe600']
LADDER = ['#aae0df', '#59b1b9', '#0f6c7c', '#062d3c', '#ffffff']

# id, 이름, 증거 줄, 왼쪽 그림과 말, 오른쪽 그림과 말, 크게 적을 숫자, 숫자의 뜻, 규칙, 쓸 때, 쓰지 말 때, 까닭, 값, sit, con, 이어지는 카드
C = [
 ('t-one-in-middle', '하나면 가운데', 't1-center-single', lambda: svg(at(200, 225, 1.25, KETTLE)), '세로 삼분할선 16%', lambda: svg(at(300, 225, 1.25, KETTLE)), '가운데 64%', '64%', '셋 가운데 가운데 놓은 것을 고른 몫. 117명, 그림 24벌',
  '앞을 보는 물체가 하나면 중심을 화면 폭의 45~55%에 둔다.', '물건 하나를 보여 주는 표지, 앱 첫 그림, 아이콘', '옆을 보는 것, 둘 이상, 풍경. 반대쪽에 글을 넣을 이유가 있을 때', '어느 쪽으로도 기울 까닭이 없으면 가운데가 가장 편하게 읽힌다는 풀이가 있다. 왜 그런지는 확정되지 않았다.',
  {'구도': '중심 x 50%, 허용 45~55%(허용 폭은 우리 추정)'}, ['glance', 'stage'], ['image', 'one'], ['n-one-by-chroma', 'd1-pedestal']),
 ('t-look-room', '보는 쪽을 비운다', 't1-inward', lambda: svg(f'<g transform="translate(0 322)">{BRANCH}</g>' + at(420, 225, 1, BIRD)), '바라보는 앞이 막힘', lambda: svg(f'<g transform="translate(0 322)">{BRANCH}</g>' + at(186, 225, 1, BIRD)), '바라보는 앞이 열림', '31%', '오른쪽을 보는 대상을 직접 놓게 했을 때 평균 자리(왼쪽에서). 200명씩 두 실험',
  '오른쪽을 보면 중심을 왼쪽에서 28~38%, 왼쪽을 보면 62~72%에 둔다.', '옆모습 인물, 동물, 탈것, 캐릭터 배너', '정면을 보는 것. 떠나거나 막힌 느낌이 뜻일 때', '눈길이 갈 자리를 먼저 비워 두면 그림이 이어질 곳이 생긴다.',
  {'구도': '중심 x 28~38%(오른쪽을 볼 때), 앞쪽 빈자리가 뒤쪽의 1.5배 넘게'}, ['glance', 'stage'], ['image'], ['n-void-shape', 'm-edge-face']),
 ('t-breathing-edge', '가장자리에 붙이지 않는다', 't9-crop-margin', lambda: crop(236, 1.8), '여백 0.4%', lambda: crop(302, 1.4), '여백 20%', '1.7', '여백 1% 아래와 15~30%의 점수 차이(표준편차 단위). 구도 시험을 통과한 19명이 매긴 틀 30,445개를 다시 계산. 보통 사람 자료에서는 0.8',
  '주인공 끝에서 가장 가까운 변까지 10% 넘게, 되도록 15~30%를 비운다.', '사진 자르기, 카드 그림, 섬네일', '얼굴이나 음식을 일부러 잘라 꽉 채울 때(그 경우는 재지 않음)', '이번에 잰 것 가운데 가장 큰 차이다. 끝이 닿으면 잘못 잘린 것처럼 보인다는 것은 우리 풀이다.',
  {'구도': '주인공과 변 사이 15~30%, 아무리 좁아도 10%'}, ['glance', 'explore'], ['image'], ['n-void-shape']),
 ('t-plain-ratios', '황금비를 찾지 않는다', 't2-golden-rect', frames_golden, '특별한 봉우리 없음', frames_plain, '1:1이 1위, 한국은 4:3과 3:2도', '0곳', '10개 나라 가운데 황금비에서 좋아함이 솟은 나라. 조사 전체 4,835명',
  '비율은 내용이 정한다. 정할 것이 없으면 1:1, 4:3, 3:2에서 고른다.', '카드 틀, 그림 칸, 표지 크기를 정할 때', '황금비가 흉하다는 뜻이 아니다. 화면이나 인쇄 규격이 이미 있으면 그것을 따른다', '황금비가 특별하다는 말은 큰 조사에서 되풀이되지 않았다.',
  {'비율': '1:1, 4:3, 3:2'}, ['decide', 'explore'], ['image'], ['d2-six-unit-front']),
 ('t-round-things', '혼자 선 물건은 둥글게', 't2-curve-meta', lambda: svg(at(278, 190, 1, cup(True))), '각진 윤곽', lambda: svg(at(278, 190, 1, cup(False))), '둥근 윤곽', '6 : 4', '둥근 물건과 각진 물건을 짝지었을 때의 어림(물건 g=0.42를 옮긴 값). 연구 61개',
  '캐릭터, 물건, 아이콘은 뾰족한 끝을 둥글린다.', '아이콘, 제품 그림, 캐릭터의 윤곽', '방과 건물(차이 없음), 단추를 더 누르게 하려는 목적(큰 시험 셋에서 차이 없음), 디자인을 배운 사람', '물건에서는 되풀이됐지만 차이는 중간보다 작다. 화면 전체를 둥글게 할 근거는 아니다.',
  {'비율': '24px 아이콘에서 모서리 2~3px(우리 추정)'}, ['play', 'glance'], ['image'], ['m-cast-silhouette']),
 ('t-one-hue-ladder', '한 갈래 색으로 밝기 사다리', 't10-four-traits', lambda: waves(LOUD, '#00c8ff'), '센 색이 사방으로', lambda: waves(LADDER, '#e6f8f7'), '한 갈래, 밝기만 다르게', '52% : 6%', '네 구조를 다 갖춘 팔레트와 하나도 없는 팔레트가 상위 20%에 든 몫. 보통 사람 평가 10,624벌을 다시 계산',
  '가장 센 채도 C 0.13 이하, 색상은 105도 안, 이웃한 밝기 차이 0.04 이상, 밝은 차례로 잇는다.', '바탕과 그림의 기본 색, 처음 보는 여러 사람이 볼 화면', '아이 놀이처럼 신남이 뜻일 때, 색을 즐기는 사람(효과가 절반 아래), 주가 화면의 파랑과 빨강', '센 색과 먼 색을 섞을수록 낮았다. 보색이라서 얻는 점수는 없었다.',
  {'색짝': '#e6f8f7 62%, #aae0df 22%, #59b1b9 9%, #0f6c7c 3%, #062d3c 4%(넓이는 우리 추정)'}, ['read', 'report'], ['image', 'part'], ['k-one-hue-ridge', 'k-low-water']),
 ('t-three-panels', '점 목록 대신 칸 셋', 't11-slide-chunks', bullets, '매력 있다 14%', panels, '매력 있다 37%', '14% → 37%', '매력 있다고 답한 몫. 발표 자료를 자주 만드는 655명, 이해한 정도는 비슷',
  '글이 있는 장은 칸 셋으로 나누고 칸마다 한 가지만 적는다.', '혼자 읽는 보고 자료, 요약 장', '말로 하는 발표(이 실험은 혼자 읽음). 차례가 있는 이야기', '묶음이 눈에 먼저 보여 어디부터 볼지 고르기 쉽다는 풀이다.',
  {'비율': '칸 폭 22%, 사이 2%, 안쪽 여백 1.5%'}, ['read', 'report'], ['list', 'text'], ['b2-ledger-arrows']),
 ('t-know-at-once', '무엇인지 바로 아는 그림', 't6-figabs', abstract, '추상 37점', shore, '알아보는 그림 54점', '54 : 37', '100점 만점 평균. 그림 11,723점에 555명이 준 점수를 다시 계산',
  '첫 화면의 큰 그림은 3초 안에 무엇인지 말할 수 있어야 한다.', '표지, 첫 화면, 아이가 보는 화면', '무늬와 배경(재지 않음). 여섯에 하나는 추상을 더 좋아했다', '알아본 것에서 이야기가 시작된다는 풀이다. 색을 고치는 것보다 무엇을 그리느냐의 차이가 훨씬 컸다.',
  {'비율': '추상 무늬는 큰 그림 자리의 20% 아래(우리 추정)'}, ['stage', 'glance'], ['image'], ['o-one-shape-many', 'n-seam-dot']),
 ('t-one-finish', '얼굴은 한 가지 솜씨로', 't6-uncanny', lambda: face(True), '질감 있는 피부에 만화 눈', lambda: face(False), '모두 한 단계', '넷에 셋', '어긋난 얼굴이 보통 얼굴보다 낮은 점수를 받을 때(g=1.01을 옮긴 값). 연구 72편',
  '한 캐릭터 안에서 눈, 피부, 머리, 윤곽의 사실 정도를 맞춘다.', '사람 캐릭터, 아바타, 표정 그림', '무섭고 낯선 느낌이 뜻일 때', '사람답냐보다 부분끼리 어긋나느냐가 더 크게 갈랐다.',
  {'비율': '눈을 130% 넘게 키우면 피부는 두세 가지 단색으로(우리 추정)'}, ['play'], ['image'], ['m-face-window', 'm-family-kit']),
 ('t-title-air', '짧은 제목은 조이지 않는다', 't5-letterspacing-beauty', lambda: cover(-.08), '-0.08em 30%', lambda: cover(.08), '+0.08em 70%', '70%', '넓힌 쪽을 고른 몫. 일본 610명, 여섯 글자 책 제목',
  '4~8자 조용한 제목은 0, +0.04, +0.08em 세 벌을 만들어 견준다.', '책 표지, 조용한 첫 장', '본문, 12자 넘는 제목. 한글과 0em은 시험하지 않았다', '일본 글자 실험이다. 한글은 석스님께 여쭐 자리다.',
  {'비율': '자간 +0.04~0.08em'}, ['stage', 'read'], ['text'], ['d3-quote-fill']),
 ('t-burst-when-right', '맞혔을 때만 터뜨린다', 't12-juicy-middle', lambda: burst(True), '누를 때마다 터짐', lambda: burst(False), '맞힐 때만 터짐', '3,018명', '효과가 없는 쪽과 지나친 쪽이 모두 졌다. 효과를 맞혔을 때만 켜는 것은 다른 1,699명 실험',
  '보통 누름은 작게, 맞힘은 크게, 드문 큰 성공만 가장 크게.', '게임, 퀴즈, 학습 앱', '초등학생에게서 잰 값이 아니다. 금융처럼 차분해야 할 화면', '늘 터지면 잘한 것과 그냥 누른 것이 구별되지 않는다.',
  {'비율': '효과 0~3단, 한 번에 셋까지(우리 추정)'}, ['play'], ['process'], ['c3-forge-hitstop', 'm-hitstop-formula']),
 ('t-three-ways', '비슷한 셋 말고 다른 셋', 't7-one-person', lambda: trio(False), '조금씩만 다른 셋', lambda: trio(True), '서로 결이 다른 셋', '66%', '여러 사람의 평균이 한 사람의 고름을 맞힌 몫(그림). 찍어도 절반은 맞는다',
  '시안은 결이 다른 셋을 낸다. 답이 5~10개 모이면 그쪽으로 좁힌다.', '한 사람의 마음에 들어야 하는 모든 시안', '급히 고칠 것이 정해져 있을 때', '평균 1등 하나만 내면 셋에 한 번은 빗나간다. 다른 셋을 낼 때 더 맞는지는 직접 시험하지 않았다.',
  {'비율': '시안 3벌, 고르기 5~10번'}, ['decide'], ['compare'], ['b5-same-ruler']),
 ('t-want-or-wonder', '눌러 볼래와 가질래는 다르다', 't12-novelty-goal', lambda: clock(True), '더 알고 싶은 것', lambda: clock(False), '갖고 싶은 것', '두 물음', '4~7세 498명과 어른 659명 모두 알고 싶은 것은 낯선 것, 갖고 싶은 것은 익숙한 것을 골랐다',
  '눌러 보게 할 표지에는 낯선 것 하나를, 매일 쓸 화면에는 익숙한 꼴을 앞에 둔다.', '표지와 첫 화면을 나눠 정할 때, 시안을 여쭐 때', '초등 고학년은 이 자료에 없다', '왼쪽이 나쁘고 오른쪽이 좋은 짝이 아니다. 쓰임이 다르다.',
  {'구도': '낯선 것은 표지에 하나만(우리 추정)'}, ['glance', 'play'], ['image'], ['y-just-before', 'a1-answer-row']),
 ('t-not-dated', '낡아 보이는 것부터 없앤다', 't4-craft-old', lambda: site(True), '낡아 보임', lambda: site(False), '올해 만든 것 같음', '66%', '낡아 보이는 정도 하나로 설명된 예쁨 차이(상관 -.81, 물음에 따라 -.64~-.85). 웹 화면 1,506장',
  '꾸미기 전에 회색 테두리 상자, 흐린 그림, 어긋난 줄, 빈 칸을 0개로 만든다.', '이미 있는 화면을 고칠 때 맨 먼저', '낯설게 만들라는 뜻이 아니다. 한국 화면에서는 재지 않았다', '무엇이 낡아 보이게 하는지의 목록은 우리 추정이다. 이 두 화면은 여러 가지가 함께 다르다.',
  {'구도': '회색 테두리 상자 0개, 어긋난 줄 0개(우리 추정)'}, ['glance', 'explore'], ['list', 'image'], ['a2-axis-ledger']),
 ('t-known-chart', '늘 보던 차트부터', 't11-lay-designer', lambda: chart(True), '멋을 낸 차트(예)', lambda: chart(False), '막대 5.7점, 1위', '1위 : 11위', '막대의 매력 순위. 보통 사람 97명과 디자이너 44명이 차트 12가지를 매김',
  '막대에서 시작한다. 낯선 차트는 한 화면에 하나까지.', '처음 보는 사람에게 숫자를 보일 때', '전시나 표지처럼 멈춰 세우는 것이 일일 때', '만드는 사람이 심심하게 여긴 것이 보는 사람에게는 가장 매력 있었다. 왼쪽 고리 차트는 이 실험의 보기가 아니라 우리가 그린 예다.',
  {'비율': '막대 색 4가지 이하(우리 추정)'}, ['decide', 'report'], ['compare', 'rank'], ['b3-bars-on-table', 'a2-direct-label']),
]
SRC = {'t-one-in-middle': 1, 't-three-ways': 1, 't-three-panels': 1}  # 크게 적은 숫자가 나온 근거의 차례(없으면 첫째)
CSS = '''*{box-sizing:border-box;margin:0}body{font-family:Pretendard,"Apple SD Gothic Neo","Noto Sans KR",sans-serif;color:#0f2536;background:#fff;word-break:keep-all;-webkit-font-smoothing:antialiased}
svg{display:block;width:100%;height:auto}svg text{font-family:inherit}
@keyframes b{0%,8%{transform:scale(.4);opacity:0}16%{transform:scale(1);opacity:1}34%{transform:scale(1.15);opacity:0}100%{opacity:0}}@keyframes p{0%,8%{transform:scale(1)}11%{transform:scale(.88)}18%,100%{transform:scale(1)}}
.play .b{animation:b 3s var(--d) infinite}.play .p{animation:p 3s var(--d) infinite}@media(prefers-reduced-motion:reduce){.play .b,.play .p{animation:none}}'''


def load():
    return {r['id']: r for p in glob.glob(os.path.join(T, 'findings', '*.jsonl')) for r in map(json.loads, filter(str.strip, open(p, encoding='utf-8')))}


def main():
    R = load()
    for (i, name, ev, lf, lt, rf, rt, num, mean, rule, use, avoid, why, val, sit, con, els) in C:
        r = R[ev]
        s = dict(r['study'][SRC.get(i, 0)])
        if s['cite'].startswith('같은 연구'):
            s['cite'] = r['study'][0]['cite'].split('(')[0] + ', 공개 자료로 다시 계산'
        d = os.path.join(EL, i)
        os.makedirs(d, exist_ok=True)
        for e in els:
            if not any(os.path.exists(os.path.join(EL, '..', x)) for x in (f'elements/{e}/card.json', f'colors/{e}.json', f'frames/{e}/card.json')):
                raise SystemExit(f'{i}: 없는 카드 {e}')
        two = i == 't-want-or-wonder'
        html = f'''<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>{name}</title><style>{CSS}
main{{width:1366px;height:1024px;padding:56px 58px;display:grid;grid-template-rows:auto 1fr auto}}h1{{font-size:64px;font-weight:800;letter-spacing:-.03em;line-height:1.15}}h1+p{{font-size:26px;line-height:1.45;margin-top:12px;max-width:1120px}}
.pair{{display:grid;grid-template-columns:1fr 1fr;gap:20px;align-self:center}}figcaption{{font-size:26px;font-weight:500;padding-top:12px;color:#5d6972}}figure+figure figcaption,.two figcaption{{font-weight:800;color:#0f2536}}
footer{{display:grid;grid-template-columns:auto 1fr;gap:28px;align-items:center}}b{{font-size:70px;font-weight:800;letter-spacing:-.04em;line-height:1;white-space:nowrap}}footer p{{font-size:21px;line-height:1.5}}small{{font-size:17px;color:#5d6972}}</style>
<main class="play"><header><h1>{name}</h1><p>{rule}</p></header><div class="pair{' two' if two else ''}"><figure>{lf()}<figcaption>{lt}</figcaption></figure><figure>{rf()}<figcaption>{rt}</figcaption></figure></div>
<footer><b>{num}</b><p>{mean}<br><small>증거 {r["grade"]} · {s["cite"].split(":")[-1].strip()} · 그림은 견주려고 우리가 그린 예이며 실험에 쓴 그림이 아니다</small></p></footer></main></html>'''
        open(os.path.join(d, 'demo.html'), 'w', encoding='utf-8').write(html)
        read = [x['read'] for x in r['study']]
        v = {'구도': '해당 없음', '비율': '해당 없음', '색짝': '해당 없음', **val, '누가': f"{s['who']}", '얼마나': f'{num}. {mean}'}
        card = {'id': i, 'name': name, 'date': '2026-12-24', 'made': {'at': None, 'how': '우리가 만든 것'}, 'site': s['cite'], 'url': s['url'], 'art': '아름다움', 'field': 'all',
                'saw': r['claim'], 'why': why, 'use': use, 'avoid': avoid, 'sk': i, 'seen': any(x in ('전문', '자료 직접 계산') for x in read),
                'first': f'{lt} / {rt}', 'again': '', 'sit': sit, 'con': con, 'rule': rule, 'values': v,
                'liked': {'how': '실험' if '자료 직접 계산' not in read else '조사', 'n': s['n'], 'where': s['who'], 'url': s['url'], 'says': r['size_plain'], 'grade': r['grade']},
                'split': r['split'], 'evidence': [ev], 'els': els, 'measured': '숫자는 논문이나 공개 자료의 값. "우리 추정"이라고 적은 치수는 시험하지 않았다. ' + r['dont'],
                'demo': 'demo.html', 'make': 'teams/T/tools/cards.py', 'by': 'T팀', 'rebuild': None}
        json.dump(card, open(os.path.join(d, 'card.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(len(C), '장')


if __name__ == '__main__':
    main()
