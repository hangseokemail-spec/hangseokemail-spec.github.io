#!/usr/bin/env python3
"""실적 레이더 → 받는 곳 고리 점검 (2026-12-20, 석스님 "이 고리가 아주 매끄럽게 유기적으로 연결되어야 … 동일한 오류 또 발생하지 않도록 꼼꼼하게").

토큰 0, 표준 라이브러리만. 서버 radar-flow-check가 radar-rebuild·radar-briefs·seokonomy-pack 뒤와 하루 두 번 돌려,
공개 파일끼리 '같은 숫자·같은 문장'인지와 12/20에 고친 다섯 가지(P0)가 다시 깨지지 않았는지를 값으로 본다.
결과는 core/ops/radar_flow.json, 새로 끊긴 고리만 전략실 편지 한 장(같은 끊김으로 되풀이하지 않음). 준비표(core/fresh/ready.py radar_flow)가 이 파일을 읽는다.

  python3 core/radar/flow_check.py --hub . [--site <TOP100 저장소 폴더>] [--out core/ops/radar_flow.json] [--no-letter]

고리마다 ok(이어짐) / warn(약함 — 곧 따라올 시차) / bad(끊김):
  fresh       넘김 묶음(radar/handoff.json)이 72시간 넘게 안 바뀜
  leak        공개 파일에 판정 태그·라벨·주가 반응 해석이 남음(12/15 결정) — 레이더 자료(index.html R)·handoff·crosscheck·TOP100 radar_link·12/20 뒤 석코노미 묶음
  order       판정·신호가 최종 숫자와 어긋남(빌드의 일치 점검 결과 R.consistency) — P0 '숫자 확정 뒤 판정'
  quarter     숫자 분기 말이 콜보다 뒤이거나 QWIN(80)일 넘게 앞(다른 분기 숫자가 붙음) — P0 '분기 오결합'
  promise     숫자 대조 없는 '넘김' 줄이 묶음에 있거나, 판정 근거에 약속이 있는데 숫자 줄이 없음 — P0 "근거 없는 '넘김'"
  reaction    장 전 발표인데 기준 종가가 발표일, 덜 찬 5일 값이 묶음에 실림 — P0 '주가 반응'
  handoff     묶음의 회사마다 분기·콜 날짜·숫자·문장이 레이더 자료와 같음
  top100      TOP100 radar_link.json의 분기·콜 날짜·매출·성장률이 레이더 자료와 같음(레이더보다 먼저 만들어진 파일이면 warn)
  seokonomy   최신 석코노미 묶음의 그 주 새 카드 숫자·문장이 handoff와 같음(묶음이 먼저 만들어졌으면 warn)
  briefs      브리프 실적 탭 요지(radar/briefs.json)가 최근 7일 콜을 따라옴(없으면 warn — 화면은 handoff 줄로 나옴)
"""
import datetime as dt
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import events  # noqa: E402
import stage0  # noqa: E402
from rules import QWIN, svd_kind  # noqa: E402

KST = dt.timezone(dt.timedelta(hours=9))
NUM_KEYS = ('revenue', 'rev_yoy', 'rev_yoy_prev', 'gm', 'op_margin', 'eps', 'period_end')
JUDGE = ('좋아짐', '나빠짐', '섞임')


