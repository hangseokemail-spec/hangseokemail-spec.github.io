#!/usr/bin/env python3
"""Seok's Bridge 판 검증·발행 (토큰 0).

협의체가 쓴 초안을 검사하고 화면이 읽는 파일로 만든다.
  입력  core/bridge/memos/<판>/edition.json   논설 초안(COMMITTEE.md 4절 틀, needles·tickers는 비워 둠)
        core/bridge/orders/<판>.json          주문(5절)
        core/model/cards.json                 근거 카드(6절)
  출력  core/bridge/editions/<판>.json, editions/index.json, desk/data/port_table.json(port_table.py)
  검사  core/model/holdings.json 모양(holdings.check — 보유 변화 장부, 엔진이 씀)

사용  python3 core/bridge/publish.py <판>          검사만
      python3 core/bridge/publish.py <판> --write  검사를 통과하면 쓰기(바로 공개 — 늦은 판·수정판)
      python3 core/bridge/publish.py <판> --hold   검사를 통과하면 대기판만 쓰기(정시 공개는 서버 bridge-release, 12/2)
      python3 core/bridge/publish.py <판> --dir core/bridge/rehearsal/<판>   리허설 검사(공개 안 함, 2026-11-30)
          그 폴더의 edition.json·orders.json·bundle.md·cards.json·model_before/{state,view}.json을 읽는다. --write와 함께 쓸 수 없다.
끝 코드 0 = 통과, 1 = 고쳐야 함.
"""
import json, os, re, sys, glob, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ED = sys.argv[1]
WRITE = '--write' in sys.argv
HOLD = '--hold' in sys.argv  # 12/2 선생님 "미리 준비했다가 시간 되면 내보내는 형식": 대기판만 쓰고 공개는 서버 bridge-release(08:27)
DIR = sys.argv[sys.argv.index('--dir') + 1] if '--dir' in sys.argv else None
if (WRITE or HOLD) and os.environ.get('BRIDGE_OLD_OK') != '1':
    # 2026-12-07 21:04 석스님 "예전 판 발행은 다 꺼" — 옛 Bridge 공개 폐지(검사만은 그대로)
    print('옛 Bridge 공개(--write·--hold)는 폐지됨(석스님 12/7 21:04) — 쓰지 않음. 새 판은 석스 브리프(core/brief/)'); sys.exit(0)
if DIR and (WRITE or HOLD):
    print('리허설(--dir)은 쓰기(--write)를 하지 않는다'); sys.exit(1)
RAWD = f'/tmp/bridge/raw/{ED}' + ('-rehearsal' if DIR else '')
BANNED = {'TQQQ', 'SQQQ', 'SOXL', 'SOXS', 'UPRO', 'SPXU', 'SPXL', 'SPXS', 'SH', 'PSQ', 'QID', 'QLD', 'SSO', 'SDS', 'TNA', 'TZA',
          'LABU', 'LABD', 'TECL', 'TECS', 'FNGU', 'FNGD', 'NVDL', 'NVDU', 'TSLL', 'UVXY', 'SVXY', 'VXX', 'TMF', 'TMV', 'SDOW', 'UDOW'}
CONDS = {'nav_dd_ge', 'wind_score_ge', 'wind_score_le', 'close_below', 'close_above', 'sma_below', 'sma_above', 'picker_band', 'wind_pct_ge', 'wind_pct_le'}
err, warn = [], []


def J(p, d=None):
    try:
        return json.load(open(os.path.join(ROOT, p), encoding='utf-8'))
    except FileNotFoundError:
        return d


def JD(name, real, d=None):
    """리허설이면 폴더 안 파일을 먼저(없으면 정식 경로)."""
    if DIR:
        for q in (os.path.join(DIR, name), os.path.join(DIR, 'model_before', name)):
            if os.path.exists(os.path.join(ROOT, q)):
                return J(q, d)
    return J(real, d)


e = JD('edition.json', f'core/bridge/memos/{ED}/edition.json')
od = JD('orders.json', f'core/bridge/orders/{ED}.json', {'orders': []})
cards = JD('cards.json', 'core/model/cards.json', {})
st = JD('state.json', 'core/model/state.json')
VIEW = JD('view.json', 'core/model/view.json', {})
if not e:
    print('논설 초안이 없음'); sys.exit(1)

# ---- 틀
for k in ('headline', 'stance', 'exposure', 'lede', 'review', 'card_summary', 'changes', 'falsifiers', 'watch', 'committee'):  # 12/2: voices는 총평 안으로, 모델 칸은 협의체 은퇴로 빠짐
    if not e.get(k):
        err.append(f'빈 칸: {k}')
