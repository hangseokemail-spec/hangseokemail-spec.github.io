#!/usr/bin/env python3
"""추억 영상 대본 검사 — 12/20 B. 쓰는 법: python3 check.py <답.md> <후보 joy|daily> <내보낼.json>
검사: n이 목록에 있음·중복 없음·q 45 이상·장면 24개 이상·sec 합 90초 이상·caption에 이름·호칭·연도·월 없음.
어긋난 장면은 빼고(하한을 지킬 때만) 내보내며, 무엇을 뺐는지 출력한다. 끝 코드 0=통과(빼고 통과 포함) 1=하한 못 지킴."""
import json,re,sys,pathlib
md,att,out=sys.argv[1:4]
here=pathlib.Path(__file__).resolve().parents[5]
items={i['n']:i for i in json.load(open(here/f'core/agents/tasks/att/20261220-album-script/{att}.json',encoding='utf-8'))['items']}
t=open(md,encoding='utf-8').read()
m=re.search(r'```json\s*(\{.*?\})\s*```',t,re.S) or re.search(r'(\{.*\})',t,re.S)
d=json.loads(m.group(1))
BAD=re.compile(r'첫째|둘째|엄마|아빠|딸|아들|\d{4}\s*년|\d{1,2}\s*월|20\d\d')
seen=set();keep=[];drop=[]
for s in d.get('shots',[]):
    n=s.get('n');why=[]
    if n not in items:why.append('목록에 없는 번호')
    elif items[n].get('q',0)<45:why.append('q 45 미만')
    if n in seen:why.append('중복')
    if BAD.search(str(s.get('caption',''))):why.append('caption 이름·호칭·날짜')
    (drop if why else keep).append((s,why))
    if not why:seen.add(n)
shots=[s for s,_ in keep];tot=sum(float(s.get('sec',0)) for s in shots)
for s,w in drop:print('뺌',s.get('n'),','.join(w))
print(f'장면 {len(shots)}개 · {tot:.1f}초 (원래 {len(d.get("shots",[]))}개)')
ok=len(shots)>=24 and tot>=90
if ok:
    d['shots']=shots;json.dump(d,open(out,'w',encoding='utf-8'),ensure_ascii=False,indent=1);print('통과 →',out)
else:print('하한 못 지킴(장면 24·90초) — 되물음 필요')
sys.exit(0 if ok else 1)
