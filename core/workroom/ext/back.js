// 50분마다 사용량 화면을 뒤쪽 탭으로 한 번 열었다 닫는다. 석스님이 직접 여신 탭은 닫지 않는다.
const EVERY = 50, PAGE = 'https://gemini.google.com/usage', TO = 'https://seoks.app/api/workroom/scan', mine = new Set();
const look = async () => {
  const t = await chrome.tabs.create({url: PAGE, active: false});
  mine.add(t.id);
  setTimeout(() => shut(t.id), 28000);
};
const shut = id => { if (mine.delete(id)) chrome.tabs.remove(id).catch(() => {}); };
chrome.runtime.onInstalled.addListener(look);
chrome.alarms.get('look').then(a => a?.periodInMinutes === EVERY || chrome.alarms.create('look', {periodInMinutes: EVERY}));
chrome.alarms.onAlarm.addListener(look);
chrome.runtime.onMessage.addListener((m, from) => {
  const done = () => from.tab && shut(from.tab.id);
  if (!m.windows) return void done();
  fetch(TO, {method: 'POST', headers: {'content-type': 'application/json'}, body: JSON.stringify({device: 'web-gemini', seen: {id: 'neon-chat', at: new Date().toISOString(), windows: m.windows}})}).catch(() => {}).finally(done);
});
