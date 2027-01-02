#!/usr/bin/env python3
"""TipRanks MCP API(무료 키, 월 50회) → 공동 데이터 풀 그림자 — O-hq-팁랭크스(2026-12-12).

석스님 12/12 08:23~08:51: 팁랭크스를 데이터 원천으로 — "보유 종목·매수·매도 후보 위주로 다른 곳에서 얻기 어려운 수치(컨센서스 등)를
주 1회, 특정 이벤트 때 한 번 더". 유료 Premium은 보류, 무료 API 키(월 50회)를 서버 코드로 먼저 쓴다.

  python3 core/data/tipranks.py assets --hub .        # 명부 전체 요약(get_assets_data, 한 번에 최대 45종목) → core/data/tr_assets.json
  python3 core/data/tipranks.py usage --hub .         # 남은 횟수만(get_my_usage — 한도에 안 셈)
  python3 core/data/tipranks.py event --hub .         # 실적 뒤 애널리스트 등급 변경(get_recent_analyst_ratings) — 시총 상위 30, 하루 최대 2종목
                                                      #   → core/data/tipranks/ratings/<티커>-<발표일>.json
  python3 core/data/tipranks.py assets --hub . --dry  # 명부·묶음 수만 보고 부르지 않음

명부: TOP100(공개 top100 data meta.json) + 101~150위 확장(ext150.json) + 실적 레이더 명부(core/radar/universe.json).
보유 종목은 따로 넣지 않는다 — 공개 파일이라 명부만 보고도 보유가 드러나면 안 됨(추천 풀이 150위 안이라 대부분 이미 들어 있음).

한 번 부를 때 여러 종목을 받는다(12/12 시험: 40종목 한 번에 40개 모두) → 180종목이어도 4~5회. 매번 get_my_usage로
남은 횟수를 먼저 보고, 이번 회차를 쓴 뒤에도 RESERVE(이벤트·깊이 보기 몫)가 남을 때만 부른다.

키(TIPRANKS_API_KEY = 계정 A 메일 키 하나만 — 약관상 여러 키로 한도를 합치지 않음, 12/12)는 서버 비밀값에만, 어디에도 적지 않는다. 주소에 키를 붙이지 않고 Authorization 머리말로만 보낸다(로그에 안 남게).
키가 없거나 첫 연결이 실패하면 그날은 파일을 건드리지 않고 정상 종료(건너뜀). 표준 라이브러리만 씀.
"""
import argparse
import datetime as dt
import json
import os
import sys
import time
import urllib.error
import urllib.request

URL = 'https://mcp.tipranks.com/mcp/'
NAMES = ('TIPRANKS_API_KEY', 'TIPRANKS_KEY')   # 계정 A 메일로 만든 키
NAMES_B = ()   # 12/12 09:4x 끔 — 팁랭크스 약관 3절이 여러 키·계정으로 한도를 합치는 것을 금지(B 키는 서버에 있어도 읽지 않음)
TOP100_META = 'https://raw.githubusercontent.com/hangseokemail-spec/top100/data/meta.json'
EXT150 = ('https://raw.githubusercontent.com/hangseokemail-spec/top100/data/ext150.json',
          'https://raw.githubusercontent.com/hangseokemail-spec/top100/main/data/ext150.json')
BATCH = 45          # 한 번에 넣는 종목 수(12/12 40개 성공 — 조금만 늘림)
RESERVE = 10        # 키마다 이번 회차 뒤에도 남겨 둘 횟수(이벤트·석스님 질문 몫)
MAX_CALLS = 6       # 한 회차 상한
ASSET_CALLS = 4     # assets 한 회차 묶음 수(무료 월 50회 안). 넘치는 몫은 명부 맨 뒤(레이더에만 있는 회사)부터 뺀다
EV_TOP = 30         # event: 시총 상위 몇 위까지
EV_PER_DAY = 2      # event: 하루 최대 종목(=호출)
EV_KEEP = 2         # event: 이번 달 끝까지 남겨 둘 횟수
GAP = 7.0           # 초 — 무료 분당 10회 아래
COLS = ['ticker', 'companyName', 'sector', 'marketCap', 'price', 'smartScore', 'analystConsensus',
        'bestAnalystConsensus', 'priceTarget', 'priceTargetUpside', 'peRatio', 'dividendYield',
        'newsSentiment', 'hedgeFundsScore', 'insiderScore', 'ytdGainPct', 'yearlyGainPct',
        'nextEarningsDate', 'daysUntilEarnings']


def now_kst():
    return dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=9)


def key(names=NAMES):
    for n in names:
        v = (os.environ.get(n) or '').strip()
        if v:
            return v
    return ''


