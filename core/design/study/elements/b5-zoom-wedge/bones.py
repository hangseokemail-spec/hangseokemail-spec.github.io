# 편집되는 pptx의 뼈대: 마스터와 배치를 먼저 세우고, 장에서는 틀을 채우기만 한다. 단위는 pt, 판은 960x540.
# 테마 글꼴(라틴+한글), 테마 색, 한글 낱말 안 끊기, 뜻 있는 개체 이름, 대체 글, 발표자 노트, 모핑 전환까지 여기서 한다.
import copy, re
from lxml import etree
from pptx import Presentation
from pptx.util import Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_THEME_COLOR as TC
from pptx.enum.shapes import MSO_SHAPE as S, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN as AL, MSO_ANCHOR as AN
from pptx.oxml import parse_xml
from pptx.oxml.ns import qn
NS = ('xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"')
E = lambda v: int(v * 12700)
THEME = {'ink': TC.TEXT_1, 'bg': TC.BACKGROUND_1, 'soft': TC.TEXT_2, 'pale': TC.BACKGROUND_2,
         'a1': TC.ACCENT_1, 'a2': TC.ACCENT_2, 'a3': TC.ACCENT_3, 'a4': TC.ACCENT_4}


def ph_xml(i, name, typ, idx, x, y, w, h, sz, bold, prompt, color='tx1', anchor='t', align='l'):
    t = f'type="{typ}" ' if typ else ''
    return parse_xml(f'''<p:sp {NS}><p:nvSpPr><p:cNvPr id="{i}" name="{name}"/><p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr>
<p:nvPr><p:ph {t}{'' if typ == 'title' else f'idx="{idx}"'}/></p:nvPr></p:nvSpPr><p:spPr><a:xfrm><a:off x="{E(x)}" y="{E(y)}"/><a:ext cx="{E(w)}" cy="{E(h)}"/></a:xfrm></p:spPr>
<p:txBody><a:bodyPr lIns="0" tIns="0" rIns="0" bIns="0" anchor="{anchor}"><a:normAutofit/></a:bodyPr><a:lstStyle><a:lvl1pPr marL="0" indent="0" algn="{align}" eaLnBrk="0">
<a:lnSpc><a:spcPct val="{108000 if bold else 135000}"/></a:lnSpc><a:spcBef><a:spcPts val="0"/></a:spcBef><a:buNone/>
<a:defRPr sz="{int(sz*100)}" b="{int(bold)}"><a:solidFill><a:schemeClr val="{color}"/></a:solidFill></a:defRPr></a:lvl1pPr></a:lstStyle>
<a:p><a:r><a:rPr lang="ko-KR"/><a:t>{prompt}</a:t></a:r></a:p></p:txBody></p:sp>''')


