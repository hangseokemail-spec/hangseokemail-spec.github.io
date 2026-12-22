import json,os
H=os.path.dirname(os.path.abspath(__file__));d=json.load(open(H+'/../../../facts/버스.json'))
R=[dict(n=r['번호'],g=[r[k]['길'] if r[k] else None for k in('개편 전','개편 뒤')],h=[r[k]['배차(분)'] if r[k] else None for k in('개편 전','개편 뒤')]) for r in d['노선']]
D=dict(s=[dict(n=p['이름'],x=p['x'],y=p['y']) for p in d['정류장']],r=R)
Y=dict(y=[dict(h=z['해'],c=z['차이 누적'],a=z['그대로']['적자'],b=z['개편']['적자']) for z in d['예산(억 원)']['해마다']])
for n,v in(('decide',Y),('persuade',D),('stage',D)):
    t=open(f'{H}/{n}.html').read().replace('__D__','('+json.dumps(v,ensure_ascii=False,separators=(',',':'))+')')
    open(f'{H}/../버스-{n}/index.html','w').write(t)
