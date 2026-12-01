#!/usr/bin/env python3
"""Seok's Bridge '조용한 날' 판정(12/1 지휘 본부 O-hq-12월1일판단 ⑥ — 토큰은 아끼되 판정 정확성은 떨어뜨리지 않음).

조용한 날 = 아래 문턱을 하나도 넘지 않은 날 → 분석가 1명(당번) + 의장 확인으로 판을 낸다(RUN.md 3-0).
하나라도 넘거나, 확인하지 못한 항목이 있으면(안전한 쪽) 지금처럼 3인 협의.

  python3 core/bridge/quiet.py <판>            판정(끝 코드 0 조용한 날, 3 3인 협의) — bundle.py를 먼저 돌려 /tmp/bridge/raw/<판>/ 이 있어야 함
  python3 core/bridge/quiet.py <판> --compare  그림자 비교: memos/<판>/edition.json(조용한 길) ↔ memos/<판>/shadow/edition.json(3인)
                                               → core/bridge/quiet_log.jsonl 한 줄, 다르면 core/bridge/quiet_off.json을 써서 조용한 길을 멈춤(끝 코드 4)
"""
import datetime as dt, glob, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
B = os.path.join(ROOT, 'core', 'bridge')
LOG = os.path.join(B, 'quiet_log.jsonl')
OFF = os.path.join(B, 'quiet_off.json')
SHADOW_UNTIL = '2026-12-15'   # 첫 2주(12/1~12/15 판)는 조용한 날에도 3인 판을 그림자로 만들어 비교
MAX_STREAK = 2                # 조용한 길은 이틀 넘게 잇지 않는다(사흘째는 3인 협의)

# 문턱 — '의미 있는 변화'(지휘 본부 12/1). 고치면 회신·RUN.md에 함께 적는다.
TH = {
    'spx_pct': 1.0,      # S&P 500 하루 변화 |%|
    'ndx_pct': 1.3,      # 나스닥 100 |%|
    'vix_pt': 2.0,       # VIX 하루 변화 |포인트|
    'vix_level': 25.0,   # VIX가 이 선을 위·아래로 건넘
    'us10y_bp': 7.0,     # 10년물 |bp| (현황판 값)
    'dxy_pct': 0.6,      # 달러인덱스 |%|
    'wind_pct': 10,      # 풍향계 3년 백분위 변화(지난 판 대비)
    'exposure_pp': 10,   # Picker 권고 노출 변화 %p(지난 판 note 기준)
    'stop_gap_pct': 3.0, # 보유 종목 현재가가 손절 종가에서 이 % 안
}
STANCE = ['공격', '확대', '중립', '축소', '방어']


