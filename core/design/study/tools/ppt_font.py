#!/usr/bin/env python3
"""pptx에 쓴 글꼴을 심는다(글꼴이 없는 컴퓨터에서도 같은 모양). python3 tools/ppt_font.py <넣을.pptx> <낼.pptx> [full]
기본은 쓴 글자만, full이면 자주 쓰는 한글 2,350자까지 넣어 다른 글로 고쳐도 모양이 유지된다.
글꼴 파일(ttf)은 PPT_TTF 폴더에서 읽는다. 처음 값은 프로젝트 파일 발표연구/글꼴(모두 무료 글꼴). pip install fonttools lxml"""
import sys, re, io, os, glob, struct, zipfile
from lxml import etree
from fontTools.ttLib import TTFont
from fontTools import subset
P = 'http://schemas.openxmlformats.org/presentationml/2006/main'; R = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'; A = 'http://schemas.openxmlformats.org/drawingml/2006/main'
def names(f):
    t = TTFont(f, lazy=True)['name']; return t.getDebugName(1), t.getDebugName(2)
FILES = {}
for f in glob.glob(os.environ.get('PPT_TTF', '/mnt/project-files/발표연구/글꼴') + '/*.ttf'):
    t = TTFont(f, lazy=True); e = [n.toUnicode() for n in t['name'].names if n.nameID == 1 and n.langID in (0, 0x409)]; s = [n.toUnicode() for n in t['name'].names if n.nameID == 2 and n.langID in (0, 0x409)]
    FILES[(e[0], s[0] == 'Bold')] = f
def ks():
    return ''.join(bytes([a, b]).decode('euc-kr') for a in range(0xB0, 0xC9) for b in range(0xA1, 0xFF))
def cut(f, text, fam, bold):
    o = subset.Options(); o.name_IDs = ['*']; o.notdef_outline = True; o.hinting = False; o.layout_features = ['kern', 'mark', 'mkmk', 'ccmp']; o.glyph_names = False
    t = subset.load_font(f, o); s = subset.Subsetter(o); s.populate(text=text); s.subset(t)
    n = t['name']; ver = n.getDebugName(5) or 'Version 1'; n.names = []
    ps = re.sub(r'\W', '', fam) + ('-Bold' if bold else '-Regular')
    # 3번(고유 이름)이 없으면 윈도우가 글꼴을 거절해 파워포인트가 맑은 고딕으로 그린다(12/24 노트북에서 확인)
    for i, v in ((1, fam), (2, 'Bold' if bold else 'Regular'), (3, ver + ';' + ps), (4, fam + (' Bold' if bold else '')), (5, ver), (6, re.sub(r'\W', '', fam) + ('-Bold' if bold else '-Regular'))):
        n.setName(v, i, 3, 1, 0x409)
    t['OS/2'].fsType = 0
    w = t['OS/2']; w.fsSelection = (w.fsSelection & ~0x61) | (0x20 if bold else 0x40); t['head'].macStyle = 1 if bold else 0
    if bold: w.usWeightClass = 700
    else: w.usWeightClass = 400
    b = io.BytesIO(); t.save(b); return b.getvalue()
def eot(d):
    t = TTFont(io.BytesIO(d)); o = t['OS/2']; n = t['name']; p = o.panose
    pan = bytes(getattr(p, k) for k in ('bFamilyType', 'bSerifStyle', 'bWeight', 'bProportion', 'bContrast', 'bStrokeVariation', 'bArmStyle', 'bLetterForm', 'bMidline', 'bXHeight'))
    adj = struct.unpack('>I', d[[struct.unpack('>I', d[12 + 16 * i + 8:12 + 16 * i + 12])[0] for i in range(struct.unpack('>H', d[4:6])[0]) if d[12 + 16 * i:16 + 16 * i] == b'head'][0] + 8:][:4])[0]
    body = struct.pack('<III', len(d), 0x00020001, 0) + pan + struct.pack('<BBIHH', 1, 0, o.usWeightClass, 0, 0x504C)
    body += struct.pack('<6I', o.ulUnicodeRange1, o.ulUnicodeRange2, o.ulUnicodeRange3, o.ulUnicodeRange4, getattr(o, 'ulCodePageRange1', 0), getattr(o, 'ulCodePageRange2', 0)) + struct.pack('<I', adj) + bytes(16) + b'\0\0'
    for i in (1, 2, 5, 4):
        v = (n.getDebugName(i) or '').encode('utf-16le'); body += struct.pack('<H', len(v)) + v + b'\0\0'
    body += struct.pack('<H', 0)     # RootString 없음
    return struct.pack('<I', 4 + len(body) + len(d)) + body + d
