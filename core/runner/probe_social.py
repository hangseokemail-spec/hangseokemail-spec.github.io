#!/usr/bin/env python3
"""서버(아마존 서울 IP)에서 텔레그램·유튜브·Reddit 수집 통로가 열리는지 한 번 보는 시험 (주문 O-hq-13, 2026-11-29).

아무것도 모으거나 저장소 자료를 바꾸지 않는다 — 통로마다 HTTP 상태·건수·걸린 시간만 남긴다.
  python3 core/runner/probe_social.py --nd <news-data 폴더> --out core/ops/probe_social.json
비밀값(있으면 씀, 없으면 '키 없음'으로 적고 넘어감): TG_API_ID·TG_API_HASH(텔레그램 세션 열쇠), YOUTUBE_API_KEY,
GEMINI_API_KEY, GEMINI_RESEARCH_KEY. 값은 출력·기록하지 않는다(오류 문구에서도 지움).
언제나 0으로 끝난다(시험 결과는 파일에).
"""
import argparse, datetime as dt, json, os, socket, sys, time

KST = dt.timezone(dt.timedelta(hours=9))
UA = 'Mozilla/5.0 (X11; Linux x86_64) seoks-probe/1.0'
KEYS = [os.environ.get(n, '') for n in ('TG_API_ID', 'TG_API_HASH', 'YOUTUBE_API_KEY', 'GEMINI_API_KEY', 'GEMINI_RESEARCH_KEY')]


def clean(s):
    s = str(s)
    for k in KEYS:
        if k and len(k) > 4:
            s = s.replace(k, '***')
    return s[:160]


def http(url, params=None, allow_redirects=False):
    import requests
    t0 = time.time()
    r = requests.get(url, params=params, headers={'User-Agent': UA}, timeout=20, allow_redirects=allow_redirects)
    loc = r.headers.get('location', '')
    return r, int((time.time() - t0) * 1000), loc


def probe(name, fn, out):
    t0 = time.time()
    try:
        res = fn() or {}
    except Exception as e:  # 한 통로가 실패해도 나머지는 본다
        res = {'ok': False, 'note': clean(f'{type(e).__name__}: {e}')}
    res.setdefault('ms', int((time.time() - t0) * 1000))
    res = {'name': name, **res}
    out.append(res)
    print(f"{name:22s} {'통과' if res.get('ok') else '막힘/실패' if res.get('ok') is False else '-'} "
          f"{res.get('status', '')} {res.get('n', '')} {res.get('note', '')}")


# ── 텔레그램 ──
def tg_tcp():
    t0 = time.time()
    with socket.create_connection(('149.154.167.51', 443), timeout=10):
        pass
    return {'ok': True, 'status': 'tcp', 'ms': int((time.time() - t0) * 1000), 'note': 'MTProto DC2 443 닿음'}


def tg_session(nd):
    if not (os.environ.get('TG_API_ID') and os.environ.get('TG_API_HASH')):
        return {'ok': None, 'note': '키 없음(TG_API_ID·TG_API_HASH)'}
    if not os.path.exists(os.path.join(nd, 'config', 'tg_session.enc')):
        return {'ok': None, 'note': 'news-data config/tg_session.enc 없음'}
    sys.path.insert(0, os.path.join(nd, 'tools'))
    import asyncio
    from telethon import TelegramClient
    from telethon.sessions import StringSession
    from tg_common import api_credentials, load_session

    async def go():
        api_id, api_hash = api_credentials()
        # 세션은 읽기만 — 다시 저장하지 않는다(수집 작업과 같은 세션, 동시에 두 곳에서 쓰지 않게 03:40·04:28과 겹치지 않는 낮 시각)
        async with TelegramClient(StringSession(load_session()), api_id, api_hash) as c:
            ok = await c.is_user_authorized()
            n = 0
            async for _ in c.iter_dialogs(limit=30):
                n += 1
            return ok, n
    ok, n = asyncio.run(go())
    return {'ok': bool(ok), 'status': '인증됨' if ok else '인증 안 됨', 'n': n, 'note': f'대화방 {n}곳 보임(이름·본문은 안 읽음)'}


# ── 유튜브 ──
def yt_api():
    key = os.environ.get('YOUTUBE_API_KEY') or os.environ.get('GEMINI_API_KEY')
    if not key:
        return {'ok': None, 'note': '키 없음(YOUTUBE_API_KEY)'}
    after = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=24)).strftime('%Y-%m-%dT%H:%M:%SZ')
    r, ms, _ = http('https://www.googleapis.com/youtube/v3/search',
                    {'part': 'id', 'q': '미국 주식', 'type': 'video', 'order': 'viewCount', 'publishedAfter': after,
                     'regionCode': 'KR', 'relevanceLanguage': 'ko', 'maxResults': 5, 'key': key})
    n = len(r.json().get('items', [])) if r.ok else 0
    why = '' if r.ok else clean(r.json().get('error', {}).get('message', '') if 'json' in r.headers.get('content-type', '') else '')
    return {'ok': r.ok, 'status': r.status_code, 'n': n, 'ms': ms, 'note': why or f'검색 결과 {n}편(쿼터 100)'}


