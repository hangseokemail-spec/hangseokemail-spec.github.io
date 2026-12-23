#!/usr/bin/env python3
"""변방 원문 받아 두기 (서버 작업 brief-fringe-src, 2026-12-08 B 실행기 — 브리프 모델 폐지 일감 덧붙임 2).

분석가 C(변방 자리)가 예약 세션의 WebFetch 승인 대기로 원글을 못 읽던 것 대신, 서버가 변방 5건의 원문을 미리 받아
비공개 seoks-ledger `digest/day/<날짜>/fringe-src/`에 둔다. 판단·1면(06:57)이 이 폴더를 먼저 읽는다.

    python3 fringe_src.py --ledger <seoks-ledger 폴더> [--date 2026-12-09] [--force]

읽는 곳: `digest/day/<날짜>/triage/fringe.json`({ed, fringe:[{id,title,link,…}]} — 아침 소화 5단계 brief_select.py fringe 결과).
없으면 `digest/day/<날짜>/gist.json`의 fringe 카드 src url.
12/23: 텔레그램 글은 끼워 넣기 화면(embed, 비거나 틀뿐이면 미리보기 t.me/s/<방>/<번호>), X 글은 공개 oEmbed로 본문을 받고, PDF는 글자를 뽑는다(pdftotext → pypdf).
본문이 짧거나(200자 미만) 글자가 깨졌으면 ok가 아니라 bad로 적고 까닭을 남긴다(편지 20261222-0718 ③ — 깨진 PDF·빈 화면이 모두 ok였음).
쓰는 곳: `fringe-src/<n>.txt`(태그 걷은 본문, 60KB까지) + `fringe-src/index.json`([{n,id,title,link,ok,bad,kind,bytes,why}]) + `fringe-src/done`.
brief-clean(03:40~04:20)은 변방을 고르기 전(소화 04:50)이라 거기 넣지 않고 소화 뒤 따로 돈다.
표준 라이브러리만, 받는 곳마다 15초.
"""
import argparse
import datetime as dt
import html
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request

KST = dt.timezone(dt.timedelta(hours=9))
MAX = 60_000
PDF_MAX = 15_000_000   # PDF는 잘리면 못 읽으니 통째로
MIN = 200   # 웹 글·PDF 본문이 이보다 짧으면 bad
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


def pdf_text(raw):
    """PDF 바이트 → 글자. pdftotext가 없거나 비면 pypdf, 둘 다 안 되면 ''."""
    with tempfile.NamedTemporaryFile(suffix='.pdf') as f:
        f.write(raw)
        f.flush()
        try:
            t = subprocess.run(['pdftotext', '-layout', '-l', '40', f.name, '-'], capture_output=True, timeout=60).stdout.decode('utf-8', 'replace')
        except (OSError, subprocess.SubprocessError):
            t = ''
    if len(t.strip()) < MIN:
        try:
            import io
            from pypdf import PdfReader
            t = '\n'.join((p.extract_text() or '') for p in PdfReader(io.BytesIO(raw)).pages[:40])
        except Exception:  # noqa: BLE001
            t = ''
    return re.sub(r'\n\s*\n+', '\n\n', re.sub(r'[ \t\f]+', ' ', t)).strip()[:MAX]


def bad_why(t, short_ok=False):
    """쓸 수 없는 본문이면 까닭, 괜찮으면 None. 글자(한글·영문·한자·가나·숫자) 비율이 낮으면 깨진 것."""
    body = re.sub(r'\s', '', t or '')
    if not body:
        return '본문 없음'
    good = len(re.findall(r'[0-9A-Za-z\uac00-\ud7a3\u3040-\u30ff\u4e00-\u9fff]', body))
    if good / len(body) < 0.5 or body.count('\ufffd') / len(body) > 0.02:
        return f'글자가 깨짐(읽히는 글자 {100 * good // len(body)}%)'
    if re.search(r'JavaScript is (not available|disabled)|Enable JavaScript|enable cookies', t, re.I) and len(body) < 3000:
        return '화면 껍데기만(자바스크립트 필요)'
    if len(body) < (20 if short_ok else MIN):
        return f'본문이 짧음({len(body)}자)'
    return None


