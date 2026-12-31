/* 「지금 사도 되나」: 예전 같은 자리에서 산 기록을 그린다. 셈은 now.py가 끝냈고 여기서는 그리기와 글 고르기만 한다. */
window.NOW = (() => {
  const day = d => { const [, m, a] = d.split('-').map(Number); return `${m}월 ${a}일` }, ym = d => { const [y, m] = d.split('-').map(Number); return `${y}년 ${m}월` };
  const sg = v => (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v) + '%';
  const KO = ['', '한', '두', '세', '네', '다섯', '여섯', '일곱', '여덟', '아홉', '열', '열한', '열두'], ko = n => KO[n] || n;
  let sum = 100, on = null, N, G;
  const won = r => { const v = sum * r; return (v >= 100 ? Math.round(v) : Math.round(v)).toLocaleString('ko-KR') + '만' };
  const live = n => n && n.cases?.length >= 5;

  // 한 줄 답. 이긴 비율이 아무 날과 10%p 안쪽인데 더 깊이 물렸고 번 크기도 컸으면 '크게 벌거나 크게 물린 자리'
  function head() {
    const g = N.same.up - N.every.up;
    return g >= 10 ? `예전 이런 자리에서는 아무 날보다 자주 올랐습니다` : g <= -10 ? `예전 이런 자리에서는 아무 날보다 자주 잃었습니다` : N.same.low <= N.every.low - 5 && N.same.mid >= N.every.mid ? `크게 벌거나 크게 물리던 자리입니다` : `많이 빠졌다는 것만으로는 살 까닭이 못 됩니다`;
  }
  function turn() {
    const f = N.firm;
    return f ? `지금 이익률만 지켜지면 매출이 해마다 ${f.keep}%씩 늘어도 맞는 값입니다. 지켜지는지는 ${day(f.next)} 발표에서 드러납니다.` : '';
  }
  const say = () => `1년 최고가보다 ${-N.dd}% 낮습니다. 그림은 예전에 40% 넘게 빠졌던 ${ko(N.cases.length)} 번을 오늘과 같은 ${N.k}거래일째에 샀을 때의 기록이고, 예측이 아닙니다.`;
  const ok = () => N.firm?.years?.length === 3 && N.firm.years.every(v => v >= 8) ? '흑자, 매출 3년 내리 8% 넘게 성장' : '';

  const strip = (key, zero) => { // 열두 번을 점으로. 가로는 돈의 크기
    const V = N.cases.map(c => 1 + c[key] / 100).sort((a, b) => a - b), lo = Math.log(.14), hi = Math.log(key === 'low' ? 1.06 : 3.9), x = v => 6 + (Math.log(v) - lo) / (hi - lo) * 188, U = [];
    const s = V.map(v => { const p = x(v); let r = 0; while (U.some(u => u.r === r && Math.abs(u.p - p) < 8.6)) r++; U.push({ p, r }); return `<circle cx="${p.toFixed(1)}" cy="${41 - r * 8.6}" r="4" fill="var(--s${v < .995 ? 3 : key === 'low' ? 2 : 0})"/>` }).join('');
    return `<svg class="strip" viewBox="0 0 200 48" preserveAspectRatio="xMinYMid" aria-hidden="true"><path d="M0 46H200M${x(1)} 2V46" stroke="var(--line)"/>${s}</svg>`;
  };
  function tiles() {
    const L = N.cases.map(c => c.low).sort((a, b) => a - b), half = L[Math.ceil(L.length / 2) - 1], f = N.firm, up = N.cases.filter(c => c.end > 0).length, n = N.cases.length, T = [];
    const put = (id, h, big, p, fig) => T.push(`<button type="button" class="tile" data-now="${id}"><h2>${h}<u>자세히</u></h2><div class="big">${big}</div>${fig}<p>${p}</p></button>`);
    put('low', `${won(1)} 원으로 가장 물렸을 때`, `절반은 ${won(1 + half / 100)} 원까지`, `가장 나빴던 때는 ${won(1 + L[0] / 100)} 원. 2년 안에 산 값을 못 되찾은 것이 ${ko(N.cases.filter(c => c.back == null).length)} 번입니다`, strip('low'));
    put('end', '1년 뒤에 이익이었나', `${n}번 중 ${up}번`, N.same.up - N.every.up >= 10 ? `아무 날에나 산 것은 100번에 ${N.every.up}번이었습니다` : `아무 날에나 사도 100번에 ${N.every.up}번이라, 더 자주 이기는 자리는 아니었습니다`, strip('end'));
    if (f) {
      const m = Math.max(f.last, f.half), bar = (y, v, c, t) => { const w = Math.max(3, v / m * 88); return `<rect y="${y}" width="${w.toFixed(1)}" height="11" fill="${c}"/><text x="${(w + 6).toFixed(1)}" y="${y + 10}">${v}% ${t}</text>` };
      put('firm', '지금 값에 필요한 매출 성장', `해마다 ${f.keep}%`, `시장은 지금의 이익이 오래가지 못한다고 보는 셈입니다`, `<svg class="strip" viewBox="0 0 200 48" preserveAspectRatio="xMinYMid" aria-hidden="true">${bar(1, f.keep, 'var(--ink)', '이익률이 그대로면')}${bar(18, f.half, 'var(--soft)', '이익률이 절반이면')}${bar(35, f.last, 'var(--s0)', '최근 분기 실제')}</svg>`);
      put('when', '다시 볼 날', `${day(f.next)}<small>실적 발표 예정</small>`, `회사가 낸 예상입니다. 이익률은 지난 분기 ${f.gmlast}에서 이미 낮춰 잡았습니다`, `<dl class="goal"><div><dt>매출</dt><dd>${f.rev} 달러</dd></div><div><dt>매출총이익률</dt><dd>${f.gm}</dd></div></dl>`);
    }
    return T.join('');
  }

  function draw(box) {
    const W = box.clientWidth, H = box.clientHeight; if (W < 50 || H < 50) return;
    const C = N.cases, R = W < 560 ? 62 : 84, PT = 24, PB = H - 24, past = W < 560 ? .22 : .27, X0 = (W - R) * past, X1 = W - R, P = N.pre;
    const all = [...C.flatMap(c => c.f), ...P], lo = Math.log(Math.min(...all) * (H < 340 ? .72 : .8)), hi = Math.log(Math.max(...all) * 1.2), Y = v => PT + (hi - Math.log(v)) / (hi - lo) * (PB - PT);
    const xf = i => X0 + i / 84 * (X1 - X0), xp = i => X0 - (P.length - 1 - i) / 84 * (X1 - X0), path = (a, x) => 'M' + a.map((v, i) => x(i).toFixed(1) + ' ' + Y(v).toFixed(1)).join('L');
    let s = '';
    for (const v of [4, 2, 1, .5, .25]) if (Math.log(v) < hi && Math.log(v) > lo) s += `<path d="M0 ${Y(v).toFixed(1)}H${X1}" stroke="var(--${v === 1 ? 'mute' : 'hair'})"${v === 1 ? ' stroke-dasharray="4 4"' : ''}/><text x="${X1 + 10}" y="${(Y(v) + 4).toFixed(1)}">${won(v)} 원</text>`;
    [[21, '한 달 뒤'], [63, '석 달'], [126, '여섯 달'], [252, '1년 뒤']].filter(x => W > 560 || x[0] !== 63).forEach(([d, t]) => { const x = xf(d / 3); s += `<path d="M${x} ${PT}V${PB}" stroke="var(--hair)"/><text x="${x}" y="${H - 5}" text-anchor="${d === 252 ? 'end' : 'middle'}">${t}</text>` });
    C.forEach((c, i) => { const hot = on === i, dim = on != null && !hot; s += `<path data-line="${i}" d="${path(c.f, xf)}" fill="none" stroke="var(--s${c.end > 0 ? 0 : 3})" stroke-width="${hot ? 3 : 1.6}" opacity="${dim ? .16 : hot ? 1 : .62}" stroke-linejoin="round"/>` });
    s += `<path d="M${X0} ${PT - 8}V${PB}" stroke="var(--ink)"/><text class="tag" x="${X0 + 7}" y="${PT - 9}">지금 산다면</text>${W > 560 ? `<text x="${X0 - 7}" y="${PT - 9}" text-anchor="end">여기까지 온 길</text>` : ''}`;
    s += `<path d="${path(P, xp)}" fill="none" stroke="var(--ink)" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/><circle cx="${X0}" cy="${Y(1)}" r="6" fill="var(--ink)"/>`;
    const tag = (i, up) => { const c = C[i], ys = c.f.slice(W < 560 ? -40 : -16).map(Y), y = up ? Math.min(...ys) : Math.max(...ys); return `<text class="tag" x="${X1 - 6}" y="${(y + (up ? -8 : 17)).toFixed(1)}" text-anchor="end" style="fill:var(--${c.end > 0 ? 't0' : 't3'});paint-order:stroke;stroke:var(--bg);stroke-width:4px">${ym(c.d)}에 산 것</text>` };
    const by = C.map((c, i) => i).sort((a, b) => C[b].end - C[a].end);
    s += on != null ? tag(on, C[on].f.at(-1) >= 1) : tag(by[0], true) + tag(by.at(-1), false);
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
    if (on == null) { const n = N.cases.length, u = N.cases.filter(c => c.end > 0).length; return `<i class="k r"></i>1년 뒤 이익 ${u}번 <i class="k b"></i>손실 ${n - u}번` }
    const c = N.cases[on]; return `${ym(c.d)} <b>가장 깊을 때 ${won(1 + c.low / 100)}, 1년 뒤 ${won(1 + c.end / 100)} 원</b>`;
  }

  const row = a => `<tr>${a.map((v, i) => i ? `<td>${v}</td>` : `<th>${v}</th>`).join('')}</tr>`, headrow = a => `<tr class="hd">${a.map(v => `<th>${v}</th>`).join('')}</tr>`;
  function more(id) {
    const n = N.cases.length, f = N.firm, B = N.big, shut = '<button type="button" id="shut">닫기</button>';
    if (id === 'low') return `<h2>${ko(n)} 번을 하나씩</h2><p>${won(1)} 원을 샀을 때의 돈입니다. 산 값은 다음 날 시가, 나머지는 종가로 셌습니다.</p><table class="nt">${headrow(['산 때', '가장 깊을 때', '산 값 되찾기', '1년 뒤'])}${N.cases.map(c => row([ym(c.d), won(1 + c.low / 100), c.back == null ? '2년 안에 못 되찾음' : c.back ? c.back + '거래일' : '물리지 않음', `<span class="${c.end > 0 ? 'up' : 'down'}">${won(1 + c.end / 100)}</span>`])).join('')}</table><p>오늘처럼 ${N.k}거래일째에도 40% 넘게 빠져 있던 ${ko(N.still.n)} 번만 세면 ${N.still.up}%가 올랐고, 깊이의 가운데 값은 ${won(1 + N.still.low / 100)} 원입니다. 몇 번을 넣고 빼느냐에 이만큼 달라집니다.</p>${shut}`;
    if (id === 'end') return `<h2>아무 날에나 산 것과 견주면</h2><p>엔비디아는 크게 오른 회사라 무엇을 세어도 좋게 나옵니다. 그래서 아무 날과, 다른 큰 회사와 견줍니다.</p><table class="nt">${headrow(['산 자리', '횟수', '1년 뒤 이익', '가운데 값'])}${row(['지금 같은 자리', n, N.same.up + '%', sg(N.same.mid)])}${row(['이 회사, 아무 날', N.every.n.toLocaleString(), N.every.up + '%', sg(N.every.mid)])}${row(['큰 회사가 40% 넘게 빠진 첫날', B.n, B.up + '%', sg(B.mid)])}${row(['그 가운데 흑자이고 매출이 8% 넘게 는 곳', B.grow.n, B.grow.up + '%', sg(B.grow.mid)])}${row(['큰 회사, 아무 날', '전체', B.every + '%', sg(B.everymid)])}</table><p>이긴 비율은 아무 날과 비슷하고, 벌 때의 크기는 더 컸습니다. 대신 더 깊이 물렸습니다. 가장 깊을 때의 가운데 값이 지금 같은 자리는 ${sg(N.same.low)}, 아무 날은 ${sg(N.every.low)}입니다.</p><p>큰 회사는 2010년부터 그때그때 S&amp;P 500에 있던 곳입니다. 2020년과 2022년에 몰려 있고, 사라진 회사가 일부 빠져 실제보다 좋게 보입니다. 이 회사는 ${N.from}년부터 셌고, 앞쪽은 지금보다 훨씬 작은 회사였습니다.</p>${shut}`;
    if (id === 'firm') return `<h2>지금 값이 맞으려면</h2><p>지금 회사 값에서 거꾸로 셈한, 앞으로 다섯 해 동안의 매출 성장입니다.</p><table class="nt">${headrow(['영업이익률', '해마다 필요한 성장', '가정을 바꾸면'])}${row([`${f.margin}% (지금)`, f.keep + '%', `${f.keepr[0] < 0 ? '−' + -f.keepr[0] : f.keepr[0]}~${f.keepr[1]}%`])}${row([`${f.halfm}% (절반)`, f.half + '%', `${f.halfr[0]}~${f.halfr[1]}%`])}</table><p>해마다 9%의 수익을 바란다고 놓았고, 8%와 10%로 바꾼 것이 오른쪽 칸입니다. 다섯 해 뒤부터는 성장이 3%까지 천천히 느려지고, 세금은 23%로 봅니다.</p><p>최근 분기(${f.q}) 매출은 한 해 전보다 ${f.last}% 늘었습니다. 필요한 성장이 낮다는 것은 시장이 이 이익이 오래가지 않는다고 본다는 뜻이기도 합니다.</p>${shut}`;
    return `<h2>${day(f.next)}에 볼 것</h2><table class="nt">${headrow(['숫자', '회사가 말한 것', '지난 분기'])}${row(['매출', f.rev + ' 달러', '1,158억 달러'])}${row(['매출총이익률', f.gm, f.gmlast])}</table><p>이익률이 이보다 낮으면 지금 값에 필요한 성장이 해마다 ${f.keep}%에서 ${f.half}% 쪽으로 올라갑니다. 12월에 밝힌 내부 회계 관리의 약점을 고쳤는지도 연간 보고서에서 봅니다.</p><p>한 달 기다린다고 더 싸게 산 것은 아닙니다. ${n}번 중 ${N.cases.length * N.same.cheaper / 100 + .5 | 0}번만 더 쌌고, 아무 날에 산 때와 비슷했습니다.</p>${shut}`;
  }
  return { live, set(n) { N = n; on = null }, head, turn, say, ok, tiles, draw, read, more, get sum() { return sum }, set sum(v) { sum = v }, pick(x, y) { const k = hit(x, y); if (k === on) return false; on = k; return true }, clear() { if (on == null) return false; on = null; return true } };
})();
