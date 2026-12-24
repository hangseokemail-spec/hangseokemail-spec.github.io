#!/usr/bin/env python3
"""표의 한 줄이 다음 장의 제목 줄이 되는 넘김. python3 make.py → demo.pptx"""
import copy, math, os, sys
from lxml import etree
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml import parse_xml
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt

여기 = os.path.dirname(os.path.abspath(__file__))
글꼴 = 'Pretendard'          # 없는 컴퓨터에서는 '맑은 고딕'으로 바꿔 다시 만든다
W, H = 13.333, 7.5
A = 'http://schemas.openxmlformats.org/drawingml/2006/main'
P = 'http://schemas.openxmlformats.org/presentationml/2006/main'
C = 'http://schemas.openxmlformats.org/drawingml/2006/chart'
I = lambda v: Emu(int(round(v * 914400)))
색 = lambda h: RGBColor.from_string(h.lstrip('#'))


# ── 새 자료: 16:9, 테마 글꼴, 쓰지 않는 배치 틀 빼기 ──
def 새자료():
    d = Presentation()
    d.slide_width, d.slide_height = I(W), I(H)
    ls = d.slide_layouts
    for l in [l for l in ls if l.name not in ('Title Only',)]:
        ls.remove(l)
    for 틀 in (d.slide_master, ls[0]):
        for s in list(틀.placeholders):
            t = s.placeholder_format.type
            if 'TITLE' in str(t):
                s.left, s.top, s.width, s.height = I(.7), I(.6), I(11.9), I(1.5)
            elif 'BODY' in str(t):
                s.left, s.top, s.width, s.height = I(.7), I(2.4), I(11.9), I(4.4)
            else:
                s._element.getparent().remove(s._element)
    for r in d.slide_master.part.rels.values():
        if r.reltype.endswith('/theme'):
            t = etree.fromstring(r.target_part.blob)
            for f in t.iter('{%s}majorFont' % A, '{%s}minorFont' % A):
                f.find('{%s}latin' % A).set('typeface', 글꼴)
                f.find('{%s}ea' % A).set('typeface', 글꼴)
            r.target_part._blob = etree.tostring(t, xml_declaration=True, encoding='UTF-8', standalone=True)
    return d


def 새장(d, 바탕):
    s = d.slides.add_slide(d.slide_layouts[0])
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = 색(바탕)
    return s


# ── 글. 줄 = [[(글, 크기, 색, 굵게)], …] ──
def 글짜기(tf, 줄들, 정렬='l', 자리='t', 줄높이=1.12):
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = {'t': MSO_ANCHOR.TOP, 'm': MSO_ANCHOR.MIDDLE, 'b': MSO_ANCHOR.BOTTOM}[자리]
    for i, 줄 in enumerate(줄들):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = {'l': PP_ALIGN.LEFT, 'r': PP_ALIGN.RIGHT, 'c': PP_ALIGN.CENTER}[정렬]
        p.line_spacing = 줄높이
        p.space_before = Pt(0)
        for 글, 크기, 물, 굵게 in 줄:
            r = p.add_run()
            r.text = 글
            f = r.font
            f.size, f.bold, f.name = Pt(크기), 굵게, 글꼴
            f.color.rgb = 색(물)
            rp = r._r.get_or_add_rPr()
            rp.set('lang', 'ko-KR')
            ea = etree.SubElement(rp, qn('a:ea'))
            ea.set('typeface', 글꼴)


def 글상자(s, 이름, x, y, w, h, 줄들, **k):
    b = s.shapes.add_textbox(I(x), I(y), I(w), I(h))
    b.name = 이름
    글짜기(b.text_frame, 줄들, **k)
    return b


def 제목(s, 이름, x, y, w, h, 줄들, **k):
    b = s.shapes.title
    b.name = 이름
    b.left, b.top, b.width, b.height = I(x), I(y), I(w), I(h)
    글짜기(b.text_frame, 줄들, **k)
    bp = b.text_frame._txBody.bodyPr
    for c in list(bp):
        bp.remove(c)
    etree.SubElement(bp, qn('a:noAutofit'))
    # 제목을 맨 앞으로(그리는 차례는 뒤에 만든 것이 위)
    t = b._element.getparent()
    t.remove(b._element)
    t.append(b._element)
    return b


def 네모(s, 이름, x, y, w, h, 물):
    r = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, I(x), I(y), I(w), I(h))
    r.name = 이름
    r.fill.solid()
    r.fill.fore_color.rgb = 색(물)
    r.line.fill.background()
    st = r._element.find(qn('p:style'))      # 기본 그림자와 테두리를 함께 뺀다
    if st is not None:
        r._element.remove(st)
    return r


# ── 그림. 점으로 짠 다각형 여러 개를 도형 하나(custGeom)로 넣는다 ──
def 타원(cx, cy, rx, ry, n=48, a0=0, a1=360):
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n)))
            for i in range(n + (0 if a1 - a0 == 360 else 1))]


def 고운(점, n=8):
    """점 사이를 매끄러운 곡선으로 채운다(캣멀롬)"""
    q, 끝 = [점[0]] + list(점) + [점[-1]], []
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i - 1:i + 3]
        for k in range(n):
            t = k / n
            끝.append(tuple(.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in (0, 1)))
    return 끝 + [점[-1]]


