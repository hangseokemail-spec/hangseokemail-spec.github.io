// 석스님 컴퓨터 어디에 깔아도 된다. 10분마다 상황실에 마지막으로 잰 시각을 묻고, 48분이 지났을 때만 사용량 화면을 뒤쪽 탭으로 한 번 열었다 닫는다.
// 여러 컴퓨터가 켜져 있어도 겹쳐 재지 않고, 하나라도 켜져 있으면 길어도 한 시간마다 잰다. 석스님이 직접 여신 탭은 닫지 않는다.
const EVERY = 10, OLD = 48 * 6e4, API = 'https://seoks.app/api/workroom/', PAGE = 'https://gemini.google.com/usage', TO = API + 'scan', mine = new Set();
const due = () => fetch(API + 'live-check', {cache: 'no-store'}).then(r => r.json()).then(d => !(Date.now() - Date.parse(d.web_at) < OLD)).catch(() => false);
const look = async force => {
  if (force !== true && !await due()) return;
  const t = await chrome.tabs.create({url: PAGE, active: false});
  mine.add(t.id);
  setTimeout(() => shut(t.id), 28000);
};
const shut = id => { if (mine.delete(id)) chrome.tabs.remove(id).catch(() => {}); };
chrome.runtime.onInstalled.addListener(() => look(true));
chrome.alarms.get('look').then(a => a?.periodInMinutes === EVERY || chrome.alarms.create('look', {periodInMinutes: EVERY}));
chrome.alarms.onAlarm.addListener(look);
chrome.runtime.onMessage.addListener((m, from) => {
  const done = () => from.tab && shut(from.tab.id);
  if (!m.windows) return void done();
  fetch(TO, {method: 'POST', headers: {'content-type': 'application/json'}, body: JSON.stringify({device: 'web-gemini', seen: {id: 'neon-chat', at: new Date().toISOString(), windows: m.windows}})}).catch(() => {}).finally(done);
});
