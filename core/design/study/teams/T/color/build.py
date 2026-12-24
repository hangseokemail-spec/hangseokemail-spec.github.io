#!/usr/bin/env python3
"""색 카드의 demo.html을 만든다. art/<이름>.js 하나가 그림 하나이고, 세 판은 색표(P)만 다르다.
  build.py            cards.json에 있는 카드 모두
  build.py taro …     그것만"""
import base64, json, os, re, subprocess, sys, urllib.parse
H = os.path.dirname(os.path.abspath(__file__)); EL = os.path.join(H, '..', '..', '..', 'elements')
CACHE = '/tmp/col/font'
AREA = json.load(open(os.path.join(H, 'area.json'))) if os.path.exists(os.path.join(H, 'area.json')) else {}  # shot.js가 잰 넓이


def font(fam, wt, chars):
    """쓴 글자만 담은 글꼴(구글 글꼴, OFL)."""
    os.makedirs(CACHE, exist_ok=True); key = os.path.join(CACHE, re.sub(r'\W', '', fam) + str(wt) + str(abs(hash(chars)) % 10**9))
    q = f'https://fonts.googleapis.com/css2?family={urllib.parse.quote(fam)}:wght@{wt}&text={urllib.parse.quote(chars)}'
    css = subprocess.run(['curl', '-sf', '-A', 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/130.0 Safari/537.36', q], capture_output=True, text=True, check=True).stdout
    b = subprocess.run(['curl', '-sf', re.search(r'url\((.*?)\)', css)[1]], capture_output=True, check=True).stdout
    return f'@font-face{{font-family:"{fam}";font-weight:{wt};src:url(data:font/woff2;base64,{base64.b64encode(b).decode()})}}'


CSS = '''*{box-sizing:border-box;margin:0}html,body{height:100%}body{font-family:Pretendard,"Apple SD Gothic Neo",sans-serif;background:#fff;color:#1b1d20;word-break:keep-all}
main{width:1366px;height:1024px;margin:auto;padding:24px 56px 22px;display:grid;gap:14px 26px;overflow:hidden}
canvas{display:block;width:100%;height:auto;cursor:pointer}figure{position:relative}figcaption{font-size:16px;line-height:1.35;padding-top:7px;font-weight:600}
.G{grid-template-columns:846px 1fr;grid-template-rows:932px 1fr}.L{padding:24px 50px 22px;grid-template-columns:868px 1fr;grid-template-rows:651px 1fr}.S{grid-template-columns:426px 370px 370px;justify-content:space-between;align-items:end;grid-template-rows:922px 1fr;padding:24px 74px 22px}
.side{display:flex;flex-direction:column;justify-content:space-between}.G .side canvas{width:384px}.L .side canvas{width:374px}
.W{grid-template-columns:372px 372px 1fr;grid-template-rows:705px 1fr;column-gap:20px}.W figure:first-child{grid-column:1/-1}
.bar{grid-column:1/-1;display:flex;min-height:0}.bar i{display:block;min-width:7px;font:600 15px/1.35 Pretendard,sans-serif;padding:12px 10px;overflow:hidden}.G .bar,.S .bar{height:32px;align-self:end}.G .bar i,.S .bar i{font-size:0;padding:0}
.W .bar{grid-column:auto;height:209px}'''
JS = '''
const C=[...document.querySelectorAll('canvas')],F=[...document.querySelectorAll('figcaption')],K=['main','a','b'];
let order=[0,1,2];
function show(){C.forEach((v,i)=>{const s=i?1.2:2;v.width=W*s;v.height=H*s;const c=v.getContext('2d');c.scale(s,s);draw(c,P[K[order[i]]]);});
 F.forEach((f,i)=>f.textContent=i||order[0]?CAP[order[i]]:'');
 document.querySelector('.bar').innerHTML=BAR[order[0]].map(([h,a])=>`<i style="background:${h};flex:${a} 0 0;color:${rgb(h).reduce((s,v,i)=>s+v*[.3,.59,.11][i],0)>140?'#1b1d20':'#fff'};${Math.min(...rgb(h))>225?'box-shadow:inset 0 0 0 1px #bbb':''}">${a>(document.querySelector('.W')?14:6)?h+'<br>'+Math.round(a)+'%':''}</i>`).join('');}
C.forEach((v,i)=>v.onclick=()=>{if(i){[order[0],order[i]]=[order[i],order[0]];show();}});
document.fonts.load('20px "x"').then(()=>Promise.all([...document.fonts].map(f=>f.load()))).then(()=>{show();document.body.dataset.ready=1;});
'''


def build(k, d):
    art = open(os.path.join(H, 'art', k + '.js'), encoding='utf-8').read()
    chars = ''.join(sorted(set(re.sub(r'\s', '', ''.join(re.findall(r"'([^'\n]*[가-힣][^'\n]*)'", art))) + '0123456789.,%+-~:')))
    ff = ''.join(font(f, w, chars) for f, w in d['fonts'])
    cls = d['shape']; cv = '<figure><canvas></canvas>%s</figure>'
    one = cv % '<figcaption hidden></figcaption>'; two = (cv % '<figcaption></figcaption>') * 2
    body = one + (two if cls in 'SW' else f'<div class="side">{two}</div>') + '<div class="bar"></div>'
    lib = open(os.path.join(H, 'lib.js'), encoding='utf-8').read()
    html = f'<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=1366"><title>{d["name"]}</title><style>{ff}{CSS}</style><main class="{cls}">{body}</main><script>{lib}{art}\nconst CAP={json.dumps(["본 판"] + d["cap"], ensure_ascii=False)},BAR={json.dumps(AREA.get(k, {}).get("area") or [[["#888", 1]]] * 3)};{JS}</script></html>'
    out = os.path.join(EL, 't-color-' + k); os.makedirs(out, exist_ok=True)
    open(os.path.join(out, 'demo.html'), 'w', encoding='utf-8').write(html)


if __name__ == '__main__':
    D = json.load(open(os.path.join(H, 'cards.json'), encoding='utf-8'))
    for k in sys.argv[1:] or D:
        build(k, D[k]); print(k)