def 붓(점, 굵기):
    """점을 잇는 띠. 굵기는 숫자나 0~1을 받는 함수. 끝은 둥글다."""
    g = 굵기 if callable(굵기) else (lambda t: 굵기)
    n, 왼, 오른 = len(점), [], []
    for i, (x, y) in enumerate(점):
        a, b = 점[max(0, i - 1)], 점[min(n - 1, i + 1)]
        q = math.atan2(b[1] - a[1], b[0] - a[0])
        w = g(i / (n - 1)) / 2
        왼.append((x - w * math.sin(q), y + w * math.cos(q)))
        오른.append((x + w * math.sin(q), y - w * math.cos(q)))

    def 끝(p, q, w):
        return [(p[0] + w * math.cos(q + math.pi / 2 - math.pi * k / 8), p[1] + w * math.sin(q + math.pi / 2 - math.pi * k / 8)) for k in range(1, 8)]
    a = math.atan2(점[-1][1] - 점[-2][1], 점[-1][0] - 점[-2][0])
    b = math.atan2(점[0][1] - 점[1][1], 점[0][0] - 점[1][0])
    return 왼 + 끝(점[-1], a, g(1) / 2) + 오른[::-1] + 끝(점[0], b, g(0) / 2)


def 테(꼴들):
    X = [x for q in 꼴들 for x, _ in q]
    Y = [y for q in 꼴들 for _, y in q]
    return min(X), min(Y), max(X), max(Y)


def 다각형(s, 이름, 꼴들, 옮김, 물):
    """옮김 = (배율, dx, dy): 그림 좌표 → 인치"""
    k, dx, dy = 옮김
    x0, y0, x1, y1 = 테(꼴들)
    번짐 = 물 if isinstance(물, tuple) else None      # (위 색, 짙기, 아래 색, 짙기)
    r = 네모(s, 이름, x0 * k + dx, y0 * k + dy, (x1 - x0) * k, (y1 - y0) * k, 번짐[0] if 번짐 else 물)
    if 번짐:
        옛 = r._element.spPr.find(qn('a:solidFill'))
        옛.addprevious(parse_xml(f'<a:gradFill xmlns:a="{A}" rotWithShape="1"><a:gsLst>' + ''.join(
            f'<a:gs pos="{자리}"><a:srgbClr val="{c[1:]}"><a:alpha val="{a * 1000}"/></a:srgbClr></a:gs>' for 자리, c, a in ((0, *번짐[:2]), (100000, *번짐[2:])))
            + '</a:gsLst><a:lin ang="5400000" scaled="0"/></a:gradFill>'))
        옛.getparent().remove(옛)
    U = 100
    길 = ''
    for q in 꼴들:
        for i, (x, y) in enumerate(q):
            t = 'moveTo' if i == 0 else 'lnTo'
            길 += f'<a:{t}><a:pt x="{round((x-x0)*U)}" y="{round((y-y0)*U)}"/></a:{t}>'
        길 += '<a:close/>'
    g = parse_xml(f'<a:custGeom xmlns:a="{A}"><a:avLst/><a:gdLst/><a:ahLst/><a:cxnLst/><a:rect l="0" t="0" r="r" b="b"/>'
                  f'<a:pathLst><a:path w="{round((x1-x0)*U)}" h="{round((y1-y0)*U)}">{길}</a:path></a:pathLst></a:custGeom>')
    old = r._element.spPr.find(qn('a:prstGeom'))
    old.addprevious(g)
    old.getparent().remove(old)
    return r


def 맞춤(꼴들, x, y, w, h):
    """꼴들을 상자 안에 비율대로 가운데 놓는 옮김"""
    x0, y0, x1, y1 = 테(꼴들)
    k = min(w / (x1 - x0), h / (y1 - y0))
    return k, x + (w - (x1 - x0) * k) / 2 - x0 * k, y + (h - (y1 - y0) * k) / 2 - y0 * k


# ── 넘김과 움직임 ──
def 넘김(s, 모핑=None):
    """모핑 = 걸리는 시간(ms). 없으면 겹쳐 바뀜."""
    ns = f'xmlns:p="{P}" xmlns:p14="http://schemas.microsoft.com/office/powerpoint/2010/main"'
    mc = 'xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006"'
    if 모핑:
        x = (f'<mc:AlternateContent {mc}><mc:Choice xmlns:p159="http://schemas.microsoft.com/office/powerpoint/2015/09/main" Requires="p159">'
             f'<p:transition {ns} spd="slow" p14:dur="{모핑}"><p159:morph option="byObject"/></p:transition></mc:Choice>'
             f'<mc:Fallback><p:transition xmlns:p="{P}" spd="slow"><p:fade/></p:transition></mc:Fallback></mc:AlternateContent>')
    else:
        x = (f'<mc:AlternateContent {mc}><mc:Choice xmlns:p14="http://schemas.microsoft.com/office/powerpoint/2010/main" Requires="p14">'
             f'<p:transition xmlns:p="{P}" spd="med" p14:dur="500"><p:fade/></p:transition></mc:Choice>'
             f'<mc:Fallback><p:transition xmlns:p="{P}" spd="med"><p:fade/></p:transition></mc:Fallback></mc:AlternateContent>')
    e = s._element
    앞 = e.find(qn('p:clrMapOvr'))
    if 앞 is None:
        앞 = e.find(qn('p:cSld'))
    앞.addnext(etree.fromstring(x))


