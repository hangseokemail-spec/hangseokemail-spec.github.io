#!/usr/bin/env python3
"""TOP100 실적 감지(서버 작업 top100-earn-watch, 토큰 0) — O-top100-2 1번, 12/1 O-hq-12월1일판단 ⑥.

top100 화면 저장소(main)의 상세 분석 목록·기업별 meta(fq_end·written·next_earn)와 data 갈래 meta.json 순위를 읽고,
SEC 공시 목록(data.sec.gov submissions — 키 없음, 공개 API, UA에 연락처)만 보고 새 실적을 찾는다.
판정 규칙은 top100-work tools/earn_check.py와 같다(정기 보고서 기간 > fq_end, 8-K 2.02 > written, 6-K ≥ 예정일).
결과 허브 core/signal/top100/earn_status.json {at, new:[{t, rank, top50, forms}], overdue:[{t, rank, top50, next_earn}]}
— new·overdue가 바뀔 때만 다시 쓴다(실적 예약은 이 파일을 먼저 읽고 할 것이 없으면 모델을 부르지 않고 끝).

  earn_watch.py --site <top100 main> --data <top100 data 갈래> --cache <서버 캐시 폴더> --out core/signal/top100/earn_status.json
"""
import argparse, datetime as dt, json, os, time, urllib.request

# SEC는 GitHub noreply 주소를 단 접속 이름을 403으로 막는다(12/3 TOP100 편지 1030) — 선생님이 넣은 서버 비밀값 SEC_UA("이름 메일", feed_sec.py와 같음)를 먼저 쓴다
UA = {'User-Agent': (os.environ.get('SEC_UA') or '').strip() or 'Seoks personal research (seoks.app) hangseokemail-spec@users.noreply.github.com'}
PERIODIC = {'10-Q', '10-K', '20-F', '40-F', '10-Q/A', '10-K/A'}
KST = dt.timezone(dt.timedelta(hours=9))


LAST_ERR = {}


def get(url):
    for i in range(3):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read()
        except Exception as e:  # 12/2: 실패 까닭을 실패 메모에 남김(70/70 실패 원인 가리기)
            LAST_ERR['e'] = f"{type(e).__name__} {getattr(e, 'code', '') or ''}".strip()
            time.sleep(2 + i * 3)
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--site', required=True)
    ap.add_argument('--data', required=True)
    ap.add_argument('--cache', default=os.path.expanduser('~/.cache/earn_watch'))
    ap.add_argument('--out', default='core/signal/top100/earn_status.json')
    A = ap.parse_args()
    os.makedirs(A.cache, exist_ok=True)
    reps = json.load(open(os.path.join(A.site, 'data', 'reports.json'), encoding='utf-8'))
    tickers = list(reps.keys()) if isinstance(reps, dict) else list(reps)
    try:
        top = json.load(open(os.path.join(A.data, 'meta.json'), encoding='utf-8')).get('top') or []
    except Exception:
        top = []
    rank = {t: i + 1 for i, t in enumerate(top)}
    cp = os.path.join(A.cache, 'cik.json')
    cmap = json.load(open(cp)) if os.path.exists(cp) else {}
    if not cmap or time.time() - os.path.getmtime(cp) > 7 * 86400:
        raw = get('https://www.sec.gov/files/company_tickers.json')
        if raw:
            for v in json.loads(raw).values():
                cmap.setdefault(v['ticker'].upper(), v['cik_str'])
            json.dump(cmap, open(cp, 'w'))
    today = dt.datetime.now(KST).date().isoformat()
    new, overdue, miss = [], [], []
    nocik = 0
    for t in tickers:
        try:
            meta = json.load(open(os.path.join(A.site, 'data', f'{t}.json'), encoding='utf-8'))['meta']
        except Exception:
            miss.append(t)
            continue
        fq_end = meta.get('fq_end') or '1900-01-01'
        written = (meta.get('written') or '1900.01.01').replace('.', '-')
        nxt = meta.get('next_earn') or ''
        cik = cmap.get(t) or cmap.get(t.replace('-', '.'))
        nocik += not cik
        s = None
        if cik:
            raw = get(f'https://data.sec.gov/submissions/CIK{int(cik):010d}.json')
            time.sleep(0.15)  # SEC 초당 10회 한도보다 넉넉히
            if raw:
                try:
                    s = json.loads(raw)
                except ValueError:
                    s = None
        if not s:
            miss.append(t)
            continue
        r = s['filings']['recent']
        forms = []
        for i, fm in enumerate(r['form']):
            fd = r['filingDate'][i]
            rd = (r.get('reportDate') or [''] * len(r['form']))[i] or ''
            items = (r.get('items') or [''] * len(r['form']))[i] or ''
            if fm in PERIODIC and rd > fq_end:
                forms.append(f'{fm} {fd}')
            elif fm == '8-K' and '2.02' in items and fd > written:
                forms.append(f'8-K 2.02 {fd}')
            elif fm == '6-K' and nxt and fd >= nxt and fd > written:
                forms.append(f'6-K {fd}')
        rk = rank.get(t)
        row = {'t': t, 'rank': rk, 'top50': bool(rk and rk <= 50)}
        if forms:
            new.append(dict(row, forms=forms[:4]))
        elif nxt and today > nxt:
            overdue.append(dict(row, next_earn=nxt))
    key = lambda x: (not x['top50'], x['rank'] or 999)
    new.sort(key=key)
    overdue.sort(key=key)
    old = {}
    if os.path.exists(A.out):
        try:
            old = json.load(open(A.out, encoding='utf-8'))
        except ValueError:
            old = {}
    if len(miss) > len(tickers) / 2:  # SEC가 막혔으면 '할 일 없음'으로 잘못 알리지 않게 — 파일은 그대로 두고 실패로 끝냄
        raise SystemExit(f'SEC를 거의 못 읽음({len(miss)}/{len(tickers)} · CIK 표 {len(cmap)}개 · CIK 없음 {nocik} · '
                         f'마지막 오류 {LAST_ERR.get("e", "없음")}) — earn_status.json 그대로, 실패로 끝냄')
    body = {'new': new, 'overdue': overdue, 'unread': miss}
    if {k: old.get(k) for k in body} == body:
        print(f'바뀐 것 없음 — 새 실적 {len(new)} · 예정일 지남 {len(overdue)} · 못 읽음 {len(miss)} (파일 그대로)')
        return
    os.makedirs(os.path.dirname(A.out) or '.', exist_ok=True)
    out = {'at': dt.datetime.now(KST).isoformat(timespec='seconds'), 'checked': len(tickers), **body,
           'about': 'core/runner/earn_watch.py(서버 top100-earn-watch) — 실적 예약은 new가 비면 모델 없이 끝낸다'}
    json.dump(out, open(A.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'썼음 — 새 실적 {len(new)}(상위 50 {sum(x["top50"] for x in new)}) · 예정일 지남 {len(overdue)} · 못 읽음 {len(miss)}')


if __name__ == '__main__':
    main()
