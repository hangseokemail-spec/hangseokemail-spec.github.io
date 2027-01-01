// 실제 화면 함수에 가벼운 문서 대역을 연결한다. 브라우저의 배치는 검사하지 않는다.
const fs = require('node:fs'), path = require('node:path'), vm = require('node:vm'), assert = require('node:assert/strict');
const root = path.resolve(__dirname, '..');
const read = name => fs.readFileSync(path.join(root, name), 'utf8');
const index = JSON.parse(read('data/index.json'));
function element() {
  return {dataset:{}, style:{setProperty(){}}, focus(){}, showModal(){this.open = true}, addEventListener(){},
    setAttribute(k,v){this[k] = String(v)}, getAttribute(k){return this[k]}, querySelector:s => get(s),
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
const events = {};
const sandbox = {document:{title:'테스트',querySelector:get,addEventListener(k,f){events[k] = f},querySelectorAll:()=>[]},
  localStorage:{getItem:k => k === 'tech.ind' ? 'old,a,b,u,ichi,r,adx,kc,cmf,w' : null, setItem(){}},
  ResizeObserver:class {observe(){} disconnect(){}}, addEventListener(){}, console};
const src = read('app.js').split("  fetch('data/index.json'")[0] + `
  globalThis.restored = [...ind].join(',');
  globalThis.inspect = (o, ix, keys, period, bars, explain) => {
    IX=ix;
    rows=ix.rows.map(r => ({...Object.fromEntries(ix.cols.map((k,i)=>[k,r[i]])),idx:+['SPY','QQQ'].includes(r[0]),alias:''})).filter(r=>!ix.aliases?.[r.t]);
    cur=o; ind=new Set(keys); span=period; candle=bars; at=null;
    unpack(o.d); unpack(o.w); page();
    if(explain) guide(explain,false);
    return {keys:[...catalog.keys()],note,side,pick,flip,low:lows,n:G.N,guide,cond};
  };
})();`;
sandbox.window ||= {};
vm.runInNewContext(read('guides.js') + '\n' + src,sandbox);
function render(t, keys, period='1년', bars=false, explain, width=1000, height=420) {
  Object.assign(get('#chart'),{clientWidth:width,clientHeight:height});
  const data = JSON.parse(read('data/t/'+t+'.json'));
  const api = sandbox.inspect(data,index,keys,period,bars,explain);
  for (const key of keys) {
    for (const i of [0,api.n-1]) assert.doesNotMatch(api.note(key,i).join(' '),/NaN|Infinity|undefined/);
  }
  assert.ok(get('#main').innerHTML.includes('<h2 class="now">'+data.say+'</h2>'));
  assert.equal(get('#main').innerHTML.match(/사고팔 값은 「지금 사\?」 첫 화면에서 봅니다/g)?.length,1);
  assert.doesNotMatch(get('#chart').innerHTML,/NaN|Infinity|undefined/);
  if (explain) {
    const help = get('#help').innerHTML;
    assert.equal(help.match(/<dt>/g)?.length,4);
    assert.match(help, /<dl><div><dt>지금은<\/dt>.*<dt>무엇을 재나<\/dt><dd>[^.<>?]+\?<\/dd>.*<dt>어떻게 보나<\/dt>.*<dt>언제 속나<\/dt>.*<\/dl>\s*<small class="formula"><b>셈법<\/b> [^<]+<\/small>/);
    assert.doesNotMatch(help,/NaN|Infinity|undefined/);
  }
  return {api,data,nodes};
}
if (require.main === module) {
  const {api} = render('NVDA',['a','b']);
  assert.equal(api.keys.length,26);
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
  state.api.pick(); assert.equal(get('#help').innerHTML.match(/data-guide=/g).length,26);
  const picker = get('#help').innerHTML;
  const items = Array.from(picker.matchAll(/data-guide="(\w+)"/g), m => m[1]);
  assert.deepEqual(items.slice(0,6), ['tl','a','b','w','r','x']);
  assert.deepEqual(new Set(items), new Set(api.keys));
  assert.match(picker,/먼저 볼 다섯.*data-guide="x"[\s\S]*role="tablist".*추세.*움직이는 폭.*힘과 거래량/);
  const click = button => events.click({target:{closest:s => s === 'button' ? button : null}});
  click({dataset:{tab:'2'}});
  assert.equal(get('#panel-0').hidden, true);
  assert.equal(get('#panel-2').hidden, false);
  assert.equal(get('#tab-2').getAttribute('aria-selected'), 'true');
  state.api.guide('vwap',true);
  click({dataset:{back:'vwap'}});
  assert.match(get('#help').innerHTML, /id="panel-2" aria-labelledby="tab-2">.*data-guide="vwap"/);
  const tabKey = key => events.keydown({key, target:{getAttribute:() => 'tab', closest:() => get('#help')}, preventDefault(){}});
  tabKey('ArrowRight');
  assert.equal(get('#panel-0').hidden, false);
  assert.equal(get('#tab-2').tabIndex, -1);
  tabKey('ArrowRight');
  assert.equal(get('#panel-1').hidden, false);
  assert.equal(get('#tab-1').tabIndex, 0);
  state.api.cond();
  assert.match(get('#help').innerHTML, /오르는 힘이 센 회사를 고르는 여덟 조건/);

  assert.equal(sandbox.restored, 'b,adx,kc,cmf,w');
  const selection = render('NVDA',['a','b','r','x'],'1년',false,null,296).api;
  const notes = get('#notes'), more = get('#more-notes');
  more.id = 'more-notes';
  assert.equal(more.hidden, false);
  assert.equal(more.textContent, '더 보기');
  click(more);
  assert.equal(notes.className,'expanded');
  assert.equal(more.getAttribute('aria-expanded'),'true');
  assert.equal(more.textContent,'접기');
  click(more);
  assert.equal(notes.className,'');
  assert.equal(more.getAttribute('aria-expanded'),'false');
  selection.flip('x');
  assert.equal(more.hidden,true);
  for (const band of ['u','ichi','kc','dc','u']) {
    selection.flip(band);
    assert.equal(notes.dataset.keys, 'a,b,r,' + band);
  }
  selection.flip('w');
  assert.equal(notes.dataset.keys,'b,r,u,w');
  selection.flip('b'); selection.flip('b'); selection.flip('m');
  assert.equal(notes.dataset.keys,'r,w,b,m');
  render('SPY',['a','b','r','x']).api.pick();
  assert.doesNotMatch(get('#help').innerHTML,/data-guide="x"/);
  assert.equal(more.hidden,true);
  console.log('통과',n,'가지 차트와 설명, 아래 칸 교체, 회사 목록');
  console.log('통과 지표 한도와 복원, 탭과 목록 복귀, 더 보기와 접기, 미너비니 조건');
}
module.exports = render;