def 나타남(s, 차례):
    """차례 = [(도형, '누르면'|'이어서'|'함께', 'fade'|'왼쪽부터'|'아래부터', ms)]. 이어서는 앞의 것이 끝난 뒤 저절로, 함께는 앞의 것과 같이."""
    n = [2]

    def 새():
        n[0] += 1
        return n[0]
    꼴 = {'fade': (10, 0, 'fade'), '왼쪽부터': (22, 8, 'wipe(left)'), '아래부터': (22, 4, 'wipe(down)')}
    # 누름마다 한 묶음. 첫 묶음이 '이어서'면 장이 열리자마자 돈다
    묶음 = []
    for d in 차례:
        if d[1] == '누르면' or not 묶음:
            묶음.append([])
        묶음[-1].append(d)
    겉, 지음 = '', []
    for 무리 in 묶음:
        a = 새()
        속, 때, 앞 = '', 0, 0
        for 도형, 언제, 방식, ms in 무리:
            pid, sub, 거름 = 꼴[방식]
            b, c, e, f = 새(), 새(), 새(), 새()
            마디 = {'누르면': 'clickEffect', '이어서': 'afterEffect', '함께': 'withEffect'}[언제]
            if 언제 != '함께':
                때, 앞 = 때 + 앞, 0
            속 += (f'<p:par><p:cTn id="{b}" fill="hold"><p:stCondLst><p:cond delay="{때}"/></p:stCondLst><p:childTnLst>'
                  f'<p:par><p:cTn id="{c}" presetID="{pid}" presetClass="entr" presetSubtype="{sub}" fill="hold" grpId="0" nodeType="{마디}">'
                  f'<p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>'
                  f'<p:set><p:cBhvr><p:cTn id="{e}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>'
                  f'<p:tgtEl><p:spTgt spid="{도형.shape_id}"/></p:tgtEl><p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr>'
                  f'<p:to><p:strVal val="visible"/></p:to></p:set>'
                  f'<p:animEffect transition="in" filter="{거름}"><p:cBhvr><p:cTn id="{f}" dur="{ms}"/><p:tgtEl><p:spTgt spid="{도형.shape_id}"/></p:tgtEl></p:cBhvr></p:animEffect>'
                  f'</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par>')
            앞 = max(앞, ms)
            지음.append(도형)
        저절로 = '<p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond>' if 무리[0][1] == '이어서' else ''
        겉 += (f'<p:par><p:cTn id="{a}" fill="hold"><p:stCondLst><p:cond delay="indefinite"/>{저절로}</p:stCondLst>'
              f'<p:childTnLst>{속}</p:childTnLst></p:cTn></p:par>')
    bld = ''
    for d in 지음:
        if d.has_chart if hasattr(d, 'has_chart') else False:
            bld += f'<p:bldGraphic spid="{d.shape_id}" grpId="0"><p:bldAsOne/></p:bldGraphic>'
        else:
            bld += f'<p:bldP spid="{d.shape_id}" grpId="0"/>'
    x = (f'<p:timing xmlns:p="{P}"><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst>'
         f'<p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>{겉}</p:childTnLst></p:cTn>'
         f'<p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>'
         f'<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst></p:seq>'
         f'</p:childTnLst></p:cTn></p:par></p:tnLst><p:bldLst>{bld}</p:bldLst></p:timing>')
    s._element.append(etree.fromstring(x))


# ── 차트 손보기: 안쪽 그림 자리를 못 박아 막대 자리를 셈할 수 있게 ──
def 그림자리(ch, x, y, w, h):
    pa = ch._chartSpace.chart.plotArea
    for l in pa.findall(qn('c:layout')):
        pa.remove(l)
    pa.insert(0, parse_xml(
        f'<c:layout xmlns:c="{C}"><c:manualLayout><c:layoutTarget val="inner"/><c:xMode val="edge"/><c:yMode val="edge"/>'
        f'<c:x val="{x:.6f}"/><c:y val="{y:.6f}"/><c:w val="{w:.6f}"/><c:h val="{h:.6f}"/></c:manualLayout></c:layout>'))


def 글꼴넣기(font, 크기, 물, 굵게=False):
    font.size, font.bold, font.name = Pt(크기), 굵게, 글꼴
    font.color.rgb = 색(물)
    rp = font._rPr
    if rp.find(qn('a:ea')) is None:
        ea = parse_xml(f'<a:ea xmlns:a="{A}" typeface="{글꼴}"/>')
        rp.find(qn('a:latin')).addnext(ea)


# ── 스스로 검사: id 겹침, 가리키는 도형, 차례, 모핑 짝 ──
def 검사(길, 폭넘침=True):
    d, 탈 = Presentation(길), []
    차례 = ['cSld', 'clrMapOvr', 'transition', 'timing', 'extLst']
    앞이름 = set()
    for n, s in enumerate(d.slides, 1):
        ids = [e.get('id') for e in s._element.iter(qn('p:cNvPr'))]
        if len(ids) != len(set(ids)):
            탈.append(f'{n}장 도형 id 겹침')
        t = [e.get('id') for e in s._element.iter(qn('p:cTn'))]
        if len(t) != len(set(t)):
            탈.append(f'{n}장 시간 id 겹침')
        for e in s._element.iter(qn('p:spTgt'), qn('p:bldP'), qn('p:bldGraphic')):
            if e.get('spid') not in ids:
                탈.append(f'{n}장 없는 도형 {e.get("spid")}을 가리킴')
        k = [etree.QName(e).localname.replace('AlternateContent', 'transition') for e in s._element]
        if k != sorted(k, key=차례.index):
            탈.append(f'{n}장 차례 틀림 {k}')
        이름 = [x.name for x in s.shapes if x.name.startswith('!!')]
        if len(이름) != len(set(이름)):
            탈.append(f'{n}장 !!이름 겹침')
        if b'morph option' in etree.tostring(s._element):
            홀 = [x for x in 이름 if x not in 앞이름]
            if 홀 or not 이름:
                탈.append(f'{n}장 짝 없는 이름 {홀}')
        앞이름 = set(이름)
        for x in s.shapes:
            if x.has_text_frame:
                for p in x.text_frame.paragraphs:
                    for r in p.runs:
                        if r.font.size and r.font.size.pt < 24:
                            탈.append(f'{n}장 24pt보다 작은 글: {r.text}')
            if not x.name.startswith('!!그림') and (x.left < -9 or x.top < -9 or x.left + x.width > d.slide_width + 9 or x.top + x.height > d.slide_height + 9):
                탈.append(f'{n}장 밖으로 나감: {x.name}')
    print('검사:', '문제 0' if not 탈 else 탈, f'({len(d.slides)}장)')
    return 탈


