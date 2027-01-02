LONG='2027년도 1학년 통합과학 학생 참여형 수업 운영 계획서 부서별 의견 모아 정리하기'
T='서답형 채점기준 고치기'
NAV=('다이어리','업무','맡기기','예산','설정')
nav=''.join(f'<a class="{"on" if i==0 else ""}">{n}{" <b>23</b>" if i==0 else ""}</a>' for i,n in enumerate(NAV))
view='<span class="view"><a class="on">오늘</a><a>한 주</a><a>달력</a></span>'
move='<span class="move"><a>‹</a><a>오늘</a><a>›</a></span>'
chk='<span class="chk">10:40 확인 <a>새로 확인</a></span>'
def st(k):
    I={'half':'<svg viewBox="0 0 12 12"><circle cx="6" cy="6" r="5" fill="none" stroke="currentColor" stroke-width="1.3"/><path d="M6 1a5 5 0 0 0 0 10z" fill="currentColor"/></svg>초안 있음','stuck':'<svg viewBox="0 0 12 12"><circle cx="6" cy="6" r="5.6" fill="currentColor"/><path d="M3 6h6" stroke="#fff" stroke-width="1.8"/></svg>막힘','q':'끝났는지 확인'}
    return f'<span class="st {k}">{I[k]}</span>' if k else ''
def info(s='',e=''):return f'<dl class="info">'+''.join(f'<div><dt>{a}</dt><dd>{b}</dd></div>' for a,b in(('보낸 곳','교무부'),('파일','채점기준 초안'),('메모','학년 협의회 뒤에 고치기')))+'</dl>'
DAYS=(('9','내일',11,'모집요강 달라진 점 정리, 실험실 안전 점검표',9),('10','목',8,'시상 내부결재',7),('11','금',6,'졸업식 좌석 명단',5),('다음 주','',7,'교구 정리 계획',6))
FAR=(('12월 말',21),('1월',33),('2월',18),('3월부터',26))
INB=(('결재',2,1),('답하실 것',3,1),('이음톡',2,0),('공람',2,0),('파일',2,0),('신청',2,0))
ETC=(('날짜 없는 일',6),('희망할 때만 하는 일',12),('메모',2))
DONE=('시간외 신청 양식','협의회 날짜 답하기','출장 결과 올리기')
inb=''.join(f'<a class="{"me" if m else ""}">{a}<b>{b}</b></a>' for a,b,m in INB)
def page(k,t,body):
    open(k+'.html','w').write(f'<!doctype html><html lang="ko"><meta charset="utf-8"><title>다이어리 {t}(지어낸 내용)</title><meta name="viewport" content="width=device-width"><link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css"><link rel="stylesheet" href="{k}.css"><body>{body}</body></html>')