def keys():
    out = []
    for lab, names in (('A', NAMES), ('B', NAMES_B)):
        k = key(names)
        if k and k not in [x[1] for x in out]:
            out.append((lab, k))
    return out


def jsave(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))
        f.write('\n')
    os.replace(tmp, p)


def fetch_json(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'seoks-pool/1'}), timeout=20) as r:
            return json.loads(r.read().decode('utf-8'))
    except Exception:  # noqa: BLE001
        return None


# ── 명부 ──
def universe(hub):
    out, src = [], {}

    def add(t, where):
        t = (t or '').strip().upper().replace('-', '.')
        if not t or not t.replace('.', '').isalpha() or len(t) > 7:
            return
        if t not in src:
            out.append(t)
            src[t] = where

    m = fetch_json(TOP100_META) or {}
    for t in m.get('top') or []:
        if isinstance(t, str):
            add(t, 'top100')
    for u in EXT150:
        e = fetch_json(u)
        if e:
            for r in e.get('rows') or []:
                add(r.get('t'), 'ext150')
            break
    try:
        uj = json.load(open(os.path.join(hub, 'core', 'radar', 'universe.json'), encoding='utf-8'))
        for e in uj.get('entries', []):
            add(e.get('ticker'), 'radar')
    except Exception:  # noqa: BLE001
        pass
    return out, src


# ── MCP(Streamable HTTP) 최소 손님 ──
class MCP:
    def __init__(self, k):
        self.k, self.sid, self.n, self.last = k, None, 0, 0.0

    def _post(self, body, want_id=None):
        h = {'Content-Type': 'application/json', 'Accept': 'application/json, text/event-stream',
             'Authorization': 'Bearer ' + self.k, 'User-Agent': 'seoks-pool/1'}
        if self.sid:
            h['Mcp-Session-Id'] = self.sid
            h['MCP-Protocol-Version'] = '2025-06-18'
        req = urllib.request.Request(URL, data=json.dumps(body).encode(), headers=h, method='POST')
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                sid = r.headers.get('Mcp-Session-Id')
                if sid:
                    self.sid = sid
                ctype = (r.headers.get('Content-Type') or '').lower()
                raw = r.read().decode('utf-8', 'replace')
        except urllib.error.HTTPError as e:
            return None, f'HTTP {e.code}'
        except Exception as e:  # noqa: BLE001
            return None, type(e).__name__
        if want_id is None:
            return {}, None
        msgs = []
        if 'event-stream' in ctype:
            buf = []
            for line in raw.splitlines():
                if line.startswith('data:'):
                    buf.append(line[5:].strip())
                elif not line.strip() and buf:
                    msgs.append('\n'.join(buf))
                    buf = []
            if buf:
                msgs.append('\n'.join(buf))
        else:
            msgs = [raw]
        for s in msgs:
            try:
                j = json.loads(s)
            except Exception:  # noqa: BLE001
                continue
            for one in (j if isinstance(j, list) else [j]):
                if isinstance(one, dict) and one.get('id') == want_id:
                    if one.get('error'):
                        return None, 'RPC ' + str(one['error'].get('message', ''))[:120]
                    return one.get('result') or {}, None
        return None, '응답에 결과 없음'

    def rpc(self, method, params):
        self.n += 1
        return self._post({'jsonrpc': '2.0', 'id': self.n, 'method': method, 'params': params}, want_id=self.n)

    def start(self):
        res, err = self.rpc('initialize', {'protocolVersion': '2025-06-18', 'capabilities': {},
                                           'clientInfo': {'name': 'seoks-pool', 'version': '1'}})
        if res is None:
            return err
        self._post({'jsonrpc': '2.0', 'method': 'notifications/initialized'})
        return None

    def tool(self, name, args):
        wait = GAP - (time.time() - self.last)
        if wait > 0:
            time.sleep(wait)
        res, err = self.rpc('tools/call', {'name': name, 'arguments': args})
        self.last = time.time()
        if res is None:
            return None, err
        if res.get('isError'):
            txt = ' '.join(c.get('text', '') for c in res.get('content') or [] if isinstance(c, dict))
            return None, '도구 오류: ' + txt[:160]
        sc = res.get('structuredContent')
        if isinstance(sc, dict) and sc:
            return sc.get('result', sc) if set(sc) == {'result'} else sc, None
        for c in res.get('content') or []:
            if isinstance(c, dict) and c.get('type') == 'text':
                try:
                    return json.loads(c['text']), None
                except Exception:  # noqa: BLE001
                    return {'text': c['text']}, None
        return None, '내용 없음'


