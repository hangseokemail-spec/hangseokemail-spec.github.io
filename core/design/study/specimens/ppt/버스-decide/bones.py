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
    def __init__(s, colors, layouts, font='Pretendard', num=(900, 510), size=(960, 540), head=None, fixed=()):
        """head = 제목 글꼴(없으면 font). fixed = 모든 배치에 붙박는 작은 글 [(이름, x, y, w, h, pt, 글, 색)]"""
        p = s.p = Presentation(); p.slide_width, p.slide_height = E(size[0]), E(size[1])
        m = p.slide_master
        th = next(r.target_part for r in m.part.rels.values() if r.reltype.endswith('/theme'))
        x = th.blob.decode('utf8')
        x = re.sub(r'(<a:(?:major|minor)Font>\s*)<a:latin typeface="[^"]*"([^>]*)/>\s*<a:ea typeface="[^"]*"\s*/>',
                   rf'\1<a:latin typeface="{font}"/><a:ea typeface="{font}"/>', x)
        if head: x = re.sub(r'(<a:majorFont>\s*)<a:latin typeface="[^"]*"/>\s*<a:ea typeface="[^"]*"/>', rf'\1<a:latin typeface="{head}"/><a:ea typeface="{head}"/>', x)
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
            for k, (n, fx, fy, fw, fh, pt, words, c) in enumerate(fixed):
                l.shapes._spTree.append(parse_xml(f'''<p:sp {NS}><p:nvSpPr><p:cNvPr id="{91+k}" name="{n}"/><p:cNvSpPr txBox="1"/><p:nvPr userDrawn="1"/></p:nvSpPr><p:spPr><a:xfrm><a:off x="{E(fx)}" y="{E(fy)}"/><a:ext cx="{E(fw)}" cy="{E(fh)}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr><p:txBody><a:bodyPr lIns="0" tIns="0" rIns="0" bIns="0"/><a:lstStyle/><a:p><a:r><a:rPr lang="ko-KR" sz="{int(pt*100)}"><a:solidFill><a:schemeClr val="{c}"/></a:solidFill></a:rPr><a:t>{words}</a:t></a:r></a:p></p:txBody></p:sp>'''))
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


# ── 진짜 차트와 표 ──
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE as X, XL_LABEL_POSITION as LP, XL_TICK_LABEL_POSITION as TL, XL_TICK_MARK as TM
CN = 'xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart"'
def chart(z, name, kind, cats, series, x, y, w, h, lo, hi, gap=40, inner=None, words='', size=12, cat=True):
    """series = [(이름, 값들)]. inner = 그림 영역의 자리(틀에 대한 비율 x, y, w, h)"""
    d = CategoryChartData(); d.categories = cats
    for n, v in series: d.add_series(n, v)
    g = z.shapes.add_chart(kind, E(x), E(y), E(w), E(h), d); g.name = name; alt(g, words); c = g.chart
    c.has_legend = c.has_title = False; c.font.size = Pt(size); paint(c.font.color, 'ink')
    v, k = c.value_axis, c.category_axis
    v.minimum_scale, v.maximum_scale, v.visible, v.has_major_gridlines = lo, hi, False, False
    k.major_tick_mark, k.has_major_gridlines = TM.NONE, False; k.format.line.fill.background()
    if not cat: k.tick_label_position = TL.NONE
    if hasattr(c.plots[0], 'gap_width'): c.plots[0].gap_width = gap
    if inner:
        pa = c._chartSpace.chart.plotArea; old = pa.find(qn('c:layout'))
        if old is not None: pa.remove(old)
        pa.insert(0, parse_xml(f'<c:layout {CN}><c:manualLayout><c:layoutTarget val="inner"/><c:xMode val="edge"/><c:yMode val="edge"/>' + ''.join(f'<c:{t} val="{q}"/>' for t, q in zip('xywh', inner)) + '</c:manualLayout></c:layout>'))
    return c


def fillc(o, col): o.format.fill.solid(); paint(o.format.fill.fore_color, col)


def labels(ser, fmt, size, color, pos=None, bold=True):
    d = ser.data_labels; d.show_value, d.number_format, d.number_format_is_linked = True, fmt, False
    if pos is not None: d.position = pos
    d.font.size, d.font.bold = Pt(size), bold; paint(d.font.color, color)


def table(z, name, x, y, widths, heights, rows, size=11, rule='pale', aligns=None, words=''):
    """rows = 칸마다 글 또는 rich 내용. 바탕 없이 줄만 긋는다. heights = 줄 높이 목록"""
    g = z.shapes.add_table(len(rows), len(widths), E(x), E(y), E(sum(widths)), E(sum(heights))); g.name = name; alt(g, words); t = g.table
    tp = t._tbl.tblPr
    for k in ('firstRow', 'bandRow'): tp.set(k, '0')
    sid = tp.find(qn('a:tableStyleId')); sid.text = '{2D5ABB26-0587-4C30-8999-92F81FD0307C}'
    for i, w in enumerate(widths): t.columns[i].width = E(w)
    for i, h in enumerate(heights): t.rows[i].height = E(h)
    for i, r in enumerate(rows):
        for j, v in enumerate(r):
            c = t.cell(i, j); c.margin_left = E(0 if j == 0 else 6); c.margin_right = E(6); c.margin_top = c.margin_bottom = E(1); c.vertical_anchor = AN.MIDDLE
            if v is None: continue
            rich(c.text_frame, v if v != '' else ' ', size, 'ink', None, (aligns or [AL.LEFT] * len(widths))[j], 1.15)
            for side in ('T', 'B'):
                if side == 'T' and i: continue
                pc = c._tc.get_or_add_tcPr()
                pc.append(parse_xml(f'<a:ln{side} {NS} w="{9525 if side == "B" else 15875}"><a:solidFill><a:schemeClr val="{ {"pale": "bg2", "ink": "tx1"}["ink" if side == "T" else rule] }"/></a:solidFill></a:ln{side}>'))
    return t
