import math
LONG='2027년도 1학년 통합과학 학생 참여형 수업 운영 계획서 부서별 의견 모아 정리하기'
def b(k,x,y,w,c=''):return f'<img class="b {c}" src="새/{k}.webp" style="left:{x:.1f}px;top:{y:.1f}px;width:{w}px" alt="">'
# 높이 비율(가로 1에 대한 세로)은 그림에서 읽음
import json;R=json.load(open('새/비율.json'))
def perch(k,cx,y,s,c=''):
    """s: 앞모습 폭을 기준으로 한 크기. y: 발이 닿는 줄"""
    w=s*R[k]['w'];h=w*R[k]['r'];return b(k,cx-w*R[k]['cx'],y-h*R[k]['foot'],round(w,1),c)
def sag(x,x0,x1,y,d):t=(x-x0)/(x1-x0);return y+d*4*t*(1-t)
def wire(x0,x1,y,d):return f'<path d="M{x0} {y}Q{(x0+x1)/2} {y+2*d} {x1} {y}"/>'
W=[(600,1440,178,9),(600,1440,274,9)]
sky=''
P=['left','front','left','slip','left','front','left','left','right','front','left','left']
P=['front','left','front','left','left','front','front','left','front','left','front','left']
for i in range(12):
    x=722+i*56.5;sky+=perch(P[i],x,sag(x,*W[0]),44)
for i in range(10):
    x=722+i*56.5;sky+=perch('sleep' if i else 'sleep',x,sag(x,*W[1]),44)
for x,y,s in((1214,76,46),(1282,64,42),(1346,52,38)):sky+=b('fly',x,y,s)
svg=f'<svg class="w" width="1440" height="330">{"".join(wire(*w) for w in W)}</svg>'
def st(k):
    I={'half':'<svg viewBox="0 0 14 12"><path d="M1.5 1h11v10h-11z" fill="#fff" stroke="currentColor"/><path d="M4 4.2h6M4 7h4" stroke="currentColor"/></svg>초안 있음','stuck':'<svg viewBox="0 0 12 12"><circle cx="6" cy="6" r="5.6" fill="currentColor"/><path d="M3 6h6" stroke="#fff" stroke-width="1.8"/></svg>막힘','q':'끝났는지 확인'}
    return f'<span class="st {k}">{I[k]}</span>' if k else ''
row=lambda a,n,k:f'<li><span class="w">{a}</span><span class="n">{n}</span>{st(k)}</li>'
T=[('16:30','활동비 마감','stuck'),('오늘',LONG,'half'),('오늘','협의회 장소 알리기',''),('오늘','수행평가 확인표 보내기',''),('오늘','실험실 사용 신청 확인','')]
L=[('2일 지남','기자재 점검표 내기','half'),('1일 지남','연수 이수증 올리기',''),('1일 지남','교구 구입 목록 확인','half'),('1일 지남','동아리 물품 영수증 붙이기',''),('1일 지남','실험실 열쇠 대장 고치기','')]
D=(('9','내일',11,'모집요강 달라진 점 정리, 실험실 안전 점검표',9),('10','목',8,'시상 내부결재',7),('11','금',6,'졸업식 좌석 명단',5),('다음 주','',7,'교구 정리 계획',6))
def day(d,s,n,t,m):
    k=['front','left','left','front','front'];o=''.join(perch(k[(i*2+n)%5],9+i*19.5,25,16.5) for i in range(n))
    return f'<div class="day"><b>{d}<small>{s}</small></b><div class="ln">{o}</div><em>{n}</em><p>{t}<small> 외 {m}개</small></p></div>'
