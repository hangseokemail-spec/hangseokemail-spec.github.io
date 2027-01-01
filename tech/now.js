/* 「지금 사도 되나」: 예전 같은 자리에서 산 기록을 그린다. 셈은 now.py가 끝냈고 여기서는 그리기와 글 고르기만 한다. */
window.NOW = (() => {
  const day = d => { const [, m, a] = d.split('-').map(Number); return `${m}월 ${a}일` }, ym = d => { const [y, m] = d.split('-').map(Number); return `${y}년 ${m}월` };
  const sg = v => (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v) + '%';
  const KO = ['', '한', '두', '세', '네', '다섯', '여섯', '일곱', '여덟', '아홉', '열', '열한', '열두'], ko = n => KO[n] || n;
  let sum = 100, on = null, N, G;
  const won = r => { const v = sum * r; return (v >= 100 ? Math.round(v) : Math.round(v)).toLocaleString('ko-KR') + '만' };
  const live = n => n && n.cases?.length >= 5;

  function turn() {
    const f = N.firm;
    return f ? (f.cm ? `${day(f.next)} 실적 발표에서 부품을 미리 사기로 한 약속이 또 느는지 보세요. 1년 새 ${f.cmago}에서 ${f.cm} 달러로 늘었습니다.` : `${day(f.next)} 실적 발표에서 재고가 매출보다 빨리 느는지 보세요.`) : '';
  }
  const say = () => `1년 최고가보다 ${-N.dd}% 낮습니다. 선은 예측이 아니라 지난 기록입니다. 예전에 40% 넘게 빠진 날부터 오늘처럼 ${N.k}거래일 뒤에 산 ${ko(N.cases.length)} 번입니다.`;
  const ok = () => N.firm?.years?.length === 3 && N.firm.years.every(v => v >= 8) ? `흑자, 매출은 3년 연속 ${Math.min(...N.firm.years)}% 이상 성장` : '';

  const strip = key => { // 점 하나가 한 번. 가로는 돈의 크기. 색이 든 점의 수가 제목의 수와 같다
    const V = N.cases.map(c => 1 + c[key] / 100).sort((a, b) => a - b), low = key === 'low', lo = Math.log(.14), hi = Math.log(low ? 1.06 : 3.9), x = v => 6 + (Math.log(v) - lo) / (hi - lo) * 188, U = [];
    const s = V.map(v => { const p = x(v); let r = 0; while (U.some(u => u.r === r && Math.abs(u.p - p) < 8.6)) r++; U.push({ p, r }); return `<circle cx="${p.toFixed(1)}" cy="${41 - r * 8.6}" r="4" fill="var(--${low ? v <= .5 ? 's3' : 'soft' : v > 1 ? 's0' : 's3'})"/>` }).join('');
    const mark = (v, t, end) => `<path d="M${x(v).toFixed(1)} 4V50" stroke="var(--mute)" stroke-dasharray="3 3"/><text x="${x(v).toFixed(1)}" y="61" text-anchor="${end || 'middle'}">${t}</text>`;
    return `<svg class="strip dot" viewBox="0 0 200 64" preserveAspectRatio="xMinYMid" aria-hidden="true"><path d="M0 46H200" stroke="var(--line)"/>${low ? mark(.5, `${won(.5)} 원`) + mark(1, '산 값', 'end') : mark(1, `산 값 ${won(1)} 원`)}${s}</svg>`;
  };
  function tiles() {
    const L = N.cases.map(c => c.low), half = L.filter(v => v <= -50).length, lost = N.cases.filter(c => c.back == null).length, f = N.firm, up = N.cases.filter(c => c.end > 0).length, n = N.cases.length, T = [];
    const put = (id, h, big, p, fig) => T.push(`<button type="button" class="tile" data-now="${id}"><h2>${h}<u>자세히</u></h2><div class="big">${big}</div>${fig}<p>${p}</p></button>`);
    put('low', '1년 안에 반 토막 난 적', half ? `${n}번 중 ${half}번` : '한 번도 없음', `가장 나빴던 때는 ${won(1)} 원이 ${won(1 + Math.min(...L) / 100)} 원.${lost ? ` ${ko(lost)} 번은 2년이 지나도 산 값을 되찾지 못했습니다` : ''}`, strip('low'));
    put('end', '1년 뒤에 이익이었나', `${n}번 중 ${up}번`, `비율로는 ${N.same.up}%였고, 아무 날에나 샀을 때는 <span class="nb">${N.every.up}%였습니다</span>`, strip('end'));
    if (f) {
      put('when', '다시 볼 날', `${day(f.next)}<small>실적 발표 예정</small>`, `한 해 전 같은 분기와 견준 숫자입니다. 발표일은 바뀔 수 있습니다`, `<dl class="goal"><div><dt>지난 분기 재고</dt><dd>${sg(f.inv)}</dd></div><div><dt>지난 분기 매출</dt><dd>${sg(f.invrev)}</dd></div></dl>`);
    }
    return T.join('');
  }

  // 계획 화면 안에서는 세 칸 대신 글 단추 셋. 자세한 것은 그 자리 창
  function links() {
    const n = N.cases.length, half = N.cases.filter(c => c.low <= -50).length, up = N.cases.filter(c => c.end > 0).length;
    return `<button type="button" data-now="low">${n}번 중 ${half}번은 1년 안에 반 토막</button><button type="button" data-now="end">1년 뒤 이익 ${up}번, 아무 날과 견주기</button>${N.firm ? `<button type="button" data-now="when">${day(N.firm.next)} 실적에서 볼 것</button>` : ''}`;
  }

  function draw(box) {
    const W = box.clientWidth, H = box.clientHeight; if (W < 50 || H < 50) return;
    const C = N.cases, R = W < 560 ? 62 : 84, PT = W < 560 ? 40 : 24, PB = H - 24, past = W < 560 ? .22 : .27, X0 = (W - R) * past, X1 = W - R, P = N.pre;
    const all = [...C.flatMap(c => c.f), ...P], lo = Math.log(Math.min(...all) * (H < 340 ? .72 : .8)), hi = Math.log(Math.max(...all) * 1.2), Y = v => PT + (hi - Math.log(v)) / (hi - lo) * (PB - PT);
    const xf = i => X0 + i / 84 * (X1 - X0), xp = i => X0 - (P.length - 1 - i) / 84 * (X1 - X0), path = (a, x) => 'M' + a.map((v, i) => x(i).toFixed(1) + ' ' + Y(v).toFixed(1)).join('L');
    let s = '';
    for (const v of [4, 2, 1, .5, .25]) if (Math.log(v) < hi && Math.log(v) > lo) s += `<path d="M0 ${Y(v).toFixed(1)}H${X1}" stroke="var(--${v === 1 ? 'mute' : 'hair'})"${v === 1 ? ' stroke-dasharray="4 4"' : ''}/><text x="${X1 + 10}" y="${(Y(v) + 4).toFixed(1)}">${won(v)} 원</text>`;
    [[21, '한 달 뒤'], [63, '석 달 뒤'], [126, '여섯 달 뒤'], [252, '1년 뒤']].filter(x => W > 560 || x[0] !== 63).forEach(([d, t]) => { const x = xf(d / 3); s += `<path d="M${x} ${PT}V${PB}" stroke="var(--hair)"/><text x="${x}" y="${H - 5}" text-anchor="${d === 252 ? 'end' : 'middle'}">${t}</text>` });
    C.forEach((c, i) => { const hot = on === i, dim = on != null && !hot; s += `<path data-line="${i}" d="${path(c.f, xf)}" fill="none" stroke="var(--s${c.end > 0 ? 0 : 3})" stroke-width="${hot ? 3 : 1.6}" opacity="${dim ? .16 : hot ? 1 : .62}" stroke-linejoin="round"/>` });
    s += `<path d="M${X0} ${PT - 8}V${PB}" stroke="var(--ink)"/><text class="tag" x="${X0 + 7}" y="15">예전에 이때 샀다면</text>${W > 560 ? `<text x="${X0 - 7}" y="${PT - 9}" text-anchor="end">여기까지 온 길</text>` : ''}`;
    s += `<path d="${path(P, xp)}" fill="none" stroke="var(--ink)" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/><circle cx="${X0}" cy="${Y(1)}" r="6" fill="var(--ink)"/>`;
    const tag = (i, up, w = '') => { const c = C[i], ys = c.f.slice(W < 560 ? -40 : -16).map(Y), y = up ? Math.min(...ys) : Math.max(...ys); return `<text class="tag" x="${X1 - 6}" y="${(y + (up ? -8 : 17)).toFixed(1)}" text-anchor="end" style="fill:var(--${c.end > 0 ? 't0' : 't3'});paint-order:stroke;stroke:var(--bg);stroke-width:4px">${w}${ym(c.d)}</text>` };
    const by = C.map((c, i) => i).sort((a, b) => C[b].end - C[a].end);
    s += on != null ? tag(on, C[on].f.at(-1) >= 1) : tag(by[0], true, '가장 좋았던 ') + tag(by.at(-1), false, '가장 나빴던 ');
    box.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="예전 같은 자리에서 산 ${C.length}번의 1년">${s}</svg>`;
    G = { W, H, xf, Y, X0, X1 };
  }
  // 손가락에서 가장 가까운 줄 하나를 고른다
  function hit(x, y) {
    if (!G || x < G.X0 || x > G.X1 + 6) return null;
    const i = Math.min(84, Math.max(0, Math.round((x - G.X0) / (G.X1 - G.X0) * 84))); let b = null, m = 28;
    N.cases.forEach((c, k) => { const e = Math.abs(G.Y(c.f[i]) - y); if (e < m) { m = e; b = k } });
    return b;
  }
  function read() {
    if (on == null) { const n = N.cases.length, u = N.cases.filter(c => c.end > 0).length; return `<span class="tip">선을 누르면 그때 결과</span>지난 기록 ${n}번 <i class="k ka"></i>1년 뒤 이익 ${u}번 <i class="k kb"></i>손실 ${n - u}번` }
    const c = N.cases[on]; return `${ym(c.d)}에 산 ${won(1)} 원 <b>가장 깊을 때 ${won(1 + c.low / 100)}, 1년 뒤 ${won(1 + c.end / 100)} 원</b>`;
  }

  const row = a => `<tr>${a.map((v, i) => i ? `<td>${v}</td>` : `<th>${v}</th>`).join('')}</tr>`, headrow = a => `<tr class="hd">${a.map(v => `<th>${v}</th>`).join('')}</tr>`;
  function more(id) {
    const n = N.cases.length, f = N.firm, B = N.peers, shut = '<button type="button" id="shut">닫기</button>';
    if (id === 'low') return `<h2>${ko(n)} 번을 하나씩</h2><p>${won(1)} 원을 샀을 때의 돈입니다. 산 값은 다음 날 시가, 나머지는 종가로 셌습니다.</p><table class="nt">${headrow(['산 때', '가장 깊을 때', '산 값 되찾기', '1년 뒤'])}${N.cases.map(c => row([ym(c.d), won(1 + c.low / 100), c.back == null ? '2년 안에 못 되찾음' : c.back ? c.back + '거래일' : '물리지 않음', `<span class="${c.end > 0 ? 'up' : 'down'}">${won(1 + c.end / 100)}</span>`])).join('')}</table><p>오늘처럼 ${N.k}거래일째에도 40% 넘게 빠져 있던 ${ko(N.still.n)} 번만 세면 ${N.still.up}%가 올랐고, 깊이의 가운데 값은 ${won(1 + N.still.low / 100)} 원입니다. 몇 번을 넣고 빼느냐에 이만큼 달라집니다.</p>${shut}`;
    if (id === 'end') return `<h2>아무 날에나 산 것과 견주면</h2><p>엔비디아는 크게 오른 회사라 무엇을 세어도 좋게 나옵니다. 그래서 아무 날과, 다른 반도체 회사와 견줍니다.</p><table class="nt">${headrow(['산 자리', '횟수', '1년 뒤 이익', '가운데 값'])}${row(['지금 같은 자리', n, N.same.up + '%', sg(N.same.mid)])}${row(['이 회사, 아무 날', N.every.n.toLocaleString(), N.every.up + '%', sg(N.every.mid)])}${[[`AI 칩 ${B.ai}곳, 지금 같은 자리`, B.peer], [`AI 칩 ${B.ai}곳, 아무 날`, B.peerany], [`반도체 ${B.semis}곳, 지금 같은 자리`, B.semi], [`반도체 ${B.semis}곳, 아무 날`, B.semiany]].map(([t, v]) => row([t, v.n.toLocaleString(), v.up + '%', sg(v.mid)])).join('')}</table><p>이긴 비율은 아무 날과 비슷하고, 벌 때의 크기는 더 컸습니다. 대신 더 깊이 물렸습니다. 가장 깊을 때의 가운데 값이 지금 같은 자리는 ${sg(N.same.low)}, 아무 날은 ${sg(N.every.low)}입니다.</p><p>AI 칩은 AMD, 브로드컴, 마블, 인텔, 퀄컴, 마이크론, ARM, TSMC, ASML입니다. 반도체는 1996년부터 셌고, 사라진 회사가 빠져 실제보다 좋게 보입니다. 이 회사는 ${N.from}년부터 셌고, 앞쪽은 지금보다 훨씬 작은 회사였습니다.</p>${shut}`;
    const sp = v => v < 0 ? '−' + -v : v;
    return `<h2>${day(f.next)}에 볼 것</h2><table class="nt">${headrow(['숫자', '회사가 미리 말한 것', '지난 분기'])}${row(['매출', f.rev + ' 달러', f.revlast + ' 달러'])}${row(['매출총이익률', f.gm, f.gmlast])}</table>${f.watch ? `<p>${f.watch}</p>` : ''}${f.cm ? `<h3>미리 사기로 한 약속</h3><p>엔비디아가 부품과 생산 자리를 사기로 약속한 금액은 ${f.cm} 달러입니다. 지난 분기 매출을 1년으로 늘린 것의 ${f.cmx}%입니다. 예전 ${ko(n)} 번은 ${f.cmpast[0]}~${f.cmpast[1]}%였습니다. 주문이 이어지면 물건을 먼저 확보한 것이고, 꺾이면 짐이 됩니다. 일부는 미루거나 취소할 수 있습니다. 예전 ${ko(n)} 번에는 없던 크기라 지난 기록만으로 답할 수 없습니다.</p>` : ''}<h3>재고를 보는 까닭</h3><p>매출이 8% 넘게 늘던 반도체 회사가 1년 뒤 매출이 줄어든 비율입니다. 2010년부터 셌습니다. 지난 분기에는 앞 분기보다 재고가 ${f.invq}%, 매출이 ${f.revq}% 늘어 재고가 조금 더 빨랐습니다.</p><table class="nt">${headrow(['실적 발표 날', '횟수', '1년 뒤 매출 줄어듦'])}${[['재고가 매출보다 10%p 넘게 빨리 늘 때', 'inv'], ['그렇지 않을 때', 'noinv'], ['주가가 1년 최고가에서 40% 넘게 빠졌을 때', 'deep'], ['10% 안쪽일 때', 'near']].map(([t, k]) => row([t, B.cut[k][0], B.cut[k][1] + '%'])).join('')}</table><p>40% 넘게 빠진 자리에서 산 뒤 매출이 계속 는 ${B.later.up[0]}번은 ${B.later.up[1]}%가 이익이었고, 매출이 줄어든 ${B.later.down[0]}번은 ${B.later.down[1]}%만 이익이었습니다.</p><h3>지금 값에 필요한 성장</h3><p>지금 주가가 맞으려면 앞으로 5년 동안 매출이 해마다 얼마나 늘어야 하는지 거꾸로 셈했습니다. 이익률이 줄면 훨씬 빨리 커야 합니다.</p><table class="nt">${headrow(['영업이익률', '해마다 필요한 성장', '바라는 수익을 바꾸면'])}${row([`${f.margin}% (지금)`, f.keep + '%', `${sp(f.keepr[0])}~${f.keepr[1]}%`])}${row([`${f.halfm}% (절반)`, f.half + '%', `${f.halfr[0]}~${f.halfr[1]}%`])}</table><p>해마다 9%의 수익을 바란다고 놓았고, 오른쪽은 8%와 10%로 바꾼 값입니다. 필요한 성장이 낮다고 싼 것은 아닙니다. 시장이 지금의 이익을 오래 못 갈 것으로 본다는 뜻일 수 있습니다.</p><p>한 달 기다린다고 더 싸게 산 것은 아닙니다. ${n}번 중 ${N.cases.filter(c => c.cheaper).length}번만 더 쌌고, 아무 날에 산 때와 비슷했습니다.</p>${shut}`;
  }
  return { live, has: t => t === 'NVDA', set(n) { N = n; on = null }, turn, say, ok, tiles, links, draw, read, more, get sum() { return sum }, set sum(v) { sum = v }, pick(x, y) { const k = hit(x, y); if (k === on) return false; on = k; return true }, clear() { if (on == null) return false; on = null; return true } };
})();
