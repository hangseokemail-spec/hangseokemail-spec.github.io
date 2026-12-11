"""굳는 시각표 — 자료마다 '그날 값이 확정되는 시각'을 한 곳에 (2026-12-12 석스님 "시각 제대로 정리해서 이런 문제 안 생기게 해").

규칙 원본: core/data/SETTLE.md
- 규칙 A(코드): 굳는 시각 전 값은 그 날짜의 종가로 저장하지 않는다 — cut()/is_final()을 모든 수집기가 쓴다.
- 규칙 B(시각): 작업의 그날 마지막 회차는 읽는 자료의 굳는 시각 뒤여야 한다(겨울 기준 — 한국 시각으로 가장 늦음).
- 규칙 C(발행): 판의 잠금 시각이 그 판 수치의 굳는 시각보다 앞이면 그 수치는 '확인 중' + 수정판 길이 있어야 한다.
점검: python3 core/tools/settle_check.py --hub .

시각은 모두 야후(공동 시세 풀 원천)에서 실제로 마지막 값이 멈추는 때를 잰 것(12/12 실측):
  ^GSPC 16:00 ET · ^VIX 16:15:01 ET · ^TNX 15:00 ET(Cboe 금리 지수) · CL=F·GC=F·DX-Y.NYB 16:59 ET(선물 세션 끝 17:00).
"""
import datetime as dt
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
KST = dt.timezone(dt.timedelta(hours=9))

# 종류 → (현지 굳는 시각, 반일장 굳는 시각, 여유 분, 설명)
TABLE = {
    'us_equity': ('16:00', '13:00', 10, '미국 주식·ETF·주가지수 — 정규장 마감(종가 단일가)'),
    'vix':       ('16:15', '13:15', 5,  'VIX 계열 — Cboe 정산 16:15 ET'),
    'us_rate':   ('15:00', '13:00', 10, 'Cboe 금리 지수 ^TNX·^FVX·^TYX·^IRX — 15:00 ET'),
    'futures':   ('17:00', '13:45', 10, 'CME·ICE 선물(=F)과 달러인덱스 — 세션 끝 17:00 ET(야후 종가는 정산가가 아니라 세션 마지막 체결)'),
    'kr':        ('15:30', '15:30', 30, '한국 주식·지수 — 15:30 KST 마감(한국 시각)'),
    'snapshot':  (None, None, 0,         '환율(=X)·코인(-USD) — 마감이 없음. 값마다 받은 시각을 붙이고 종가라고 부르지 않음'),
}
# 발표형(장 마감과 무관 — 원천이 올리는 때). late_fill·fresh-propagate가 늦게 와도 채운다.
PUBLISHED = {
    'cboe_official': 'CBOE 일별 파일(VIX_History·풋콜·SKEW) — 대개 다음 미국 영업일, 한국 저녁~다음 날 아침',
    'fred':          'FRED — 하루 뒤(DGS* 16:15 ET 무렵, OAS·EFFR 더 늦음)',
    'treasury_csv':  '미 재무부 일별 수익률 CSV — 그날 17:00~18:00 ET(한국 07:00~08:00 겨울)',
    'fear_greed':    'CNN 공포탐욕 — 장중 계속 바뀜, 마감치는 16:00 ET 뒤(제미나이 시트 06:13)',
}
VIX_FAMILY = ('^VIX', '^VIX9D', '^VIX3M', '^VIX6M', '^VIX1D', '^VVIX')
US_RATE = ('^TNX', '^FVX', '^TYX', '^IRX')

# 판 → (잠금 시각 KST, 요일, 읽는 종류) — 규칙 C
PAPERS = {
    'Seok\'s Paper': ('07:00', '화~토', ['us_equity', 'vix', 'us_rate', 'futures']),
    '증시 풍향계': ('07:00', '화~토', ['us_equity', 'vix', 'us_rate', 'futures']),
    '석스 브리프': ('08:20', '화~토', ['us_equity', 'vix', 'us_rate', 'futures']),
    '석코노미': ('09:50', '토', ['us_equity', 'vix', 'us_rate', 'futures']),
}


