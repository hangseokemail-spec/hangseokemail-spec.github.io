"""글꼴에서 쓰는 글자만 잘라 견본에 넣는다(OFL 글꼴만).
쓰기: python3 embed-font.py <demo.html> <글꼴.ttf> <이름> [굵기]
견본의 '/*FONT:<이름>*/' 자리나, 이미 넣은 같은 이름의 @font-face를 새 것으로 바꾼다. 글을 고치면 다시 돌린다."""
import base64, io, re, sys
from fontTools import subset
from fontTools.ttLib import TTFont

path, ttf, name = sys.argv[1:4]
weight = sys.argv[4] if len(sys.argv) > 4 else 'normal'
src = open(path, encoding='utf-8').read()
bare = re.sub(r'url\(data:[^)]*\)|"data:[^"]*"', '', src)
chars = {ord(c) for c in bare if c > ' '} | {32, 160}
font = TTFont(ttf)
missing = [chr(c) for c in chars if c not in font.getBestCmap() and 0xAC00 <= c <= 0xD7A3]
if 'fvar' in font and weight.isdigit():
    from fontTools.varLib.instancer import instantiateVariableFont
    font = instantiateVariableFont(font, {'wght': int(weight)})
opt = subset.Options(flavor='woff2', layout_features=['kern', 'liga', 'palt', 'ccmp'])
s = subset.Subsetter(opt)
s.populate(unicodes=chars)
s.subset(font)
font.flavor = 'woff2'
buf = io.BytesIO()
font.save(buf)
face = (f"/*FONT:{name}*/@font-face{{font-family:'{name}';font-weight:{weight};"
        f"src:url(data:font/woff2;base64,{base64.b64encode(buf.getvalue()).decode()}) format('woff2')}}")
tag = re.escape(f'/*FONT:{name}*/')
new, n = re.subn(tag + r"(@font-face\{[^}]*\})?", lambda m: face, src, count=1)
if not n:
    sys.exit(f"'/*FONT:{name}*/' 자리가 없다")
open(path, 'w', encoding='utf-8').write(new)
print(f'{name}: 글자 {len(chars)}자, {len(buf.getvalue()) // 1024}KB', '없는 글자 ' + ''.join(missing) if missing else '')
