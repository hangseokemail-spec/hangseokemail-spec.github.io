/* 석스님이 접속하는 컴퓨터 세 대. 개발실 책상에 나란히 놓는다(왼쪽부터 집 컴퓨터, 노트북, 학교 컴퓨터). 책상과 꺼진 컴퓨터는 집 그림에 덮은 한 장(pcs.css의 .ground::before)이고, 여기서는 화면만 얹는다. 넘김 점선은 컴퓨터를 돌아간다.
   석스님 12/29: 켜짐과 꺼짐은 글로 쓰지 않고 화면 불로 보인다. 켜지면 밝은 화면, 꺼지거나 소식을 받은 적이 없으면 어두운 화면, 일하다 끊기면 붉은 화면.
   자료는 state.links: [{name, state: 'on'|'off'|'lost'|'none', at, n: {ca: 5}, acct}]. 책상을 누르면 세 대에서 하는 일을 모아 보인다. 움직이는 표시는 쓰지 않는다. 개발실을 확대하면 화면마다 이름표가 뜬다(석스님 12/30). */
window.WRPcs = (() => {
  const PC = ['집 컴퓨터', '노트북', '학교 컴퓨터'], TAG = ['집', '노트북', '학교'], SAY = { on: '켜짐', off: '꺼짐', lost: '끊김', none: '소식 없음' };   // SAY는 화면을 읽어 주는 기능에만 쓴다
  const f = (d, o) => new Intl.DateTimeFormat('ko-KR', { timeZone: 'Asia/Seoul', ...o }).format(d), full = iso => f(new Date(iso), { month: 'long', day: 'numeric', hour: 'numeric', minute: '2-digit' });
  let C = null;
  const face = id => { const c = C.all.find(c => c.m.id === id); return c ? C.av(c.m, 'mav s') : ''; };
  const link = n => { const x = (C.links || []).find(x => x.name === n) || {}; return { ...x, st: SAY[x.state] ? x.state : 'none' }; };
  const jobs = n => Object.entries(C.members || {}).flatMap(([id, m]) => [m, ...(m.also || [])].filter(r => r.project === n + '에서 하는 일' && r.state === 'work').map(r => ({ id, t: String(r.task || '').replace(` (${n})`, ''), since: r.since })));
  const busy = (x, T) => Object.entries(x.n || T.reduce((o, r) => ({ ...o, [r.id]: (o[r.id] || 0) + 1 }), {})).filter(([k, v]) => v > 0 && face(k)).sort((a, b) => b[1] - a[1]);
  function render(ctx) {
    C = ctx; const map = document.querySelector('#map'); if (!map) return;
    let e = document.querySelector('#pcs'); if (!e) { e = document.createElement('button'); e.id = 'pcs'; e.type = 'button'; e.className = 'pcs'; map.append(e); e.addEventListener('click', v => { v.stopPropagation(); open(); }); }
    const L = PC.map(n => [n, link(n).st]), h = L.map(([, st], i) => `<i class="${st}" style="--i:${i}"><b>${TAG[i]}</b></i>`).join('');
    e.setAttribute('aria-label', `컴퓨터 세 대: ${L.map(([n, st]) => `${n} ${SAY[st]}`).join(', ')}. 하는 일 보기`);
    if (e.dataset.h !== h) { e.dataset.h = h; e.innerHTML = h; }
  }
  function open() {
    const { esc } = C, now = Date.now(), ago = iso => { const m = Math.max(0, Math.round((now - Date.parse(iso)) / 6e4)); return m < 1 ? '방금 시작' : m < 60 ? `${m}분째` : `${Math.floor(m / 60)}시간${m % 60 ? ' ' + m % 60 + '분' : ''}째`; };
    const one = n => {
      const x = link(n), T = x.st === 'on' ? jobs(n) : [], rest = x.st === 'on' ? busy(x, T).map(([k, v]) => [k, v - T.filter(r => r.id === k).length]).filter(([, v]) => v > 0) : [];   // 센 수보다 이름이 적으면 모자란 만큼을 숨기지 않는다
      const none = x.st === 'on' ? '지금 하는 일이 없습니다' : x.st === 'none' ? '아직 소식을 받은 적이 없습니다' : `${x.st === 'lost' ? '일하다 끊김. ' : ''}마지막 소식 ${x.at ? full(x.at) : ''}`;
      const acct = x.st === 'on' ? [['ca', '클로드'], ['astra', '아스트라'], ['gem', '네온']].filter(([k]) => /^[AB]$/.test(x.acct?.[k])).map(([k, t]) => `${t} ${x.acct[k]}`).join(', ') : '';   // 모르는 것(null)은 적지 않는다
      return `<section class="${x.st}"><h3><i class="pcd"></i><span>${n}</span>${acct ? `<small>계정 ${acct}</small>` : ''}</h3>${T.length || rest.length ? `<ul>${T.map(r => `<li>${face(r.id)}<p><b>${esc(r.t)}</b><small>${esc(C.NM(r.id))}${r.since ? ', ' + ago(r.since) : ''}</small></p></li>`).join('')}${rest.map(([k, v]) => `<li>${face(k)}<p><b>${T.some(r => r.id === k) ? '그 밖에 ' : ''}이름을 남기지 않은 일 ${v}건</b><small>${esc(C.NM(k))}</small></p></li>`).join('')}</ul>` : `<p>${none}</p>`}</section>`; };
    let d = document.querySelector('#pcm'); if (!d) { d = document.createElement('div'); d.id = 'pcm'; d.className = 'mon'; document.body.append(d); d.addEventListener('click', e => { if (e.target === d || e.target.closest('.mx')) d.hidden = true; }); addEventListener('keydown', e => { if (e.key === 'Escape') d.hidden = true; }); }
    d.innerHTML = `<div class="mcard2 pcc" role="dialog" aria-modal="true" aria-labelledby="pch"><div class="mhead"><h2 id="pch">컴퓨터 세 대에서 하는 일</h2><button type="button" class="mx">닫기</button></div><div class="pcl" data-textfit="off">${PC.map(one).join('')}</div></div>`;
    d.hidden = false; d.querySelector('.mx').focus();
  }
  const boxes = () => [...document.querySelectorAll('#pcs i')].flatMap(i => { const b = i.getBoundingClientRect(), g = getComputedStyle(i), k = b.width / 130, v = n => parseFloat(g.getPropertyValue(n)) * k, t = i.firstChild.getBoundingClientRect(), x = b.left + v('--x'), y = b.top + v('--y'); return b.width ? [{ x0: x, x1: x + v('--w'), y0: y, y1: y + v('--h'), pc: 1 }, ...(t.width ? [{ x0: t.left, x1: t.right, y0: t.top, y1: t.bottom, pc: 1 }] : [])] : []; });   // 이름표와 일 표시가 비킬 화면과 화면 이름 자리(wr.js untangleTags)
  const at = () => [[13.2, 4.5, 30, 29.5], [53.7, 10.3, 24, 24], [88, 4.1, 30, 32]].map(([x, y, w, h]) => [175.5 + x, 392.3 + y, 175.5 + x + w, 392.3 + y + h]);   // 지도 좌표의 컴퓨터 자리. 넘김 점선이 돌아간다(me.js)
  return { render, boxes, at };
})();
