// 내 자산 › 현황: 내가 가진 종목의 '사요? 마요?' 판정(Seok's Picker)과 기업 분석(미국 초거대 기업 TOP100) 연결
// - 보유 종목이 바뀌면 다시 그릴 때 그대로 따라 바뀐다(따로 저장하는 목록 없음).
// - 판정은 Picker가 공개해 둔 /chart/data/sayo/index.json(최신 판정 한 줄씩)만 읽는다. 내 종목 목록은 밖으로 보내지 않는다.
import { $, $$ } from '../ui/dom.js';
import { esc } from '../ui/format.js';

const PICKER = '/chart/', TOP100 = '/top100/';
let cache = null, cacheAt = 0, showAll = false;

async function getJSON(path) {
  const r = await fetch(path, { cache: 'no-cache' });
  if (!r.ok) throw new Error(`${path}: ${r.status}`);
  return r.json();
}
/** 판정 목록 + Picker 종목 목록(시총 상위 100 = 기업 분석이 있는 곳). 10분 동안은 다시 받지 않음 */
async function load() {
  if (cache && Date.now() - cacheAt < 600000) return cache;
  const [sy, ix] = await Promise.all([getJSON(`${PICKER}data/sayo/index.json`), getJSON(`${PICKER}data/index.json`).catch(() => null)]);
  const verdict = new Map((sy.list || []).map((x) => [x.t, x]));
  const picker = new Map((ix?.list || []).map((x) => [x.t, x]));
  cache = { verdict, picker, updated: sy.updated || '' };
  cacheAt = Date.now();
  return cache;
}

const tone = (v) => (v === '사요' ? 'good' : v === '마요' ? 'bad' : 'caution');
const tkOf = (key) => String(key || '').toUpperCase().replace('.', '-');   // BRK.B → BRK-B (Picker 표기)
const isUS = (r) => r.cur === 'USD' && /^[A-Z][A-Z0-9.-]{0,9}$/i.test(r.key || '');
const md = (s) => (s ? s.slice(5).replace('-', '/') : '');
const coLink = (t) => `${TOP100}#co-${t.toLowerCase()}`;

/** box: 비워 둔 칸, rows: 같은 종목을 합친 보유 행(비중 큰 순) */
export async function renderHeldVerdicts(box, rows) {
  if (!box) return;
  const held = rows.filter((r) => !r.isCash);
  if (!held.length) { box.hidden = true; return; }
  box.innerHTML = '<div class="section-title">내 종목 사요? 마요?</div><p class="cap">판정을 불러오는 중…</p>';
  let d;
  try { d = await load(); } catch { box.innerHTML = '<div class="section-title">내 종목 사요? 마요?</div><p class="cap">Seok\'s Picker 판정을 불러오지 못했어요. 잠시 뒤 다시 열어 보세요.</p>'; return; }
  if (!box.isConnected) return;

  const cards = [], noVerdict = [], outside = [];
  for (const r of held) {
    const t = tkOf(r.key);
    const v = isUS(r) ? d.verdict.get(t) : null;
    const p = isUS(r) ? d.picker.get(t) : null;
    if (v) cards.push({ r, t, v, top: !!p?.top });
    else if (p) noVerdict.push({ r, t, top: !!p.top });
    else outside.push(r);
  }
  const today = new Date().toISOString().slice(0, 10);
  const card = ({ r, t, v, top }) => {
    const old = v.valid_until && v.valid_until < today;
    return `<div class="acct sy-card">
      <div class="sy-top"><div><div class="nm">${esc(t)}</div><div class="who">${esc(r.name || v.n || '')} · 비중 ${(r.weight * 100).toFixed(1)}%</div></div><span class="stamp sm ${tone(v.verdict)}">${esc(v.verdict)}</span></div>
      <p class="sy-head">${esc(v.headline || '')}</p>
      <div class="cap">확신도 ${v.confidence ?? '–'} · ${md(v.date)} 판정${v.valid_until ? ` · ${old ? '<b class="warn">기한 지남</b>' : `${md(v.valid_until)}까지`}` : ''}</div>
      <div class="sy-links"><a class="btn small" href="${PICKER}#${encodeURIComponent(t)}" target="_blank" rel="noopener">사요? 마요? 자세히</a>${top ? `<a class="btn small ghost" href="${coLink(t)}" target="_blank" rel="noopener">기업 분석</a>` : ''}</div>
    </div>`;
  };
  const LIMIT = 6;
  const shown = showAll ? cards : cards.slice(0, LIMIT);
  const chip = ({ t, top }) => `<span class="sy-chip"><a href="${PICKER}#${encodeURIComponent(t)}" target="_blank" rel="noopener">${esc(t)} 판정 의뢰</a>${top ? ` · <a href="${coLink(t)}" target="_blank" rel="noopener">기업 분석</a>` : ''}</span>`;
  box.innerHTML = `<div class="section-title">내 종목 사요? 마요? <span class="cap">Seok's Picker 최신 판정 · ${esc(d.updated)}</span></div>
    ${cards.length ? `<div class="acct-cards sy-cards">${shown.map(card).join('')}</div>` : '<p class="cap">가진 종목 중 판정이 나온 종목이 아직 없어요.</p>'}
    ${cards.length > LIMIT ? `<button class="btn small ghost" type="button" id="syMore" style="margin-top:8px">${showAll ? '접기' : `모두 보기 (${cards.length})`}</button>` : ''}
    ${noVerdict.length ? `<p class="cap sy-rest">아직 판정 없음: ${noVerdict.map(chip).join(' ')}</p>` : ''}
    ${outside.length ? `<p class="cap sy-rest">판정 대상 밖(ETF·국내·Picker 목록에 없는 종목): ${outside.map((r) => esc(r.cur === 'USD' ? r.key : (r.name || r.key))).join(' · ')}</p>` : ''}`;
  $('#syMore', box)?.addEventListener('click', () => { showAll = !showAll; renderHeldVerdicts(box, rows); });
}