import random;random.seed(5)
def flock(n):
    r=[];c=0
    cols=math.ceil(n/3)
    for i in range(n):
        x=4+(i//3)*7.4+(i%3)*2.2;y=4+(i%3)*7+random.random()*2.5
        r.append(f'M{x:.1f} {y:.1f}q1.3-1.8 2.6 0q1.3-1.8 2.6 0')
    return f'<svg width="{cols*7.4+8:.0f}" height="24"><path d="{"".join(r)}"/></svg>'
far=''.join(f'<div>{flock(n)}<span>{m} <b>{n}</b></span></div>' for m,n in(('12월 말',21),('1월',33),('2월',18),('3월부터',26)))
I=(('결재',2,1),('답하실 것',3,1),('이음톡',2,0),('공람',2,0),('파일',2,0),('신청',2,0))
E=(('날짜 없는 일',6),('희망할 때만 하는 일',12),('메모',2))
H=f'''<!doctype html><html lang="ko"><meta charset="utf-8"><title>다이어리 새와 전깃줄(지어낸 내용)</title><meta name="viewport" content="width=device-width"><style>@font-face{{font-family:Pretendard;src:url(font.woff2);font-weight:45 920}}</style><link rel="stylesheet" href="전깃줄-새.css"><body>
<header><b>2026년 12월 8일 화요일</b><span class="mv"><a>‹</a><a>오늘</a><a>›</a></span><span class="vw"><a class="on">오늘</a><a>한 주</a><a>달력</a></span><nav><a class="on">다이어리 <b>23</b></a><a>업무</a><a>맡기기</a><a>예산</a><a>설정</a></nav><span class="ck">10:40 확인 <a>새로 확인</a></span></header>
<section class="sky">{svg}{sky}<p class="cnt"><b>23</b>개 남음<small>26개 중 3개 끝냄</small></p><p class="done">끝냄 3<small>시간외 신청 양식, 협의회 날짜 답하기, 출장 결과 올리기</small></p><p class="lb" style="top:194px">오늘까지 13<small>한 마리는 지금 할 일을 물고 왔습니다</small></p><p class="lb" style="top:291px">기한 지난 일 10<small>졸고 있습니다. 급하지 않은 것은 날짜만 옮겨도 됩니다</small></p></section>
<section class="now"><div class="k"><b>지금 할 일</b><a>다른 일 먼저</a></div><div class="tt"><h2>서답형 채점기준 고치기</h2><p>오늘까지</p></div><dl><div><dt>보낸 곳</dt><dd>교무부</dd></div><div><dt>파일</dt><dd>채점기준 초안</dd></div><div><dt>메모</dt><dd>학년 협의회 뒤에 고치기</dd></div></dl><div class="act"><button class="g">파일 열기</button><button>끝냈음</button></div></section>{perch("slip",516,129,68,"big")}
<main><section class="c1"><h3>그다음 <small>모두 오늘까지</small><a>7개 더 보기</a></h3><ul>{"".join(row(*t) for t in T)}</ul></section>
<section class="c2"><h3>기한 지난 일 10<a>날짜 다시 잡기</a></h3><ul>{"".join(row(*t) for t in L)}</ul><p class="m"><a>5개 더 보기</a><a>이 가운데 2건은 끝났는지 확인</a></p></section>
<section class="c3"><h3>앞으로 <small>한 마리가 일 하나, 12~13일은 쉬는 날</small></h3>{"".join(day(*d) for d in D)}<div class="far"><b>그 뒤<small>98</small></b>{far}</div></section>
<section class="ft"><div><h3>남의 답을 기다리는 일 3</h3><p><b>예산 변경 요청</b>행정실, 3일째<a>2개 더</a></p></div><div><h3>온 것 13 <small>붉은 것은 석스님이 답하실 것</small></h3><p>{"".join(f'<span class="{"me" if m else ""}">{a} <b>{n}</b></span>' for a,n,m in I)}</p></div><div><h3>그 밖에</h3><p>{"".join(f"<span>{a} <b>{n}</b></span>" for a,n in E)}<span>바로 하기</span></p></div></section></main>
<footer>찾을 말이나 시킬 일<button>시키기</button></footer></body></html>'''
open('전깃줄-새.html','w').write(H)
