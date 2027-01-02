#!/usr/bin/env python3
"""실적 발표 당일 '쫓을 회사' 목록 — 12/18 석스님 "어닝콜 자료 바로바로 반영해줘".

레이더 회사(radar/v3/pages.json) 가운데 Finnhub 발표 달력(core/data/earnings_cal.json)에서
오늘(미 동부) 발표했거나 어제 장 뒤에 발표한 회사를 고르고, 아직 받지 못한 것만 남긴다.
  --stage press : 보도자료(digest/calls/live/<날짜>-<티커>/status.json stage press 이상)가 아직 없는 회사 → core/earnings/watch.py --sym
  --stage call  : 녹취 정리본(digest/calls/<날짜>-<티커>.json, 발표일~+1일)이 아직 없는 회사(레이더와 기업 TOP150) → core/earnings/collect.py --tickers
  --stage new   : 새로 지켜보기로 한 회사(chains.json scouts) 가운데 콜이 하나도 없는 곳, 한 번에 여덟 곳씩 돌아가며.
                   기업 TOP150에 있는데 콜이 하나도 없는 회사도 같은 줄에 선다(2027-01-02)
                   그리고 새 분기 숫자가 공시됐는데 그 분기의 콜이 없는 레이더 회사(12/29: 지스케일러, 루멘텀처럼 녹취가 늦거나 안 올라온 곳)를 다시 찾는다
  --stage late  : 그래도 녹취가 없는 회사 → 회사가 SEC에 낸 실적 보도자료(core/earnings/watch.py --latest)로 카드를 만든다
출력: 쉼표로 이은 티커 한 줄(없으면 빈 줄). --check 이면 쫓을 회사가 없을 때 0(작업표 skip_if용), 있으면 1.

  python3 core/radar/due_calls.py --hub . --ledger <seoks-ledger> --stage call [--check] [--now 2026-12-18T09:30+09:00]
"""
import argparse, datetime as dt, json, os, sys, zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import top_list  # noqa: E402

KST = dt.timezone(dt.timedelta(hours=9))
ET = dt.timezone(dt.timedelta(hours=-5))   # 미 동부 표준시(12~3월). 여름엔 한 시간 어긋나도 '오늘/어제' 판정엔 영향 거의 없음


def stale(hub, led):
    """가장 새 콜이 가장 새 분기 말보다 오래된 레이더 회사 → {티커: 분기 말}"""
    pages = set((json.load(open(os.path.join(hub, 'radar', 'v3', 'pages.json'), encoding='utf-8')).get('pages') or {}))
    try:
        num = json.load(open(os.path.join(led, 'radar', 'v2', 'numbers.json'), encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    call = {}
    for f in os.listdir(os.path.join(led, 'digest', 'calls')):
        if f.endswith('.json') and f[:2] == '20':
            call[f[11:-5]] = max(f[:10], call.get(f[11:-5], ''))
    out = {}
    for t in sorted(pages & set(num)):
        end = max([q.get('end') or '' for q in num[t].get('quarters') or []] or [''])
        if end and t in call and call[t] < end:
            out[t] = end
    return out


def due(hub, led, stage, now):
    if stage == 'late':
        live = os.path.join(led, 'digest', 'calls', 'live')
        have = os.listdir(live) if os.path.isdir(live) else []
        return [t for t, end in stale(hub, led).items() if not any(f[11:] == t and f[:10] > end and os.path.exists(os.path.join(live, f, 'press.json')) for f in have)]
    if stage == 'new':
        sc = json.load(open(os.path.join(hub, 'core', 'radar', 'chains.json'), encoding='utf-8')).get('scouts') or {}
        have = {f[11:-5] for f in os.listdir(os.path.join(led, 'digest', 'calls')) if f.endswith('.json')}
        todo = list(dict.fromkeys([t for t in sc if t not in have] + list(stale(hub, led)) + [t for t in top_list.tickers() if t not in have]))
        if len(todo) <= 8:
            return todo
        # 하루 두 번, 회차마다 다음 묶음. 티커로 묶음을 정해 두니 목록이 줄어도 차례가 튀지 않고, 묶음 안 차례는 날마다 섞여 못 받는 회사가 줄을 막지 않는다
        kst = now.astimezone(KST)
        turn, day = kst.toordinal() * 2 + (kst.hour >= 12), kst.date().isoformat()
        h = lambda x: zlib.crc32(x.encode())  # noqa: E731
        return sorted(todo, key=lambda t: ((h(t) % 8 - turn) % 8, h(t + day)))[:8]
    pages = json.load(open(os.path.join(hub, 'radar', 'v3', 'pages.json'), encoding='utf-8'))
    radar = set((pages.get('pages') or {}).keys())
    if stage == 'call':
        radar |= set(top_list.tickers())
    cal = json.load(open(os.path.join(hub, 'core', 'data', 'earnings_cal.json'), encoding='utf-8'))
    ix = {k: i for i, k in enumerate(cal.get('cols') or [])}
    today = now.astimezone(ET).date()
    out = []
    for r in cal.get('rows') or []:
        t, d, h = r[ix['symbol']], r[ix['date']], (r[ix['hour']] or '')
        if t not in radar:
            continue
        try:
            dd = dt.date.fromisoformat(d)
        except ValueError:
            continue
        if not (dd == today or (dd == today - dt.timedelta(days=1) and h != 'bmo')):
            continue
        if stage == 'press':
            st = os.path.join(led, 'digest', 'calls', 'live', f'{d}-{t}', 'status.json')
            try:
                if json.load(open(st, encoding='utf-8')).get('stage') in ('press', 'prepared'):
                    continue
            except (OSError, ValueError):
                pass
        else:
            have = any(os.path.exists(os.path.join(led, 'digest', 'calls', f'{(dd + dt.timedelta(days=k)).isoformat()}-{t}.json')) for k in (0, 1))
            if have:
                continue
        out.append(t)
    return sorted(set(out))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--hub', default='.')
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--stage', choices=['press', 'call', 'new', 'late'], default='call')
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--now', default='')
    a = ap.parse_args()
    now = dt.datetime.fromisoformat(a.now) if a.now else dt.datetime.now(dt.timezone.utc)
    L = due(a.hub, a.ledger, a.stage, now)
    print(','.join(L))
    if a.check:
        sys.exit(0 if not L else 1)


if __name__ == '__main__':
    main()
