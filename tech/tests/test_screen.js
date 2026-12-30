// 실제 화면 함수에 가벼운 문서 대역을 연결한다. 브라우저의 배치는 검사하지 않는다.
const fs = require('node:fs'), path = require('node:path'), vm = require('node:vm'), assert = require('node:assert/strict');
const root = path.resolve(__dirname, '..');
const read = name => fs.readFileSync(path.join(root, name), 'utf8');
const index = JSON.parse(read('data/index.json'));
function element() {
  return {dataset:{}, style:{setProperty(){}}, focus(){}, showModal(){this.open = true}, addEventListener(){},
    clientWidth:1000, clientHeight:420,
    set innerHTML(s) {
      this.markup = s;
      if (s.includes('<li><button type="button" data-guide=')) this.children = Array.from(s.matchAll(/data-guide="(\w+)"/g), m => ({
        key:m[1],firstChild:{firstChild:{},lastChild:{}}
      }));
    }, get innerHTML(){return this.markup}
  };
}
const nodes = {}, get = s => nodes[s] ??= element();
const sandbox = {document:{title:'테스트',querySelector:get,addEventListener(){},querySelectorAll:()=>[]},
  ResizeObserver:class {observe(){} disconnect(){}}, addEventListener(){}, console};
const src = read('app.js').split("  fetch('data/index.json'")[0] + `
  globalThis.inspect = (o, ix, keys, period, bars, explain) => {
    IX=ix;
    rows=ix.rows.map(r => ({...Object.fromEntries(ix.cols.map((k,i)=>[k,r[i]])),idx:+['SPY','QQQ'].includes(r[0]),alias:''})).filter(r=>!ix.aliases?.[r.t]);
    cur=o; ind=new Set(keys); span=period; candle=bars; at=null;
    unpack(o.d); unpack(o.w); page();
    if(explain) guide(explain,false);
    return {keys:[...catalog.keys()],note,side,pick,flip,low:lows,n:G.N};
  };
})();`;
vm.runInNewContext(read('guides.js') + '\n' + src,sandbox);
function render(t, keys, period='1년', bars=false, explain, width=1000, height=420) {
  Object.assign(get('#chart'),{clientWidth:width,clientHeight:height});
  const data = JSON.parse(read('data/t/'+t+'.json'));
  const api = sandbox.inspect(data,index,keys,period,bars,explain);
  for (const key of keys) {
    for (const i of [0,api.n-1]) assert.doesNotMatch(api.note(key,i).join(' '),/NaN|Infinity|undefined/);
  }
  assert.match(get('#main').innerHTML,/<h2 class="now">신호 없음<\/h2>/);
  assert.equal(get('#main').innerHTML.match(/시험을 통과한 매수, 매도 규칙이 아직 없습니다/g)?.length,1);
  assert.doesNotMatch(get('#chart').innerHTML,/NaN|Infinity|undefined/);
  if (explain) assert.equal(get('#help').innerHTML.match(/<dt>/g)?.length,4);
  return {api,data,nodes};
}
if (require.main === module) {
  const {api} = render('NVDA',['a','b']);
  assert.equal(api.keys.length,25);
  let n = 0;
  for (const t of ['NVDA','BRK-A','SPY','AUR','VYLR']) for (const key of api.keys) {
    if (t==='SPY' && key==='x') continue;
    for (const period of ['3개월','1년','5년']) {
      render(t,[key],period,period==='3개월',key,period==='3개월'?296:800,360); n++;
    }
  }
  const state = render('NVDA',['a','b','r','adx']);
  state.api.flip('cmf'); assert.equal(state.api.low().join(','),'adx,cmf');
  state.api.side(); assert.match(get('#list').innerHTML,/NVDA/);
  state.api.pick(); assert.equal(get('#help').innerHTML.match(/data-guide=/g).length,25);
  console.log('통과',n,'가지 차트와 설명, 아래 칸 교체, 회사 목록');
}
module.exports = render;
