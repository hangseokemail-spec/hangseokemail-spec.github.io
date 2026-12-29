import re
W='수';A='../'
def head(on,title='2026년 12월 화요일',n=23):
    v=''.join(f'<span class="{"on" if k==on else ""}">{k}</span>' for k in('오늘','한 주','달력'))
    return f'''<!doctype html><html lang="ko"><meta charset="utf-8"><title>다이어리 {on}(지어낸 내용)</title><meta name="viewport" content="width=device-width">
<style>@font-face{{font-family:Pretendard;src:url(../font.woff2);font-weight:45 920}}</style><link rel="stylesheet" href="../style.css"><link rel="stylesheet" href="day.css">
<body><nav class="side"><h1>학교<br>업무</h1><a class="tab on" style="top:104px">다이어리<b>{n}</b></a><a class="tab" style="top:158px">업무</a><a class="tab" style="top:212px">맡기기</a><a class="tab" style="top:266px">예산</a><a class="tab" style="top:320px">설정</a>
<img class="thing" src="../fern.webp" style="left:4px;top:404px;width:122px;transform:rotate(-8deg)" alt=""><img class="thing" src="../pencils.webp" style="left:50px;top:610px;height:128px;transform:rotate(17deg)" alt=""></nav>
<main class="book"><div class="sky"><i class="cloud"></i><i class="sun"></i><i class="hill"></i><i class="haze"></i></div><div class="date">8</div>
<div class="pill" style="left:126px;padding:0 18px;font-size:17px;font-weight:700">{title}</div><div class="pill" style="left:452px;padding:0 4px"><span class="ar">‹</span><span style="padding:0 4px">오늘</span><span class="ar">›</span></div>
<div class="pill" style="left:712px;padding:0 4px">{v}</div><div class="pill" style="right:20px;padding:0 4px 0 18px;font-weight:600;font-size:14px">10:40 확인<span style="background:#f4e9d8;margin-left:12px;font-weight:700">새로 확인</span></div>'''
foot='</main><div class="ask">찾을 말이나 시킬 일<button>시키기</button></div><script>const q=new URLSearchParams(location.search);if(q.get("light"))document.documentElement.dataset.light=q.get("light");if(q.get("blur"))document.body.style.filter="blur("+q.get("blur")+"px) "+(q.get("gray")?"grayscale(1)":"")</script></body></html>'
WD={'':'시작 전','half':'초안 있음','dots':'답 기다림','stuck':'막힘','chk':'끝냄'}
def st(k,w=None):return '<span></span>' if k=='' else f'<span class="st"><i class="m {k}"></i>{w or WD[k]}</span>'
coil='<div class="coil">'+''.join(f'<i style="top:{y}px"></i>' for y in range(22,630,56))+'</div>'
LONG='2027년도 1학년 통합과학 학생 참여형 수업 운영 계획서 부서별 의견 모아 정리하기'
def now(h,title,until,left,third='결재 올렸음',alt='다른 일 먼저',cls='',k='지금 할 일',to='교과협의회에 보내기',info=(),steps=(('chk','협의록 결재'),('cur','지급 계획 결재'),('','품의'),('','지급')),btn='파일 열기'):
    lg=len(title)>14
    s='<em></em>'.join(f'<span class="{"cur" if a=="cur" else ""}"><i class="m {a if a!="cur" else "at"}"></i>{b}</span>' for a,b in steps)
    row=f'<div class="steps">{s}</div>' if steps else '<div class="info">'+''.join(f'<span><small>{a}</small>{b}</span>' for a,b in info)+'</div>'
    third=f'<button class="s">{third}</button>' if third else ''
    until=until or '<i class="sp"></i>'
    return f'<section class="z now {"long" if lg else ""} {cls}" style="top:86px;height:{h}px"><div class="k">{k}<button class="alt">{alt}</button></div><h2>{title}</h2><div class="left">{until}<b>{left}</b></div>{row}<div class="act"><button class="g">{btn}</button><button class="s">끝냈음</button>{third}</div></section>'
