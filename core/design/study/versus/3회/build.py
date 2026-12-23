import json,base64,subprocess
v=json.load(open('/home/claude/hangseokemail-spec.github.io/regime/verdict.json'))
assert v['asof']=='2026-12-22' and v['n_alarm']==1 and [(q['id'],q['price'],q['days']) for q in v['flips']][:1]==[('bottom',7495.02,2)]
d=dict(chart=[[r[0],r[1],r[3]] for r in v['chart'] if r[0]>='2026-09-01'])
s=open('src.html',encoding='utf-8').read().replace('/*DATA*/',json.dumps(d,separators=(',',':')))
open('t.txt','w').write(''.join(sorted(set(s)))+'0123456789')
subprocess.run(['pyftsubset','/tmp/v2/npm/x-pretendard-1.3.9/package/dist/public/variable/PretendardVariable.ttf','--text-file=t.txt','--flavor=woff2','--output-file=f.woff2','--layout-features=*'],check=True)
s=s.replace('/*FONT*/',"@font-face{font-family:PV;font-weight:45 920;src:url(data:font/woff2;base64,"+base64.b64encode(open('f.woff2','rb').read()).decode()+")}")
open('index.html','w',encoding='utf-8').write(s)