if e.get('stance') not in ('공격', '확대', '중립', '축소', '방어'):
    err.append(f"국면 값이 5단계가 아님: {e.get('stance')}")
if len(e.get('headline', '')) > 70:
    err.append(f"판단 한 줄이 너무 김({len(e['headline'])}자, 70자 안)")
if len(e.get('lede', '')) > 300:
    err.append(f"서두가 너무 김({len(e['lede'])}자, 300자 안)")
# 독자 글 규칙(선생님 지시 2026-11-27): 만든 과정(Opus·Fable·협의체·분석가·의장)은 쓰지 않는다.
# Brief 칸(시장 이야기)에는 모델 이야기를 쓰지 않는다 — 모델은 model_today·models_diff·changes[].impact·카드에만.
import re as _re
READER = {k: e.get(k) for k in ('headline', 'lede', 'review', 'card_summary', 'voices', 'falsifiers', 'watch', 'model_today', 'models_diff')}
READER['changes'] = e.get('changes')
READER['cards'] = cards
READER['orders'] = [o.get('reason', '') for o in od.get('orders', [])]
for word in ('Opus', 'Fable', '협의체', '분석가', '의장', '위원'):
    if word in json.dumps(READER, ensure_ascii=False):
        err.append(f"독자 글에 만든 과정 낱말 '{word}'이 있음(빼야 함)")
BRIEF = json.dumps({k: e.get(k) for k in ('headline', 'lede', 'review', 'card_summary', 'voices', 'falsifiers', 'watch')}, ensure_ascii=False)
BRIEF += json.dumps([{x: c.get(x) for x in ('title', 'fact', 'meaning')} for c in e.get('changes', [])], ensure_ascii=False)
for word in ('Alpha', 'Keel', '모델', '지정가', '손절'):
    if word in BRIEF:
        err.append(f"Brief(시장 이야기) 칸에 모델 이야기 '{word}'가 있음 — model_today·changes[].impact·카드로 옮길 것")
rv = e.get('review') or []
# 12/2 선생님 개편: 항목 {t 중제목, b 본문, links} 6~8개 — 옛 문자열 문단도 읽는다
if isinstance(rv, list) and rv and isinstance(rv[0], dict):
    for x in rv:
        if not x.get('t') or not x.get('b'):
            err.append('총평 항목마다 t(굵은 중제목)와 b(본문)가 있어야 함')
            break
        if len(x['t']) > 60:
            warn.append(f"총평 중제목이 김({len(x['t'])}자, 45자 안 권장): {x['t'][:30]}…")
    rv = [x.get('t', '') + ' ' + x.get('b', '') for x in rv]
# 2026-12-02 선생님 "좀 더 길고 자세하게": 권장 6~8개·2,500~3,500자, 막는 선은 5~9개·2,200~3,800자
if not isinstance(rv, list) or not 5 <= len(rv) <= 9 or not 2200 <= len(''.join(rv)) <= 3800:
    err.append(f"시장 총평(review)은 문단 6~8개, 모두 합쳐 2,500~3,500자(지금 {len(rv) if isinstance(rv, list) else '?'}개·{len(''.join(rv)) if isinstance(rv, list) else '?'}자)")
elif not 6 <= len(rv) <= 8 or not 2500 <= len(''.join(rv)) <= 3500:
    warn.append(f"시장 총평 권장(문단 6~8개·2,500~3,500자)에서 벗어남: {len(rv)}개·{len(''.join(rv))}자")
for v in ((e.get('voices') or {}).get('agree', []) + (e.get('voices') or {}).get('split', [])) if e.get('voices') else []:
    if not v.get('detail'):
        err.append(f"시장의 시각 「{v.get('what')}」에 detail(풀어 쓴 설명)이 없음")
cs = e.get('card_summary', '')
if cs and (len(cs) > 130 or cs.endswith('…') or cs.endswith('...') or not cs.endswith(('.', '?', '다', '요'))):
    err.append(f'가판대 한 줄 요약 규칙(130자 안, 완결된 한 문장, 말줄임표 금지): {cs}')
RETIRED = J('core/model/models.json', {}).get('retired_committee')  # 2026-12-02 협의체 모델 둘 은퇴 → 규칙 모델 셋(core/model/target)
if not RETIRED:
    for k in ('m1', 'm2', 'same'):
        if not (e.get('models_diff') or {}).get(k):
            err.append(f'두 모델 차이 칸 빔: models_diff.{k}')
