"""가격 신선도 검사 — '마지막으로 끝난 미국 거래일'(마감 + grace분, 반일장·휴장 반영).
2026-12-01 장중 판 사고(코드 푸시가 뉴욕 15:01에 매일 갱신을 깨워 장중 값이 '11/30 종가'로 들어감) 뒤, O-hq-시세판정점검.

- 기준은 허브 공동 시세 풀의 core/data/prices.py `last_us_session(now, grace_min)` 하나를 쓴다(달력은 core/calendar.json).
  그 파일을 못 읽으면 같은 규칙의 짧은 대체 함수(아래 _fallback)로 계산한다.
- fetch.py: 이 날짜보다 뒤의 봉(끝나지 않은 오늘 봉)은 받지도 캐시에 남기지도 않는다(intraday.py만 예외).
- engine.py --daily: 마지막 봉 날짜가 이 날짜와 다르면 실패로 끝낸다(커밋 안 함 → 예비 실행이 다시).
- sayo_api.prep: 종목 분석 기준일이 이 날짜보다 앞서면 판정하지 않고 미룬다.
시험용 지금 시각: 환경 변수 PRICES_NOW='2026-12-01 06:30'(KST, prices.py와 같음).
"""
import os, sys, json, datetime as dt
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.normpath(os.path.join(HERE, "..", ".."))
KST = dt.timezone(dt.timedelta(hours=9))
NY = ZoneInfo("America/New_York")
GRACE_MIN = 15


def now_kst():
    s = os.environ.get("PRICES_NOW")
    if s:
        return dt.datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=KST)
    return dt.datetime.now(KST)


def _cal():
    for p in (os.path.join(HUB, "core", "calendar.json"), os.path.join(os.environ.get("RUNNER_HUB", ""), "core", "calendar.json")):
        try:
            return json.load(open(p, encoding="utf-8")).get("us") or {}
        except (OSError, ValueError):
            continue
    return {}


def bounds(d):
    """그 미국 날짜의 정규장 (시작, 마감) — 뉴욕 시각. 휴장·주말이면 None. 반일장은 13:00 마감."""
    us = _cal()
    if d.weekday() >= 5 or d.isoformat() in (us.get("closed") or {}):
        return None
    half = d.isoformat() in (us.get("half_days") or [])
    hm = lambda s: dt.datetime.combine(d, dt.time(*map(int, s.split(":"))), NY)
    return hm(us.get("open", "09:30")), hm(us.get("half_close", "13:00") if half else us.get("close", "16:00"))


def _fallback(now, grace_min):
    t = now.astimezone(NY)
    d = t.date()
    for _ in range(12):
        b = bounds(d)
        if b and t >= b[1] + dt.timedelta(minutes=grace_min):
            return d
        d -= dt.timedelta(days=1)
    return d


def last_session(now=None, grace_min=GRACE_MIN):
    """마감 뒤 grace_min분이 지나 '끝난' 마지막 미국 거래일(date)."""
    now = now or now_kst()
    try:
        p = os.path.join(HUB, "core", "data")
        if p not in sys.path: sys.path.append(p)
        import prices
        return prices.last_us_session(now, grace_min)
    except Exception:
        return _fallback(now, grace_min)


def day_ts(d):
    """fetch.py 캐시 줄의 키(그 날 UTC 자정 유닉스 초)."""
    return int(dt.datetime(d.year, d.month, d.day, tzinfo=dt.timezone.utc).timestamp())


if __name__ == "__main__":
    print(last_session())