def embed(src, dst, full=False):
    z = zipfile.ZipFile(src); F = {n: z.read(n) for n in z.namelist()}
    if any(n.endswith('.fntdata') for n in F):      # 이미 심은 파일이면 먼저 걷어 낸다
        F = {n: b for n, b in F.items() if not n.endswith('.fntdata')}
        for n, pat in (('ppt/presentation.xml', rb'<p:embeddedFontLst.*?</p:embeddedFontLst>'), ('ppt/_rels/presentation.xml.rels', rb'<Relationship [^>]*relationships/font"[^>]*/>'), ('[Content_Types].xml', rb'<Default Extension="fntdata"[^>]*/>')): F[n] = re.sub(pat, b'', F[n], flags=re.S)
        F['ppt/presentation.xml'] = F['ppt/presentation.xml'].replace(b' saveSubsetFonts="1"', b'')
    use = {}
    for n, b in F.items():
        if not re.match(r'ppt/(slides/slide|charts/chart)\d+\.xml$', n): continue
        x = etree.fromstring(b)
        for r in x.iter('{%s}rPr' % A, '{%s}defRPr' % A):
            l = r.find('{%s}latin' % A)
            if l is None: continue
            q = r.getparent().find('{%s}t' % A); k = (l.get('typeface'), r.get('b') in ('1', 'true')); s = use.setdefault(k, set())
            if q is not None and q.text: s |= set(q.text)
            else: s |= set('0123456789.,%+-억년달월전째세계체데이터센건물산업교통') | set(''.join(x.xpath('//*[local-name()="v"]/text()')))
    base = ''.join(map(chr, range(32, 127))) + '·…“”‘’「」『』~°×÷→←↑↓℃㎡³²±–—'
    pres = etree.fromstring(F['ppt/presentation.xml']); rel = etree.fromstring(F['ppt/_rels/presentation.xml.rels']); L = etree.Element('{%s}embeddedFontLst' % P); k = 0; fam = {}
    for (name, bold), chars in sorted(use.items()):
        f = FILES.get((name, bold))
        if not f: print('  글꼴 파일 없음:', name, '굵게' if bold else '보통'); continue
        d = eot(cut(f, base + ''.join(chars) + (ks() if full else ''), name, bold)); k += 1; F[f'ppt/fonts/font{k}.fntdata'] = d
        etree.SubElement(rel, '{http://schemas.openxmlformats.org/package/2006/relationships}Relationship', Id=f'rIdF{k}', Type=R + '/font', Target=f'fonts/font{k}.fntdata'); fam.setdefault(name, {})['bold' if bold else 'regular'] = f'rIdF{k}'
    for name, v in fam.items():
        e = etree.SubElement(L, '{%s}embeddedFont' % P); etree.SubElement(e, '{%s}font' % P, typeface=name, pitchFamily='50', charset='-127')
        for q in ('regular', 'bold'):
            if q in v: etree.SubElement(e, '{%s}%s' % (P, q)).set('{%s}id' % R, v[q])
    pres.find('{%s}notesSz' % P).addnext(L); pres.set('embedTrueTypeFonts', '1'); pres.set('saveSubsetFonts', '1') if not full else None
    ct = etree.fromstring(F['[Content_Types].xml']); e = etree.Element('{http://schemas.openxmlformats.org/package/2006/content-types}Default', Extension='fntdata', ContentType='application/x-fontdata'); ct.insert(0, e)
    ser = lambda x: etree.tostring(x, xml_declaration=True, encoding='UTF-8', standalone=True)
    F['ppt/presentation.xml'], F['ppt/_rels/presentation.xml.rels'], F['[Content_Types].xml'] = ser(pres), ser(rel), ser(ct)
    with zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED) as o:
        for n in ['[Content_Types].xml'] + [n for n in F if n != '[Content_Types].xml']: o.writestr(n, F[n])
    print('  심음:', {n: list(v) for n, v in fam.items()}, os.path.getsize(dst) // 1024, 'KB')
if __name__ == '__main__': embed(sys.argv[1], sys.argv[2], len(sys.argv) > 3)
