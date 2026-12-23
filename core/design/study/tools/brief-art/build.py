# 두 시안을 만든다. 글과 숫자는 제11호 판 파일에서 그대로 꺼낸다(새로 쓴 글 없음)
import json,re,base64,os
HUB='/home/user/hangseokemail-spec.github.io/';OUT='/home/user/study/specimens/mag/'
d=json.load(open(HUB+'core/brief/editions/2026-12-22.json'));N=d['nums'];F=d['front']
f=lambda s:re.sub(r'\{\{(n\d+)\}\}',lambda m:N[m[1]]['d'].replace('-','−') if N[m[1]]['d'][0]=='-' else N[m[1]]['d'],s)
hot=F['hot'];fact=lambda i,j:f(hot[i]['fact'][j])
# 줄맞춤: 글자에서 줄을 바꾸되 숫자와 영어, 부호는 쪼개지 않고, 남는 폭은 그 줄 모든 글자 사이에 똑같이 나눈다
fit='''<script>document.fonts.ready.then(()=>{const LS=[];for(const p of document.querySelectorAll('.ju p,p.ju')){
const W=p.clientWidth,ind=parseFloat(getComputedStyle(p).textIndent)||0,T=[];
for(const n of p.childNodes){const b=n.nodeName=='B';for(const m of n.textContent.match(/\\s|[−+$]?[A-Za-z0-9][A-Za-z0-9.,\\/%$·&]*[)]?[.,]?|[(]?[^\\sA-Za-z0-9][.,)]*/g)||[])T.push([m,b])}
const mk=(L)=>{const s=document.createElement('span');s.style.cssText='display:block;white-space:pre;text-indent:0;width:max-content';for(const[t,b]of L){const e=document.createElement(b?'b':'span');e.textContent=t;const q=s.lastChild;q&&q.nodeName==e.nodeName?q.textContent+=t:s.append(e)}return s};
p.textContent='';p.style.textIndent=0;let i=0,first=true;while(i<T.length){while(T[i]&&/^\\s$/.test(T[i][0]))i++;if(i>=T.length)break;const w=W-(first?ind:0);let L=[],k=i,s,best;
while(k<T.length){L.push(T[k]);s=mk(L);p.append(s);const x=s.getBoundingClientRect().width;s.remove();if(x>w+.018*parseFloat(getComputedStyle(p).fontSize)*L.length)break;k++;if(!/^\\s$/.test(T[k-1][0]))best=k}
L=T.slice(i,best);s=mk(L);if(first)s.style.marginLeft=ind+'px';p.append(s);if(best<T.length){const x=s.getBoundingClientRect().width,c=[...s.textContent].length,e=(w-x)/(c-1);
const base=parseFloat(getComputedStyle(p).letterSpacing)||0;s.style.letterSpacing=base+e+'px';s.style.width=w+'px';LS.push(+(e/parseFloat(getComputedStyle(p).fontSize)).toFixed(3))}i=best;first=false}}
document.documentElement.dataset.ls=JSON.stringify(LS)})</script>'''
SANS='Pretendard,"Noto Sans KR",sans-serif'
base='*{box-sizing:border-box;margin:0;padding:0}html,body{width:1366px;height:1024px;overflow:hidden}body{position:relative;color:#111;-webkit-font-smoothing:antialiased;word-break:keep-all;font-variant-numeric:lining-nums}.a{position:absolute}.no{white-space:nowrap}.ju{text-align:justify}'
def sents(s,n):  # 앞에서부터 문장 n개, 또는 고른 번호의 문장
    a=re.split(r'(?<=다\.)\s',s);return ' '.join(a[:n] if isinstance(n,int) else [a[i] for i in n])
