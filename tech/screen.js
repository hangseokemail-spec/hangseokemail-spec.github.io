/* 조건으로 고르기 「모이는 지도」. 회사 하나가 공 하나다. 고르지 않으면 섹터끼리, 고르면 남은 회사가 가운데로 모이고 빠진 회사는 바닥에 쌓인다.
   셈은 screen.py가 끝낸 표 한 장(비공개 장부, 연 기기에만 /api/radar/screen)이고 여기서는 거르고 자리만 잡는다. AI를 부르지 않는다.
   이 화면의 몫은 후보를 추리는 데까지다. 사고파는 판단은 「지금 사?」의 회사별 카드에서만 한다(석스님 1/1). 공을 누르면 그 카드로 간다.
   고른 조건과 연 회사는 주소(#sq=15~&pe=0~20&at=PCAR)에 남아 카드에서 뒤로 오면 그대로 있다 */
(() => {
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)], esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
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
  const ALL = new Map(Object.values(F).flat().map(f => [f[0], f]));
  ALL.set('omq', ['omq', '이번 분기 영업이익률', pc, '최근 분기 하나의 영업이익률입니다.', [[15, null, '15% 위'], [5, null, '5% 위']]]);
  ALL.set('loss', ['loss', '이익', v => v ? '적자' : '흑자', '최근 네 분기를 더한 이익입니다.', [[null, 0, '흑자'], [1, null, '적자']]]);
  for (const [k, n] of [['chg', '하루 주가'], ['m1', '한 달 주가'], ['m3', '석 달 주가'], ['y1', '1년 주가']]) ALL.get(k)[1] = n;
  const KEY = 'seoks.screen.saved', LAST = 'seoks.screen.last', MANY = ['sec', 'ind'], YES = ['card', 'us', 'turn', 'loss', 'netc'], DOCK = ['sec', 'cap', 'sq', 'om', 'pe', 'hip', 'dy', 'left', 'card'];
  const SIGNED = new Set(['chg', 'm1', 'm3', 'y1', 'rs3', 'd50', 'd200', 'sq', 's3', 'eq1', 'eg', 'e90', 'omd', 'ngd', 'ngr', 'nxd', 'tgt', 'er1']);
  let D, R = [], S = [], by = new Map, cards = null;
  let wideWas = 0, on = {}, per = 'y1', open = null, cur = null, W = 0, H = 0, P = [], tags = [], fresh = new Set, hot = null, saved = [], t0 = 0, raf = 0, still = matchMedia('(prefers-reduced-motion:reduce)').matches;

  try { saved = JSON.parse(localStorage.getItem(KEY)) || [] } catch { }

  // 거르기. 값이 없는 회사는 그 조건에서 빠진다
  const same = (a, b) => JSON.stringify(a) === JSON.stringify(b), have = k => k !== 'card' || cards;
  const pass = (r, k, v) => k === 'card' && !cards ? true : MANY.includes(k) ? v.includes(r[k]) : k === 'ix' ? !!r[v[0]] : r[k] != null && (v[0] == null || r[k] >= v[0]) && (v[1] == null || r[k] <= v[1]);
  const sift = (o, skip) => { const E = Object.entries(o).filter(e => e[0] !== skip); return R.filter(r => E.every(([k, v]) => pass(r, k, v))) };
  const setOf = b => Object.fromEntries(b.f.map(([k, lo, hi]) => [k, [lo, hi]])), keep = () => on.card ? { card: on.card } : {};     // 「매매 카드 있음」은 묶음을 바꿔도 남는다
  const curSet = () => S.find(b => same(Object.entries({ ...setOf(b), ...keep() }).sort(), Object.entries(on).sort()));
  const news = b => (D.new?.by?.[b?.id] || []).filter(t => by.has(t) && (!on.card || pass(by.get(t), 'card', on.card)));
  const show = (k, v) => v == null ? '자료 없음' : ALL.get(k)[2] ? ALL.get(k)[2](v) : v;
  const word = (k, v) => { const f = ALL.get(k), w = f[2]; if (MANY.includes(k)) return v.join(', '); if (k === 'ix') return f[4].find(o => o[0] === v[0])[2]; if (YES.includes(k)) return w(v[0] ?? v[1]); const o = f[4].find(o => o[0] === v[0] && o[1] === v[1]); return o ? o[2] : v[0] != null && v[1] != null ? `${w(v[0])}~${w(v[1])}` : v[0] != null ? w(v[0]) + ' 위' : w(v[1]) + ' 아래' };
  const label = (k, v) => (MANY.includes(k) || k === 'ix' ? '' : ALL.get(k)[1] + ' ') + word(k, v), tone = (k, v) => SIGNED.has(k) && v ? v > 0 ? 'up' : 'dn' : '';
  const isOn = (k, o) => !!on[k] && (k === 'ix' ? on[k][0] === o[0] : YES.includes(k) ? (on[k][0] ?? on[k][1]) === (o[0] ?? o[1]) : same(on[k], [o[0], o[1]])), val = (k, o) => k === 'ix' ? [o[0]] : [o[0], o[1]];
  const rank = (r, k) => { const v = R.map(x => x[k]).filter(x => x != null); return v.filter(x => x < r[k]).length / Math.max(1, v.length - 1) };
  const write = () => { const q = Object.entries(on).map(([k, v]) => k + '=' + encodeURIComponent(MANY.includes(k) ? v.join('|') : k === 'ix' ? v[0] : `${v[0] ?? ''}~${v[1] ?? ''}`)), a = [...q, ...(cur ? ['at=' + encodeURIComponent(cur.t)] : []), ...(per !== 'y1' ? ['per=' + per] : [])].join('&'); history.replaceState(null, '', a ? '#' + a : location.pathname); try { sessionStorage.setItem(LAST, a) } catch { } };
  const read = () => { on = {}; cur = null; per = 'y1'; for (const p of location.hash.slice(1).split('&')) { const i = p.indexOf('='), k = p.slice(0, i); let v; try { v = decodeURIComponent(p.slice(i + 1)) } catch { continue } if (k === 'at') cur = by.get(v) || null; else if (k === 'per') { if (['chg', 'm3'].includes(v)) per = v } else if (MANY.includes(k)) on[k] = v.split('|'); else if (k === 'ix') { if (ALL.get(k)[4].some(o => o[0] === v)) on[k] = [v] } else if (ALL.has(k) && v.includes('~')) on[k] = v.split('~').map(a => a === '' || isNaN(a) ? null : +a) } };

  const cv = $('#c'), g = cv.getContext('2d'), font = '"Pretendard Variable",Pretendard,sans-serif', phone = () => innerWidth <= 700;
  const mix = (a, b, t) => 'rgb(' + a.map((v, i) => Math.round(v + (b[i] - v) * t)) + ')', UP = [[255, 219, 214], [224, 37, 27]], DN = [[212, 225, 252], [26, 85, 216]], FULL = { chg: 3, m3: 22, y1: 38 };
  const heat = r => { const v = r[per]; if (v == null) return ['#e2e2e6', '#0d0d10']; const t = Math.min(1, Math.abs(v) / FULL[per]), c = v >= 0 ? UP : DN; return [mix(c[0], c[1], t), t > .62 ? '#fff' : '#0d0d10'] };
  const min = (a, f) => Math.min(...a.map(f)), max = (a, f) => Math.max(...a.map(f));

  // 자리 잡기. 같은 조건과 크기의 자리는 기억해 두고 다시 셈하지 않는다
  const memo = new Map;
  function cluster(box, ph) {
    const pos = new Map, T = [], G = new Map; for (const r of R) if (r.sec) G.has(r.sec) ? G.get(r.sec).push(r) : G.set(r.sec, [r]);
    const L = [...G].map(([s, a]) => { const q = a.map(r => { const rr = Math.pow(r.cap || 8, .42); return { rr, r: rr + .35, co: r } }); d3.packSiblings(q.sort((a, b) => b.r - a.r)); const e = d3.packEnclose(q); return { s, q, R: e.r, ex: e.x, ey: e.y } });
    const as = (box.w / box.h) ** 1.5, lab = ph ? 5 : 4; L.forEach((o, i) => { o.x = Math.cos(i * 2.4) * 20 * i; o.y = Math.sin(i * 2.4) * 12 * i });
    const sim = d3.forceSimulation(L).force('x', d3.forceX(0).strength(.05 / as)).force('y', d3.forceY(0).strength(.05 * as)).force('c', d3.forceCollide(o => o.R + lab).iterations(6)).stop(); for (let i = 0; i < 320; i++) sim.tick();
    const x0 = min(L, o => o.x - o.R), x1 = max(L, o => o.x + o.R), y0 = min(L, o => o.y - o.R), y1 = max(L, o => o.y + o.R + lab), k = Math.min(box.w / (x1 - x0), box.h / (y1 - y0)), fx = Math.min(1.16, box.w / ((x1 - x0) * k)), fy = Math.min(1.16, box.h / ((y1 - y0) * k));
    L.forEach(o => { const cx = box.x + box.w / 2 + (o.x - (x0 + x1) / 2) * k * fx, cy = box.y + box.h / 2 + (o.y - (y0 + y1) / 2) * k * fy; o.q.forEach(b => pos.set(b.co, [cx + (b.x - o.ex) * k, cy + (b.y - o.ey) * k, b.rr * k])); T.push({ s: o.s, x: cx, y: cy + o.R * k + (ph ? 9 : 13) }) });
    return [pos, T];
  }
  function gather(L, box, ph) {
    const pos = new Map, pw = L.length < 14 || ph ? .2 : L.length < 60 ? .3 : .36, raw = L.map(r => Math.pow(r.cap || 8, pw)), sum = raw.reduce((s, v) => s + v * v, 0) * Math.PI, k = Math.min(Math.sqrt(box.w * box.h * (L.length < 4 ? .4 : .62) / sum), Math.min(box.w, box.h) * .25 / Math.max(...raw)), as = box.w / box.h;
    // 눌러 모으는 세기를 바꿔 보고 화면을 가장 크게 채우는 모양을 쓴다. 회사가 많으면 모양이 거의 같아 한 번만 셈한다. 처음 자리를 다 모인 모양에 가깝게 두어 셈을 줄였다(휴대폰에서 누르고 기다리지 않게)
    let best = null; for (const u of L.length > 60 ? [1.2] : [.8, 1.1, 1.4, 1.7]) {
      let a = 0; const n = L.length > 60 ? 60 : 70, M = L.map((r, i) => { const R = raw[i] * k, q = Math.sqrt((a + (R + 1.2) ** 2 / 2) / .75); a += (R + 1.2) ** 2; return { r, R, x: Math.cos(i * 2.4) * q * Math.sqrt(as), y: Math.sin(i * 2.4) * q / Math.sqrt(as) } }), sim = d3.forceSimulation(M).alphaDecay(1 - Math.pow(.001, 1 / n)).force('x', d3.forceX(0).strength(.06 / as ** u)).force('y', d3.forceY(0).strength(.06 * as ** u)).force('c', d3.forceCollide(o => o.R + 2.5).iterations(3)).stop(); for (let i = 0; i < n; i++) sim.tick();
      const x0 = min(M, o => o.x - o.R), x1 = max(M, o => o.x + o.R), y0 = min(M, o => o.y - o.R), y1 = max(M, o => o.y + o.R), z = Math.min(box.w / (x1 - x0), box.h / (y1 - y0), L.length < 14 ? 1.1 : 1.35); if (!best || z > best.z) best = { M, x0, x1, y0, y1, z };
    }
    const { x0, x1, y0, y1, z } = best; best.M.forEach(o => pos.set(o.r, [box.x + box.w / 2 + (o.x - (x0 + x1) / 2) * z, box.y + box.h / 2 + (o.y - (y0 + y1) / 2) * z, o.R * z]));
    return [pos, []];
  }
  function place() {
    size();
    const L = sift(on), yes = new Set(L), free = !Object.keys(on).length, ph = phone(), pad = ph ? 10 : 22, side = cur && !ph ? $('#co').offsetWidth : 0, fw = W - side, out = free ? [] : R.filter(r => !yes.has(r)), grain = ph ? 2.5 : Math.max(5, W / 330), cols = Math.floor(fw / (grain * 2)), deep = free ? 0 : Math.ceil(out.length / cols) + 2;
    const top = ph ? 104 : 20, box = { x: pad, y: top, w: fw - pad * 2, h: H - top - pad - deep * grain * 2 - (free && ph ? 12 : 0) }, key = [free, fw, H, L.map(r => r.t)].join();
    if (!memo.has(key)) { if (memo.size > 40) memo.clear(); memo.set(key, free ? cluster(box, ph) : L.length ? gather(L, box, ph) : [new Map, []]) }
    const [at, T] = memo.get(key), pos = new Map(at), was = new Map(P.map(p => [p.r, p])); tags = T;
    if (!free) { const h = new Array(cols).fill(0), ok = (c, d) => c >= 0 && c < cols && h[c] < deep - (d % 3 === 1); for (const r of out) { const q = was.get(r), c0 = Math.max(0, Math.min(cols - 1, Math.floor((q ? q.x * (wideWas ? fw / wideWas : 1) : Math.random() * fw) / (grain * 2)))); let c = c0; for (let d = 0; d < cols; d++) { if (ok(c0 - d, d)) { c = c0 - d; break } if (ok(c0 + d, d)) { c = c0 + d; break } } pos.set(r, [(c + .5) * grain * 2, H - (h[c]++ + .5) * grain * 2, grain * .86, 1]) } }
    wideWas = fw; P = R.filter(r => pos.has(r)).map(r => { const [x, y, s, sand] = pos.get(r), o = was.get(r) || { x: W / 2, y: H / 2, s: 0 }, p = { r, x: o.x, y: o.y, s: o.s, a: [o.x, o.y, o.s], b: [x, y, s], sand: !!sand, d: sand ? Math.random() * 160 : 0 }; return paintOf(p) }).sort((a, b) => b.sand - a.sand);
    t0 = performance.now(); cancelAnimationFrame(raf); frame(t0);
  }
  const ease = t => 1 - Math.pow(1 - t, 3), drop = t => t < .72 ? (t / .72) ** 2 : 1 - .05 * Math.sin((t - .72) / .28 * Math.PI);
  function frame(now) {
    cancelAnimationFrame(raf); let run = false; g.clearRect(0, 0, W, H);
    for (const p of P) { const t = still ? 1 : Math.max(0, Math.min(1, (now - t0 - p.d) / 620)); if (t < 1) run = true; const e = ease(t), f = p.sand ? drop(t) : e; p.x = p.a[0] + (p.b[0] - p.a[0]) * e; p.y = p.a[1] + (p.b[1] - p.a[1]) * f; p.s = p.a[2] + (p.b[2] - p.a[2]) * Math.min(1, e * (p.sand ? 1.5 : 1)); ball(p) }
    if (!run) { g.fillStyle = '#0d0d10'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.font = `750 ${phone() ? 13 : Math.max(15, W / 105)}px ${font}`; g.lineWidth = 5; g.lineJoin = 'round'; g.strokeStyle = '#fff'; for (const t of tags) { g.strokeText(t.s, t.x, t.y); g.fillText(t.s, t.x, t.y) } }
    if (run) raf = requestAnimationFrame(frame);
  }
  // 공에 적을 글의 크기와 자리는 다 모인 뒤의 크기로 한 번만 재고, 움직이는 동안에는 늘이고 줄이기만 한다(휴대폰에서 끊기지 않게)
  const wide = (f, q) => { g.font = f; return g.measureText(q).width };
  function split(r, s) {
    const n = r.n; if (phone() && s < 34 && /^[가-힣]{5,}$/.test(n)) return [n.slice(0, Math.ceil(n.length / 2)), n.slice(Math.ceil(n.length / 2))];
    if (n.length > 5 && n.includes(' ')) { const i = n.indexOf(' ', n.length / 3 | 0) + 1 || n.length; return [n.slice(0, i), n.slice(i)].filter(Boolean) } return [n];
  }
  function paintOf(p) {
    const { r, sand } = p, s = p.b[2]; [p.fill, p.ink] = sand ? ['#cfcfd6'] : heat(r); p.T = []; if (sand || s < 13) return p;
    const line = s > 58 && r.yr, words = split(r, s).map(q => q.trim()); let z = Math.min(Math.max(s * (line ? .34 : .44), phone() ? 11.5 : 0), phone() ? 30 : 46); const m = Math.max(...words.map(q => wide(`800 ${z}px ${font}`, q))); z = Math.min(z, z * s * 1.66 * (words.length > 1 ? .9 : .97) / m); if (z < (phone() ? 11 : 10.5)) return p;
    const A = Object.keys(on).filter(k => ![...MANY, ...YES, 'ix', per].includes(k) && r[k] != null).slice(0, 2), num = s > 24, lh = z * 1.08, tot = words.length * lh + (num ? Math.max(11, Math.min(z * .74, s * .26)) * 1.2 : 0) + (line ? s * .46 : 0) + (s > 92 && A.length ? s * .2 : 0); let z2 = Math.max(11, Math.min(z * .74, s * .26)), y = -tot / 2 + lh / 2 + (line ? s * .03 : 0);
    for (const q of words) { p.T.push([q, 800, z, y]); y += lh }
    if (num) { const q = r[per] == null ? '1년 안 됨' : sg(r[per]), k = Math.min(1, s * 1.72 / wide(`600 ${z2}px ${font}`, q)); p.T.push([q, 600, z2 * k, y + (z2 - lh) * .5 + 1]); y += z2 * 1.2 }
    if (line) { const y2 = y - lh / 2 + 3, h = s * .36; p.L = [s * 1.1, h, y2]; if (s > 92 && A.length) { const q = A.map(k => ALL.get(k)[1] + ' ' + show(k, r[k])).join(', '), Y = y2 + h + s * .15, room = 1.8 * Math.sqrt(Math.max(0, s * s - (Y + 8) ** 2)); let f = Math.min(21, s * .125); f = Math.min(f, f * room / wide(`650 ${f}px ${font}`, q)); if (f >= 11) p.T.push([q, 650, f, Y]) } }
    return p;
  }
  function ball(p) {
    const { r, x, y, s } = p; if (s < .4) return; g.beginPath(); g.arc(x, y, s, 0, 7); g.fillStyle = p.fill; g.fill(); if (p.sand) return;
    if (fresh.has(r.t)) { g.lineWidth = Math.min(10, Math.max(4, s * .09)); g.strokeStyle = '#ffd60a'; g.stroke() } if (r === cur || p === hot) { g.lineWidth = Math.min(10, Math.max(4, s * .07)); g.strokeStyle = '#0d0d10'; g.stroke() } if (!p.T.length || s < 11) return;
    const k = s / p.b[2]; g.fillStyle = p.ink; g.textAlign = 'center'; g.textBaseline = 'middle'; for (const [q, w, z, dy] of p.T) { g.font = `${w} ${(z * k).toFixed(1)}px ${font}`; g.fillText(q, x, y + dy * k) }
    if (p.L) { const [a, h, y2] = p.L, n = r.yr.length - 1; g.beginPath(); for (let i = 0; i <= n; i++) { const X = x + (i / n - .5) * a * k, Y = y + (y2 + (1 - (r.yr.charCodeAt(i) - 48) / 40) * h) * k; i ? g.lineTo(X, Y) : g.moveTo(X, Y) } g.lineWidth = Math.max(1.6, s / 42); g.lineJoin = 'round'; g.strokeStyle = p.ink; g.stroke() }
  }

  const hit = e => { const b = cv.getBoundingClientRect(), x = e.clientX - b.left, y = e.clientY - b.top; let m = null, d = phone() ? 12 : 5; for (const p of P) { const q = Math.hypot(p.x - x, p.y - y) - p.s; if (q < d) { d = q; m = p } } return m || tags.find(t => Math.abs(t.x - x) < 60 && Math.abs(t.y - y) < 20) };
  // 마우스는 올리면 이름이 뜨고 누르면 열린다. 손가락은 대면 이름이 손가락 위에 크게 뜨고, 그대로 밀어 옆 공으로 옮긴 뒤 떼면 열린다
  let finger = false;
  function tell(e) {
    const p = hit(e), t = $('#tip'), touch = e.pointerType !== 'mouse', old = hot; cv.style.cursor = p ? 'pointer' : ''; hot = touch && p?.r ? p : null; if (hot !== old) frame(performance.now());
    t.hidden = !p?.r; if (!p?.r) return; t.className = touch ? 'big' : ''; t.textContent = `${p.r.n} ${p.r[per] == null ? '' : sg(p.r[per])}`; const top = touch ? Math.min(p.y - p.s, e.clientY - cv.getBoundingClientRect().top - 34) : p.y - p.s;
    t.style.left = Math.min(W - t.offsetWidth - 6, Math.max(6, p.x - t.offsetWidth / 2)) + 'px'; t.style.top = Math.max(4, top - t.offsetHeight - 6) + 'px';
  }
  const hush = () => { $('#tip').hidden = true; finger = false; if (hot) { hot = null; frame(performance.now()) } };
  const choose = e => { const p = hit(e); hush(); if (p?.r) pick(p.r); else if (p?.s) { on.sec = [p.s]; draw() } else if (cur) pick(null) };
  cv.onpointerdown = e => { if (e.pointerType === 'mouse') return; finger = true; tell(e) };
  cv.onpointermove = e => { if (finger || e.pointerType === 'mouse') tell(e) };
  cv.onpointerup = e => { if (finger) choose(e) };
  cv.onpointerleave = cv.onpointercancel = hush;
  cv.onclick = e => { if (e.pointerType === 'mouse') choose(e) };
  const open1 = () => { $('#app').classList.toggle('co', !!cur); document.body.style.setProperty('--dk', $('#dock').offsetHeight + 'px'); co(); $$('#names button').forEach(b => b.setAttribute('aria-pressed', b.dataset.t === cur?.t)) };
  function pick(r) { const had = !!cur; cur = r; $('#tip').hidden = true; write(); open1(); if (had !== !!r && !phone()) place(); else frame(performance.now()) }
  // 이름판: 휴대폰은 늘, 아이패드는 서른 곳이 넘을 때 남은 회사 이름을 모두 적는다. 새로 든 회사가 먼저, 그다음은 큰 회사부터. 띄어쓰기 없는 긴 이름은 CUT 자리에서 두 줄로 나눈다
  const CUT = { 텍사스인스트루먼트: 3, 컨스텔레이션브랜즈: 6 }, cut = n => /^[가-힣]{7,}$/.test(n) ? n.slice(0, CUT[n] || n.length >> 1) + '<wbr>' + n.slice(CUT[n] || n.length >> 1) : esc(n);
  let listed = '';
  function names(L) {
    const e = $('#names'), key = L.map(r => r.t).join() + [...fresh]; e.hidden = !L.length || !Object.keys(on).length || !(phone() || innerWidth <= 1400 && L.length > 30); if (e.hidden) { e.innerHTML = listed = ''; return } const y = key === listed ? e.scrollTop : 0; listed = key;
    e.innerHTML = [...L].sort((a, b) => fresh.has(b.t) - fresh.has(a.t)).map(r => `<button type="button" data-t="${esc(r.t)}"${fresh.has(r.t) ? ' class="new"' : ''}><span>${cut(r.n)}</span><i class="${tone(per, r[per])}">${r[per] == null ? '1년 안 됨' : sg(r[per])}</i></button>`).join(''); e.scrollTop = y; $$('button', e).forEach(b => b.onclick = () => pick(by.get(b.dataset.t)));
  }
  $('#names').addEventListener('scroll', e => { try { sessionStorage.setItem(LAST + '.y', e.target.scrollTop) } catch { } });

  // 큰 그림: 1년 주가에 가장 높았던 날과 낮았던 날. 날마다의 값은 「지금 사?」가 쓰는 회사 자료를 그대로 읽는다
  const days = new Map, J = u => fetch(u, { cache: 'no-cache' }).then(r => { if (!r.ok) throw 0; return r.json() });
  function year(r, d, w, h) {
    const c = d.c, lo = Math.min(...c), hi = Math.max(...c), p = 30, X = i => 4 + i / (c.length - 1) * (w - 8), Y = v => p + (hi - v) / ((hi - lo) || 1) * (h - 2 * p), col = (r.y1 ?? 0) >= 0 ? '#e0251b' : '#1a55d8', line = c.map((v, i) => (i ? 'L' : 'M') + X(i).toFixed(1) + ' ' + Y(v).toFixed(1)).join('');
    const at = (v, dy, t) => { const i = c.indexOf(v), x = X(i), a = x < 110 ? 'start' : x > w - 110 ? 'end' : 'middle'; return `<circle cx="${x}" cy="${Y(v)}" r="4" fill="#0d0d10"/><text x="${a === 'start' ? 4 : a === 'end' ? w - 4 : x}" y="${Y(v) + dy}" text-anchor="${a}" fill="#5a5a62" font-size="14">${t} ${md(d.t[i])} ${usd(v)}</text>` };
    return `<path d="${line}L${w - 4} ${h}L4 ${h}Z" fill="${col}" opacity=".1"/><path d="${line}" fill="none" stroke="${col}" stroke-width="3" stroke-linejoin="round"/>${at(hi, -11, '가장 높던')}${at(lo, 21, '가장 낮던')}`;
  }
  function co() {
    const e = $('#co'), r = cur; e.hidden = !r; if (!r) return; const w = Math.round(e.clientWidth - parseFloat(getComputedStyle(e).paddingLeft) * 2), h = phone() ? Math.min(210, Math.round(innerHeight * .25)) : Math.round(w * .5), A = Object.keys(on).filter(k => ![...MANY, 'ix', 'card'].includes(k)), K = [...new Set([...A, 'sq', 'om', 'pe', 'hip', 'roic', 'de', 'dy'].filter(k => A.includes(k) || r[k] != null))].slice(0, phone() ? 5 : 7);
    e.innerHTML = `<button type="button" class="x" id="x">닫기</button><div><h2>${esc(r.n)}</h2><div class="p"><span>${esc(r.t)}</span><span>${esc(r.ind || r.sec)}</span></div></div><div class="p"><b>${usd(r.px)}</b><span class="${tone('chg', r.chg)}">하루 ${sg(r.chg)}</span>${r.y1 == null ? '' : `<span class="${tone('y1', r.y1)}">1년 ${sg(r.y1)}</span>`}</div><svg viewBox="0 0 ${w} ${h}" width="100%" style="aspect-ratio:${w}/${h}" role="img" aria-label="${esc(r.n)} 1년 주가"></svg>
<div class="m">${K.map(k => `<div class="${A.includes(k) ? 'hit' : ''}"><span>${esc(ALL.get(k)[1])}</span><u style="--a:${r[k] == null ? -999 : (rank(r, k) * 100).toFixed(1)}%"></u><b class="${tone(k, r[k])}">${k === 'pe' && r.loss ? '적자' : show(k, r[k])}</b></div>`).join('')}</div><p class="n">막대의 왼쪽 끝은 가장 작은 회사, 오른쪽 끝은 가장 큰 회사, 가운데 흰 금은 중간</p><a href="./#${encodeURIComponent(r.t)}"><span>${r.card ? '매매 카드 열기' : '차트 열기'}</span><span aria-hidden="true">→</span></a>`;
    $('#x').onclick = () => pick(null); if (!days.has(r.t)) days.set(r.t, J(`data/t/${encodeURIComponent(r.t)}.json`).then(o => o.d)); const v = $('svg', e); days.get(r.t).then(d => { if (v.isConnected && d.c.length > 1) v.innerHTML = year(r, d, w, h) }, () => { days.delete(r.t); if (v.isConnected) v.remove() });
  }

  function opts(k) {
    const f = ALL.get(k), L = sift(on, k); let O; if (MANY.includes(k)) { const m = new Map((on[k] || []).map(s => [s, 0])); L.forEach(r => r[k] && m.set(r[k], (m.get(r[k]) || 0) + 1)); O = [...m].sort((a, b) => b[1] - a[1]).map(([s, n]) => [s, n, (on[k] || []).includes(s)]) } else O = f[4].map(o => [o[2], L.filter(r => pass(r, k, val(k, o))).length, isOn(k, o)]);
    return [O, `<h2>${esc(f[1])}</h2>${f[3] ? `<p>${k === 'si' && D.si ? md(D.si) + ' 기준. ' : ''}${esc(f[3])}</p>` : ''}<div class="o">${O.map(([t, n, y], i) => `<button type="button" data-i="${i}" aria-pressed="${y}"${n || y ? '' : ' disabled'}>${esc(t)}<i>${n}</i></button>`).join('')}</div>`];
  }
  const store = at => { try { localStorage.setItem(KEY, JSON.stringify(saved)) } catch { } draw(); open = null; const y = $('#pop').scrollTop; pop('all', at); $('#pop').scrollTop = y };     // 저장한 조건은 이 기기에만 둔다
  const past = b => {
    const p = D.past?.by?.[b.id], y = D.past?.from?.slice(0, 4); if (!p) return b.nocount ? '이 묶음은 지난 자료가 쌓여 있지 않아 성적을 세지 못했습니다.' : '';
    return `${y}년부터 이 묶음에 걸린 ${p.n.toLocaleString()}번 가운데 ${Math.round(p.win)}%가 석 달 뒤 같은 섹터의 중간보다 나았습니다.` + (p.v === 'up' ? ' 아무 회사나 고른 것보다 나았지만, 이것만으로 사지는 않습니다.' : p.v === 'down' ? ' 아무 회사나 고른 것보다 못했습니다.' : p.v === 'few' ? ' 급하게 빠진 몇몇 시기에 몰려 있어 우연과 가르기 어렵습니다.' : ' 아무 회사나 고른 것과 다르지 않습니다.');
  };
  // 「모든 조건」 맨 위: 지난 성적, 자료가 없어 못 따진 회사, 조건 저장
  function note() {
    const A = Object.keys(on), c = curSet(), q = A.filter(k => !MANY.includes(k) && k !== 'ix'), blank = q.length ? R.filter(r => q.some(k => r[k] == null) && A.every(k => r[k] == null && q.includes(k) || pass(r, k, on[k]))).length : 0;
    const keepable = A.length && !c && !saved.some(s => same(s.on, on)); if (!c && !blank && !keepable && !saved.length) return '';     // 적을 것이 없으면 줄만 남기지 않는다
    return `<section class="note">${c || blank ? `<p>${c ? past(c) : ''}${blank ? ` 자료가 없어 못 따진 회사는 ${blank}곳입니다.` : ''}</p>` : ''}<div class="o">${keepable ? '<button type="button" data-save>이 조건 저장</button>' : ''}${saved.map((s, i) => `<button type="button" data-del="${i}">「${esc(s.name)}」 지우기</button>`).join('')}</div></section>`;
  }
  const flip = (k, o) => { if (isOn(k, o)) delete on[k]; else on[k] = val(k, o) };
  function pop(k, at) {
    const e = $('#pop'); if (open === k) k = null; open = k; dock(); e.hidden = !k; if (!k) return; e.style.bottom = innerHeight - $('#dock').getBoundingClientRect().top + 'px'; e.className = k === 'all' ? 'all' : ''; e.style.width = ''; e.scrollTop = 0;
    if (k === 'all') {
      const wide = innerWidth >= 1900; e.style.left = e.style.right = '0px';
      e.innerHTML = note() + Object.entries(F).map(([n, a]) => `<section><h2>${n}</h2>${a.filter(f => have(f[0])).map(f => wide && Array.isArray(f[4]) ? `<div class="w"><span>${esc(f[1])}</span>${f[4].map((o, i) => `<button type="button" data-q="${f[0]}" data-i="${i}" aria-pressed="${isOn(f[0], o)}">${esc(o[2])}</button>`).join('')}</div>` : `<button type="button" data-k="${f[0]}"><span>${esc(f[1])}</span>${on[f[0]] ? `<b>${esc(word(f[0], on[f[0]]))}</b>` : wide ? '<i style="font-style:normal;color:#b4b4bd">고르기</i>' : ''}</button>`).join('')}</section>`).join('');
      $$('[data-save]', e).forEach(b => b.onclick = () => { const A = Object.keys(on); saved.push({ name: A.slice(0, 2).map(k => label(k, on[k])).join(', ') + (A.length > 2 ? ` 외 ${A.length - 2}` : ''), on: { ...on } }); store(at) }); $$('[data-del]', e).forEach(b => b.onclick = () => { saved.splice(b.dataset.del, 1); store(at) });
      $$('[data-k]', e).forEach(b => b.onclick = () => { open = null; pop(b.dataset.k, at) }); $$('[data-q]', e).forEach(b => b.onclick = () => { flip(b.dataset.q, ALL.get(b.dataset.q)[4][b.dataset.i]); const y = e.scrollTop; draw(); open = null; pop('all', at); e.scrollTop = y }); return;
    }
    const [O, html] = opts(k), f = ALL.get(k); e.style.right = ''; e.innerHTML = html; if (!phone()) { const w = Math.min(620, innerWidth); e.style.width = w + 'px'; e.style.left = Math.max(0, Math.min(innerWidth - w, (at || $(`#dock [data-k="${k}"]`)?.getBoundingClientRect() || { left: 0 }).left)) + 'px' }
    $$('.o button', e).forEach(b => b.onclick = () => { if (Array.isArray(f[4])) { flip(k, f[4][b.dataset.i]); open = null; e.hidden = true; draw() } else { const s = O[b.dataset.i][0], a = on[k] || [], n = a.includes(s) ? a.filter(z => z !== s) : [...a, s], y = e.scrollTop; if (n.length) on[k] = n; else delete on[k]; draw(); open = null; pop(k, at); e.scrollTop = y } });
  }
  function dock() {
    const e = $('#dock'), x = e.scrollLeft, A = Object.keys(on).filter(have), K = [...A, ...DOCK.filter(k => have(k) && !A.includes(k))].slice(0, Math.max(DOCK.length, A.length));
    e.innerHTML = K.map(k => `<button type="button" data-k="${k}" aria-pressed="${!!on[k]}" aria-expanded="${open === k}"><small>${esc(ALL.get(k)[1])}</small>${on[k] ? esc(word(k, on[k])) : '모두'}</button>`).join('') + `<button type="button" class="all" data-k="all" aria-expanded="${open === 'all'}"><small>조건 ${Object.values(F).flat().filter(f => have(f[0])).length}가지</small>모든 조건</button>`; $$('button', e).forEach(b => b.onclick = () => pop(b.dataset.k, b.getBoundingClientRect())); e.scrollLeft = x;
  }
  function sets() {
    const c = curSet(), e = $('#sets'), x = e.scrollLeft; $$('button', e).forEach(b => b.remove());
    e.insertAdjacentHTML('beforeend', S.map(b => `<button type="button" data-s="${b.id}" aria-pressed="${b === c}"><span>${esc(b.name)}</span>${news(b).length ? `<em>새로 ${news(b).length}</em>` : ''}<i>${sift({ ...setOf(b), ...keep() }).length}</i></button>`).join('')); e.insertAdjacentHTML('beforeend', saved.map((s, i) => `<button type="button" data-my="${i}" aria-pressed="${same(s.on, on)}"><span>${esc(s.name)}</span><i>${sift(s.on).length}</i></button>`).join('')); e.scrollLeft = x; const y = $('[aria-pressed=true]', e), m = y && y.offsetLeft - $('#top').offsetWidth; if (y && phone() && (m < x || y.offsetLeft + y.offsetWidth > x + e.clientWidth)) e.scrollLeft = m;     // 고른 묶음은 늘 보이게
    $$('button', e).forEach(b => b.onclick = () => { if (b.dataset.my) { const s = saved[b.dataset.my].on; on = same(s, on) ? {} : { ...s }; open = null; $('#pop').hidden = true; return draw() } const s = S.find(x => x.id === b.dataset.s); on = curSet() === s ? keep() : { ...setOf(s), ...keep() }; open = null; $('#pop').hidden = true; draw() });
  }
  function draw() {
    const L = sift(on), c = curSet(), A = Object.keys(on); fresh = new Set(news(c)); if (cur && !L.includes(cur)) cur = null; write(); sets(); dock(); names(L); open1();
    $('#say').innerHTML = `<b>${L.length}곳</b><span>${A.length ? esc(c ? fresh.size ? `노란 테는 새로 든 ${fresh.size}곳` : c.name + ' 회사' : A.map(k => label(k, on[k])).join(', ')) : `공이 클수록 큰 회사, 빨강은 오른 회사${phone() ? '' : `<br>미국 ${md(D.asof)} 종가`}`}</span>`;
    $('#col').innerHTML = [['chg', '하루'], ['m3', '석 달'], ['y1', '1년']].map(([k, t]) => `<button type="button" data-p="${k}" aria-pressed="${per === k}">${t}</button>`).join('') + (phone() && !A.length ? `<small>미국 ${md(D.asof)} 종가</small>` : ''); $$('#col button').forEach(b => b.onclick = () => { per = b.dataset.p; draw() });
    $('#list').innerHTML = L.map(r => `<li><a tabindex="-1" href="./#${encodeURIComponent(r.t)}">${esc(r.n)}</a></li>`).join('');
    const n = $('#none'); n.hidden = !!L.length; if (!L.length) { n.innerHTML = '<span>모두 걸러졌습니다</span>' + A.map(k => [k, sift(on, k).length]).filter(a => a[1]).sort((a, b) => b[1] - a[1]).slice(0, 3).map(([k, v]) => `<button type="button" data-k="${k}">${esc(label(k, on[k]))} 빼면 ${v}곳</button>`).join(''); $$('button', n).forEach(b => b.onclick = () => { delete on[b.dataset.k]; draw() }) }
    place();
  }
  function size() { const b = $('#field').getBoundingClientRect(), d = Math.min(2, devicePixelRatio || 1); if (W === b.width && H === b.height && cv.width) return; W = b.width; H = b.height; cv.width = W * d; cv.height = H * d; g.setTransform(d, 0, 0, d, 0, 0) }
  addEventListener('pointerdown', e => { if (open && !e.target.closest('#pop,#dock')) { open = null; $('#pop').hidden = true; dock() } });
  addEventListener('keydown', e => { if (e.key === 'Escape') { if (open) { open = null; $('#pop').hidden = true; dock() } else if (cur) pick(null) } });
  addEventListener('hashchange', () => { if (D) { read(); draw() } });
  let w = innerWidth, h = innerHeight; addEventListener('resize', () => { if (D && (w !== innerWidth || Math.abs(h - innerHeight) > 90)) { w = innerWidth; h = innerHeight; draw() } });

  // 석스님만 본다(1/1 17:01). 비밀번호를 연 기기에만 서버가 표를 준다. 카드 이름을 못 받으면 카드 조건 없이 그대로 나온다
  const plan = J('/api/radar/plan').catch(() => null), wait = Promise.race([plan, new Promise(r => setTimeout(r, 300, null))]);
  const take = p => { const L = p?.list?.filter(x => x.show).map(x => x.t); if (cards || !L?.length) return false; cards = new Set(L); R.forEach(r => r.card = cards.has(r.t) ? 1 : 0); return true };     // 「지금 사?」가 값을 보여도 된다고 한 회사(show)만
  const go = async () => {
    let q; try { q = await fetch('/api/radar/screen', { cache: 'no-store' }) } catch { return door.at(navigator.onLine === false ? 'net' : 'busy') }
    if (q.status === 401) return door.at('lock'); if (!q.ok) return door.at('busy');
    const { d, s } = await q.json(), p = await wait; $('#gate').hidden = true; $('#app').hidden = false;
    D = d; R = d.rows.map(r => Object.fromEntries(d.cols.map((c, i) => [c, r[i]]))).sort((a, b) => (b.cap || 0) - (a.cap || 0)); by = new Map(R.map(r => [r.t, r])); take(p); S = s.sets.filter(b => sift(setOf(b)).length);
    try { if (!location.hash) history.replaceState(null, '', '#' + (sessionStorage.getItem(LAST) || '')) } catch { } read(); await document.fonts.load('800 20px "Pretendard Variable"', '가나다').catch(() => { }); draw(); try { $('#names').scrollTop = sessionStorage.getItem(LAST + '.y') || 0 } catch { }
    document.fonts.ready.then(() => { P.forEach(paintOf); frame(performance.now()) });
    plan.then(p => { if (take(p)) draw(); else if (!cards && on.card) { delete on.card; draw() } });
  };
  const HOW = $('#how').textContent, run = () => go().catch(e => { console.error(e); $('#app').hidden = true; $('#gate').hidden = false; $('#how').textContent = '자료를 받지 못했습니다. 잠시 뒤 다시 열어 주세요.' });
  const door = SeoksDoor.keep({ open: run, paint(s, say, busy) { $('#gate').hidden = false; $('#app').hidden = true; $('#gate').classList.toggle('busy', !!busy); $('#pw').required = !busy; if (busy) $('#how').innerHTML = busy; else $('#how').textContent = HOW; $('#go').textContent = busy ? '지금 다시 열기' : '열기'; $('#msg').textContent = say } });
  $('#gate').addEventListener('submit', async e => { e.preventDefault(); $('#go').disabled = true; await door.push($('#pw').value); $('#go').disabled = false });
  run();
})();