def usage(m, lab=''):
    u, err = m.tool('get_my_usage', {})
    if u is None:
        print(f'키 {lab} 남은 횟수 확인 실패:', err)
        return None
    print(f"팁랭크스 API 키 {lab}: {u.get('tier')} · 이번 달 {u.get('used')}/{u.get('limit')} 사용 · 남음 {u.get('remaining')} · 초기화 {u.get('resets_at')}")
    return u


RENAMED = {'PSTG': 'P'}   # 우리 명부는 옛 티커, 팁랭크스는 새 티커(core/data/yf_est.py와 같음). 결과는 옛 티커로 적는다


def ask_of(b):
    """묶음 b → {부를 티커: 우리 티커}. 새 티커가 이미 명부에 있으면 옛 이름 그대로 둔다."""
    return {(RENAMED[t] if t in RENAMED and RENAMED[t] not in b else t): t for t in b}


def do_assets(hub, ks, dry=False):
    names, src = universe(hub)
    if len(names) > BATCH * ASSET_CALLS:
        print(f'명부 {len(names)}종목 중 뒤 {len(names) - BATCH * ASSET_CALLS}종목은 이번에 빼고 부름')
        names = names[:BATCH * ASSET_CALLS]
    batches = [names[i:i + BATCH] for i in range(0, len(names), BATCH)]
    print(f'명부 {len(names)}종목 → {len(batches)}번에 나눠 부름(한 번 {BATCH}종목)')
    if dry or not names:
        return 0
    data, fail, used = {}, [], 0
    todo = list(batches)
    for lab, k in ks:
        if not todo:
            break
        m = MCP(k)
        err = m.start()
        if err:
            print(f'키 {lab} 연결 실패:', err)
            continue
        u = usage(m, lab)
        if u is None:
            continue
        rem = int(u.get('remaining') or 0)
        allow = min(MAX_CALLS - used, max(0, rem - RESERVE))
        if allow <= 0:
            print(f'키 {lab}: 남은 {rem}회가 예비 {RESERVE}회 이하 — 이 키는 건너뜀(이벤트 몫 지킴)')
            continue
        while todo and allow > 0:
            b = todo.pop(0)
            allow -= 1
            used += 1
            ask = ask_of(b)
            j, e = m.tool('get_assets_data', {'tickers': ','.join(ask)})
            rows = (j or {}).get('assetsData') if isinstance(j, dict) else None
            if not rows:
                print(f'키 {lab} 묶음 실패:', e or '빈 응답', f'({b[0]}…{b[-1]})')
                fail += b
                continue
            got = set()
            for r in rows:
                t = (r.get('ticker') or '').upper()
                t = ask.get(t, t)
                got.add(t)
                data[t] = [r.get(c) for c in COLS[1:]]
            fail += [t for t in b if t not in got]
        usage(m, lab)
    for b in todo:
        fail += b
    if todo:
        print(f'횟수가 모자라 {len(todo)}묶음은 못 부름(시총 순 — 뒤쪽 확장·레이더 종목, 다음 회차)')
    if not data:
        print('모두 실패 — 파일 그대로 둠')
        return 0
    at = now_kst()
    out = {'at': at.strftime('%Y-%m-%d %H:%M KST'), 'source': 'TipRanks MCP API(무료 키)', 'kind': 'assets_data',
           'mode': 'shadow', 'order': 'O-hq-팁랭크스',
           'note': '그림자 — 화면·점수에 넣는 것은 각 앱 규칙. 원천을 직접 부르지 말고 이 파일을 읽는다(core/data/SOURCES.md). '
                   'priceTargetUpside·dividendYield·감성 점수는 소수(0.05=5%), ytd·yearly는 퍼센트. bestAnalystConsensus = 적중률 상위 애널리스트만의 의견(전체와 갈리면 그 자체가 신호)',
           'cols': COLS, 'count': len(data), 'fail': fail, 'src': {t: src.get(t) for t in data},
           'data': data}
    jsave(os.path.join(hub, 'core', 'data', 'tr_assets.json'), out)
    # 주간 묶음 — 바뀐 것(컨센서스·스마트스코어·목표가) 비교용, 날짜별 한 장
    hist = {'at': out['at'], 'cols': ['smartScore', 'analystConsensus', 'bestAnalystConsensus', 'priceTarget', 'price'],
            'data': {t: [v[COLS.index(c) - 1] for c in ('smartScore', 'analystConsensus', 'bestAnalystConsensus', 'priceTarget', 'price')]
                     for t, v in data.items()}}
    jsave(os.path.join(hub, 'core', 'data', 'tipranks', 'hist', at.strftime('%Y-%m-%d') + '.json'), hist)
    print(f'{len(data)}종목 저장(실패 {len(fail)}) · 이번 회차 {used}회 사용')
    return 1


def us_today():
    return (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=5)).date()