# ── 내용. 고른 줄은 '고른'의 번호(0부터). 값은 (숫자, 단위) ──
묶음들 = [
    dict(그림='얼음', 바탕='#A9DCE8', 글='#07303D', 선='#6FB4C5', 줄='#FF6452', 줄글='#2A0705', 진한='#D22A18', 옅은='#3F8398',
         제목='얼음은 무엇에 가장 빨리 녹을까', 풀이='같은 얼음에 한 숟갈씩 뿌리고 잰 값 (지어낸 값)', 칸=['다 녹은 때', '5분 뒤 물', '가장 낮은 온도'],
         줄들=[('그냥', ('36', '분'), ('13', 'mL'), ('0', '도')), ('모래', ('33', '분'), ('14', 'mL'), ('0', '도')),
              ('소금', ('12', '분'), ('38', 'mL'), ('-6', '도')), ('설탕', ('24', '분'), ('19', 'mL'), ('-2', '도'))], 고른=2,
         말='그냥 둔 얼음보다 세 배 빨리 녹았다', 차트=('선', '녹은 물(mL), 지어낸 값', ['0분', '6분', '12분', '18분', '24분', '30분', '36분'],
              [('소금', [0, 44, 90, None, None, None, None]), ('그냥', [0, 15, 31, 47, 62, 77, 90])])),
    dict(그림='등', 바탕='#F7C6D3', 글='#3B0A1E', 선='#D98FA5', 줄='#3B0A1E', 줄글='#FFE9A6', 진한='#3B0A1E', 옅은='#DE8FA8', 끝색='#FFD54A',
         제목='달빛조명의 3분기', 풀이='지어낸 회사의 물건별 실적', 칸=['매출', '한 해 전보다', '이익률'],
         줄들=[('스탠드', ('31', '억'), ('+2', '억'), ('14', '%')), ('천장등', ('45', '억'), ('-3', '억'), ('9', '%')),
              ('손전등', ('12', '억'), ('+1', '억'), ('11', '%')), ('가로등', ('48', '억'), ('+16', '억'), ('21', '%'))], 고른=3,
         말='한 해 만에 매출이 절반 늘었다', 차트=('기둥', '가로등 매출(억 원)', ['작년 3분기', '4분기', '올해 1분기', '2분기', '3분기'], [('매출', [32, 35, 37, 42, 48])])),
    dict(그림='행성', 바탕='#111015', 글='#F3EDE2', 선='#4A4650', 줄='#F0A93C', 줄글='#231300', 진한='#F0A93C', 옅은='#7D7787',
         제목='가장 느리게 도는 행성은 어디일까', 풀이='미국 항공우주국 행성 자료표를 반올림한 값', 칸=['평균 온도', '스스로 한 바퀴', '해 둘레 한 바퀴'],
         줄들=[('수성', ('167', '도'), ('59', '일'), ('88', '일')), ('금성', ('464', '도'), ('243', '일'), ('225', '일')),
              ('지구', ('15', '도'), ('1', '일'), ('365', '일')), ('화성', ('-65', '도'), ('1', '일'), ('687', '일'))], 고른=1,
         말='한 번 도는 사이에 한 해가 지난다', 차트=('가로', '금성의 두 바퀴(일)', ['해 둘레 한 바퀴', '스스로 한 바퀴'], [('날', [225, 243])])),
]
# 짜임(인치)
표위기본, 머리키, 줄키 = 1.82, .62, 1.2
이름x, 값x, 왼, 오 = 2.5, [5.75, 8.2, 10.65], .7, 12.75
선자리, 선끝 = (.012, .27, .87, .7), 92           # 꺾은선의 안쪽 자리(차트 상자의 몇 할)와 세로 끝값
띠 = 2.75                                  # 다음 장에서 줄이 커진 높이


# ── 그림: 줄마다 하나. [(이름, 색, 꼴들)] 좌표는 100 안팎 ──
def 얼음(k, 물, 알=None):
    """k = 남은 크기 0~1, 물 = 웅덩이 반지름"""
    a, h, cx, y = 44 * k, 46 * k, 60, 88
    위, 옆 = [(cx, y - h - a), (cx + a, y - h - a / 2), (cx, y - h), (cx - a, y - h - a / 2)], None
    r = []
    if 물:
        r.append(('물', '#3C9FC0', [타원(60, 80, 물, 물 * .3)]))
    r += [('왼', '#D9F1F7', [[(cx - a, y - h - a / 2), (cx, y - h), (cx, y), (cx - a, y - a / 2)]]),
          ('오른', '#5FB3CE', [[(cx + a, y - h - a / 2), (cx, y - h), (cx, y), (cx + a, y - a / 2)]]), ('위', '#FFFFFF', [위])]
    r.append(('빛', '#F4FCFF', [붓([(cx - a * .8, y - h * .86 - a * .4 + a * .12), (cx - a * .8, y - h * .3 - a * .4)], a * .09), 붓([(cx - a * .58, y - h * .86 - a * .29 + a * .12), (cx - a * .58, y - h * .56 - a * .29)], a * .09)]))
    r.append(('그늘', '#3E97B6', [[(cx, y), (cx + a, y - a / 2), (cx + a, y - a / 2 - h * .16), (cx, y - h * .16)]]))
    if 알:
        r.append(('알', 알, [타원(cx + a * u, y - h - a / 2 + a * v, 2.3, 2.3, 12) for u, v in ((-.5, 0), (-.2, -.16), (.1, .1), (.42, -.04), (.12, -.3), (-.14, .26), (.62, .06))]))
    return r


