import json,base64,subprocess
H='/home/claude/hangseokemail-spec.github.io/'
v=json.load(open(H+'regime/verdict.json'));assert v['asof']=='2026-12-22'
d={'close':v['price']['close'],'chart':[r[:4] for r in v['chart'] if r[0]>='2026-04-09'],'sc':{s['id']:s['score'] for s in v['scores']}}
assert sum(d['sc'].values())==100
s=open('src.html',encoding='utf-8').read().replace('/*DATA*/',json.dumps(d,ensure_ascii=False,separators=(',',':')))
open('t.txt','w').write(''.join(sorted(set(s)))+'0123456789')
subprocess.run(['pyftsubset','/tmp/v2/npm/x-pretendard-1.3.9/package/dist/public/variable/PretendardVariable.ttf','--text-file=t.txt','--flavor=woff2','--output-file=f.woff2','--layout-features=*'],check=True)
s=s.replace('/*FONT*/',"@font-face{font-family:PV;font-weight:45 920;src:url(data:font/woff2;base64,"+base64.b64encode(open('f.woff2','rb').read()).decode()+")}")
open('index.html','w',encoding='utf-8').write(s);print(len(s),d['sc'],d['close'])