class Deck:
    """layouts = {'배치 이름': [ph_xml 인자들…]}"""
    def __init__(s, colors, layouts, font='Pretendard', num=(900, 510)):
        p = s.p = Presentation(); p.slide_width, p.slide_height = E(960), E(540)
        m = p.slide_master
        th = next(r.target_part for r in m.part.rels.values() if r.reltype.endswith('/theme'))
        x = th.blob.decode('utf8')
        x = re.sub(r'(<a:(?:major|minor)Font>\s*)<a:latin typeface="[^"]*"([^>]*)/>\s*<a:ea typeface="[^"]*"\s*/>',
                   rf'\1<a:latin typeface="{font}"/><a:ea typeface="{font}"/>', x)
        x = re.sub(r'(<a:font script="Hang" typeface=")[^"]*', rf'\g<1>{font}', x)
        for k, v in colors.items():
            x = re.sub(rf'<a:{k}>.*?</a:{k}>', f'<a:{k}><a:srgbClr val="{v}"/></a:{k}>', x, flags=re.S)
        th._blob = x.encode('utf8')
        for el in m._element.xpath('.//p:titleStyle//a:lvl1pPr|.//p:bodyStyle/*'): el.set('eaLnBrk', '0')
        for sp in list(m.shapes):                       # 마스터에는 제목과 본문 틀만
            if sp.placeholder_format.type not in (1, 2): sp._element.getparent().remove(sp._element)
        for sp, box in zip(m.shapes, [(48, 34, 864, 76), (48, 130, 864, 340)]):
            sp.left, sp.top, sp.width, sp.height = map(E, box)
        t0 = next(a for v in layouts.values() for a in v if a[1] == 'title')     # 마스터 제목 = 첫 배치의 제목
        m.shapes[0].left, m.shapes[0].top, m.shapes[0].width, m.shapes[0].height = map(E, t0[3:7])
        bp = m.shapes[0]._element.txBody.find(qn('a:bodyPr'))
        for k in ('lIns', 'tIns', 'rIns', 'bIns'): bp.set(k, '0')
        bp.set('anchor', t0[11] if len(t0) > 11 else 't')
        for el in m._element.xpath('.//p:titleStyle/a:lvl1pPr'):
            el.set('algn', 'l'); r = el.find(qn('a:defRPr')); r.set('sz', str(int(t0[7] * 100))); r.set('b', str(int(t0[8])))
            ls = el.find(qn('a:lnSpc'))
            if ls is not None: ls[0].set('val', '108000')
        L = list(p.slide_layouts); keep = L[:len(layouts)]
        for l in L[len(layouts):]: p.slide_layouts.remove(l)
        s.L = {}
        for l, (name, phs) in zip(keep, layouts.items()):
            l._element.cSld.set('name', name); tree = l.shapes._spTree
            if 'type' in l._element.attrib: del l._element.attrib['type']
            for sp in list(l.shapes): tree.remove(sp._element)
            for i, a in enumerate(phs): tree.append(ph_xml(i + 2, *a))
            if num:
                b = l.shapes._spTree
                b.append(parse_xml(f'''<p:sp {NS}><p:nvSpPr><p:cNvPr id="90" name="쪽 번호"/><p:cNvSpPr txBox="1"/><p:nvPr userDrawn="1"/></p:nvSpPr><p:spPr><a:xfrm><a:off x="{E(num[0])}" y="{E(num[1])}"/><a:ext cx="{E(24)}" cy="{E(14)}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr><p:txBody><a:bodyPr lIns="0" tIns="0" rIns="0" bIns="0" wrap="none"/><a:lstStyle/><a:p><a:pPr algn="r"/><a:fld id="{{B6F15528-21DE-4FAA-801E-634DDDAF4B2B}}" type="slidenum"><a:rPr lang="ko-KR" sz="1000"><a:solidFill><a:schemeClr val="tx2"/></a:solidFill></a:rPr><a:t>1</a:t></a:fld></a:p></p:txBody></p:sp>'''))
            s.L[name] = l

    def slide(s, layout, fills, note='', bg=None):
        """fills = {틀 번호: 글 또는 문단 목록}. 채우지 않은 틀은 지운다('여기에 입력'이 남지 않게)."""
        z = s.p.slides.add_slide(s.L[layout])
        names = {q.placeholder_format.idx: q.name for q in s.L[layout].placeholders}
        for q in list(z.placeholders):
            i = q.placeholder_format.idx; q.name = names[i]
            if i in fills and fills[i] is not None: rich(q.text_frame, fills[i])
            elif i not in fills: q._element.getparent().remove(q._element)
        if note: z.notes_slide.notes_text_frame.text = note
        if bg: z.background.fill.solid(); z.background.fill.fore_color.theme_color = THEME[bg]
        return z

    def save(s, f): s.p.save(f)


def paint(c, col):
    if col in THEME: c.theme_color = THEME[col]
    else: c.rgb = RGBColor.from_string(col)


def rich(tf, content, size=None, color=None, bold=None, align=None, sp=None):
    """문단 = 글 또는 [(글, {color,size,bold,sup})…]"""
    ps = content if isinstance(content, list) and not (content and isinstance(content[0], tuple)) else [content]
    for i, para in enumerate(ps):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p._p.get_or_add_pPr().set('eaLnBrk', '0')
        if align: p.alignment = align
        if sp: p.line_spacing = sp
        for t, o in ([(para, {})] if isinstance(para, str) else para):
            for j, piece in enumerate(t.split('\n')):
                if j: p.add_line_break()
                if not piece: continue
                r = p.add_run(); r.text = piece; f = r.font; r._r.get_or_add_rPr().set('lang', 'ko-KR')
                sz, co, b = o.get('size', size), o.get('color', color), o.get('bold', bold)
                if sz: f.size = Pt(sz)
                if co: paint(f.color, co)
                if b is not None: f.bold = b
                if o.get('sup'): r._r.get_or_add_rPr().set('baseline', '30000')


