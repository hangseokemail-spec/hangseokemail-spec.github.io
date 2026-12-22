'use strict';
{
  const $ = (q, e = document) => e.querySelector(q), $$ = (q, e = document) => [...e.querySelectorAll(q)];
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const pc = (x, n = 0) => x == null ? '없음' : (x * 100).toFixed(n) + '%', sg = (x, n = 0) => (x > 0 ? '+' : x < 0 ? '−' : '') + Math.abs(x * 100).toFixed(n) + '%';
  const px = x => x == null ? '없음' : x >= 100 ? Math.round(x).toLocaleString() + '달러' : x.toFixed(1) + '달러';
  const usd = x => Math.abs(x) >= 1e12 ? (x / 1e12).toFixed(2) + '조 달러' : Math.round(x / 1e8).toLocaleString() + '억 달러';
  const KO = { buy: '사세요', wait: '기다리세요', avoid: '비쌉니다', none: '판정 보류' }, HO = { hold: '그대로 두세요', trim: '일부 줄이세요', sell: '파세요' };
  const last = w => { const c = w.charCodeAt(w.length - 1); return c >= 44032 && c <= 55203 ? (c - 44032) % 28 > 0 : /[013678LMNR]$/i.test(w); };
  const jo = (w, a, b) => w + (last(w) ? a : b);
  const ymd = d => { const [y, m, n] = d.split('-').map(Number); return `${y}년 ${m}월 ${n}일`; }, ym = d => { const [y, m] = d.split('-').map(Number); return `${y}년 ${m}월`; };
  let IX, obs = []; const packs = {};
  const main = $('#main');
  // 너비가 바뀌면 다시 그리는 그림
  function fig(el, draw) { let w0 = 0; const go = () => { const w = el.clientWidth; if (w && w !== w0) { w0 = w; draw(el, w); } }; const ro = new ResizeObserver(go); ro.observe(el); obs.push(ro); go(); }
  const T = (x, y, s, o = '') => `<text x="${x}" y="${y}" fill="var(--ink)" font-size="14" ${o}>${esc(s)}</text>`;
  function clear() { obs.forEach(o => o.disconnect()); obs = []; }

  // ── 첫 화면: 모든 회사
  let filt = 'all', sort = ['entry', 1];
  function home(anchor) {
    clear(); document.title = '펀더멘털 저울'; const R = IX.rows, J = R.filter(r => r.entry), n = k => J.filter(r => r.entry === k).length;
    main.innerHTML = `<div class="w" style="padding-block:clamp(24px,3.4vw,44px) 8px"><h1 style="font-size:clamp(32px,4.6vw,52px);line-height:1.12;letter-spacing:-.04em;font-weight:800;max-width:24em">${J.length}개 회사 가운데 지금 값이 맞는 곳은 ${n('buy')}곳입니다</h1>
      <p class="lead" style="margin:14px 0 20px">점 하나가 회사 하나입니다. 오른쪽일수록 지금 값에 사서 기대할 수 있는 수익이 큽니다. 실적과 어닝콜로만 추정했고, 점을 누르면 까닭을 볼 수 있습니다.</p><svg id="field" role="img" aria-label="회사별 기대수익률 분포"></svg></div>
      <section style="border:0;padding-top:28px"><div class="w"><div class="tabs" id="ft">${[['all', '모두', R.length], ['buy', '사세요', n('buy')], ['wait', '기다리세요', n('wait')], ['avoid', '비쌉니다', n('avoid')], ['none', '판정 보류', R.length - J.length]].map(([k, t, c]) => `<button data-k="${k}" aria-pressed="${filt === k}">${t} ${c}</button>`).join('')}</div>
      <div class="scroll"><table class="rowsT" id="tbl"></table></div></div></section>${trustHTML()}`;
    $('#ft').onclick = e => { const b = e.target.closest('button'); if (!b) return; filt = b.dataset.k; $$('#ft button').forEach(x => x.setAttribute('aria-pressed', x === b)); table(); };
    fig($('#field'), field); table(); if (anchor === 'trust') $('#trust').scrollIntoView(); else scrollTo(0, 0);
  }
  function field(el, w) {
    const J = IX.rows.filter(r => r.entry).sort((a, b) => a.er - b.er), x0 = .03, x1 = .165, r = w < 600 ? 7 : 12, X = v => 14 + (Math.min(x1, Math.max(x0, v)) - x0) / (x1 - x0) * (w - 28), col = [], gap = r * 2 + (w < 600 ? 2 : 3);
    const P = J.map(d => { const x = X(d.er); let k = 0; while (col.some(c => c[1] === k && Math.abs(c[0] - x) < gap)) k++; col.push([x, k]); return [d, x, k]; }), top = Math.max(...P.map(p => p[2])), H = (top + 1) * gap + 78, B = H - 44;
    el.setAttribute('height', H); const z = (a, b, c) => `<rect x="${a}" y="26" width="${b - a}" height="${B - 26}" fill="${c}" opacity=".09"/>`, A = X(IX.AVOID), Y = X(IX.BUY);
    const big = new Set(['NVDA', 'AAPL', 'MSFT', 'GOOGL', 'TSLA', 'AMZN', 'META', 'ADBE', 'JPM', 'MU', 'LLY', 'COST', 'SMCI']);
    el.innerHTML = z(0, A, 'var(--avoid)') + z(A, Y, 'var(--wait)') + z(Y, w, 'var(--buy)') + T(2, 18, w < 600 ? '비쌈' : '비쌉니다', 'font-weight="700" style="fill:var(--avoidT)"') + T((A + Y) / 2, 18, '기다리세요', 'font-weight="700" text-anchor="middle" style="fill:var(--waitT)"') + T(w - 2, 18, w < 600 ? '값이 맞음' : '사도 되는 값', 'font-weight="700" text-anchor="end" style="fill:var(--buyT)"')
      + P.map(([d, x, k]) => `<a href="#${d.t.toLowerCase()}" class="dot" aria-label="${esc(d.n)} 연 ${pc(d.er)} ${KO[d.entry]}"><title>${esc(d.n)} · 연 ${pc(d.er)} · ${KO[d.entry]}</title><circle cx="${x}" cy="${B - r - 3 - k * gap}" r="${r}" fill="var(--${d.entry})"/>${r > 10 ? `<text x="${x}" y="${B - r + 1 - k * gap}" text-anchor="middle" font-size="${d.t.length > 4 ? 7 : d.t.length > 3 ? 8 : 9.5}" font-weight="${big.has(d.t) ? 800 : 600}" fill="#fff" style="pointer-events:none">${esc(d.t)}</text>` : ''}</a>`).join('')
      + `<path d="M0 ${B}H${w}" stroke="var(--ink)" stroke-width="1.5"/>` + [.04, IX.AVOID, IX.BUY, .12, .15].map(v => T(X(v), B + 20, pc(v, v === .065 ? 1 : 0), 'text-anchor="middle"')).join('') + T(w / 2, B + 40, '' + (w < 600 ? '기대할 수 있는 연 수익률 (추정, 양 끝은 묶음)' : '지금 값에 샀을 때 기대할 수 있는 연 수익률 (추정, 양 끝은 묶음)'), 'text-anchor="middle" style="fill:var(--sub)"');
  }
  function table() {
    const C = [['n', '회사'], ['entry', '판정'], ['er', '기대'], ['price', '지금 값', 1], ['buy_px', '살 값'], ['g5', '성장 추정', 1], ['pe', 'PER', 1], ['next', '다음 실적', 1]], ord = { buy: 0, wait: 1, avoid: 2 };
    const L = IX.rows.filter(r => filt === 'all' || (filt === 'none' ? !r.entry : r.entry === filt)), [k, s] = sort, v = r => k === 'entry' ? ord[r.entry] : r[k];
    L.sort((a, b) => { const x = v(a), y = v(b); return x == null ? 1 : y == null ? -1 : typeof x === 'string' ? s * x.localeCompare(y, 'ko') : s * (x - y) || (b.er ?? -1) - (a.er ?? -1); });
    $('#tbl').innerHTML = `<thead><tr>${C.map(([a, t, o]) => `<th class="${o ? 'opt' : ''}" ${a === k ? `aria-sort="${s > 0 ? 'ascending' : 'descending'}"` : ''}><button data-s="${a}">${t}${a === k ? (s > 0 ? ' ↑' : ' ↓') : ''}</button></th>`).join('')}</tr></thead><tbody>${L.map(r => `<tr class="${r.entry || 'none'}"><td>${r.st === 'unsupported' ? `<b>${esc(r.n)}</b> <small>${esc(r.t)}</small><br><small>${esc(r.r)}</small>` : `<a href="#${r.t.toLowerCase()}">${esc(r.n)} <small>${esc(r.t)}</small></a>`}</td><td><span class="tag">${KO[r.entry || 'none']}</span></td><td>${r.er == null ? '' : '연 ' + pc(r.er)}</td><td class="opt">${r.price ? px(r.price) : ''}</td><td>${r.buy_px ? px(r.buy_px) : ''}</td><td class="opt">${r.g5 == null ? '' : '연 ' + pc(r.g5)}</td><td class="opt">${r.pe ? r.pe.toFixed(1) + '배' : ''}</td><td class="opt">${r.next ? (r.next_guess ? '미정' : r.next.slice(5).replace('-', '/')) : ''}</td></tr>`).join('')}</tbody>`;
    $('#tbl').onclick = e => { const b = e.target.closest('[data-s]'); if (!b) return; const a = b.dataset.s; sort = [a, sort[0] === a ? -sort[1] : (a === 'n' || a === 'entry' || a === 'buy_px' || a === 'next' ? 1 : -1)]; table(); };
  }
  function trustHTML() {
    const R = IX.rec, E = R.entry, F = R.forecast, row = (k, o) => { const e = E[k], p = e.beat, [a, b] = e.ci; return `<div class="${k}"><div><span class="tag">${KO[k]}</span><br><small>${e.n.toLocaleString()}번</small></div><div><div class="bar" style="background:linear-gradient(90deg,transparent calc(50% - 1px),var(--ink) 0 calc(50% + 1px),transparent 0),var(--soft)"><i style="left:${a * 100}%;width:${(b - a) * 100}%;background:var(--c);opacity:.4"></i><i style="left:calc(${p * 100}% - 3px);width:6px;background:var(--c)"></i></div></div><small>중간 회사보다 나았던 비율 ${pc(p)} (오차 범위 ${pc(a)}~${pc(b)}) · 3년 안에 30% 넘게 잃은 비율 ${pc(e.big, 1)}</small></div>`; };
    return `<section id="trust"><div class="w"><h2>오를 종목은 못 고르지만, 크게 잃기 쉬운 값은 가려냅니다</h2><p class="lead">규칙을 만들 때 보지 않은 회사 ${R.cos}곳으로 한 번만 시험했습니다. ${ym(R.since)}부터 ${ym(R.until)}까지 석 달마다, 그날까지 공시된 자료만으로 판정하고 3년 뒤를 확인했습니다. 합격 기준은 결과를 보기 전에 정했습니다.</p>
      <div class="two"><div><h3>판정 뒤 3년, 같은 때의 중간 회사보다 나았나</h3><div class="bars">${row('buy')}${row('wait')}${row('avoid')}</div><p class="s" style="margin-top:10px">가운데 검은 선이 50%, 곧 동전 던지기입니다. 세 판정 모두 오차 범위가 이 선에 걸쳐 있습니다.</p></div>
      <div><h3>합격한 두 가지</h3><ul class="list"><li><span>기대수익률이 연 5% 아래였을 때 크게 잃은 비율</span><b>${pc(R.low.low.big, 1)}</b><small>나머지는 ${pc(R.low.other.big, 1)}였습니다. 두 비율의 차이는 ${(R.low.diff_ci[0] * 100).toFixed(1)}~${(R.low.diff_ci[1] * 100).toFixed(1)}%p입니다.</small></li>
      ${F.map(f => `<li><span>${f.h}년 성장률 추정이 빗나간 폭</span><b>${f.model.toFixed(1)}%p</b><small>최근 성장이 그대로 이어진다고 보면 ${f.naive.toFixed(1)}%p였습니다. 추정 범위 안에 든 비율은 ${pc(f.inside)}입니다.</small></li>`).join('')}</ul></div></div>
      <p class="note" style="margin-top:24px">시험에 쓴 회사는 모두 지금까지 살아남은 큰 회사입니다. 사라진 회사가 빠져 있어 실제 성적은 이보다 나쁠 수 있습니다. 보험사는 계산법이 없어 뺐고, 어닝콜 전망도 과거 것이 없어 이 시험에는 들어가지 않았습니다. 부채, 현금, 주식 보상 자료는 아직 들어 있지 않습니다.</p>
      <details style="margin-top:12px"><summary>어떻게 계산하나요</summary><ol class="list s"><li>성장: 지금 이 회사와 성장률, 크기, 이익률이 비슷했던 과거 사례 100건이 그 뒤 5년 동안 실제로 얼마나 자랐는지 봅니다. 회사가 전망을 말했으면 앞쪽에 반영합니다.</li><li>이익률: 최근 4분기에서 출발해 자기 5년 평균 쪽으로 천천히 돌아온다고 봅니다. 한 번뿐인 큰 손익은 걷어 냅니다.</li><li>기대수익률: 10년 동안 주주 몫으로 남을 현금을 더한 값이 지금 시가총액과 같아지는 수익률입니다.</li><li>판정: 연 9% 이상이고 확인 항목을 통과하면 사세요, 6.5%에 못 미치면 비쌉니다, 그 사이거나 확인할 것이 남으면 기다리세요입니다. 이미 가진 경우 5% 아래면 줄이고, 실적까지 무너지면 팝니다.</li><li>은행은 자기자본이익률과 자기자본으로 같은 계산을 합니다. 리츠, 적자 회사, 막 사업을 떼어 낸 회사는 판정하지 않습니다.</li></ol></details></div></section>`;
  }

  // ── 회사 화면
  async function company(t) {
    clear(); const row = IX.rows.find(r => r.t === t);
    if (!row) { main.innerHTML = `<div class="w" style="padding-block:60px"><h2>${esc(t)}는 아직 다루지 않는 종목입니다</h2><p>지금은 미국 상장사 ${IX.rows.length}곳을 봅니다. ETF는 회사가 아니라서 실적으로 값을 재지 않습니다. 위에서 다른 회사를 찾아 주세요.</p></div>`; return; }
    if (row.st === 'unsupported') { main.innerHTML = `<div class="hero none"><div class="w"><p class="co">${esc(row.n)} <span>${esc(t)}</span></p><h1>판정 보류</h1><p style="margin-top:16px">${esc(row.r)}. 새 자료가 들어오면 다시 계산합니다.</p></div></div>`; return; }
    let o; try { o = (await (packs[row.g] ||= fetch(`g${row.g}.json`).then(r => { if (!r.ok) throw 0; return r.json(); }).catch(e => { packs[row.g] = null; throw e; })))[t]; if (!o) throw 0; } catch { main.innerHTML = `<div class="w" style="padding-block:60px"><h2>자료를 불러오지 못했습니다</h2><button class="chip" onclick="location.reload()">다시 불러오기</button></div>`; return; }
    if (key() !== t) return; const v = o.entry || 'none'; document.title = `${o.name} ${KO[v]}`; const nm = o.name, risk = o.said?.changed.find(c => c.kind === 'risk');
    main.innerHTML = `<div class="hero ${v}"><div class="w"><div class="top"><div><p class="co">${esc(nm)} <span>${esc(t)} · ${esc(o.what || '')}</span></p><h1>${KO[v]}</h1></div><div><p>${esc(o.line)}</p>${o.entry ? `<p class="h2">이미 갖고 있다면 ${HO[o.holder]}.</p>${v === 'buy' && risk ? `<p style="margin-top:10px"><b>계산에 넣지 않은 위험:</b> ${esc(risk.text)}</p>` : ''}<p style="font-size:15px;margin-top:10px">${v === 'buy' ? '지금 값이 실적에 견줘 맞다는 뜻입니다. ' : ''}시험해 보니 이 답으로 오를 종목을 고르지는 못했습니다. <a href="#trust" style="color:inherit">지난 성적</a></p>` : ''}</div></div>
      ${o.buy_px ? '<svg id="ruler" style="margin-top:26px" role="img" aria-label="살 값과 지금 값"></svg>' : ''}
      <div class="foot"><span>${ymd(o.price_d)} 종가 ${px(o.price)}</span><span>${ymd(o.end)} 분기까지 반영</span><span>다음 실적 ${o.next_guess ? ym(o.next) + '쯤 (날짜 미정)' : ymd(o.next)}</span></div></div></div>
      ${growthHTML(o)}${ownHTML(o)}${saidHTML(o)}${checkHTML(o)}${o.p ? playHTML(o) : ''}${o.trust ? `<section><div class="w"><h2>이 답을 얼마나 믿을까</h2><p class="note">${esc(o.trust)} <a href="#trust">자세한 성적 보기</a></p></div></section>` : ''}`;
    if (o.buy_px) fig($('#ruler'), (e, w) => ruler(e, w, o)); if ($('#yrs')) fig($('#yrs'), (e, w) => years(e, w, o)); if ($('#roe')) fig($('#roe'), (e, w) => roe(e, w, o)); if ($('#own')) own(o); if (o.p) play(o); scrollTo(0, 0);
  }
  function ruler(el, w, o) {
    const a = Math.min(o.price, o.buy_px, o.buy_lo) * .8, b = Math.max(o.price, o.avoid_px) * 1.22, X = v => 2 + (Math.log(v) - Math.log(a)) / (Math.log(b) - Math.log(a)) * (w - 4), B = X(o.buy_px), A = X(o.avoid_px), N = X(o.price), y = 62, h = 34, an = x => x < 90 ? 'start' : x > w - 90 ? 'end' : 'middle', W = 'style="fill:#fff"';
    const near = w < 600 || Math.abs(A - B) < 160; el.setAttribute('height', near ? 158 : 138);
    el.innerHTML = `<rect x="0" y="${y}" width="${B}" height="${h}" fill="#fff" opacity=".96"/><rect x="${B}" y="${y}" width="${A - B}" height="${h}" fill="#fff" opacity=".45"/><rect x="${A}" y="${y}" width="${w - A}" height="${h}" fill="#fff" opacity=".18"/>
      <path d="M${X(o.buy_lo)} ${y + h + 7}H${X(Math.min(b, o.buy_hi))}" stroke="#fff" stroke-width="3" opacity=".75"/>
      <path d="M${N} ${y + h + 2}V34" stroke="#fff" stroke-width="3"/><path d="M${N} ${y}V${y + h}" stroke="var(--c)" stroke-width="3"/><circle cx="${N}" cy="34" r="6" fill="#fff"/>` + `<text x="${N}" y="20" font-size="19" font-weight="800" text-anchor="${an(N)}" ${W}>지금 ${px(o.price)}</text>`
      + (B > 130 ? `<text x="${12}" y="${y + 22}" font-size="15" font-weight="700" style="fill:var(--c)">살 만한 값</text>` : '') + (w - A > 90 ? `<text x="${w - 10}" y="${y + 22}" font-size="15" font-weight="700" text-anchor="end" ${W}>비싼 값</text>` : '')
      + `<text x="${B}" y="${y + h + 30}" font-size="15" font-weight="700" text-anchor="${an(B)}" ${W}>${px(o.buy_px)} (연 9%)</text><text x="${A}" y="${y + h + (near ? 52 : 30)}" font-size="15" font-weight="700" text-anchor="${an(A)}" ${W}>${px(o.avoid_px)} (연 6.5%)</text>`;
  }
  function growthHTML(o) {
    if (o.kind === 'bank' && o.roes) return `<section><div class="w"><h2>자기자본 100달러로 해마다 ${(o.roe * 100).toFixed(1)}달러를 법니다</h2><p class="lead">은행은 매출보다 자기자본이익률(ROE)이 값을 정합니다. 5년 평균은 ${pc(o.roe_avg, 1)}입니다. 최근 분기 매출은 1년 전보다 ${sg(o.y0)}입니다.</p><svg id="roe" role="img" aria-label="자기자본이익률 추이"></svg></div></section>`;
    if (!o.gs) return o.years.length > 2 ? `<section><div class="w"><h2>최근 분기 매출은 1년 전보다 ${sg(o.y0)}입니다</h2><p class="lead">공시된 4분기 합계입니다. 판정을 보류한 회사라 앞으로의 추정은 그리지 않습니다.</p><svg id="yrs" role="img" aria-label="매출과 이익률 추이"></svg></div></section>` : '';
    const need = o.g_need, h = need == null ? `매출은 앞으로 5년 동안 해마다 ${pc(o.g5)}쯤 늘 것으로 봅니다` : need > o.g5 + .005 ? `지금 값은 해마다 ${pc(need)} 성장을 바라는데, 추정은 ${pc(o.g5)}입니다` : need < -.005 ? `매출이 해마다 ${pc(-need)}씩 줄어도 연 9%가 나오는 값입니다` : `해마다 ${pc(need)}만 자라도 되는 값인데, 추정은 ${pc(o.g5)}입니다`;
    const V = [o.g5past, o.g5hi, o.g5, need].filter(x => x != null), mx = Math.max(.05, ...V.map(Math.abs), .05), neg = Math.min(0, o.g5lo, need ?? 0, o.g5past ?? 0), sp = mx - neg, L = x => (x - neg) / sp * 100, bar = (x, c, r) => `<div class="bar"><i class="${c}" style="left:${Math.min(L(0), L(x))}%;width:${Math.abs(L(x) - L(0))}%"></i>${r ? `<u style="left:${L(r[0])}%;width:${L(Math.min(mx, r[1])) - L(r[0])}%"></u>` : ''}</div>`;
    const g = o.gsrc, m5 = o.ms[4], md = m5 - o.m;
    return `<section><div class="w"><h2>${h}</h2><p class="lead">매출이 해마다 늘어나는 비율로 견줬습니다. 지난 5년은 실제 값, 나머지는 계산입니다.</p><div class="two"><div class="bars">
      ${o.g5past != null ? `<div><span>지난 5년 실제<br><b>연 ${pc(o.g5past)}</b></span>${bar(o.g5past, 'fact')}</div>` : ''}<div><span>앞으로 5년 추정<br><b>연 ${pc(o.g5)}</b></span>${bar(o.g5, 'est', [o.g5lo, o.g5hi])}<small>붉은 선은 비슷한 과거 사례의 가운데 60%를 넓혀 잡은 범위: ${pc(o.g5lo)}~${pc(o.g5hi)}</small></div>
      ${need != null ? `<div><span>연 9%에 필요한 성장<br><b>연 ${pc(need)}</b></span>${bar(need, 'est')}<small>지금 주가를 거꾸로 풀어 구한 값</small></div>` : ''}</div>
      <div><h3>추정의 근거</h3><ul class="list"><li><span>최근 분기 매출, 1년 전보다</span><b>${sg(o.y0)}</b><small>${ymd(o.end)} 분기, SEC 공시</small></li>
      ${g ? `<li><span>회사 전망: ${esc(g.item || '')}</span><b>${esc(g.value || '')}</b><small>${ymd(g.call)} 어닝콜${g.y0 != null ? ` · 1년 전과 견주면 ${sg(g.y0)}` : ''}${g.beat ? ` (전망을 넘겨 온 버릇 ${sg(g.beat, 1)} 더함)` : ''}</small></li>` : ''}${g && g.item2 && g.item2 !== g.item ? `<li><span>회사 전망: ${esc(g.item2)}</span><b>${esc(g.value2)}</b></li>` : ''}
      <li><span>비슷했던 과거 사례</span><b>${o.sample.length ? '100건' : '없음'}</b><small>${esc(o.sample.slice(0, 4).map(s => `${s[0]} ${s[1].slice(0, 4)}년(그때 ${sg(s[2])}, 다음 해 ${sg(s[3][0])})`).join(', '))}</small></li>
      ${o.cyc ? '<li><span>원자재 값에 따라 출렁이는 업종</span><b>기저율</b><small>최근 성장이 이어진다고 보지 않고 큰 회사의 평균 성장률을 씁니다.</small></li>' : ''}</ul></div></div>
      <h3 style="margin-top:36px">이익률은 지금 ${pc(o.m, 1)}, 5년 뒤 ${pc(m5, 1)}로 ${Math.abs(md) < .01 ? '비슷하게 갈' : md < 0 ? '내려올' : '오를'} 것으로 봅니다</h3><svg id="yrs" role="img" aria-label="매출과 이익률의 실제와 추정"></svg><div class="key"><span><i class="fact"></i>공시된 값</span><span><i class="est"></i>추정</span>${o.odd.length ? `<span>한 번뿐인 손익으로 보고 걷어 낸 분기: ${o.odd.map(x => `${ym(x.end)} ${x.v > 0 ? '+' : '−'}${usd(Math.abs(x.v))}`).join(', ')}</span>` : ''}</div></div></section>`;
  }
  function years(el, w, o) {
    const n = w < 600 ? 5 : 8, F = o.years.filter(y => y.rev).slice(-n).map(y => ({ l: y.end.slice(0, 4), r: y.rev, m: y.m })), G = []; let r = o.rev, lo = r, hi = r;
    if (o.gs) o.gs.forEach((g, i) => { r *= 1 + g[1]; lo *= 1 + g[1] - .55 * (g[1] - g[0]); hi *= 1 + g[1] + .55 * (g[2] - g[1]); G.push({ l: `+${i + 1}년`, r, lo, hi, m: o.ms[i], e: 1 }); });
    const D = [...F, ...G], cw = w / D.length, bw = Math.min(64, cw * .66), H = 190, mx = Math.max(...D.map(d => Math.max(d.r, Math.min(d.hi || 0, d.r * 1.8)))), Y = v => 46 + H - Math.min(1, v / mx) * H, ms = D.map(d => d.m).filter(x => x != null), a = Math.min(0, ...ms), b = Math.max(...ms, .05), M = v => 350 - (v - a) / (b - a) * 62, short = v => v >= 1e12 ? (v / 1e12).toFixed(1) + '조' : v >= 1e10 || v >= 1e9 ? Math.round(v / 1e8).toLocaleString() + '억' : (v / 1e8).toFixed(1) + '억', fs = w < 600 ? 13 : 14;
    el.setAttribute('height', 392);
    el.innerHTML = `<defs><pattern id="hp" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><path d="M0 0V6" stroke="var(--ink)" stroke-width="1.6" opacity=".35"/></pattern></defs>` + D.map((d, i) => { const x = i * cw + cw / 2; return `<rect x="${x - bw / 2}" y="${Y(d.r)}" width="${bw}" height="${46 + H - Y(d.r)}" ${d.e ? 'fill="url(#hp)" stroke="var(--ink)" stroke-width="1.5" stroke-dasharray="4 3"' : 'fill="var(--ink)"'}/>${d.e ? `<path d="M${x} ${Y(d.lo)}V${Math.max(46, Y(d.hi))}" stroke="var(--buy)" stroke-width="3"/>` : ''}<text x="${x}" y="${(d.e ? Math.min(Y(d.r), Math.max(46, Y(d.hi))) : Y(d.r)) - 7}" text-anchor="middle" font-size="${cw < 44 ? 11 : fs}" fill="var(--ink)">${cw < 36 && i % 2 ? '' : short(d.r)}</text><text x="${x}" y="${H + 66}" text-anchor="middle" font-size="${fs}" fill="var(--sub)">${d.l}</text>`; }).join('')
      + `<path d="${D.slice(0, F.length).map((d, i) => d.m == null ? '' : `${i && D[i - 1].m != null ? 'L' : 'M'}${i * cw + cw / 2} ${M(d.m)}`).join('')}" fill="none" stroke="var(--ink)" stroke-width="2.5"/>` + (G.length ? `<path d="M${(F.length - 1) * cw + cw / 2} ${M(F[F.length - 1].m ?? o.m)}${G.map((d, i) => `L${(F.length + i) * cw + cw / 2} ${M(d.m)}`).join('')}" fill="none" stroke="var(--ink)" stroke-width="2" stroke-dasharray="4 4"/>` : '')
      + D.map((d, i) => d.m == null ? '' : `<circle cx="${i * cw + cw / 2}" cy="${M(d.m)}" r="4" fill="${d.e ? 'var(--bg)' : 'var(--ink)'}" stroke="var(--ink)" stroke-width="2"/>${cw < 60 && a < -1 && i % 2 || cw < 40 && i % 2 && i < D.length - 1 ? '' : `<text x="${i * cw + cw / 2}" y="${M(d.m) - 10}" text-anchor="middle" font-size="${fs}" fill="var(--ink)">${pc(d.m)}</text>`}`).join('') + T(0, 14, '매출 (4분기 합계, 달러)', 'style="fill:var(--sub)"') + T(0, 384, o.use === 'oi_a' ? '영업이익률' : '순이익률', 'style="fill:var(--sub)"');
  }
  function lineChart(el, w, S, band, fmt) { // S: [[라벨, 값]]
    const V = S.map(s => s[1]).filter(v => v != null), H = 250, all = band ? [...V, band[0], band[2]] : V, srt = [...V].sort((a, b) => a - b), cap = srt[Math.floor(srt.length * .97)] * 1.25, hi = Math.min(Math.max(...all), Math.max(cap, V[V.length - 1] * 1.05)), lo = Math.min(...all), pad = (hi - lo) * .08 || 1, R = 90, X = i => i / (S.length - 1) * (w - R), Y = v => 14 + (hi + pad - Math.min(hi, v)) / (hi - lo + 2 * pad) * (H - 40);
    let d = '', up = 0; S.forEach((s, i) => { if (s[1] == null) { up = 0; return; } d += `${up ? 'L' : 'M'}${X(i).toFixed(1)} ${Y(s[1]).toFixed(1)}`; up = 1; });
    const li = S.length - 1, lv = S[li][1], yrs = []; S.forEach((s, i) => { if (i ? S[i - 1][0].slice(0, 4) !== s[0].slice(0, 4) : s[0].slice(5) === '01') yrs.push([i, s[0].slice(0, 4)]); }); const st = Math.ceil(yrs.length / (w < 600 ? 4 : 8)); el.setAttribute('height', H);
    let my = band ? Y(band[1]) + 5 : 0, ny = lv != null ? Y(lv) + 5 : 0; if (band && lv != null && Math.abs(my - ny) < 20) my = ny + (my >= ny ? 20 : -20);
    el.innerHTML = (band ? `<rect x="0" y="${Y(band[2])}" width="${w - R}" height="${Y(band[0]) - Y(band[2])}" fill="var(--ink)" opacity=".09"/><path d="M0 ${Y(band[1])}H${w - R}" stroke="var(--ink)" stroke-dasharray="5 4" opacity=".7"/>` : '') + `<path d="${d}" fill="none" stroke="var(--ink)" stroke-width="2.4" stroke-linejoin="round"/>` + (lv != null ? `<circle cx="${X(li)}" cy="${Y(lv)}" r="6.5" fill="var(--buy)"/>` + T(X(li) + 12, ny, fmt(lv), 'font-weight="800" style="fill:var(--buyT)"') : '') + (band ? T(w - R + 12, my, '중간 ' + fmt(band[1]), 'font-size="13" style="fill:var(--sub)"') : '') + (Math.max(...V) > hi ? T(0, 12, '위쪽은 잘라 그림 (가장 높을 때 ' + fmt(Math.max(...V)) + ')', 'style="fill:var(--sub)"') : '') + yrs.filter((_, i) => i % st === 0).map(([i, y]) => T(X(i), H - 6, y, 'text-anchor="' + (X(i) < 20 ? 'start' : 'middle') + '" style="fill:var(--sub)"')).join('');
  }
  const roe = (e, w, o) => lineChart(e, w, o.roes.map(r => [r[0].slice(0, 7), r[1] * 100]), null, v => v.toFixed(1) + '%');
  const NM = { pe: 'PER', pb: 'PBR', ps: 'PSR' }, WHAT = { pe: '주가가 1년 순이익의 몇 배인가', pb: '주가가 자기자본의 몇 배인가', ps: '주가가 1년 매출의 몇 배인가' };
  function ownHTML(o) {
    const k = o.kind === 'bank' ? 'pb' : ['pe', 'pb', 'ps'].find(k => o.own[k].pct != null && o.own[k].now); if (!k) return o.hist.length ? `<section><div class="w"><h2>자기 과거와 견줄 만큼 기록이 쌓이지 않았습니다</h2><p>${o.spin ? `${ym(o.spin)}에 사업을 떼어 내 그 전 숫자와는 견줄 수 없습니다. ` : ''}지금 ${['pe', 'pb', 'ps'].filter(x => o.own[x].now).map(x => `${NM[x]} ${o.own[x].now.toFixed(1)}배`).join(', ')}입니다. 3년 치가 쌓이면 그림이 나옵니다.</p></div></section>` : '';
    const x = o.own[k], p = x.pct; return `<section><div class="w"><h2>${NM[k]} ${x.now.toFixed(1)}배는 이 회사의 ${x.since.slice(0, 4)}년 이후 기록에서 ${p < .02 ? '거의 가장 싼 때' : p > .98 ? '거의 가장 비싼 때' : p < .5 ? `싼 쪽 ${pc(p)} 안` : `비싼 쪽 ${pc(1 - p)} 안`}입니다</h2>
      <p class="lead">다른 회사가 아니라 자기 과거와 견준 것입니다. 회색 띠는 평소 범위(가운데 60%)입니다.${o.spin ? ` ${ym(o.spin)}에 사업을 떼어 내서 그 뒤만 견줍니다.` : ''} 싸 보이는 데는 까닭이 있을 수 있어, 이 비교는 판정에 넣지 않고 참고로만 보여 드립니다.</p>
      <div class="tabs" id="mt">${['pe', 'pb', 'ps'].map(a => `<button data-k="${a}" aria-pressed="${a === k}">${NM[a]}</button>`).join('')}</div><svg id="own" role="img" aria-label="과거 배수"></svg><div class="nums" id="on"></div></div></section>`;
  }
  function own(o) {
    let k = $('#mt [aria-pressed=true]').dataset.k; const J = { pe: 1, pb: 2, ps: 3 }, f = v => (v >= 100 ? Math.round(v) : v.toFixed(1)) + '배';
    const go = () => { const x = o.own[k], S = o.hist.map(h => [h[0], h[J[k]]]); lineChart($('#own'), $('#own').clientWidth, S, x.med ? [x.p20, x.med, x.p80] : null, f); $('#on').innerHTML = `<div><small>지금 (${WHAT[k]})</small><b>${x.now ? f(x.now) : '적자'}</b></div>${x.med ? `<div><small>과거 중간</small><b>${f(x.med)}</b></div><div><small>평소 범위</small><b>${f(x.p20)}~${f(x.p80)}</b></div>` : '<div><small>기록이 3년보다 짧아 범위를 내지 않습니다</small></div>'}`; };
    $('#mt').onclick = e => { const b = e.target.closest('button'); if (!b) return; k = b.dataset.k; $$('#mt button').forEach(a => a.setAttribute('aria-pressed', a === b)); go(); }; fig($('#own'), go);
  }
  function saidHTML(o) {
    const s = o.said; if (!s) return `<section><div class="w"><h2>확인을 마친 어닝콜 기록이 아직 없습니다</h2><p>이 회사는 공시된 숫자만으로 추정했습니다.</p></div></section>`;
    const tr = o.track, v = tr.map(x => x.gap).sort((a, b) => a - b), md = v.length ? (v[v.length >> 1] + v[(v.length - 1) >> 1]) / 2 : 0, ic = { up: ['▲', 'up'], dn: ['▼', 'dn'], risk: ['위험', 'dn'], gone: ['중단', ''], new: ['새로', ''] };
    const h = tr.length >= 2 ? `회사는 매출 전망을 최근 ${tr.length}번 중 ${tr.filter(x => x.gap > 0).length}번 넘겼습니다` : `${ymd(s.date)} 어닝콜에서 회사가 한 말`;
    return `<section><div class="w"><h2>${h}</h2><p class="lead">${ymd(s.date)} 어닝콜에서 뽑았고, ${s.guide.concat(s.changed).some(x => x.quote) ? '인용문은 원문에 있는지 하나씩 대조했습니다.' : '원문과 하나씩 대조한 내용만 싣습니다.'}</p><div class="two"><div><h3>앞으로에 대해 한 말</h3><ul class="list">${s.guide.length ? s.guide.map(g => `<li><span>${esc(g.item)}</span><b>${esc(g.value)}</b>${g.prev ? `<small>지난번보다 ${esc(g.prev)}</small>` : ''}${g.quote ? `<q lang="en">${esc(g.quote)}</q>` : ''}</li>`).join('') : '<li><span>숫자로 밝힌 전망이 없습니다.</span></li>'}</ul></div>
      <div><h3>지난 분기와 달라진 것</h3><ul class="list chg">${s.changed.map(c => { const i = ic[c.kind] || ['·', '']; return `<li><b class="${i[1]}">${i[0]}</b><span>${esc(c.text)}</span></li>`; }).join('') || '<li><span></span><span>뚜렷이 달라진 말이 없습니다.</span></li>'}</ul>
      ${tr.length ? `<h3 style="margin-top:28px">약속한 매출과 실제</h3><ul class="list">${tr.map(x => `<li><span>${ym(x.end)} 분기 · 전망 ${usd(x.guide)}, 실제 ${usd(x.actual)}</span><b class="${x.gap > 0 ? 'up' : 'dn'}">${x.gap > 0 ? '▲ ' : '▼ '}${sg(x.gap, 1)}</b></li>`).join('')}</ul>` : ''}</div></div></div></section>`;
  }
  function checkHTML(o) {
    const b = o.checks.filter(c => c.ok === false), n = o.checks.filter(c => c.ok === null).length;
    return `<section><div class="w"><h2>${b.length ? `확인 항목 ${o.checks.length}개 가운데 ${b.length}개가 걸립니다` : '확인 항목에서 걸리는 것은 없습니다'}</h2><p class="lead">값이 싸 보여도 여기서 걸리면 사세요라고 하지 않습니다.${n ? ` 자료가 없어 확인하지 못한 것은 ${n}개입니다.` : ''}</p><div class="two"><ul class="list ck">${o.checks.map(c => `<li><b class="${c.ok === false ? 'dn' : ''}">${c.ok === null ? '모름' : c.ok ? '통과' : '걸림'}</b><span>${esc(c.name)}${c.text ? `<br><small>${esc(c.text)}</small>` : ''}</span></li>`).join('')}</ul><div><h3>이 판정이 틀릴 수 있는 까닭</h3><ul class="list">${o.counter.map(c => `<li><span>${esc(c.text)}</span></li>`).join('')}</ul></div></div></div></section>`;
  }
  function playHTML(o) { return `<section><div class="w"><h2>가정을 직접 바꿔 보세요</h2><p class="lead">추정이 마음에 들지 않으면 움직여 보세요. 살 값과 기대수익률이 바로 다시 계산됩니다.</p><div class="two"><div>
      <label class="sl" for="sg"><span>앞으로 5년 매출 성장</span><b id="vg"></b><input id="sg" type="range" min="-20" max="20" step="0.5" value="0"></label><label class="sl" for="sm"><span>5년 뒤 이익률</span><b id="vm"></b><input id="sm" type="range" min="-${Math.max(5, Math.round(o.m * 60))}" max="${Math.max(5, Math.round(o.m * 40))}" step="0.5" value="0"></label><label class="sl" for="sr"><span>바라는 연 수익률</span><b id="vr"></b><input id="sr" type="range" min="5" max="15" step="0.5" value="9"></label><button class="chip" id="rs">처음 추정으로</button></div>
      <div class="res" aria-live="polite"><small>이 가정이 맞다면, 지금 값에서 기대할 수 있는 연 수익률</small><div class="big" id="re"></div><p id="rp" style="margin-top:12px"></p></div></div></div></section>`; }
  function play(o) {
    const g = $('#sg'), m = $('#sm'), r = $('#sr'), go = () => { const q = Calc.shift(o.p, g.value / 100, m.value / 100), g5 = Math.pow(q.gs.reduce((a, x) => a * (1 + x), 1), .2) - 1, e = Calc.irr(q, o.mc), v = Calc.value(q, r.value / 100) / o.sh; $('#vg').textContent = '연 ' + pc(g5); $('#vm').textContent = pc(q.ms[4], 1); $('#vr').textContent = '연 ' + r.value + '%'; $('#re').textContent = e < .0365 ? '연 4% 아래' : '연 ' + pc(e, 1); $('#rp').textContent = `연 ${r.value}%를 바란다면 ${px(v)} 아래가 살 값입니다. 지금은 ${px(o.price)}이니 ${v >= o.price ? `${pc(v / o.price - 1)} 여유가 있습니다.` : `${pc(1 - v / o.price)} 내려와야 합니다.`}`; };
    [g, m, r].forEach(x => x.oninput = go); $('#rs').onclick = () => { g.value = 0; m.value = 0; r.value = 9; go(); }; go();
  }

  // ── 찾기와 길잡이
  const inp = $('#find'), hits = $('#hits'); let sel = 0;
  const search = () => { const q = inp.value.trim().toLowerCase(), L = q ? IX.rows.map(r => { const a = [r.t, r.n, r.e || '', r.w || ''].map(x => x.toLowerCase()); return [a[0] === q ? 0 : a[0].startsWith(q) || a[1].startsWith(q) ? 1 : a[1].includes(q) || a[2].includes(q) ? 2 : a[3].includes(q) ? 3 : 9, r]; }).filter(x => x[0] < 9).sort((a, b) => a[0] - b[0]).slice(0, 12).map(x => x[1]) : []; sel = Math.min(sel, Math.max(0, L.length - 1)); hits.innerHTML = L.map((r, i) => `<button role="option" aria-selected="${i === sel}" data-t="${esc(r.t)}"><span><b>${esc(r.n)}</b> <small>${esc(r.t)} ${esc(r.w || '')}</small></span><span class="tag ${r.entry || 'none'}">${KO[r.entry || 'none']}</span></button>`).join('') || (q ? `<p style="padding:12px 14px" class="s">찾는 회사가 없습니다. 지금은 미국 상장사 ${IX.rows.length}곳을 봅니다.</p>` : ''); inp.setAttribute('aria-expanded', !!L.length); };
  const pick = t => { hits.innerHTML = ''; inp.value = ''; inp.blur(); location.hash = t.toLowerCase(); };
  inp.oninput = () => { sel = 0; if (IX) search(); };
  inp.onkeydown = e => { const B = $$('button', hits); if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); sel = Math.max(0, Math.min(B.length - 1, sel + (e.key === 'ArrowDown' ? 1 : -1))); search(); $('[aria-selected=true]', hits)?.scrollIntoView({ block: 'nearest' }); } else if (e.key === 'Enter' && B[sel]) pick(B[sel].dataset.t); else if (e.key === 'Escape') hits.innerHTML = ''; };
  hits.onclick = e => { const b = e.target.closest('button'); if (b) pick(b.dataset.t); }; document.addEventListener('pointerdown', e => { if (!e.target.closest('.find')) hits.innerHTML = ''; });
  const key = () => decodeURIComponent(location.hash.slice(1)).toUpperCase().replace('.', '-');
  const route = () => { const k = key(); if (!k || k === 'ALL' || k === 'TRUST') home(k.toLowerCase()); else company(k); };
  addEventListener('hashchange', route);
  addEventListener('claude:export', e => { if ($('#tbl')) e.detail.setRows('#tbl', IX.rows.map(r => ({ 회사: r.n, 티커: r.t, 판정: KO[r.entry || 'none'], 기대수익률: r.er == null ? '' : pc(r.er, 1), '지금 값': r.price || '', '살 값': r.buy_px || '' }))); });
  fetch('index.json').then(r => { if (!r.ok) throw 0; return r.json(); }).then(j => { IX = j; Calc.P = j.P; $('#foot').textContent = `미국 상장사의 SEC 공시와 어닝콜만 씁니다. 차트, 수급, 심리, 경기 전망, 증권사 의견은 넣지 않습니다. 주가는 ${ymd(j.price_d)} 종가, 계산은 ${ymd(j.built.slice(0, 10))}, 규칙 ${j.rules}. 추정은 틀릴 수 있고 투자 결정과 책임은 본인에게 있습니다.`; route(); }).catch(() => { main.innerHTML = '<div class="w" style="padding-block:60px"><h2>자료를 불러오지 못했습니다</h2><p>잠시 뒤 새로 고쳐 주세요.</p></div>'; });
}