def gemini_models(env_name):
    key = os.environ.get(env_name)
    if not key:
        return {'ok': None, 'note': f'키 없음({env_name})'}
    r, ms, _ = http('https://generativelanguage.googleapis.com/v1beta/models', {'key': key, 'pageSize': 100})
    n = len(r.json().get('models', [])) if r.ok else 0
    return {'ok': r.ok, 'status': r.status_code, 'n': n, 'ms': ms, 'note': f'모델 {n}개 보임(유튜브 요약·레딧 조사에 씀, 돈 안 듦)'}


def yt_watch():
    r, ms, loc = http('https://www.youtube.com/watch?v=jNQXAC9IVRw')
    blocked = 'google.com/sorry' in loc
    return {'ok': (r.status_code == 200), 'status': r.status_code, 'ms': ms,
            'note': ('봇 확인(google.com/sorry)으로 막힘 — 수집기는 이 길을 안 씀(Data API·Gemini가 대신)' if blocked
                     else '열림' if r.status_code == 200 else f'넘김 {loc[:60]}')}


def yt_timedtext():
    r, ms, loc = http('https://www.youtube.com/api/timedtext', {'v': 'jNQXAC9IVRw', 'lang': 'en'})
    return {'ok': r.status_code == 200 and len(r.content) > 50, 'status': r.status_code, 'n': len(r.content), 'ms': ms,
            'note': '자막(참고용 — 수집기는 자막을 안 받음)' + (' 빈 응답' if r.status_code == 200 and len(r.content) <= 50 else '')}


# ── Reddit ──
def reddit(url):
    def f():
        r, ms, loc = http(url)
        n = 0
        if r.ok and 'json' in r.headers.get('content-type', ''):
            n = len(((r.json() or {}).get('data') or {}).get('children') or [])
        note = ('로그인으로 넘김' if 'login' in loc else '막힘(데이터센터 IP)' if r.status_code in (403, 429) else
                f'글 {n}개' if r.ok else '')
        return {'ok': r.ok and n > 0, 'status': r.status_code, 'n': n, 'ms': ms,
                'note': note + ' — 수집기는 레딧을 직접 안 긁음(Gemini 검색·Codex 웹 검색)'}
    return f


def web(url, what):
    def f():
        r, ms, loc = http(url)
        return {'ok': r.status_code < 400, 'status': r.status_code, 'ms': ms, 'note': what}
    return f


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--nd', default='nd', help='news-data 폴더(텔레그램 세션 파일)')
    ap.add_argument('--out', default='core/ops/probe_social.json')
    a = ap.parse_args()
    res = []
    probe('telegram_tcp', tg_tcp, res)
    probe('telegram_session', lambda: tg_session(a.nd), res)
    probe('youtube_data_api', yt_api, res)
    probe('gemini_free_key', lambda: gemini_models('GEMINI_API_KEY'), res)
    probe('gemini_paid_key', lambda: gemini_models('GEMINI_RESEARCH_KEY'), res)
    probe('youtube_watch', yt_watch, res)
    probe('youtube_timedtext', yt_timedtext, res)
    probe('reddit_json', reddit('https://www.reddit.com/r/stocks/hot.json?limit=5'), res)
    probe('reddit_old_json', reddit('https://old.reddit.com/r/stocks/hot.json?limit=5'), res)
    probe('chatgpt_codex', web('https://chatgpt.com/', 'Codex(GPT 조사원·레딧 GPT) 길'), res)
    probe('finviz_elite', web('https://elite.finviz.com/', 'Finviz(수집·마감 숫자) 길'), res)
    try:
        import resource
        rss = int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)
    except Exception:
        rss = None
    doc = {'at': dt.datetime.now(KST).isoformat(timespec='seconds'), 'by': 'core/runner/probe_social.py (O-hq-13 시험 작업)',
           'where': os.environ.get('RUNNER_JOB') and 'server' or 'local', 'rss_mb': rss,
           'need': {'telegram': ['telegram_tcp', 'telegram_session'], 'youtube': ['youtube_data_api', 'gemini_paid_key|gemini_free_key'],
                    'reddit': ['gemini_paid_key|gemini_free_key', 'chatgpt_codex']},
           'results': res}
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, 'w', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    print(f'시험 끝 — {a.out} (가장 큰 메모리 {rss}MB)')


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        print('시험 도구 오류', clean(e))
    sys.exit(0)