def get(url, cap):
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Language': 'ko,en;q=0.8'})
    with urllib.request.urlopen(req, timeout=15) as r:  # noqa: S310 — 공개 글 주소만
        return r.read(cap), r.headers.get('Content-Type', ''), r.geturl()


TG = re.compile(r'https?://t\.me/(?:s/)?([A-Za-z0-9_]+)/(\d+)')
XP = re.compile(r'https?://(?:www\.|mobile\.)?(?:x|twitter)\.com/[^/]+/status/\d+')


def tg_text(page, post=None):
    """텔레그램 끼워 넣기·미리보기 화면에서 글 본문만(답글로 인용한 앞 글은 뺌).
    post('<방>/<번호>')를 주면 미리보기(t.me/s/…)에서 그 글 칸만 잘라 읽는다 — 앞뒤 다른 글이 섞이지 않게."""
    if post:
        i = page.find(f'data-post="{post}"')
        if i < 0:
            return ''
        j = page.find('data-post="', i + 12)
        page = page[i:j if j > 0 else None]
    m = re.search(r'(?s)<div class="tgme_widget_message_text js-message_text"[^>]*>(.*?)</div>\s*(?:</div>|<div|<a|<span)', page)
    return text_of(m.group(1).replace('<br', '\n<br'), 'html') if m else ''


TG_SHELL = re.compile(r'View in Telegram|If you have Telegram|Post not found|Preview channel')


def tg_fetch(ch, n):
    """끼워 넣기 화면 → 비거나 껍데기면 미리보기 t.me/s/<방>/<번호>(12/23 판단 편지 2 — 끼워 넣기 틀만 받고 ok로 적던 것)."""
    raw, _, _ = get(f'https://t.me/{ch}/{n}?embed=1&mode=tme', MAX * 4)
    t = tg_text(raw.decode('utf-8', 'replace'))
    if len(re.sub(r'\s', '', t)) >= 20 and not TG_SHELL.search(t):
        return t
    try:
        raw, _, _ = get(f'https://t.me/s/{ch}/{n}', MAX * 8)
        t2 = tg_text(raw.decode('utf-8', 'replace'), f'{ch}/{n}')
    except Exception:  # noqa: BLE001 — 미리보기가 막혀도 앞 결과로 판정
        t2 = ''
    return t2 if len(t2) > len(t) and not TG_SHELL.search(t2) else ('' if TG_SHELL.search(t) else t)


def fetch(url):
    """→ (본문, 갈래). 갈래 telegram·x는 원래 짧은 글이라 20자면 됨."""
    m = TG.match(url)
    if m:
        return tg_fetch(m[1], m[2]), 'telegram'
    raw, ct, end = (b'', '', url) if XP.match(url) else get(url, PDF_MAX)
    if XP.match(end):   # t.co로 온 X 글도
        q = urllib.parse.urlencode({'omit_script': 1, 'url': XP.match(end)[0]})
        j = json.loads(get(f'https://publish.twitter.com/oembed?{q}', MAX * 4)[0])
        return text_of(j.get('html') or '', 'html'), 'x'
    if raw[:1024].lstrip().startswith(b'%PDF') or 'pdf' in ct.lower():
        return pdf_text(raw), 'pdf'
    return text_of(raw[:MAX * 4], ct), 'web'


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
        row = {'n': n, 'id': x.get('id'), 'title': x.get('title'), 'link': x.get('link'), 'ok': False, 'bad': True, 'kind': None, 'bytes': 0, 'why': None}
        url = x.get('link') or ''
        if not re.match(r'https?://', url):
            row['why'] = '주소 없음'
        else:
            try:
                t, kind = fetch(url)
                why = bad_why(t, kind in ('telegram', 'x'))
                open(os.path.join(out, f'{n}.txt'), 'w', encoding='utf-8').write(f'# {x.get("title") or ""}\n{url}\n\n{t}\n')
                row.update(ok=not why, bad=bool(why), kind=kind, bytes=len(t.encode('utf-8')), why=why)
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