if len(e.get('changes', [])) != 3:
    err.append('바뀐 것은 셋이어야 함')
if len(e.get('falsifiers', [])) != 3:
    err.append('틀렸다고 볼 조건은 셋이어야 함')
for c in e.get('changes', []):
    n = len(c.get('fact', '') + c.get('meaning', '') + c.get('impact', ''))
    if n > 420:
        warn.append(f"바뀐 것 「{c.get('title')}」이 {n}자(권장 300자 안)")
    if not c.get('links'):
        err.append(f"바뀐 것 「{c.get('title')}」에 근거 링크가 없음")
body = json.dumps({k: e.get(k) for k in ('headline', 'lede', 'review', 'changes', 'voices', 'model_today', 'falsifiers')}, ensure_ascii=False)
txt = re.sub(r'"(url|label)": "[^"]*"', '', body)
plain = re.sub(r'[{}\[\]",:]|\b(title|fact|meaning|impact|links|agree|split|what|detail|apps|sides|app|says|m1|m2|text|metric|op|value|by|t|b|label|url)\b', '', txt)
if not 3500 <= len(plain) <= 7000:  # 2026-12-02 총평을 늘리며 3,500~7,000(예전 11/30 1,800~5,000)
    warn.append(f'본문 분량 {len(plain)}자(권장 3,500~7,000자, 시장 총평 포함)')

# ---- 숫자 대조: 묶음·원본·주문에 있는 숫자만
src = open(os.path.join(ROOT, os.path.join(DIR, 'bundle.md') if DIR else f'core/bridge/bundle/{ED}.md'), encoding='utf-8').read()
for f in glob.glob(f'{RAWD}/*.json') + glob.glob(os.path.join(ROOT, 'chart/data/t/*.json')):  # 사요 판정은 12/2 폐지로 뺌(O-picker-사요폐지)
    try:
        src += open(f, encoding='utf-8').read()
    except Exception:  # noqa
        pass
src += json.dumps(od, ensure_ascii=False) + json.dumps(cards, ensure_ascii=False) + json.dumps(VIEW)
norm = lambda s: s.replace(',', '')
srcn = norm(src)
nums = set(re.findall(r'(?<![\w.])\d[\d,]*\.\d+|(?<![\w.])\d{1,3}(?:,\d{3})+|(?<![\w.])\d{3,}', txt))
unknown = sorted(n for n in nums if norm(n) not in srcn and not re.fullmatch(r'20\d\d', n))
if unknown:
    (err if len(unknown) > 6 else warn).append(f'묶음에서 못 찾은 숫자 {len(unknown)}개: {unknown[:20]}')

# ---- 주문
_u = J('core/model/universe.json', {})
UNIV = set(_u.get('etf', [])) | {x['t'] for x in J('chart/data/index.json', {}).get('list', []) if x.get('top')}
if od.get('edition') != ED:
    err.append('주문 파일의 edition이 판 날짜와 다름')
ids = [o.get('id') for o in od.get('orders', []) if not o.get('cancel')]
if len(ids) != len(set(ids)):
    err.append('주문 id가 겹침')
if RETIRED and [o for o in od.get('orders', []) if not o.get('cancel')]:
    err.append('협의체 모델(m1·m2)은 2026-12-02에 은퇴 — 모델 주문을 내지 않는다(orders 빈 목록). 모델 포트폴리오는 규칙 모델 셋(core/model/target)이 굴린다')