pos=lambda h:(h-8)/10*100
scale='<div class="scale"><u></u>'+''.join(f'<i class="{"h" if q%6==0 else ""}" style="left:{q/60*100:.3f}%"></i>' for q in range(61))+''.join(f'<span style="left:{pos(h)}%">{h}</span>' for h in range(8,19))+f'<b class="at" style="left:{pos(10+40/60):.2f}%"><em>10:40</em></b><b class="due" style="left:{pos(16.5)}%"><em>16:30 활동비 마감</em></b></div>'
# 가 인쇄물
ticks='<div class="ticks">'+'<i class="d"></i>'*3+'<i class="t"></i>'*13+'<i class="p"></i>'*10+'</div>'
li=lambda a,n,k,c='':f'<li class="{c}"><i class="bx"></i><span class="w">{a}</span><span class="n">{n}</span>{st(k)}</li>'
rows=''.join(f'<tr><th>{d}<small>{s}</small></th><td class="c">{n}</td><td><span class="bar" style="width:{n*9}px"></span><p>{x.replace(", ","<br>")}<small> 외 {m}개</small></p></td></tr>' for d,s,n,x,m in DAYS)
far='<div class="far">'+''.join(f'<div style="flex:{n}"><i></i><b>{n}</b><span>{m}</span></div>' for m,n in FAR)+'</div>'
page('가-인쇄물','가 인쇄물',f'''<header><h1>학교 업무</h1><nav>{nav}</nav>{chk}</header>
<div class="date"><b>2026년 12월 8일 화요일</b>{move}{view}</div>{scale}
<main><section class="a"><h2>남은 일</h2><div class="num">23</div>{ticks}
<table class="sum"><tr class="d"><th>끝냄</th><td>3</td></tr><tr class="t"><th>오늘까지</th><td>13</td></tr><tr class="p"><th>기한 지난 일</th><td>10</td></tr></table>
<h3>오늘 끝낸 일</h3><ul class="done">{"".join(f"<li>{x}</li>" for x in DONE)}</ul>
<h3>그 밖에</h3><table class="etc">{"".join(f"<tr><th>{a}</th><td>{b}</td></tr>" for a,b in ETC)}<tr><th>바로 하기</th><td>›</td></tr></table></section>
<section class="b"><div class="now"><div class="k"><b>지금 할 일</b><a>다른 일 먼저</a></div><div class="tt"><h2>{T}</h2><p class="un">오늘까지</p></div>{info()}<div class="act"><button class="g">파일 열기</button><button>끝냈음</button></div></div>
<h3 class="hd">그다음 <small>모두 오늘까지</small><a>7개 더 보기</a></h3><ul class="ls">{li("16:30","활동비 마감","stuck")}{li("오늘",LONG,"half")}{li("오늘","협의회 장소 알리기","")}{li("오늘","수행평가 확인표 보내기","")}{li("오늘","실험실 사용 신청 확인","")}</ul>
<h3 class="hd">기한 지난 일 10 <small>급하지 않은 것은 날짜만 옮겨도 됩니다</small><a>날짜 다시 잡기</a></h3><ul class="ls">{li("2일 지남","기자재 점검표 내기","half")}{li("1일 지남","연수 이수증 올리기","")}<li class="m"><span class="w"></span><a>8개 더 보기</a><a>이 가운데 2건은 끝났는지 확인</a></li></ul></section>
<section class="c"><h3 class="hd">앞으로 <small>12~13일은 쉬는 날</small></h3><table class="day">{rows}</table>
<div class="fh"><b>그 뒤</b><span>98</span></div>{far}
<h3 class="hd">남의 답을 기다리는 일 3</h3><p class="wait"><b>예산 변경 요청</b> 행정실, 3일째<a>2개 더</a></p>
<h3 class="hd">온 것 13 <small>굵은 것은 석스님이 답하실 것</small></h3><div class="inb">{inb}</div></section></main>
<footer>찾을 말이나 시킬 일<button>시키기</button></footer>''')

# 나 빛과 재질
beads='<div class="beads">'+'<i class="d"></i>'*3+'<i class="t"></i>'*13+'<i class="p"></i>'*10+'</div>'
rows=''.join(f'<div class="day"><b>{d}<small>{s}</small></b><span class="rl" style="width:{n*11}px"></span><em>{n}</em><p>{x.split(", ")[0]}<small> 외 {n-1}개</small></p></div>' for d,s,n,x,m in DAYS)
far='<div class="far">'+''.join(f'<div style="flex:{n}"><i></i><span>{m} <b>{n}</b></span></div>' for m,n in FAR)+'</div>'
page('나-빛과재질','나 빛과 재질',f'''<i class="lt"></i><svg width="0" height="0"><filter id="g"><feTurbulence type="fractalNoise" baseFrequency=".85" numOctaves="2" seed="4"/><feColorMatrix values="0 0 0 0 .2  0 0 0 0 .2  0 0 0 0 .18  0 0 0 .9 -.38"/></filter></svg>
<header><h1>2026년 12월 8일 <span>화요일</span></h1>{move}{view}<nav>{nav}</nav>{chk}</header>{scale}
<main><section class="now"><i class="lt"></i><div class="k"><b>지금 할 일</b><a>다른 일 먼저</a></div><h2>{T}</h2><p class="un">오늘까지</p>{info()}<div class="act"><button class="g">파일 열기</button><button>끝냈음</button></div></section>
<section class="next"><h3>그다음 <small>모두 오늘까지</small></h3><div class="pl"><article><b>16:30까지</b><p>활동비 마감</p>{st("stuck")}</article><article class="w"><b>오늘까지</b><p>{LONG}</p>{st("half")}</article><article><b>오늘까지</b><p>협의회 장소 알리기</p></article><article class="more"><b>9개</b><p>더 보기</p></article></div></section>
<section class="past"><h3>기한 지난 일 10 <small>급하지 않은 것은 날짜만 옮겨도 됩니다</small><button>날짜 다시 잡기</button></h3><div class="r"><span>2일 지남</span><p>기자재 점검표 내기</p>{st("half")}</div><div class="r"><span>1일 지남</span><p>연수 이수증 올리기</p></div><div class="r m"><a>8개 더 보기</a><a>이 가운데 2건은 끝났는지 확인</a></div></section>
<aside><section class="cnt"><p class="big"><b>23</b>개 남음<small>26개 중 3개 끝냄</small></p>{beads}<div class="lg"><span style="flex:3">끝냄 3</span><span style="flex:13">오늘 13</span><span style="flex:10">기한 지난 일 10</span></div><p class="dn">{", ".join(DONE)}</p></section>
<section><h3>앞으로 <small>12~13일은 쉬는 날</small></h3>{rows}<div class="fh"><b>그 뒤<small>98</small></b>{far}</div></section>
<section><h3>남의 답을 기다리는 일 3</h3><p class="wait"><b>예산 변경 요청</b>행정실, 3일째<a>2개 더</a></p></section>
<section><h3>온 것 13 <small>짙은 것은 석스님이 답하실 것</small></h3><div class="inb">{inb}</div></section>
<section class="etc">{"".join(f"<span>{a}<b>{b}</b></span>" for a,b in ETC)}<span>바로 하기</span></section></aside></main>
<footer>찾을 말이나 시킬 일<button>시키기</button></footer><div class="grain"></div>''')

