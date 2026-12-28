/* 새 첫 장(판 겉봉 layout 3, 12/29 판부터). 맨 앞은 이미 온 미래 하나, 그 아래 시장 전망 한 줄과 기사 넷. 기사를 누르면 한 쪽에서 끝까지 읽는다(2026-12-29 석스님 "지금 오늘 나올것부터 수정한 틀로 가자").
   날마다 바뀌지 않을 것은 디자인팀 core/design/review/20261229-브리프철학/지키는것.md, 재는 도구는 그 폴더의 fixed.js(칸 이름이 이 파일의 이름과 같다).
   원고 칸과 검사는 core/brief/tools/sheet3.py. 기사 주소는 #front/<판>/<순서>. */
(() => {
  const WD = '일월화수목금토', day = s => { const d = new Date(String(s).slice(0, 10) + 'T00:00:00Z'); return `${d.getUTCMonth() + 1}월 ${d.getUTCDate()}일 ${WD[d.getUTCDay()]}요일`; };
  const STANCE_KO = {bull: '상승 우세', neutral: '중립', bear: '하락 우세'};
  const key = tok => (/\{\{\s*([^}\s]+)\s*\}\}/.exec(tok || '') || [])[1];
  const val = (r, N) => { const k = key(r.tok), v = k && N[k] ? Number(String(N[k].v).replace(/,/g, '')) : NaN; return Number.isFinite(v) ? v : 0; };
  const say = (r, N) => fillNums(r.show || r.tok, N);
  let keepY = 0;

  // 등락은 빨강과 파랑에 세모를 함께. 금리는 0.02%p처럼 적는다
  function change(tok, N) {
    const n = N[key(tok)], v = n ? Number(n.v) : NaN;
    if (!Number.isFinite(v)) return fillNums(tok, N);
    const t = n.unit === 'bp' || n.fmt === 'bp' ? (Math.abs(v) / 100).toFixed(2) + '%p' : Math.abs(v).toFixed(2) + '%';
    return Number(t.replace(/%p?/, '')) === 0 ? `<span>${t}</span>` : `<span class="${v > 0 ? 'u' : 'd'}">${v > 0 ? '▲' : '▼'}${t}</span>`;
  }
  function tape(e, F, N, test) {
    const pub = (/T(\d{2}:\d{2})/.exec(String(e.published_at || '')) || [])[1], rev = (e.revisions || []).slice(-1)[0];
    const more = `${pub && (e.late || pub !== '08:30') ? `, ${esc(pub)} 공개` : ''}${rev ? ` <span class="bf-rev" title="${esc(rev.what || '')}">${rev.kind === '개정판' ? '개정판' : '수정판'} ${esc(rev.at || '')}</span>` : ''}`;
    return `<div class="tape" data-textfit="off"><small>${test}${day(dayOf(edDate(e)))}<br><span class="mid"> · </span>미국 ${sdate(dayOf(e.asof))} 종가${more}</small>${(F.ticker || []).filter(x => x && x.tok).map(x => `<span>${esc(x.label)}${fillNums(x.tok, N)}${x.sub ? change(x.sub, N) : ''}</span>`).join('')}</div>`;
  }

  // 그림 여섯 종류. 막대는 0에서 시작하고 값(data-v)을 함께 적는다. 초록은 오늘 볼 것, 모래색은 견줄 것
  // 동그라미 하나가 하나(한 해, 한 곳)다. of가 20이면 열 개씩 두 줄
  const dots = r => Array.from({length: r.of || 10}, (_, i) => `<i${i < r.n ? ' class="f"' : ''}></i>`).join('');
  const dotc = r => `dots${r.on ? ' on' : ''}${r.of > 10 ? ' two' : ''}`;
  const PIC = {
    share: (f, N) => f.rows.map(r => `<span>${fillNums(r.label, N)}</span><div>${r.parts.map(p => { const v = val(p, N); return `<i data-v="${v}" class="${p.on ? 'on' : p.etc ? 'etc' : ''}" style="width:${v}%">${p.label ? `${fillNums(p.label, N)} ${say(p, N)}` : ''}</i>`; }).join('')}</div>`).join(''),
    gap: (f, N) => { const top = Math.max(...f.rows.map(r => val(r, N)), 1e-9); return f.rows.map(r => { const v = val(r, N); return `<span>${fillNums(r.label, N)}</span><span class="t"><i data-v="${v}"${r.on ? ' class="on"' : ''} style="width:${(v / top * 100).toFixed(2)}%"></i></span><b>${say(r, N)}</b>`; }).join(''); },
    made: (f, N) => f.rows.map(r => `<span>${fillNums(r.label, N)}</span><span class="${dotc(r)}">${dots(r)}</span><b>${say(r, N)}</b>`).join(''),
    ten: (f, N) => f.rows.map(r => `<span>${fillNums(r.label, N)}</span><span class="${dotc(r)}">${dots(r)}</span><small>${say(r, N)}</small>`).join(''),
    day: (f, N) => f.rows.map(r => `<i class="${r.on ? 'on' : r.wait ? 'wait' : ''}">${fillNums(r.label, N)}${r.what ? `<u>${fillNums(r.what, N)}</u>` : ''}</i>`).join(''),
    bar: (f, N, short) => { const top = Math.max(...f.rows.map(r => val(r, N)), 1e-9); return f.rows.map(r => { const v = val(r, N); return `<i data-v="${v}"${r.on ? ' class="on"' : ''} style="height:${(v / top * 100).toFixed(2)}%">${short && f.rows.length > 3 ? Math.round(v) : say(r, N)}<u>${fillNums(r.label, N)}</u></i>`; }).join(''); },
  };
  const BOX = {day: 'day big', bar: 'pic bar'};
  const fig = (f, N, head = '') => f && PIC[f.kind] ? `<div class="fig" role="group" data-textfit="off"><h3>${head}${fillNums(f.title, N)}</h3>${f.note ? `<small>${fillNums(f.note, N)}</small>` : ''}<div class="${BOX[f.kind] || f.kind}">${PIC[f.kind](f, N)}</div></div>` : '';
  const small = (p, N) => !p ? '' : p.kind === 'dots' ? `<div class="pic ${dotc({...p, on: 1})}">${dots(p)}</div>` : `<div class="pic ${p.kind}">${PIC[p.kind](p, N, 1)}</div>`;   // 막대가 넷부터는 좁아서 어림한 값을 적고, 기사에서 정확한 값을 보인다

  // 제목에서 '삼성·SK'와 '열 개 중'이 줄 사이에서 갈라지지 않게
  const ttl = (t, N) => fillNums(String(t).replace(/·/g, '\u2060·\u2060').replace(/(\S+) (개|번|명) (중|가운데)(?= )/g, '$1\u00a0$2\u00a0$3'), N);
  const by = h => `${esc((h.by || {}).desk || '')} ${esc((h.by || {}).name || '')} AI 기자`;
  const block = (h, p) => `<div><h2>${h}</h2><p>${p}</p></div>`;
  // 어디까지 왔나: 2% 아래는 막 시작, 20%까지는 퍼지는 중, 넘으면 자리 잡음(fixed.js가 같은 기준으로 잰다)
  const step = v => v < 2 ? '막 시작' : v <= 20 ? '퍼지는 중' : '자리 잡음';

  function front(e, test) {
    const F = e.front || {}, N = e.nums || {}, M = F.meaning || {}, H = F.hot || [], S = M.stage || {}, L = F.last || {}, d = dayOf(edDate(e));
    return `<div class="s3 s3-front">${tape(e, F, N, test)}
      <section class="lead" aria-label="이미 온 미래">
        <div class="hd"><p class="k">이미 온 미래</p><h1 data-textfit="off">${fillNums(M.line, N)}</h1>
          <div class="judge" data-textfit="off"><div><h2>어디까지 왔나</h2><small>${fillNums(S.cap, N)}</small></div><div class="stage">${(S.rows || []).map(r => `<p><b data-now>${say(r, N)}</b><span><strong>${r.step ? esc(r.step) : step(val(r, N))}</strong>${fillNums(r.what, N)}</span></p>`).join('')}</div></div></div>
        <div class="txt">${lines(M.why).map(p => `<p data-g>${fillNums(p, N)}</p>`).join('')}</div>
        ${fig(M.done, N, '이미 벌어진 일: ')}${fig(M.unseen, N, '아직 덜 본 것: ')}
      </section>
      <section class="verdict" aria-label="반대 근거와 조건">${block('가장 강한 반대 근거', fillNums((F.contra || {}).text, N))}${block('생각을 바꿀 조건', fillNums(M.wrong_if, N))}</section>
      <section class="market" aria-label="시장 전망">${block(`시장 전망 ${STANCE_KO[M.stance] || ''}${M.versus ? `, ${esc(M.versus)}` : ''}`, fillNums((M.fork || {}).text, N))}${block(`지난 호의 확인 ${esc(L.date || '')}`, fillNums(L.text, N))}</section>
      <ol class="arts" aria-label="기사">${H.map((h, i) => { const k = h.key || {}, x = h.next || {}; return `<li><a href="#front/${d}/${i + 1}"><div class="key" data-textfit="off"><h2>${esc((h.by || {}).desk || '')}</h2><div class="num">${say(k, N)}</div><small>${fillNums(k.label, N)}</small>${small(k.pic, N)}</div><strong data-textfit="off">${ttl(h.title, N)}</strong><p>${fillNums(h.line, N)}</p><p class="nx"><b>다음 확인 ${esc(x.date || '')}</b> ${fillNums(x.what, N)}</p></a></li>`; }).join('')}</ol>${F.short_note ? `<p class="s3-n">${fillNums(F.short_note, N)}</p>` : ''}
    </div>`;
  }
  function article(e, i, test) {
    const N = e.nums || {}, H = (e.front || {}).hot || [], h = H[i], x = h.next || {}, d = dayOf(edDate(e));
    const go = (k, t) => H[k] ? `<a href="#front/${d}/${k + 1}"><small>${t}</small>${ttl(H[k].title, N)}</a>` : `<a href="#front/${d}"><small>${t}</small>첫 장으로</a>`;
    const heads = ['이미 벌어진 일', '아직 덜 본 것', h.who || '누가 앞서 있나'];
    return `<article class="s3 s3-art">
      <p class="s3-back"><a href="#front/${d}">‹ 첫 장</a><span>${test}${day(d)} · 기사 ${i + 1}/${H.length}</span></p>
      <header class="ah"><h2>${by(h)}</h2><h1 data-textfit="off">${ttl(h.title, N)}</h1><p>${fillNums(h.concl, N)}</p></header>
      <div class="art"><div class="body">${lines(h.body).map((p, k) => `<section><h3>${heads[k] || ''}</h3><p data-g>${fillNums(p, N)}</p></section>`).join('')}</div>
        <div class="side">${(h.figs || []).map(f => fig(f, N)).join('')}
          <div class="chk">${block(`다음 확인 ${esc(x.date || '')}`, fillNums(x.text, N))}${block('생각을 바꿀 조건', fillNums(h.wrong_if, N))}</div></div></div>
      <div class="src"><h2>출처</h2>${(h.src || []).map(s => `<span><a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.name)}</a> <small>${esc(s.at)}</small></span>`).join('')}</div>
      <nav class="s3-nav" aria-label="다른 기사">${go(i - 1, H[i - 1] ? '‹ 앞 기사' : '‹ 처음')}${go(i + 1, H[i + 1] ? '다음 기사 ›' : '모두 읽음')}</nav>
    </article>`;
  }
  function show(el, e, {art}) {
    const H = (e.front || {}).hot || [], i = Number(art) - 1, was = el.dataset.s3;
    const open = Number.isInteger(i) && H[i], test = e.sample || e.rehearsal ? '시험 판, ' : '';
    if (open && was === 'front') keepY = scrollY;
    el.innerHTML = open ? article(e, i, test) : front(e, test);
    // 본문에서 굵은 숫자는 그림에 나온 값만. 다 굵으면 무엇을 볼지 흐려진다
    const drawn = new Set([...el.querySelectorAll('.side .fig .n')].map(b => b.textContent.trim()));
    if (drawn.size) el.querySelectorAll('.body b.n').forEach(b => { if (!drawn.has(b.textContent.trim())) b.classList.add('pl'); });
    // '1,300억 달러'의 빈칸은 굵은 글씨 밖에 둔다. 줄 끝을 맞출 때 굵은 글씨 안의 빈칸만 더 좁아져 붙어 보였다
    el.querySelectorAll('.s3 p b.n').forEach(b => { const w = b.textContent.trim().split(/ +/); if (w.length > 1 && !b.children.length) b.replaceWith(...w.flatMap((t, k) => { const c = b.cloneNode(false); c.textContent = t; return k ? ['\u00a0', c] : [c]; })); });
    el.dataset.s3 = open ? 'art' : 'front';
    gloss(el);
    if (open) scrollTo(0, 0); else if (was === 'art') scrollTo(0, keepY);   // 닫으면 읽던 자리로
  }
  window.BRIEF_SHEET3 = {show};
})();
