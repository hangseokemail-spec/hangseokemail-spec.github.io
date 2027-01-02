/* 「지금 사?」 계획 화면(12/31 석스님: 카드로 사 여섯, 말아 여섯, 더 보기). 셈은 비공개 장부 future/signal/plan이 끝냈고 /api/radar/plan이 내보낼 칸만 골라 준다(12/31 22:56 석스님 말씀으로 비밀번호 없음). 이 저장소에는 회사별 값이 없다. */
(() => {
  const root = document.querySelector('#plan'), $ = s => root.querySelector(s), esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
  const usd = v => '$' + (v >= 1000 ? Math.round(v).toLocaleString('en-US') : v.toFixed(2)), pc = v => Math.round(v * 100) + '%', ab = v => Math.abs(v * 100).toFixed(1) + '%', sg = v => (Math.abs(v) < .0005 ? '' : v > 0 ? '+' : '−') + ab(v);
  const md = s => { const [, m, d] = s.split('-').map(Number); return `${m}월 ${d}일` }, ym = s => { const [y, m, d] = s.split('-').map(Number); return `${y - 2000}.${m}.${d}` };
  // 그 회사 자신의 과거로 확인된 조건이 하나도 없는 회사(1/1 14:49 석스님 "매수 매도는 각 기업별 카드 만들어서 진행하는거야. 절대 잊지 마"). 사인이 켜져도 사, 말아에 넣지 않고 값도 적지 않는다
  // show: 가짜 주가까지 이겨 과거로 확인된 회사. ref: 두 시기에서는 통했지만 가짜 주가에서도 비슷하게 나와 「약함, 참고만」으로 적는 회사(1/1 17:59 석스님 "틀릴것 같으면 쓰지 말거나.. 이거 틀릴 가능성이 있다고 밝히고"). 둘 다 장부 plan.py가 정함
  const bare = x => !(x.show ?? (x.passed && x.trust)) && !x.ref, soft = x => x.ref && !x.show,
     none = x => bare(x) && !x.more?.length;
  // 두 시기에서는 통했지만 최근 1년에 가장 큰 무게를 두고 세면 아무 날보다 못하거나, 최근 12번 가운데 절반도 못 맞힌 곳. 다시 나아질 때까지 값을 적지 않는다(엔비디아 등)
  const weak = x => x.passed && bare(x);
  const gone = x => x.open?.d <= '2026-12-31';     // 1/1에 팔 값을 지운 여덟 곳. 그 뒤에 새로 켜진 것은 적은 적이 없으니 붙이지 않음
  const TR = ['부족', '약함', '보통'], NAME = { R: '이틀 새 급하게 빠졌을 때', B: '20일 띠 아래로 빠졌을 때' }, OUT = { R: '이틀 새 되튀면', B: '20일 평균 위로 오면' }, held = x => x.state === 'hold' || x.state === 'sell';
  const quick = x => !held(x) && !(x.state === 'buy' && x.trust) && x.more?.length ? x.more[0] : null, MO = { N: ['RSI(14)가 30 아래로 빠졌습니다', '다음 장 아침에 사서 그날 마감에 팔기'], D: ['200일 평균 아래에서 닷새에 5% 넘게 빠졌습니다', '다음 장 아침에 사서 닷새 들기'] };
  const api = t => fetch('/api/radar/plan' + (t ? '?t=' + encodeURIComponent(t) : ''), { cache: 'no-store' }).then(r => r.ok ? r.json() : null).catch(() => null);
  // 누르기 전에 미리 받는다(1/1 12:43 석스님 "기업 클릭하면 그에 맞는 화면으로 넘어갈때까지 너무 텀이 긴데"). 받은 것은 그 자리에서 바로 그린다
  const GOT = new Map(), ASK = new Map();
  const get = t => { if (GOT.has(t)) return Promise.resolve(GOT.get(t)); if (!ASK.has(t)) ASK.set(t, api(t).then(r => { ASK.delete(t); if (r?.firm) GOT.set(t, r.firm); return r?.firm || null })); return ASK.get(t) };
  const warm = t => t && by?.has(t) ? Promise.all([get(t), window.TECH?.warm(t)]) : null;
  let line = 0; const ahead = async () => { const me = ++line; await new Promise(r => setTimeout(r, 250)); const L = [...root.querySelectorAll('[data-t]')].filter(b => { const r = b.getBoundingClientRect(); return r.height && r.top < innerHeight * 1.5 }).slice(0, 16).map(b => b.dataset.t), one = async () => { while (L.length && me === line) await warm(L.shift()) }; if (!navigator.connection?.saveData) await Promise.all([one(), one(), one()]) };
  let D, by, side = 'buy', open = { buy: false, sell: false, rest: false }, seq = 0, now = null;

  // 12/31 23:00 석스님: 확신이 큰 것부터. 확신 칸(sure)은 두 기간 시험을 통과한 규칙 수와 최근 성적, 칸이 같으면 아무 날보다 나은 폭과 횟수로 매긴 차례(rk). 넷째 칸은 실제 채점으로만 찬다. 사: 지금 켜진 곳이 먼저, 그 안과 그 아래 모두 확신 차례
  const sure = x => x.sure ?? (x.passed ? x.trust + 1 : 0), lit = x => (x.trust > 0 || x.ref || !!quick(x)) && (x.state === 'buy' || !!quick(x));
  const buys = () => D.list.filter(x => !x.none && !held(x) && !(x.hot.on && x.hot.ok)).sort((a, b) => lit(b) - lit(a) || (lit(a) ? !!soft(a) - !!soft(b) || (soft(a) ? (b.cap || 0) - (a.cap || 0) : 0) : 0) || sure(b) - sure(a) || a.rk - b.rk || b.score - a.score || b.gap - a.gap);
  // 말아: 지금 말하는 곳(다음 날 파는 곳, 팔 값까지 3% 안, 새로 사지 말 때)이 먼저, 그 안은 확신 차례. 주봉 과열은 처음 본 회사에서도 이어져 이틀 급등보다 위
  const stop = x => held(x) ? sure(x) : x.hot.wk ? 2 : 1, near = x => !held(x) || x.state === 'sell' || x.outgap <= .03 && (x.trust > 0 || x.ref);
  const sells = () => D.list.filter(x => held(x) || x.hot.on && x.hot.ok).sort((a, b) => near(b) - near(a) || stop(b) - stop(a) || (held(b) - held(a)) || (held(a) ? a.outgap - b.outgap : (b.hot.wk || 0) - (a.hot.wk || 0) || (a.hot.avg - a.hot.any) - (b.hot.avg - b.hot.any)));
  const mute = x => x.none && !(x.hot.on && x.hot.ok), rest = () => D.list.filter(mute).sort((a, b) => weak(b) - weak(a) || a.ko.localeCompare(b.ko, 'ko')), sideOf = x => mute(x) ? 'rest' : held(x) || x.hot.on && x.hot.ok ? 'sell' : 'buy';
  const say = x => x.none && !(x.hot.on && x.hot.ok) ? ['ref', weak(x) ? '최근 약해짐' : '확인된 조건 없음'] : quick(x) ? ['buy', '지금 살펴볼 때'] : x.state === 'buy' ? x.trust ? ['buy', x.trust > 1 ? '지금 살 때' : '지금 살펴볼 때'] : ['ref', '조건에 닿음'] : soft(x) && held(x) ? ['ref', x.state === 'sell' ? x.open.r < 0 ? '조금 되오름' : '반등함' : `반등까지 ${ab(x.outgap)}`] : x.state === 'sell' ? ['out', '다음 날 아침에 팜'] : held(x) ? [x.open.r < -.1 ? 'out bad' : 'out', `팔 값까지 ${ab(x.outgap)}`] : x.hot.on && x.hot.ok ? ['out', '새로 사지 말 때'] : [x.trust ? 'near' : 'ref', `${x.trust > 1 ? '살 값' : x.trust ? '살필 값' : '조건'}까지 ${ab(x.gap)}`];
  const why = x => x.none && !(x.hot.on && x.hot.ok) ? weak(x) ? '통하던 조건이 최근 약해져 값을 적지 않습니다.' : '이 회사의 과거에서는 통한다고 확인된 조건이 아직 없습니다.' : quick(x) ? `${MO[quick(x).k][0]}. ${MO[quick(x).k][1]}.` : soft(x) ? x.state === 'buy' ? `${NAME[x.rule].replace('빠졌을 때', '빠졌습니다')}.` : held(x) ? `${md(x.open.d)}에 샀다고 치면 ${sg(x.open.r)}. ${usd(x.out)} 위로 마감하면 반등한 것으로 봅니다.` : `${usd(x.line)} 아래로 마감하면 조건에 닿습니다.` : x.state === 'buy' ? `${NAME[x.rule].replace('빠졌을 때', '빠져서')} 사는 사인이 켜졌습니다. ${x.off < -.05 ? `1년 고점보다 ${pc(-x.off)} 낮습니다.` : ''}`
    : x.state === 'sell' ? `${md(x.open.d)}에 샀다면 ${sg(x.open.r)}입니다. 기다리던 되돌림이 왔습니다.`
    : held(x) ? `${md(x.open.d)}에 사인대로 샀다면 ${sg(x.open.r)}입니다. ${x.open.r < -.1 ? '크게 물린 자리입니다. ' : ''}${usd(x.out)} 위로 마감하면 팝니다.`
    : x.hot.on && x.hot.ok ? x.hot.wk ? `주봉이 ${x.hot.wk}주째 과열. 석 달 안에 5% 빠진 때 ${pc(x.hot.hit)}, 보통 ${pc(x.hot.base)}. 가진 것을 팔 근거는 아닙니다.` : `요 며칠 거의 오르기만 함. 이 뒤 5일은 평균 ${sg(x.hot.avg)}, 보통은 ${sg(x.hot.any)}. 팔 근거는 아님.`
    : `${usd(x.line)} 아래로 마감하면 ${x.trust > 1 ? '살 때입니다.' : x.trust ? '살펴볼 때입니다.' : '지켜봅니다.'} ${x.off < -.05 ? `1년 고점보다 ${pc(-x.off)} 낮습니다.` : '1년 고점에 가깝습니다.'}`;
  const CW = ['없음', '아주 작음', '작음', '보통', '큼'], bars = n => `<em class="cf" role="img" aria-label="확신 네 칸 중 ${n}칸">${[1, 2, 3, 4].map(i => `<u class="${i <= n ? 'k' : i === 4 ? 'z' : ''}"></u>`).join('')}</em>`, isHot = x => !held(x) && x.hot.on && x.hot.ok, cn = x => isHot(x) ? stop(x) : sure(x);
  const base = x => `확신 ${bars(cn(x))}`;
  const spark = x => { const c = x.c, v = held(x) ? x.out : x.none || x.hot.on && x.hot.ok || quick(x) ? null : x.line, far = v && Math.abs(v / x.price - 1) > .2, all = v && !far ? [...c, v] : c, a = Math.min(...all), b = Math.max(...all), Y = q => 5 + (b - q) / (b - a || 1) * 46, X = i => 2 + i / (c.length - 1) * 190; return `<svg viewBox="0 0 200 56" preserveAspectRatio="none" aria-hidden="true">${v && !far ? `<path d="M2 ${Y(v).toFixed(1)}H198" stroke="${held(x) ? 'var(--ink)' : x.trust ? 'var(--buy)' : '#8A99A3'}" stroke-width="2" stroke-dasharray="5 4" vector-effect="non-scaling-stroke"/>` : ''}<path d="M${c.map((q, i) => X(i).toFixed(1) + ' ' + Y(q).toFixed(1)).join('L')}" fill="none" stroke="var(--ink)" stroke-width="2" stroke-linejoin="round" vector-effect="non-scaling-stroke"/></svg>` };
  const card = x => { const [k, s] = say(x); return `<button type="button" class="cd ${k}${x.state === 'buy' && x.trust > 1 ? ' sure' : ''}" data-t="${esc(x.t)}"><span class="h"><b>${esc(x.ko)}</b><span>${usd(x.price)}</span></span><span class="do">${esc(x.does)}</span>${spark(x)}<strong>${s}${soft(x) ? '<em class="wk">근거 약함</em>' : ''}</strong><span class="w">${why(x)}</span>${soft(x) ? '' : `<span class="f"><i>${base(x)}</i><i>${!held(x) && x.hot.on && x.hot.ok ? x.hot.wk ? '100곳에서 161번' : `이런 날 ${x.hot.n}번 중 ${x.hot.up}번 오름` : quick(x) ? `${quick(x).n}번 중 ${quick(x).up}번 오름` : x.rec ? `최근 ${x.rec[0]}번 중 ${x.rec[1]}번 오름` : ''}</i></span>`}</button>` };
  const head = f => `<header><a href="/">가판대</a><h1>Seoks Call</h1><i>미국 ${md(D.asof)} 종가</i>${f ? '' : '<div class="find"><input type="search" placeholder="회사 찾기" aria-label="회사 찾기"><div class="hits" hidden></div></div>'}${f ? '<button type="button" data-home>처음 화면</button>' : ''}<a href="screen.html" aria-label="조건으로 고르기"><span style="color:inherit">조건으로 </span>고르기</a><button type="button" data-chart>차트와 보조지표</button></header>`;

  // 확인된 회사(show)가 하나도 없으면 「사」, 「말아」라는 말을 쓰지 않는다. TEST는 1/1에 잰 [회사 수, 진짜에서 통한 수, 가짜 30벌에서 통한 수의 평균](장부 plan/fake.py). 목록이 500곳으로 늘면 500곳에서 잰 수를 쓴다
  const TEST = () => D.list.length > 200 ? [500, 140, 109] : [100, 39, 24], NM = () => D.list.some(x => x.show) ? { buy: '사', sell: '말아', b: '지금 켜진 곳부터, 확신이 큰 차례', s: '팔 값이 가까운 곳부터, 확신이 큰 차례' } : { off: 1, buy: '빠지면 볼 곳', sell: '반등 대기', b: '조건에 닿은 곳부터', s: '반등이 가까운 곳부터' };

  function home() {
    now = null; document.title = 'Seoks Call';
    const B = buys(), S = sells(), N = rest(), bySec = N.length > 100 && N.every(x => x.sec), col = (k, n, L, t) => `<section class="${k}"><h2>${n}<span>${t}</span></h2><div class="cds">${(open[k] ? L : L.slice(0, 6)).map(card).join('')}</div>${L.length > 6 ? `<button type="button" class="more" data-more="${k}">${open[k] ? '여섯 곳만 보기' : `${L.length - 6}곳 더 보기`}</button>` : ''}</section>`;
    root.innerHTML = head() + `<div class="home2">${NM().off ? `<p class="tell"><b>지금 「사」나 「말아」라고 말할 만큼 확인된 회사는 없습니다.</b> 모두 <b>근거 약함</b>으로 적습니다.</p>` : ''}<div class="cols">${col('buy', NM().buy, B, NM().b)}${col('sell', NM().sell, S, NM().s)}</div><div class="foot"><p class="note">${NM().off ? '<b>조건</b>은 그 회사 주가가 평소보다 급하게 빠진 자리입니다. 그림의 점선은 조건에 닿거나 반등한 것으로 보는 값입니다.' : '<b>확신 네 칸</b>은 이 말을 얼마나 믿을지입니다. 지난 성적으로는 세 칸까지만 차고, 점선 칸은 앞으로 실제로 맞혀야 찹니다. 「팔 값」은 여기 사인대로 산 것의 이야기입니다. 그림의 점선은 살 값이나 팔 값입니다.'}</p>${N.length ? `<button type="button" class="more" data-more="rest" aria-expanded="${open.rest}">${open.rest ? '접기' : `값을 적지 않는 회사 ${N.length}곳`}</button>` : ''}</div>${N.length && open.rest ? `<div class="rest"><p>사라고도, 말라고도 하지 않는 곳입니다. 이름을 누르면 시험한 기록을 봅니다.${N.some(gone) ? ' 「팔 값 없앰」은 전에 「말아」에서 팔 값을 적던 곳입니다.' : ''}</p>${(bySec ? [...new Set(N.map(x => x.sec))].map(k => [k, N.filter(x => x.sec === k).sort((a, b) => (b.cap || 0) - (a.cap || 0))]).sort((a, b) => b[1].length - a[1].length) : [[1, '통하던 조건이 최근 약해진 곳'], [0, '확인된 조건이 없는 곳']].map(([k, h]) => [h, N.filter(x => !!weak(x) === !!k)]).filter(v => v[1].length)).map(([h, M]) => { const B = `<div>${M.map(x => `<button type="button" data-t="${esc(x.t)}">${esc(x.ko)}${weak(x) && bySec ? '<small>최근 약해짐</small>' : gone(x) ? '<small>팔 값 없앰</small>' : ''}</button>`).join('')}</div>`; return bySec ? `<details name="sec"><summary><b>${esc(h)}</b> ${M.length}곳<i>${M.slice(0, 3).map(x => esc(x.ko)).join(', ')}</i></summary>${B}</details>` : `<p class="g"><b>${h} ${M.length}곳</b></p>${B}` }).join('')}</div>` : ''}</div>`; ahead();
  }

  const row = x => { const [k, s] = say(x); return `<button type="button" class="r${x.t === now ? ' on' : ''}" data-t="${esc(x.t)}"><p><b>${esc(x.ko)}</b><span class="a ${k}">${s}</span></p><p class="s"><span>${esc(x.does)}</span>${x.rec && !mute(x) ? `<i aria-label="최근 ${x.rec[0]}번 중 ${x.rec[1]}번 오름">${[...Array(x.rec[0])].map((_, i) => `<u class="${i < x.rec[1] ? 'f' : ''}"></u>`).join('')}</i>` : ''}</p></button>` };
  const hit = w => D.list.filter(x => x.t.toLowerCase().startsWith(w) || x.ko.toLowerCase().includes(w) || w.length > 1 && (x.does || '').toLowerCase().includes(w)).sort((a, b) => (b.t.toLowerCase() === w) - (a.t.toLowerCase() === w) || (b.cap || 0) - (a.cap || 0));
  function list(word = '') {
    const w = word.trim().toLowerCase(), L = w ? hit(w) : side === 'buy' ? buys() : side === 'rest' ? rest() : sells(), N = rest().length;
    let g = ''; $('.ls').innerHTML = L.map(x => { const h = w || side === 'sell' ? '' : x.none ? weak(x) ? '통하던 조건이 최근 약해진 곳' : '확인된 조건이 없는 곳' : '', o = h && h !== g ? `<h3>${h}</h3>` : ''; g = h; return o + row(x) }).join('') || '<p class="s" style="padding:16px">그런 회사가 없습니다</p>'; if (!w && side !== 'rest' && N) $('.ls').insertAdjacentHTML('beforeend', `<button type="button" class="more" data-side="rest">값을 적지 않는 회사 ${N}곳</button>`);
    root.querySelectorAll('[data-side]').forEach(b => b.setAttribute('aria-pressed', !w && b.dataset.side === side));
  }

  function after(x,w){const bx=$('.after').getBoundingClientRect(),W=Math.round(bx.width),H=Math.round(bx.height),C=w.cases,wz=C.reduce((a,z)=>Math.min(...z.path)<Math.min(...a.path)?z:a),K=w.days[3],T=Math.max(K,wz.path.length-1,held(w)?w.open.days:0),qq=(a,p)=>{a=a.slice().sort((x,y)=>x-y);return a[Math.floor(p*(a.length-1))]},B=[.1,.25,.5,.75,.9].map(p=>[...Array(K+1)].map((_,k)=>qq(C.map(z=>z.path[Math.min(k,z.path.length-1)]),p))),own=held(w)&&x.d.includes(w.open.d)?x.c.slice(x.d.indexOf(w.open.d)).map(v=>(v/w.open.p-1)*100):null,lo=Math.min(...wz.path,...B[0],...(own||[]))*1.12,hi=Math.max(...B[4],...wz.path,...(own||[]))*1.15+2,l=4,rr=4,b=22,X=k=>l+k/T*(W-l-rr),Y=v=>6+(hi-v)/(hi-lo)*(H-6-b),P=a=>a.map((v,k)=>X(k).toFixed(1)+' '+Y(v).toFixed(1)),F=(u,d)=>'M'+P(u).join('L')+'L'+P(d).reverse().join('L')+'Z',mi=wz.path.indexOf(Math.min(...wz.path)),tx=(X0,Y0,t,c,e)=>`<text x="${X0}" y="${Y0}" text-anchor="${e||'start'}" style="font-size:13px;font-weight:700;fill:${c}">${t}</text>`,md=B[2][K];
  return`<svg viewBox="0 0 ${W} ${H}"><path d="${F(B[4],B[0])}" fill="#E3EAEE"/><path d="${F(B[3],B[1])}" fill="#C3D0D8"/><path d="M${l} ${Y(0)}H${W-rr}" stroke="${x.grade?'var(--buy)':'#8A99A3'}" stroke-width="2"/><path d="M${P(wz.path).join('L')}" fill="none" stroke="var(--dn)" stroke-width="1.8"/><path d="M${P(B[2]).join('L')}" fill="none" stroke="var(--ink)" stroke-width="3"/><circle cx="${X(K)}" cy="${Y(md)}" r="4.5" fill="var(--ink)"/><circle cx="${X(mi)}" cy="${Y(wz.path[mi])}" r="4" fill="var(--dn)"/>${own?`<path d="M${P(own).join('L')}" fill="none" stroke="var(--buy)" stroke-width="3.5"/><circle cx="${X(own.length-1)}" cy="${Y(own.at(-1))}" r="5" fill="var(--buy)"/>${tx(X(own.length-1)+(own.length>T*.6?-9:9),(q=>Math.abs(q-Y(wz.path[mi])-4)<18?Y(wz.path[mi])-16:q)(Math.min(H-b-4,Y(own.at(-1))+(own.at(-1)<md?18:-10))),'이번 '+sg(own.at(-1)/100),'var(--buy)',own.length>T*.6?'end':'start')}`:''}${tx(Math.min(X(K)+9,W-104),Math.max(13,Y(md)-8),'한가운데 '+sg(md/100),'var(--ink)')}${X(mi)<W*.55?tx(X(mi)+9,Y(wz.path[mi])+4,'가장 나빴던 때 '+sg(wz.path[mi]/100),'var(--dn)'):tx(X(mi)-9,Y(wz.path[mi])+4,'가장 나빴던 때 '+sg(wz.path[mi]/100),'var(--dn)','end')}<text x="${l}" y="${H-5}" class="t2">${by.get(x.t).show?'산 날':'그날'}</text><text x="${X(K)}" y="${H-5}" text-anchor="${K>T-3?'end':'middle'}" class="t2">${K}일 뒤</text>${tx(W-rr,Y(0)+(Y(md)-8<Y(0)-24||Y(md)-8>Y(0)+14?-6:16),by.get(x.t).show?'산 값':'그날 값',x.grade?'var(--buy)':'var(--sub)','end')}${T-K>9?`<text x="${W-rr}" y="${H-5}" text-anchor="end" class="t2">${T}일 뒤</text>`:''}<style>.t2{font-size:13px;fill:#526370}</style></svg>`}

  // 왜 지금인가(12/31 22:59 석스님 "같은 자리라는게 어떤걸 보고 같은 자리라고 하는지..왜 지금인지"). 회사마다 실제 숫자로만 쓴다
  const mid = a => { a = a.slice().sort((p, q) => p - q); return a[a.length >> 1] }, yr = s => `${s.slice(0, 4)}년 ${+s.slice(5, 7)}월`;
  function reason(x, w, z0) {
    const C = w.cases, own = held(w), R_ = x.rule === 'R', y = w.y[2] || w.y[1], Q = quick({ ...z0, more: x.more }), hot = x.hot.on && x.hot.ok && w.state === 'wait', L = [], put = (h, t, f = '') => L.push(`<div class="wy"><b>${h}</b><p>${t}</p>${f}</div>`);
    if (hot) {
      put('오늘', x.hot.wk ? `주마다 본 주가가 ${x.hot.wk}주째 과열입니다.` : `이틀 새 ${ab(x.c.at(-1) / x.c.at(-3) - 1)} 올랐고, 요 며칠 거의 오르기만 했습니다.`);
      put('같은 자리란', x.hot.wk ? '값이 아니라 <b>오른 모양이 같은 때</b>입니다. 여러 주 동안 거의 오르기만 한 것이 3주 넘게 이어진 때입니다. <i>주봉 RSI(14)로 찾음</i>' : '값이 아니라 <b>오른 모양이 같은 날</b>입니다. 요 며칠 거의 오르기만 한 첫날을 찾습니다. <i>RSI(2)로 찾음</i>');
      put('그 뒤', x.hot.wk ? `큰 회사 100곳에서 161번 있었고, 석 달 안에 5% 빠진 때가 ${pc(x.hot.hit)}였습니다. 보통 때는 ${pc(x.hot.base)}입니다.` : `${x.hot.n}번 있었고 5일 뒤 평균 <b>${sg(x.hot.avg)}</b>입니다. 아무 날에 샀을 때의 <b>${sg(x.hot.any)}</b>보다 못했습니다.`);
      put('안 통한 때', x.hot.wk ? '팔고 기다린 쪽은 오히려 손해였습니다. 새로 사는 것만 미룹니다.' : `${x.hot.n}번 가운데 ${x.hot.up}번은 그래도 올랐습니다. 가진 것을 팔 근거는 아닙니다.`);
      return ['왜 새로 사지 말라나', L.join('')];
    }
    if (z0.none && weak(z0)) {
      const av = y => `한 번 평균 <b>${sg(y[2])}</b>, 아무 날에 샀다면 <b>${sg(y[3])}</b>`, K = Object.keys(x.rules).filter(k => x.rules[k].ok), nm = k => k === 'R' ? '급하게 빠진 뒤' : '20일 띠 아래';
      put('통했던 것', `이 회사에서는 ${K.map(nm).join('와 ')}에 사는 것이 지난 두 시기 모두에서 통했습니다.`);
      for (const k of K) { const [y1, , y5] = x.rules[k].y, rc = x.rules[k].rec; put(K.length > 1 ? nm(k) : '기록', `${y5 ? `5년 동안 ${y5[0]}번 가운데 <b>${y5[1]}번</b> 올랐고 ${av(y5)}입니다. ` : ''}${y1 ? `최근 1년은 ${y1[0]}번 가운데 <b>${y1[1]}번</b>, ${av(y1)}입니다. ` : ''}${rc ? `최근 ${rc[0]}번 가운데 <b>${rc[1]}번</b> 올랐습니다.` : ''}`) }
      const bad = k => { const { y, rec } = x.rules[k], ex = y.reduce((a, z, i) => a + (z && z[0] >= 3 ? [50, 30, 20][i] * (z[2] - z[3]) : 0), 0); return [ex < -1e-9 && '최근 1년에 가장 큰 무게를 두고 세면 아무 날보다 못합니다.', rec && rec[1] * 2 < rec[0] && '최근 12번 가운데 절반도 오르지 못했습니다.'].filter(Boolean).join(' ') };     // 실제로 걸린 기준만
      put('판단', `${K.map(k => `${K.length > 1 ? (k === 'R' ? '급하게 빠진 뒤는 ' : '20일 띠 아래는 ') : ''}${bad(k)}`).join(' ')} 그래서 살 값과 팔 값을 적지 않습니다.`);
      if (x.rules[x.rule]?.open) put('앞선 사인', `${md(x.rules[x.rule].open.d)}에 산 것으로 세던 사인은 그때도 확신이 작아 사라고 하지 않던 것입니다. 그래서 팔 값도 적지 않습니다.`);
      return ['왜 값을 적지 않나', L.join('')];
    }
    if (z0.none) {
      const two = ['R', 'B'].map(k => [k, x.rules[k]?.y?.[2] || x.rules[k]?.y?.[1]]).filter(v => v[1]);
      put('왜', '여러 회사를 모아서 통한 조건이라도, 이 회사의 과거에서 확인되지 않으면 사고파는 근거로 쓰지 않습니다.');
      two.forEach(([k, y]) => put(k === 'R' ? '급하게 빠진 뒤' : '20일 띠 아래', `5년 동안 ${y[0]}번 가운데 <b>${y[1]}번</b> 올랐습니다. 한 번 평균 <b>${sg(y[2])}</b>, 아무 날에 샀다면 <b>${sg(y[3])}</b>입니다.`));
      put('판단', '지난 두 시기 모두에서 아무 날보다 뚜렷하게 나은 것만 확인된 조건으로 봅니다. 둘 다 여기에 들지 못했습니다.');
      const was = ['R', 'B'].map(k => x.rules[k]?.open).find(Boolean); if (was) put('앞선 사인', `${md(was.d)}에 산 것으로 세던 사인도 확인된 조건이 아니었습니다. 그래서 팔 값도 적지 않습니다.`);
      return ['왜 값을 적지 않나', L.join('')];
    }
    if (Q) {
      put('오늘', MO[Q.k][0] + '.'); put('할 일', MO[Q.k][1] + '입니다. 아래 계획과는 다른 규칙입니다.');
      put('그 뒤', `${Q.n}번 가운데 ${Q.up}번(${pc(Q.up / Q.n)}) 올랐고 아무 날은 ${pc(Q.base)}입니다. 한 번 평균은 <b>${sg(Q.avg)}</b>입니다.`); put('안 통한 때', `${Q.n - Q.up}번은 잃었습니다. 여러 규칙 가운데 고른 것이라 확신은 아주 작습니다.`);
      return ['왜 지금인가', L.join('')];
    }
    const f = C.filter(z => z.f != null).map(z => z.f), m = f.length ? mid(f) : null, what = R_ ? '이틀 새' : '20일 평균보다', low = v => R_ ? `${ab(v)} ${v < 0 ? '빠졌' : '올랐'}` : `${ab(v)} ${v < 0 ? '낮' : '높'}`;
    // 이번에 빠진 폭과 지난 자리들의 폭. 점 하나가 한 번
    const fl = own ? null : w.fall, dots = f.length && m != null ? (() => { const all = [...f, fl ?? 0, 0], lo = Math.min(...all), hi = Math.max(...all), X = v => 6 + (v - lo) / (hi - lo || 1) * 288; return `<svg viewBox="0 0 300 18" preserveAspectRatio="none" aria-hidden="true"><path d="M6 9H294" stroke="#D5DDE3" stroke-width="2"/>${f.map(v => `<path d="M${X(v).toFixed(1)} 4V14" stroke="#7F96A3" stroke-width="2" opacity=".55"/>`).join('')}${fl != null ? `<path d="M${X(fl).toFixed(1)} 1V17" stroke="var(--buy)" stroke-width="5"/>` : ''}</svg><small>세로줄 하나가 지난 한 번${fl != null ? `, ${soft(z0) ? '굵은 줄이' : '초록이'} 이번. 왼쪽일수록 많이 빠진 것` : ''}</small>` })() : '';
    const u = m == null ? '' : ` 지난 ${f.length}번은 보통 ${ab(m)} ${R_ ? '빠진 뒤였' : '낮았'}습니다.`;
    if (own) put(soft(z0) ? '샀다고 치면' : '산 날', `${md(w.open.d)} 아침 ${usd(w.open.p)}입니다. ${w.open.days}일째 <b class="${w.open.r > 0 ? 'ok' : 'no'}">${sg(w.open.r)}</b>입니다.`);
    else put('오늘', w.state === 'buy' ? `${what} ${low(w.fall)}습니다.${!soft(z0) && y && y[1] * 2 > y[0] ? ' 이렇게 빠진 뒤에는 되오른 적이 더 많았습니다.' : ''}` : `${what} ${low(w.fall)}습니다. ${ab(w.gap)} 더 내려 ${usd(w.line)} 아래로 마감하면 같은 자리입니다.`);
    put('같은 자리란', (R_ ? '값이 아니라 <b>빠진 모양이 같은 날</b>입니다. 요 며칠 거의 내리기만 한 날을 찾습니다.' : '값이 아니라 <b>빠진 모양이 같은 날</b>입니다. 20일 평균에서 평소보다 훨씬 아래로 떨어진 날을 찾습니다.') + u + (R_ ? ' <i>RSI(2)로 찾음</i>' : ' <i>볼린저밴드로 찾음</i>'), dots);
    if (y) put('그 뒤', `5년 동안 ${y[0]}번 가운데 <b>${y[1]}번(${pc(y[1] / y[0])})</b> 올랐습니다. 한 번 평균 <b>${sg(y[2])}</b>, 아무 날에 사서 같은 기간 들면 <b>${sg(y[3])}</b>입니다.`);
    const bad = C.length ? C.reduce((a, z) => z.r < a.r ? z : a) : null;
    if (y && bad) put('안 통한 때', `${y[0] - y[1]}번은 잃었습니다. ${yr(bad.d)}이 가장 나빠 ${soft(z0) ? '끝에는' : '팔고 나니'} <b class="no">${sg(bad.r)}</b>였습니다.${!x.grade && !soft(z0) ? ' 아무 날보다 낫다는 것이 확인되지 않아 사지 않고 봅니다.' : ''}`);
    if (soft(z0)) put('얼마나 믿나', `<b>근거가 약합니다.</b> 가짜 주가에서도 ${TEST()[0]}곳 중 평균 ${TEST()[2]}곳이 통한 것처럼 나왔습니다(진짜는 ${TEST()[1]}곳). ${w.fz ? `이 회사는 가짜 30벌 중 ${w.fz}벌이 이만큼 좋았습니다.` : w.fz == null ? '' : `이 회사만 보면 드물지만, ${TEST()[0]}곳을 한꺼번에 재면 우연히도 나옵니다.`}`);
    return [soft(z0) ? '어떤 자리인가' : own ? '왜 이 값에 파나' : w.state === 'buy' ? '왜 지금인가' : '왜 아직 아닌가', L.join('')];
  }
  let T1 = null, T2 = null;   // TOP100에 분석이 있는 회사. 새 쪽이 있으면 그쪽, 없으면 앞선 보고서
  const top = t => T1?.has(t) ? `/top100/c/${encodeURIComponent(t)}.html` : T2?.has(t) ? `/top100/?all#co-${encodeURIComponent(t.toLowerCase())}` : '';
  const link = () => { const a = $('.tl'); if (!a || !now) return; const h = top(now); a.hidden = !h; if (h) a.href = h; daily(a) };
  // 그 옆에 Seoks Daily가 이 회사를 다룬 글(풀에서 읽음). 답과 값에는 쓰지 않는다
  const daily = a => { let b = $('.td'); if (!b) { b = document.createElement('button'); b.type = 'button'; b.className = 'tl td'; b.hidden = true; b.style.cssText = 'border:0;background:none;padding:0;font:inherit;font-weight:700;line-height:44px;cursor:pointer'; a.after(b) } if (b.dataset.t !== now) { b.dataset.t = now; window.fromDaily?.(now, b, by?.get(now)?.ko, null, 'tech') } };
  const names = u => fetch(u).then(r => r.ok ? r.json() : null).then(j => new Set(Array.isArray(j) ? j.map(v => v.t || v) : Object.keys(j || {}))).catch(() => null);
  Promise.all([names('/top100/c/list.json'), names('/top100/data/reports.json')]).then(r => { [T1, T2] = r; link() });
  let view = 'case';

  // 누른 즉시 이름과 답과 차트부터. 앞 회사의 내용은 남기지 않는다
  const nav = x => `<nav><button type="button" class="pick">${esc(x.ko)}<em>다른 회사 ▾</em></button><div class="tp"><div class="sw"><button type="button" data-side="buy">${NM().buy}</button><button type="button" data-side="sell">${NM().sell}</button></div><input type="search" placeholder="회사 이름이나 티커" aria-label="회사 찾기"><p class="hd"><span>하는 일</span><span>칸은 최근 12번 가운데 오른 수</span></p></div><div class="ls"></div></nav>`;
  const frame = (x, main) => { const n = $('nav'); if (!n) root.innerHTML = head(1) + `<div class="wrap">${nav(x)}<main></main></div>`; else { n.classList.remove('open'); n.querySelector('.pick').firstChild.data = x.ko; n.querySelector('input').value = '' } const m = $('main'); if (m.dataset.t !== x.t) { m.scrollTop = 0; m.dataset.t = x.t } m.innerHTML = main };
  const name = x => `<small>${esc(x.ko)}${x.ko === x.t ? '' : ' ' + esc(x.t)}<span class="do2">${esc(x.does)}</span></small>`, price = x => `<div class="px"><b>${usd(x.price)}</b><span style="color:var(--${x.chg > 0 ? 'up' : 'dn'})">${x.chg > 0 ? '▲' : '▼'} ${sg(x.chg)}</span><small class="dt">${md(x.date || D.asof)} 종가</small></div>`;
  // 차트가 답보다 새 날짜까지 왔으면 그렇다고 적는다
  const late = (d, el) => o => { const e = $('.late'); if (!e || el !== $('.big')) return; e.hidden = o.asof <= d; if (o.asof > d) e.textContent = `답은 ${md(d)} 종가로 낸 것입니다. 차트는 ${md(o.asof)}(${usd(o.px)})까지이고 새 답은 셈하는 중입니다` };
  const onrow = () => { const e = $('.r.on'), L = $('.ls'); if (!e) return; const y = e.offsetTop - L.offsetTop; if (y < L.scrollTop || y + e.offsetHeight > L.scrollTop + L.clientHeight) L.scrollTop = Math.max(0, y - 200) };
  function shell(z) {
    now = z.t; draw = null; side = sideOf(z); document.title = z.ko + ' - Seoks Call'; const [k, s] = say(z);
    frame(z, `<div class="top"><div>${name(z)}<h2><em class="${k}">${s}</em></h2><div class="ev"><span>${soft(z) ? '<b class="wk">근거 약함, 참고만</b>' : `확신 ${bars(cn(z))} <b>${CW[cn(z)]}</b>`}</span><a class="tl" hidden>기업 분석 보기</a></div></div>${price(z)}</div><p class="late" hidden></p><div class="rail card"></div><div class="card big"></div><div class="plan sk">${'<div class="st"></div>'.repeat(z.passed ? 4 : 1)}</div><div class="low sk">${'<div class="card"></div>'.repeat(3)}</div>`);
    list(); link(); onrow(); const el = $('.big'); window.TECH?.mount(el, z.t, { cases: [], lines: [], date: D.asof, now: null, tip: ' ', on: late(D.asof, el) });
  }
  async function firm(t) {
    const me = ++seq, z1 = by.get(t); if (!GOT.has(t)) shell(z1);
    const x = GOT.get(t) || await get(t); if (me !== seq) return;
    if (!x) { const e = $('.low.sk'); if (e) e.innerHTML = '<div class="card"><h3>자세한 내용을 받지 못했습니다</h3><p class="s">목록에서 이 회사를 다시 눌러 주세요.</p></div>'; $('.plan.sk')?.remove(); return }
    now = t; const z0 = by.get(t); side = sideOf(z0); document.title = x.ko + ' - Seoks Call';
    const heat = x.heat ??= x.hot.on && x.hot.ok ? x.hot.wk ? `주마다 본 주가가 ${x.hot.wk}주째 과열입니다. 큰 회사 100곳을 모아 보면 이 뒤 석 달 안에 5% 빠진 때가 ${pc(x.hot.hit)}, 보통은 ${pc(x.hot.base)}였습니다.` : `요 며칠 거의 오르기만 했습니다. 이 회사에서 이런 날 뒤 5일은 평균 ${sg(x.hot.avg)}, 아무 날은 ${sg(x.hot.any)}였습니다.` : ''; if (x.hot.on) x.hot = { ...x.hot, on: false };
    const sf = soft(z0), nov = bare(z0), w = nov ? { ...x.rules[x.rule], state: 'wait' } : x.rules[x.rule], er = x.er && x.er > x.date ? x.er : null, hot = x.hot.on && x.hot.ok && w.state === 'wait';
    const own = held(w), Q = quick({ ...z0, more: x.more }), hd = Q ? `<em class="buy">${Q.k === 'N' ? '하루만' : '닷새만'} 들 자리</em>를 살펴볼 때입니다` : sf ? w.state === 'buy' ? '평소보다 급하게 빠졌습니다' : w.state === 'sell' ? w.open.r < 0 ? '조금 되올랐지만 처음보다 아래입니다' : '빠졌다가 반등했습니다' : own ? `반등을 기다리는 중입니다. ${usd(w.out)} 위가 반등한 값입니다` : `${usd(w.line)} 아래로 마감하면 조건에 닿습니다` : w.state === 'sell' ? '샀다면 다음 날 아침에 파는 자리입니다' : own ? `샀다면 ${usd(w.out)} 위로 마감할 때 팝니다` : hot ? `지금은 새로 사지 말 때입니다` : z0.none ? weak(z0) ? '통하던 조건이 최근 약해졌습니다' : '이 회사에서 확인된 조건이 아직 없습니다' : !x.grade ? '살 값을 아직 모릅니다' : w.state === 'buy' ? `<em class="buy">${x.grade > 1 ? '지금이 살 때' : '지금 살펴볼 때'}</em>입니다` : `아직 아닙니다. <em class="buy">${usd(w.line)} 아래로 마감하면</em> ${x.grade > 1 ? '살 때' : '살펴볼 때'}`;
    const y = w.y[0], rec = w.cases.slice(-12).reverse(), all = rec.flatMap(z => z.path), MA = Math.max(...all), MI = Math.min(...all);
    const mini = z => { const p = z.path, X = i => 4 + i / Math.max(1, p.length - 1) * 112, Y = v => 6 + (MA - v) / (MA - MI || 1) * 30, k = z.r > 0 ? 'up' : 'dn'; return `<button type="button" class="mn" data-case="${z.d}" aria-label="${ym(z.d)}${nov || sf ? ' 뒤' : '에 샀다면'} ${sg(z.r)}, 차트에서 보기"><svg viewBox="0 0 120 42" preserveAspectRatio="none"><path d="M4 ${Y(0)}H116" stroke="#C6D1D8" stroke-dasharray="3 3"/><path d="M${p.map((v, i) => X(i).toFixed(1) + ' ' + Y(v).toFixed(1)).join('L')}" fill="none" stroke="var(--${k})" stroke-width="2.4" vector-effect="non-scaling-stroke"/></svg><span><b class="${z.r > 0 ? 'ok' : 'no'}">${sg(z.r)}</b></span><span>${ym(z.d)}</span></button>` };
    // 바깥에서 먼저 움직인 신호: 켜진 것 먼저, 그다음 아무 날과 차이가 큰 차례. 사는 쪽과 파는 쪽을 하나씩은 보인다
    const ed = r => r.k / r.n - r.any, ou = (x.outer || []).filter(r => r.n >= 8 && ed(r) >= .1).sort((a, b) => (b.age === 1) - (a.age === 1) || ed(b) - ed(a)), pk = ou.slice(0, 3), miss = ['up', 'down'].map(s => !pk.some(r => r.side === s) && ou.find(r => r.side === s)).find(Boolean); if (miss) pk.splice(1, 2, miss, ...pk.slice(1, 2)); const both = ['up', 'down'].every(s => pk.some(r => r.age === 1 && r.side === s));
    const oi = r => { const u = r.k / r.n, X = v => 5 + v * 94, c = r.side === 'up' ? 'up' : 'dn', one = r.age === 1, col = one ? `var(--${c})` : '#8A99A3'; return `<div class="sg${one ? '' : ' off'}"><span><b>${esc(r.easy)}</b></span><svg viewBox="0 0 104 16" aria-hidden="true"><path d="M5 8H99" stroke="#D5DDE3" stroke-width="4" stroke-linecap="round"/><path d="M${X(r.any)} 8H${X(u)}" stroke="${col}" stroke-width="4"/><path d="M${X(r.any)} 1V15" stroke="var(--ink)" stroke-width="2"/><circle cx="${X(u)}" cy="8" r="5" fill="${col}"/></svg><span>${one ? '<b>막 켜짐</b>. ' : r.age ? r.age + '일째. ' : '꺼짐. '}${r.h}일 ${r.w ? `안에 ${r.w}% ` : '뒤 '}${r.side === 'up' ? '오름' : '내림'} <b class="${one ? c === 'up' ? 'ok' : 'no' : ''}">${pc(u)}</b>(${r.n}번 중 ${r.k}번), 평소 ${pc(r.any)}</span></div>` };
    // 조건을 둘에서 넷까지 겹쳐 찾은 기록의 수(1/1 20:25 석스님 "조건을 중첩해서 확률을 더 높일 수 있을지 찾아봐"). [기록 수, 오늘 켜진 오름, 내림]. 조건의 글은 이 화면에 오지 않는다. 켜진 수를 굵게 하거나 색을 넣지 않는다(디자인팀: 사라는 말로 읽힘)
    const [sn, su, sd] = x.stack || [0], stk = sn ? `<div class="pe"><b>겹쳐 찾은 기록</b><span>${sn}개. ${su || sd ? `오늘 켜진 것 ${su && sd ? `${su + sd}개(오름 ${su}, 내림 ${sd})` : `${su ? '오름' : '내림'} ${su || sd}개`}.` : '오늘 켜진 것은 없습니다.'} 많은 조건을 대 보고 고른 것이라 맞는지는 1월부터 채점하는 중입니다.</span></div>` : '';
    const peer = x.peers.map(p => by.get(p)).filter(Boolean).slice(0, 3);
    const st = (c, h, b, s) => `<div class="st" style="--c:var(--${c})"><h3>${h}</h3><b>${b}</b><span>${s}</span></div>`, far = `지금보다 ${ab(w.gap)} 낮습니다.`;
    const wy = reason(x, w, z0);
    frame(x, `<div class="top"><div>${name(x)}<h2>${hd}</h2><div class="ev"><span${hot || nov ? ' hidden' : ''}>최근 ${rec.length}번 <i>${w.cases.slice(-12).map(z => `<u class="${z.r > 0 ? 'f' : 'x'}"></u>`).join('')}</i> <b>${w.rec[1]}번 오름</b></span><span${sf ? ' hidden' : ''}>확신 ${bars(cn(z0))} <b>${CW[cn(z0)]}</b> <span class="zz">점선 칸은 앞으로 실제로 맞히면 채움</span></span>${sf ? '<span><b class="wk">근거 약함, 참고만</b></span>' : ''}<a class="tl" hidden>기업 분석 보기</a></div></div>${price(x)}</div><p class="late" hidden></p>
<div class="rail card"></div><div class="card big"></div>
${nov ? `<div class="plan one">${st('wait', '사고파는 값', '적지 않습니다', Q ? '오늘 켜진 자리는 값이 아니라 날로 사고팝니다. 왼쪽 아래에 적었습니다.' : hot ? '이 회사의 지난 주가로 통한다고 확인된 조건이 생기면 그때 값을 적습니다.' : weak(z0) ? '다시 적을 날은 정해져 있지 않습니다.' : '이 회사의 지난 주가로 통한다고 확인된 조건이 생기면 그때 값을 적습니다.')}</div>` : sf ? `<div class="plan">${st('wait', '1. 조건에 닿는 값', usd(w.line) + ' 아래', w.state === 'buy' ? `${md(x.date)} 마감에서 닿았습니다.` : `닿아도 ${w.gap < 0 ? far : ''}`)}${st('wait', '2. 반등하기까지', `보통 ${w.days[1]}일`, `열에 아홉은 ${w.days[3]}일 안에 끝났습니다.${er ? ` 다음 실적은 ${md(er)}.` : ''}`)}${st('wait', '3. 반등한 값', usd(w.out) + ' 위', '파는 값으로 확인된 것은 아닙니다. 날마다 바뀝니다.')}${st('dn', '4. 그사이 더 빠진 폭', `열에 한 번 ${sg(w.deep[0])}`, `가장 깊게는 ${sg(w.far[1])}였습니다.`)}</div>` : `<div class="plan">${st(x.grade ? 'buy' : 'wait', x.grade > 1 ? '1. 살 값' : x.grade ? '1. 살펴볼 값' : '1. 참고할 값', usd(w.line) + ' 아래', w.state === 'buy' ? (x.grade ? `${md(x.date)} 마감에서 켜졌습니다. 산다면 다음 장 아침입니다.` : '켜졌지만 확신이 작아 지켜봅니다.') : !x.grade ? `닿아도 사지 않고 지켜봅니다. ${far}` : `${x.grade > 1 ? '다음 날 아침에 삽니다.' : '산다면 다음 날 아침입니다.'} ${far}`)}${st('wait', '2. 드는 날', `보통 ${w.days[1]}일`, `열에 아홉은 ${w.days[3]}일 안에 끝났습니다.${er ? ` 다음 실적은 ${md(er)}.` : ''}`)}${st('ink', '3. 팔 때', own ? usd(w.out) + ' 위' : OUT[x.rule], w.state === 'sell' ? '그 위로 마감했습니다. 다음 장 아침에 팝니다.' : own ? `그 위로 마감하면 다음 날 아침에 팝니다. ${ab(w.outgap)} 남았고 날마다 바뀝니다.` : hot ? '지금 가진 것과는 상관없습니다. 1번 값에 산 것만 그때 팝니다.' : `1번 값에 산 것만 팝니다. 오늘이라면 ${usd(w.out)} 위이고 날마다 바뀝니다.`)}${st('dn', '4. 물릴 때', `열에 한 번 ${sg(w.deep[0])}`, `들고 있는 동안 가장 깊게는 ${sg(w.far[1])}. 견딜 만큼만 삽니다.`)}</div>`}
<div class="low"><div class="card why"><h3>${wy[0]}</h3>${wy[1]}</div><div class="card past"><h3 class="vs"><span class="vw"><button type="button" data-view="case">${nov ? '시험한' : sf ? '앞선' : hot ? '살 때였던' : '샀던'} ${rec.length}번</button><button type="button" data-view="after">${nov || sf ? '그 뒤' : '산 뒤'} 흐름</button></span><span class="vt"></span></h3><div class="cs">${rec.map(mini).join('')}</div><div class="af" hidden><p class="lg"><i></i>절반이 든 띠<i class="l"></i>열에 여덟이 든 띠</p><div class="after"></div></div></div>
<div class="card"><h3>이런 일 뒤 ${esc(x.ko)} 주가<span>${both ? '근거 약함, 방향 엇갈림' : '최근 5년, 근거 약함'}</span></h3>${pk.map(oi).join('') || '<p class="s">보여 드릴 신호가 없습니다</p>'}${(w.state === 'buy' && x.grade || Q) && pk.some(r => r.age === 1 && r.side === 'down') ? '<p class="cx">사는 사인과 방향이 다릅니다. 근거는 이쪽이 약합니다.</p>' : ''}<div class="pe"><b>전부터 갖고 있다면</b><span>${x.dip ? `아무 날에서나 한 달 안에 5% 넘게 빠진 때가 ${pc(x.dip.p5)}, 10%는 ${pc(x.dip.p10)}입니다.${x.hot.wk ? '' : ' 과열이라고 더 자주 빠지지는 않았습니다.'}` : '드릴 말은 아직 시험하지 않았습니다'}</span></div>${heat ? `<div class="pe"><b>참고로만</b><span>${heat} 이 회사만으로는 확인되지 않아 사고파는 근거로 쓰지 않습니다.</span></div>` : ''}${peer.length ? `<div class="pe"><b>같은 업종</b>${peer.map(p => { const [k, s] = say(p); return `<span>${esc(p.ko)} <span class="${k}">${s}</span></span>` }).join('')}</div>` : ''}${stk}</div></div>`);
    list(); link(); onrow();
    const buy = [w.line, x.grade > 1 ? '살 값' : x.grade ? '살필 값' : sf ? '조건' : '참고', x.grade ? 'var(--buy)' : 'var(--sub)'];
    const bg = $('.big'); window.TECH?.mount(bg, t, { soft: sf, date: x.date, on: late(x.date, bg), cases: w.cases.map(z => ({ d: z.d, e: z.e, r: z.r, n: z.path.length - 1 })), lines: own ? [[w.out, sf ? '반등한 값' : '팔 값', 'var(--ink)'], [w.open.p, sf ? '닿은 다음 날' : '산 값', sf ? 'var(--sub)' : 'var(--buy)']] : w.state === 'buy' || hot || nov ? [] : [buy], own: own ? w.open.d : null, quiet: hot || nov, tip: hot || nov ? (nov ? '시험한' : '살 때였던') + ' 날은 아래 작은 그림을 누르면 보입니다' : sf ? '점은 지난 같은 자리, 숫자는 그 뒤 결과' : '', now: Q || w.state === 'buy' ? [x.grade || Q ? '이번 자리' : sf ? '닿음' : '켜짐', 1] : hot ? ['', 1, 'var(--ink)'] : null });
    draw = () => { const a = view === 'after'; $('.cs').hidden = a; $('.af').hidden = !a; $('.vt').innerHTML = a ? nov || sf ? '시험 기록. 예측 아님' : `${usd(own ? w.open.p : w.line)}에 샀다면. 예측 아님` : hot || nov ? '누르면 보임' : '누르면 차트에서 보임'; root.querySelectorAll('[data-view]').forEach(b => b.setAttribute('aria-pressed', b.dataset.view === view)); if (a) $('.after').innerHTML = after(x, w) }; draw();
    ahead();
  }
  let draw = null, rz; addEventListener('resize', () => { clearTimeout(rz); rz = setTimeout(() => { if (now && draw && !root.hidden) draw() }, 80) });

  const key = () => { let t = ''; try { t = decodeURIComponent(location.hash.slice(1)).toUpperCase() } catch { } return t === 'BRK-A' || t === 'BRK.B' ? 'BRK-B' : t };
  const mode = plan => { root.hidden = !plan; document.body.classList.toggle('planned', plan); if (!plan) window.TECH?.off() };
  const go = () => { const t = key(); if (t && !by.has(t)) { mode(false); return } mode(true); seq++; if (t) firm(t); else home(); if (innerWidth <= 900) scrollTo(0, 0) };
  root.addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return;
    if (b.dataset.t) { if (key() === b.dataset.t) $('nav')?.classList.remove('open'); else location.hash = b.dataset.t }
    else if (b.dataset.more) { open[b.dataset.more] = !open[b.dataset.more]; home(); if (b.dataset.more === 'rest' && open.rest) $('.rest').scrollIntoView({ block: 'end' }) }
    else if ('home' in b.dataset) { history.pushState(null, '', location.pathname); go() }
    else if (b.dataset.view) { view = b.dataset.view; draw() }
    else if (b.dataset.case) { const m = $('.mn.on'); if (m && m !== b) m.classList.remove('on'); b.classList.toggle('on'); window.TECH?.focus(b.dataset.case) }
    else if ('chart' in b.dataset) { if (now) location.hash = now; mode(false) }
    else if (b.dataset.side) { side = b.dataset.side; $('nav input').value = ''; list(); $('.ls').scrollTop = 0 }
    else if (b.classList.contains('pick')) { if ($('nav').classList.toggle('open')) $('nav input').focus() }
  });
  root.addEventListener('input', e => { if (e.target.matches('.find input')) { const w = e.target.value.trim().toLowerCase(), h = $('.hits'); h.hidden = !w; h.innerHTML = w ? hit(w).slice(0, 8).map(row).join('') || '<p class="s">이 화면에 없는 회사입니다</p>' : ''; return } if (e.target.matches('nav input')) list(e.target.value) });
  root.addEventListener('keydown', e => { if (e.key === 'Enter' && e.target.matches('.find input')) $('.hits [data-t]')?.click() });
  root.addEventListener('pointerover', e => warm(e.target.closest('[data-t]')?.dataset.t)); root.addEventListener('pointerdown', e => warm(e.target.closest('[data-t]')?.dataset.t)); root.addEventListener('scroll', e => { if (e.target.classList?.contains('ls')) ahead() }, true);
  (window.PLAN0 || api()).then(j => {
    if (!j?.list?.length) { mode(false); return }
    D = j; j.list.forEach(x => { x.none = none(x); if (bare(x)) x.state = 'wait'; if (x.none) x.sure = 0; x.hot = { ...x.hot, on: false } }); by = new Map(j.list.map(x => [x.t, x])); const b = document.querySelector('#toplan'); b.hidden = false; b.onclick = () => { mode(true); go() };
    addEventListener('hashchange', () => { if (!root.hidden) go() }); addEventListener('popstate', () => { if (!root.hidden) go() }); go();
  });
})();