def jl(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:
        return d


def prev_edition(ed):
    eds = sorted(f for f in glob.glob(os.path.join(B, 'editions', '2*.json')) if os.path.basename(f)[:10] < ed)
    return jl(eds[-1]) if eds else None


def log_rows():
    try:
        return [json.loads(l) for l in open(LOG, encoding='utf-8') if l.strip()]
    except OSError:
        return []


def judge(ed):
    raw = f'/tmp/bridge/raw/{ed}'
    why, unk, met = [], [], {}

    def add(cond, text):
        if cond:
            why.append(text)

    if os.path.exists(OFF):
        o = jl(OFF, {})
        return {'quiet': False, 'why': [f"조용한 길 멈춤(quiet_off.json {o.get('at')}: {o.get('reason')})"], 'unknown': [], 'metrics': {}}
    rows = [r for r in log_rows() if r.get('kind') == 'judge' and r.get('ed') < ed]
    streak = 0
    for r in reversed(rows):
        if r.get('path') == 'quiet':
            streak += 1
        else:
            break
    if streak >= MAX_STREAK:
        why.append(f'조용한 길이 {streak}일 이어짐 — 오늘은 3인 협의(최대 {MAX_STREAK}일)')

    # 1) 아침 준비표: 높음·중간 항목이 빠지거나 나쁨이면 3인
    rd = jl(os.path.join(ROOT, 'core', 'fresh', f'ready-{ed}.json'))
    if rd is None:
        unk.append('준비표 없음')
    else:
        bad = [i['id'] for i in rd.get('items', []) if i.get('status') in ('missing', 'bad', 'late') and i.get('sev', 'high') in ('high', 'mid')]
        if bad:
            why.append('준비표 빠짐·나쁨: ' + ', '.join(bad))

    # 2) 시장 지표(현황판 숫자판)
    bd = jl(f'{raw}/board.json')
    if not bd or 'indices' not in bd:
        unk.append('숫자판(board) 없음')
    else:
        ix = bd['indices']
        try:
            spx, ndx = float(ix['spx']['chg']), float(ix['ndx']['chg'])
            met.update(spx=spx, ndx=ndx)
            add(abs(spx) >= TH['spx_pct'], f'S&P 500 {spx:+.2f}% (문턱 ±{TH["spx_pct"]}%)')
            add(abs(ndx) >= TH['ndx_pct'], f'나스닥 100 {ndx:+.2f}% (문턱 ±{TH["ndx_pct"]}%)')
        except Exception:
            unk.append('S&P 500·나스닥 변화')
        try:
            sp = ix['vix']['spark']
            v1, v0 = float(sp[-1]), float(sp[-2])
            met.update(vix=v1, vix_pt=round(v1 - v0, 2))
            add(abs(v1 - v0) >= TH['vix_pt'], f'VIX {v0}→{v1} ({v1 - v0:+.2f}pt, 문턱 ±{TH["vix_pt"]})')
            add((v0 < TH['vix_level']) != (v1 < TH['vix_level']), f'VIX가 {TH["vix_level"]:.0f}선을 건넘({v0}→{v1})')
        except Exception:
            unk.append('VIX')
        try:
            sp = ix['us10y']['spark']
            bp = round((float(sp[-1]) - float(sp[-2])) * 100, 1)
            met['us10y_bp'] = bp
            add(abs(bp) >= TH['us10y_bp'], f'10년물 {bp:+.1f}bp (문턱 ±{TH["us10y_bp"]:.0f}bp)')
        except Exception:
            unk.append('10년물')
        try:
            dx = float(ix['dxy']['chg'])
            met['dxy'] = dx
            add(abs(dx) >= TH['dxy_pct'], f'달러인덱스 {dx:+.2f}% (문턱 ±{TH["dxy_pct"]}%)')
        except Exception:
            unk.append('달러인덱스')

    pe = prev_edition(ed)
    if not pe:
        why.append('지난 판 없음')
        pe = {}
    pn = pe.get('needles') or {}

    # 3) Picker 국면·위험 단계·권고 노출
    mt = jl(f'{raw}/market_turn.json') or jl(os.path.join(ROOT, 'chart', 'data', 'market_turn.json'))
    tr = (mt or {}).get('turn') or {}
    if not tr:
        unk.append('Picker 꼭지·바닥')
    else:
        band, pb = tr.get('top_band'), (pn.get('risk') or {}).get('label')
        met.update(top_band=band, top_score=tr.get('top_score'), phase=tr.get('phase'), exposure=tr.get('exposure'))
        add(band != pb, f'Picker 위험 단계 바뀜 {pb}→{band}')
        try:
            import re
            m = re.search(r'권고 노출 (\d+)%', (pn.get('risk') or {}).get('note', ''))
            if m:
                d = abs(int(tr.get('exposure')) - int(m.group(1)))
                add(d >= TH['exposure_pp'], f'Picker 권고 노출 {m.group(1)}→{tr.get("exposure")}%')
        except Exception:
            unk.append('Picker 권고 노출')

    # 4) 풍향계 백분위
    w = jl(f'{raw}/wind.json')
    try:
        p1, p0 = int(w['pct3y'][-1]), int((pn.get('direction') or {}).get('pct'))
        met['wind_pct'] = p1
        add(abs(p1 - p0) >= TH['wind_pct'], f'풍향계 백분위 {p0}→{p1}')
    except Exception:
        unk.append('풍향계 백분위')

    # 5) 모델: 지난 미국 장 체결·조건 주문 발동, 손절 근처, 보유 종목 실적
    st = jl(os.path.join(ROOT, 'core', 'model', 'state.json'), {})
    us = st.get('last_date')
    try:
        fills = [json.loads(l) for l in open(os.path.join(ROOT, 'core', 'model', 'trades.jsonl'), encoding='utf-8') if l.strip()]
        fills = [f for f in fills if f.get('date') == us]
        met['fills'] = len(fills)
        add(bool(fills), f'{us} 체결 {len(fills)}건(' + ', '.join(f"{f['model']} {f['t']} {f['side']}" for f in fills[:6]) + ')')
    except Exception:
        unk.append('체결 장부')
    view = jl(os.path.join(ROOT, 'core', 'model', 'view.json'), {})
    cards = jl(os.path.join(ROOT, 'core', 'model', 'cards.json'), {})
    held = set()
    for mid, v in (view.get('models') or {}).items():
        for r in v.get('pos', []):
            held.add(r['t'])
            try:
                stop = ((cards.get(mid) or {}).get(r['t']) or {}).get('stop')
                stop = float(stop) if stop not in (None, '') else None
                if stop and r.get('px') and (float(r['px']) - stop) / float(r['px']) * 100 <= TH['stop_gap_pct']:
                    why.append(f'{mid} {r["t"]} 손절 종가 {stop} 근처(현재 {r["px"]})')
            except (TypeError, ValueError):
                pass
        for o in v.get('orders', []):
            if o.get('cond'):
                held.add(o['t'])  # 조건 주문 걸린 종목도 실적이면 3인
    p = jl(f'{raw}/paper.json', {})
    er = (p or {}).get('earnings') or {}
    rep = {r.get('ticker') for r in er.get('reported', []) if isinstance(r, dict)}
    up = {u.get('ticker') for u in er.get('upcoming', []) if isinstance(u, dict) and str(u.get('date', ''))[:10] <= (dt.date.fromisoformat(ed) + dt.timedelta(days=1)).isoformat()}
    hit = sorted((rep | up) & held - {None})
    met['earn_held'] = hit
    add(bool(hit), f'보유·조건 종목 실적: {", ".join(hit)}')
    if not p:
        unk.append('Paper 실적')

    # 6) 지난 판 반증 조건이 오늘 기한
    for f in pe.get('falsifiers', []) or []:
        if str(f.get('by', ''))[:10] and str(f.get('by'))[:10] <= ed:
            why.append(f'지난 판 반증 조건 기한 도래: {f.get("text", "")[:60]}')
            break

    if unk:
        why.append('확인 못 함(안전하게 3인): ' + ', '.join(unk))
    return {'quiet': not why, 'why': why, 'unknown': unk, 'metrics': met}


def compare(ed):
    a = jl(os.path.join(B, 'memos', ed, 'edition.json')) or jl(os.path.join(B, 'editions', f'{ed}.json'))
    b = jl(os.path.join(B, 'memos', ed, 'shadow', 'edition.json'))
    oa = jl(os.path.join(B, 'orders', f'{ed}.json'), [])
    ob = jl(os.path.join(B, 'memos', ed, 'shadow', 'orders.json'), [])
    if not a or not b:
        print('비교할 판 없음(조용한 판 또는 그림자 판)')
        return 1
    diff = []
    sa, sb = a.get('stance'), b.get('stance')
    if sa != sb and not (sa in STANCE and sb in STANCE and abs(STANCE.index(sa) - STANCE.index(sb)) <= 0):
        diff.append(f'국면 {sa} ↔ 그림자 {sb}')
    for m in ('m1', 'm2'):
        try:
            d = abs(float((a.get('exposure') or {}).get(m)) - float((b.get('exposure') or {}).get(m)))
            if d > 10:
                diff.append(f'{m} 노출 {a["exposure"][m]} ↔ {b["exposure"][m]} ({d:.0f}%p)')
        except (TypeError, ValueError):
            pass
    key = lambda os_: {(o.get('model'), o.get('t'), o.get('side')) for o in (os_ or []) if isinstance(o, dict) and o.get('t')} | \
        {(o.get('model'), 'cancel', o.get('cancel')) for o in (os_ or []) if isinstance(o, dict) and o.get('cancel')}
    ka, kb = key(oa if isinstance(oa, list) else oa.get('orders', [])), key(ob if isinstance(ob, list) else ob.get('orders', []))
    if ka != kb:
        diff.append(f'주문 다름: 조용한 판만 {sorted(map(str, ka - kb))[:6]} · 그림자만 {sorted(map(str, kb - ka))[:6]}')
    row = {'kind': 'compare', 'ed': ed, 'at': dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec='seconds'),
           'same': not diff, 'diff': diff}
    open(LOG, 'a', encoding='utf-8').write(json.dumps(row, ensure_ascii=False) + '\n')
    print(json.dumps(row, ensure_ascii=False, indent=1))
    if diff:
        json.dump({'at': row['at'], 'ed': ed, 'reason': '; '.join(diff)[:400],
                   'note': '그림자 3인 판과 달라 조용한 길을 멈춤 — 지휘 본부가 문턱을 고치거나 이 파일을 지워 다시 켬'},
                  open(OFF, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        return 4
    return 0


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    ed = sys.argv[1]
    if '--compare' in sys.argv:
        sys.exit(compare(ed))
    r = judge(ed)
    r.update(kind='judge', ed=ed, path='quiet' if r['quiet'] else 'full', shadow=bool(r['quiet'] and ed <= SHADOW_UNTIL),
             at=dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec='seconds'))
    if '--dry' not in sys.argv:
        rows = [x for x in log_rows() if not (x.get('kind') == 'judge' and x.get('ed') == ed)]
        open(LOG, 'w', encoding='utf-8').write(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in rows + [r]))
    print(json.dumps(r, ensure_ascii=False, indent=1))
    print('→ ' + ('조용한 날: 분석가 1명 + 의장 확인' + (' (그림자 3인 판도 만듦)' if r['shadow'] else '') if r['quiet'] else '3인 협의'))
    sys.exit(0 if r['quiet'] else 3)


if __name__ == '__main__':
    main()