# ---------- 1. 그림이 이끄는 1면
def one():
    p=os.path.dirname(os.path.abspath(__file__))+'/fab.jpg';img='data:image/jpeg;base64,'+base64.b64encode(open(p,'rb').read()).decode() if os.path.exists(p) else ''
    idx=[(2,'KKR 올해 등락률'),(4,'토큰 가격, 11월 저점 대비 반등'),(5,'실업보험이 영향권에 든 주(약)'),(6,'2027년 보안 예산 늘린다(약)'),(7,'앤트로픽 12/21 장중 한때')]
    num={2:'n42',4:'n53',5:'n57',6:'n22',7:'n67'};ttl={2:'거래소는 버티고 KKR은 부진하다',4:'시타델 증권, AI 비관론을 접었다',5:'해킹에 실업급여 지급이 멈췄다',6:'AI 사고는 재료, 보안주 근거는 예산',7:'앤트로픽, 나스닥100 편입 첫날 급락'}
    x=[44,304,564,824,1084];cells=''
    for k,(i,l) in enumerate(idx):
        cells+=f'<div class="a ix" style="left:{x[k]}px;top:898px;width:238px"><b class="no">{f("{{"+num[i]+"}}")}</b><h4 class="no">{ttl[i]}</h4><i class="no">{l}</i></div>'
    h=f'''<!doctype html><html lang="ko"><meta charset="utf-8"><title>석스 브리프 제11호 1면 시안 1</title><style>{base}
body{{background:#fff;font:400 17px/27px "Noto Serif KR",serif}}h1,h2,h4,.s,.ix{{font-family:{SANS}}}
.r{{position:absolute;background:#111}}.b{{word-break:normal}}.b p+p{{text-indent:1em}}
.ix b{{display:block;font:800 36px/40px {SANS};letter-spacing:-.04em}}.ix i{{display:block;font:400 14px/20px {SANS};color:#555;margin-top:2px}}.ix h4{{font:600 16px/22px {SANS};letter-spacing:-.02em;margin-top:5px}}
h2{{font-weight:800;font-size:27px;line-height:34px;letter-spacing:-.035em}}</style><body>
<div class="a no" style="left:42px;top:14px;font-weight:900;font-size:50px;line-height:56px;letter-spacing:-.045em">석스 브리프</div>
<div class="a s no" style="left:308px;top:22px;font-size:14px;line-height:20px;color:#333">제11호<br>2026년 12월 22일 화요일</div>
<div class="a s no" style="right:44px;top:22px;font-size:14px;line-height:20px;text-align:right;color:#333">12월 21일 종가　<b>S&amp;P 500</b> {N['n18']['d']} ({N['n1']['d']})　<b>미 10년물</b> {N['n4']['d']} ({N['n3']['d']})　<b>브렌트</b> {N['n34']['d']} ({f('{{n33}}')})　<b>VIX</b> {N['n7']['d']}<br>다음 고비　<b>미국 11월 근원 PCE</b>　12월 23일 밤 10시 30분</div>
<div class="r" style="left:44px;top:76px;width:1278px;height:3px"></div>
<div class="a" style="left:44px;top:92px;width:845px;height:518px;background:#c98a2a url({img}) center/cover"></div>
<div class="a s" style="left:44px;top:617px;width:845px;font-size:13.5px;line-height:20px;color:#444"><span class="no">법이 시행되면 이미 중국에 설치한 장비를 정비할 때도 미국 허가를 받아야 한다. <span style="color:#777">그림은 코드로 그린 상상도</span></span></div>
<h1 class="a no" style="left:911px;top:84px;width:411px;font-weight:900;font-size:52px;line-height:61px;letter-spacing:-.06em">칩 수출통제 강화법,<br>하원도 반대 없이 통과</h1>
<div class="a s no" style="left:911px;top:221px;font-weight:600;font-size:21px;line-height:30px;letter-spacing:-.03em">엔비디아보다 장비사에 부담</div>
<div class="a b ju" id="lead" style="left:911px;top:271px;width:411px;line-height:28px"><p>{sents(fact(0,0),3)}</p><p>{sents(fact(0,1),4)}</p><p>{sents(f(hot[0]['meaning']).split(chr(10))[0],5)}</p></div>
<div class="r" style="left:44px;top:649px;width:845px;height:1px"></div>
<h2 class="a no" style="left:44px;top:660px">후티, 사우디 공격에 유가 다시 올라<br>10년물 금리 내리기 더 어려워졌다</h2>
<div class="a b ju" id="s1" style="left:44px;top:736px;width:411px;font-size:16px;line-height:26px"><p>{sents(fact(1,0),5)}</p></div>
<h2 class="a no" style="left:478px;top:660px;font-weight:500">AI 투자, 버는 돈을 넘어섰다<br>빚 위험은 브로드컴 같은 칩 회사로</h2>
<div class="a b ju" id="s2" style="left:478px;top:736px;width:411px;font-size:16px;line-height:26px"><p>{sents(fact(3,0),3)}</p></div>
<div class="r" style="left:44px;top:884px;width:1278px;height:1px"></div>{cells}
{fit}</body></html>'''
    open(OUT+'brief-1/index.html','w').write(h)
