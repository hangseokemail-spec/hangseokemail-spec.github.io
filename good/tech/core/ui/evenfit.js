/* 석스 공용 고른 줄 맞춤 — 두 줄 넘는 글을 양 끝까지 맞추되 벌어짐을 줄마다 고르게 나눈다 (2026-12-27 석스님 "총평 글자정렬 상태도 다시", "글자정렬 완전 구린대.. 이러면 보기가 싫어")
   왜 만들었나: textfit.js의 data-words는 한 줄만 글자 폭의 7%를 넘게 벌어져도 그 문단 전체를 왼쪽 정렬로 돌렸다. 그래서 한 화면에 끝이 맞는 문단과 들쭉날쭉한 문단이 섞였고, 휴대폰에서는 모두 들쭉날쭉했다.
   하는 일: ① 낱말과 조사, 숫자와 단위를 가르지 않는 자리에서만 줄을 바꾼다 ② 문단 전체를 보고 줄마다 남는 폭이 가장 고른 줄바꿈 자리를 셈으로 고른다(줄 수는 늘지 않는다. 좁은 칸의 긴 글만 한 줄까지)
     ③ 남는 폭을 글자 사이(글자 폭의 6%까지, 좁은 칸은 8%, 한 줄이 유난히 짧을 때만 9%)와 낱말 사이에 나눠 넣는다 ④ 실제로 그려진 줄을 재서 끝을 마저 맞춘다.
   브라우저의 양쪽 정렬을 쓰지 않으므로 사파리와 크롬이 같은 모양이다. 한 줄에 글자가 18개보다 적게 드는 좁은 칸은 벌리면 구멍이 나서 왼쪽 정렬로 둔다.
   여섯 줄까지의 짧은 글이 좁은 칸(글자 26개 안)에서 낱말 사이가 0.22글자(넓은 칸은 0.26글자, 12/27 석스님 화면에서 벌어진 줄이 보여 낮춤) 넘게 벌어지면, 같은 목록의 글을 모두 왼쪽 정렬로 돌리고 줄 길이만 고르게 나눈다(fit(el, true), textfit.js가 부름).
   쓰기: 이 파일을 textfit.js 앞에 걸고 textfit.js 태그에 data-engine="even"을 붙인다. 고를 글, 다시 하는 때, 빼는 자리(data-textfit="off")는 textfit.js가 하던 그대로다.
   시험 node core/ui/test_evenfit.mjs */