def text(z, name, x, y, w, h, content, size=16, color='ink', bold=False, align=AL.LEFT, anchor=AN.TOP, sp=1.2, rot=0):
    b = z.shapes.add_textbox(E(x), E(y), E(w), E(h)); b.name = name; b.rotation = rot; tf = b.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0; tf.vertical_anchor = anchor
    rich(tf, content, size, color, bold, align, sp); return b


def shape(z, name, kind, x, y, w, h, fill=None, line=None, lw=1.0, label=None, size=14, color='ink', bold=False, alt=None, align=AL.CENTER):
    b = z.shapes.add_shape(kind, E(x), E(y), E(w), E(h)); return dress(b, name, fill, line, lw, label, size, color, bold, alt, align)


def dress(b, name, fill, line, lw=1.0, label=None, size=14, color='ink', bold=False, alt=None, align=AL.CENTER):
    b.name = name
    st = b._element.find(qn('p:style'))
    if st is not None: b._element.remove(st)            # 기본 그림자와 테두리 색을 물려받지 않게
    if fill: b.fill.solid(); paint(b.fill.fore_color, fill)
    else: b.fill.background()
    if line: paint(b.line.color, line); b.line.width = Pt(lw)
    else: b.line.fill.background()
    tf = b.text_frame; tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = E(3); tf.vertical_anchor = AN.MIDDLE; tf.word_wrap = True
    if label: rich(tf, label, size, color, bold, align, 1.1)
    if alt: b._element.xpath('.//p:cNvPr')[0].set('descr', alt)
    return b


def poly(z, name, pts, fill=None, line=None, lw=1.0, close=True, alt=None):
    fb = z.shapes.build_freeform(E(pts[0][0]), E(pts[0][1]), scale=1.0)
    fb.add_line_segments([(E(a), E(b)) for a, b in pts[1:]], close=close)
    return dress(fb.convert_to_shape(), name, fill, line, lw, alt=alt)


def line(z, name, x1, y1, x2, y2, color='ink', lw=1.25, arrow=False, dash=None, a=None, b=None, elbow=False):
    c = z.shapes.add_connector(MSO_CONNECTOR.ELBOW if elbow else MSO_CONNECTOR.STRAIGHT, E(x1), E(y1), E(x2), E(y2)); c.name = name
    st = c._element.find(qn('p:style'))
    if st is not None: c._element.remove(st)
    if a: c.begin_connect(*a)                            # 붙여 두면 상자를 옮길 때 선이 따라온다
    if b: c.end_connect(*b)
    paint(c.line.color, color); c.line.width = Pt(lw)
    ln = c.line._get_or_add_ln()
    if dash: ln.append(parse_xml(f'<a:prstDash {NS} val="{dash}"/>'))
    if arrow: ln.append(parse_xml(f'<a:tailEnd {NS} type="triangle" w="med" len="med"/>'))
    return c


def morph(z, ms=700, auto=None):
    adv = f' advClick="1" advTm="{auto}"' if auto else ''
    z._element.append(parse_xml(f'''<mc:AlternateContent {NS} xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006"><mc:Choice xmlns:p159="http://schemas.microsoft.com/office/powerpoint/2015/09/main" Requires="p159"><p:transition spd="slow"{adv} xmlns:p14="http://schemas.microsoft.com/office/powerpoint/2010/main" p14:dur="{ms}"><p159:morph option="byObject"/></p:transition></mc:Choice><mc:Fallback><p:transition spd="med"{adv}><p:fade/></p:transition></mc:Fallback></mc:AlternateContent>'''))


def alt(shape_, words): shape_._element.xpath('.//p:cNvPr')[0].set('descr', words)