def do_event(hub, ks):
    """실적 발표 1~2일(미국 날짜) 뒤 — 시총 상위 EV_TOP 안 종목의 최근 등급 변경 목록.
    정기 회차(assets)가 키마다 RESERVE(10)회를 남겨 두므로 그 몫을 쓴다. 이미 받은 발표는 다시 안 받음."""
    try:
        cal = json.load(open(os.path.join(hub, 'core', 'data', 'earnings_cal.json'), encoding='utf-8'))
        tr = json.load(open(os.path.join(hub, 'core', 'data', 'tr_assets.json'), encoding='utf-8'))
    except Exception as e:  # noqa: BLE001
        print('실적 일정·요약 파일 없음 — 건너뜀:', type(e).__name__)
        return 0
    ci = cal['cols']
    mc = tr['cols'].index('marketCap') - 1
    rank = sorted(tr['data'], key=lambda t: -(tr['data'][t][mc] or 0))[:EV_TOP]
    d0 = us_today()
    lo, hi = (d0 - dt.timedelta(days=3)).isoformat(), (d0 - dt.timedelta(days=1)).isoformat()
    outdir = os.path.join(hub, 'core', 'data', 'tipranks', 'ratings')
    want = []
    for r in cal['rows']:
        d, t = r[ci.index('date')], (r[ci.index('symbol')] or '').upper()
        if t in rank and d and lo <= d <= hi and not os.path.exists(os.path.join(outdir, f'{t}-{d}.json')):
            want.append((rank.index(t), t, d))
    want = sorted(want)[:EV_PER_DAY]
    if not want:
        print('최근 실적 발표한 시총 상위 종목 없음(또는 이미 받음) — 호출 없음')
        return 0
    lab, k = ks[0]
    m = MCP(k)
    err = m.start()
    if err:
        print('연결 실패:', err)
        return 0
    u = usage(m, lab)
    if u is None:
        return 0
    rem = int(u.get('remaining') or 0)
    n = 0
    for _, t, d in want:
        if rem - n <= EV_KEEP:
            print(f'남은 {rem - n}회 — 이번 달 끝 몫({EV_KEEP}) 지킴, 멈춤')
            break
        j, e = m.tool('get_recent_analyst_ratings', {'ticker': t})
        n += 1
        if not isinstance(j, dict) or not j.get('ratings'):
            print(f'{t} 실패:', e or '빈 응답')
            continue
        keep = {'at': now_kst().strftime('%Y-%m-%d %H:%M KST'), 'source': 'TipRanks MCP API(무료 키)', 'kind': 'analyst_ratings_after_earnings',
                'mode': 'shadow', 'order': 'O-hq-팁랭크스', 'ticker': t, 'earnings_date_us': d,
                'counts': j.get('counts'), 'totalRatings': j.get('totalRatings'),
                'cols': ['date', 'firm', 'analyst', 'rating', 'action', 'priceTarget', 'stars', 'successRate', 'excessReturn'],
                'rows': [[x.get('recommendationDate'), x.get('firm'), x.get('analystName') or x.get('name'), x.get('rating'), x.get('action'),
                          x.get('convertedPriceTarget') or x.get('priceTarget'), x.get('numOfStars'), x.get('successRate'), x.get('excessReturn')]
                         for x in (j.get('ratings') or [])]}
        jsave(os.path.join(outdir, f'{t}-{d}.json'), keep)
        print(f'{t}({d} 발표) 등급 {len(keep["rows"])}건 저장')
    return 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('what', choices=['assets', 'usage', 'event'])
    ap.add_argument('--hub', default='.')
    ap.add_argument('--dry', action='store_true')
    ap.add_argument('--out', default='', help='usage: 키마다 남은 횟수를 이 파일에(값은 등급·횟수만)')
    a = ap.parse_args()
    if a.what == 'assets' and a.dry:
        do_assets(a.hub, [], dry=True)
        return 0
    ks = keys()
    if not ks:
        print('팁랭크스 키 없음 — 건너뜀')
        return 0
    if a.what == 'usage':
        rep = {'at': now_kst().strftime('%Y-%m-%d %H:%M KST'), 'keys': {}}
        for lab, k in ks:
            m = MCP(k)
            err = m.start()
            u = None if err else usage(m, lab)
            rep['keys'][lab] = ({c: u.get(c) for c in ('tier', 'used', 'limit', 'remaining', 'resets_at')} if u
                                else {'error': err or '확인 실패'})
        if a.out:
            jsave(os.path.join(a.hub, a.out), rep)
        return 0
    if a.what == 'event':
        do_event(a.hub, ks)
        return 0
    do_assets(a.hub, ks)
    return 0


if __name__ == '__main__':
    sys.exit(main())