def 원반(r, cx=0, cy=0, 띠들=()):
    """둥근 별 위에 가로 구름 띠(원 밖으로 나가지 않게 원에서 잘라 낸 꼴)"""
    꼴 = []
    for a, b, 휨 in 띠들:
        def 줄(v, 뒤=False):
            z = r * math.sqrt(max(0, 1 - v * v))
            q = [(cx - z + 2 * z * i / 40, cy + r * v + 휨 * r * math.sin(math.pi * i / 40 * 2) * (1 - (2 * i / 40 - 1) ** 2)) for i in range(41)]
            return q[::-1] if 뒤 else q
        옆 = lambda u, v, z: [(cx + z * r * math.sqrt(max(0, 1 - w * w)), cy + r * w) for w in [u + (v - u) * i / 12 for i in range(1, 12)]]
        꼴.append(줄(a) + 옆(a, b, 1) + 줄(b, True) + 옆(b, a, -1))
    return [타원(cx, cy, r, r, 96)], 꼴


def 줄그림(이름, i):
    if 이름 == '얼음':
        return [얼음(1, 0), 얼음(.97, 0, '#A9793F'), 얼음(.62, 58), 얼음(.85, 46, '#F2A7B5')][i]
    if 이름 == '행성':
        r = [4879, 12104, 12756, 6792][i] / 12756 * 60
        밑, 무늬 = [('#A79C92', '#877C74'), ('#FFE3A6', '#D98A22'), ('#3E8BD8', '#6FC07A'), ('#D9603B', '#A63F22')][i]
        띠들 = [[(-.35, -.2, .05), (.3, .5, .05)], [(-.72, -.5, .07), (-.22, .06, .1), (.34, .52, .08), (.74, .84, .05)],
              [(-.55, -.2, .16), (.2, .45, .18)], [(-.2, .12, .12)]][i]
        a, b = 원반(r, 60, 60, 띠들)
        점 = lambda *q: [타원(60 + r * x, 60 + r * y, r * w, r * h, 24) for x, y, w, h in q]
        땅 = lambda *q: [[(60 + r * x, 60 + r * y) for x, y in 고운(list(p) + [p[0]])] for p in q]
        if i == 0:   # 수성은 구덩이투성이. 구름 띠가 없다
            b = 점((-.45, -.4, .2, .18), (.2, -.62, .12, .1), (.42, -.12, .24, .22), (-.15, .1, .13, .12), (-.58, .3, .15, .14), (.08, .55, .22, .19), (.6, .45, .1, .1), (-.1, -.28, .08, .07))
        if i == 2:   # 지구는 대륙
            b = 땅([(-.72, -.45), (-.3, -.75), (.02, -.6), (-.14, -.35), (-.34, -.2), (-.3, -.02), (-.52, -.18)], [(-.3, .05), (-.02, .16), (.02, .34), (-.16, .56), (-.22, .82), (-.34, .5), (-.4, .22)], [(.4, -.5), (.72, -.4), (.86, -.05), (.76, .3), (.6, .5), (.5, .16), (.32, -.04), (.3, -.3)])
        if i == 3:   # 화성은 어두운 얼룩과 흰 극관
            b = 땅([(-.8, .05), (-.4, -.1), (0, .06), (.4, -.06), (.74, .12), (.4, .34), (.1, .24), (-.3, .4), (-.62, .3)])
            return [('행성', 밑, a), ('무늬', 무늬, b), ('극관', '#FFFFFF', 점((0, -.9, .3, .075), (0, .92, .22, .06)))]
        return [('행성', 밑, a), ('무늬', 무늬, b)]
    먹, 빛 = '#3B0A1E', '#FFD54A'
    if i == 0:
        return [('빛', 빛, [[(64, 44), (112, 44), (120, 98), (56, 98)]]), ('몸', 먹, [붓(고운([(34, 98), (26, 56), (46, 24), (82, 22)]), 5)]),
                ('갓', 먹, [[(76, 16), (100, 16), (116, 46), (60, 46)]]), ('받침', 먹, [[(12, 96), (56, 96), (56, 104), (12, 104)]])]
    if i == 1:
        return [('줄', 먹, [[(58, 4), (62, 4), (62, 44), (58, 44)]]), ('빛', 빛, [타원(60, 76, 15, 15)]),
                ('갓', 먹, [타원(60, 76, 44, 40, 40, 180, 360)])]
    if i == 2:
        return [('빛', 빛, [[(66, 40), (120, 18), (120, 98), (66, 76)]]), ('머리', 먹, [[(42, 46), (66, 36), (66, 80), (42, 70)]]),
                ('자루', 먹, [[(2, 47), (40, 47), (40, 69), (2, 69)]])]
    return 가로등(150)


