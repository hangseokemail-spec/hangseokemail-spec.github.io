#!/usr/bin/env python3
"""Seok's Bridge 날짜별 포트 변화 표 만들기 (토큰 0, 바깥 호출 없음).

core/model 장부만 읽어 desk/ 의 Model Book '날짜별 포트 변화' 표가 읽는 파일을 만든다.
  입력  core/model/models.json · nav.json · trades.jsonl · view.json · state.json  (읽기만)
        desk/data/port_table.json (있으면 — 지난 날의 실제 비중 기록을 이어 간다)
  출력  desk/data/port_table.json

방법
  - 행 = nav.json 의 날짜(미국 거래일). 첫 줄은 출발일(전부 현금).
  - 보유 수량·현금은 trades.jsonl 체결을 날짜순으로 쌓아 다시 만든다(매수: 현금 −금액−비용, 매도: +금액−비용, 배당: +금액).
  - 비중: 그날이 view.json 의 asof 면 엔진이 매긴 종가 비중 그대로(src=view). 그 전 날은 지난번에 이 도구가
    남긴 실제 비중을 이어 쓰고, 그것도 없으면 '마지막 체결가 × 수량'을 그날 총자산(nav)에 맞춰 나눈 어림값(src=rebuild, 화면에 ≈).
  - 수익률: 모델·S&P 500(SPY, 배당 재투자) 모두 nav.json 에서. 값이 없으면 null(화면에 '—').
  - 모델 포트만 쓴다. 개인 계좌·My Book 자료는 읽지 않는다.

사용  python3 core/bridge/port_table.py          쓰기
      python3 core/bridge/port_table.py --check  쓰지 않고 요약만 출력
"""
import datetime as dt
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MD = os.path.join(ROOT, 'core', 'model')
OUT = os.path.join(ROOT, 'desk', 'data', 'port_table.json')


