#!/usr/bin/env python3
"""미국 에너지정보청(EIA) 주간 석유 현황 — 공동 데이터 풀 원천 (O-hq-EIA, 2026-12-03).

선생님 12/3 05:41 "eia 키 오케이"(서버 비밀값 EIA_API_KEY). 앱은 EIA를 직접 부르지 않는다 — 이 파일 하나가 부르고
허브 `core/series/us_eia.json`에만 둔다. 서버 작업 `macro-eia`(목 06:05 KST 본판, 금 06:05 예비 — 추수감사절처럼
발표가 하루 밀린 주를 줍기). 발표: 미 동부 수요일 10:30(겨울 = 목 00:30 KST, 여름 = 수 23:30 KST).

  python3 core/data/feed_eia.py --hub .        # 6계열 전부(2003~) 다시 받아 덮어씀 — 요청 6번 안팎

계열(EIA 옛 series id = PET.<id>.W):
  WCESTUS1 원유 상업 재고(SPR 제외) · WCSSTUS1 전략비축유 · WGTSTUS1 휘발유 재고 · WDISTUS1 정제유 재고 (천 배럴)
  WCRFPUS2 미국 원유 생산(천 배럴/일) · WPULEUS3 정유 가동률(%)
각 주마다 '5년 같은 주 평균'(364·728·1092·1456·1820일 전 ±3일 주 값 5개 평균, 하나라도 없으면 빈칸)과 그 대비 차이(%),
전주 변화를 함께 적는다. 후보 M17(사전등록 core/factors/macro_trial_2026-12-03_사전등록_EIA.md) 재료 = WCESTUS1의
vs5(%)와 그 13주 변화(%p). 일별 판에서 쓸 때는 `avail`(기준 주 금요일 + 7일, 미리 보기 없음)부터.

지킬 것: 키 값은 어디에도 쓰지 않는다(오류 메시지에 섞이면 지움). 실패해도 다른 작업에 영향 없게 —
오류는 같은 파일 status 칸에 적고(작업표 commit always) 지난 값은 그대로 둔다. 끝 상태 1.
"""
import argparse
import datetime as dt
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

KST = dt.timezone(dt.timedelta(hours=9))
BASE = 'https://api.eia.gov/v2/'
NAMES = ['EIA_API_KEY', 'EIA_KEY']
START = '2003-01-01'
SERIES = [  # id, 이름, 단위, 신규 경로(옛 seriesid 길이 안 될 때)
    ('WCESTUS1', '원유 상업 재고(SPR 제외)', '천 배럴', 'petroleum/stoc/wstk'),
    ('WCSSTUS1', '전략비축유(SPR)', '천 배럴', 'petroleum/stoc/wstk'),
    ('WGTSTUS1', '휘발유 재고', '천 배럴', 'petroleum/stoc/wstk'),
    ('WDISTUS1', '정제유(디젤·난방유) 재고', '천 배럴', 'petroleum/stoc/wstk'),
    ('WCRFPUS2', '미국 원유 생산', '천 배럴/일', 'petroleum/sum/sndw|petroleum/crd/crpdn'),
    ('WPULEUS3', '정유 가동률', '%', 'petroleum/sum/sndw|petroleum/pnp/wiup'),
]
CALLS = {'eia': 0}
SECRET = []


def now_kst():
    return dt.datetime.now(KST)


def scrub(s):
    s = ' '.join(str(s or '').split())
    for v in SECRET:
        if v and len(v) > 6:
            s = s.replace(v, '<키>').replace(urllib.parse.quote(v, safe=''), '<키>')
    return s[:200]


DEADLINE = [time.time() + 270]  # 작업 한도 5분 안에 끝내고 status를 쓰기 위해(4분 30초 뒤엔 다시 시도하지 않음)


def get(path, params):
    url = BASE + path + '?' + urllib.parse.urlencode(params)
    last = None
    for i in range(4):
        if time.time() > DEADLINE[0]:
            raise RuntimeError((last or '') + ' · 시간 한도(4분 30초)')
        CALLS['eia'] += 1
        try:
            req = urllib.request.Request(url, headers={'Accept': 'application/json', 'User-Agent': 'seoks feed_eia/1'})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode('utf-8'))
        except urllib.error.HTTPError as e:
            body = e.read().decode('utf-8', 'replace')[:300]
            last = f'HTTP {e.code} {scrub(body)}'
            if e.code in (400, 401, 403, 404):
                break
        except Exception as e:  # 연결 실패 — 종류 이름만
            last = type(e).__name__
        if i < 3:
            time.sleep((5, 15, 30)[i])  # 12/3 첫 실행: 큰 요청에 503이 잇달아 — 길게 쉬고 다시
    raise RuntimeError(last or '알 수 없음')


def fnum(v):
    try:
        x = float(v)
        return x if x == x else None
    except (TypeError, ValueError):
        return None


