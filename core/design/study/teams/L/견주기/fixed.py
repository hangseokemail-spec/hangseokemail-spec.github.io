"""fixed.py <벌/장> "<고친 것>"  : 마지막 진 판에 고친 것을 적고 첫 판부터 다시"""
import json,sys,os
S=os.environ['S'];J=S+'/judge/';s,w=sys.argv[1:]
R=[json.loads(x) for x in open(J+'견줌.jsonl')]
for r in reversed(R):
    if r['장']==s and r['결과'] in('짐','버팀'): r['고친것']=w;break
open(J+'견줌.jsonl','w').write(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in R))
st=json.load(open(J+'state.json'));z=st[s];z.update(이어버팀=0,쓴작품=[],고친횟수=z['고친횟수']+1);json.dump(st,open(J+'state.json','w'),ensure_ascii=False,indent=1)
