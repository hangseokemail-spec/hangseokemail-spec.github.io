/* 말풍선(석스님 12/30 "뭐 하는지만 딱 얘기해줘. 한줄로.. 그 위치 가면 바로 없어지게"). 걷는 동안만 쉬운 말 한 줄이 뜨고, 닿으면 사라진다. 겹치면 먼저 뜬 하나만, 한 번에 둘까지.
   글은 적힌 일에서 아는 이름과 하는 일만 골라 짓는다. 모르는 일은 지어내지 않고 띄우지 않는다(자세한 것은 캐릭터를 누르면 나온다). 검사 node workroom/say.test.js */
(function (root) {
  'use strict';
  const WHAT = [[/브리프|brief/i, '브리프'], [/실적 ?레이더|어닝콜|radar/i, '실적 레이더'], [/top ?100/i, 'TOP100'], [/기술적 분석|차트/, 'Seoks Call'], [/자산 ?관리/, '자산관리'], [/증권사 리포트/, '리포트'], [/티스토리|블로그/, '블로그'],
    [/텔레그램/, '텔레그램'], [/노선도/, '노선도'], [/상황실|작업실/, '상황실'], [/노바|nova|서아 ?잡지/i, '노바'], [/여행/, '여행 지도'], [/앨범|추억/, '앨범'], [/게임/, '게임'], [/시뮬레이터/, '시뮬레이터'], [/가판대|홈페이지/, '홈페이지'],
    [/사용량|한도/, '사용량'], [/메일|편지/, '메일'], [/서버/, '서버'], [/노래|음악|수노/, '노래'], [/영상|쇼츠/, '영상'], [/수업|생기부|세특|수행평가|학생/, '학교 일']];
  const DO = [[/심사/, '심사 중'], [/검수|검토|점검|살피|대조|확인/, '살피는 중'], [/사용량.*재|재기/, '재는 중'], [/고치|수정|오류|고침/, '고치는 중'], [/채점/, '채점 중'], [/윤문|다듬/, '글 다듬는 중'], [/협의|회의|토론/, '의논하는 중'], [/디자인|시안|화면/, '화면 만드는 중'],
    [/그림|표지|만화/, '그림 그리는 중'], [/조사|찾기|찾는|알아보/, '찾아보는 중'], [/답 받기|받기|받는|수집|모으|읽어 오/, '받아 오는 중'], [/배포|올리/, '올리는 중'], [/정리|옮기/, '정리하는 중'], [/쓰기|쓰는|채우기|요약|글/, '글 쓰는 중'], [/만들|제작|완성/, '만드는 중'], [/보내|전달/, '보내는 중']];
  const KIND = { research: '자료 찾는 중', write: '글 쓰는 중', school: '학교 일 하는 중', art: '그림 그리는 중', archive: '자료 정리 중', media: '작품 만드는 중', meet: '의논하는 중', lead: '의논하는 중', post: '소식 전하는 중', broadcast: '소식 전하는 중', ask: '석스님께 여쭙는 중' };
  const hit = (L, t) => L.find(([r]) => r.test(t))?.[1];
  /* 할 일의 마지막 낱말로 말을 맺는다(디자인팀 12/30 "리포트 일 하는 중은 무엇인지 알 수 없다"): 고르기 → 고르는 중, 기획 → 기획 중 */
  const NOUN = /^(이야기|일기|분기|주기|경기|시기|위기|전기|후기|크기|계기|무기|용기|여기|거기|초기|단기|장기|인기|공기|동기|향기|기기|보기)$/;
  function end(w) {
    if (/^(기획|분석|편집|번역|비교|연결|설치|시험|설계|연습|준비|발행|촬영|녹음|복습|계산)$/.test(w)) return w + ' 중';
    if (!/^[가-힣]{1,5}기$/.test(w) || NOUN.test(w)) return '';
    const k = w.slice(0, -1), c = k.charCodeAt(k.length - 1) - 44032;
    return (c % 28 === 8 ? k.slice(0, -1) + String.fromCharCode(44032 + c - 8) : k) + '는 중';   // 만들기 → 만드는 중
  }
  function line(st) {
    if (!st || !['work', 'meet', 'wait', 'deliver'].includes(st.state)) return '';   // 쉬러 가는 친구는 말하지 않는다
    if (st.kind === 'ask') return KIND.ask;
    const t = String(st.task || '').replace(/^(방금 )?(끝냄|받음|시작|진행|막힘)\s*[—:]\s*/, '').replace(/\([^)]*\)|\[[^\]]*\]/g, ' ').replace(/노트북|컴퓨터/g, ' ').replace(/\s*외 \d+[건개]\s*$/, '').trim();
    const w = hit(WHAT, t) || hit(WHAT, `${st.project || ''} ${st.goal || ''}`), W = t.split(/\s+/), last = W[W.length - 1], own = !hit(DO, last) && end(last), d = own || hit(DO, t);
    if (w && d) return `${w} ${d}`;
    if (w && w !== '학교 일' && t && t.length <= 14 && /^[가-힣0-9 ]+$/.test(t) && !/일하는 중$/.test(t)) return t;   // 못 바꾸면 할 일 이름을 그대로
    if (w) return w === '학교 일' ? '학교 일 하는 중' : `${w} 일 하는 중`;
    if (own) return W.length > 1 && /^[가-힣]{1,6}$/.test(W[W.length - 2]) ? `${W[W.length - 2]} ${own}` : KIND[st.kind] || '';
    return d ? ({ '받아 오는 중': '자료 받아 오는 중', '살피는 중': '살펴보는 중', '보내는 중': '소식 보내는 중', '재는 중': '' }[d] ?? d) : KIND[st.state === 'meet' ? 'meet' : st.kind] || '';
  }
  /* 말풍선은 지도 맨 위 층에 따로 둔다(캐릭터 안에 두면 방 이름표에 가린다) */
  const MAX = 2, PAD = 4, meets = (a, b) => a.left < b.right + PAD && a.right > b.left - PAD && a.top < b.bottom + PAD && a.bottom > b.top - PAD;
  const box = o => o.el.getBoundingClientRect();
  let on = [], nx = 0, shy = 0;
  function put(o) {
    const map = o.c.el.parentElement, M = map.getBoundingClientRect(), k = M.width / map.offsetWidth || 1, T = o.c.el.querySelector('.tag').getBoundingClientRect(), w = o.el.getBoundingClientRect().width / 2, V = map.closest('#mapbox').getBoundingClientRect(), L = Math.max(0, V.left) + 8, R = Math.min(document.documentElement.clientWidth, V.right) - 8;
    const x0 = T.left + T.width / 2, x = Math.max(L + w, Math.min(R - w, x0)); o.out = x0 < L || x0 > R; o.el.style.left = (x - M.left) / k + 'px'; o.el.style.top = (T.top - 7 - M.top) / k + 'px';   // 제 이름표 바로 위, 보이는 지도 끝에서는 옆으로 밀고 꼬리만 캐릭터 위에. 키운 지도에서 밖에 있는 친구 것은 감춘다
    o.el.style.setProperty('--bt', (x0 - x) * o.el.offsetWidth / (2 * w || 1) + 'px');
  }
  function clear() {
    const pcs = on.length && root.WRPcs?.boxes?.() || [], see = on.filter(o => { const b = box(o), hid = o.out || pcs.some(p => b.left < p.x1 && b.right > p.x0 && b.top < p.y1 && b.bottom > p.y0); o.el.style.visibility = hid ? 'hidden' : ''; return !hid; }).map(box);   // 켜짐을 보이는 컴퓨터 화면은 가리지 않는다
    if (see.length || shy) { shy = 0; for (const t of document.querySelectorAll('.map>.tl')) { const r = t.getBoundingClientRect(), h = see.some(b => meets(b, r)); t.style.visibility = h ? 'hidden' : ''; shy += h; } }   // 반쯤 가려진 방 이름은 통째로 감췄다가 되돌린다
  }
  /* 프레임마다 부른다. 닿은 친구는 바로 지우고 겹치면 나중 것을 끈다. 새로 띄우는 것은 0.2초마다 본다 */
  function tick(chars, now) {
    const go = c => chars[c.m.id] === c && !c.el.hidden && c.path.length > 0;
    on = on.filter(o => { const t = go(o.c) ? line(o.c.st) : ''; if (!t) o.el.remove(); else if (o.el.textContent !== t) o.el.textContent = t; return t; });
    on.forEach(put);
    for (let i = on.length - 1; i > 0; i--) if (on.slice(0, i).some(o => meets(box(o), box(on[i])))) on.splice(i, 1)[0].el.remove();
    clear();
    if (now < nx) return; nx = now + 200;
    for (const c of Object.values(chars)) {
      if (on.length >= MAX) break;
      const t = !on.some(o => o.c === c) && go(c) && line(c.st); if (!t) continue;
      const o = { c, el: document.createElement('div') }; o.el.className = 'saying'; o.el.dataset.textfit = 'off'; o.el.textContent = t; c.el.parentElement.append(o.el); put(o);
      if (on.some(q => meets(box(q), box(o)))) o.el.remove(); else { on.push(o); clear(); }
    }
  }
  const api = { line, tick }; if (typeof module !== 'undefined') module.exports = api; else root.WRSay = api;
})(typeof window !== 'undefined' ? window : globalThis);