(() => {
  if (window.EvenFit) return;
  // 띄어 써도 한 덩어리로 두는 말: 지수 이름, 날짜, 숫자와 단위
  const KEEP = /S&P\s?500|S&P\s?동일가중|나스닥\s?(?:100|종합)|러셀\s?2000|다우\s?존스|\d[\d,.]*\s(?:%p|%|bp|배|달러|원|GW|만\s?명|억\s?달러|조\s?원|억\s?원)|\d{4}년\s\d{1,2}월(?:\s\d{1,2}일)?|\d{1,2}월\s\d{1,2}일/g;
  const n = x => parseFloat(x) || 0, rg = document.createRange();   // 글자 사이는 글자 폭의 5.5%까지 벌리고 2.2%까지 좁힌다. 남는 몫은 낱말 사이로
  const st = new WeakMap(), css = (b, k, v) => b.style.setProperty(k, v, 'important');
  const inl = d => d === 'inline' || d === 'contents';
  function undo(el) {
    const s = st.get(el); if (!s) return; if (s.fz) el.style.removeProperty('font-size'); for (const b of s.box) if (b.parentNode) { while (b.firstChild) b.parentNode.insertBefore(b.firstChild, b); b.remove(); }
    for (const b of s.br) b.remove(); el.normalize(); for (const k of ['white-space', 'text-align', 'letter-spacing', 'word-spacing']) el.style.removeProperty(k); el.style.removeProperty('text-wrap'); el.removeAttribute('data-ef'); st.delete(el);
  }
  // 문단을 '나눌 수 없는 덩어리'로: 글자 자리(노드, 번호)를 한 줄로 펴고, 빈칸 가운데 KEEP 안이 아닌 곳에서만 나눈다
  function chunks(el) {
    const S = [], no = new Set(); let txt = '';
    const walk = (b, nw) => { for (let k = b.firstChild; k; k = k.nextSibling) {
      if (k.nodeType === 3) { if (nw) for (let i = 0; i < k.length; i++) no.add(txt.length + i); for (let i = 0; i < k.length; i++) S.push([k, i]); txt += k.data; continue; }
      if (k.nodeType !== 1) continue; if (k.tagName === 'BR') return false; const c = getComputedStyle(k); if (c.display === 'none' || c.position === 'absolute') continue; if (c.float !== 'none') return false;
      if (inl(c.display) && !/^(IMG|BUTTON|svg)$/i.test(k.tagName)) { if (walk(k, nw || c.whiteSpace === 'nowrap') === false) return false; } else { S.push([k, -1]); txt += '\uFFFC'; } } };
    if (walk(el) === false) return null; let m; KEEP.lastIndex = 0; while ((m = KEEP.exec(txt))) for (let i = m.index; i < m.index + m[0].length; i++) if (/\s/.test(txt[i])) no.add(i);
    for (let i = 1; i < txt.length; i++) if (txt[i] === '\uFFFC' && /\s/.test(txt[i - 1]) && S[i][0].offsetWidth < 48) no.add(i - 1);   // 문장 끝의 작은 근거 단추(①)는 앞 낱말에 붙인다
    const out = []; let a = -1; const sp = i => /[ \t\n\r\f]/.test(txt[i]) && !no.has(i);
    for (let i = 0; i <= txt.length; i++) if (i < txt.length && !sp(i)) { if (a < 0) a = i; } else if (a >= 0) { out.push({a, b: i, ch: i - a, t: txt.slice(a, i)}); a = -1; }
    return {S, C: out};
  }
  function rectOf(S, a, b) { let l = 1e9, r = -1e9; const put = q => { if (q.width) { l = Math.min(l, q.left); r = Math.max(r, q.right); } };
    for (let i = a; i < b;) { const [k, at] = S[i]; if (at < 0) { put(k.getBoundingClientRect()); i++; continue; } let j = i; while (j + 1 < b && S[j + 1][0] === k) j++; rg.setStart(k, at); rg.setEnd(k, S[j][1] + 1); for (const q of rg.getClientRects()) put(q); i = j + 1; } return [l, r]; }
  // 헐거운 문단은 글자 크기를 위아래로 조금(3% 안 — 문단끼리 크기가 달라 보이지 않는 만큼)만 바꿔 줄을 다시 나눠 보고, 가장 덜 벌어지는 크기를 쓴다. 줄 수와 높이는 늘리지 않는다
  function best(el) {
    undo(el); const f0 = n(getComputedStyle(el).fontSize), h0 = el.offsetHeight, K = [1, .985, .97, 1.015]; let top = null, last = 0;
    const go = k => { undo(el); if (k !== 1) { css(el, 'font-size', (f0 * k).toFixed(2) + 'px'); const z = n(getComputedStyle(el).fontSize) / (f0 * k); if (Math.abs(z - 1) > .01) css(el, 'font-size', (f0 * k / z).toFixed(2) + 'px'); }   /* 앱이 글자를 키워 보여 주면(클로드 앱 1.12배) 적은 크기가 한 번 더 커지므로 되나눈다 */ const q = fit(el, 'tight'), s = st.get(el); if (k !== 1) { if (s) s.fz = 1; else el.style.removeProperty('font-size'); } last = k; return q; };
    for (const k of K) { if (k < 1 && f0 >= 14 && f0 * k < 14) continue;   /* 문장은 14px 아래로 줄이지 않는다(12/29: 사파리 핫이슈 본문이 14에서 13.58로 작아졌다) */ const q = go(k), s = st.get(el); if (!q || !s) continue; const v = (s.loose || 0) + Math.abs(1 - k) * .35 + (el.offsetHeight > h0 + 1 ? 9 : 0); if (!top || v < top[1]) top = [k, v]; if (k === 1 && v < .05) break; }
    if (!top) { undo(el); return; } return last === top[0] ? {L: 0, gp: 0, ...(st.get(el).out || {})} : go(top[0]);
  }
  function fit(el, how) {
    const left = how === true, tight = how === 'tight', TOP = tight ? .13 : .11, GM = tight ? .24 : .4, SHR = tight ? -.03 : -.022;   // tight: 남는 폭을 낱말 사이보다 글자 사이에 더 나눠 끝을 맞춘다(12/27 석스님 "문단 정렬 제대로..아래쪽 도형과 문단 가로폭을 맞춰야지")
    undo(el); if (!el.isConnected || !el.offsetWidth) return; const c = getComputedStyle(el), fs = n(c.fontSize), f = el.getClientRects(), own = c.columnCount !== 'auto' && +c.columnCount > 1 ? +c.columnCount : 1;
    let W = (f.length > 1 ? f[0].width : el.getBoundingClientRect().width) - n(c.paddingLeft) - n(c.paddingRight) - n(c.borderLeftWidth) - n(c.borderRightWidth); if (own > 1) W = (W - (own - 1) * (c.columnGap === 'normal' ? fs : n(c.columnGap))) / own;
    W = Math.floor(W * 4) / 4 - .5; const TR = tight ? .105 : W < fs * 24 ? .08 : .06;   // 글자 사이를 벌리는 상한: 좁은 칸은 8%
    if (W < fs * 18) { st.set(el, {box: [], br: []}); css(el, 'text-align', 'left'); css(el, 'text-wrap', 'pretty'); return; }   // 한 줄에 낱말이 서너 개뿐인 좁은 제목은 벌리면 구멍이 난다
    const X = chunks(el); if (!X || X.C.length < 3) return; const {S, C} = X, N = C.length;
    const set = (k, v) => el.style.setProperty(k, v, 'important'), rec = {box: [], br: [], w: 0}; st.set(el, rec);
    set('white-space', 'nowrap'); set('text-align', 'left');   // 한 줄로 펴서 잰다
    for (const q of C) { const [l, r] = rectOf(S, q.a, q.b); q.l = l; q.w = r - l; } const gap = []; for (let i = 1; i < N; i++) gap.push(C[i].l - C[i - 1].l - C[i - 1].w); const good = gap.filter(g => g > 0).sort((a, b) => a - b), sp = good[good.length >> 1] || fs * .28,
      lo = Math.min(0, ...[...el.querySelectorAll('*')].map(k => n(getComputedStyle(k).letterSpacing) - n(c.letterSpacing))), flr = sp + lo, FL = Math.min(.2, flr / fs - 1e-6);   /* flr: 자간을 더 좁힌 굵은 글씨 안의 빈칸 폭. FL: 빈칸을 글자의 0.2배보다 좁히지 않는다. 사파리의 명조처럼 처음부터 그보다 좁은 글은 제 폭 아래로만 안 좁힌다(12/29: 0.2로 못 박아 두니 맞는 줄바꿈이 하나도 없다고 보고 문단을 통째로 포기했다) */
    if (C.some(q => q.w > W)) { undo(el); return; }
    // 앞에서부터 채울 때의 줄 수 = 늘리지 않을 상한
    let L0 = 1, x = 0; for (const q of C) { if (x && x + sp + q.w > W) { L0++; x = q.w; } else x += (x ? sp : 0) + q.w; }
    const pw = [0], pc = [0]; for (const q of C) { pw.push(pw[pw.length - 1] + q.w); pc.push(pc[pc.length - 1] + q.ch); }
    // 한 줄의 셈: 남는 폭 s를 글자 사이(tr)와 낱말 사이(gp)로
    const lay = (a, b) => { if (left) return {nat: pw[b] - pw[a] + (b - a - 1) * sp, tr: 0, gp: 0, g: b - a - 1}; const g = b - a - 1, nat = pw[b] - pw[a] + g * sp, s = W - nat, ch = Math.max(1, pc[b] - pc[a] + g - 1); let tr = Math.max(SHR, Math.min(TR, s / (ch + g * (tight ? 1.8 : 5)) / fs)); if (!g) tr = s / ch / fs; else if (s - tr * fs * ch > g * fs * GM) tr = Math.min(TOP, Math.max(tr, (s - g * fs * GM) / ch / fs));   // 긴 낱말 앞에서 짧게 끝난 줄: 낱말 사이가 0.4글자를 넘게 벌어질 몫은 글자 사이로 더(core/WRITING.md 상한 0.12보다 좁게)
      const gp = g ? (s - tr * fs * ch) / g : 0; return {nat, tr, gp: gp / fs, g}; }, GP = tight ? .6 : .32;   // 낱말 사이는 0.32글자까지만 벌린다. 그래도 남으면 그 줄만 조금 짧게 끝낸다(구멍 난 줄보다 낫다)
    const cost = (a, b) => { const q = lay(a, b); if (left) { const s = (W - q.nat) / fs; return s < 0 ? Infinity : b === N ? (q.nat < W * .2 ? 90 : 0) : s * s; } if (q.nat + SHR * fs * (pc[b] - pc[a]) > W) return Infinity; if (b === N) return q.nat < W * .12 && N > 6 ? 1.2 : q.nat > W ? Infinity : 0; if (q.gp < (tight ? -.08 : -.06) || flr / fs + Math.min(0, q.tr) + Math.min(0, q.gp) < FL) return Infinity; const u = Math.abs(q.tr) / .03, v = Math.max(0, q.gp) / .16; return u * u * .5 + v * v + (q.gp > .45 ? (q.gp - .45) * 40 : 0) + (q.g ? 0 : 30); };
    const LM = L0 + (!tight && W < fs * 24 && L0 > 5 ? 1 : 0), best = Array.from({length: LM + 1}, () => new Float64Array(N + 1).fill(Infinity)), from = best.map(() => new Int32Array(N + 1)); best[0][0] = 0;
    for (let k = 1; k <= LM; k++) for (let b = k; b <= N; b++) for (let a = b - 1; a >= k - 1; a--) { const z = cost(a, b); if (z === Infinity && pw[b] - pw[a] > W * 1.1) break; const v = best[k - 1][a] + z; if (v < best[k][b]) { best[k][b] = v; from[k][b] = a; } }
    let L = 0; for (let k = 1; k <= LM; k++) if (best[k][N] < Infinity && (!L || best[k][N] < best[L][N] * (k > L0 ? .8 : 1))) L = k;   // 좁은 칸의 긴 글은 눈에 띄게 고르게 될 때만 한 줄 더
    if (!L) { undo(el); return; }   // 맞는 줄바꿈이 없으면 원래대로(안 풀면 한 줄로 펴진 채 옆이 잘린다)
    const cut = []; for (let k = L, b = N; k > 0; k--) { const a = from[k][b]; cut.unshift([a, b]); b = a; }
    // 뒤에서부터 넣는다(앞 글자 자리가 흔들리지 않게)
    const short = new Set(), LS = new Map(), ln = [], at0 = [];   // at0: 줄 안의 단추와 그림
     rec.gp = 0; for (let k = cut.length - 1; k >= 0; k--) { const [a, b] = cut[k], q = b === N ? {tr: 0, gp: 0} : lay(a, b); rec.gp = Math.max(rec.gp, q.gp); if (q.gp > GP) { q.tr = Math.max(q.tr, Math.min(TOP, (W - q.nat - GP * fs * q.g) / Math.max(1, pc[b] - pc[a] + q.g - 1) / fs)); q.gp = GP; short.add(k); } if (b === N) { const m = cut.length > 1 ? lay(...cut[k - 1]) : null, me = lay(a, b); if (me.nat > W) q.tr = Math.max(Math.min(0, me.tr), Math.min(0, FL - flr / fs)); }
      const i0 = C[a].a; let first = null;
      if (q.tr || q.gp) for (let i = C[b - 1].b; i > i0;) { const [nd, at] = S[i - 1]; let j = i - 1; while (j > i0 && S[j - 1][0] === nd) j--; i = j; if (at < 0) { (at0[k] = at0[k] || []).push(nd); continue; }
        const s = S[j][1]; if (at + 1 < nd.length) nd.splitText(at + 1); const mid = s > 0 ? nd.splitText(s) : nd, bx = document.createElement('tf-l'), P = mid.parentNode; if (!LS.has(P)) LS.set(P, n(getComputedStyle(P).letterSpacing));
        css(bx, 'letter-spacing', (LS.get(P) + q.tr * fs).toFixed(3) + 'px'); css(bx, 'word-spacing', (q.gp * fs).toFixed(3) + 'px'); P.insertBefore(bx, mid); bx.append(mid); rec.box.push(bx); (ln[k] = ln[k] || []).push(bx); if (j === i0) first = bx; }
      if (k) { const [nd, at] = S[i0], br = document.createElement('br'); br.className = 'ef-br'; const ref = first || (at > 0 ? nd.splitText(at) : nd); ref.parentNode.insertBefore(br, ref); rec.br.push(br); } }
    // 셈과 실제의 차이(브라우저의 반올림, 꾸밈 경계)를 재서 낱말 사이로 마저 맞춘다
    for (let pass = 0; pass < 3; pass++) { const fix = [];
      for (let k = 0; k < cut.length - 1; k++) { if (!ln[k]) continue; const g = (ln[k].map(x => x.textContent).join('').match(/[ \t\n]/g) || []).length;   /* '7월 10일'처럼 떼지 않는 빈칸까지 센다. 안 세면 두 배로 벌어지거나 덜 찬다 */  let l = 1e9, r = -1e9; for (const x of [...ln[k], ...(at0[k] || [])]) for (const z of x.getClientRects()) if (z.width) { l = Math.min(l, z.left); r = Math.max(r, z.right); }
        const d = W - (r - l) + Math.max(0, lay(...cut[k]).tr * fs); if (Math.abs(d) > .4 && Math.abs(d) < fs * 2 && !(d > 0 && short.has(k))) fix.push([ln[k], g ? d / g : d, lay(...cut[k]).tr, g, pc[cut[k][1]] - pc[cut[k][0]] + g]); }   // 끝 글자 뒤에 붙는 자간은 줄 밖으로 친다
      for (const [B, d, tr, g, ch] of fix) for (const bx of B) { if (!g) { css(bx, 'letter-spacing', Math.min(.1 * fs, n(bx.style.letterSpacing) + d / Math.max(1, ch - 1)).toFixed(3) + 'px'); continue; } const w = n(bx.style.wordSpacing) + d, lo = Math.min(0, FL * fs - flr - tr * fs); css(bx, 'word-spacing', Math.max(w, lo).toFixed(3) + 'px'); if (w < lo) css(bx, 'letter-spacing', (n(bx.style.letterSpacing) - (lo - w) * g / ch).toFixed(3) + 'px'); } /* 빈칸이 FL보다 좁아질 몫은 글자 사이로 */ if (!fix.length) break; }
    rec.loose = left ? .075 : Math.max(0, ...cut.slice(0, -1).map(([a, b]) => (W - lay(a, b).nat) / W)); rec.w = Math.round(el.clientWidth); rec.fs = fs; el.dataset.ef = L + '/' + L0 + (left ? 'L' : ''); return rec.out = {L, gp: rec.gp, em: W / fs};
  }
  window.EvenFit = {fit(el, how) { try { return how === 'tight' ? best(el) : fit(el, how); } catch (e) { undo(el); console.warn('고른 줄 맞춤', e); } }, undo, loose: el => (st.get(el) || {}).loose || 0};
})();