def 가로등(키):
    """키 = 기둥 높이. 점의 수가 늘 같아 짧은 등이 긴 등으로 자란다"""
    y = 키
    기둥 = [(20, y - 8), (20, y - (y - 60) * .5), (20, 60), (21, 34), (32, 14), (54, 6), (76, 10), (86, 22)]
    갓 = [(76, 24), (96, 24)] + 타원(86, 50, 36, 26, 20, -70, 0) + 타원(86, 50, 36, 26, 20, 180, 250)
    return [('빛', ('#FFD54A', 100, '#FFD54A', 62), [[(56, 52), (116, 52), (134, y), (38, y)]]),
            ('기둥', '#C2456C', [붓(고운(기둥), lambda t: 8 - 2.2 * t)]),
            ('받침', '#C2456C', [[(12, y - 24), (28, y - 24), (31, y - 7), (36, y - 7), (36, y), (4, y), (4, y - 7), (9, y - 7)]]),
            ('전구', '#FFF6D6', [타원(86, 52, 17, 13, 24, 0, 180)]), ('갓', '#FF7FA3', [갓]), ('갓 테', '#FFD9E3', [[(49, 48), (123, 48), (123, 54), (49, 54)]])]


def 그림놓기(s, 부분들, 상자, 앞=''):
    온 = [q for _, _, qs in 부분들 for q in qs]
    z = 맞춤(온, *상자)
    return [다각형(s, f'{앞}{이름}', qs, z, 물) for 이름, 물, qs in 부분들]


def 칸글(값, 크기, 물):
    수, 단위 = 값
    return [[(수.replace('-', '−'), 크기, 물, True), (단위, round(크기 * .6), 물, True)]]


def 표장(d, b):
    s = 새장(d, b['바탕'])
    줄들, k = b['줄들'], b['고른']
    표위 = H - 머리키 - 줄키 * 4 if k == 3 else 표위기본      # 맨 아랫줄을 고르면 띠가 화면 바닥에 닿는다
    제목(s, '제목', 왼, .38, 12, .75, [[(b['제목'], 40, b['글'], True)]])
    글상자(s, '풀이', 왼, 1.13, 12, .5, [[(b['풀이'], 24, b['글'], False)]])
    x끝 = [왼] + 값x + [오]
    gf = s.shapes.add_table(5, 4, I(왼), I(표위), I(오 - 왼), I(머리키 + 줄키 * 4))
    gf.name = '표'
    t = gf.table
    tp = t._tbl.tblPr
    for a in ('bandRow',):
        tp.set(a, '0')
    tp.find(qn('a:tableStyleId')).text = '{2D5ABB26-0587-4C30-8999-92F81FD0307C}'   # 꾸밈 없는 표
    for j in range(4):
        t.columns[j].width = I(x끝[j + 1] - x끝[j])
    t.rows[0].height = I(머리키)
    for i in range(4):
        t.rows[i + 1].height = I(줄키)
    for i in range(5):
        for j in range(4):
            c = t.cell(i, j)
            if i == 0:
                글 = [[(b['칸'][j - 1] if j else '', 24, b['글'], False)]]
            else:
                # 고른 줄의 글은 표에도 그대로 있다. 바탕과 같은 색이라 띠가 떠난 자리에 헛것이 남지 않는다
                물 = b['바탕'] if i - 1 == k else b['글']
                글 = [[(줄들[i - 1][0], 40, 물, True)]] if j == 0 else 칸글(줄들[i - 1][j], 40, 물)
            글짜기(c.text_frame, 글, 줄높이=1.0)
            c.margin_left = I(이름x - 왼) if j == 0 else 0
            c.margin_right = c.margin_top = c.margin_bottom = 0
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            tc = c._tc.get_or_add_tcPr()
            선 = parse_xml(f'<a:lnB xmlns:a="{A}" w="19050"><a:solidFill><a:srgbClr val="{b["선"][1:]}"/></a:solidFill></a:lnB>') if i < 4 else None
            if 선 is not None:
                tc.insert(0, 선)
    y = lambda i: 표위 + 머리키 + 줄키 * i
    for i in range(4):
        if i != k:
            그림놓기(s, 줄그림(b['그림'], i), (왼 + .1, y(i) + .09, 1.25, 줄키 - .18), f'{줄들[i][0]} ')
    네모(s, '!!줄', 0, y(k), W, 줄키, b['줄'])
    그림놓기(s, 줄그림(b['그림'], k), (왼 + .1, y(k) + .06, 1.25, 줄키 - .12), '!!그림 ')
    글상자(s, '!!이름', 이름x, y(k), 3.0, 줄키, [[(줄들[k][0], 40, b['줄글'], True)]], 자리='m', 줄높이=1.0)
    for j in range(3):
        글상자(s, f'!!값{j + 1}', 값x[j], y(k), 2.4, 줄키, 칸글(줄들[k][j + 1], 40, b['줄글']), 자리='m', 줄높이=1.0)
    넘김(s)