def slot(y,t,n,k,h=50,x=24,z=3):
    if not t:return f'<div class="z sl nt" style="left:{x}px;width:{672-2*x}px;top:{y}px;height:{h}px;z-index:{z}"><h3 class="{"lg" if len(n)>24 else ""}">{n}</h3>{st(k)}</div>'
    return f'<div class="z sl" style="left:{x}px;width:{672-2*x}px;top:{y}px;height:{h}px;z-index:{z}"><div class="t">{t}<small>까지</small></div><h3 class="{"lg" if len(n)>24 else ""}">{n}</h3>{st(k)}</div>'
def ah(h,d,s,n,names,more):
    return f'<div class="ah" style="height:{h}px"><div class="d">{d}<small>{s}</small></div><div class="un">'+'<i></i>'*n+f'<b>{n}</b></div><p>{names}{f"<small>{more}개 더</small>" if more else ""}</p></div>'
inb=(('결재',2,1),('답하실 것',3,1),('이음톡',2,0),('공람',2,0),('파일',2,0),('신청',2,0))
inbox='<div class="h" style="line-height:30px">온 것 13<small>굵은 테두리는 석스님이 답하실 것</small></div><div class="chips">'+''.join(f'<span class="chip {"me" if m else ""}">{a}<b>{b}</b></span>' for a,b,m in inb)+'</div>'
def back(a,b):return f'<div class="etc"><span class="h">그 밖에</span><span>날짜 없는 일<b>{a}</b></span><span>희망할 때만 하는 일<b>{b}</b></span><span>메모<b>2</b></span><span>바로 하기</span></div>'
def cells(d,t,p):return '<div class="cells">'+'<i class="f">✓</i>'*d+('<i class="gap"></i>' if t and d else '')+'<i></i>'*t+('<i class="gap"></i>'+'<i class="p"></i>'*p if p else '')+'</div>'
def far():
    return '<div class="ah" style="height:62px"><div class="d">그 뒤<small>98</small></div><div style="grid-column:2/4"><div class="far">'+''.join(f'<i style="width:{n*4.4:.0f}px"></i>' for _,n in FAR)+'</div><div style="display:flex;gap:7px;font-size:14px;font-weight:600;color:var(--sub);margin-top:3px;white-space:nowrap">'+''.join(f'<span style="width:{n*4.4:.0f}px">{m} {n}</span>' for m,n in FAR)+'</div></div></div>'
