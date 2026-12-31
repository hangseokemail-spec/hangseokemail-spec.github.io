/* 작업실 '지시 흐름' — 지시 → 실행 → 결과를 한 줄로(석스님 12/20 06:58 "지시하는 모든 라인과 실제로 행해지는 모든 라인").
   자료는 서버 core/workroom/track.py가 만든 state.flows{rows,n}. wr.js renderSide가 부른다(WRFlow.side). 화면은 보기만.
   빨강은 빠진 자리에 그대로 뜬다: 실행 자리 '실행 없음' · 실행 칩 '시한 넘김' · 결과 자리 '결과 없음'. */
(() => {
  const $ = s => document.querySelector(s);
  let A = null, F = { rows: [], n: {} }, filt = 'flag', sel = null, seen = '';
  const hm = iso => iso ? new Intl.DateTimeFormat('ko-KR', { timeZone: 'Asia/Seoul', hour: '2-digit', minute: '2-digit', hour12: false }).format(new Date(iso)) : '';
  const day = iso => new Intl.DateTimeFormat('en-US', { timeZone: 'Asia/Seoul', month: 'numeric', day: 'numeric' }).format(new Date(iso));
  const when = iso => !iso ? '' : day(iso) === day(Date.now()) ? hm(iso) : `${day(iso)} ${hm(iso)}`;
  const since = iso => { const m = Math.max(0, Math.round((Date.now() - new Date(iso)) / 60000)); return m < 60 ? `${m}분` : m < 2880 ? `${Math.floor(m / 60)}시간` : `${Math.floor(m / 1440)}일`; };
  const isDone = o => o.state === 'done' && !o.flag;
  // 제목: 괄호 속 설명은 자세히 보기에만(글자를 자르지 않으려고 덜어 냄)
  const short = t => { const s = String(t).replace(/\s*[(（][^()（）]*(?:[)）]|$)/g, '').replace(/\s*[「『][^」』]*$/, '').trim(); return s.length > 4 ? s : String(t); };
  function byName(o) {
    const b = String(o.by || '').trim();
    if (!b) return o.loose ? '번호 없음' : '미기록';
    if (/^석스님/.test(b)) return '석스님';
    if (/^hq|전략실/.test(b)) return '전략실';
    if (/^b$|^cb$|^B 실행기/.test(b)) return A.NM('cb');
    if (/^b-?duet/.test(b)) return A.NM('bd');
    if (/^서버/.test(b)) return '서버';
    const q = b.match(/[「'"]([^」'"]{2,16})[」'"]/); if (q) return q[1].replace(/-/g, ' ');
    return b.replace(/\(.*$/, '').split(/\s*[—·]\s*/)[0].trim();
  }
  const runName = r => r.name || A.NM(r.who);
  const CLS = { work: 'w', wait: 'x', hold: 'h', done: 'd', fail: 'f', quiet: 'q', sent: 'h' }, WORD = { work: '일하는 중', wait: '막힘', sent: '보냄', hold: '시각 기다림', done: '끝', fail: '못 함', quiet: '소식 끊김' };
  const face = r => { const c = A.chars[r.who]; return c ? A.av(c.m, 'fav') : '<span class="fav no"></span>'; };
  const miss = (t, iso) => `<span class="fmiss"><b>${t}</b><small>${since(iso)}째</small></span>`;
  /* 세 칸은 늘 같은 자리(dot 12/20 — 시킨 곳이 비면 뒤 칸이 당겨져 '실행에서 끊김'과 '결과에서 끊김'이 안 갈리던 것) */
  const byHtml = o => { const n = byName(o); return `<span class="fs${n === '석스님' ? ' me' : ''}${o.by ? '' : ' no'}">${A.esc(n)}</span>`; };
  const over = (r, o) => r.late || (r.state === 'fail' && r.why === 'timeout' && o.flag?.k === 'late');   // 시한 넘긴 동료 — 줄 세우기와 표시가 같은 판정
  function runsHtml(o, full) {
    const R = o.runs || [];
    if (!R.length) return o.flag?.k === 'norun' ? miss('실행 누락', o.flag.since) : `<span class="fwait">${A.esc(o.note || '아직 맡은 동료 없음')}</span>`;
    const last = {}; R.forEach(r => { last[(r.name || r.who) + r.state + (r.late ? 'L' : '')] = r; });   // 같은 동료·같은 상태는 한 칩
    const U = Object.values(last).sort((a, b) => !!over(a, o) - !!over(b, o)), show = full ? U : U.slice(-2);
    return (U.length > show.length ? `<span class="fn">앞에 ${U.length - show.length}명</span>` : '') + show.map(r => { const lt = over(r, o); return `<span class="fr ${CLS[r.state] || 'w'}">${face(r)}<b>${A.esc(runName(r))}</b>${lt ? miss('시한 초과', o.flag?.since || r.at) : r.state === 'done' ? '' : `<em>${r.why === 'handoff' ? '넘김' : WORD[r.state] || ''}</em>`}</span>`; }).join('');
  }
  function resHtml(o) {
    const k = o.flag?.k;
    if (k === 'nores') return miss('결과 누락', o.flag.since);
    if (k === 'low') return miss('검수 미달', o.flag.since);
    if (k === 'fail') return `<span class="ffail"><b>못 함</b><small>${when(o.flag.since)} 답 받음</small></span>`;
    if (k === 'norun') return '<span class="fwait">실행 대기</span>';
    if (k === 'late') return '<span class="fwait">답 없음</span>';
    if (o.result && o.state === 'done') return `<span class="fok">✓ ${when(o.result.at)}</span>`;
    if (o.closed) return `<span class="fwait">못 끝냄</span>`;
    if (o.state === 'done') return `<span class="fwait">기록 없음</span>`;
    return '<span class="fwait">기다림</span>';
  }
  const pick = k => F.rows.filter(o => k === 'flag' ? o.flag : k === 'work' ? !o.flag && o.state !== 'done' : k === 'done' ? isDone(o) : true);

  function side(api) {
    A = api; F = api.data?.flows || { rows: [], n: {} };
    if (!F.rows?.length) return '';
    // 서버 응답을 다시 쓰는 동안에도 지도의 시한과 분신까지 반영한다. 원본은 다음 조회를 위해 남긴다.
    F = { ...F, rows: F.rows.map(o => {
      const runs = (o.runs || []).map(r => {
        if (r.state !== 'work') return r;
        const until = r.until ? Date.parse(r.until) : Date.parse(r.at) + (r.limit || 30) * 60000;
        if (r.late || r.end || o.closed || o.state === 'done' || !(until > Date.now()) || Date.parse(r.at) > Date.now()) return { ...r, state: 'quiet' };
        return A.working.has(r.who) ? r : { ...r, state: 'sent' };
      });
      return { ...o, runs, state: o.state === 'work' && !runs.some(r => r.state === 'work') ? 'wait' : o.state };
    }) };
    const bad = pick('flag'), go = pick('work'), fin = pick('done');
    const order = [...bad, ...go, ...fin];   // 빠진 줄이 늘 맨 앞(아스트라 12/20 — 넷째부터 하는 중에 밀려 안 보이던 것)
    const n = { flag: F.n?.flag ?? bad.length, work: F.n?.work ?? go.length, done: F.n?.done ?? fin.length };
    return `<div class="flow" id="flow"><h4><b>지시 흐름</b><button type="button" data-f="flag" class="${n.flag ? 'on' : ''}">빠진 줄 ${n.flag}</button><button type="button" data-f="work">하는 중 ${n.work}</button><button type="button" data-f="done">끝 ${n.done}</button></h4>
      ${compLine()}<div class="f3 fhd"><span>지시</span><span>실행</span><span>결과</span></div><div class="flist">${order.slice(0, 12).map(o => `<div class="fl${o.flag ? ' bad' : isDone(o) ? ' fin' : ''}" data-id="${A.esc(o.id)}" role="button" tabindex="0"><p data-textfit="off">${A.esc(short(o.title))}</p><div class="f3"><span>${byHtml(o)}</span><span>${runsHtml(o)}</span><span>${resHtml(o)}</span></div></div>`).join('')}</div><button type="button" class="fall" data-f="all">모두 보기</button></div>`;

  }
  /* 12/20 연산 분배(core/compute/pick.py status) — AI별 주간 쓴 양·오늘 실행 몫·몰림. 숫자·이름만 */
  const C = () => A?.data?.compute || {};
  const cname = r => (A.chars?.[r.id] && A.NM(r.id)) || r.name;
  function compLine() {
    const c = C(); if (!c.rows?.length) return '';
    const h = c.rows.filter(r => r.heavy).map(r => `${A.esc(cname(r))} ${r.share}%`), o = c.rows.filter(r => r.over).map(r => A.esc(cname(r)));
    return `<button type="button" class="fcomp${h.length || o.length ? ' warn' : ''}" data-comp="1">연산 배분 오늘 ${c.today_total}줄${h.length ? ` · <b>몰림</b> ${h.join(', ')}` : ' · 고르게 나뉨'}${o.length ? ` · 주간 ${c.cap}% 넘음 ${o.join(', ')}` : ''}${c.idle?.length ? ` · 쉼 ${c.idle.length}` : ''}</button>`;
  }
  function compTable() {
    const c = C(); if (!c.rows?.length) return '';
    return `<div class="fct" data-textfit="off"><h3>연산 배분 <small>오늘 실행 ${c.today_total}줄 · 한 AI가 ${c.share_cap}% 넘으면 몰림 · 주간 ${c.cap}% 넘으면 다음 순위로 넘김</small></h3><ul>${c.rows.map(r => `<li class="${r.heavy ? 'hv' : ''}${r.over ? ' ov' : ''}"><b>${A.esc(cname(r))}</b><span class="bar" style="--w:${Math.min(100, r.share)}%"></span><em>오늘 ${r.today}줄 ${r.share}%</em><em>${r.week == null ? '주간 모름' : `주간 ${Math.round(r.week)}%`}</em></li>`).join('')}</ul></div>`;
  }
  function fit() {   // 다 못 들어가는 줄은 통째로 빼고 '모두 보기'로
    const L = $('#flow .flist'); if (!L) return;
    if (!L._all) L._all = [...L.children]; else L.replaceChildren(...L._all);   // 화면이 넓어지면 뺐던 줄을 되살려 다시 잼
    const rows = [...L._all];
    while (L.scrollHeight > L.clientHeight + 1 && rows.length > 1) rows.pop().remove();
    L.style.overflowY = L.scrollHeight > L.clientHeight + 1 ? 'auto' : '';   // 한 줄이 판보다 높으면 자르지 않고 밀어 봄
    const all = (F.n?.flag ?? 0) + (F.n?.work ?? 0) + (F.n?.done ?? 0), b = $('#flow .fall'); if (b) b.textContent = `모두 보기 (${all}건 가운데 ${rows.length}건 보임)`;
    if (!$('#flowdlg').hidden) renderDlg();
  }

  /* ---- 크게 보기 ---- */
  const dlg = document.createElement('div');
  dlg.id = 'flowdlg'; dlg.className = 'mon'; dlg.hidden = true;
  dlg.innerHTML = `<div class="mcard2 fcard" role="dialog" aria-modal="true" aria-labelledby="fdh"><div class="mhead"><div class="mht"><h2 id="fdh">지시 흐름</h2><p class="msub">지시가 어디로 갔고, 누가 하고 있고, 결과가 왔는지 한 줄로 봅니다. 빠진 단계는 빨간 칸으로 표시합니다.</p></div><button type="button" class="mx" id="fdx">닫기</button></div>
    <div id="fcomp2"></div><div class="fbar" id="fbar" data-textfit="off"></div><div class="fbody"><div class="ftab" id="ftab"></div><aside class="fdet" id="fdet" aria-live="polite"></aside></div></div>`;
  document.body.appendChild(dlg);
  let back = null; const det = dlg.querySelector('#fdet');
  function open(k, id) { back = document.activeElement; filt = k || (pick('flag').length ? 'flag' : 'work'); sel = id || null; seen = ''; dlg.hidden = false; renderDlg(); $('#fdx').focus(); }
  function close() { dlg.hidden = true; back?.focus?.(); }
  function renderDlg() {
    const key = JSON.stringify([filt, sel, F.rows, Math.floor(Date.now() / 60000)]);
    if (key === seen) return; seen = key;
    const N = { flag: F.n?.flag ?? pick('flag').length, work: F.n?.work ?? pick('work').length, done: F.n?.done ?? pick('done').length }; N.all = N.flag + N.work + N.done;
    const rows = filt === 'all' ? [...pick('flag'), ...pick('work'), ...pick('done')] : pick(filt);
    if (!rows.some(o => o.id === sel)) sel = rows[0]?.id || null;
    const ct = $('#fcomp2'); if (ct) ct.innerHTML = compTable();
    $('#fbar').innerHTML = [['flag', '빠진 줄'], ['work', '하는 중'], ['done', '끝'], ['all', '모두']].map(([k, t]) => `<button type="button" data-f="${k}" aria-pressed="${k === filt}" class="${k}">${t} <b>${N[k]}</b></button>`).join('');
    const T = $('#ftab'), y = T.scrollTop;
    T.innerHTML = `<div class="fth" data-textfit="off"><span>지시</span><span>실행</span><span>결과</span></div>` + (rows.map(o => `<button type="button" class="frow${o.flag ? ' bad' : ''}" data-id="${A.esc(o.id)}" aria-pressed="${o.id === sel}"><span class="c1"><b data-textfit="off">${A.esc(short(o.title))}</b><small>${byHtml(o)} ${when(o.at)}</small></span><span class="c2">${runsHtml(o, true)}</span><span class="c3">${resHtml(o)}</span></button>`).join('')
      || `<p class="fempty">${filt === 'flag' ? '빠진 줄이 없습니다. 지시마다 실행과 결과가 이어져 있습니다.' : filt === 'work' ? '지금 하는 중인 지시가 없습니다.' : '최근 하루 동안 끝난 지시가 없습니다.'}</p>`)
      + ((filt === 'done' || filt === 'all') && N[filt] > rows.length ? `<p class="fempty">${filt === 'done' ? `최근 하루 동안 끝난 ${N.done}건` : `모두 ${N.all}건`} 가운데 최근 ${rows.length}건입니다.</p>` : '');
    const at = [...T.querySelectorAll('.frow')].find(x => x.dataset.id === sel);
    if (innerWidth <= 900 && at) at.after(det); else dlg.querySelector('.fbody').append(det);   // 휴대폰은 고른 줄 바로 아래 펼침
    T.scrollTop = y;
    const o = rows.find(o => o.id === sel);
    const why = o?.flag && { norun: '지시는 있는데 아무도 맡지 않았습니다.', late: '맡겼는데 정해진 시간이 지나도록 답이 없습니다.', nores: '끝났다고 했는데 결과가 남지 않았습니다.', low: '결과는 왔는데 검수 점수가 기준(3점)에 못 미쳤습니다. 다시 시키거나 다음 순위 동료에게 넘길 차례입니다.', fail: '맡은 동료가 못 했다고 답했습니다. 다른 동료에게 넘길 차례입니다.' }[o.flag.k];
    det.innerHTML = !o ? '' : `<h3>${A.esc(o.title)}</h3><p class="fmeta">${A.esc([o.project, o.src, o.by].filter(Boolean).join(' · '))}</p>${why ? `<p class="fwhy">${why}${o.note ? ' ' + A.esc(o.note) + '입니다.' : ''}</p>` : o.closed ? `<p class="fmeta">${A.esc(o.closed)} (6시간이 지나 닫음)</p>` : ''}${o.goal ? `<p class="fgoal"><b>목표</b> ${A.esc(o.goal.text)}${o.goal.due ? ` <small>마감 ${when(o.goal.due)}</small>` : ''} <span>→</span> <b>지금</b> ${o.result ? A.esc(o.result.text) : o.flag ? A.esc(o.flag.text) : o.state === 'done' ? '끝' : o.state === 'wait' ? '기다림' : '하는 중'}</p>` : ''}<div class="f3 fstep" data-textfit="off"><span><i>지시</i>${byHtml(o)}</span><span><i>실행</i>${runsHtml(o, true)}</span><span><i>결과</i>${resHtml(o)}</span></div>
      ${o.result ? `<div class="fres"><b>결과</b> ${A.esc(o.result.text)}${o.result.path ? `<code>${A.esc(o.result.path)}</code>` : ''}</div>` : ''}
      ${o.group ? `<ul class="fgrp">${o.group.map(g => `<li>${A.esc(g.title)}</li>`).join('')}</ul>` : `<ol class="ftl">${(o.lines || []).map(l => `<li class="${l.who === 'me' ? 'me' : ''}"><time>${when(l.at)}</time><span><b>${l.who === 'me' ? '석스님' : A.esc(A.NM(l.who))}</b> ${A.esc(l.text)}</span></li>`).join('')}</ol>`}<p class="fid">지시 번호 ${o.loose ? '없음' : A.esc(o.id)}</p>`;
  }
  dlg.addEventListener('click', e => {
    if (e.target === dlg || e.target.closest('#fdx')) return close();
    const f = e.target.closest('[data-f]'), r = e.target.closest('[data-id]');
    if (f) { filt = f.dataset.f; sel = null; $('#ftab').scrollTop = 0; renderDlg(); $(`#fbar [data-f="${filt}"]`)?.focus(); }
    else if (r) { sel = r.dataset.id; renderDlg(); [...document.querySelectorAll('#ftab .frow')].find(x => x.dataset.id === sel)?.focus({ preventScroll: true }); if (innerWidth <= 900) det.scrollIntoView({ block: 'nearest' }); }
  });
  addEventListener('keydown', e => {
    if (dlg.hidden) { const r = (e.key === 'Enter' || e.key === ' ') && e.target.closest?.('#flow .fl'); if (r) { e.preventDefault(); hit(r); } return; }
    if (e.key === 'Escape') close();
    if (e.key === 'Tab') { const b = [...dlg.querySelectorAll('button')], i = b.indexOf(document.activeElement); if (e.shiftKey ? i <= 0 : i === b.length - 1) { e.preventDefault(); b[e.shiftKey ? b.length - 1 : 0].focus(); } }
  });
  const hit = r => { const o = F.rows.find(o => o.id === r.dataset.id); if (o) open(o.flag ? 'flag' : isDone(o) ? 'done' : 'work', o.id); };
  document.addEventListener('click', e => { const b = e.target.closest('#flow [data-f]'), r = e.target.closest('#flow .fl'), c = e.target.closest('#flow [data-comp]'); if (b) open(b.dataset.f || null); else if (r) hit(r); else if (c) open(null); });
  window.WRFlow = { side, fit, open };
})();
