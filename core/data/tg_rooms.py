"""참여한 텔레그램 방 목록만 새로 받는다(글은 모으지 않음). 서버 작업 tg-rooms가 부를 때만 돈다.

결과는 비공개 장부에만 쓴다: 방 이름, 마지막 글 시각, 든 폴더. 이름이 --look 낱말과 맞는 방은 마지막 글 몇 개도 붙인다
(달마다 새 방으로 옮기는 채널이 옛 방에 새 주소를 남기는 일이 있어서). 화면 기록에는 개수만 찍는다.

    python core/data/tg_rooms.py --nd <news-data 폴더> --out <장부>/snap/tg/rooms.json --look 로켓슬라
"""
import argparse, asyncio, datetime as dt, json, os, re, sys

KST = dt.timezone(dt.timedelta(hours=9))


def squash(s):
    return re.sub(r'[\s·・|,()\[\]\'"]+', '', s or '').lower()


def hit(title, words):
    return any(squash(w) in squash(title) for w in words if w)


def folder_rooms(filters):
    """폴더 이름 → 든 방 번호들."""
    out = {}
    for f in filters:
        t = getattr(f, 'title', None)
        t = getattr(t, 'text', t)
        if not t:
            continue
        peers = list(getattr(f, 'include_peers', None) or []) + list(getattr(f, 'pinned_peers', None) or [])
        out[t.strip()] = {getattr(p, k) for p in peers for k in ('channel_id', 'chat_id', 'user_id') if hasattr(p, k)}
    return out


def shape(ms):
    """글의 생김새만 센다(본문은 남기지 않음): 글 수, 글자 수, 링크만 있는 글, 그림과 파일."""
    t = [(m.message or '').strip() for m in ms]
    n = sorted(len(x) for x in t if x)
    only = [x for x in t if re.fullmatch(r'https?://\S+', x)]
    return {'posts': len(ms), 'text': len(n), 'chars_mid': n[len(n) // 2] if n else 0, 'chars_max': n[-1] if n else 0, 'over_500': sum(k > 500 for k in n),
            'link_only': len(only), 'naver_only': sum('naver.me' in x or 'naver.com' in x for x in only),
            'photo': sum(bool(getattr(m, 'photo', None)) for m in ms),
            'file': sum(bool(getattr(m, 'file', None) and m.file.name) for m in ms), 'from': kst(ms[-1].date) if ms else None}


def kst(d):
    return d.astimezone(KST).strftime('%Y-%m-%d %H:%M') if d else None


async def rooms(client, filters, look, is_user):
    fold = folder_rooms(filters)
    rows = []
    async for d in client.iter_dialogs():
        found = hit(d.name, look)
        if is_user(d.entity) and not found:   # 1:1 대화는 이름도 남기지 않는다
            continue
        row = {'title': d.name, 'last': kst(d.date), 'joined': kst(getattr(d.entity, 'date', None)),
               'folders': sorted(t for t, ids in fold.items() if d.entity.id in ids), 'archived': d.folder_id == 1}
        if found:
            ms = [m async for m in client.iter_messages(d.entity, limit=300)]
            row['recent'] = [{'time': kst(m.date), 'text': (m.message or '')[:600]} for m in ms[:6]]
            row['shape'] = shape(ms)
        rows.append(row)
    return {'folders': {t: len(ids) for t, ids in fold.items()}, 'rooms': rows}


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--nd', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--look', default='로켓슬라')
    a = ap.parse_args()
    sys.path.insert(0, os.path.join(a.nd, 'tools'))
    from telethon import TelegramClient, functions, types
    from telethon.sessions import StringSession
    from tg_common import api_credentials, load_session
    api_id, api_hash = api_credentials()
    async with TelegramClient(StringSession(load_session()), api_id, api_hash) as client:
        res = await client(functions.messages.GetDialogFiltersRequest())
        doc = await rooms(client, getattr(res, 'filters', res), a.look.split('|'), lambda e: isinstance(e, types.User))
    doc = {'at': dt.datetime.now(KST).isoformat(timespec='minutes'), 'look': a.look, **doc}
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, 'w', encoding='utf-8', errors='replace') as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    print(f"방 {len(doc['rooms'])}곳, 폴더 {len(doc['folders'])}개, 찾는 이름과 맞는 방 {sum('recent' in r for r in doc['rooms'])}곳")


if __name__ == '__main__':
    asyncio.run(main())