for mid in (() if RETIRED else ('m1', 'm2')):
    m = st['models'][mid]
    names = set(m['pos']) | {o['t'] for o in m['orders'] if o['status'] == 'open' and o['side'] == 'buy'}
    names |= {o['t'] for o in od.get('orders', []) if o.get('model') == mid and o.get('side') == 'buy'}  # 같은 주문이 이미 state에 있어도 집합이라 겹치지 않음
    cancelled = {o['cancel'] for o in od.get('orders', []) if o.get('cancel')}
    # 범위 밖으로 걸려 있던 대기 매수는 이번 판에서 cancel해야 한다(COMMITTEE.md 5절, 2026-11-30 리허설에서 검사 더함)
    stale = sorted(o['id'] for o in m['orders'] if o['status'] == 'open' and o['side'] == 'buy' and o['t'] not in UNIV and o['id'] not in cancelled)
    if stale:
        err.append(f'{mid}: 범위 밖 대기 매수가 그대로 걸려 있음(cancel 필요): {stale}')
    # 취소한 대기 매수는 종목 수에서 뺀다(같은 종목의 다른 대기 매수·새 매수·보유가 있으면 남는다)
    names = set(m['pos']) | {o['t'] for o in m['orders'] if o['status'] == 'open' and o['side'] == 'buy' and o['id'] not in cancelled}
    names |= {o['t'] for o in od.get('orders', []) if o.get('model') == mid and o.get('side') == 'buy'}
    if len(names) > 10:
        err.append(f'{mid}: 보유+대기 매수 종목 {len(names)}개(상한 10): {sorted(names)}')
    CASH = {'SGOV', 'BIL', 'SHY'}
    view = VIEW['models'][mid]
    held = sum(p['w'] for p in view['pos']) / 100
    held_risk = sum(p['w'] for p in view['pos'] if p['t'] not in CASH) / 100
    new = [o for o in od.get('orders', []) if o.get('model') == mid and o.get('side') == 'buy' and not o.get('cond')]
    newids = {o.get('id') for o in new}
    old = [o for o in m['orders'] if o['status'] == 'open' and o['side'] == 'buy' and not o.get('cond') and o['id'] not in cancelled and o['id'] not in newids]
    mk = sum(o.get('w', 0) for o in new + old if o.get('type', 'market') == 'market')
    risk = sum(o.get('w', 0) for o in new + old if o['t'] not in CASH)
    # 시장가(현금성 포함)는 같은 날 현금으로 체결되므로 합이 1 이하, 지정가는 SGOV를 팔아 메울 수 있으므로 위험자산 합만 1 이하
    if held + mk > 1.0005:
        err.append(f'{mid}: 보유+시장가 매수 비중 합 {held + mk:.3f}(1을 넘음)')
    if held_risk + risk > 1.0005:
        err.append(f'{mid}: 현금성 밖 보유+대기 매수 비중 합 {held_risk + risk:.3f}(1을 넘음)')
    for o in od.get('orders', []):
        if o.get('model') != mid or o.get('cancel'):
            continue
        t = o.get('t', '')
        if t in BANNED:
            err.append(f'{mid} {t}: 레버리지·인버스 ETF 금지')
        if o.get('side') == 'buy' and t not in UNIV:
            err.append(f'{mid} {t}: 모델 포트 범위 밖(ETF 목록·시총 상위 100만 — core/model/universe.json, 선생님 결정 11/28)')
        if o.get('side') not in ('buy', 'sell'):
            err.append(f"{o.get('id')}: side 값")
        if o.get('type') == 'limit' and not o.get('limit'):
            err.append(f"{o.get('id')}: 지정가 가격 없음")
        if o.get('cond') and o.get('not_before'):
            warn.append(f"{o.get('id')}: 조건 주문에 not_before {o['not_before']} — 엔진은 조건을 그 전부터 판정하고 발동하면 그날 시가에 산다. {o['not_before']} 판에서 조건을 다시 볼 것")
        if o.get('cond') and o['cond'].get('kind') not in CONDS:
            err.append(f"{o.get('id')}: 조건 종류 {o['cond'].get('kind')}")
        if o.get('side') == 'buy' and not (o.get('w') or o.get('shares')):
            err.append(f"{o.get('id')}: 매수 비중(w) 없음")
        if not o.get('reason'):
            err.append(f"{o.get('id')}: 이유 없음")
        if mid not in cards or (o.get('side') == 'buy' and t not in cards.get(mid, {})):
            err.append(f'{mid} {t}: 근거 카드 없음')

# ---- 보유 변화 장부 모양(core/model/holdings.json — O-bridge-보유변화). 없으면 주의만, 모양이 틀리면 고칠 것
sys.path.insert(0, os.path.join(ROOT, 'core', 'model'))
import holdings as _hold  # noqa
_hd = J('core/model/holdings.json')
if not _hd:
    warn.append('core/model/holdings.json 없음 — python3 core/model/holdings.py 로 만든다(엔진이 날마다 덧붙임)')
else:
    for x in _hold.check(_hd):
        err.append('보유 변화 장부: ' + x)
    if st.get('last_date') and _hd['days'][-1]['date'] < st['last_date']:
        warn.append(f"보유 변화 장부 마지막 {_hd['days'][-1]['date']} < 엔진 {st['last_date']} — 엔진을 한 번 더 돌리면 채워진다")

