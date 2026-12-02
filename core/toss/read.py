"""앱이 토스 자료를 읽는 한 줄 — 토스에 직접 가지 말고 이것만 쓴다(core/toss/README.md).

  import sys; sys.path.insert(0, '<허브>/core/toss')      # 서버 작업은 "$RUNNER_HUB/core/toss"
  from read import load, close_map, price_map
  d = load('us_daily', max_age_h=20)        # 없거나 묵었으면 None → 앱은 원래 원천(야후 등)으로 넘어간다
  closes = close_map('us_daily')            # {'AAPL': {'d': '2026-11-27', 'c': 278.1}, ...}

읽는 차례
  1) 서버 공유 폴더  $RUNNER_ROOT/share/toss/latest/<종류>.json  (서버에서 도는 작업 — 가장 빠르고 새것)
  2) 비공개 원장     seoks-ledger snap/toss/latest/<종류>.json     (Claude 예약·클라우드 — 깃허브 토큰 GITHUB_TOKEN 필요)
     로컬에 원장 복제본이 있으면 TOSS_LEDGER=<폴더> 로 알려 주면 그 파일을 먼저 본다.
명령줄 시험: python3 read.py us_daily  → 날짜·개수·몇 시간 전인지
"""
import datetime as dt, json, os, sys, urllib.request
from zoneinfo import ZoneInfo

KST = ZoneInfo('Asia/Seoul')
ROOT = os.environ.get('RUNNER_ROOT', '/srv/seoks')


def _age_h(doc):
    try:
        t = dt.datetime.fromisoformat(doc['asof_kst'])
        return (dt.datetime.now(KST) - t).total_seconds() / 3600
    except (KeyError, ValueError, TypeError):
        return 1e9


def _local(kind, src='toss'):
    for d in ((os.environ.get('TOSS_SHARE') if src == 'toss' else None) or os.path.join(ROOT, 'share', src),
              os.path.join(os.environ['TOSS_LEDGER'], 'snap', src) if os.environ.get('TOSS_LEDGER') else None):
        if not d:
            continue
        try:
            return json.load(open(os.path.join(d, 'latest', kind + '.json'), encoding='utf-8'))
        except (OSError, ValueError):
            continue
    return None


def _ledger(kind, src='toss'):
    tok = os.environ.get('GITHUB_TOKEN') or os.environ.get('GH_TOKEN')
    if not tok:
        return None
    u = f'https://api.github.com/repos/hangseokemail-spec/seoks-ledger/contents/snap/{src}/latest/{kind}.json'
    req = urllib.request.Request(u, headers={'Accept': 'application/vnd.github.raw', 'User-Agent': 'seoks-toss-read',
                                             'Authorization': 'Bearer ' + tok})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read())
    except Exception:  # noqa — 못 읽으면 None, 앱은 원래 원천으로
        return None


def load(kind, max_age_h=None, src='toss'):
    """kind(토스): us_daily us_prices us_rank us_live kr_index kr_rank kr_flow fx calendar calendar_us master_<시장> sectors
    kind(한투, src='kis'): us_breadth us_flow us_news kr_funds kr_view"""
    doc = _local(kind, src)
    if doc is None or (max_age_h is not None and _age_h(doc) > max_age_h):
        alt = _ledger(kind, src)
        if alt is not None and (doc is None or _age_h(alt) < _age_h(doc)):
            doc = alt
    if doc is None or (max_age_h is not None and _age_h(doc) > max_age_h):
        return None
    return doc


def close_map(kind='us_daily', max_age_h=20):
    """종목 → 가장 최근 일봉 종가(수정주가). 못 받았으면 빈 dict."""
    doc = load(kind, max_age_h)
    out = {}
    for s, bars in ((doc or {}).get('data') or {}).items():
        if bars:
            try:
                out[s] = {'d': bars[0]['d'], 'c': float(bars[0]['c'])}
            except (TypeError, ValueError, KeyError):
                pass
    return out


def price_map(kind='us_prices', max_age_h=20):
    """종목 → 지금 값(us_prices는 마감 직후 값 — 애프터마켓이 섞일 수 있음, 종가는 close_map). us_live도 됨."""
    doc = load(kind, max_age_h)
    data = (doc or {}).get('data') or {}
    if kind == 'us_live':
        data = data.get('prices') or {}
    out = {}
    for s, v in data.items():
        try:
            out[s] = float(v['p'])
        except (TypeError, ValueError, KeyError):
            pass
    return out


def live_map(max_age_min=3):
    """토스 웹소켓 실시간(core/toss/stream.py → $RUNNER_ROOT/share/toss/live/quotes.json) 종목 → 가격.
    max_age_min 안의 체결만. 서버 밖·데몬 없음·묵음이면 {} → us_live·풀·야후로 (O-hq-토스실시간)."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data'))
    try:
        import prices
        return {t: v[0] for t, v in prices.toss_live(max_age_min=max_age_min).items()}
    except Exception:  # noqa
        return {}


if __name__ == '__main__':
    for k in sys.argv[1:] or ['us_daily']:
        src, _, k = k.rpartition(':')            # 한투는 kis:us_breadth
        d = load(k, src=src or 'toss')
        print(k, '없음' if d is None else f"날짜 {d.get('date')} · {d.get('n')}개 · 못 받음 {len(d.get('failed') or [])} · {_age_h(d):.1f}시간 전")
