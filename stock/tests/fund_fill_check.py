#!/usr/bin/env python3
"""묶음 자료에 빠진 보고서를 원본 XBRL에서 채우는 길 시험(네트워크 안 씀) — python3 stock/tests/fund_fill_check.py"""
import datetime as dt, os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import fetch_fund as ff  # noqa: E402

CIK = 1326160
TODAY = dt.date(2026, 12, 23)


def ctx(i, a, b=None, seg="", who=CIK):
    p = f"<startDate>{a}</startDate><endDate>{b}</endDate>" if b else f"<instant>{a}</instant>"
    return f'<context id="{i}"><entity><identifier scheme="http://www.sec.gov/CIK">{who:010d}</identifier>{seg}</entity><period>{p}</period></context>'


def inst(body, ctxs):
    return (f'<?xml version="1.0"?><xbrl xmlns="http://www.xbrl.org/2003/instance" xmlns:us-gaap="http://fasb.org/us-gaap/2026" xmlns:duk="http://duke.com/2026"'
            f' xmlns:iso4217="http://www.xbrl.org/2003/iso4217" xmlns:xbrli="http://www.xbrl.org/2003/instance" xmlns:xbrldi="http://xbrl.org/2006/xbrldi">{ctxs}'
            '<unit id="u"><measure>iso4217:USD</measure></unit><unit id="s"><measure>xbrli:shares</measure></unit>'
            '<unit id="e"><divide><unitNumerator><measure>iso4217:USD</measure></unitNumerator><unitDenominator><measure>xbrli:shares</measure></unitDenominator></divide></unit>'
            f'{body}</xbrl>').encode()


SEG = '<segment><xbrldi:explicitMember dimension="dei:LegalEntityAxis">duk:Sub</xbrldi:explicitMember></segment>'
F = lambda tag, c, v, u="u": f'<us-gaap:{tag} contextRef="{c}" unitRef="{u}" decimals="-6">{v}</us-gaap:{tag}>'  # noqa: E731
Q2 = inst(F("Revenues", "q", 7000) + F("Revenues", "sub", 9999) + F("Revenues", "other", 8888) + F("NetIncomeLoss", "q", 900) + F("NetIncomeLoss", "y", 2500)
          + F("EarningsPerShareDiluted", "q", "1.25", "e") + F("NetCashProvidedByUsedInOperatingActivities", "y", 3000) + F("Assets", "i", 100000)
          + '<us-gaap:GrossProfit contextRef="q" unitRef="u" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:nil="true"/>'
          + '<duk:Revenues contextRef="q" unitRef="u">7777</duk:Revenues>',
          ctx("q", "2026-04-01", "2026-06-30") + ctx("y", "2026-01-01", "2026-06-30") + ctx("i", "2026-06-30")
          + ctx("sub", "2026-04-01", "2026-06-30", SEG) + ctx("other", "2026-04-01", "2026-06-30", who=999))
Q3 = inst(F("Revenues", "q", 8000) + F("NetIncomeLoss", "q", 1100) + F("EarningsPerShareDiluted", "q", "1.5", "e") + F("NetCashProvidedByUsedInOperatingActivities", "y", 5000)
          + F("Revenues", "p", 6500), ctx("q", "2026-07-01", "2026-09-30") + ctx("y", "2026-01-01", "2026-09-30") + ctx("p", "2025-07-01", "2025-09-30"))


def base():
    r = lambda s, e, v, f, fm="10-Q": {"start": s, "end": e, "val": v, "form": fm, "filed": f}  # noqa: E731
    return {"facts": {"us-gaap": {
        "Revenues": {"units": {"USD": [r("2025-07-01", "2025-09-30", 6400, "2025-11-05"), r("2026-01-01", "2026-03-31", 6000, "2026-05-05")]}},
        "NetIncomeLoss": {"units": {"USD": [r("2026-01-01", "2026-03-31", 1600, "2026-05-05")]}},
        "NetCashProvidedByUsedInOperatingActivities": {"units": {"USD": [r("2026-01-01", "2026-03-31", 1200, "2026-05-05")]}}}}}


SUB = {"filings": {"recent": {
    "form": ["10-Q", "8-K", "8-K", "10-Q", "8-K", "10-Q", "8-K"],
    "reportDate": ["2026-09-30", "2026-11-05", "2026-10-01", "2026-06-30", "2026-08-04", "2026-03-31", "2026-05-05"],
    "filingDate": ["2026-11-05", "2026-11-05", "2026-10-01", "2026-08-04", "2026-08-04", "2026-05-05", "2026-05-05"],
    "accessionNumber": ["a-3", "x", "x", "a-2", "x", "a-1", "x"], "primaryDocument": ["duk-20260930.htm", "", "", "duk-20260630.htm", "", "duk-20260331.htm", ""],
    "items": ["", "2.02,9.01", "8.01", "", "2.02", "", "2.02"]}}}


def main():
    n = 0

    def ok(c, m):
        nonlocal n
        assert c, m
        n += 1
    urls = []

    def fetch(u):
        urls.append(u)
        return Q2 if "20260630" in u else Q3
    f = base()
    got, warn, fail = ff.fill_facts(f, CIK, TODAY, SUB, fetch)
    ok(got == ["2026-06-30", "2026-09-30"] and fail == 0 and warn is None, (got, warn, fail))
    ok(urls[0] == "https://www.sec.gov/Archives/edgar/data/1326160/a2/duk-20260630_htm.xml" and len(urls) == 2, urls)
    rows = {r[0]: r for r in ff.parse(f)}
    ok(rows[20260630][:3] == [20260630, 20260804, 7000], f"자회사·다른 회사·회사 고유 태그 값이 섞이지 않음 {rows[20260630]}")
    ok(rows[20260630][5] == 1.25 and rows[20260930][5] == 1.5, "주당순이익")
    ok(rows[20260630][7] == 1800 and rows[20260930][7] == 2000, "누적 현금흐름을 분기 값으로")
    ok(rows[20260630][9] == 100000 and rows[20260630][6] is None, "잔액 값·빈 값")
    ok(rows[20250930][2] == 6400 and rows[20260331][2] == 6000, "있던 분기는 처음 공시 값 그대로")
    ok(ff.fill_facts(f, CIK, TODAY, SUB, fetch)[0] == [], "이미 채운 것은 다시 안 받음")
    # 원본을 못 받으면 옛 값 그대로 + 경고
    g = base()
    got, warn, fail = ff.fill_facts(g, CIK, TODAY, SUB, lambda u: None)
    ok(got == [] and fail == 2 and warn == "2026-08-04", (got, warn, fail))
    ok(ff.parse(g) == ff.parse(base()), "못 받으면 값이 안 바뀜")
    # 8-K가 45일 안이면 경고 없음 · 이미 있는 분기의 8-K는 경고가 아님
    ok(ff.late_warn(SUB["filings"]["recent"], "2026-06-30", TODAY) == "2026-11-05", "3분기 발표 48일")
    ok(ff.late_warn(SUB["filings"]["recent"], "2026-06-30", dt.date(2026, 12, 10)) is None, "35일이면 아직")
    ok(ff.late_warn(SUB["filings"]["recent"], "2026-09-30", TODAY) is None, "다 있으면 없음")
    ok(ff.fill_facts(f, CIK, dt.date(2026, 11, 20), None, None) == ([], None, 0), "75일 안이면 묻지 않음")
    print(f"통과 {n}")


if __name__ == "__main__":
    main()
