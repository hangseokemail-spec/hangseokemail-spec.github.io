#!/usr/bin/env python3
"""텔레그램 검색으로 증권사 모델 포트·추천 목록 시리즈 찾기(2026-11-30 선생님 05:57 "텔레그램은 내가 유료라 검색이 가능해.
보통 파일 이름의 스타일이 동일하니까 뭔가를 찾으면 그걸로 검색도 해봐").

  python3 tg_search.py --nd <news-data 폴더> --out <결과 json>
- 세션: news-data config/tg_session.enc(Paper와 같은 선생님 세션, TG_API_ID·TG_API_HASH로 잠금 해제) — 읽기만, 글을 쓰거나 방에 들어가지 않는다.
- 1단: 시리즈 이름 검색어로 ① 들어 있는 모든 방 검색(messages.searchGlobal) ② 유료 공개 글 검색(channels.searchPosts, 되면).
- 2단: 1단에서 찾은 PDF 파일 이름에서 날짜·숫자를 지운 '틀'로 다시 검색 — 같은 시리즈의 다른 호를 찾는다.
- 최근 150일. 결과(방 이름·날짜·파일 이름·글 앞 200자·주소)는 비공개 원장에만 둔다(비공개 방 이름이 섞일 수 있어서).
"""
import argparse, asyncio, datetime as dt, json, os, re, sys

QUERIES = ['탑픽 10선', '해외주식 탑픽', 'Top Pick', 'Top Picks', 'TOP PICK', '탑픽', 'Watchlist', 'Watch List', '모델 포트폴리오',
           '모델포트폴리오', '모델 포트', 'Model Portfolio', '해외주식 Weekly', '해외주식 주간', 'Global ETF', 'ETF 포트폴리오',
           '글로벌 포트폴리오', 'Global Portfolio', '미국 주식 포트폴리오', '미국주식 포트폴리오', '해외주식 유망', '해외 유망종목',
           '추천 종목', '추천종목', '월간 해외', '주간 추천', '5050', '최선호주', 'Best Picks', 'Top 10', '포트폴리오 전략', 'MP 전략']
KW = re.compile(r'Top\s*Pick|탑\s*픽|포트폴리오|Portfolio|\bMP\b|Watch\s*list|추천|유망|최선호|Picks|Top\s*\d+', re.I)
BRK = re.compile(r'(삼성|미래에셋|한국투자|한투|NH|KB|키움|신한|하나|한화|대신|유안타|메리츠|교보|DB|IBK|iM|하이|SK|현대차|유진|LS|BNK|상상인|다올|부국|신영|카카오페이|토스|IM)(?:증권|투자증권)?', re.I)


def pattern_of(fname):
    """파일 이름 → 같은 시리즈를 찾을 검색 틀(날짜·숫자·확장자·괄호 속 날짜를 뺌, 앞 24자)."""
    s = re.sub(r'\.pdf$', '', fname or '', flags=re.I)
    s = re.sub(r'\d{2,4}[./_-]?\d{1,2}[./_-]?\d{0,2}', ' ', s)
    s = re.sub(r'\d+\s*(월|일|주|호)', ' ', s)
    s = re.sub(r'[\[\]()_]+', ' ', s)
    s = re.sub(r'\s+', ' ', s).strip()
    return s[:24].strip() if len(s) >= 6 else None