def fetch(key, sid, route):
    """[(YYYY-MM-DD, 값)] 오름차순. 신규 경로 + facets(1000건씩 나눠 받음)를 먼저, 안 되면 옛 seriesid 길.
    12/3 첫 실행에서 seriesid·5000건 한 번에 받기가 503으로 잇달아 막히고, seriesid는 한 주 늦은 값을 줬다(WPULEUS3)."""
    rows, errs = None, []
    for rt in route.split('|'):
        got, off = [], 0
        try:
            while True:  # 시험(probe)과 같은 모양 — start 없이 최신부터 1000건씩, START보다 옛날이 나오면 멈춤
                j = get(rt + '/data/', [('api_key', key), ('frequency', 'weekly'), ('data[0]', 'value'),
                                        ('facets[series][]', sid),
                                        ('sort[0][column]', 'period'), ('sort[0][direction]', 'desc'),
                                        ('offset', str(off)), ('length', '1000')])
                resp = (j or {}).get('response') or {}
                data = resp.get('data') or []
                got += data
                off += len(data)
                if (not data or off >= int(resp.get('total') or 0)
                        or str(data[-1].get('period') or '9999') < START):
                    break
                time.sleep(0.6)
        except RuntimeError as e:
            errs.append(f'{rt}: {e}')
            continue
        if got:
            rows = got
            break
        errs.append(f'{rt}: 0건')
    if rows is None:
        try:
            j = get(f'seriesid/PET.{sid}.W', [('api_key', key), ('start', START), ('length', '5000')])
            rows = ((j or {}).get('response') or {}).get('data') or None
        except RuntimeError as e:
            errs.append(f'seriesid: {e}')
        if not rows:
            raise RuntimeError(' / '.join(errs) or '0건')
    out = {}
    for r in rows:
        p, v = str(r.get('period') or '')[:10], fnum(r.get('value'))
        if len(p) == 10 and v is not None and p >= START:
            out[p] = v
    return sorted(out.items())


def build(rows):
    """[[주, 값, 5년평균, 대비%, 전주 변화]] — 5년 평균은 364k일 전 ±3일 주 값 5개 평균."""
    idx = {dt.date.fromisoformat(p): v for p, v in rows}
    out, prev = [], None
    for p, v in rows:
        d = dt.date.fromisoformat(p)
        past = []
        for k in range(1, 6):
            t = d - dt.timedelta(days=364 * k)
            hit = next((idx[t + dt.timedelta(days=o)] for o in (0, -1, 1, -2, 2, -3, 3) if (t + dt.timedelta(days=o)) in idx), None)
            if hit is None:
                past = None
                break
            past.append(hit)
        avg = round(sum(past) / 5, 3) if past else None
        vs = round((v - avg) / avg * 100, 3) if avg else None
        wow = round(v - prev, 3) if prev is not None else None
        out.append([p, v, avg, vs, wow])
        prev = v
    return out


def m17(rows5):
    """WCESTUS1 vs5(%)의 13주 변화(%p) — [[주, avail(주+7일), vs5, d13]]."""
    out = []
    for i, r in enumerate(rows5):
        d13 = None
        if i >= 13 and r[3] is not None and rows5[i - 13][3] is not None:
            d13 = round(r[3] - rows5[i - 13][3], 3)
        avail = (dt.date.fromisoformat(r[0]) + dt.timedelta(days=7)).isoformat()
        out.append([r[0], avail, r[3], d13])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--hub', default='.')
    a = ap.parse_args()
    path = os.path.join(a.hub, 'core', 'series', 'us_eia.json')
    try:
        old = json.load(open(path, encoding='utf-8'))
    except (OSError, ValueError):
        old = {}
    name = next((n for n in NAMES if (os.environ.get(n) or '').strip()), None)
    t = now_kst().strftime('%Y-%m-%dT%H:%M+09:00')
    status = {'at': t, 'key_name': name, 'ok': [], 'fail': {}}
    res = dict(old) if old else {}
    res.update({
        '_설명': 'EIA 주간 석유 현황(WPSR) — 원유 상업 재고·전략비축유·휘발유·정제유 재고(천 배럴), 원유 생산(천 배럴/일), 정유 가동률(%). '
                 'rows = [주(금요일), 값, 5년 같은 주 평균, 5년 평균 대비 %, 전주 변화]. 5년 평균 = 364·728·1092·1456·1820일 전 ±3일 주 값 5개 평균. '
                 'm17 = 원유 상업 재고 5년 평균 대비 %의 13주 변화(%p) — 후보 M17 재료, avail(주+7일)부터 일별 판에 씀. 그림자·표시용(O-hq-EIA)',
        'id': 'eia:wpsr', 'src': 'U.S. Energy Information Administration — Weekly Petroleum Status Report (API v2)',
        'release': '미 동부 수요일 10:30(휴일 주는 하루 밀림) → 서버 목 06:05 KST(예비 금 06:05)',
    })
    if not name:
        status['fail']['key'] = '서버 비밀값에 EIA_API_KEY·EIA_KEY 없음'
    else:
        key = os.environ[name].strip()
        SECRET.append(key)
        series = dict(res.get('series') or {})
        for sid, nm, unit, route in SERIES:
            try:
                rows = fetch(key, sid, route)
                r5 = build(rows)
                last = r5[-1]
                series[sid] = {'name': nm, 'unit': unit, 'first': r5[0][0], 'last_week': last[0], 'n': len(r5),
                               'last': {'week': last[0], 'value': last[1], 'avg5': last[2], 'vs5_pct': last[3], 'wow': last[4]},
                               'rows': r5}
                status['ok'].append(sid)
            except Exception as e:
                status['fail'][sid] = scrub(e)
            time.sleep(0.6)
        res['series'] = series
        if 'WCESTUS1' in series:
            res['m17'] = m17(series['WCESTUS1']['rows'])
            res['last_week'] = series['WCESTUS1']['last_week']
        res['made'] = t
    status['calls'] = CALLS['eia']
    res['status'] = status
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(res, f, ensure_ascii=False, separators=(',', ':'))
        f.write('\n')
    os.replace(tmp, path)
    print(f"EIA: 성공 {len(status['ok'])}/{len(SERIES)} · 실패 {list(status['fail'])} · 호출 {CALLS['eia']} · 최근 주 {res.get('last_week')}")
    w = (res.get('series') or {}).get('WCESTUS1', {}).get('last')
    if w:
        print(f"  원유 상업 재고 {w['week']}: 5년 평균 대비 {w['vs5_pct']}% · 전주 {w['wow']}")
    sys.exit(0 if not status['fail'] else 1)


if __name__ == '__main__':
    main()
