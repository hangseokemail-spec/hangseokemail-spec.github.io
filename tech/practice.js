/* 비공개 자료는 이 화면이 보이는 동안만 쓴다. */
function startPractice(box, company, openChart, resetChart = () => {}) {
  const esc = value => String(value ?? '').replace(/[&<>"]/g, c =>
    ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;'})[c]);
  const pct = n => Number.isFinite(n) ? n.toFixed(1) + '%' : '자료 부족';
  const day = date => date ? esc(date).replace(/^\d{4}-0?(\d+)-0?(\d+)$/, '$1월 $2일') : '';
  let view, timer, request, expanded = false;

  function line(prices) {
    const values = Array.isArray(prices) ? prices.filter(Number.isFinite) : [];
    if (values.length < 2) return '<small>종가 부족</small>';
    const low = Math.min(...values), range = Math.max(...values) - low || 1;
    let path = '', move = true;
    prices.forEach((v, i) => {
      if (!Number.isFinite(v)) { move = true; return }
      path += (move ? 'M' : 'L') + (96*i/(prices.length-1)).toFixed(1) + ' ' + (30-28*(v-low)/range).toFixed(1);
      move = false;
    });
    return `<svg viewBox="0 0 96 32" role="img" aria-label="최근 ${prices.length}거래일 종가"><path d="${path}" fill="none" stroke="currentColor" stroke-width="1.6"/></svg>`;
  }

  function row(p) {
    const r = company(p.symbol);
    const label = r && r.n !== p.symbol ? esc(r.n) + ' <small>' + esc(p.symbol) + '</small>' : esc(p.symbol);
    return `<li><button type="button" ${r ? 'data-company="' + esc(r.t) + '"' : 'disabled'}>
      <span><strong>${label}</strong> <em>연습</em><small class="when">${day(view.t)} 신호</small>
      <span class="why">${esc(p.reason)} ${esc(p.note)}${r ? '' : ' 차트 자료가 없습니다.'}</span></span>
      ${line(p.line)}</button></li>`;
  }

  function score(s) {
    const item = (key, value) => `<div><dt>${key}</dt><dd>${value}</dd></div>`;
    const enough = s.count >= 30;
    const badge = enough && !s.stopped && [70,80].includes(s.badge) ? ` <em>${s.badge}% 기준 통과</em>` : '';
    const wait = [['진행 중', s.pending], ['대조 대기', s.waiting_control], ['시세 부족', s.missing]]
      .filter(([,n]) => n > 0).map(([k,n]) => k + ' ' + esc(n) + '건').join(' · ');
    return `<div class="record"><h3>실제 연습 성적${badge}</h3>
      <small>${view.start ? esc(view.start) + '부터 · ' : ''}${esc(view.as_of)} 종가 기준${s.days != null ? ' · 채점한 신호일 ' + esc(s.days) + '일' : ''}</small>
      <dl>${item('끝난 건수', esc(s.count) + '건')}
      ${item('맞힌 비율', enough ? pct(s.hit_pct) : '아직 ' + esc(s.count) + '건')}
      ${item('대조', enough ? pct(s.control_pct) : '30건부터')}
      ${item('한 번 평균', s.count ? pct(s.mean_pct) : '채점 전')}</dl>
      ${wait ? '<small>' + wait + '</small><br>' : ''}
      <small>${esc(view.history)}</small>
      <details><summary>어떻게 고르고 채점하나요?</summary>
      <p>사흘 내리고도 200일선 위에 있는 회사를 봅니다. 최근 5일의 상승세를 나타내는 RSI가 전날 30 미만, 나흘 전 60 미만이어야 합니다.</p>
      <p>신호가 난 날 종가에 샀다고 봅니다. RSI가 50을 넘어가면 다음 거래일 시가에, 늦어도 10거래일 뒤 종가에 팔았다고 봅니다. 비용 0.10%를 빼고 이익이면 맞힌 것으로 셉니다.</p>
      <p>같은 날 S&amp;P 500 전체 종목을 같은 방식으로 채점한 결과가 대조입니다. 대조까지 끝난 건만 셉니다.${Number.isFinite(s.control_mean_pct) ? ' 대조의 한 번 평균은 ' + pct(s.control_mean_pct) + '입니다.' : ''}</p>
      <small>${esc(view.risk)}</small></details></div>`;
  }

  function render() {
    if (!view) return;
    const s = view.performance, picks = view.picks;
    const checked = `${esc(view.checked)}종목을 ${day(view.as_of)} 종가로 살폈습니다.`;
    const skipped = view.skipped ? ` 자료가 부족한 ${esc(view.skipped)}종목은 뺐습니다.` : '';
    const sell = '기준을 통과한 매도 규칙이 없습니다.';
    let body;
    if (s.stopped) {
      body = '<p><strong>후보를 자동으로 내렸습니다.</strong> ' + esc(s.reason || view.reason) + '</p>';
    } else if (view.reason) {
      body = '<p>' + esc(view.reason) + '</p>';
    } else if (!view.checked) {
      body = '<p>자료가 부족해 후보를 확인하지 못했습니다.' + skipped + '</p>';
    } else if (!picks.length) {
      body = `<p>오늘은 매수 후보도 매도 후보도 없습니다. ${checked}${skipped}</p>`;
      if (view.last_buy) body += `<small>마지막 매수 후보는 ${esc(view.last_buy)}에 나왔습니다.</small>`;
    } else {
      body = `<div class="pair"><div><h3>매수 후보 <small>${picks.length}곳</small></h3>
        <small>전날 거래대금이 큰 순서 · 최근 1년 종가</small>
        <ul id="practice-list">${(expanded ? picks : picks.slice(0,5)).map(row).join('')}</ul>
        ${picks.length > 5 ? `<button type="button" class="control" data-more aria-expanded="${expanded}" aria-controls="practice-list">${expanded ? '접기' : '더 보기 (' + (picks.length-5) + '곳)'}</button>` : ''}
        </div><div><h3>매도 후보</h3><strong>없음</strong>
        <p>${sell}</p><small>아직 매도 후보가 나온 적이 없습니다.</small></div></div>
        <small>${checked}${skipped}</small>`;
    }
    const detailsOpen = box.querySelector('details')?.open;
    box.innerHTML = `<div class="practice-head"><h2>연습 후보</h2><span>미국 ${esc(view.t)}</span></div>
      ${picks.length && !s.stopped && !view.reason ? '<p>규칙에 맞는 회사입니다. 매수를 권하지 않습니다.</p>' : ''}
      ${body}${score(s)}`;
    if (detailsOpen) box.querySelector('details').open = true;
  }

  function login(message) {
    resetChart();
    box.innerHTML = `<form><label for="practice-pw">연습 후보와 성적 보기</label>
      <input type="password" id="practice-pw" placeholder="금융 앱 비밀번호" autocomplete="current-password" required>
      <button class="control" type="submit">열기</button><span role="status">${message}</span></form>`;
  }

  function clear() {
    clearTimeout(timer);
    request?.abort();
    view = null;
    box.innerHTML = '';
  }

  async function load(pw) {
    const previousDay = view?.t;
    clear();
    if (document.hidden) return;
    box.hidden = false;
    box.innerHTML = '<p role="status">연습 후보를 확인하고 있습니다.</p>';
    const controller = request = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 10000);
    const send = (path, options) => fetch('/api/radar/' + path, {
      credentials:'same-origin', cache:'no-store', redirect:'error', signal:controller.signal, ...options
    });
    try {
      if (pw != null) {
        const result = await send('login', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({pw})});
        if (request !== controller) return;
        if (result.status === 401) return login('비밀번호가 다릅니다.');
        if (result.status === 429) return login('여러 번 틀렸습니다. 잠시 뒤 다시 시도해 주세요.');
        if (!result.ok) throw Error();
      }
      const started = Date.now();
      const response = await send('tech');
      if (request !== controller) return;
      if (response.status === 401) return login(pw == null ? '' : '쿠키를 허용하고 다시 열어 주세요.');
      if (!response.ok) throw Error();
      const data = await response.json();
      if (request !== controller) return;
      if (!Array.isArray(data.picks) || !Number.isInteger(data.performance?.count) ||
          !Number.isFinite(data.refresh_in) || data.refresh_in <= 0) throw Error();
      const remaining = started + data.refresh_in*1000 - Date.now();
      if (remaining <= 0) return load();
      if (data.t !== previousDay) expanded = false;
      view = data;
      render();
      timer = setTimeout(() => load(), remaining);
    } catch {
      if (request !== controller) return;
      resetChart();
      view = null;
      box.innerHTML = '<p role="status">연습 후보와 성적을 받지 못했습니다. <button type="button" class="control" data-retry>다시 시도</button></p>';
      timer = setTimeout(() => load(), 60000);
    } finally {
      clearTimeout(timeout);
    }
  }

  box.addEventListener('submit', event => {
    event.preventDefault();
    const input = box.querySelector('#practice-pw'), pw = input.value;
    input.value = '';
    load(pw);
  });
  box.addEventListener('click', event => {
    const button = event.target.closest('button');
    if (!button) return;
    if (button.hasAttribute('data-retry')) load();
    if (button.hasAttribute('data-more')) {
      expanded = !expanded;
      render();
      box.querySelector('[data-more]').focus({preventScroll:true});
    }
    if (button.dataset.company) openChart(button.dataset.company);
  });
  function hide() {
    resetChart();
    request?.abort();
    request = null;
    clear();
    box.hidden = true;
  }
  addEventListener('pagehide', hide);
  addEventListener('pageshow', event => { if (event.persisted) load() });
  document.addEventListener('visibilitychange', () => { if (document.hidden) hide(); else load() });
  load();
  return render;
}