FAR=(('12월 말',21),('1월',33),('2월',18),('3월부터',26))
def full(name,title='지급 계획 결재 올리기',mode=''):
    if mode=='끝':
        b=head('오늘',n=10).replace('10:40 확인','16:50 확인')+coil+now(216,'기자재 점검표 내기','2일 지남','초안 있음',third='날짜 옮기기',alt='내일 것 먼저',cls='fin',k='오늘 것은 모두 끝났습니다. 다음은 기한 지난 일입니다',info=(('보낸 곳','행정실'),('파일','기자재 점검표 초안')),steps=())
        b+='<div class="z h" style="left:46px;top:308px;line-height:34px">내일 미리 할 것<small>9일 수요일</small></div>'
        b+=slot(342,'10:00','모집요강 달라진 점 정리','half',46,31,3).replace('class="z sl" style="','class="z sl" style="border-top:1px solid #dcc9a8;border-radius:7px;')+slot(388,'12:00','실험실 안전 점검표','',46,38,2)
        b+='<div class="z sheaf" style="left:45px;width:582px;top:434px;height:36px"></div><div class="z more" style="left:45px;width:582px;top:474px;height:36px">내일 것 9개 더 보기</div>'
    else: b=head('오늘',n=23).replace('10:40 확인','08:10 확인' if mode=='아침' else '10:40 확인')+coil+(now(216,'서답형 채점기준 고치기','','오늘까지',third='',steps=(),info=(('보낸 곳','교무부'),('파일','채점기준 초안'),('메모','학년 협의회 뒤에 고치기'))) if mode=='보통' else now(216,LONG,'12:00까지','1시간 20분 남음',third='',steps=(),info=(('보낸 곳','교무부'),('파일','운영 계획서 초안'))) if title==LONG else now(216,title,'12:00까지','3시간 50분 남음' if mode else '1시간 20분 남음'))
    if mode!='끝':
     if mode=='보통':b+=slot(302,'16:30','활동비 마감','stuck',46)+slot(348,'',LONG,'half',54,31,2)+slot(402,'','협의회 장소 알리기','',46,38,1)
     else:b+=slot(302,'13:30','협의회 장소 알리기','',46)+slot(348,'15:00','과학과 평가계획 검토하기' if title==LONG else LONG,'half',54,31,2)+slot(402,'16:30','활동비 마감','stuck',46,38,1)
     b+='<div class="z sheaf" style="left:45px;width:582px;top:448px;height:36px"></div><div class="z more" style="left:45px;width:582px;top:484px;height:32px">9개 더 보기, 모두 오늘까지</div>'
    b+='<section class="l past" style="top:532px;height:190px;padding-top:4px"><div style="display:flex;justify-content:space-between;align-items:center;height:48px"><span class="h">'+('나머지 기한 지난 일 9' if mode=='끝' else '기한 지난 일 10')+'<small>급하지 않은 것은 날짜만 옮겨도 됩니다</small></span><button>날짜 다시 잡기</button></div>'
    for t,n,k in((('1일 지남','연수 이수증 올리기',''),('1일 지남','교구 구입 목록 확인','half')) if mode=='끝' else (('2일 지남','기자재 점검표 내기','half'),('1일 지남','연수 이수증 올리기',''))):b+=f'<div class="row2"><span class="tagp">{t}</span>{n}<span style="margin-left:auto;padding-right:10px;display:flex">{st(k)}</span></div>'
    b+='<div class="pf"><span>'+('7' if mode=='끝' else '8')+'개 더 보기</span><span>이 가운데 2건은 끝났는지 확인</span></div></section>'
    sec=lambda t,c,p:f'<section class="r" style="top:84px"><div class="big">{t}</div>{c}<p class="slips">{p}</p></section>'
    if mode=='아침':b+=sec('<b class="ink">23</b> 개, 오늘 안에 볼 일<span>오늘 13, 기한 지난 일 10</span>',cells(0,13,10),'<span class="dimt">어제 6개 끝냄</span> &nbsp; ✓ 실험실 예약 정리 &nbsp; ✓ 수업 공개 날짜 내기 &nbsp;외 4개')
    elif mode=='끝':b+=sec('<b>13</b> 개 끝냄<span><u>오늘 것은 모두 끝</u>, 기한 지난 일 10 남음</span>',cells(13,0,10),'✓ 지급 계획 결재 올리기 &nbsp; ✓ 협의회 장소 알리기 &nbsp; ✓ 활동비 마감 &nbsp;외 10개')
    elif mode=='보통':b+=sec('<b>3</b> 개 끝냄<span>26개 중 <u>23개 남음</u>: 오늘 13, 기한 지난 일 10</span>',cells(3,13,10),'✓ 시간외 신청 양식 &nbsp; ✓ 협의회 날짜 답하기 &nbsp; ✓ 출장 결과 올리기')
    else:b+=sec('<b>8</b> 개 끝냄<span>31개 중 <u>23개 남음</u>: 오늘 13, 기한 지난 일 10</span>',cells(8,13,10),'✓ 시간외 신청 양식 &nbsp; ✓ 협의회 날짜 답하기 &nbsp; ✓ 출장 결과 올리기 &nbsp;외 5개')
    b+='<section class="r" style="top:206px"><div class="h" style="line-height:32px">앞으로<small>네모 하나가 일 하나, 12~13일은 쉬는 날</small></div>'
    b+=ah(58,'9','내일',11,'모집요강 달라진 점 정리<br>실험실 안전 점검표',9)+ah(40,'10','목',8,'시상 내부결재',7)+ah(40,'11','금',6,'졸업식 좌석 명단',5)+ah(40,'다음 주','',7,'교구 정리 계획',6)+far()+'</section>'
    b+='<section class="r line" style="top:492px;padding-top:7px"><div class="h" style="line-height:28px">남의 답을 기다리는 일 3</div><p style="font-size:15px;font-weight:600;line-height:26px;display:flex;align-items:center;gap:8px"><i class="m dots"></i>예산 변경 요청<span style="color:var(--sub);font-size:14px">행정실, 3일째</span><span style="margin-left:auto;color:var(--sub);font-size:14px">2개 더</span></p></section>'
    b+='<section class="r line" style="top:572px;padding-top:8px">'+inbox+back(6,12)+'</section>'
    open(name,'w').write(b+foot)