# 다 도구
TD=[('16:30','활동비 마감','stuck'),('',LONG,'half'),('','협의회 장소 알리기','')]+[('',x,'') for x in('수행평가 확인표 보내기','실험실 사용 신청 확인','교과서 주문 수량 회신','보충 수업 시간표 확인','학급 안내문 고치기','시약 폐기 목록 적기','강사 수당 서류 모으기','공개 수업 참관록 내기','과학실 청소 구역 나누기')]
PD=[(2,'기자재 점검표 내기','half'),(1,'연수 이수증 올리기',''),(1,'교구 구입 목록 확인','half'),(1,'협의록 서명 받기','q'),(1,'동아리 물품 영수증 붙이기',''),(1,'실험실 열쇠 대장 고치기',''),(1,'실험 예산 잔액 맞추기',''),(1,'보고서 표지 바꾸기','q'),(1,'자료집 인쇄 맡기기',''),(1,'교과실 비품 목록 내기','')]
assert len(TD)==12 and len(PD)==10
row=lambda a,n,k:f'<li><i class="bx"></i><span class="n">{n}</span>{st(k)}<span class="w">{a}</span></li>'
col=lambda n,c='':f'<div class="col" style="height:{n*11}px"></div>'
hist='<div class="hist">'+''.join(f'<div class="h {"o" if o else ""}"><b>{n or ""}</b>{col(n)}<span>{d}</span></div>' for n,d,o in((11,'9 내일',0),(8,'10 목',0),(6,'11 금',0),(0,'12~13<br>쉬는 날',1),(7,'다음 주',0)))+'</div>'
hist2='<div class="hist2">'+''.join(f'<div><span>{m}</span><i style="width:{n*7}px"></i><b>{n}</b></div>' for m,n in FAR)+'</div>'
page('다-도구','다 도구',f'''<header><h1>학교 업무</h1><nav>{nav}</nav><b>2026년 12월 8일 화요일</b>{move}{view}<div class="ask">찾을 말이나 시킬 일<button>시키기</button></div>{chk}</header>
<main><section class="now"><div class="l"><div class="k"><b>지금 할 일</b><a>다른 일 먼저</a></div><h2>{T}</h2>{info()}</div><div class="r"><p class="un">오늘까지</p><div class="act"><button>끝냈음</button><button class="g">파일 열기</button></div></div></section>
<section class="tb"><h3>오늘까지 <b>12</b><small>지금 할 일을 더하면 13</small></h3><ul>{"".join(row(a or "오늘",n,k) for a,n,k in TD)}</ul></section>
<section class="tb pt"><h3>기한 지난 일 <b>10</b><button>날짜 다시 잡기</button></h3><ul>{"".join(row(f"{a}일 지남",n,k) for a,n,k in PD)}</ul><div class="dn"><h3>오늘 끝낸 일 <b>3</b></h3><p>{", ".join(DONE)}</p></div></section>
<aside><section class="pr"><p><b>23</b>개 남음<small>26개 중 3개 끝냄</small></p><div class="sg"><i style="flex:3"></i><i style="flex:13"></i><i style="flex:10"></i></div><div class="lg"><span style="flex:3">끝냄 3</span><span style="flex:13">오늘 13</span><span style="flex:10">지난 일 10</span></div></section>
<section><h3>앞으로</h3>{hist}<ul class="up">{"".join(f"<li><b>{d if s!='내일' else '9'}</b><span>{x}</span></li>" for d,s,n,x,m in DAYS)}</ul></section>
<section><h3>그 뒤 <b>98</b></h3>{hist2}</section>
<section><h3>남의 답을 기다리는 일 <b>3</b></h3><p class="wait"><b>예산 변경 요청</b>행정실, 3일째<a>2개 더</a></p></section></aside></main><footer><h3>온 것 <b>13</b></h3><div class="inb">{inb}</div><h3>그 밖에</h3><div class="inb">{"".join(f"<a>{a}<b>{b}</b></a>" for a,b in ETC)}<a>바로 하기</a></div></footer>''')
