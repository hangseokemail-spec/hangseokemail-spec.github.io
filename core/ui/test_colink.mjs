// 기업 연결 시험: node core/ui/test_colink.mjs
import './colink.js';
import assert from 'node:assert';
const C = globalThis.CoLink, rep = {}; for (const [t, ko] of Object.entries({AVGO: '브로드컴', ANT: '앤트로픽', ASML: 'ASML', AMAT: '어플라이드 머티리얼즈', GOOGL: '알파벳', V: '비자', T: 'AT&T', MA: '마스터카드', C: '씨티그룹', META: '메타', SKHY: 'SK하이닉스', DELL: '델 테크놀로지스', 'BRK-A': '버크셔 해서웨이', GEV: 'GE 버노바', KLAC: 'KLA', LRCX: '램리서치', PG: '프록터앤드갬블(P&G)', AMD: 'AMD', TSLA: '테슬라', NVDA: '엔비디아'})) rep[t] = {ko};
C.build(rep, {rows: [{t: 'FTNT', ko: '포티넷'}, {t: 'NET', ko: '클라우드플레어'}, {t: 'RIO', ko: 'Rio Tinto plc ADR'}]});
const T = s => C.find(s).map(([a, b, t]) => s.slice(a, b) + '>' + t).join(' ');
const ok = [['브로드컴이 내렸다', '브로드컴>AVGO'], ['ASML·램리서치·KLA의 실적', 'ASML>ASML 램리서치>LRCX KLA>KLAC'], ['포티넷(FTNT)도', '포티넷>FTNT FTNT>FTNT'], ['구글을 빼면', '구글>GOOGL'], ['어플라이드 머티어리얼즈의 매출', '어플라이드 머티어리얼즈>AMAT'], ['삼성전자와 SK하이닉스는', 'SK하이닉스>SKHY'], ['엔비디아에는 악재다', '엔비디아>NVDA'],
  ['H-1B 비자 발급', ''], ['MA 200일선', ''], ['NET 이익', ''], ['모델이 바뀌었다', ''], ['메타버스', ''], ['구글링', ''], ['GNRC와 BE', ''], ['NVDAX', ''], ['C등급', ''], ['MA', 'MA>MA'], ['GOOG', 'GOOG>GOOGL'], ['BRK.B', 'BRK.B>BRK-A'], ['테슬라, AMD', '테슬라>TSLA AMD>AMD'], ['델이 올랐다', '델>DELL']];
for (const [s, w] of ok) assert.equal(T(s), w, s);
assert.equal(C.of('앤트로픽'), 'ANT'); assert.equal(C.of('GNRC'), ''); assert.equal(C.url('BRK-B'), '/top100/#co-brk-a');
console.log('기업 연결 시험', ok.length + 3, '통과');
