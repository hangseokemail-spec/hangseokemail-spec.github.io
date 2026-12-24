#!/usr/bin/env python3
"""구글 글꼴에서 쓸 글자만 담긴 조각(woff2)을 받아 @font-face(base64)로 낸다. 공개 저장소에 넣을 견본용. 구글 글꼴은 모두 OFL/Apache.
 gf.py "Song Myung" 400 "쓸 글자들"      가변이면 100..900 / gf.py --local 파일.ttf 이름 굵기 "글자" (OFL임을 확인한 글꼴만)"""
import sys,re,base64,urllib.request,urllib.parse,io
UA={'User-Agent':'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/130 Safari/537.36'}
def g(u): return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=40).read()
a=sys.argv[1:]
if a[0]=='--local':
    from fontTools import subset
    from fontTools.ttLib import TTFont
    o=subset.Options();o.flavor='woff2';o.layout_features=['*']
    f=TTFont(a[1]);s=subset.Subsetter(o);s.populate(text=a[4]+' ');s.subset(f);f.flavor='woff2';b=io.BytesIO();f.save(b)
    print("@font-face{font-family:'%s';font-weight:%s;src:url(data:font/woff2;base64,%s) format('woff2')}"%(a[2],a[3],base64.b64encode(b.getvalue()).decode()));sys.exit()
fam,w,t=a[0],a[1],''.join(sorted(set(a[2]+' ')))
css=g('https://fonts.googleapis.com/css2?family=%s:wght@%s&text=%s'%(urllib.parse.quote_plus(fam),w,urllib.parse.quote(t))).decode()
print(re.sub(r'url\((https:[^)]+)\)',lambda m:'url(data:font/woff2;base64,%s)'%base64.b64encode(g(m[1])).decode(),css))