def ah2(h,d,s,n,a,b,m):return ah(h,d,s,n,a+'<br>'+b,m)
def small():
    b=head('오늘').replace('day.css">','day.css"><link rel="stylesheet" href="small.css">')+coil
    b+=now(170,'서답형 채점기준 고치기','','오늘까지',third='',steps=(),info=(('보낸 곳','교무부'),('파일','채점기준 초안'),('메모','학년 협의회 뒤에 고치기')))
    y=256
    for i,(t,n,k,h) in enumerate((('16:30','활동비 마감','stuck',40),('',LONG,'half',47),('','협의회 장소 알리기','',37),('','수행평가 확인표 보내기','',37),('','실험실 사용 신청 확인','',37))):
        b+=slot(y,t,n,k,h,24+6*i,9-i);y+=h
    b+=f'<div class="z sheaf" style="left:54px;width:564px;top:{y}px;height:28px;z-index:3"></div><div class="z more" style="left:54px;width:564px;top:{y+29}px;height:28px">7개 더 보기, 모두 오늘까지</div>'
    b+='<section class="l past" style="top:518px;height:206px;padding-top:0"><div style="display:flex;justify-content:space-between;align-items:center;height:46px"><span class="h">기한 지난 일 10<small>급하지 않은 것은 날짜만 옮겨도 됩니다</small></span><button>날짜 다시 잡기</button></div>'
    for t,n,k in(('2일 지남','기자재 점검표 내기','half'),('1일 지남','연수 이수증 올리기',''),('1일 지남','교구 구입 목록 확인','half')):b+=f'<div class="row2"><span class="tagp">{t}</span>{n}<span style="margin-left:auto;padding-right:10px;display:flex">{st(k)}</span></div>'
    b+='<div class="pf"><span style="height:38px">7개 더 보기</span><span style="height:38px">이 가운데 2건은 끝났는지 확인</span></div></section>'
    b+='<section class="r" style="top:84px"><div class="big"><b>3</b> 개 끝냄<span>26개 중 <u>23개 남음</u>: 오늘 13, 기한 지난 일 10</span></div>'+cells(3,13,10)+'<p class="slips">✓ 시간외 신청 양식 &nbsp; ✓ 협의회 날짜 답하기 &nbsp; ✓ 출장 결과 올리기</p></section>'
    b+='<section class="r" style="top:186px"><div class="h" style="line-height:32px">앞으로<small>네모 하나가 일 하나, 12~13일은 쉬는 날</small></div>'
    b+=ah2(45,'9','내일',11,'모집요강 달라진 점 정리','실험실 안전 점검표',9)+ah2(45,'10','목',8,'시상 내부결재','현장학습 버스 확인',6)+ah2(45,'11','금',6,'졸업식 좌석 명단','동아리 발표 순서 정하기',4)+ah2(45,'다음 주','',7,'교구 정리 계획','방학 중 실험실 일정',5)+far()+'</section>'
    w=(('예산 변경 요청','행정실, 3일째'),('실험대 수리 날짜','시설 담당, 2일째'),('강사 일정','교무부, 1일째'))
    b+='<section class="r line" style="top:474px;padding-top:4px"><div class="h" style="line-height:28px">남의 답을 기다리는 일 3</div>'+''.join(f'<p class="wt"><i class="m dots"></i>{x}<span>{y}</span></p>' for x,y in w)+'</section>'
    b+='<section class="r line" style="top:590px;padding-top:4px">'+inbox+back(6,12).replace('class="etc"','class="etc" style="margin-top:8px;height:46px"')+'</section>'
    open('저번것-글씨조정.html','w').write(b+foot)
small()