# 티커 시세 확인(야후)
tick = sorted({o['t'] for o in od.get('orders', []) if o.get('t')})
for t in tick:
    try:
        u = f'https://query1.finance.yahoo.com/v8/finance/chart/{t}?range=5d&interval=1d'
        r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=20))
        if not r['chart']['result']:
            err.append(f'{t}: 야후 시세 없음')
    except Exception as x:  # noqa
        err.append(f'{t}: 야후 시세 확인 실패 {x}')

# ---- 링크
for c in e.get('changes', []):
    for l in c.get('links', []):
        u = l.get('url', '')
        if not (u.startswith('https://hangseokemail-spec.github.io/') or u.startswith('/') or u.startswith('https://')):
            err.append(f'링크 형식: {u}')

for w in warn:
    print('주의 ·', w)
for x in err:
    print('고칠 것 ·', x)
if err:
    sys.exit(1)

# ---- 바늘(코드가 채움)과 쓰기
wind = json.load(urllib.request.urlopen(urllib.request.Request('https://seoks.app/seoks/data/wind.json', headers={'User-Agent': 'Mozilla/5.0'}), timeout=30))  # 11/28 Pages 멈춤 뒤 seoks.app
mt = J('chart/data/market_turn.json')['turn']
zones = wind['zones']
zn = [z['name'] for z in zones if wind['w'][-1] >= z['from']][-1]
e['needles'] = {
    'direction': {'pct': wind['pct3y'][-1], 'label': f"점수 {wind['w'][-1]} {zn}",
                  'note': f"1주 전 {wind['pct3y'][-6]}백분위. 80 이상이면 공포가 지나간 뒤 구간."
                          + (f" 유동성 {(wind.get('liq_ext') or [None])[-1]} — 지표는 엇갈림(풍향계 유동성 탭)." if (wind.get('liq_ext') or [None])[-1] else "")},
    'risk': {'value': mt['top_score'], 'label': mt['top_band'], 'items': mt.get('top_items'),
             'note': f"바닥 점수 {mt['bottom_score']}({mt['bottom_band']}), 권고 노출 {mt['exposure']}%."}}
e['edition'], e['asof'] = ED, od.get('asof', e.get('asof'))
e['tickers'] = sorted({o['t'] for o in od.get('orders', []) if o.get('t')} | {t for m in cards.values() if isinstance(m, dict) for t in m if t != 'closed'})
if HOLD and not WRITE:
    os.makedirs(os.path.join(ROOT, 'core/bridge/hold'), exist_ok=True)
    json.dump(e, open(os.path.join(ROOT, f'core/bridge/hold/{ED}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'통과 · 대기판을 썼음(core/bridge/hold/{ED}.json) — 08:27 서버 bridge-release가 08:30에 맞춰 공개')
elif WRITE:
    os.makedirs(os.path.join(ROOT, 'core/bridge/editions'), exist_ok=True)
    json.dump(e, open(os.path.join(ROOT, f'core/bridge/editions/{ED}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    idx = J('core/bridge/editions/index.json', {'list': []})
    idx['list'] = sorted(set(idx['list']) | {ED})
    idx['latest'] = idx['list'][-1]
    json.dump(idx, open(os.path.join(ROOT, 'core/bridge/editions/index.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    # 가판대 카드(hub 어댑터)와 요약 한 줄
    hub = {'key': ED, 'date': ED, 'label': f"{int(ED[5:7])}/{int(ED[8:10])} 총평", 'title': e['headline'], 'summary': e['card_summary'],
           'link': '/desk/', 'publishedAt': __import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat(timespec='seconds')}
    json.dump(hub, open(os.path.join(ROOT, 'core/bridge/hub.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    sp = os.path.join(ROOT, 'summaries.json')
    sm = json.load(open(sp, encoding='utf-8'))
    sm.setdefault('bridge', {})[ED] = e['card_summary']
    open(sp, 'w', encoding='utf-8').write(json.dumps(sm, ensure_ascii=False, indent=2) + '\n')
    # Model Book '날짜별 포트 변화' 표(desk/data/port_table.json) — 장부에서 다시 만든다. 실패해도 판은 낸다(O-desk-2)
    import subprocess
    pt = subprocess.run([sys.executable, os.path.join(ROOT, 'core/bridge/port_table.py')], capture_output=True, text=True)
    print(('포트 변화 표 · ' + pt.stdout.strip().splitlines()[-1]) if pt.returncode == 0 and pt.stdout.strip() else '주의 · 포트 변화 표를 못 만듦: ' + (pt.stderr or pt.stdout).strip()[-200:])
    print('통과 · 판을 썼음(가판대 카드·요약·포트 변화 표 포함)')
else:
    print('통과')