def kind_of(sym):
    s = str(sym).upper()
    if s in VIX_FAMILY:
        return 'vix'
    if s in US_RATE:
        return 'us_rate'
    if s.endswith('=F') or s in ('DX-Y.NYB',):
        return 'futures'
    if s.endswith(('=X', '-USD')):
        return 'snapshot'
    if s.endswith(('.KS', '.KQ')) or s in ('^KS11', '^KQ11', '^KS200'):
        return 'kr'
    if s.startswith('^') and s not in ('^GSPC', '^IXIC', '^DJI', '^NDX', '^RUT', '^SOX'):
        return None   # 해외 지수 등 — 각 거래소 시각(prices.py가 거래소 정규장 끝 + 15분으로 따로 봄)
    if '.' in s and s.split('.')[-1] in ('T', 'HK', 'L', 'PA', 'DE', 'TO', 'AX', 'SS', 'SZ', 'TW'):
        return None
    return 'us_equity'


def _cal():
    try:
        with open(os.path.join(HERE, '..', 'calendar.json'), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def ny_offset(d):
    """미국 동부 UTC 차이: 3월 둘째 일요일 ~ 11월 첫째 일요일 -4, 아니면 -5."""
    mar = dt.date(d.year, 3, 8); mar += dt.timedelta(days=(6 - mar.weekday()) % 7)
    nov = dt.date(d.year, 11, 1); nov += dt.timedelta(days=(6 - nov.weekday()) % 7)
    return -4 if mar <= d < nov else -5


def final_kst(kind, d):
    """그 날짜(현지 날짜) 값이 굳는 시각(여유 포함)을 KST datetime으로. snapshot·모르는 종류는 None."""
    t = TABLE.get(kind)
    if not t or not t[0]:
        return None
    hm, half_hm, grace, _ = t
    if kind == 'kr':
        h, m = map(int, hm.split(':'))
        return dt.datetime(d.year, d.month, d.day, h, m, tzinfo=KST) + dt.timedelta(minutes=grace)
    us = _cal().get('us', {})
    half = d.isoformat() in (us.get('half_days') or [])
    h, m = map(int, (half_hm if half else hm).split(':'))
    utc = dt.datetime(d.year, d.month, d.day, h, m) - dt.timedelta(hours=ny_offset(d))
    return utc.replace(tzinfo=dt.timezone.utc).astimezone(KST) + dt.timedelta(minutes=grace)


def is_final(sym_or_kind, d, now=None):
    """그 날짜 봉이 굳었나. 종류를 모르면 True(판정 밖)."""
    kind = sym_or_kind if sym_or_kind in TABLE else kind_of(sym_or_kind)
    if isinstance(d, str):
        d = dt.date.fromisoformat(d)
    f = final_kst(kind, d) if kind else None
    if f is None:
        return True
    return (now or dt.datetime.now(KST)) >= f


def cut(rows, sym, now=None, key=None):
    """[(날짜, …)] 또는 [{'date': …}]에서 아직 안 굳은 날짜를 뺀다(규칙 A)."""
    out = []
    for r in rows:
        d = r[key] if key else (r['date'] if isinstance(r, dict) else r[0])
        if is_final(sym, d, now):
            out.append(r)
    return out


def safe_hm(kind, season):
    """겨울('w')·여름('s') 평일 기준 굳는 시각(여유 포함)을 KST 'HH:MM'과 그 시각이 다음 날인지."""
    d = dt.date(2026, 12, 9) if season == 'w' else dt.date(2026, 7, 8)   # 평일 수요일
    f = final_kst(kind, d)
    if f is None:
        return None, None
    return f.strftime('%H:%M'), (f.date() - d).days