def 차트넣기(s, b, x, y, w, h):
    꼴, 이름, 칸, 줄들 = b['차트']
    cd = CategoryChartData()
    cd.categories = [c + '\u00a0\u00a0' for c in 칸] if 꼴 == '가로' else 칸      # 이름과 막대 사이 틈
    for n, v in 줄들:
        cd.add_series(n, v)
    T = {'선': XL_CHART_TYPE.LINE, '기둥': XL_CHART_TYPE.COLUMN_CLUSTERED, '가로': XL_CHART_TYPE.BAR_CLUSTERED}[꼴]
    gf = s.shapes.add_chart(T, I(x), I(y), I(w), I(h), cd)
    gf.name = 이름
    ch = gf.chart
    ch.has_legend = ch.has_title = False
    ch.font.name = 글꼴
    va, ca = ch.value_axis, ch.category_axis
    va.visible = va.has_major_gridlines = ca.has_major_gridlines = False
    va.minimum_scale = 0
    글꼴넣기(ca.tick_labels.font, 24, b['글'])
    from pptx.enum.chart import XL_LABEL_POSITION as L, XL_TICK_MARK
    ca.major_tick_mark = XL_TICK_MARK.NONE
    ca.format.line.fill.solid()
    ca.format.line.fill.fore_color.rgb = 색(b['선'])
    pl = ch.plots[0]
    if 꼴 == '선':
        from pptx.enum.chart import XL_MARKER_STYLE, XL_TICK_LABEL_POSITION
        va.maximum_scale = 선끝
        ca.tick_label_position = XL_TICK_LABEL_POSITION.NONE      # 때는 끝점에 바로 적는다
        va._element.find(qn('c:crosses')).addnext(parse_xml(f'<c:crossBetween xmlns:c="{C}" val="midCat"/>'))      # 0분이 왼쪽 끝에서 시작
        ca.format.line.width = Pt(3)
        그림자리(ch, *선자리)
        for se, 물, 굵 in zip(pl.series, (b['진한'], b['옅은']), (16, 10)):
            se.smooth = False
            se.format.line.width = Pt(굵)
            se.format.line.color.rgb = 색(물)
            se.format.line._get_or_add_ln().set('cap', 'rnd')
            se.marker.style = XL_MARKER_STYLE.NONE
            값들 = [v for v in se.values if v is not None]
            점 = se.points[len(값들) - 1]
            점.marker.style, 점.marker.size = XL_MARKER_STYLE.CIRCLE, 굵 * 2
            점.marker.format.fill.solid()
            점.marker.format.fill.fore_color.rgb = 색('#FFFFFF')
            점.marker.format.line.width, 점.marker.format.line.color.rgb = Pt(7), 색(물)
            점.format.line.width, 점.format.line.color.rgb = Pt(굵), 색(물)
        return gf
    se = pl.series[0]
    pl.gap_width, pl.vary_by_categories = (38 if 꼴 == '기둥' else 28), False
    se.format.fill.solid()
    se.format.fill.fore_color.rgb = 색(b['옅은'])
    f = se.points[len(칸) - 1].format.fill
    f.solid()
    f.fore_color.rgb = 색(b.get('끝색', b['진한']))
    pl.has_data_labels = True
    dl = pl.data_labels
    dl.show_value = True
    if 꼴 == '가로':          # 막대와 숫자, 막대와 이름 사이를 띄운다
        dl.number_format, dl.number_format_is_linked = '"\u00a0\u00a0"0', False
    글꼴넣기(dl.font, 36, b['글'], True)
    dl.position = L.OUTSIDE_END
    dl._element.find(qn('c:txPr')).find(qn('a:bodyPr')).set('wrap', 'none')      # 숫자가 두 줄로 꺾이지 않게
    if 꼴 == '기둥':
        va.maximum_scale = 55
        ca.format.line.fill.background()
        그림자리(ch, 0, .02, 1, .8)
    else:
        va.maximum_scale = 290
        ca.format.line.fill.background()
        그림자리(ch, .27, .02, .73, .94)
    return gf


def 소금통(s):
    """뚜껑을 아래로 25도 비스듬히 기울인 유리 소금통과 떨어지는 알갱이"""
    q = math.radians(180 + 25)
    돌 = lambda P: [(x * math.cos(q) - y * math.sin(q), x * math.sin(q) + y * math.cos(q)) for x, y in P]
    몸 = 돌([(-24, 0), (24, 0), (31, 84)] + 타원(25, 84, 6, 8, 8, 0, 90) + 타원(-25, 84, 6, 8, 8, 90, 180) + [(-31, 84)])
    속 = 돌([(-20, 0), (20, 0), (26, 82), (22, 86), (-22, 86), (-26, 82)])
    def 아래만(P, 높):              # 기울여도 소금은 수평으로 고인다
        o = []
        for i in range(len(P)):
            a, c = P[i - 1], P[i]
            if (a[1] >= 높) != (c[1] >= 높):
                t = (높 - a[1]) / (c[1] - a[1])
                o.append((a[0] + (c[0] - a[0]) * t, 높))
            if c[1] >= 높:
                o.append(c)
        return o
    뚜껑 = 돌([(-27, 4), (-27, -10)] + 타원(0, -10, 27, 24, 24, 180, 360) + [(27, -10), (27, 4)])
    목 = 돌([(-29, -2), (29, -2), (29, 6), (-29, 6)])
    빛 = 돌([(-23, -10), (-18, -10)] + 타원(0, -10, 18, 18, 8, 180, 222) + 타원(0, -10, 23, 21, 8, 222, 180))
    구멍 = [돌(타원(x, y, 2.7, 2.2, 14)) for x, y in ((-13, -17), (0, -17), (13, -17), (-6.5, -25), (6.5, -25))]
    통 = [('유리', '#FFC2BA', [몸]), ('담긴 소금', '#FFFFFF', [아래만(속, -52)]), ('유리 그늘', '#F0A096', [돌([(-24, 6), (-19, 6), (-25, 84), (-31, 84)])]),
         ('유리 모서리', '#FFE4E0', [붓(돌([(9, 12), (12, 80)]), 2.2)]),
         ('뚜껑', '#2A0705', [뚜껑]), ('뚜껑 빛', '#8A3A33', [빛]), ('뚜껑 목', '#55170F', [목]), ('구멍', '#FFFFFF', 구멍)]
    r = 그림놓기(s, 통, (.45, .12, 2.3, 2.52), '소금 ')
    import random
    R, 알 = random.Random(7), []
    for i in range(30):              # 뚜껑에서 얼음까지, 내려갈수록 벌어진다
        t = i / 29
        x, y, c, w = 1.13 + .42 * t + R.uniform(-.2, .2) * (.8 + 1.5 * t), 2.72 + 2.12 * t, R.uniform(.035, .062), R.uniform(0, 1.5)
        알.append([(x + c * math.cos(w + math.pi / 2 * j), y + c * math.sin(w + math.pi / 2 * j)) for j in range(4)])
    r.append(다각형(s, '소금 알갱이', [[(x * 100, y * 100) for x, y in p] for p in 알], (.01, 0, 0), '#FFFFFF'))
    return r


