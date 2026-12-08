#!/usr/bin/env python3
"""변방 원문 받아 두기 (서버 작업 brief-fringe-src, 2026-12-08 B 실행기 — 브리프 모델 폐지 일감 덧붙임 2).

분석가 C(변방 자리)가 예약 세션의 WebFetch 승인 대기로 원글을 못 읽던 것 대신, 서버가 변방 5건의 원문을 미리 받아
비공개 seoks-ledger `digest/day/<날짜>/fringe-src/`에 둔다. 판단·1면(06:57)이 이 폴더를 먼저 읽는다.

    python3 fringe_src.py --ledger <seoks-ledger 폴더> [--date 2026-12-09] [--force]

읽는 곳: `digest/day/<날짜>/triage/fringe.json`({ed, fringe:[{id,title,link,…}]} — 아침 소화 5단계 brief_select.py fringe 결과).
없으면 `digest/day/<날짜>/gist.json`의 fringe 카드 src url.
쓰는 곳: `fringe-src/<n>.txt`(태그 걷은 본문, 60KB까지) + `fringe-src/index.json`([{n,id,title,link,ok,bytes,why}]) + `fringe-src/done`.
brief-clean(03:40~04:20)은 변방을 고르기 전(소화 04:50)이라 거기 넣지 않고 소화 뒤 따로 돈다.
표준 라이브러리만, 받는 곳마다 15초.
"""
import argparse
import datetime as dt
import html
import json
import os
import re
import sys
import urllib.request

KST = dt.timezone(dt.timedelta(hours=9))
MAX = 60_000
UA = 'Mozilla/5.0 (seoks-fringe-src/1.0)'


def jload(p):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return None


def items(day):
    fr = jload(os.path.join(day, 'triage', 'fringe.json'))
    if isinstance(fr, dict) and fr.get('fringe'):
        return [{'id': x.get('id'), 'title': x.get('title'), 'link': x.get('link')} for x in fr['fringe'] if isinstance(x, dict)]
    g = jload(os.path.join(day, 'gist.json')) or {}
    ids = set(g.get('fringe') or [])
    out = []
    for name in ('am.json', 'pm.json'):
        d = jload(os.path.join(day, name)) or {}
        for c in (d.get('cards') or []) if isinstance(d, dict) else []:
            if isinstance(c, dict) and (c.get('event_id') in ids or c.get('type') == 'fringe'):
                src = (c.get('src') or [{}])[0] if isinstance(c.get('src'), list) else {}
                out.append({'id': c.get('event_id'), 'title': c.get('claim'), 'link': (src or {}).get('url')})
    return out[:5]


def text_of(raw, ctype):
    t = raw.decode('utf-8', 'replace') if isinstance(raw, bytes) else raw
    if 'html' in (ctype or '') or '<html' in t[:500].lower():
        t = re.sub(r'(?is)<(script|style|noscript|svg|head)\b.*?</\1>', ' ', t)
        t = re.sub(r'(?i)<br\s*/?>|</p>|</div>|</li>|</h\d>', '\n', t)
        t = re.sub(r'<[^>]+>', ' ', t)
        t = html.unescape(t)
    t = re.sub(r'[ \t\r\f\v]+', ' ', t)
    t = re.sub(r'\n\s*\n+', '\n\n', t).strip()
    return t[:MAX]


def fetch(url):
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Language': 'ko,en;q=0.8'})
    with urllib.request.urlopen(req, timeout=15) as r:  # noqa: S310 — 공개 글 주소만
        return r.read(MAX * 4), r.headers.get('Content-Type', '')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--date')
    ap.add_argument('--force', action='store_true')
    a = ap.parse_args()
    ed = a.date or dt.datetime.now(KST).date().isoformat()
    day = os.path.join(a.ledger, 'digest', 'day', ed)
    out = os.path.join(day, 'fringe-src')
    if os.path.exists(os.path.join(out, 'done')) and not a.force:
        print(f'이미 받음({ed}) — 할 일 없음')
        return 0
    its = items(day)
    if not its:
        print(f'변방 목록 없음({ed}) — 소화가 아직이면 예비 회차가 다시 봄')
        return 0
    os.makedirs(out, exist_ok=True)
    idx = []
    for n, x in enumerate(its, 1):
        row = {'n': n, 'id': x.get('id'), 'title': x.get('title'), 'link': x.get('link'), 'ok': False, 'bytes': 0, 'why': None}
        url = x.get('link') or ''
        if not re.match(r'https?://', url):
            row['why'] = '주소 없음'
        else:
            try:
                raw, ct = fetch(url)
                t = text_of(raw, ct)
                open(os.path.join(out, f'{n}.txt'), 'w', encoding='utf-8').write(f'# {x.get("title") or ""}\n{url}\n\n{t}\n')
                row.update(ok=bool(t), bytes=len(t.encode('utf-8')))
            except Exception as e:  # noqa: BLE001 — 한 곳이 막혀도 나머지는 받음
                row['why'] = f'{type(e).__name__}: {e}'[:160]
        idx.append(row)
    json.dump({'ed': ed, 'at': dt.datetime.now(KST).isoformat(timespec='minutes'), 'items': idx},
              open(os.path.join(out, 'index.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    got = sum(1 for r in idx if r['ok'])
    if got:
        open(os.path.join(out, 'done'), 'w').write(f'{got}/{len(idx)}\n')
    print(f'변방 원문 {got}/{len(idx)} 받음 → {os.path.relpath(out, a.ledger)}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
