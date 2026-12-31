/* 석코노미 v3 그리기 (2026-12-13 석스님 13:41 재기획 — core/council/2026-12-13-seokonomy-v3/).
   호 원고가 탭과 블록을 그대로 담는다: x.tabs[{id,name,title,dek,blocks[]}]. 화면은 블록을 순서대로 그릴 뿐 — 칸 이름·배지·이동 단추·표지 줄이 없다.
   블록 t: p · h · pair(left{h,items}|right{h,scorecard}) · box{h,text} · table{cols,rows,align,note} · flow{items[{h,text}]} · list{items} ·
           est{text}(추정 — 화면이 [추정] 표시) · watch{h,rows[{what,when,if,else}]} · src{items} · quote{text,who}.
   숫자 토큰 {{nN}}·⟦…⟧는 lib.js fillNums가 x.nums로 채운다. 숫자 성적표(pair.right.scorecard)는 서버 표 core/seokonomy/week/<date>-tables.json(코드 칸).
   제목(h1.v3-title)은 본문 폭(가로선)과 같은 길이로 맞춘다 — fitTitle: 한 줄로 들면 글자 크기를 폭에 맞추고, 아니면 두 줄로 나눠 두 줄 다 폭에 맞춘다. */
window.SKV3 = (() => {
  const T = s => s == null ? '' : String(s);
  const F = (s, N) => fillNums(T(s).replace(/\[(\d+(?:\s*,\s*\d+)*)\]/g, (m, g) => `\u0001${g.replace(/\s+/g, '')}\u0002`), N)
    .replace(/\u0001([\d,]+)\u0002/g, (m, g) => g.split(',').map(n => `<a class="v3-ref sup" data-ref="${n}" href="#">${n}</a>`).join(''))
    .replace(/class="n num /g, (m, i, all) => /^[^>]*>[^<]*~[^<]* [^<]*</.test(all.slice(i)) ? 'class="n rng num ' : m);   // 띄어쓰기 있는 범위 숫자(900억~950억 달러) 표시 · [1]·[2,3] → 원문 번호 링크(숫자 채우기 뒤 — 풍선 글 속 [1]은 그대로)
  const arr = v => v == null ? [] : Array.isArray(v) ? v : [v];
  const P = (v, N, cls) => arr(v).flatMap(s => T(s).split(/\n\s*\n/)).filter(s => s.trim()).map(s => `<p${cls ? ` class="${cls}"` : ''}>${F(s, N)}</p>`).join('');
  const H = (s, N) => s ? `<h2 class="v3-h">${F(s, N)}</h2>` : '';
  const pctx = v => v == null ? '–' : (v > 0 ? '+' : '') + Number(v).toFixed(2) + '%';

  function scorecard(TB) {
    const S = (TB && TB.numbers && TB.numbers.series || []).filter(r => r.last != null);
    if (!S.length) return '';
    return `<table class="v3-tbl v3-score" data-textfit="off"><thead><tr><th>이름</th><th class="r">지금</th><th class="r">한 주</th></tr></thead><tbody>${S.map(r =>
      `<tr><td>${esc(r.label)}</td><td class="r">${fmt(r.last, 2)}</td><td class="r ${r.d5 > 0 ? 'up' : r.d5 < 0 ? 'down' : ''}">${esc(r.d5_text || pctx(r.d5))}</td></tr>`).join('')}</tbody></table>`;
  }
  function side(s, N, TB) {
    if (!s) return '';
    const head = s.h ? `<h3>${F(s.h, N)}${s.scorecard && TB && TB.asof ? ` <small>${esc(sdate(TB.asof))} 마감</small>` : ''}</h3>` : '';
    const body = s.scorecard ? scorecard(TB) : (s.items ? `<ul class="v3-list">${arr(s.items).map(i => `<li>${F(i.text || i, N)}</li>`).join('')}</ul>` : P(s.text, N));
    return `<div class="v3-side">${head}${body}</div>`;
  }
  function table(b, N) {
    const al = b.align || [];
    const th = (b.cols || []).map((c, i) => `<th class="${al[i] === 'r' ? 'r' : ''}">${F(c, N)}</th>`).join('');
    const tr = (b.rows || []).map(r => `<tr${r._hl ? ' class="hl"' : ''}>${(Array.isArray(r) ? r : r.c || []).map((c, i) => `<td class="${al[i] === 'r' ? 'r' : ''}">${F(c, N)}</td>`).join('')}</tr>`).join('');
    return `<div class="v3-tw">${b.h ? `<h3 class="v3-th">${F(b.h, N)}</h3>` : ''}<table class="v3-tbl${b.wide ? ' wide' : ''}" data-textfit="off">${th ? `<thead><tr>${th}</tr></thead>` : ''}<tbody>${tr}</tbody></table>${b.note ? `<p class="v3-note">${F(b.note, N)}</p>` : ''}</div>`;
  }
  const BL = {
    p: (b, N) => P(b.text, N),
    h: (b, N) => H(b.text, N),
    pair: (b, N, TB) => `<div class="v3-pair">${side(b.left, N, TB)}${side(b.right, N, TB)}</div>`,
    box: (b, N) => `<div class="v3-box">${b.h ? `<h3>${F(b.h, N)}</h3>` : ''}${P(b.text, N)}</div>`,
    table,
    flow: (b, N) => `<div class="v3-flow">${b.h ? `<h3 class="v3-th">${F(b.h, N)}</h3>` : ''}<ol>${arr(b.items).map((it, i) => `<li><span class="v3-n">${i + 1}</span><div><b>${F(it.h, N)}</b>${P(it.text, N)}</div></li>`).join('')}</ol></div>`,
    list: (b, N) => `${b.h ? `<h3 class="v3-th">${F(b.h, N)}</h3>` : ''}<ul class="v3-list">${arr(b.items).map(i => `<li>${F(i.text || i, N)}</li>`).join('')}</ul>`,
    est: (b, N) => `<div class="v3-est">${P(b.text, N)}</div>`,
    quote: (b, N) => `<blockquote class="v3-q">${P(b.text, N)}${b.who ? `<cite>${esc(b.who)}</cite>` : ''}</blockquote>`,
    watch: (b, N) => `<div class="v3-watch"><h3 class="v3-th">${F(b.h || '앞으로 볼 것', N)}</h3>${arr(b.rows).map(r => `<div class="v3-w"><p class="v3-wh"><b>${F(r.what, N)}</b>${r.when ? `<span>${F(r.when, N)}</span>` : ''}</p>${r.if ? `<p class="v3-wi"><i>이렇게 나오면</i> ${F(r.if, N)}</p>` : ''}${r.else ? `<p class="v3-wi"><i>저렇게 나오면</i> ${F(r.else, N)}</p>` : ''}</div>`).join('')}</div>`,
    src: (b, N) => `<div class="v3-src"><p class="v3-srch">출처</p>${arr(b.items).map(s => `<p>${F(s, N)}</p>`).join('')}</div>`,
  };
  function render(id, x, TB) {
    const N = x.nums || {};
    const tab = (x.tabs || []).find(t => t.id === id) || (x.tabs || [])[0];
    ENC = x.refs_enc || null; if (ENC && ENC !== REFS) { REFS = ENC; URLS = null; unlockSaved().catch(() => null); } CUR = tab.id;
    if (!tab) return '<p>이 호를 읽지 못했습니다.</p>';
    const first = tab === (x.tabs || [])[0];
    const title = first && x.title ? x.title : tab.title;
    const head = `<div class="v3-head"><h1 class="v3-title${first ? ' cover' : ''}" data-textfit="off">${F(title, N)}</h1>${first && x.title && tab.title && tab.title !== x.title ? `<p class="v3-sub">${F(tab.title, N)}</p>` : ''}${tab.dek ? `<p class="v3-dek">${F(tab.dek, N)}</p>` : ''}</div>`;
    const R = b => (BL[b.t] || BL.p)(b, N, TB);
    const blocks = tab.blocks || [];
    if (!WIDE()) return `<article class="v3">${head}${blocks.map(R).join('')}${tab.id === 'week' ? react(x) : ''}</article>`;
    /* 넓은 가로 화면(아이패드 프로 12.9 가로·모니터 — 12/13 14:34·14:38 석스님 "가로형 한 페이지, 스크롤 안 내리고 필요한 걸 누르면 더 보이게"):
       일간지 Front·핫이슈처럼 한 화면 판. 본문은 절(h)마다 카드(제목 + 요약 short) — 누르면 그 절 전체가 떠 있는 창(ov)으로.
       한 주: 왼쪽 단(제목·지난주와 달라진 것) · 가운데 단(숫자 성적표·숫자로 본 한 주) · 오른쪽 단(칼럼 카드·앞으로 볼 것).
       다른 탭: 왼쪽 단(제목·머리글·앞으로 볼 것) · 오른쪽 판(맨 위 넓은 카드 lead + 절 카드). */
    OV = {};
    const secs = [], intro = [];
    let cur = null;
    for (const b of blocks) { if (b.t === 'h') { cur = {h: b, blocks: []}; secs.push(cur); } else if (cur) cur.blocks.push(b); else intro.push(b); }
    const watches = blocks.filter(b => b.t === 'watch'), srcs = blocks.filter(b => b.t === 'src');
    const keep = b => b.t !== 'watch' && b.t !== 'src';
    const reg = (k, html, long) => { OV[k] = {html, long}; return k; };   // 창에 띄울 글을 열쇠로 둠(long이면 화면 전체 읽기)
    const more = (k, label) => `<button class="v3-more" data-ov="${k}">${label || '자세히'} ›</button>`;
    const textLen = arr => arr.reduce((n, b) => n + JSON.stringify(b.text || b.rows || b.items || '').length, 0);
    /* 카드 채우기: 요약(short) 뒤에 본문 문단을 '통째로' 들어가는 만큼 보인다(fitWide가 잼 — 문단을 자르지 않음) */
    const fillPs = arr => arr.filter(b => b.t === 'p' || b.t === 'est').flatMap(b => arr_(b.text).flatMap(t => T(t).split(/\n\s*\n/))).filter(t => t.trim())
      .map(t => `<p class="v3-fp">${F(t, N)}</p>`).join('');
    const wrows = watches.flatMap(w => arr(w.rows));
    const head1 = w => String(w || '').split(/\s+—\s+/)[0];   // 카드에는 무엇만, 날짜·두 갈래는 눌러서(12/13 16:00 "제목이라도 봐야 관심이")
    const wlist = wrows.length ? `<div class="v3-wl"><h3 class="v3-th">앞으로 볼 것</h3><div class="v3-chips">${wrows.map((r, i) =>
      `<button class="v3-chip" data-ov="${reg('w' + i, BL.watch({h: '앞으로 볼 것', rows: [r]}, N))}"><b>${F(head1(r.what), N)}</b>${r.when ? `<span>${F(r.when, N)}</span>` : ''}</button>`).join('')}</div></div>` : '';
    /* 출처 단추는 두지 않는다(12/13 16:00 "출처라고 따로 쓸 이유는 없어") — 열 수 있는 원문은 refs 번호 링크로 */
    const srcBtn = (tab.refs || []).length ? `<p class="v3-srcbtn">${more(reg('refs', refsHtml(tab.refs)), `원문 ${tab.refs.length}편`)}</p>` : '', refBtn = '';
    const secHtml = c => H(c.h.text, N) + c.blocks.filter(keep).map(R).join('');
    if (tab.id === 'week') {
      const pair = blocks.find(b => b.t === 'pair');
      const pre = intro.filter(b => b !== pair && keep(b));
      const col = secs[0];
      const colHtml = col ? `<div class="v3-card v3-col v3-fill">${H(col.h.text, N)}${col.h.short ? `<p class="v3-short">${F(col.h.short, N)}</p>` : ''}<div class="v3-fps">${fillPs(col.blocks)}</div>${more(reg('col', secHtml(col), true), '칼럼 전문')}</div>` : '';
      return `<article class="v3 v3w week"><div class="v3c v3c1">${head}${pair && pair.left ? side(pair.left, N, TB) : ''}</div>
        <div class="v3c v3c2">${pair && pair.right ? side(pair.right, N, TB) : ''}${pre.map(R).join('')}</div>
        <div class="v3c v3c3">${colHtml}${wlist}${srcBtn}${refBtn}${react(x)}</div></article>`;
    }
    /* 왼쪽 단: 앞으로 볼 것이 있는 탭(길목)은 목록, 없는 탭은 머리 절(입구 글)을 통째로 — 12/13 15:22 "넷앱 얘기를 앞으로 볼 것 자리에" */
    const introK = intro.filter(keep);
    const left = wlist ? wlist : (introK.length ? `<div class="v3-intro v3-fill"><div class="v3-fps">${introK.map(R).join('')}</div>${more(reg('intro', introK.map(R).join(''), textLen(introK) > 1100), '이어 읽기')}</div>` : '');
    const leadCard = wlist ? `<div class="v3-card v3-lead"><p class="v3-short">${F(tab.lead || '', N)}</p>${introK.length ? more(reg('intro', introK.map(R).join(''), textLen(introK) > 1100), '처음부터 읽기') : ''}</div>` : '';
    const cards = secs.map((c, i) => `<div class="v3-card v3-fill"><p class="v3-cn">${i + 1}</p>${H(c.h.text, N)}${c.h.short ? `<p class="v3-short">${F(c.h.short, N)}</p>` : ''}<div class="v3-fps">${c.h.teaser ? `<p class="v3-fp">${F(c.h.teaser, N)}</p>` : ''}${fillPs(c.blocks)}</div>${more(reg('s' + i, secHtml(c), textLen(c.blocks) > 1100))}</div>`).join('');
    return `<article class="v3 v3w${wlist ? '' : ' nolead'}"><div class="v3c v3c1">${head}${left}${srcBtn}${refBtn}</div>
      <div class="v3c v3-board n${secs.length}">${leadCard}${cards}</div></article>`;
  }
  /* 원문 링크(12/13 15:22 "번호로 원문 링크, 비번 친 사람만, 한 번 넣으면 그 기기에서는 자연스럽게") — 주소는 호 원고 refs_enc에 암호로만 있다.
     비밀번호로 키를 만들어(PBKDF2-SHA256 20만 번 → AES-GCM) 풀고, 풀린 키는 이 기기 브라우저에만 둔다. 비밀번호 자체는 어디에도 두지 않는다. */
  let REFS = null, ENC = null, URLS = null, CUR = '';
  const LSK = 'seokonomy-refkey-v1';
  const seoksKeep = async () => window.SeoksKeep || (await import('/core/ui/keep.js?v=1').catch(() => 0), window.SeoksKeep);
  const b64 = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
  /* 열쇠 = 비밀번호를 PBKDF2-SHA256 20만 번(고정 소금) 돌린 32바이트 — 이 기기 브라우저에만 둔다(비밀번호는 어디에도 두지 않음).
     v1(옛 1호): 그 32바이트가 곧 AES-GCM 열쇠. v2: 그 32바이트가 X25519 비밀 열쇠 — 서버는 공개 열쇠로만 잠그므로 비밀번호 없이 매주 자동으로 잠근다. */
  const SALT = 'seokonomy-refs-salt-v1';
  async function seedFrom(pw) {
    const base = await crypto.subtle.importKey('raw', new TextEncoder().encode(pw), 'PBKDF2', false, ['deriveBits']);
    return new Uint8Array(await crypto.subtle.deriveBits({name: 'PBKDF2', salt: new TextEncoder().encode(SALT), iterations: 200000, hash: 'SHA-256'}, base, 256));
  }
  async function aesFor(seed) {
    if ((ENC.v || 1) < 2) return crypto.subtle.importKey('raw', seed, {name: 'AES-GCM'}, false, ['decrypt']);
    const p8 = new Uint8Array([0x30, 0x2e, 0x02, 0x01, 0x00, 0x30, 0x05, 0x06, 0x03, 0x2b, 0x65, 0x6e, 0x04, 0x22, 0x04, 0x20, ...seed]);
    const priv = await crypto.subtle.importKey('pkcs8', p8, {name: 'X25519'}, false, ['deriveBits']);
    const pub = await crypto.subtle.importKey('raw', b64(ENC.epk), {name: 'X25519'}, false, []);
    const shared = await crypto.subtle.deriveBits({name: 'X25519', public: pub}, priv, 256);
    return crypto.subtle.importKey('raw', await crypto.subtle.digest('SHA-256', shared), {name: 'AES-GCM'}, false, ['decrypt']);
  }
  async function openWith(seed) {
    const pt = await crypto.subtle.decrypt({name: 'AES-GCM', iv: b64(ENC.iv)}, await aesFor(seed), b64(ENC.ct));
    URLS = JSON.parse(new TextDecoder().decode(pt)); return URLS;
  }
  async function unlockSaved() {
    if (URLS || !ENC) return URLS;
    let raw = null; try { raw = localStorage.getItem(LSK); } catch (e) { /* 없음 */ }
    if (!raw) {   // 12/19 사파리 7일 정리 막기 — localStorage가 비면 서버 HttpOnly 1년 쿠키(/api/keep)에서 되살림
      const K = await seoksKeep(); raw = K && await K.get('seokonomy-ref');
      if (raw) try { localStorage.setItem(LSK, raw); } catch (e) { /* 없음 */ }
    }
    if (!raw) return null;
    try { const u = await openWith(b64(raw)); shareSeed(raw); return u; } catch (e) { return null; }   // 예전처럼 지우지 않음(X25519 못 하는 옛 브라우저에서 열쇠를 잃지 않게)
  }
  /* 12/24 석스님 '금융 앱 비밀번호 하나로': 원문 열쇠는 서버가 맡아 두고, 실적 레이더·자산관리사와 같은 잠금(/api/radar/login)이 풀린 기기에만 준다.
     이미 열리는 기기가 한 번 맡기면(shareSeed) 그 뒤로는 새 비밀번호 하나로 어느 기기에서나 열린다. */
  const api = (p, body) => fetch('/api/radar/' + p, body ? {method: 'POST', headers: {'content-type': 'application/json'}, body: JSON.stringify(body)} : {cache: 'no-store'});
  let shared = false;
  function shareSeed(raw) {
    if (shared) return; shared = true;
    api('refkey').then(r => { if (r.status === 404) return api('refkey', {k: raw}); if (r.status === 401) shared = false; }).catch(() => { shared = false; });
  }
  function saveSeed(raw) {
    try { localStorage.setItem(LSK, raw); } catch (e) { /* 저장 못 해도 이번엔 열림 */ }
    seoksKeep().then(K => K && K.set('seokonomy-ref', raw));
  }
  async function unlockServer() {
    const r = await api('refkey'); if (!r.ok) return null;
    const {k} = await r.json(); const u = await openWith(b64(k)); saveSeed(k); return u;
  }
  async function unlockPw(pw) {
    const lg = await api('login', {pw}).catch(() => null);
    if (lg && lg.status === 429) throw new Error('여러 번 틀려 10분 동안 막혔습니다. 잠시 뒤 다시 넣어 주십시오.');
    if (lg && lg.ok) { const u = await unlockServer().catch(() => null); if (u) return u; }
    const down = !lg || lg.status >= 500;
    const seed = await seedFrom(pw), raw = btoa(String.fromCharCode(...seed));
    try { await openWith(seed); } catch (e) { throw new Error(lg && lg.ok ? '비밀번호는 맞습니다. 원문을 열어 본 적이 있는 기기에서 석코노미를 한 번 열어 두면 이 기기에서도 열립니다.' : down ? '서버가 잠깐 바빠 비밀번호를 확인하지 못했습니다. 잠시 뒤 다시 눌러 주십시오.' : '비밀번호가 맞지 않습니다.'); }
    saveSeed(raw); shareSeed(raw);
    return URLS;
  }
  function refsHtml(refs) {
    return `<h2 class="v3-h">원문</h2><ol class="v3-refs">${refs.map(r => `<li><a class="v3-ref" data-ref="${r.n}" href="#">${esc(r.broker || '')}${r.date ? ` · ${esc(sdate(r.date))}` : ''} — ${esc(r.title || '')}</a></li>`).join('')}</ol>`;
  }
  async function goRef(n) {
    let u = URLS || await unlockSaved() || await unlockServer().catch(() => null);
    if (!u) { askPw(n); return; }
    const url = u[`${CUR}:${n}`] || u[n]; if (url) window.open(url, '_blank', 'noopener'); else alert('이 원문은 아직 링크가 없습니다.');
  }
  function askPw(n) {
    let m = document.getElementById('v3pw');
    if (!m) { m = document.createElement('div'); m.id = 'v3pw'; m.innerHTML = '<form class="v3-pwbox"><p>원문 링크는 비밀번호를 한 번 넣으면 이 기기에서 계속 열립니다.</p><input type="password" autocomplete="current-password" aria-label="비밀번호"><button>열기</button><p class="v3-pwerr"></p></form>'; document.body.appendChild(m);
      m.addEventListener('click', e => { if (e.target === m) m.classList.remove('on'); }); }
    const f = m.querySelector('form'), inp = m.querySelector('input'), er = m.querySelector('.v3-pwerr');
    er.textContent = ''; inp.value = ''; m.classList.add('on'); setTimeout(() => inp.focus(), 50);
    f.onsubmit = async ev => { ev.preventDefault(); try { await unlockPw(inp.value); m.classList.remove('on'); goRef(n); } catch (e) { er.textContent = e.message; } };
  }
  /* 석스님 반응(12/13 15:06 "그리고 내 반응") — 한 번 누르면 메일 앱에 제목이 채워진 편지(보내기만). 토요일 편집장이 [석코노미반응] 메일을 읽어
     core/seokonomy/feedback.jsonl에 적고 다음 호 주제 가중치·기준서에 반영(FEEDBACK.md). 주소는 이미 공개된 privacy 페이지의 것. */
  const REACT = [['좋았다', '남는 게 있었다'], ['보통', '그저 그랬다'], ['없었다', '남는 게 없었다']];
  function react(x) {
    const no = x.issue, d = x.date, to = 'hangseokemail' + '@' + 'gmail.com';
    const href = r => `mailto:${to}?subject=${encodeURIComponent(`[석코노미반응] 제${no}호(${d}) ${r}`)}&body=${encodeURIComponent('한 줄(선택): \n어느 탭(선택): ')}`;
    return `<div class="v3-react"><p class="v3-rq">이번 호에서 남는 게 있었나요?</p><div class="v3-rb">${REACT.map(([k, t]) => `<a class="v3-rbtn" href="${href(t)}" data-r="${k}">${k}</a>`).join('')}</div></div>`;
  }
  let OV = {};
  const arr_ = v => Array.isArray(v) ? v : [v];
  /* 떠 있는 창: 카드의 '자세히 ›'를 누르면 그 절 전체 — 창 안에서만 스크롤, 바깥·닫기·Esc로 닫음 */
  function openOv(k) {
    const o = OV[k]; if (!o) return;
    if (o.long && WIDE()) return openFull(o.html);
    const html = o.html;
    let ov = document.getElementById('v3ov');
    if (!ov) { ov = document.createElement('div'); ov.id = 'v3ov'; ov.innerHTML = '<div class="v3-ovbox" role="dialog" aria-modal="true"><button class="v3-x" aria-label="닫기">×</button><div class="v3-ovin v3"></div></div>'; document.body.appendChild(ov);
      ov.addEventListener('click', e => { if (e.target === ov || e.target.closest('.v3-x')) closeOv(); }); }
    const inner = ov.querySelector('.v3-ovin'); inner.innerHTML = html; ov.classList.add('on'); inner.scrollTop = 0; ov.querySelector('.v3-ovbox').scrollTop = 0;
    if (typeof gloss === 'function') gloss(inner);
  }
  /* 긴 글(칼럼 전문 등 — 12/13 15:22 "스크롤 있을 것 같으면 화면 전체 채워서 한 화면으로"): 화면 전체에 여러 단으로 흘려 한 화면에 담는다.
     글자를 17px에서 한 단계씩 줄여 가로로 넘치지 않게, 가장 작게 해도 넘치면 가로로 넘겨 보기(드묾). */
  function openFull(html) {
    let fv = document.getElementById('v3full');
    if (!fv) { fv = document.createElement('div'); fv.id = 'v3full'; fv.innerHTML = '<button class="v3-x" aria-label="닫기">×</button><div class="v3-fullin v3"></div>'; document.body.appendChild(fv);
      fv.querySelector('.v3-x').addEventListener('click', closeOv); }
    const inner = fv.querySelector('.v3-fullin'); inner.innerHTML = html; fv.classList.add('on'); inner.scrollLeft = 0;
    if (typeof gloss === 'function') gloss(inner);
    const fit = () => { for (const px of [17.5, 17, 16.5, 16, 15.5, 15, 14.5]) { inner.style.setProperty('--fz', px + 'px'); if (inner.scrollWidth <= inner.clientWidth + 2) break; } };
    fit(); setTimeout(fit, 400); setTimeout(fit, 1200);
  }
  function closeOv() { for (const id of ['v3ov', 'v3full']) { const ov = document.getElementById(id); if (ov) ov.classList.remove('on'); } }
  document.addEventListener('click', e => { const b = e.target.closest('[data-ov]'); if (b && !b.closest('#v3ov')) { e.preventDefault(); openOv(b.dataset.ov); } });
  document.addEventListener('keydown', e => { if (e.key === 'Escape') closeOv(); });
  document.addEventListener('click', e => { const r = e.target.closest('a.v3-ref'); if (r) { e.preventDefault(); goRef(r.dataset.ref); } });
  addEventListener('hashchange', closeOv);
  /* 채우기: 카드에 들어가는 데까지 '온전한 문장'만 보인다(12/22 석스님 "위아래 잘리지 않게" — 줄 중간에서 자르고 흐리게 하던 것을 없앰). 전체는 '자세히'로. */
  const raw = new WeakMap();   // 글자 맞춤(textfit)이 손대기 전 문단 원문
  function fullP(p) { if (!raw.has(p)) raw.set(p, p.innerHTML); return raw.get(p); }
  function upto(p, n) {   // 문단을 앞 n문장으로. 문장이 n개보다 적으면 false
    p.innerHTML = fullP(p);
    const w = document.createTreeWalker(p, NodeFilter.SHOW_TEXT), full = p.textContent, ends = [];
    for (const m of full.matchAll(/[다요까죠][.?!][”"’')]*(?=\s|$)|[?!][”"’')]*(?=\s|$)/g)) ends.push(m.index + m[0].length);
    if (n > ends.length || !ends.length) return false;
    let at = ends[n - 1], node; while ((node = w.nextNode()) && at > node.data.length) at -= node.data.length;
    if (!node) return false;
    // 문장 끝에 바로 붙은 원문 번호(위첨자)는 함께 남긴다
    const r = document.createRange(); r.setStart(node, at); r.setEnd(p, p.childNodes.length);
    if (at === node.data.length && node.nextSibling && node.nextSibling.nodeName === 'A') r.setStartAfter(node.nextSibling);
    r.deleteContents(); return true;
  }
  function fillAll(a) {
    a.querySelectorAll('.v3-fill').forEach(c => {
      const box = c.querySelector('.v3-fps'); if (!box) return;
      const ps = [...box.children]; box.style.maxHeight = ''; box.classList.remove('fade');
      ps.forEach(p => { p.style.display = ''; const cut = p.dataset.cut; if (p.tagName === 'P') { fullP(p); if (cut) { p.innerHTML = raw.get(p); delete p.dataset.cut; } } });
      const m = c.querySelector(':scope>.v3-more');
      const over = () => c.scrollHeight > c.clientHeight + 1 || box.scrollHeight > box.clientHeight + 1 || (m && m.getBoundingClientRect().bottom > c.getBoundingClientRect().bottom - 6);
      for (let i = ps.length - 1; i >= 0 && over(); i--) {
        const p = ps[i]; p.style.display = 'none';
        if (p.tagName !== 'P' || over()) continue;   // 이 문단을 통째로 빼도 넘치면 앞 문단으로
        p.style.display = ''; let n = 0;
        while (upto(p, n + 1) && !over()) n++;
        if (n === 1 && (i || c.querySelector('.v3-short'))) n = 0;   // 문단에서 한 문장만 남으면 뜬금없으니 뺀다
        if (n) { upto(p, n); p.dataset.cut = n; } else { p.innerHTML = raw.get(p); p.style.display = 'none'; }
        break;
      }
    });
  }
  /* 한 주: 왼쪽·가운데 단이 화면보다 길면 글자와 줄 사이를 한 단계씩 줄여 담는다(그래도 길면 그 단만 안에서 밀어 봄) */
  function fitCols(a) {
    if (!a.classList.contains('week')) return;
    a.querySelectorAll('.v3c1,.v3c2').forEach(c => { for (let k = 0; k <= 5; k++) { c.dataset.k = k; if (c.scrollHeight <= c.clientHeight + 1) break; } });
  }
  const MQ = matchMedia('(min-width: 1180px) and (min-height: 680px)');
  const WIDE = () => MQ.matches;
  /* 판 높이: 화면 아래까지(넓은 화면만). 단마다 안에서 스크롤 */
  /* 두 칸을 다 쓰는 마지막 카드가 글이 적으면(표만 있는 절 등) 제 키만큼만 — 남는 높이는 위 카드들에(12/13 16:00 "빈칸 많으니 아래로") */
  function boardRows(a) {
    const bd = a.querySelector('.v3-board'); if (!bd) return;
    bd.style.gridTemplateRows = '';
    const cards = [...bd.children], last = cards[cards.length - 1];
    if (!last || cards.length < 3 || last.offsetWidth < bd.clientWidth * 0.8) return;
    const lead = cards[0].classList.contains('v3-lead');
    const rest = cards.filter(c => c !== last && !c.classList.contains('v3-lead')).length, rows = Math.ceil(rest / 2);
    if (!rows) return;
    last.querySelectorAll('.v3-fps > *').forEach(p => { p.style.display = ''; if (p.dataset.cut) { p.innerHTML = fullP(p); delete p.dataset.cut; } });
    const box = last.querySelector('.v3-fps'); if (box) { box.style.maxHeight = ''; box.classList.remove('fade'); }
    last.style.alignSelf = 'start'; last.style.overflow = 'visible';
    const need = Math.ceil(last.getBoundingClientRect().height) + 2;
    last.style.alignSelf = ''; last.style.overflow = '';
    const gap = parseFloat(getComputedStyle(bd).rowGap) || 14, leadH = lead ? cards[0].getBoundingClientRect().height + gap : 0;
    const share = (bd.clientHeight - leadH - gap * rows) / (rows + 1);
    if (need < share * 0.92) bd.style.gridTemplateRows = `${lead ? 'auto ' : ''}repeat(${rows}, minmax(0, 1fr)) ${need}px`;
  }
  function fitWide(root) {
    (root || document).querySelectorAll('article.v3w').forEach(a => {
      const top = a.getBoundingClientRect().top + scrollY;
      a.style.setProperty('--v3h', Math.max(520, innerHeight - top - 18) + 'px');
      fitCols(a);
      // 화면이 낮으면(사파리 도구 막대 등) 카드 글이 잘리지 않게 글 크기를 한 단계씩 줄임(16→14px, 맨 위 큰 카드 19→16px)
      // 잘림 = 요약 글이 넘치거나, 카드의 '자세히' 단추가 카드 바닥 안쪽(6px)에 다 들어오지 않음(12/13 16:00 "자세히 카드 잘린다")
      const btnCut = () => [...a.querySelectorAll('.v3-card')].some(c => { const m = c.querySelector(':scope>.v3-more'); return m && m.getBoundingClientRect().bottom > c.getBoundingClientRect().bottom - 6; });
      const cut = () => { boardRows(a); fillAll(a); return btnCut() || [...a.querySelectorAll('.v3-card .v3-short')].some(x => x.scrollHeight > x.clientHeight + 1); };
      for (const [cf, lf, cp] of [[16, 17.5, 14], [15.5, 17, 13], [15, 16.5, 12], [14.5, 16, 10], [14, 15.5, 9]]) {
        a.style.setProperty('--v3cf', cf + 'px'); a.style.setProperty('--v3lf', lf + 'px'); a.style.setProperty('--v3cp', cp + 'px');
        if (!cut()) break;
      }
      a.classList.toggle('tall', cut());   // 가장 작게 해도 넘치면(아주 낮은 창) 카드 판만 안에서 스크롤 — 글을 자르지 않음
    });
  }
  /* 제목을 가로선 길이에 맞춘다: 한 줄로 34~54px 안에서 꽉 차면 한 줄, 아니면 가운데 가까운 띄어쓰기에서 두 줄로 나누고
     긴 줄이 폭을 채우는 크기(최대 46px)를 고른 뒤 짧은 줄은 글자 사이로 같은 폭까지 늘린다. 창 폭이 바뀌면 다시. */
  function fitTitle(root) {
    (root || document).querySelectorAll('h1.v3-title').forEach(h => {
      const raw = h.dataset.raw || (h.dataset.raw = h.innerHTML);
      h.innerHTML = raw; h.style.fontSize = ''; h.style.letterSpacing = '';
      const W = h.clientWidth; if (!W) return;
      const probe = document.createElement('span');
      probe.style.cssText = 'position:absolute;visibility:hidden;white-space:nowrap;font:inherit;letter-spacing:-.035em';
      h.appendChild(probe);
      const width = (html, px) => { probe.style.fontSize = px + 'px'; probe.innerHTML = html; return probe.getBoundingClientRect().width; };
      const text = h.textContent;
      const one = W / width(raw, 100) * 100;
      const cov = h.classList.contains('cover'), narrow = W < 600, max1 = narrow ? (cov ? 40 : 32) : 54, min1 = narrow ? 24 : cov ? 34 : 30;   // 좁은 단(폰·넓은 화면 왼쪽 단)은 작게·세 줄까지   // 표지(첫 탭)는 크게, 다른 탭 제목은 한 줄(30px 이상)이면 한 줄로
      if (one >= min1 && one <= max1 * 1.02) { probe.remove(); h.style.fontSize = Math.min(one, max1) + 'px'; h.classList.add('one'); h.classList.remove('two'); return; }
      // 여러 줄: 낱말 사이에서 나눠 줄 폭이 가장 고른 자리를 고른다(두 줄, 좁은 화면은 세 줄까지).
      const words = raw.split(' ');
      if (words.length < 2) { probe.remove(); h.style.fontSize = Math.max(min1, Math.min(max1, one)) + 'px'; return; }
      const ww = words.map(w => width(w, 100)), sp100 = width('가 나', 100) - width('가나', 100);
      const lineW = (a, b) => ww.slice(a, b).reduce((x, y) => x + y, 0) + sp100 * (b - a - 1);
      // 나누는 자리 후보(두 줄 전부 + 좁은 화면은 세 줄)를 모두 재서, 남는 폭(벌어짐)이 가장 적은 것을 고른다
      const cap = narrow ? (cov ? 40 : 32) : cov ? 60 : 44, floor = narrow ? 22 : 30, cuts = [];
      for (let a = 1; a < words.length; a++) {
        cuts.push([[0, a], [a, words.length]]);
        if (narrow) for (let b = a + 1; b < words.length; b++) cuts.push([[0, a], [a, b], [b, words.length]]);
      }
      let best = null;
      for (const c of cuts) {
        const ws = c.map(([p, q]) => lineW(p, q)), pxc = Math.min(cap, W / Math.max(...ws) * 100);
        if (pxc < floor) continue;
        const slack = ws.reduce((t, w) => t + (W - w * pxc / 100) / W, 0) + (c.length - 2) * 0.12;
        if (!best || slack < best.slack) best = {cut: c, ws, slack};
      }
      if (!best) best = {cut: cuts[0], ws: cuts[0].map(([p, q]) => lineW(p, q))};
      const px = Math.min(cap, W / Math.max(...best.ws) * 100 * 0.995);
      probe.remove();
      h.style.fontSize = px + 'px'; h.classList.add('two'); h.classList.remove('one');
      // 12/13 13:52 석스님 "자간을 조절해서 이쁘게, 단순하게 양쪽 정렬 하려고 하지 말고":
      // 가장 긴 줄이 가로선 길이에 닿는 크기로 하고, 짧은 줄은 낱말 사이는 그대로 두고 글자 사이만 조금(-0.03em → 최대 +0.03em) 넓혀 길이를 맞춘다.
      // 그래도 모자라면 억지로 늘리지 않고 그 길이로 둔다.
      h.innerHTML = best.cut.map(([p, q]) => `<span class="v3-tl">${words.slice(p, q).join(' ')}</span>`).join('');
      h.querySelectorAll('.v3-tl').forEach(sp => {
        const chars = Math.max(1, [...sp.textContent].length - 1);
        const r = document.createRange(); r.selectNodeContents(sp); const extra = W - r.getBoundingClientRect().width;
        if (extra <= 1) return;
        const add = Math.min(extra / chars, px * 0.06);   // 최종: −0.035em에서 +0.025em까지(0.06em 폭)
        sp.style.letterSpacing = `calc(-.035em + ${add.toFixed(2)}px)`; sp.style.marginRight = `-${add.toFixed(2)}px`;
      });
      void text;
    });
  }
  let rt = 0; addEventListener('resize', () => { clearTimeout(rt); rt = setTimeout(() => { fitWide(); fitTitle(); }, 120); });
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => { fitWide(); fitTitle(); });
  if (document.fonts && document.fonts.addEventListener) document.fonts.addEventListener('loadingdone', () => { fitTitle(); fitWide(); });   // 명조 글꼴이 늦게 오면 제목 폭을 다시 잼
  return {render, fitTitle, fitWide, MQ};
})();