async def main(a):
    sys.path.insert(0, os.path.join(a.nd, 'tools'))
    import tg_common
    tg_common.SESSION_PATH = os.path.join(a.nd, 'config', 'tg_session.enc')
    from telethon import TelegramClient, functions, types
    from telethon.sessions import StringSession
    api_id, api_hash = tg_common.api_credentials()
    client = TelegramClient(StringSession(tg_common.load_session()), api_id, api_hash)
    await client.connect()
    if not await client.is_user_authorized():
        raise SystemExit('텔레그램 세션 인증 안 됨')
    since = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=a.days)
    hits, seen, log = [], set(), {}

    def take(m, chats, how, q):
        if not getattr(m, 'date', None) or m.date < since:
            return
        peer = getattr(m, 'peer_id', None)
        cid = getattr(peer, 'channel_id', None) or getattr(peer, 'chat_id', None) or getattr(peer, 'user_id', None)
        key = (cid, m.id)
        if key in seen:
            return
        ch = chats.get(cid)
        fname = None
        doc = getattr(getattr(m, 'media', None), 'document', None)
        if doc:
            for at in getattr(doc, 'attributes', []):
                if isinstance(at, types.DocumentAttributeFilename):
                    fname = at.file_name
        text = (m.message or '')[:400]
        if not KW.search((fname or '') + ' ' + text):
            return
        seen.add(key)
        uname = getattr(ch, 'username', None)
        b = BRK.search((fname or '') + ' ' + text + ' ' + (getattr(ch, 'title', '') or ''))
        hits.append({'how': how, 'q': q, 'chat': getattr(ch, 'title', None), 'username': uname, 'public': bool(uname),
                     'date': m.date.astimezone(dt.timezone(dt.timedelta(hours=9))).strftime('%Y-%m-%d'),
                     'file': fname, 'broker': b.group(1) if b else None, 'text': re.sub(r'\s+', ' ', text)[:200],
                     'link': f'https://t.me/{uname}/{m.id}' if uname else None})

    async def search(q, how='mine'):
        n0 = len(hits)
        try:
            if how == 'mine':
                r = await client(functions.messages.SearchGlobalRequest(q=q, filter=types.InputMessagesFilterEmpty(),
                                 min_date=since, max_date=None, offset_rate=0, offset_peer=types.InputPeerEmpty(), offset_id=0, limit=100))
            else:
                try:
                    r = await client(functions.channels.SearchPostsRequest(query=q, offset_rate=0, offset_peer=types.InputPeerEmpty(), offset_id=0, limit=100))
                except TypeError:
                    return 'searchPosts 없음(텔레톤 판)'
            chats = {c.id: c for c in list(r.chats) + list(r.users)}
            for m in r.messages:
                take(m, chats, how, q)
            return len(hits) - n0
        except Exception as e:
            return f'{type(e).__name__}: {str(e)[:80]}'

    for q in QUERIES:
        log[f'mine:{q}'] = await search(q, 'mine')
        log[f'public:{q}'] = await search(q, 'public')
        await asyncio.sleep(1.2)
    pats = sorted({p for h in hits if h.get('file') for p in [pattern_of(h['file'])] if p})[:40]
    for p in pats:
        log[f'mine2:{p}'] = await search(p, 'mine')
        log[f'public2:{p}'] = await search(p, 'public')
        await asyncio.sleep(1.2)
    await client.disconnect()
    # 시리즈 묶기: (증권사, 파일 틀) → 호 수·날짜
    series = {}
    for h in hits:
        k = f"{h.get('broker') or '?'} | {pattern_of(h.get('file')) or (h.get('text') or '')[:30]}"
        s = series.setdefault(k, {'n': 0, 'dates': set(), 'chats': set(), 'public_link': None})
        s['n'] += 1
        s['dates'].add(h['date'])
        s['chats'].add(h.get('chat') or '?')
        s['public_link'] = s['public_link'] or h.get('link')
    ser = sorted(({'key': k, 'n': v['n'], 'issues': len(v['dates']), 'first': min(v['dates']), 'last': max(v['dates']),
                   'chats': sorted(v['chats'])[:5], 'public_link': v['public_link']} for k, v in series.items()),
                 key=lambda x: (-x['issues'], -x['n']))
    out = {'at': dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec='minutes'), 'days': a.days,
           'queries': log, 'patterns': pats, 'series': ser, 'hits': sorted(hits, key=lambda h: h['date'], reverse=True)}
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    json.dump(out, open(a.out, 'w'), ensure_ascii=False, indent=1)
    print('검색', len(QUERIES), '+틀', len(pats), '· 찾은 글', len(hits), '· 시리즈 후보(2호 이상)', sum(1 for s in ser if s['issues'] >= 2))
    for s in ser[:25]:
        print(f"  {s['issues']}호 {s['first']}~{s['last']} {s['key']}")


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--nd', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--days', type=int, default=150)
    asyncio.run(main(ap.parse_args()))
