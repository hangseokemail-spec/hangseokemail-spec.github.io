/* 조건으로 고르기. 셈은 screen.py가 끝낸 표(data/screen.json) 한 장이고 여기서는 거르고 줄 세우기만 한다. AI를 부르지 않는다.
   이 화면의 몫은 후보를 추리는 데까지다. 사고파는 판단은 「지금 사?」의 회사별 카드에서만 한다(석스님 1/1). 카드가 있는 회사의 이름만 서버에서 받는다.
   고른 조건은 주소(#sq=15~&pe=0~20)에 남아 뒤로 가면 그대로 있고, 저장한 조건은 이 기기에만 둔다 */
(() => {
  const $ = s => document.querySelector(s), esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
  const n1 = v => Math.abs(v) >= 1000 ? Math.round(v).toLocaleString('en-US') : (Math.round(v * 10) / 10).toFixed(1), pc = v => (v < 0 ? '−' : '') + n1(Math.abs(v)) + '%', sg = v => (v > 0 ? '+' : '') + pc(v), x = v => (Number.isInteger(v) ? v : n1(v)) + '배', X2 = v => v.toFixed(2);
  const cap = v => '$' + (v >= 1000 ? (v / 1000).toFixed(2) + '조' : v >= 10 ? (Math.round(v) * 10).toLocaleString('en-US') + '억' : Math.round(v * 10) + '억'), usd = v => '$' + (v >= 1000 ? Math.round(v).toLocaleString('en-US') : v.toFixed(2)), pt = v => (v > 0 ? '+' : v < 0 ? '−' : '') + n1(Math.abs(v)) + '%p';
  const md = s => { const [, m, d] = s.split('-').map(Number); return `${m}월 ${d}일` };
  // [칸, 이름, 보이는 법, 뜻, [[이상, 이하, 단추 글]]]
  const F = {
    '회사': [
      ['cap', '시가총액', cap, '회사 전체의 값입니다. 달러로 적습니다.', [[1000, null, '1조 달러 위'], [200, 1000, '2천억~1조'], [50, 200, '5백억~2천억'], [null, 50, '5백억 아래']]],
      ['sec', '섹터', null, '', 'sec'], ['ind', '업종', null, '', 'ind'],
      ['ix', '지수', null, '', [['sp', 1, 'S&P 500'], ['nd', 1, '나스닥 100'], ['dj', 1, '다우 30']]],
      ['card', '매매 카드', v => v ? '있음' : '없음', '얼마에 사고 언제 팔지를 적은 회사별 카드입니다. 사고파는 판단은 이 카드에서 합니다. 카드가 없는 회사는 확인된 조건이 없거나, 최근 약해졌거나, 아직 시험하지 않은 곳입니다.', [[1, 1, '있음'], [0, 0, '없음']]],
      ['us', '나라', v => v ? '미국' : '미국 밖', '본사가 있는 나라입니다.', [[1, 1, '미국'], [0, 0, '미국 밖']]],
      ['left', '실적 발표까지', v => v + '일', '장이 열리는 날로 셉니다.', [[0, 5, '5일 안'], [0, 10, '10일 안'], [0, 20, '20일 안']]],
      ['usd', '하루 거래대금', v => cap(v / 1000), '최근 20일 평균, 달러입니다.', [[1000, null, '10억 달러 위'], [200, null, '2억 위'], [50, null, '5천만 위']]],
      ['ib', '임원이 산 횟수', v => v + '번', '최근 30일에 임원이나 이사가 시장에서 자기 돈으로 산 횟수입니다.', [[1, null, '1번 위'], [3, null, '3번 위']]],
      ['buy', '매수 의견', v => v + '%', '의견을 낸 증권사 가운데 매수 의견을 낸 곳의 비율입니다. 우리의 판단이 아닙니다.', [[80, null, '80% 위'], [60, null, '60% 위'], [null, 40, '40% 아래']]],
      ['si', '공매도', pc, '빌려서 판 주식이 회사 전체 주식의 몇 %인지입니다. 한 달에 두 번 바뀌고 출처는 FINRA입니다.', [[3, null, '3% 위'], [5, null, '5% 위'], [10, null, '10% 위']]],
      ['tgt', '목표가까지', sg, '증권사 목표가의 평균이 지금 주가보다 얼마나 높은지입니다.', [[30, null, '30% 위'], [15, null, '15% 위'], [null, 0, '목표가 넘음']]]],
    '실적': [
      ['sq', '매출 성장', sg, '최근 분기 매출을 한 해 전 같은 분기와 견줍니다.', [[30, null, '30% 위'], [15, null, '15% 위'], [5, null, '5% 위'], [null, 0, '줄어듦']]],
      ['s3', '3년 매출 성장', sg, '지난 세 해 동안 해마다 평균 얼마나 컸는지입니다.', [[20, null, '20% 위'], [8, null, '8% 위'], [null, 0, '줄어듦']]],
      ['eq1', '주당 이익 성장', sg, '최근 분기 주당 이익을 한 해 전 같은 분기와 견줍니다. 한 해 전이 적자면 비웁니다.', [[50, null, '50% 위'], [20, null, '20% 위'], [null, 0, '줄어듦']]],
      ['eg', '내년 이익 예상', sg, '증권사들이 보는 다음 회계연도의 주당 이익 성장입니다.', [[30, null, '30% 위'], [15, null, '15% 위'], [null, 0, '줄어듦']]],
      ['e90', '이익 예상 바뀜', sg, '증권사들의 다음 해 이익 예상이 석 달 사이 얼마나 바뀌었는지입니다.', [[5, null, '5% 넘게 올림'], [1, null, '올림'], [null, -1, '내림']]],
      ['gm', '매출총이익률', pc, '매출에서 만드는 값을 뺀 몫입니다. 최근 네 분기.', [[60, null, '60% 위'], [40, null, '40% 위'], [null, 20, '20% 아래']]],
      ['om', '영업이익률', pc, '본업으로 남긴 몫입니다. 최근 네 분기.', [[30, null, '30% 위'], [15, null, '15% 위'], [0, null, '흑자'], [null, 0, '적자']]],
      ['omd', '이익률 바뀜', pt, '최근 분기 영업이익률이 한 해 전 같은 분기보다 얼마나 달라졌는지입니다.', [[5, null, '5%p 위'], [2, null, '2%p 위'], [null, -2, '나빠짐']]],
      ['ngd', '다음 분기 이익률', pt, '회사가 직접 말한 다음 분기 영업이익률이나 매출총이익률이 방금 끝난 분기보다 얼마나 높은지입니다. 작은 글자가 회사가 말한 값입니다. 이익률을 말해 준 회사만 있습니다.', [[.1, null, '오른다고 함'], [2, null, '2%p 넘게'], [null, -.1, '내린다고 함']]],
      ['ngr', '다음 분기 매출', sg, '회사가 말한 다음 분기 매출이 방금 끝난 분기보다 얼마나 많은지입니다. 철을 타는 회사는 분기마다 오르내립니다.', [[10, null, '10% 위'], [3, null, '3% 위'], [null, 0, '줄어듦']]],
      ['nxd', '셈한 순이익률', pt, '회사가 말한 다음 분기 매출과 주당 이익으로 우리가 셈한 순이익률이 방금 끝난 분기보다 얼마나 높은지입니다. 회사가 말한 이익률이 아닙니다.', [[1, null, '오름'], [null, -1, '내림']]],
      ['roic', '투하자본 이익률', v => v >= 300 ? '300% 위' : pc(v), '장사에 넣은 돈으로 한 해에 얼마를 벌었는지입니다. 세금을 뺀 값으로 어림합니다.', [[25, null, '25% 위'], [15, null, '15% 위'], [null, 8, '8% 아래']]],
      ['roe', '자기자본 이익률', pc, '주주 돈으로 한 해에 얼마를 벌었는지입니다. 빚이 많으면 높게 나옵니다.', [[25, null, '25% 위'], [15, null, '15% 위'], [null, 0, '적자']]],
      ['turn', '흑자로 돌아섬', v => v ? '돌아섬' : '아님', '한 해 전 같은 분기는 적자였는데 최근 분기는 흑자인 곳입니다.', [[1, 1, '돌아섬']]]],
    '값과 빚': [
      ['pe', 'PER', x, '주가가 최근 네 분기 주당 이익의 몇 배인지입니다. 적자면 비웁니다.', [[0, 15, '15배 아래'], [0, 20, '20배 아래'], [0, 30, '30배 아래'], [50, null, '50배 위']]],
      ['fpe', '앞으로 PER', x, '주가가 다음 회계연도 예상 이익의 몇 배인지입니다.', [[0, 12, '12배 아래'], [0, 18, '18배 아래'], [0, 25, '25배 아래'], [40, null, '40배 위']]],
      ['peg', 'PEG', X2, '앞으로 PER을 예상 성장률로 나눈 값입니다. 1보다 작으면 크는 속도에 견줘 쌉니다.', [[0, 1, '1 아래'], [0, 1.5, '1.5 아래'], [3, null, '3 위']]],
      ['ps', 'PSR', x, '시가총액이 한 해 매출의 몇 배인지입니다.', [[0, 2, '2배 아래'], [0, 5, '5배 아래'], [10, null, '10배 위']]],
      ['pb', 'PBR', x, '시가총액이 회사 순자산의 몇 배인지입니다.', [[0, 1, '1배 아래'], [0, 3, '3배 아래'], [10, null, '10배 위']]],
      ['fcfy', '잉여현금 수익률', pc, '한 해에 남긴 현금을 시가총액으로 나눈 값입니다. 높을수록 쌉니다.', [[7, null, '7% 위'], [4, null, '4% 위'], [null, 0, '현금이 나감']]],
      ['dy', '배당률', pc, '한 해 배당을 주가로 나눈 값입니다.', [[4, null, '4% 위'], [2, null, '2% 위'], [.01, null, '배당 있음'], [0, 0, '없음']]],
      ['shd', '주식 수 바뀜', sg, '한 해 사이 주식 수입니다. 줄었으면 회사가 사들여 없앤 것입니다.', [[null, -2, '2% 넘게 줄임'], [null, 0, '줄임'], [3, null, '3% 넘게 늘림']]],
      ['cr', '유동비율', X2, '한 해 안에 들어올 자산을 한 해 안에 갚을 빚으로 나눈 값입니다. 은행과 보험은 비웁니다.', [[2, null, '2 위'], [1, null, '1 위'], [null, 1, '1 아래']]],
      ['qr', '당좌비율', X2, '유동비율에서 재고를 뺀 값입니다.', [[1.5, null, '1.5 위'], [1, null, '1 위'], [null, .7, '0.7 아래']]],
      ['de', '부채비율', X2, '이자를 내는 빚을 자기자본으로 나눈 값입니다.', [[0, .3, '0.3 아래'], [0, 1, '1 아래'], [2, null, '2 위']]],
      ['ic', '이자 감당', v => v >= 999 ? '999배 위' : x(v), '영업이익이 이자의 몇 배인지입니다.', [[20, null, '20배 위'], [5, null, '5배 위'], [null, 2, '2배 아래']]],
      ['netc', '현금과 빚', v => v ? '현금이 많음' : '빚이 많음', '가진 현금과 이자를 내는 빚을 견줍니다.', [[1, 1, '현금이 많음'], [0, 0, '빚이 많음']]]],
    '차트': [
      ['chg', '하루', sg, '', [[3, null, '3% 위'], [0, null, '오름'], [null, 0, '내림'], [null, -3, '3% 넘게 내림']]],
      ['m1', '한 달', sg, '', [[10, null, '10% 위'], [0, null, '오름'], [null, -10, '10% 넘게 내림']]],
      ['m3', '석 달', sg, '', [[20, null, '20% 위'], [0, null, '오름'], [null, -10, '10% 넘게 내림'], [null, -20, '20% 넘게']]],
      ['y1', '1년', sg, '', [[50, null, '50% 위'], [0, null, '오름'], [null, -20, '20% 넘게 내림']]],
      ['rs3', 'S&P 500보다', pt, '석 달 동안 S&P 500보다 얼마나 더 올랐는지입니다.', [[10, null, '10%p 위'], [0, null, '더 오름'], [null, -10, '10%p 뒤짐']]],
      ['hip', '1년 고점에서', pc, '지난 1년 가장 높았던 종가에서 얼마나 내려왔는지입니다.', [[-5, null, '5% 안'], [null, -20, '20% 넘게 빠짐'], [null, -30, '30% 넘게'], [null, -50, '반 토막']]],
      ['d50', '50일선에서', sg, '50일 평균 주가에서 얼마나 떨어져 있는지입니다.', [[0, null, '위'], [null, 0, '아래'], [-2, 2, '2% 안']]],
      ['d200', '200일선에서', sg, '200일 평균 주가에서 얼마나 떨어져 있는지입니다.', [[0, null, '위'], [null, 0, '아래'], [-3, 3, '3% 안'], [null, -20, '20% 넘게 아래']]],
      ['x200', '200일선 넘음', v => !v ? '없음' : Math.abs(v) + '일 전 ' + (v > 0 ? '위로' : '아래로'), '최근 20일 안에 200일선을 넘은 곳입니다.', [[1, 20, '위로 올라섬'], [-20, -1, '아래로 깨짐']]],
      ['gx', '50일선과 200일선', v => !v ? '없음' : Math.abs(v) + '일 전 ' + (v > 0 ? '위로' : '아래로'), '최근 60일 안에 50일선이 200일선을 넘은 곳입니다.', [[1, 60, '위로 넘음'], [-60, -1, '아래로 깨짐']]],
      ['rsi', 'RSI(14)', v => String(v), '최근 14일에 오른 폭과 내린 폭을 견준 숫자입니다. 30 아래면 짧게 많이 빠진 것, 70 위면 많이 오른 것입니다.', [[null, 30, '30 아래'], [null, 40, '40 아래'], [60, null, '60 위'], [70, null, '70 위']]],
      ['rv', '거래량', x, '오늘 거래량이 석 달 평균의 몇 배인지입니다.', [[2, null, '2배 위'], [1.3, null, '1.3배 위'], [null, .7, '조용함']]],
      ['nh', '새 고점', v => v ? v + '일 만' : '아님', '', [[20, null, '20일 만'], [50, null, '50일 만'], [200, null, '1년 만']]],
      ['nl', '새 저점', v => v ? v + '일 만' : '아님', '', [[20, null, '20일 만'], [50, null, '50일 만'], [200, null, '1년 만']]],
      ['vol', '하루 출렁임', pc, '최근 20일 동안 하루에 보통 얼마나 움직였는지입니다.', [[null, 1.5, '1.5% 아래'], [1.5, 3, '1.5~3%'], [3, null, '3% 위']]],
      ['beta', '시장 따라 움직임', X2, 'S&P 500이 1% 움직일 때 보통 몇 % 움직였는지입니다(베타).', [[null, .8, '0.8 아래'], [.8, 1.3, '비슷'], [1.3, null, '1.3 위']]],
      ['er1', '지난 실적 다음 날', sg, '', [[5, null, '5% 위로'], [null, -5, '5% 아래로']]]]
  };
  const DEF = ['px', 'sq', 'pe', 'hip', 'om', 'fpe', 'cap'], KEY = 'seoks.screen.saved', LAST = 'seoks.screen.last';
  const ALL = new Map(Object.values(F).flat().map(f => [f[0], f])); ALL.set('px', ['px', '주가', usd, '', []]);
  ALL.set('omq', ['omq', '이번 분기 영업이익률', pc, '최근 분기 하나의 영업이익률입니다.', []]); ALL.set('loss', ['loss', '이익', v => v ? '적자' : '흑자', '최근 네 분기를 더한 이익입니다.', [[null, 0, '흑자']]]);
  let cards = null, by = new Map, R = [], D, S, on = {}, tab = '회사', sort = ['cap', -1], saved = [];
  try { saved = JSON.parse(localStorage.getItem(KEY)) || [] } catch { }
  const same = (a, b) => JSON.stringify(a) === JSON.stringify(b), active = () => Object.keys(on);

  // 거르기. 값이 없는 회사는 그 조건에서 빠지고, 몇 곳이 비었는지 따로 센다
  const pass = (r, k, v) => k === 'card' && !cards ? true : k === 'sec' || k === 'ind' ? v.includes(r[k]) : k === 'ix' ? !!r[v[0]] : k === 'pat' ? (D.pat.by[r.t] || []).includes(v[0]) : r[k] != null && (v[0] == null || r[k] >= v[0]) && (v[1] == null || r[k] <= v[1]);
  const sift = (o, skip) => R.filter(r => Object.entries(o).every(([k, v]) => k === skip || pass(r, k, v)));
  const write = () => { const q = Object.entries(on).map(([k, v]) => k + '=' + encodeURIComponent(k === 'sec' || k === 'ind' ? v.join('|') : k === 'ix' || k === 'pat' ? v[0] : `${v[0] ?? ''}~${v[1] ?? ''}`)).join('&'); history.replaceState(null, '', q ? '#' + q : location.pathname); try { sessionStorage.setItem(LAST, q) } catch { } };
  const read = () => { on = {}; for (const p of location.hash.slice(1).split('&')) { const i = p.indexOf('='), k = p.slice(0, i); let v; try { v = decodeURIComponent(p.slice(i + 1)) } catch { continue } if (k === 'sec' || k === 'ind') on[k] = v.split('|'); else if (k === 'ix' ? ALL.get(k)[4].some(o => o[0] === v) : k === 'pat' && D.pat.names.some(n => n[0] === v)) on[k] = [v]; else if (ALL.has(k) && v.includes('~')) on[k] = v.split('~').map(a => a === '' || isNaN(a) ? null : +a) } };

  const label = (k, v) => { const f = ALL.get(k); if (k === 'sec' || k === 'ind') return v.join(', '); if (k === 'pat') return D.pat.names.find(n => n[0] === v[0])?.[1] || ''; if (k === 'ix') return f[4].find(o => o[0] === v[0])[2]; const o = f[4].find(o => o[0] === v[0] && o[1] === v[1]), w = f[2]; return f[1] + ' ' + (o ? o[2] : v[0] != null && v[1] != null ? `${w(v[0])}~${w(v[1])}` : v[0] != null ? w(v[0]) + ' 위' : w(v[1]) + ' 아래') };
  const news = b => (D.new?.by?.[b?.id] || []).filter(t => !on.card || pass(by.get(t) || {}, 'card', on.card));
  const setOf = b => Object.fromEntries(b.f.map(([k, lo, hi]) => [k, [lo, hi]])), keep = () => on.card ? { card: on.card } : {}, cur = () => S.find(b => same(Object.entries({ ...setOf(b), ...keep() }).sort(), Object.entries(on).sort()));     // 「카드 있는 곳만」은 묶음을 바꿔도 남는다

  function sets() {
    const c = cur(), mine = saved.findIndex(s => same(s.on, on));
    $('#sets').innerHTML = S.map(b => `<button type="button" data-set="${b.id}" aria-pressed="${b === c}">${esc(b.name)}<i>${sift({ ...setOf(b), ...keep() }).length}</i>${news(b).length ? `<em>새로 ${news(b).length}</em>` : ''}</button>`).join('') + saved.map((s, i) => `<span class="my" data-on="${i === mine}"><button type="button" data-my="${i}" aria-pressed="${i === mine}">${esc(s.name)}<i>${sift(s.on).length}</i></button><button type="button" data-del="${i}" aria-label="${esc(s.name)} 지우기">지우기</button></span>`).join('');
  }
  const chip = (k, v, t, n, yes) => `<button type="button" data-k="${k}" data-v="${esc(JSON.stringify(v))}" aria-pressed="${yes}"${n || yes ? '' : ' disabled'}>${esc(t)}<i>${n}</i></button>`;
  function row(f) {
    const [k, name, , help, op] = f, L = sift(on, k);
    if (op === 'sec' || op === 'ind') {
      const m = new Map(); (op === 'ind' ? L : L).forEach(r => r[k] && m.set(r[k], (m.get(r[k]) || 0) + 1)); const have = on[k] || [], all = [...new Set([...m.keys(), ...have])].sort((a, b) => (m.get(b) || 0) - (m.get(a) || 0));
      if (op === 'sec') return `<div class="f"><b>${name}</b><div>${all.map(s => chip(k, s, s, m.get(s) || 0, have.includes(s))).join('')}</div></div>`;
      return `<div class="f"><b>${name}</b><div><select data-k="ind" aria-label="업종"><option value="">모두</option>${all.sort((a, b) => a.localeCompare(b, 'ko')).map(s => `<option${have.includes(s) ? ' selected' : ''} value="${esc(s)}">${esc(s)} ${m.get(s) || 0}곳</option>`).join('')}</select></div></div>`;
    }
    const has = k === 'ix' || k === 'pat' ? R.length : R.filter(r => r[k] != null).length;
    return `<div class="f"><b${help ? ` data-h="${k}" role="button" tabindex="0"` : ''}>${esc(name)}</b>${has < R.length * .6 && !['x200', 'gx'].includes(k) ? `<em>자료 있는 ${has}곳만</em>` : ''}<div>${op.map(([lo, hi, t]) => { const v = k === 'ix' || k === 'pat' ? [lo] : [lo, hi]; return chip(k, v, t, L.filter(r => pass(r, k, v)).length, same(on[k], v)) }).join('')}</div></div>`;
  }
  function cond() {
    const G = { ...F }; if (D.pat?.names.length) G['모양'] = [['pat', '차트 모양', null, '', D.pat.names.map(n => [n[0], 1, n[1]])]];
    const cnt = g => G[g].filter(f => on[f[0]]).length, at = $('.groups').scrollTop;
    $('.tabs').innerHTML = Object.keys(G).map(g => `<button type="button" role="tab" data-tab="${g}" aria-selected="${g === tab}">${g}${cnt(g) ? `<i>${cnt(g)}</i>` : ''}</button>`).join('');
    $('.groups').innerHTML = Object.entries(G).map(([g, fs]) => `<div class="g" data-on="${g === tab}"><h2>${g}</h2>${fs.filter(f => f[0] !== 'card' || cards).map(row).join('')}</div>`).join(''); $('.groups').scrollTop = at;
  }
  const past = b => {
    const p = D.past?.by?.[b.id], y = D.past?.from?.slice(0, 4);
    if (!p) return b.nocount ? '지난 값이 쌓여 있지 않아 이렇게 골랐을 때의 성적은 세지 못했습니다.' : '';
    const t = `${y}년부터 이렇게 걸린 ${p.n.toLocaleString()}번 가운데 ${Math.round(p.win)}%가 석 달 뒤 같은 섹터의 중간보다 나았습니다.`;
    return t + (p.v === 'up' ? ' 아무 회사나 고른 것보다 나았지만, 이것만으로 사지는 않습니다.' : p.v === 'down' ? ' 아무 회사나 고른 것보다 못했습니다.' : p.v === 'few' ? ' 급하게 빠진 몇몇 시기에 몰려 있어 우연과 가르기 어렵습니다.' : ' 아무 회사나 고른 것과 다르지 않습니다.');
  };
  // 보이는 칸: 고른 조건이 먼저, 남는 자리는 기본 칸
  const cols = () => { const w = $('#out').clientWidth, ph = innerWidth <= 600, n = Math.max(2, Math.min(11, Math.floor((w - (ph ? 128 : w < 700 ? 206 : 330)) / (ph ? 74 : 100)))), a = active().filter(k => !['sec', 'ind', 'ix', 'pat', 'card', 'us', 'netc', 'turn', 'loss'].includes(k)); return [...new Set(ph ? [...a, ...DEF] : ['px', ...a, ...DEF])].slice(0, n) };
  // 점 그림: 회사 하나가 점 하나. 고른 조건 둘이 세로와 가로가 되고, 모자라면 매출 성장과 1년 고점에서로 채운다. 옅은 네모가 고른 범위다
  const FLAT = ['sec', 'ind', 'ix', 'pat', 'card', 'us', 'netc', 'turn', 'loss', 'left', 'ib', 'x200', 'gx', 'nh', 'nl'], LOG = ['cap', 'usd'];
  const axes = () => { const a = active().filter(k => !FLAT.includes(k)), g = [...new Set([...a.slice(0, 2), 'sq', 'hip'])].slice(0, 2); return g[0] === 'hip' || g[1] === 'sq' ? [g[1], g[0]] : g };
  function scale(k, a, b) {
    const f = LOG.includes(k) ? v => Math.log10(Math.max(v, .01)) : v => v, s = R.filter(r => r[k] != null).map(r => f(r[k])).sort((p, q) => p - q), c = (on[k] || []).filter(v => v != null).map(f);
    let lo = Math.min(s[Math.floor(s.length * .04)], ...c), hi = Math.max(s[Math.floor(s.length * .95)], ...c); const [u, d] = on[k] || [], w = hi - lo; if (u != null && d != null) hi = Math.min(hi, f(d) + 2 * (f(d) - f(u))); else if (d != null) lo = Math.min(lo, f(d) - w / 4); else if (u != null) hi = Math.max(hi, f(u) + w / 4); const pad = (hi - lo || 1) * .06; lo -= pad; hi += pad;
    const at = v => a + (Math.min(hi, Math.max(lo, f(v))) - lo) / (hi - lo) * (b - a), t = [];
    if (LOG.includes(k)) for (let e = Math.ceil(lo); e <= hi; e++) t.push(10 ** e);
    else { const raw = (hi - lo) / 4, p = 10 ** Math.floor(Math.log10(raw)), st = [1, 2, 5, 10].find(m => m * p >= raw) * p; for (let v = Math.ceil(lo / st) * st; v <= hi; v += st) t.push(+v.toFixed(4)) }
    return { at, t, out: v => f(v) < lo || f(v) > hi };
  }
  let dots = [], hot = null;
  function map(L) {
    const [ky, kx] = axes(), W = $('#out').clientWidth, ph = innerWidth <= 600, H = ph ? 212 : innerWidth >= 2200 ? 330 : 264, x0 = ph ? 46 : 62, x1 = W - 18, y0 = 26, y1 = H - 26;
    const X = scale(kx, x0 + 4, x1 - 4), Y = scale(ky, y1 - 4, y0 + 4), short = (k, v) => ALL.get(k)[2](v).replace(/\.0+(?=\D|$)/, ''), yes = new Set(L), rad = r => (ph ? 2.6 : 3.2) + Math.min(6, Math.sqrt((r.cap || 0) / 120));
    const P = R.filter(r => r[kx] != null && r[ky] != null).map(r => ({ r, x: X.at(r[kx]), y: Y.at(r[ky]), s: rad(r), on: yes.has(r) })); dots = P.filter(p => p.on); hot = null;
    const edge = (k, S, a, b) => { const v = on[k]; return v && !FLAT.includes(k) ? [v[0] == null ? a : S.at(v[0]), v[1] == null ? b : S.at(v[1])] : [a, b] }, [bx, cx] = edge(kx, X, x0, x1), [by, cy] = edge(ky, Y, y1, y0), box = active().some(k => k === kx || k === ky);
    // 이름은 큰 회사부터, 다른 이름이나 점과 겹치지 않는 자리에만
    const put = [], names = [], fs = ph ? 12 : 13; let k = 0; for (const p of [...dots].sort((a, b) => (b.r.cap || 0) - (a.r.cap || 0))) {
      if (names.length >= (ph ? 7 : 16)) break; const w = [...p.r.n].reduce((s, c) => s + (c > '\u1100' ? .95 : .62) * fs, 0) + 2;
      const ins = a => !box || a[0] > Math.min(bx, cx) - 2 && a[0] + w < Math.max(bx, cx) + 2, free = clean => ([a, b]) => a > x0 && a + w < x1 && b - fs > y0 - 4 && b < y1 && !put.some(q => a < q[2] + 4 && a + w + 4 > q[0] && b - fs < q[3] && b > q[1]) && (!clean || !dots.some(q => q !== p && q.x > a - 2 && q.x < a + w + 2 && q.y > b - fs - 1 && q.y < b + 3));
      const at = [[p.x + p.s + 3, p.y + 4.5], [p.x - p.s - 3 - w, p.y + 4.5], [p.x - w / 2, p.y - p.s - 4], [p.x - w / 2, p.y + p.s + fs]], good = at.filter(free(1)), o = good.find(ins) || good[0] || (k++ < 3 && at.find(free(0)));
      if (o) { put.push([o[0], o[1] - fs, o[0] + w, o[1] + 2]); names.push(`<text class="nm" x="${o[0].toFixed(1)}" y="${o[1].toFixed(1)}" font-size="${fs}">${esc(p.r.n)}</text>`) }
    }
    const c = p => `<circle${p.on ? ' class="y"' : ''} cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="${(p.on ? p.s : 2.4).toFixed(1)}"/>`, nx = ALL.get(kx)[1], ny = ALL.get(ky)[1];
    return `<div class="map"><svg width="${W}" height="${H}" role="img" aria-label="${esc(`가로는 ${nx}, 세로는 ${ny}. 고른 회사 ${dots.length}곳의 자리`)}">${box ? `<rect class="bx" x="${Math.min(bx, cx)}" y="${Math.min(by, cy)}" width="${Math.abs(cx - bx)}" height="${Math.abs(cy - by)}"/>` : ''}
${Y.t.map(v => `<line x1="${x0}" x2="${x1}" y1="${Y.at(v)}" y2="${Y.at(v)}"${v === 0 ? ' class="z"' : ''}/><text x="${x0 - 7}" y="${Y.at(v) + 4}" text-anchor="end">${short(ky, v)}</text>`).join('')}${X.t.map(v => `<text x="${X.at(v)}" y="${H - 9}" text-anchor="middle">${short(kx, v)}</text>`).join('')}
${P.filter(p => !p.on).map(c).join('')}${[...dots].sort((a, b) => b.s - a.s).map(c).join('')}<circle id="hot" r="0"/>${names.join('')}${ph ? '' : `<text x="${(x0 + x1) / 2}" y="15" text-anchor="middle">점 하나가 회사 하나, 클수록 큰 회사${box ? '. 색칠한 곳이 고른 범위' : ''}. 가장자리 점은 더 멀리 있음</text>`}<text class="ax" x="${ph ? 14 : 18}" y="15">↑ ${esc(ny)}</text><text class="ax" x="${x1}" y="15" text-anchor="end">${esc(nx)} →</text></svg><a id="tip" hidden></a></div>`;
  }
  const near = e => { const b = $('.map svg').getBoundingClientRect(), x = e.clientX - b.left, y = e.clientY - b.top; let m = null, d = 24; for (const p of dots) { const q = Math.hypot(p.x - x, p.y - y); if (q < d) { d = q; m = p } } return m };
  function tip(p) {
    const t = $('#tip'), h = $('#hot'); hot = p; if (!t) return; if (!p) { t.hidden = true; h.setAttribute('r', 0); return } const ks = axes();
    h.setAttribute('cx', p.x); h.setAttribute('cy', p.y); h.setAttribute('r', p.s + 3); t.href = './#' + p.r.t; t.innerHTML = `<b>${esc(p.r.n)}</b>${ks.map(k => `${esc(ALL.get(k)[1])} ${ALL.get(k)[2](p.r[k])}`).join('<br>')}<u>${p.r.card ? '카드 보기' : cards ? '카드 없음, 회사 보기' : '회사 보기'}</u>`; t.hidden = false;
    const w = t.offsetWidth, W = $('.map').clientWidth, hh = t.offsetHeight; t.style.left = Math.max(8, Math.min(W - w - 8, p.x > W / 2 ? p.x - w - 14 : p.x + 14)) + 'px'; t.style.top = Math.max(4, Math.min($('.map').clientHeight - hh - 4, p.y - hh / 2)) + 'px';
  }
  addEventListener('pointermove', e => { if (e.pointerType === 'mouse' && e.target.closest?.('.map svg')) { const p = near(e); if (p !== hot) tip(p) } });
  const line = r => { if (!r.yr) return '<td class="yr no">짧음</td>'; const v = [...r.yr].map(c => c.charCodeAt(0) - 48); return `<td class="yr"><svg width="92" height="32" aria-hidden="true"><polyline class="${v[51] >= v[0] ? 'u' : 'd'}" points="${v.map((y, i) => `${(2 + i * 88 / 51).toFixed(1)},${(29 - y * .65).toFixed(1)}`).join(' ')}"/></svg></td>` };
  function out() {
    const L = sift(on), C = cols(), A = active(), c = cur();
    if (sort[0] === 'new' && !news(c).length) sort = ['cap', -1];
    if (sort[0] !== 'n' && sort[0] !== 'new' && !C.includes(sort[0]) && sort[0] !== 'cap') sort = ['cap', -1];
    const fresh = new Set(news(c)), big = (a, b) => (b.cap || 0) - (a.cap || 0), N = L.filter(r => fresh.has(r.t)).sort(big);
    // 아무것도 고르지 않았을 때는 묶음마다 새로 든 가장 큰 회사를 하나씩 먼저 보인다
    const first = A.some(k => k !== 'card') || !D.new ? null : S.map(b => [b, news(b).map(t => by.get(t)).filter(Boolean).sort(big)[0]]).filter(z => z[1]).sort((a, b) => big(a[1], b[1])).slice(0, innerWidth <= 1250 && innerWidth > 1000 ? 4 : 6), than = D.new ? md(D.new.from) + '보다 ' : '';
    const [k, d] = sort; L.sort((a, b) => k === 'new' ? fresh.has(b.t) - fresh.has(a.t) || big(a, b) : k === 'n' ? d * a.n.localeCompare(b.n, 'ko') : a[k] == null ? 1 : b[k] == null ? -1 : d * (a[k] - b[k]));
    const rest = A.filter(a => !['sec', 'ind', 'ix', 'pat'].includes(a)), blank = rest.length ? R.filter(r => rest.some(a => r[a] == null) && A.every(a => r[a] == null && rest.includes(a) || pass(r, a, on[a]))).length : 0, thin = $('#out').clientWidth < 700, ph = innerWidth <= 600, only = cards && !on.card ? L.filter(r => r.card).length : 0;
    const less = L.length ? [] : A.map(k => [k, sift(on, k).length]).filter(z => z[1]).sort((a, b) => b[1] - a[1]).slice(0, 4);
    const cell = (r, k) => { const v = r[k]; if (v == null) return `<td class="no">${k === 'pe' && r.loss ? '적자' : '자료 없음'}</td>`; const s = ['chg', 'm1', 'm3', 'y1', 'rs3', 'd50', 'd200', 'sq', 's3', 'eq1', 'eg', 'e90', 'omd', 'ngd', 'ngr', 'nxd', 'tgt', 'er1'].includes(k) ? v > 0 ? 'up' : v < 0 ? 'dn' : '' : ''; return `<td class="${s}">${ALL.get(k)[2](v)}${k === 'ngd' ? `<small>${r.ngk === 'om' ? '영업' : '총이익'} ${pc(r.ng)}</small>` : k === 'nxd' ? `<small>${pc(r.nx)}</small>` : ''}</td>` };
    $('#out').innerHTML = `<div class="sum"><h2>${L.length}곳</h2><div class="on">${only ? `<button type="button" id="only" data-k="card" data-v="[1,1]">카드 있는 곳만<i>${only}</i></button>` : ''}${[...A].sort((a, b) => (b === 'card') - (a === 'card')).map(k => `<button type="button" data-off="${k}" aria-label="${esc(label(k, on[k]))} 빼기">${esc(label(k, on[k]))}<i aria-hidden="true">빼기</i></button>`).join('') || '<span>아직 고른 조건이 없습니다. 위의 묶음이나 조건을 누르세요.</span>'}</div><div class="do"><button type="button" id="edit">조건${A.length ? ` ${A.length}개` : ''} 고치기</button>${A.length ? `${c || saved.some(s => same(s.on, on)) ? '' : '<button type="button" id="save">저장</button>'}<button type="button" id="clear">모두 지우기</button>` : ''}</div></div>
${map(L)}${N.length ? `<p class="nu"><b>${than}새로 든 곳 ${N.length}</b>${N.slice(0, 6).map(r => `<a href="./#${esc(r.t)}">${esc(r.n)}</a>`).join('')}${N.length > 6 ? `<button type="button" data-sort="new">표에서 ${N.length}곳 먼저 보기</button>` : ''}</p>` : first ? `<p class="nu">${first.length ? `<b>${than}새로 든 곳</b>${first.map(([b, r]) => `<a href="./#${esc(r.t)}">${esc(r.n)}<small>${esc(b.name)}</small></a>`).join('')}` : `<span>${than}새로 든 회사가 없습니다.</span>`}</p>` : ''}${c ? `<p class="past">${on.card && D.past?.by?.[c.id] ? '묶음 전체로 보면 ' : ''}${past(c)}</p>` : ''}<div class="tb"><table><thead><tr><th><button type="button" data-sort="n">회사</button></th>${thin ? '' : '<th class="yr">1년 주가</th>'}${C.map(k => `<th aria-sort="${sort[0] === k ? sort[1] < 0 ? 'descending' : 'ascending' : 'none'}"><button type="button" data-sort="${k}">${esc(ALL.get(k)[1])}${sort[0] === k ? `<i>${sort[1] < 0 ? '큰 것부터' : '작은 것부터'}</i>` : ''}</button></th>`).join('')}</tr></thead>
<tbody>${L.map(r => `<tr data-t="${esc(r.t)}"><th scope="row"><a href="./#${esc(r.t)}"><b>${esc(r.n)}</b><small>${r.card ? '<u>카드</u>' : ''}${fresh.has(r.t) ? '<em>새로</em>' : ''}${esc(r.t)}${ph && r.card ? '' : r.ind ? ` ${esc(r.ind)}` : r.sec ? ` ${esc(r.sec)}` : ''}</small></a></th>${thin ? '' : line(r)}${C.map(k => cell(r, k)).join('')}</tr>`).join('')}</tbody></table>${L.length ? '' : `<div class="none"><p>이 조건에 모두 맞는 회사가 없습니다. ${less.length ? '아래에서 하나를 빼면 나옵니다.' : '조건을 둘 넘게 빼야 나옵니다.'}</p>${less.map(([k, n]) => `<button type="button" data-off="${k}">${esc(label(k, on[k]))} 빼기<b>${n}곳</b></button>`).join('')}</div>`}</div>
<p class="foot">여기서는 후보만 추립니다. 사고파는 판단은 ${cards ? '<u>카드</u>가 붙은 회사를 눌러 나오는' : '「지금 사?」의 회사별'} 카드에서 합니다.${blank ? ` 자료가 없어 못 따진 회사 ${blank}곳.` : ''} <button type="button" id="how">더 읽기</button></p>`;
    $('#see').textContent = `${L.length}곳 보기`;
  }
  const draw = () => { write(); sets(); cond(); out() };
  function help(k) {
    const d = $('#help'), f = ALL.get(k);
    d.innerHTML = k ? `<h2>${esc(f[1])}</h2><p>${esc(f[3])}</p><p>${k === 'si' && D.si ? md(D.si) + ' 기준. ' : ''}못 찾은 값은 0으로 적지 않고 비웁니다. 값이 있는 회사는 ${R.filter(r => r[k] != null).length}곳입니다.</p><button type="button" id="shut">닫기</button>` : `<h2>이 표를 읽는 법</h2>
<p>미국 회사 ${R.length}곳을 하루에 한 번 셈해 둔 표입니다. 주가는 미국 ${md(D.asof)} 종가입니다.</p>
${cards ? `<p><b>매매 카드</b>는 얼마에 사고 언제 팔지를 적은 회사별 카드입니다. 지금 ${R.filter(r => r.card).length}곳에 있고 ${R.filter(r => !r.card).length}곳에는 없습니다. 없는 곳은 확인된 조건이 없거나, 최근 약해졌거나, 아직 시험하지 않은 회사입니다. 조건에 걸렸다고 사거나 팔지 않습니다.</p>\n` : ''}<p><b>이익과 빚</b>은 회사가 SEC에 낸 분기, 한 해 보고서에서 옵니다. 최근 네 분기를 더한 값이 기본이고, 새 보고서가 나오면 바뀝니다. 은행과 보험은 유동비율, 부채비율, 영업이익률이 뜻이 없어 비웁니다. 분기 보고서를 내지 않는 해외 회사도 비웁니다.</p>
<p><b>예상</b>은 증권사들의 평균이고, 다음 분기 이익률은 회사가 직접 말한 것만 씁니다.</p>
<p><b>점 그림</b>은 고른 조건 둘을 세로와 가로로 놓고 회사를 하나씩 찍은 것입니다. 가장자리에 붙은 점은 그보다 더 멀리 있는 회사입니다.</p>
${D.si ? `<p><b>공매도</b>는 ${md(D.si)} 기준이고 출처는 FINRA입니다. 한 달에 두 번 바뀝니다.</p>\n` : ''}${D.new ? `<p><b>새로 든 곳</b>은 ${md(D.new.from)} 종가로는 묶음에 안 들었다가 ${md(D.asof)} 종가로 든 회사입니다. 없던 자료가 채워져 든 회사는 빼고 셉니다.</p>\n` : ''}<p><b>묶음의 성적</b>은 2019년부터 한 달마다, 그날 알 수 있던 숫자로만 골라 석 달 뒤를 같은 섹터의 중간 회사와 견준 것입니다. 50%면 아무나 고른 것과 같습니다. 지금 남아 있는 회사만 세어 사라진 회사는 빠졌습니다.</p><button type="button" id="shut">닫기</button>`;
    d.showModal();
  }
  addEventListener('click', e => {
    if (e.target.closest('.map svg')) { const p = near(e); if (p && p === hot) location.href = './#' + p.r.t; else tip(p); return }
    const b = e.target.closest('button,[data-h],tr[data-t]'); if (e.target.id === 'help') return $('#help').close(); if (!b || e.target.closest('a')) return; const s = b.dataset;
    if (s.set) { const q = setOf(S.find(x => x.id === s.set)); on = cur()?.id === s.set ? keep() : { ...q, ...keep() }; sort = ['cap', -1]; const f = Object.keys(q)[0]; if (f) tab = Object.keys(F).find(g => F[g].some(a => a[0] === f)) || tab; draw(); $('#out .tb').scrollTop = 0 }
    else if (s.my) { on = { ...saved[s.my].on }; draw() }
    else if (s.del) { saved.splice(s.del, 1); store(); sets(); out() }
    else if (s.h) help(s.h);
    else if (s.tab) { tab = s.tab; cond(); $('.groups').scrollTop = 0 }
    else if (s.k) { const v = JSON.parse(s.v); if (s.k === 'sec') { const a = on.sec || [], n = a.includes(v) ? a.filter(z => z !== v) : [...a, v]; if (n.length) on.sec = n; else delete on.sec } else if (same(on[s.k], v)) delete on[s.k]; else on[s.k] = v; draw() }
    else if (s.off) { delete on[s.off]; draw() }
    else if (s.sort) { sort = sort[0] === s.sort ? [s.sort, -sort[1]] : [s.sort, ['n', 'pe', 'fpe', 'peg', 'ps', 'pb', 'de', 'left'].includes(s.sort) ? 1 : -1]; out() }
    else if (b.id === 'clear') { on = {}; draw() }
    else if (b.id === 'save') { const A = active(); saved.push({ name: A.slice(0, 2).map(k => label(k, on[k])).join(', ') + (A.length > 2 ? ` 외 ${A.length - 2}` : ''), on: { ...on } }); store(); sets(); out() }
    else if (b.id === 'edit') document.body.classList.add('sheet'); else if (b.id === 'see') { document.body.classList.remove('sheet'); out() }
    else if (b.id === 'how') help(); else if (b.id === 'shut') $('#help').close();
    else if (s.t) location.href = './#' + s.t;
  });
  const store = () => { try { localStorage.setItem(KEY, JSON.stringify(saved)) } catch { } };
  addEventListener('change', e => { if (e.target.dataset.k === 'ind') { if (e.target.value) on.ind = [e.target.value]; else delete on.ind; draw() } });
  addEventListener('keydown', e => { if (e.key === 'Enter' && e.target.dataset?.h) help(e.target.dataset.h) });
  addEventListener('hashchange', () => { if (!D) return; read(); draw() });
  let t, W = innerWidth; addEventListener('resize', () => { clearTimeout(t); t = setTimeout(() => { if (innerWidth !== W) { W = innerWidth; out() } }, 120) });
  const J = u => fetch(u, { cache: 'no-cache' }).then(r => { if (!r.ok) throw 0; return r.json() });
  // 카드 이름을 못 받으면 카드 표시 없이 그대로 나온다. 늦게 오면 표부터 보이고 그때 붙인다
  const plan = J('/api/radar/plan').catch(() => null), wait = Promise.race([plan, new Promise(r => setTimeout(r, 300, null))]);
  const take = p => { const L = p?.list?.filter(x => x.show).map(x => x.t); if (cards || !L?.length) return false; cards = new Set(L);     // 「지금 사?」가 값을 보여도 된다고 한 회사(show)만. 표시가 아직 없으면 딱지 없이
    R.forEach(r => r.card = cards.has(r.t) ? 1 : 0); return true };
  // 석스님만 본다(1/1 17:01). 비밀번호를 연 기기에만 서버가 표를 준다
  const go = async () => {
    let q; try { q = await fetch('/api/radar/screen', { cache: 'no-store' }) } catch { return door.at(navigator.onLine === false ? 'net' : 'busy') }
    if (q.status === 401) return door.at('lock'); if (!q.ok) return door.at('busy');
    const { d, s } = await q.json(), p = await wait; $('#gate').hidden = true;
    D = d; R = d.rows.map(r => Object.fromEntries(d.cols.map((c, i) => [c, r[i]]))); by = new Map(R.map(r => [r.t, r])); take(p); S = s.sets.filter(b => sift(setOf(b)).length);
    $('#asof').textContent = `미국 ${md(d.asof)} 종가`; try { if (!location.hash) history.replaceState(null, '', '#' + (sessionStorage.getItem(LAST) || '')) } catch { } read(); draw();
    plan.then(p => { if (take(p)) draw(); else if (!cards && on.card) { delete on.card; draw() } });
  };
  const HOW = $('#say').textContent, run = () => go().catch(() => { $('#gate').hidden = true; $('#out').innerHTML = '<p class="load">자료를 받지 못했습니다. 잠시 뒤 다시 열어 주세요.</p>' });
  const door = SeoksDoor.keep({ open: run, paint(s, say, busy) { $('#gate').hidden = false; $('#gate').classList.toggle('busy', !!busy); $('#pw').required = !busy; if (busy) $('#say').innerHTML = busy; else $('#say').textContent = HOW; $('#go').textContent = busy ? '지금 다시 열기' : '열기'; $('#msg').textContent = say } });
  $('#gate').addEventListener('submit', async e => { e.preventDefault(); $('#go').disabled = true; await door.push($('#pw').value); $('#go').disabled = false });
  run();
})();
