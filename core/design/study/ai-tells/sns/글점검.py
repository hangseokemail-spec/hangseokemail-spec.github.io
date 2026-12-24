"""한국어 블로그·안내 글에서 AI 글에 잦은 꼴을 짚는다. 근거는 자료.json, 뜻과 한계는 정의.md.
쓰는 법: python3 글점검.py 글.md [글2.txt …]
이 점수로 남의 글을 AI가 썼다고 판정하지 않는다. 사람 글도 스물에 하나는 셋 이상 걸린다."""
import re,sys
EMO='[\U0001F300-\U0001FAFF\u2600-\u27BF\u2B50]'
JA=[('줄 머리 점·줄표 목록',r'^ *[-•*·] ',3,'AI 82%, 사람 10%','항목이 셋이면 문장으로 잇는다'),
('줄 머리 번호',r'^ *(?:#+ *)?\d{1,2}[.)] ',2,'AI 72%, 사람 32%','차례가 있을 때만 단다'),
('줄 머리 이모지',r'^ *(?:#+ *)?'+EMO,2,'AI 44%, 사람 4%','뺀다'),
('콜론으로 여는 문장',r'[가-힣)][:：](?:\s|$)',2,'AI 33%, 사람 7%',"'주의: ~' 대신 '~는 조심하세요'처럼 문장으로 쓴다"),
('화살표',r'[→➡▶►]',1,'AI 31%, 사람 6%','낱말로 쓴다')]
SARAM=r'[ㅋㅎㅠㅜ]|[가-힣]~+|~+(?=[\s!?]|$)|\.\.+|…|\^\^|\^_|:\)|;;'
def check(b):
    b=re.sub(r' *\n *','\n',re.sub(r'[ \t]+',' ',re.sub(r'https?://\S+','',b))).replace('**','').strip()
    x=b[:1500];hit=[]
    for n,p,k,why,do in JA:
        m=[x.count('\n',0,q.start())+1 for q in re.finditer(p,x,re.M)]
        if len(m)>=k:hit.append((n,m,why,do))
    return hit,not re.search(SARAM,x,re.M)
if __name__=='__main__':
    if len(sys.argv)<2:sys.exit(__doc__)
    for f in sys.argv[1:]:
        h,flat=check(open(f,encoding='utf-8').read());s=len(h)+flat
        print(f'{f}: 여섯 가운데 {s} (블로그 글에서 셋 이상은 AI 120편 중 97편, 사람 800편 중 41편)')
        for n,m,why,do in h:print(f'  {n} {len(m)}곳, 줄 {", ".join(map(str,m[:6]))} | {why} | {do}')
        if flat:print('  말끝을 흐리거나 웃는 표시가 하나도 없음 | AI 69%, 사람 41% | 억지로 넣지 않는다. 다른 것과 겹칠 때만 본다')
