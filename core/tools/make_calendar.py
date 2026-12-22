"""core/calendar.json 만들기 — 미국(NYSE)·한국(KRX) 휴장일과 조기 폐장 한 벌.
근거: python holidays 패키지(financial_holidays) + 가판대 projects.json usMarketClosed + TOP100 quotes_loop.py HOLIDAYS·HALF_DAYS 대조(2026-11-26 세 곳 모두 같음).
해마다 11~12월에 다음 해를 더해 다시 돌린다: python3 core/tools/make_calendar.py 2026 2027 2028
"""
import json, sys, datetime as dt
import holidays

years = [int(y) for y in sys.argv[1:]] or [2026, 2027]
# NYSE 조기 폐장(13:00 ET). 패키지에 없어 직접 둔다(NYSE 공지 기준).
US_HALF = {'2026-11-27', '2026-12-24', '2027-11-26', '2028-07-03', '2028-11-24'}
ny = holidays.financial_holidays('NYSE', years=years)
kr = holidays.financial_holidays('XKRX', years=years)
out = {
    "_설명": "Seoks 통합 휴장일 표. 모든 앱은 이 파일 하나를 읽는다(core/PLAN.md 3절). 날짜는 그 시장의 현지 날짜.",
    "updated": dt.date.today().isoformat(),
    "years": years,
    "us": {"market": "NYSE", "tz": "America/New_York", "open": "09:30", "close": "16:00", "half_close": "13:00",
           "closed": {str(d): n for d, n in sorted(ny.items())},
           "half_days": sorted(US_HALF)},
    "kr": {"market": "KRX", "tz": "Asia/Seoul", "open": "09:00", "close": "15:30",
           "closed": {str(d): n for d, n in sorted(kr.items())},
           "note": "holidays 패키지 기준. 임시공휴일·선거일 지정은 KRX 공지로 확인해 고친다"},
}
json.dump(out, open('core/calendar.json', 'w'), ensure_ascii=False, indent=1)
print('core/calendar.json', len(out['us']['closed']), len(out['kr']['closed']))
