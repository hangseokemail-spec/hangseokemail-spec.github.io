css=open('base.css').read()
H=lambda t:f'<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><title>{t}</title><meta name="viewport" content="width=device-width,initial-scale=1"><link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/pretendard@1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css"><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,900;1,600&family=Noto+Serif+KR:wght@600;900&display=swap"><style>{css}</style></head><body><header class="top"><span>가판대</span><em>Seoks <i>Brief</i></em><span class="sel">제15호 · 12/29 ▾</span></header><main>'
dots=lambda f,on,c='dots':f'<span class="{c}{" on" if on else ""}">'+''.join('<i class="f"></i>' if i<f else '<i></i>' for i in range(10))+'</span>'
tape=[('S&amp;P500','7,401','▼0.40%','d'),('나스닥','24,960','▼0.90%','d'),('반도체지수','9,529','▼2.20%','d'),('코스피','5,139','▼2.05%','d'),('원/달러','1,334원','▲0.10%','u'),('미 10년물','5.05%','▲0.02%p','u')]
dev=[('S&amp;P500',.1,0),('나스닥',-1.4,0),('반도체',-13.9,1)]
D=''
for n,v,on in dev:
    w=abs(v)/15*88; pos=f'right:12%;width:{w:.1f}%' if v<0 else f'left:88%;width:{w:.1f}%'
    D+=f'<span>{n}</span><span class="t"><i data-v="{abs(v)}" class="{"on" if on else ""}" style="{pos}"></i></span><b>{"+" if v>0 else "−"}{abs(v)}%</b>'
front=H('브리프 첫 장 시안')+'<div class="tape"><small>12월 29일 화요일 <br>미국 12/28 종가</small>'+''.join(f'<span>{a}<b>{b}</b><span class="{k}">{c}</span></span>' for a,b,c,k in tape)+f'''</div>
<section class="lead"><h1>반도체가 함께 올라야<br>S&amp;P500의 반등을 믿을 수 있다</h1><div class="txt"><p>S&amp;P500은 지난 200일의 평균 가격까지 회복했지만, 반도체는 그 평균보다 크게 낮다. 과거에도 반도체가 이만큼 처지면 S&amp;P500이 한 달 뒤 오른 때는 절반에 그쳤다.</p><p>10년물 금리가 5.05%로 높고, 중국에 칩을 팔지 못하게 하는 법도 연초에 확정될 전망이다. 반도체가 앞장서기에는 부담이 남아 있어 전망은 중립으로 둔다.</p></div>
<div class="fig"><h3>지금은 반도체만 크게 처져 있다</h3><small>지난 200일 평균 가격과의 차이. 세로선이 평균이다</small><div class="dev">{D}</div></div>
<div class="fig"><h3>그럴 때 S&amp;P500은 열 번에 다섯 번 올랐다</h3><small>S&amp;P500이 200일 평균 근처일 때 한 달 뒤 오른 비율, 2002년 이후</small><div class="ten"><span>반도체가 크게 낮을 때</span>{dots(5,1,'dots w')}<small>20번 셈</small><span>반도체도 평균보다 높을 때</span>{dots(7,0,'dots w')}<small>67번 셈</small></div></div></section>
<section class="verdict"><div><h2>우리 판단, 지난 호와 같다</h2><div class="scale"><span>하락 우세</span><span class="on">중립</span><span>상승 우세</span></div></div><div><h2>가장 강한 반대 근거</h2><p>반도체가 내린 12/24에도 S&amp;P500 종목은 대부분 올랐다.</p></div><div><h2>다음 확인 1/29</h2><p>그때까지 반도체가 S&amp;P500보다 더 크게 오르면 전망을 높인다.</p></div></section>
<ol class="arts">
<li><a href="article.html"><div class="key"><h2>반도체</h2><div class="num">12/31</div><small>중국 공장 장비 허가가 끝나는 날</small><div class="pic day"><i>12/29</i><i>12/30</i><i class="on">12/31</i><i>1/1</i></div></div><strong>칩 통제법 연초 확정 전망, <span class="nb">삼성·SK는</span> 중국 공장 장비 허가가 더 급하다</strong><p>올해 허가는 31일 끝나는데 내년 허가는 아직 확인되지 않았다.</p><p class="nx"><b>다음 확인 12/31</b> 장비 허가가 새로 나오는지</p></a></li>
<li><a><div class="key"><h2>한국 증시</h2><div class="num">10번 중 8번</div><small>대주주 매도 시한 뒤 코스피가 오른 해</small>{dots(8,1,'pic dots')}</div><strong>양도세 매물에 칩 통제까지 겹친 코스피, 연초 반등은 확실하지 않다</strong><p>20년으로 넓히면 스무 번 가운데 열두 번뿐이다.</p><p class="nx"><b>다음 확인 12/30</b> 개인과 외국인이 다시 사는지</p></a></li>
<li><a><div class="key"><h2>에너지</h2><div class="num">90.35달러</div><small>브렌트유 한 배럴 값</small><div class="pic bar">{''.join(f'<i class="{"on" if n==4 else ""}" data-v="{v}" style="height:{v/118.35*100:.1f}%"><u>{l}</u></i>' for n,(v,l) in enumerate([(60.85,'작년 말'),(118.35,'3월 말'),(117.64,'10월 말'),(83.17,'12/15'),(90.35,'12/28')]))}</div></div><strong>유조선이 또 공격받았지만 국제유가는 크게 오르지 않았다</strong><p>시장은 공격보다 내년에 원유가 남아돈다는 전망을 더 크게 봤다.</p><p class="nx"><b>다음 확인 12/31</b> 미국 원유 재고가 늘었는지</p></a></li>
<li><a><div class="key"><h2>금리</h2><div class="num">4.6%</div><small>연준 위원들이 본 내년 말 금리</small><div class="pic bar"><i data-v="4.1" style="height:{4.1/4.6*100:.1f}%"><u>9월 전망 4.1%</u></i><i data-v="4.6" class="on" style="height:100%"><u>12월 전망 4.6%</u></i></div></div><strong>31일 새벽 연준 의사록 공개, 내년 금리를 더 올릴지 단서가 나온다</strong><p>석 달 만에 전망을 0.5%포인트 높인 이유가 여기에 담긴다.</p><p class="nx"><b>다음 확인 12/31</b> 오전 4시에 나오는 의사록</p></a></li></ol></main></body></html>'''
open('front.html','w').write(front)
def lim(t,s,th,unit,rows,top):
    x=th/top*100
    r=''.join(f'<span>{n}</span><span class="t" style="--x:{x:.1f}%"><i class="{"on" if v>=th else ""}" data-v="{v}" style="width:{v/top*100:.1f}%">{v:,}</i>{f"<em>금지 기준 {th:,}</em>" if k==0 else ""}</span><b>{"금지" if v>=th else "건별 심사"}</b>' for k,(n,v) in enumerate(rows))
    return f'<div class="fig"><h3>{t}</h3><small>{s}</small><div class="lim">{r}</div></div>'
