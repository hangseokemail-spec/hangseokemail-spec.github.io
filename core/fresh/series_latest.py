#!/usr/bin/env python3
"""지표 풀 '마지막 한 줄' 내보내기 — 클라우드 세션 읽기 다리 (2026-12-19, fresh-alert 편지 B).

까닭: 지표 장부(core/data/ledger.py)는 서버($SEOKS_DATA_DIR·$RUNNER_ROOT/data)에만 있어, 클라우드 세션의
ledger.get_series()는 늘 빈 값이다 → '풀에 없음'이 아니라 '여기서 못 읽음'. 서버 core-fresh가 돌 때마다
이 파일이 지표마다 마지막 한 줄을 허브 core/fresh/series_latest.json에 낸다(값만, 비밀 없음, PUBLIC_SRC 원천만).

    python3 core/fresh/series_latest.py            # 서버(core-fresh 안)
    python3 core/fresh/series_latest.py --check    # 쓰지 않고 요약만

읽는 쪽(신선도 알림 등): series_latest.json의 series[<id>] → 없으면 "클라우드에서 못 읽음(원천 확인 요청)".
- 서버 밖(장부 series 폴더가 없거나 비었음)에서는 파일을 건드리지 않는다(클라우드 회차가 빈 판으로 덮지 않게).
- 값이 같으면 다시 쓰지 않는다 — 단 made 날짜(KST)가 오늘이 아니면 하루 한 번은 새로 쓴다.
"""
import datetime as dt
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(HUB, 'core', 'data'))
import ledger  # noqa: E402
import prices  # noqa: E402

KST = dt.timezone(dt.timedelta(hours=9))
OUT = os.path.join(HERE, 'series_latest.json')
REG = os.path.join(HUB, 'core', 'series', 'registry.json')
# 현황판(feeds.json wind_series) 열쇠 → 장부 id. None = 장부 밖(현황판이 직접 모음 — 여기선 못 냄)
WIND = {'us10y': 'fred:DGS10', 'hy': 'fred:BAMLH0A0HYM2', 'effr': 'fred:EFFR', 'nfci': 'fred:NFCI',
        'bank': 'fred:TOTBKCR', 'm2': 'fred:M2SL', 'fed': 'fred:WALCL', 'nl': None, 'fg': None, 'pc': None,
        'vixts': None, 'lq_hy': None, 'aaii': None, 'margin': None}
PX = {'VIX': '^VIX', 'SPX': '^GSPC', 'NDX': '^NDX', 'VIX3M': '^VIX3M'}


def last_row(sid):
    rows = ledger._read_series(sid)
    best = None
    for r in rows:
        try:
            rev = int(r.get('rev') or 0)
        except ValueError:
            rev = 0
        k = (r.get('date') or '', rev)
        if best is None or k >= best[0]:
            best = (k, r)
    if not best:
        return None
    r = best[1]
    try:
        v = float(r['value'])
        if not math.isfinite(v):
            return None   # NaN·Infinity는 결측으로(엄격한 JSON 파서가 못 읽게 되지 않게)
    except (TypeError, ValueError):
        v = r.get('value')
    return {'date': r.get('date'), 'value': v, 'known_at': r.get('known_at'), 'rev': best[0][1]}


def last_px():
    d = prices.pool_dir()
    out = {}
    if not d:
        return out
    for name, sym in PX.items():
        for ext in ('.csv', '.csv.gz'):
            p = os.path.join(d, prices.fname(sym) + ext)
            if os.path.exists(p):
                bars = [b for b in prices.read_bars(p) if b.get('close') is not None and math.isfinite(b['close'])]
                if bars:
                    out[name] = {'sym': sym, 'date': bars[-1]['date'], 'close': bars[-1]['close']}
                break
    return out


def build():
    # 서버 장부 경로가 환경으로 정해졌을 때만 — 기본 시험용 store(core/data/store)로는 허브 파일을 덮지 않음
    if not (os.environ.get('SEOKS_DATA_DIR') or os.environ.get('RUNNER_ROOT')):
        return None, 'SEOKS_DATA_DIR·RUNNER_ROOT 없음 — 서버 밖이라 쓰지 않음'
    sdir = os.path.join(ledger.root(), 'series')
    if not os.path.isdir(sdir) or not any(f.endswith('.csv') for f in os.listdir(sdir)):
        return None, f'장부 series 폴더 없음·비었음({sdir}) — 서버 밖이라 쓰지 않음'
    ids = [s['id'] for s in json.load(open(REG, encoding='utf-8'))['series']]
    ids += [v for v in WIND.values() if v and v not in ids]
    series, missing, errors = {}, [], {}
    for sid in ids:
        if sid.partition(':')[0] not in ledger.PUBLIC_SRC:
            continue  # 공개 허용 원천(ledger.PUBLIC_SRC 한 곳)만 허브로
        try:
            r = last_row(sid)
        except Exception as e:  # noqa: BLE001 — 읽기 오류는 결측과 따로 적음
            errors[sid] = type(e).__name__
            continue
        if r:
            series[sid] = r
        else:
            missing.append(sid)
    wind = {k: ({'id': v, **series[v]} if v and v in series else {'id': v, 'missing': True if v else '장부 밖(현황판 직접 수집)'})
            for k, v in WIND.items()}
    if not series:
        return None, f'읽은 지표 0개(읽기 오류 {len(errors)}개) — 앞 파일을 그대로 둠'
    return {'series': series, 'wind': wind, 'prices': last_px(), 'missing': sorted(missing), 'errors': errors}, None


def main():
    body, why = build()
    if body is None:
        print('series_latest: ' + why, file=sys.stderr if '0개' in why else sys.stdout)
        return 0
    now = dt.datetime.now(KST)
    summ = (f"지표 {len(body['series'])}개 · 없음 {len(body['missing'])}개 · 읽기 오류 {len(body['errors'])}개 · "
            f"시세 {len(body['prices'])}개")
    if '--check' in sys.argv:
        print('series_latest(점검): ' + summ)
        return 0
    try:
        old = json.load(open(OUT, encoding='utf-8'))
    except Exception:
        old = {}
    same = {k: old.get(k) for k in body} == body
    if same and str(old.get('made', ''))[:10] == now.date().isoformat():
        print('series_latest: 바뀐 값 없음(오늘 이미 냄) — ' + summ)
        return 0
    doc = {'about': '지표 풀 마지막 한 줄(서버 core-fresh가 냄 — core/fresh/series_latest.py). 클라우드 세션은 ledger 대신 이 파일을 읽는다. '
                    '여기에도 없으면 "클라우드에서 못 읽음(원천 확인 요청)"으로 쓴다.',
           'made': now.isoformat(timespec='seconds'), 'summary': summ, **body}
    tmp = OUT + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False, indent=0, sort_keys=False, allow_nan=False)
        f.write('\n')
    os.replace(tmp, OUT)
    print('series_latest: 씀 — ' + summ)
    return 0


if __name__ == '__main__':
    sys.exit(main())
