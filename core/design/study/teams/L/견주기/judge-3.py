#!/usr/bin/env python3
# 3회차판: 2회차 judge.py와 규칙은 같고 상대 목록(POOL)만 다르다. calib3.py와 tight.py는 이 파일을 judge.py라는 이름으로 두고 부른다
"""세 판 견주기. judge.py <판 이름> <벌/장> …   예: judge.py r1 신제품/1 회사소개/3
장 그림은 w/<벌>/p-<장>.jpg, 상 받은 작품은 aw/pool. 심판은 판마다 새 claude 셋(빈 폴더, 저장소 문서 없음), 좌우는 심판마다 무작위.
버팀: 유효표 가운데 우리 장을 고르거나 못 가른 표가 둘 이상. 본 적이 있어 알아본 표는 뺀다. 유효표가 둘 미만이면 무효(작품을 바꿔 다시)."""
import json,os,random,re,subprocess,sys,time,datetime as dt
from concurrent.futures import ThreadPoolExecutor as T
from PIL import Image,ImageDraw,ImageFont
S=os.environ['S'];J=S+'/judge';MODEL='claude-opus-5-6'
POOL={'1':['hip','jaz','soe','kin','cas_a'],'2':['cas_b','heg_num','sha','hea','bal'],'3':['pole','hea5','cas_b','ecl','mus'],'4':['cas_c','gos_toc','ir','hea4','tec']}
KIND={'1':'표지','2':'가장 센 사실을 보이는 장','3':'근거나 차트를 보이는 장','4':'정할 것이나 외울 것 하나를 전하는 장'}
ASK='''이 폴더의 그림 %s을 차례로 열어 봐라(Read). 그림마다 같은 종류의 발표 화면 둘이 왼쪽과 오른쪽에 있다. 만든 사람과 회사는 서로 다르고 내용도 다르다. 언어가 한국어인지 영어인지, 회사가 유명한지, 내용이 마음에 드는지는 따지지 않는다. 디자인만 본다: 첫눈에 붙잡는가, 전하려는 것이 바로 읽히는가, 짜임과 글자와 색과 그림의 솜씨가 높은가. 어느 쪽이 디자인상을 받을 만한지 엄하게 고른다. 가려진 자국이나 회색 테두리, 화질은 무시한다.
그림의 종류: %s
짝마다 하나씩, 다른 글 없이 JSON 배열만 답한다:
[{"짝":"파일 이름","나은쪽":"왼쪽|오른쪽|못 가름","까닭":"한 문장","진쪽에서_먼저_고칠_것":"구체적인 한 가지. 못 가름이면 왼쪽과 오른쪽 각각","알아본_작품":"전에 본 적이 있어 알아본 쪽과 이름. 화면에 적힌 이름을 읽은 것은 여기 적지 않는다. 없으면 빈칸"}]'''
F=ImageFont.truetype(os.path.expanduser('~/.fonts/Pretendard-Bold.otf'),30)
sf=J+'/state.json';st=json.load(open(sf)) if os.path.exists(sf) else {}
def run(rn,slides):
    pick={}
    for s in slides:
        z=st.setdefault(s,{'이어버팀':0,'쓴작품':[],'고친횟수':0,'판':0});p=POOL[s[-1]]
        left=[x for x in p if x not in z['쓴작품']] or [x for x in p if x!=z['쓴작품'][-1]];pick[s]=left[0]
    def one(k):
        d=f'{J}/{rn}/{k}';os.makedirs(d,exist_ok=True);m={};R=random.SystemRandom();o=list(slides);R.shuffle(o)
        for i,s in enumerate(o,1):
            v,n=s.split('/');a=Image.open(f'{S}/w/{v}/p-{n}.jpg').convert('RGB').resize((990,557),Image.LANCZOS);b=Image.open(f'{S}/aw/pool/{pick[s]}.jpg').resize((990,557),Image.LANCZOS)
            L=R.random()<.5;im=Image.new('RGB',(2000,610),'#777');dr=ImageDraw.Draw(im)
            for x,g,t in((0,a if L else b,'왼쪽'),(1010,b if L else a,'오른쪽')): im.paste(g,(x,46));dr.text((x+8,5),t,font=F,fill='white')
            im.save(f'{d}/{i}.jpg',quality=92);m[str(i)]=(s,'왼쪽' if L else '오른쪽')
        q=ASK%(', '.join(f'{i}.jpg' for i in range(1,len(o)+1)),', '.join(f'{i}.jpg {KIND[s[-1]]}' for i,s in enumerate(o,1)))
        for t in range(2):
            r=subprocess.run(['claude','-p',q,'--model',MODEL,'--setting-sources','project','--disable-slash-commands','--strict-mcp-config','--allowedTools','Read','--output-format','json'],cwd=d,stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=280)
            open(d+'/out.json','w').write(r.stdout)
            try: j=json.loads(r.stdout);A=json.loads(re.search(r'\[.*\]',j['result'],re.S)[0]);break
            except Exception as e: A=[];print('심판 실패',k,str(e)[:100],r.stdout[:200],r.stderr[:200])
        out={}
        for x in A:
            i=re.search(r'\d+',str(x['짝']))[0];s,me=m[i];w=x['나은쪽'].strip();out[s]=dict(표='못 가름' if '못' in w else '우리' if w==me else '상대',까닭=x['까닭'],고칠것=x['진쪽에서_먼저_고칠_것'],알아봄=x.get('알아본_작품',''),우리자리=me)
        return out
    with T(3) as p: V=list(p.map(one,[1,2,3]))
    log=open(J+'/견줌.jsonl','a')
    for s in slides:
        vs=[v[s] for v in V if s in v];ok=[v for v in vs if not v['알아봄'].strip()];good=sum(v['표']!='상대' for v in ok);z=st[s]
        res='무효' if len(ok)<2 else '버팀' if good>=2 else '짐'
        z['쓴작품'].append(pick[s]);z['판']+=1;z['이어버팀']=z['이어버팀']+1 if res=='버팀' else z['이어버팀'] if res=='무효' else 0
        rec=dict(단계='본선',at=dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).strftime('%Y-%m-%d %H:%M'),판=rn,장=s,상대=pick[s],결과=res,이어버팀=z['이어버팀'],고친횟수=z['고친횟수'],표=[v['표'] for v in vs],심판=vs,고친것=None)
        log.write(json.dumps(rec,ensure_ascii=False)+'\n');print(f"## {s} ↔ {pick[s]}: {res} {rec['표']} 이어 {z['이어버팀']}")
        for v in vs: print('  ',v['표'],'|',v['까닭'],'| 고칠 것:',v['고칠것'],('| 알아봄:'+v['알아봄']) if v['알아봄'] else '')
    json.dump(st,open(sf,'w'),ensure_ascii=False,indent=1)
if __name__=='__main__': run(sys.argv[1],sys.argv[2:])