def jload(p, d=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return d


def r2(x, n=2):
    return None if x is None else round(x, n)


def pct(a, b):
    """a/b − 1 (%)."""
    if a is None or b in (None, 0):
        return None
    return round((a / b - 1) * 100, 2)


def main():
    cfg = jload(os.path.join(MD, 'models.json'))
    nav = jload(os.path.join(MD, 'nav.json'))
    view = jload(os.path.join(MD, 'view.json'), {}) or {}
    cards = jload(os.path.join(MD, 'cards.json'), {}) or {}
    if not cfg or not nav or not nav.get('dates'):
        sys.exit('모델 장부(models.json·nav.json)가 비어 있음')
    trades = []
    tp = os.path.join(MD, 'trades.jsonl')
    if os.path.exists(tp):
        with open(tp, encoding='utf-8') as f:
            trades = [json.loads(l) for l in f if l.strip()]
    cash_like = set(cfg.get('cash_like', []))
    base_cash = float(cfg['base']['cash'])
    dates = nav['dates']
    old = jload(OUT, {}) or {}
    asof = view.get('asof')

    out = {
        '_설명': '날짜별 포트 변화 표(core/bridge/port_table.py가 core/model 장부에서 만든다). 모델 포트만. '
                 'w=그날 종가 비중%, src=view(엔진 평가)|kept(지난 기록)|exact(종목 0~1개라 정확)|rebuild(체결가 어림), 수익률 %.',
        'made': dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'),
        'asof': asof,
        'base': cfg['base']['date'],
        'models': {},
    }
    spy = nav.get('spy') or []
    for m in cfg['models']:
        mid = m['id']
        series = nav.get(mid) or []
        expo = (nav.get('expo') or {}).get(mid) or []
        tr = sorted((t for t in trades if t.get('model') == mid), key=lambda t: t['date'])
        names = {t: (c.get('name') if isinstance(c, dict) else None) for t, c in (cards.get(mid) or {}).items() if t != 'closed'}
        old_rows = {r['date']: r for r in ((old.get('models') or {}).get(mid) or {}).get('rows', [])}
        sh, cash, last_px = {}, base_cash, {}
        ti, prev_w, prev_sh, rows = 0, {}, {}, []
        for i, d in enumerate(dates):
            day_tr = []
            while ti < len(tr) and tr[ti]['date'] <= d:
                t = tr[ti]
                ti += 1
                if t['date'] < dates[0]:
                    continue
                day_tr.append(t)
                if t['side'] == 'buy':
                    sh[t['t']] = sh.get(t['t'], 0) + t['shares']
                    cash -= t['value'] + (t.get('fee') or 0)
                    last_px[t['t']] = t['price']
                elif t['side'] == 'sell':
                    sh[t['t']] = sh.get(t['t'], 0) - t['shares']
                    cash += t['value'] - (t.get('fee') or 0)
                    last_px[t['t']] = t['price']
                    if sh[t['t']] <= 1e-9:
                        sh.pop(t['t'], None)
                elif t['side'] == 'div':
                    cash += t['value']
            v = series[i] if i < len(series) else None
            hold, src = [], 'rebuild'
            vm = (view.get('models') or {}).get(mid) if d == asof else None
            if vm and v:
                # 엔진이 매긴 그날 종가 비중(분할도 반영된 수량)
                src = 'view'
                cash_now = vm.get('cash', cash)
                sh = {p['t']: p['sh'] for p in vm.get('pos', [])}
                for p in vm.get('pos', []):
                    last_px[p['t']] = p['px']
                hold = [{'t': p['t'], 'sh': p['sh'], 'w': r2(p['w']), 'px': p.get('px')} for p in vm.get('pos', [])]
                if abs(cash_now - cash) > 1:
                    print(f'{m["name"]} {d}: 체결로 다시 만든 현금 {cash:,.2f}와 엔진 현금 {cash_now:,.2f}가 다름 — 엔진 값을 씀')
                cash = cash_now
            elif d in old_rows and old_rows[d].get('src') in ('view', 'kept') and old_rows[d].get('hold') is not None \
                    and {h['t']: h['sh'] for h in old_rows[d]['hold']} == {k: x for k, x in sh.items()}:
                src = 'kept'
                hold = [dict(h) for h in old_rows[d]['hold']]
                for h in hold:
                    if h.get('px'):
                        last_px[h['t']] = h['px']
                if old_rows[d].get('cash') is not None:
                    cash = old_rows[d]['cash']
            elif v:
                # 체결가 × 수량 어림을 그날 총자산에 맞춘다(종목이 하나뿐이면 정확)
                stock_val = v - cash
                raw = {t: x * last_px.get(t, 0) for t, x in sh.items()}
                tot = sum(raw.values())
                k = stock_val / tot if tot > 0 else 0
                hold = [{'t': t, 'sh': x, 'w': r2(100 * raw[t] * k / v)} for t, x in sh.items()]
                if len(sh) <= 1:
                    src = 'exact'  # 종목이 없거나 하나면 어림이 아니라 정확
            hold.sort(key=lambda h: -(h['w'] or 0))
            for h in hold:
                h['cash_like'] = h['t'] in cash_like
                if names.get(h['t']):
                    h['name'] = names[h['t']]
            w_now = {h['t']: h['w'] for h in hold}
            sh_now = {h['t']: h['sh'] for h in hold}
            # 그날 바뀐 종목(수량 기준)
            changes = []
            for t in sorted(set(prev_sh) | set(sh_now)):
                a, b = prev_sh.get(t, 0), sh_now.get(t, 0)
                if abs(b - a) < 1e-9:
                    continue
                buy = sum(x['value'] for x in day_tr if x['t'] == t and x['side'] == 'buy')
                sell = sum(x['value'] for x in day_tr if x['t'] == t and x['side'] == 'sell')
                kind = 'new' if a == 0 else 'out' if b == 0 else 'add' if b > a else 'cut'
                if not buy and not sell:
                    kind = 'split'  # 체결 없이 수량만 바뀜(분할)
                changes.append({'t': t, 'kind': kind, 'd_sh': r2(b - a, 4), 'sh': b, 'w': w_now.get(t, 0.0),
                                'w_prev': prev_w.get(t, 0.0), 'buy': r2(buy) or None, 'sell': r2(sell) or None,
                                'cash_like': t in cash_like, 'name': names.get(t)})
            changes.sort(key=lambda c: (c['kind'] == 'split', -abs((c['w'] or 0) - (c['w_prev'] or 0))))
            divs = round(sum(x['value'] for x in day_tr if x['side'] == 'div'), 2)
            eds = sorted({x['edition'] for x in day_tr if x.get('edition')})
            fee = round(sum(x.get('fee') or 0 for x in day_tr), 2)
            p = series[i - 1] if 0 < i <= len(series) else None
            sp, sp0 = (spy[i] if i < len(spy) else None), (spy[i - 1] if 0 < i <= len(spy) else None)
            rows.append({
                'date': d,
                'src': src,
                'nav': r2(v),
                'cash': r2(cash),
                'cash_w': r2(100 * cash / v) if v else None,
                'expo': expo[i] if i < len(expo) else None,
                'day': pct(v, p) if i else None,
                'cum': pct(v, series[0]) if series else None,
                'spy_day': pct(sp, sp0) if i else None,
                'spy_cum': pct(sp, spy[0]) if spy else None,
                'editions': eds,
                'fee': fee or None,
                'div': divs or None,
                'changes': changes,
                'hold': hold,
            })
            prev_w, prev_sh = w_now, sh_now
        # 마지막 줄 수량이 엔진 상태와 맞는지(맞지 않으면 알림만)
        stp = jload(os.path.join(MD, 'state.json'), {}) or {}
        st_pos = {t: p['sh'] for t, p in ((stp.get('models') or {}).get(mid) or {}).get('pos', {}).items()}
        if rows and stp.get('last_date') == rows[-1]['date'] and st_pos != {h['t']: h['sh'] for h in rows[-1]['hold']}:
            print(f'{m["name"]}: 다시 만든 보유와 state.json 보유가 다름 — 확인 필요')
        rows.reverse()  # 최근이 위
        out['models'][mid] = {'name': m['name'], 'ko': m.get('ko'), 'rows': rows}

    for mid, x in out['models'].items():
        r = x['rows'][0]
        print(f"{x['name']}: {len(x['rows'])}줄 · 최근 {r['date']} 누적 {r['cum']}% · 바뀐 종목 {len(r['changes'])} · 보유 {len(r['hold'])}")
    if '--check' in sys.argv:
        return
    if {k: v for k, v in old.items() if k != 'made'} == {k: v for k, v in out.items() if k != 'made'}:
        print('바뀐 것 없음:', os.path.relpath(OUT, ROOT))  # 같은 내용이면 다시 쓰지 않는다(커밋·배포 군더더기 방지)
        return
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write('\n')
    print('씀:', os.path.relpath(OUT, ROOT))


if __name__ == '__main__':
    main()
