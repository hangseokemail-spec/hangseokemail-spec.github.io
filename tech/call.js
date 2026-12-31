/* 매수 콜. 셈은 비공개 장부 future/signal/call/call.py가 끝냈고, 로그인 뒤 /api/radar/tech가 준다. 이 저장소에는 콜이 없다. */
(() => {
  const $ = s => document.querySelector(s), esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
  const sg = v => { const r = Math.round(v * 1000) / 10; return (r > 0 ? '+' : r < 0 ? '−' : '') + Math.abs(r).toFixed(1) + '%' }, cl = v => Math.round(v * 1000) > 0 ? 'pos' : Math.round(v * 1000) < 0 ? 'neg' : '', pc = v => Math.round(v * 100) + '%';
  const day = d => { const [, m, a] = d.split('-').map(Number); return `${m}월 ${a}일` }, usd = v => '$' + v.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const main = $('#main');
  let V = null, tab = null, page = 1;
  const open = () => V.calls.filter(c => c.ret == null), done = () => V.calls.filter(c => c.ret != null);
  const now = c => { const q = c.ret == null && TechLive.get(c.t); return q ? { p: q.p, at: q.at } : { p: c.px } };

  function chart(c) {
    const L = [...c.c], n = L.length, at = c.at ?? n - 1, v = [...L, ...c.m, c.line].filter(x => x != null), lo = Math.min(...v), hi = Math.max(...v);
    const X = i => i / (n - 1 || 1) * 300, Y = p => 97 - (p - lo) / (hi - lo || 1) * 94;
    const path = (a, from = 0) => { let o = '', on = false; a.forEach((p, i) => { if (i < from) return; if (p == null) { on = false; return } o += `${on ? 'L' : 'M'}${X(i).toFixed(1)} ${Y(p).toFixed(1)}`; on = true }); return o };
    const y = Y(c.line).toFixed(1), x = X(at).toFixed(1);
    return `<svg viewBox="0 0 300 100" preserveAspectRatio="none" aria-hidden="true"><path d="${path(c.m)}" fill="none" stroke="var(--mute)" stroke-width="1.4" stroke-dasharray="4 3"/>${c.at == null ? '' : `<rect x="${x}" width="${(300 - x).toFixed(1)}" height="100" fill="var(--track)" opacity=".45"/><path d="M${x} 0V100" stroke="var(--on)" stroke-width="1"/>`}${c.at == null ? `<path d="M0 ${y}H300" stroke="var(--near-c)" stroke-width="1.6" stroke-dasharray="7 5"/>` : c.buy ? `<path d="M0 ${y}H${x}" stroke="var(--on)" stroke-width="1.5" opacity=".8"/><path d="M${x} ${y}H300" stroke="var(--on)" stroke-width="3.5"/>` : ''}<path d="${path(L)}" fill="none" stroke="${c.at == null ? 'var(--near-c)' : 'var(--ink)'}" stroke-width="1.8" stroke-linejoin="round"/></svg>`;
  }
  function cell(c) {
    const q = now(c), r = c.ret ?? q.p / c.line - 1, end = c.ret != null;
    return `<a class="c call" href="./?call=${esc(c.id)}#${esc(c.t)}"><div class="t"><b class="${c.n.length > 7 ? 'ln' : ''}">${esc(c.n)}</b>${end ? `<i class="tag ${c.win ? 'up' : 'down'}">${c.win ? '맞음' : '틀림'}</i>` : '<i class="tag up">연습<s> 매수</s></i>'}</div>
<div class="d"><span>${end ? `${day(c.d)} 콜` : `${day(c.d)} 콜, ${c.left ? c.left + '거래일 남음' : '채점 중'}`}</span></div>${chart(c)}
<div class="d v">${c.buy ? `<span>매수선 <b>${usd(c.line)}</b></span><span>${end ? '한 달 뒤' : '지금'} <b class="${cl(r)}">${sg(r)}</b></span>` : `<span>종가 <b>${usd(c.px)}</b></span><span>매수선은 <b>다음 장 시가</b></span>`}</div></a>`;
  }
  // 콜이 없는 날에는 기준에 가장 가까운 회사를 보인다. 회색 점선 아래로 마감하면 콜이 난다
  const soon = x => `<a class="c call not" href="./#${esc(x.t)}"><div class="t"><b class="${x.n.length > 7 ? 'ln' : ''}">${esc(x.n)}</b><i class="tag near">콜 아님</i></div><div class="d"><span>200일선보다 ${Math.round(-x.dep * 100)}% 아래</span></div>${chart({ ...x, line: x.at, at: null })}<div class="d v"><span>지금 <b>${usd(x.px)}</b></span><span>콜까지 <b>${sg(x.at / x.px - 1)}</b></span></div></a>`;
  function record() {
    const s = V.stats.all, R = V.rules.D2, bar = (n, v, k) => `<div class="b"><span>${n}</span><i><u class="${k}" style="width:${v * 100}%"></u></i><b>${pc(v)}</b></div>`;
    return `<section><h3>말한 대로 맞았나</h3>${s.done ? `${bar('시험에서', s.said, 'say')}${bar('실제 콜', s.hit, 'hit')}${bar('그때 아무 회사나', s.all, '')}<p>${s.done}건 채점, ${s.win}건 맞음. 날짜별로 묶어 세면 ${pc(s.by_day)}. 한 번 평균 ${sg(s.ret)}, 같은 때 S&amp;P 500은 ${sg(s.spy)}${s.done < 50 ? '. 쉰 건이 쌓이기 전에는 우연이 큽니다.' : '.'}</p>` : `<p>아직 채점한 콜이 없습니다. 콜마다 한 달(21거래일) 뒤에 저절로 채점하고, 틀린 콜도 지우지 않습니다.</p>`}</section>
<section><h3>지난 자료로 시험한 결과</h3><table><tr><th>한 달 뒤 오른 비율</th><th>콜</th><th>같은 날<br>아무 회사</th></tr>${['2010~2016년', '2017~2022년', '2023~2026년'].map((n, i) => `<tr><td>${n}</td><td><b>${R.past[i]}%</b></td><td>${R.same[i]}%</td></tr>`).join('')}</table><p><b>시장이 함께 오른 덕이 큽니다.</b> 가장 낮은 ${R.prob}%를 위에 적습니다.</p></section>`;
  }
  function today() {
    const d = V.day, fear = V.vix > V.fear ? `<p><b>공포지수(VIX)가 ${Math.round(V.vix)}입니다.</b> 35를 넘은 날은 드물어 확률로 말하지 않습니다.</p>` : '';
    const st = V.stop.length ? '<p><b>새 콜을 멈췄습니다.</b> 쉰 건을 채점했는데 성적이 기준에 못 미쳤습니다.</p>' : '';
    const near = V.near.length && (open().length > 3 || tab !== 'open') ? `<h3>가장 가까운 회사</h3><ul>${V.near.slice(0, 3).map(x => `<li><a href="./#${esc(x.t)}"><b>${esc(x.n)}</b><span>${usd(x.at)} 아래로 마감하면</span></a></li>`).join('')}</ul>` : '';
    return `<section><h3>${d ? `${day(d.d)} 종가` : '첫 콜을 기다리는 중'}</h3>${st}<p>${d ? d.late ? '이날은 장이 열린 뒤에 돌아 콜을 내지 않았습니다.' : `S&amp;P 500의 ${d.checked}곳 가운데 흑자이고 매출이 10% 넘게 느는 곳은 ${d.passed}곳, ${d.calls ? `새 콜은 <b>${d.calls}곳</b>입니다.` : '<b>새 콜은 없습니다.</b>'}` : ''}</p>${fear}${near}</section>`;
  }
  function draw() {
    const O = open(), F = done(); tab ??= O.length ? 'open' : F.length ? 'done' : 'open';
    const L = tab === 'open' ? O : tab === 'done' ? F : [], w = innerWidth, wide = w >= 1000, x = w < 600 ? 2 : 3, y = w < 600 ? Math.max(1, Math.ceil(L.length / 2)) : 3, per = w < 600 ? 999 : x * y, pages = Math.max(1, Math.ceil(L.length / per)); page = Math.min(page, pages);
    const S = L.slice((page - 1) * per, page * per), rows = w < 600 ? y : Math.max(2, Math.ceil(S.length / x));
    const few = tab === 'open' && L.length && L.length <= x && V.near.length;   // 콜이 몇 안 되는 날, 빈 자리에 가까운 회사를 제목을 달아 따로 둔다
    document.body.classList.toggle('sample', !!V.sample);
    main.innerHTML = `<div class="bar"><div class="seg" role="group" aria-label="콜 고르기"><button type="button" data-tab="open" aria-pressed="${tab === 'open'}">매수 ${O.length}</button><button type="button" data-tab="sell" aria-pressed="${tab === 'sell'}">매도 0</button><button type="button" data-tab="done" aria-pressed="${tab === 'done'}">채점 끝 ${F.length}</button></div>${V.sample ? '<span class="stamp">견본, 지난 자료로 돌려 본 화면</span>' : V.trial ? '<span class="stamp">시험 중, 우연이 아니라고 말하기엔 아직 이릅니다</span>' : ''}<div class="r">${pages > 1 ? `<button type="button" id="prev" aria-label="앞쪽"${page < 2 ? ' disabled' : ''}>앞</button><span class="pg">${page} / ${pages}</span><button type="button" id="next" aria-label="다음 쪽"${page >= pages ? ' disabled' : ''}>뒤</button>` : ''}<button type="button" class="q" id="read">읽는 법</button></div></div>
<p class="odds">지난 시험에서 한 달 뒤 오른 비율은 <b>콜 ${V.rules.D2.past[2]}%, 같은 날 아무 회사 ${V.rules.D2.same[2]}%</b>입니다. 앞날의 확률이 아닙니다.</p>
<div class="two">${tab === 'sell' ? '<div class="empty"><h2>매도 콜은 내지 않습니다</h2><p>한 달 안에 내릴 회사를 절반 넘게 맞히는 규칙을 찾지 못했습니다. 찾으면 여기에 매도선과 함께 나옵니다.</p></div>' : few ? `<div class="few"><div class="grid" style="--x:${w < 600 ? 1 : L.length};--y:1">${S.map(cell).join('')}</div><h2>아직 콜이 아닌 가까운 회사</h2><div class="grid" style="--x:${x};--y:1">${V.near.slice(0, x === 2 ? 4 : 3).map(soon).join('')}</div></div>` : S.length ? `<div class="grid" style="--x:${x};--y:${rows}">${S.map(cell).join('')}</div>` : `<div class="empty${tab === 'open' && V.near.length ? ' has' : ''}"><h2>${tab === 'open' ? '지금은 콜이 없습니다' : '아직 채점한 콜이 없습니다'}</h2><p>${tab === 'open' ? `기준을 넘는 회사가 나올 때만 콜을 냅니다.${V.last ? ` 마지막 콜은 ${day(V.last)}에 나왔습니다.` : ''}` : '콜이 난 지 21거래일이 지나면 여기에 결과가 나옵니다.'}${tab === 'open' && V.near.length ? ' 아래는 가장 가까운 회사이고, 회색 점선 아래로 마감하면 콜이 납니다.' : ''}</p>${tab === 'open' && V.near.length ? `<div class="grid" style="--x:${x};--y:${Math.ceil(V.near.length / x)}">${V.near.map(soon).join('')}</div>` : ''}</div>`}<aside>${today()}${record()}</aside></div>
<p class="foot" id="src">${src()}</p>`;
  }
  function src() {
    const at = open().map(c => now(c).at).filter(Boolean);
    return `${at.length ? `지금 값은 ${TechLive.when(Math.max(...at))} 시세(토스증권, 야후). 1분마다 새로 읽습니다.` : `지금 값은 미국 ${day(V.asof)} 종가입니다.`} 콜은 하루 한 번 종가로만 정합니다. 사고파는 결정은 직접 하셔야 합니다.`;
  }
  function read() {
    const d = $('#help');
    d.innerHTML = `<h2>읽는 법</h2><p><b>언제 콜이 나오나.</b> S&amp;P 500 회사 가운데 흑자이고 매출이 지난해 같은 분기보다 10% 넘게 늘었으며, 그 속도가 앞 분기보다 빨라졌는데, 주가는 200일 평균보다 25% 넘게 내려간 날입니다. 한 번뿐인 비용은 빼고 흑자를 따집니다. 한 번뿐인 이익 덕에 흑자인 회사는 뺍니다.</p>
<p><b>그림.</b> 검은 선이 주가, 점선이 200일 평균입니다. 굵은 빨간 가로선이 매수선이고 콜 다음 날 시가입니다. 콜이 난 날에는 아직 산 값이 없어 선을 긋지 않습니다. 회색 그림은 콜이 아닌 회사입니다. 색을 깐 자리가 콜이 난 뒤입니다.</p>
<p><b>채점.</b> 콜 다음 날 시가에 사서 21거래일째 종가에 판 것으로 셉니다. 비용 0.1%를 빼고 남으면 맞음입니다. 낸 콜은 고치거나 지우지 못하게 적어 둡니다.</p>
<p><b>조심할 것.</b> 과거 ${V.rules.D2.prob}%는 지난 시험에서 한 달 뒤 오른 비율이고, 열 번에 네 번은 틀렸다는 뜻입니다. 콜은 비슷한 때 몰려서 나오므로 한꺼번에 틀릴 수 있습니다. 틀렸을 때 잃는 폭도 큽니다.</p><button type="button" id="shut">닫기</button>`;
    d.showModal();
  }
  main.addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return;
    if (b.dataset.tab) { tab = b.dataset.tab; page = 1; draw() } else if (b.id === 'prev') { page--; draw() } else if (b.id === 'next') { page++; draw() } else if (b.id === 'read') read();
  });
  $('#help').addEventListener('click', e => { if (e.target.closest('#shut') || e.target.id === 'help') $('#help').close() });
  let t, W = innerWidth; addEventListener('resize', () => { clearTimeout(t); t = setTimeout(() => { if (V && innerWidth !== W) { W = innerWidth; draw() } }, 120) });

  const door = SeoksDoor.keep({ open: () => load(), paint(s, say, busy) {
    main.hidden = true; $('#gate').hidden = false; $('#gate label').hidden = $('#pw').hidden = !!busy; $('#pw').required = !busy;
    $('#how').innerHTML = busy; $('#how').hidden = !busy; $('#gate button').textContent = busy ? '지금 다시 열기' : '열기'; $('#gmsg').textContent = say;
  } });
  $('#gate').addEventListener('submit', async e => { e.preventDefault(); const b = $('#gate button'); b.disabled = true; await door.push($('#pw').value); b.disabled = false });
  async function load() {
    let r; try { r = await fetch('/api/radar/tech', { cache: 'no-store', signal: AbortSignal.timeout(20000) }) } catch { return door.at(navigator.onLine === false ? 'net' : 'busy') }
    if (r.status === 401) return door.at('lock');
    const j = await r.json().catch(() => null); if (!r.ok || !j) return door.at('busy');
    $('#gate').hidden = true; main.hidden = false;
    if (!j.tech) { main.innerHTML = '<div class="empty"><h2>첫 콜을 준비하고 있습니다</h2><p>미국 장이 끝난 다음 날 아침에 열립니다.</p></div>'; return }
    V = j.tech; $('#pw').value = ''; try { localStorage.setItem('tech.call', '1') } catch { }
    $('#asof').textContent = day(V.asof) + ' 미국 장 마감'; draw();
    TechLive.watch([...new Set(open().map(c => c.t))], draw);
  }
  load();
})();