# ---------- 2. 차트가 곧 지면
def two():
    sp=N['n18']['mv']['line'];tn=N['n4']['mv']['line'];X=lambda i:44+i*43
    Y1=lambda v:96+(7430-v)/(7430-6880)*236;Y2=lambda v:548+(5.085-v)/(5.085-4.83)*196
    P=lambda a,Y:' '.join(f'{X(i):.1f},{Y(v):.1f}' for i,v in enumerate(a))
    days=['11/20','','','','','','12/1','','','','12/7','','','','','','12/15','','','','12/21']
    ax=''.join(f'<text x="{X(i)}" y="777" text-anchor="{"start" if i==0 else "middle"}">{t}</text>' for i,t in enumerate(days) if t)
    tick=''.join(f'<path d="M{X(i)} 754v6" stroke="#111"/>' for i in range(21))
    K=F['meaning']['keys'];br=F['cal_look']['core_pce']['branch']
    keys=''.join(f'<p class="a ju" style="left:{44+i*433}px;top:806px;width:412px"><b>{k["h"]}</b> {f(k["t"])}</p>' for i,k in enumerate(K))
    news=[('칩 수출통제 강화법, 하원도 통과','n23','최고 성능 칩 중국 수출 금지(최소)'),('후티, 사우디 공격에 유가 다시 들썩','n32','브렌트 12/21 아시아 장'),('거래소는 버티고 KKR은 부진하다','n42','KKR 올해 등락률'),('AI 투자, 버는 돈을 넘어섰다','n14','2027년 설비투자÷영업현금'),('시타델 증권, AI 비관론을 접었다','n53','토큰 가격, 11월 저점 대비 반등'),('해킹에 실업급여 지급이 멈췄다','n57','실업보험이 영향권에 든 주(약)'),('AI 사고는 재료, 보안주 근거는 예산','n22','2027년 보안 예산 늘린다(약)'),('앤트로픽, 나스닥100 편입 첫날 급락','n67','앤트로픽 12/21 장중 한때')]
    ns=''.join(f'<div class="a nw no" style="left:{44+(i%4)*325}px;top:{899+(i//4)*56}px"><b>{t}</b>{f("{{"+n+"}}")} {l}</div>' for i,(t,n,l) in enumerate(news))
    h=f'''<!doctype html><html lang="ko"><meta charset="utf-8"><title>석스 브리프 제11호 1면 시안 2</title><style>{base}
body{{background:#e9edf4;font:400 17px/27px {SANS};letter-spacing:-.01em}}svg text{{font:500 14px {SANS};fill:#333}}p b{{font-weight:800}}#pce p{{word-break:normal}}.nw b{{display:block;font-size:17px;line-height:24px;letter-spacing:-.03em}}.nw{{white-space:nowrap;font-size:14px;line-height:20px;color:#333}}</style><body>
<svg class="a" style="left:0;top:0" width="1366" height="790"><rect x="{X(16)}" y="0" width="{X(20)-X(16)}" height="760" fill="#ff6a2b"/>
<path d="M44 {Y2(5):.1f}H{X(20)}" stroke="#111" stroke-dasharray="2 5"/><path d="M44 754H{X(20)}" stroke="#111"/>{tick}{ax}
<text x="44" y="{Y2(5)+19:.0f}">5%</text><text x="{X(16)+12}" y="{Y1(sp[16])+20:.0f}" style="fill:#111;font-weight:600">6,893</text><text x="{X(18)}" y="40" text-anchor="middle" style="font-weight:700;font-size:16px;fill:#111">나흘 연속 상승</text>
<polyline points="{P(sp,Y1)}" fill="none" stroke="#111" stroke-width="6" stroke-linejoin="miter"/><polyline points="{P(tn,Y2)}" fill="none" stroke="#111" stroke-width="6" stroke-linejoin="miter"/>
<circle cx="{X(20)}" cy="{Y1(sp[-1]):.1f}" r="9"/><circle cx="{X(20)}" cy="{Y2(tn[-1]):.1f}" r="9"/></svg>
<div class="a no" style="left:42px;top:16px;font-weight:900;font-size:34px;line-height:40px;letter-spacing:-.05em">석스 브리프</div>
<div class="a no" style="left:222px;top:26px;font-size:14px;line-height:20px;color:#333">제11호　2026년 12월 22일 화요일</div>
<h1 class="a no" style="left:40px;top:352px;font-weight:900;font-size:86px;line-height:92px;letter-spacing:-.06em">이번 반등은 금리가<br>내려서 온 것이 아니다</h1>
<div class="a no" style="left:930px;top:{Y1(sp[-1])-31:.0f}px"><b style="font-size:46px;line-height:46px;letter-spacing:-.04em">{N['n18']['d']}</b><br>S&amp;P 500, 12월 21일 하루 {N['n1']['d']}</div>
<div class="a no" style="left:930px;top:{Y2(tn[-1])-31:.0f}px"><b style="font-size:46px;line-height:46px;letter-spacing:-.04em">{N['n4']['d']}</b><br>미 10년물 금리, 닷새 동안 {N['n5']['d']}</div>
{keys}<div class="a" style="left:44px;top:882px;width:1278px;height:1px;background:#111"></div>
{ns}
<div class="a" id="pce" style="left:930px;top:228px;width:392px"><b style="font-size:21px;line-height:30px;letter-spacing:-.03em" class="no">12월 23일 밤 10시 30분<br>미국 11월 근원 PCE</b>
<p class="ju" style="margin-top:9px"><b>{br[0]['if']}</b> {br[0]['then']}</p><p class="ju" style="margin-top:7px"><b>{br[1]['if']}</b> {br[1]['then']}</p></div>
{fit}</body></html>'''
    open(OUT+'brief-2/index.html','w').write(h)
one();two()
