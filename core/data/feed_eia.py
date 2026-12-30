#!/usr/bin/env python3
"""미국 에너지정보청(EIA) 주간 석유 현황 — 공동 데이터 풀 원천 (O-hq-EIA, 2026-12-03).

선생님 12/3 05:41 "eia 키 오케이"(서버 비밀값 EIA_API_KEY). 앱은 EIA를 직접 부르지 않는다 — 이 파일 하나가 부르고
허브 `core/series/us_eia.json`에만 둔다. 서버 작업 `macro-eia`(목 06:05 KST 본판, 금 06:05 예비 — 추수감사절처럼
발표가 하루 밀린 주를 줍기). 발표: 미 동부 수요일 10:30(겨울 = 목 00:30 KST, 여름 = 수 23:30 KST).

  python3 core/data/feed_eia.py --hub .        # 6계열 전부(2003~) 다시 받아 덮어씀 — 요청 6번 안팎
  python3 core/data/feed_eia.py --hub . --add 값.json   # 모든 자리가 막힌 주: 공개 화면에서 읽은 값을 넣음(지난 네 주 대조)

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
import html
import json
import os
import re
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


def agent():
    """EIA는 연락처를 밝히지 않은 자동 수집기를 막을 수 있다고 적어 두었다(privacy_security_policy, 12/28 확인).
    연락처는 서버 비밀값 EIA_CONTACT에만 두고, 없으면 이름만 밝힌다. 이름을 꾸며 막힘을 피하지 않는다."""
    c = (os.environ.get('EIA_CONTACT') or '').strip()
    return 'seoks feed_eia/1' + (f' (contact: {c})' if c else '')


def now_kst():
    return dt.datetime.now(KST)


def scrub(s):
    s = ' '.join(str(s or '').split())
    for v in SECRET:
        if v and len(v) > 6:
            s = s.replace(v, '<키>').replace(urllib.parse.quote(v, safe=''), '<키>')
    return s[:200]


DEADLINE = [time.time() + 270]  # 작업 한도 5분 안에 끝내고 status를 쓰기 위해(4분 30초 뒤엔 새 요청을 하지 않음)


class Busy(RuntimeError):
    """5xx·연결 실패 — 요청을 작게 나눠 다시."""


def get(path, params, tries=2):
    url = BASE + path + '?' + urllib.parse.urlencode(params)
    last = None
    for i in range(tries):
        if time.time() > DEADLINE[0]:
            raise RuntimeError((last or '') + ' · 시간 한도(4분 30초)')
        CALLS['eia'] += 1
        try:
            req = urllib.request.Request(url, headers={'Accept': 'application/json', 'User-Agent': agent()})
            with urllib.request.urlopen(req, timeout=25) as r:
                return json.loads(r.read().decode('utf-8'))
        except urllib.error.HTTPError as e:
            body = e.read().decode('utf-8', 'replace')[:300]
            last = f'HTTP {e.code} {scrub(body)}'
            if e.code < 500 and e.code != 429:
                raise RuntimeError(last)
        except Exception as e:  # 연결 실패 — 종류 이름만
            last = type(e).__name__
        time.sleep(3)
    raise Busy(last or '알 수 없음')


def fnum(v):
    try:
        x = float(v)
        return x if x == x else None
    except (TypeError, ValueError):
        return None


PAGES = (500, 100, 25, 5)  # 12/3: 시험(5건)은 되는데 1000·5000건 요청은 503이 잇달아 — 503이면 더 작게


def fetch(key, sid, route, old):
    """[(YYYY-MM-DD, 값)] 오름차순, 지난 파일 값(old: {주: 값})과 합침. 신규 경로 + facets를 최신부터 받다가
    START보다 옛날이 나오거나, 지난 값이 START까지 다 있고 이미 가진 주에 닿으면 멈춤(평소엔 1~2번 요청).
    503이면 쪽 크기를 500 → 100 → 25 → 5로 줄여 같은 자리부터 다시. 시간 한도에 걸리면 받은 데까지 합쳐 돌려줌(partial)."""
    full_old = bool(old) and min(old) <= (dt.date.fromisoformat(START) + dt.timedelta(days=7)).isoformat()
    errs, partial = [], False
    for rt in route.split('|'):
        got, off, pi, jumped = {}, 0, 0, False
        try:
            while True:
                n = PAGES[pi]
                try:
                    j = get(rt + '/data/', [('api_key', key), ('frequency', 'weekly'), ('data[0]', 'value'),
                                            ('facets[series][]', sid),
                                            ('sort[0][column]', 'period'), ('sort[0][direction]', 'desc'),
                                            ('offset', str(off)), ('length', str(n))])
                except Busy as e:
                    if pi + 1 < len(PAGES):
                        pi += 1
                        continue
                    raise RuntimeError(str(e))
                resp = (j or {}).get('response') or {}
                data = resp.get('data') or []
                for r in data:
                    p, v = str(r.get('period') or '')[:10], fnum(r.get('value'))
                    if len(p) == 10 and v is not None:
                        got[p] = v
                off += len(data)
                lastp = str(data[-1].get('period') or '9999')[:10] if data else ''
                if not data or off >= int(resp.get('total') or 0) or lastp < START:
                    break
                if lastp in old:
                    if full_old:
                        break
                    if not jumped:  # 지난 실행이 시간 한도로 덜 받았으면 가진 데 밑부터 이어 받기
                        jumped = True
                        off += sum(1 for q in old if q < lastp)
                time.sleep(0.4)
        except RuntimeError as e:
            if got and '시간 한도' in str(e):
                partial = True
            else:
                errs.append(f'{rt}: {e}')
                continue
        if got:
            merged = dict(old)
            merged.update(got)
            return sorted((p, v) for p, v in merged.items() if p >= START), partial
        errs.append(f'{rt}: 0건')
    raise RuntimeError(' / '.join(errs) or '0건')


def join_public(got, old, name):
    """키 없는 원천에서 받은 값(got)을 지난 값(old)에 덧붙임 — 겹치는 최근 네 주가 1% 안에서 같을 때만, 새 주만."""
    if not got:
        raise RuntimeError(f'{name} 0건')
    if old and max(got) < max(old):
        raise RuntimeError(f'{name} 최근 주 {max(got)}가 가진 값({max(old)})보다 옛날')
    if old:  # 같은 주 값이 EIA 값과 1% 넘게 다르면 다른 계열·단위로 보고 쓰지 않음
        same = [k for k in sorted(got) if k in old][-4:]
        if not same or any(abs(got[k] - old[k]) > 0.01 * max(abs(old[k]), 1) for k in same):
            raise RuntimeError(f'{name} 값이 EIA 지난 값과 안 맞음(' + ', '.join(same) + ')')
    merged = dict(old)
    merged.update({k: v for k, v in got.items() if k not in old or k > max(old)})
    return sorted((p, v) for p, v in merged.items() if p >= START)


MON = {m: i + 1 for i, m in enumerate('Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split())}


def parse_leaf(page):
    """EIA 시계열 화면(LeafHandler) 표 → {주: 값}. 줄마다 'YYYY-Mon' 칸 뒤에 (MM/DD, 값)이 다섯 쌍까지."""
    got, year, day = {}, None, None
    for cell in re.findall(r'<td[^>]*>(.*?)(?=</?t[dr]\b)', page, re.S | re.I):
        s = html.unescape(re.sub(r'<[^>]+>', '', cell)).replace('\xa0', ' ').strip()
        m = re.fullmatch(r'(\d{4})-([A-Z][a-z]{2})', s)
        if m:
            year, day = int(m.group(1)), None
            continue
        m = re.fullmatch(r'(\d{2})/(\d{2})', s)
        if m and year:
            day = f'{year}-{m.group(1)}-{m.group(2)}'
            continue
        if day:
            v = fnum(s.replace(',', ''))
            if v is not None:
                got[day] = v
            day = None
    return got


HUB_CODE = {'WCESTUS1': 'crude-stocks', 'WCSSTUS1': 'strategic-reserve', 'WGTSTUS1': 'gasoline-stocks',
            'WDISTUS1': 'distillate-stocks', 'WCRFPUS2': 'crude-production', 'WPULEUS3': 'refinery-utilization'}


def hub_rows(sid, old):
    """12/30: EIA가 이 자리를 막을 때의 첫 예비. Agent Data Hub가 EIA 값을 같은 계열, 주, 단위로 다시 나눠 준다.
    키 없이 달 2,000번까지 무료(약관 api.agentdatahub.de/terms), EIA 값은 퍼블릭 도메인. 우리는 한 회차에 6번.
    12/30에 2003년부터의 1,251주를 여섯 계열 모두 견줘 다른 값 0. 개인이 운영하는 곳이라 join_public이 지난 네 주와 맞는지 늘 본다."""
    url = f'https://api.agentdatahub.de/api/v1/series/f.us-oil-supply-weekly.{HUB_CODE[sid]}?limit=2500&format=csv'
    req = urllib.request.Request(url, headers={'User-Agent': 'seoks feed_eia/1'})   # 연락처(EIA_CONTACT)는 EIA에만 보낸다
    CALLS['hub'] = CALLS.get('hub', 0) + 1
    with urllib.request.urlopen(req, timeout=25) as r:
        lines = r.read().decode('utf-8', 'replace').splitlines()
    if not lines or lines[0].split(',')[:2] != ['t', 'value']:
        raise RuntimeError('Agent Data Hub 칸 이름이 바뀜')
    got = {}
    for ln in lines[1:]:
        c = ln.split(',')
        if len(c) >= 2 and len(c[0]) == 10 and c[0] >= START and fnum(c[1]) is not None:
            got[c[0]] = fnum(c[1])
    return join_public(got, old, 'Agent Data Hub')


def leaf_rows(sid, old):
    """12/26 — EIA 공개 시계열 화면(키 없음). 같은 id·주·단위에 2003년 앞까지 다 있다. api.eia.gov가 막힌 자리의 첫 예비."""
    url = f'https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?f=W&n=PET&s={sid}'
    req = urllib.request.Request(url, headers={'User-Agent': agent()})
    CALLS['leaf'] = CALLS.get('leaf', 0) + 1
    with urllib.request.urlopen(req, timeout=25) as r:
        page = r.read().decode('utf-8', 'replace')
    return join_public({k: v for k, v in parse_leaf(page).items() if k >= START}, old, 'EIA 화면')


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


def next_out(week):
    """그다음 주 값이 나오는 때 — 그 주 금요일 + 12일(수) 15:30 UTC(미 동부 10:30, 겨울). 여름은 한 시간 이르지만 늦게 보는 쪽이 안전."""
    d = dt.date.fromisoformat(week) + dt.timedelta(days=12)
    return dt.datetime(d.year, d.month, d.day, 15, 30, tzinfo=dt.timezone.utc)


def current(series, at=None):
    """여섯 계열이 모두 지금까지 나온 마지막 주를 갖고 있나."""
    return all((series.get(s[0]) or {}).get('last_week') and (at or now_kst()) < next_out(series[s[0]]['last_week']) for s in SERIES)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--hub', default='.')
    ap.add_argument('--add', help='사람·세션이 EIA 공개 화면에서 읽은 주간 값 {"by","read_at","rows":{id:{주:값}}} — 지난 네 주가 맞을 때만 새 주를 붙임')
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
    if not name:   # 12/26: 키가 없는 자리(집 PC·Actions)에서는 공개 화면으로만
        status['no_key'] = '비밀값에 EIA_API_KEY·EIA_KEY 없음 — 공개 화면으로만'
    key = os.environ[name].strip() if name else None
    if key:
        SECRET.append(key)
    if (os.environ.get('EIA_CONTACT') or '').strip():
        SECRET.append(os.environ['EIA_CONTACT'].strip())
    api_down = None if key else '키 없음'
    add = json.load(open(a.add, encoding='utf-8')) if a.add else None   # 12/26: 서버·Actions IP가 EIA에서 모두 403일 때 화면에서 읽어 넣는 길
    if add:
        status['by_hand'] = {'by': add.get('by'), 'read_at': add.get('read_at'), 'src': 'https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?f=W&n=PET&s=<id>'}
    series = dict(res.get('series') or {})
    for sid, nm, unit, route in SERIES:
        if time.time() > DEADLINE[0]:
            status['fail'][sid] = '시간 한도 — 다음 회차'
            continue
        try:
            old = {r[0]: r[1] for r in ((series.get(sid) or {}).get('rows') or [])}
            errs, rows, partial = [], None, False
            if add:
                if not old:
                    raise RuntimeError('견줄 지난 값 없음')
                rows = join_public({k: float(v) for k, v in (add['rows'].get(sid) or {}).items()}, old, '읽어 넣은 값')
            elif api_down:
                errs.append('EIA ' + api_down)
            else:
                try:
                    rows, partial = fetch(key, sid, route, old)
                except Exception as e:
                    errs.append('EIA ' + scrub(e)[:80])
                    if 'HTTP 403' in str(e):   # 이 자리의 IP가 막힘 — 남은 계열은 API를 다시 부르지 않음
                        api_down = 'HTTP 403(앞 계열에서 막힘)'
            for label, fn in (('hub', hub_rows), ('leaf', leaf_rows)):
                if rows is not None:
                    break
                if not old:   # 지난 값과 견줄 수 없으면 공개 화면 값은 쓰지 않음
                    raise RuntimeError(' · '.join(errs) + ' · 견줄 지난 값 없음')
                try:
                    rows = fn(sid, old)
                    status.setdefault(label, {})[sid] = errs[0][:60] + ' → ' + {'hub': 'Agent Data Hub', 'leaf': 'EIA 공개 화면'}[label] + '으로 받음'
                except Exception as f:
                    errs.append(label + ' ' + (scrub(f) or type(f).__name__)[:80])
            if rows is None:
                raise RuntimeError(' · '.join(errs))
            if partial:
                status.setdefault('partial', []).append(sid)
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
    if status['ok']:   # 하나도 못 받았으면 만든 시각을 새로 찍지 않는다(12/25 — 시각만 보는 감시가 11번 실패를 놓침)
        res['made'] = t
    res['tried'] = t
    status['calls'] = CALLS['eia']
    for k in ('hub', 'leaf'):
        if CALLS.get(k):
            status['calls_' + k] = CALLS[k]
    res['status'] = status
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(res, f, ensure_ascii=False, separators=(',', ':'))
        f.write('\n')
    os.replace(tmp, path)
    print(f"EIA: 성공 {len(status['ok'])}/{len(SERIES)} · 실패 {json.dumps(status['fail'], ensure_ascii=False)[:300]} · 호출 {CALLS['eia']} · 최근 주 {res.get('last_week')}")
    w = (res.get('series') or {}).get('WCESTUS1', {}).get('last')
    if w:
        print(f"  원유 상업 재고 {w['week']}: 5년 평균 대비 {w['vs5_pct']}% · 전주 {w['wow']}")
    if status['fail'] and current(res.get('series') or {}):   # 12/26: 받는 길은 막혔지만 새로 나온 주가 없음 — 되풀이 재시도·편지가 필요 없음
        print('  이미 최신 주를 갖고 있음(다음 발표 ' + next_out(res['last_week']).astimezone(KST).strftime('%m-%d %H:%M') + ' KST) — 실패로 세지 않음')
        sys.exit(0)
    sys.exit(0 if not status['fail'] and not status.get('partial') else 1)


if __name__ == '__main__':
    main()