def 줄장(d, b):
    s = 새장(d, b['바탕'])
    줄 = b['줄들'][b['고른']]
    네모(s, '!!줄', 0, 0, W, 띠, b['줄'])
    차 = (띠 + 1.62, H - 띠 - 1.62 - .22)                      # 차트의 위와 키
    땅 = 차[0] + 차[1] * .82                                   # 막대가 서는 바닥
    더, 머리 = [], []
    if b['그림'] == '등':       # 등에서 쏟아진 빛이 바닥을 따라가 마지막 막대로 오른다
        네모(s, '바닥 빛', 1.0, 땅 - .13, 오 - 1.0, .13, b['끝색'])      # 막대 뒤에 깔아 아래 글과 떨어뜨린다
        부분 = 가로등(330)
        온 = [q for _, _, qs in 부분 for q in qs]
        x0, y0, x1, y1 = 테(온)
        k = (땅 - .3) / (y1 - y0)
        for 이름, 물, qs in 부분:
            다각형(s, f'!!그림 {이름}', qs, (k, .28 - x0 * k, .3 - y0 * k), 물)
    else:
        그림놓기(s, 줄그림(b['그림'], b['고른']), {'얼음': (.2, 4.35, 2.8, 2.95), '행성': (-2.5, 2.0, 5.1, 5.1)}[b['그림']], '!!그림 ')
    if b['그림'] == '얼음':
        더 += 소금통(s)
    x0 = 3.15
    제목(s, '!!이름', x0, .95, 2.6, 1.4, [[(줄[0], 58, b['줄글'], True)]], 자리='b', 줄높이=1.0)
    for j in range(3):
        머리.append(글상자(s, f'칸{j + 1}', 값x[j], .5, 2.45, .5, [[(b['칸'][j], 24, b['줄글'], False)]]))
        글상자(s, f'!!값{j + 1}', 값x[j], .95, 2.55, 1.4, 칸글(줄[j + 1], 58, b['줄글']), 자리='b', 줄높이=1.0)
    말 = 글상자(s, '말', x0, 띠 + .38, 오 - x0, .8, [[(b['말'], 38, b['글'], True)]])
    풀 = 글상자(s, '차트 이름', x0, 띠 + 1.08, 오 - x0, .5, [[(b['차트'][1], 24, b['글'], False)]])
    gf = 차트넣기(s, b, x0, 차[0], 오 - x0, 차[1])
    끝 = []
    if b['차트'][0] == '선':        # 다 녹은 두 때를 띠 하나로 잇는다
        칸수, (때1, 때2) = len(b['차트'][2]) - 1, [max(i for i, v in enumerate(v) if v is not None) for _, v in b['차트'][3]]
        X = lambda i: x0 + (오 - x0) * (선자리[0] + 선자리[2] * i / 칸수)
        y = 차[0] + 차[1] * (선자리[1] + 선자리[3] * (1 - 90 / 선끝))
        글 = lambda i, n: b['차트'][3][n][0] + ' ' + b['차트'][2][i]
        끝 = [글상자(s, '끝점 1', X(때1) - 1.6, y - .93, 3.2, .7, [[(글(때1, 0), 36, b['진한'], True)]], 정렬='c', 자리='b', 줄높이=1.0),
             글상자(s, '끝점 2', 오 - 3.0, y - .93, 3.0, .7, [[(글(때2, 1), 36, b['글'], True)]], 정렬='r', 자리='b', 줄높이=1.0),
             네모(s, '차이 띠', X(때1) + .3, y - .06, X(때2) - X(때1) - .6, .12, b['줄'])]
        차트 = gf._element
        차트.getparent().append(차트)
    넘김(s, 1100)
    # 새로 생기는 글과 그림은 줄이 제자리에 앉은 뒤에 나온다. 넘어가는 동안 앞 장 글과 겹치지 않는다
    나타남(s, [(m, '함께' if i else '이어서', 'fade', 250) for i, m in enumerate(머리 + 더)] + [(말, '이어서', 'fade', 300), (풀, '함께', 'fade', 300), (gf, '이어서', '아래부터' if b['차트'][0] == '기둥' else '왼쪽부터', 700)] + [(m, '함께' if i else '이어서', '왼쪽부터' if m.name == '차이 띠' else 'fade', 400) for i, m in enumerate(끝)])


def 만들기(길):
    d = 새자료()
    for b in 묶음들:
        표장(d, b)
        줄장(d, b)
    d.core_properties.title = '표의 한 줄이 다음 장의 제목 줄이 되는 넘김'
    d.core_properties.author = ''
    d.save(길)


if __name__ == '__main__':
    길 = sys.argv[1] if len(sys.argv) > 1 else os.path.join(여기, 'demo.pptx')
    만들기(길)
    sys.exit(1 if 검사(길) else 0)