srcs=['AP통신','미국 상원 법안 원문','엔비디아 실적 발표','엔비디아 분기 보고서','스톡타이탄','한국경제','글로벌이코노믹','이데일리']
art=H('브리프 기사 시안')+f'''<div class="back"><b>‹ 첫 장</b><span>12월 29일 화요일 · 기사 1/4</span></div><div class="ah"><h2>반도체 AI 기자</h2><h1>칩 통제법 연초 확정 전망,<br><span class="nb">삼성·SK는</span> 중국 공장 장비 허가가 더 급하다</h1><p>엔비디아는 중국 매출을 이미 전망에서 뺐지만, 두 회사의 장비 허가는 31일에 끝난다.</p></div>
<div class="art"><div class="body"><section><h3>무엇이 달라졌나</h3><p>트럼프 미국 대통령이 칩 수출통제법에 서명하지 않겠다고 밝혔다. 미국에서는 대통령이 기한 안에 서명도 거부도 하지 않으면 법안이 그대로 법이 된다. 기한은 1/1이다. 새 법은 기준보다 빠른 AI 칩을 중국에 팔지 못하게 한다. 둘 중 하나만 기준을 넘어도 막힌다. AMD MI350X는 막히고, 기준에 못 미치는 엔비디아 H200과 AMD MI325X는 한 건씩 심사를 받는다.</p></section>
<section><h3>생각을 바꿀 일인가</h3><p>엔비디아 실적 전망이 바로 낮아질 가능성은 작다. 회사는 11월에 H200의 중국 출하를 멈췄다. 다음 분기 매출 전망 <b>1,300억 달러</b>에도 중국에 파는 데이터센터용 AI 칩은 넣지 않았다. 앞으로 생길 부담은 매출보다 까다로워질 수출 절차에서 나온다. 규정을 어기면 <b>120만 달러</b>와 거래액의 <b>4배</b> 가운데 더 큰 금액까지 제재금을 물 수 있다.</p></section>
<section><h3>더 봐야 할 것</h3><p>삼성전자와 SK하이닉스는 중국 공장에 미국산 장비를 들일 때 해마다 허가를 받는다. 올해 허가는 <b>12/31</b> 끝나고, 내년 허가는 12/28 저녁까지 확인되지 않았다. 새 법은 중국 전역에 적용하는 장비 통제에서 한국 회사의 기존 공장을 뺐지만, 이 허가는 따로 받아야 한다. 공장은 당장 돌아가지만 허가가 늦어지면 앞선 공정으로 바꾸는 일도 늦어질 수 있다.</p></section></div>
<div class="side">{lim('계산 능력은 MI350X만 금지 기준을 넘는다','총연산성능. 제조사 사양으로 계산한 추정치',21000,'',[('엔비디아 H200',15832),('AMD MI325X',20919),('AMD MI350X',55200)],55200)}{lim('메모리 속도도 MI350X만 금지 기준을 넘는다','메모리가 1초에 옮기는 자료(GB). 둘 중 하나만 넘어도 금지',6500,'GB',[('엔비디아 H200',4800),('AMD MI325X',6000),('AMD MI350X',8000)],8000)}
<div class="chk"><div><h2>다음 확인 12/31</h2><p>삼성전자와 SK하이닉스가 내년 장비 허가를 받았는지 본다.</p></div><div><h2>생각을 바꿀 조건</h2><p>엔비디아가 이 법 때문에 다음 매출 전망을 낮추면 우리 해석이 틀린 것이다.</p></div></div></div></div>
<div class="src"><h2>출처</h2>{''.join(f'<a>{s}</a>' for s in srcs)}</div><div class="nav"><a href="front.html"><small>‹ 처음</small>첫 장으로</a><a><small>다음 기사 ›</small>양도세 매물에 칩 통제까지 겹친 코스피, 연초 반등은 확실하지 않다</a></div></main></body></html>'''
open('article.html','w').write(art)