def jl(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:  # noqa: BLE001
        return d


def _date(s):
    try:
        return dt.date.fromisoformat(str(s)[:10])
    except Exception:  # noqa: BLE001
        return None


def _ts(s):
    try:
        t = dt.datetime.fromisoformat(str(s))
        return t if t.tzinfo else t.replace(tzinfo=KST)
    except Exception:  # noqa: BLE001
        return None


def _labels(o, path=''):
    """아무 깊이에서나 판정 라벨·태그·반응 해석이 값으로 남은 자리."""
    out = []
    if isinstance(o, dict):
        for k, v in o.items():
            if k == 'label' and v in JUDGE:
                out.append(path + '.label')
            elif k == 'tag' and v in ('good', 'bad', 'mixed'):
                out.append(path + '.tag')
            elif k == 'read' and isinstance(v, str) and v:
                out.append(path + '.read')
            else:
                out += _labels(v, f'{path}.{k}' if path else str(k))
    elif isinstance(o, list):
        for i, v in enumerate(o):
            t = (v.get('t') or v.get('ticker')) if isinstance(v, dict) else None
            out += _labels(v, f'{path}[{t or i}]')
    return out


def check(hub, site=None, now=None):
    now = now or dt.datetime.now(KST)
    today = now.date()
    res = []

    def add(key, name, state, detail, fix):
        res.append({'key': key, 'name': name, 'state': state, 'detail': detail[:400], 'fix': fix})

    R = events.read_R(os.path.join(hub, 'radar', 'index.html')) or {}
    C = R.get('companies') or {}
    h = jl(os.path.join(hub, 'radar', 'handoff.json'), {}) or {}
    items = h.get('items') or []
    hb = _ts(h.get('built'))
    rb = _ts(R.get('rebuilt_at') or R.get('built_at'))

    # fresh
    age = (now - hb).total_seconds() / 3600 if hb else None
    add('fresh', '넘김 묶음이 새로 만들어지고 있음', 'bad' if (age is None or age > 72) else 'ok',
        f'{age:.0f}시간 전 · {len(items)}곳' if age is not None else 'radar/handoff.json 없음',
        'radar-rebuild가 도는지(core/ops 실행 기록), 멈춤 편지가 hq 받은함에 있는지 본다')

    # leak
    lk = [('레이더 자료', x) for x in stage0.leaks(R)] if R else [('레이더 자료', '읽지 못함')]
    lk += [('handoff', x) for x in _labels(items)]
    lk += [('crosscheck', x) for x in _labels((jl(os.path.join(hub, 'radar', 'crosscheck.json'), {}) or {}).get('items') or [])]
    rl = jl(os.path.join(site, 'data', 'radar_link.json'), None) if site else None
    if isinstance(rl, dict):
        lk += [('TOP100 radar_link', x) for x in _labels(rl.get('companies') or {})]
    packs = sorted(glob.glob(os.path.join(hub, 'core', 'seokonomy', 'week', '*-pack.json')))
    pk = jl(packs[-1], {}) if packs else {}
    if pk and str(pk.get('made') or '') >= '2026-12-21':   # 고치기 전에 만든 묶음(12/12·12/19)은 이미 낸 호의 재료라 그대로 둠
        lk += [('석코노미 묶음', x) for x in _labels(pk.get('earnings') or {})]
    add('leak', '공개 파일에 판정이 새지 않음(12/15 결정)', 'bad' if lk else 'ok',
        f'{len(lk)}곳' + (' — ' + ', '.join(f'{a} {b}' for a, b in lk[:8]) if lk else ''),
        'core/radar/rebuild.py 3-1(stage0.strip)·events.handoff·crosscheck.brief가 판정 칸을 싣지 않는지 본다')

    # order
    cs = R.get('consistency')
    add('order', '판정·신호가 최종 숫자로 계산됨', 'warn' if cs is None else ('ok' if cs.get('ok') else 'bad'),
        '빌드에 일치 점검 결과가 없음(고치기 전 빌드)' if cs is None else ('모두 맞음' if cs.get('ok') else ' / '.join(cs.get('bad') or [])),
        'core/radar/v2_build.py close_out — 숫자를 바꾸는 단계가 finalize 뒤로 새로 생기지 않았는지 본다')

    # quarter
    qb = []
    for t, co in C.items():
        if co.get('status') != 'reported':
            continue
        n = co.get('numbers') or {}
        cd = _date(co.get('call_date'))
        for k in ('period_end', 'period_end_yf'):
            pe = _date(n.get(k))
            if pe and cd and not (0 <= (cd - pe).days <= QWIN):
                qb.append(f'{t} {k} {pe} ↔ 콜 {cd}')
    add('quarter', '숫자가 콜과 같은 분기 것임', 'bad' if qb else 'ok', f'{len(qb)}곳' + (' — ' + ', '.join(qb[:6]) if qb else ''),
        'core/radar/rules.py QWIN·coverage.yf_quarter·v2_build.sec_quarter·code_cards 8-K 맞댐을 본다')

    # promise
    pb = [f"{x.get('t')} 묶음에 숫자 없는 줄" for x in items for r in x.get('said_vs_done') or []
          if r.get('guided') in (None, '') or r.get('actual') in (None, '')]
    for t, co in C.items():
        why = (co.get('verdict') or {}).get('why') or []
        if any(str(w).startswith(('약속보다 잘함', '약속 못 미침')) for w in why) and not co.get('tenq') \
                and not any(svd_kind(r) == 'num' for r in co.get('said_vs_done') or []):
            pb.append(f'{t} 판정 근거에 숫자 대조 없는 약속')
    # 첫 화면 '새로 들어온 분석'(radar/updates.json)의 어닝콜 줄이 지금 판정 문장과 같은가 — 옛 '넘김' 문장이 남지 않게
    for e in (jl(os.path.join(hub, 'radar', 'updates.json'), {}) or {}).get('events') or []:
        co = C.get(e.get('t')) or {}
        if e.get('kind') == 'call' and co.get('card') != 'code' and e.get('fq') == co.get('fq') and e.get('call_date') == co.get('call_date'):
            line = (co.get('verdict') or {}).get('line')
            if line and e.get('line') != line:
                pb.append(f"{e.get('t')} 새 분석 줄이 옛 문장")
    add('promise', "근거 없는 '넘김'이 판정·묶음·새 분석 줄에 없음", 'bad' if pb else 'ok', f'{len(pb)}곳' + (' — ' + ', '.join(pb[:6]) if pb else ''),
        'v2_build.api_verdict·events.handoff가 rules.svd_kind == num 줄만 쓰는지 본다')

    # reaction
    rx_bad = []
    n_ses = 0
    for t, co in C.items():
        rx = co.get('reaction') or {}
        if rx.get('session'):
            n_ses += 1
        if rx.get('session') in ('bmo', 'dmh') and rx.get('base_date') and rx['base_date'] >= str(co.get('call_date'))[:10]:
            rx_bad.append(f'{t} 장 전 발표인데 기준 종가가 발표일')
        if rx.get('session') == 'amc' and rx.get('base_date') and rx['base_date'] > str(co.get('call_date'))[:10]:
            rx_bad.append(f'{t} 기준 종가가 발표일 뒤')
    rx_bad += [f"{x.get('t')} 묶음에 덜 찬 5일 값" for x in items if (x.get('reaction') or {}).get('d5_partial') and (x.get('reaction') or {}).get('d5') is not None]
    unk = [str(x.get('t')) for x in items if (x.get('reaction') or {}).get('d1') is not None and not (x.get('reaction') or {}).get('session')]
    n_rx = sum(1 for co in C.values() if (co.get('reaction') or {}).get('d1') is not None)
    add('reaction', '주가 반응이 발표 시각에 맞는 날로 계산됨', 'bad' if rx_bad else 'ok',
        (f'{len(rx_bad)}곳 — ' + ', '.join(rx_bad[:6]) if rx_bad else f'발표 시각을 아는 곳 {n_ses}/{n_rx}(모르는 곳은 장 마감 뒤로 가정)'
         + (' · 최근 묶음 중 모르는 곳: ' + ', '.join(unk[:8]) if unk else '')),
        'core/radar/build.py session_of·reaction, events.handoff의 d5_partial 처리를 본다')

    # handoff ↔ 레이더 자료
    hd = []
    for x in items:
        co = C.get(x.get('t'))
        if not co:
            hd.append(f"{x.get('t')} 레이더 자료에 없음")
            continue
        n = co.get('numbers') or {}
        df = [k for k in ('fq', 'call_date') if x.get(k) != co.get(k)]
        df += [k for k in NUM_KEYS if (x.get('numbers') or {}).get(k) != n.get(k)]
        if (x.get('verdict') or {}).get('line') != (co.get('verdict') or {}).get('line'):
            df.append('문장')
        if df:
            hd.append(f"{x.get('t')}({'·'.join(df)})")
    add('handoff', '넘김 묶음 = 레이더 자료(분기·숫자·문장)', 'bad' if hd else 'ok', f'{len(items)}곳 중 다름 {len(hd)}곳' + (' — ' + ', '.join(hd[:6]) if hd else ''),
        'radar/index.html과 radar/handoff.json이 같은 rebuild 회차에서 나왔는지(둘 중 하나만 커밋됐는지) 본다')

    # TOP100
    if isinstance(rl, dict):
        tb, lb = [], _ts(rl.get('built') or rl.get('asof'))
        for t, r in (rl.get('companies') or {}).items():
            co = C.get(t)
            if not co or not isinstance(r, dict) or r.get('status') != 'reported' or co.get('status') != 'reported':
                continue
            n = co.get('numbers') or {}
            df = [k for k, a, b in (('분기', r.get('fq'), co.get('fq')), ('콜 날짜', r.get('call'), co.get('call_date')),
                                    ('매출', (r.get('num') or {}).get('revenue'), n.get('revenue')),
                                    ('성장률', (r.get('num') or {}).get('rev_yoy'), n.get('rev_yoy'))) if a != b]
            if df:
                tb.append(f"{t}({'·'.join(df)})")
        stale = bool(lb and rb and lb < rb)
        add('top100', 'TOP100 레이더 연결 = 레이더 자료', 'ok' if not tb else ('warn' if stale else 'bad'),
            f'다름 {len(tb)}곳' + (' — ' + ', '.join(tb[:6]) if tb else '') + (' · TOP100 파일이 레이더보다 먼저 만들어짐(곧 따라옴)' if tb and stale else ''),
            'TOP100 top100-fund(radar_link.py)가 radar/index.html 바뀐 뒤 돌았는지 본다')

    # 석코노미
    if pk:
        new = (pk.get('earnings') or {}).get('new') or []
        by = {(x.get('t'), str(x.get('call_date'))[:10]): x for x in items}
        sb = []
        for c in new:
            x = by.get((c.get('t'), str(c.get('call_date'))[:10]))
            if not x:
                continue
            df = [k for k in ('revenue', 'rev_yoy', 'eps') if (c.get('numbers') or {}).get(k) != (x.get('numbers') or {}).get(k)]
            if c.get('verdict') != (x.get('verdict') or {}).get('line'):
                df.append('문장')
            if df:
                sb.append(f"{c.get('t')}({'·'.join(df)})")
        pm = _ts(pk.get('made'))
        stale = bool(pm and hb and pm < hb)
        closed = bool(pm and (now - pm).days >= 2)   # 이미 낸 호의 묶음은 다시 만들지 않으므로 끊김으로 세지 않음
        add('seokonomy', f"석코노미 묶음({pk.get('sat')}) = 넘김 묶음", 'ok' if not sb else ('warn' if (stale or closed) else 'bad'),
            f'그 주 새 카드 {len(new)}곳 중 다름 {len(sb)}곳' + (' — ' + ', '.join(sb[:6]) if sb else '')
            + (' · 묶음이 레이더 갱신보다 먼저 만들어짐' if sb and stale else ''),
            '토 07:15 radar-rebuild → 07:50 seokonomy-pack-sat 회차가 돌았는지 본다(12/20 결정 C). 집필 뒤 바뀐 숫자는 core/seokonomy/check/earn-<토>.json(일 04:50)')

    # briefs
    bf = jl(os.path.join(hub, 'radar', 'briefs.json'), {}) or {}
    have = {(x.get('ticker'), str(x.get('call_date'))[:10]) for x in bf.get('items') or [] if x.get('lines')}
    wk = [x for x in items if _date(x.get('call_date')) and 0 <= (today - _date(x['call_date'])).days <= 7]
    nob = [x['t'] for x in wk if (x['t'], str(x['call_date'])[:10]) not in have]
    add('briefs', '브리프 실적 탭 요지(최근 7일 콜)', 'warn' if nob else 'ok', f'최근 7일 {len(wk)}곳 중 요지 없음 {len(nob)}곳' + (f" ({', '.join(nob)})" if nob else ''),
        'radar-briefs(monthly.py --briefs)가 radar/index.html 바뀐 뒤 돌았는지 본다')

    # v3 — 회사 화면이 넘김 묶음과 같은 콜을 보여 주나(12/22 — 3판 만들기가 실패하면 옛 판으로 남는데 아무 데도 안 보이던 것)
    pg = (jl(os.path.join(hub, 'radar', 'v3', 'pages.json'), {}) or {}).get('pages') or {}
    vb = [x['t'] for x in items if x['t'] in pg and str((pg[x['t']] or {}).get('call_date') or '')[:10] != str(x.get('call_date') or '')[:10]]
    add('v3', '회사 화면(radar/v3)이 넘김 묶음과 같은 콜', 'warn' if (vb or not pg) else 'ok',
        'radar/v3/pages.json 없음' if not pg else f'{len(items)}곳 중 다름 {len(vb)}곳' + (f" ({', '.join(vb[:12])})" if vb else ''),
        'radar-rebuild의 3판 단계가 실패했는지(hq 편지 radar-rebuild-3판실패) 본다')

    worst = 'bad' if any(r['state'] == 'bad' for r in res) else ('warn' if any(r['state'] == 'warn' for r in res) else 'ok')
    return {'v': 2, 'at': now.isoformat(timespec='minutes'), 'radar_built': R.get('rebuilt_at') or R.get('built_at'), 'handoff_built': h.get('built'), 'state': worst,
            'about': 'core/radar/flow_check.py — 실적 레이더 → 브리프·석코노미·TOP100 고리와 12/20 P0 고침 다섯 가지 재발 점검(토큰 0)', 'checks': res}


def main(A=None):
    A = list(sys.argv[1:] if A is None else A)
    arg = lambda k, d=None: A[A.index(k) + 1] if k in A and A.index(k) + 1 < len(A) else d
    hub = arg('--hub', os.path.normpath(os.path.join(HERE, '..', '..')))
    now = dt.datetime.now(KST)
    out = check(hub, arg('--site'), now)
    path = arg('--out', os.path.join(hub, 'core', 'ops', 'radar_flow.json'))
    prev = jl(path, {}) or {}
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(out, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    was = {r['key'] for r in prev.get('checks') or [] if r.get('state') == 'bad'}
    new_bad = [r for r in out['checks'] if r['state'] == 'bad' and r['key'] not in was]
    if new_bad and '--no-letter' not in A:
        lp = os.path.join(hub, 'core', 'signal', 'hq', 'inbox', f'{now:%Y%m%d-%H%M}-radar-flow-끊김.md')
        os.makedirs(os.path.dirname(lp), exist_ok=True)
        body = '\n'.join(f"- {r['name']}: {r['detail']}\n  - 볼 곳: {r['fix']}" for r in new_bad)
        open(lp, 'w', encoding='utf-8').write(
            f'# 실적 레이더 고리 끊김 — {len(new_bad)}곳\n- 보낸 곳: 서버 radar-flow-check\n- 받는 곳: hq\n- 급함: 다음 정기\n- 종류: 막힘\n\n'
            f'레이더 → 받는 곳 고리 점검(core/radar/flow_check.py)에서 새로 끊긴 곳이 나왔다. 전체는 core/ops/radar_flow.json.\n\n{body}\n')
        print('hq 편지:', lp)
    mark = {'ok': '이어짐', 'warn': '약함', 'bad': '끊김'}
    print(f"레이더 고리 점검: {mark[out['state']]}")
    for r in out['checks']:
        print(f"  {mark[r['state']]:<3} {r['name']} — {r['detail']}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
