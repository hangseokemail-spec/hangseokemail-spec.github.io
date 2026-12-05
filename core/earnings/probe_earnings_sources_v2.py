#!/usr/bin/env python3
"""누락 6개사의 Equibles·ROIC.AI·Alpha Vantage 응답을 비교한다 (v2: 12/5 실제 녹취록으로 단서 보강, Equibles 추가).

서버에 이미 설정된 인증 환경을 사용한다. 전문과 요청 URL은 출력하거나 저장하지 않는다.
기업 공식 발표 기준으로 고정한 2026-12-05 시점의 비교이며 운영 수집기와 DB는 건드리지 않는다.
"""

import argparse
import collections
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request

TARGETS = (
    ("AAPL", "NASDAQ:AAPL", "2026Q4", "2026-09-26"),
    ("CVX", "NYSE:CVX", "2026Q3", "2026-09-30"),
    ("ASML", "NASDAQ:ASML", "2026Q3", "2026-09-27"),
    ("TM", "NYSE:TM", "2027Q2", "2026-09-30"),
    ("SHEL", "NYSE:SHEL", "2026Q3", "2026-09-30"),
    ("CRM", "NYSE:CRM", "2027Q3", "2026-10-31"),
)
QA_HEADING = re.compile(
    r"(?im)^[ \t#*]*(?:questions?\s*(?:and|&)\s*answers?|q\s*&\s*a)"
    r"(?:\s+(?:session|section))?[ \t:*.-]*$"
)
QA_CUE = re.compile(
    r"(?i)(?:open\s+(?:up\s+)?(?:the\s+)?(?:line|floor)\s+(?:up\s+)?for\s+questions"
    r"|(?:first|next)\s+question\s+(?:comes|is)\s+from"
    r"|take\s+(?:our|the)\s+(?:first|next)\s+question"
    r"|begin\s+(?:the\s+)?question[- ]and[- ]answer|question[- ]and[- ]answer\s+(?:session|portion))"
)
CLOSING = re.compile(
    r"(?i)(?:you may (?:now )?disconnect|(?:this|that) (?:does |will )?conclude[sd]? (?:today.s|the|our|this)"
    r"|thank you (?:all )?for (?:joining|participating))"
)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def request_json(url, headers=None):
    request = urllib.request.Request(url, headers=headers or {})
    try:
        with OPENER.open(request, timeout=25) as response:
            data = json.load(response)
    except urllib.error.HTTPError as error:
        with error:
            status = error.code
        return f"http_{status}", None
    except (urllib.error.URLError, OSError):
        return "network_error", None
    except (ValueError, UnicodeError):
        return "invalid_json", None
    if not isinstance(data, dict):
        return "unexpected_schema", None
    return "ok", data


def fiscal_period(data):
    for field in ("quarter", "fiscalPeriod", "fiscal_period"):
        match = re.fullmatch(r"(\d{4})[- ]?Q([1-4])", str(data.get(field, "")), re.I)
        if match:
            return f"{match[1]}Q{match[2]}"
    year = str(data.get("fiscal_year") or data.get("fiscalYear") or data.get("year") or "")
    quarter = str(data.get("fiscal_quarter") or data.get("fiscalQuarter") or data.get("quarter") or "")
    match = re.fullmatch(r"Q?([1-4])", quarter, re.I)
    if re.fullmatch(r"\d{4}", year) and match:
        return f"{year}Q{match[1]}"
    return None


def body_metrics(text, turns=0, named_turns=0):
    text = text.strip()
    heading = QA_HEADING.search(text)
    cue = QA_CUE.search(text)
    qa = min((match for match in (heading, cue) if match), key=lambda match: match.start(), default=None)
    closing = CLOSING.search(text[-2500:])
    section = "단서 없음"
    if qa:
        section = "제목만" if len(text[qa.end():].strip()) < 120 else "질의응답 단서 있음"
    return {
        "본문_글자": len(text),
        "발언_수": turns,
        "화자_표시_발언": named_turns,
        "질의응답": section,
        "종료_단서": bool(closing),
        "완전성": "종료 단서 있음" if closing else "검토 필요",
    }


class Probe:
    def __init__(self):
        self.roic_auth = os.getenv("ROIC_API_KEY") or os.getenv("ROICAI_API_KEY") or os.getenv("ROIC_KEY")
        self.alpha_auth = os.getenv("ALPHAVANTAGE_API_KEY") or os.getenv("ALPHA_VANTAGE_API_KEY") or os.getenv("ALPHAVANTAGE_KEY")
        self.eq_auth = os.getenv("EQUIBLES_API_KEY") or os.getenv("EQUIBLES_KEY")
        self.next_roic = 0.0
        self.halted = {}

    def roic_get(self, path, params=None):
        time.sleep(max(0.0, self.next_roic - time.monotonic()))
        self.next_roic = time.monotonic() + 12.5
        query = "?" + urllib.parse.urlencode(params) if params else ""
        return request_json(
            "https://api.roic.ai/v3.0.0" + path + query,
            {"Authorization": "Bearer " + self.roic_auth},
        )

    def roic(self, identifier, expected):
        if not self.roic_auth:
            return {"상태": "인증 환경 없음", "호출": 0}
        status, listing = self.roic_get("/company-events", {"identifier": identifier, "limit": 2})
        result = {"상태": status, "호출": 1}
        if status != "ok":
            return result
        events = listing.get("data")
        if not isinstance(events, list) or any(not isinstance(event, dict) for event in events):
            return {**result, "상태": "목록 형식 확인 필요"}
        result["목록_분기"] = [fiscal_period(event) for event in events]
        event = next((event for event in events if fiscal_period(event) == expected), None)
        if not event:
            return {**result, "상태": "비교 분기 없음"}
        transcripts = event.get("transcripts") or []
        raw_id = next(
            (entry["id"] for entry in transcripts
             if isinstance(entry, dict) and re.fullmatch(r"trraw_[A-Za-z0-9_-]+", str(entry.get("id")))),
            None,
        )
        if not raw_id:
            return {**result, "상태": "원시 전사 없음"}
        status, document = self.roic_get(f"/documents/transcripts/{raw_id}/raw")
        result.update({"상태": status, "호출": 2})
        if status != "ok":
            return result
        result["응답_분기"] = fiscal_period(document)
        result["기간_종료일"] = document.get("period_end_date")
        if result["응답_분기"] != expected or document.get("event") != event.get("id"):
            return {**result, "상태": "문서 식별자 또는 분기 불일치"}
        text = document.get("text")
        if not isinstance(text, str) or not text.strip():
            return {**result, "상태": "본문 없음"}
        return {**result, "상태": "본문 수신", "quality_tier": "raw", **body_metrics(text)}

    def equibles(self, symbol, expected):
        """GET /v1/stocks/{T}/investor-events → /earnings-calls/{FY}/{FQ}/speakers (Bearer). 호출 최대 6회."""
        if not self.eq_auth:
            return {"상태": "인증 환경 없음", "호출": 0}
        h = {"Authorization": "Bearer " + self.eq_auth}
        base = "https://api.equibles.com/v1/stocks/" + symbol
        status, listing = request_json(base + "/investor-events?eventType=EarningsCall&limit=4", h)
        result = {"상태": status, "호출": 1}
        if status != "ok":
            return result
        events = [e for e in listing.get("data") or [] if isinstance(e, dict)]
        result["목록_분기"] = [fiscal_period(e) for e in events]
        event = next((e for e in events if fiscal_period(e) == expected), None)
        if not event:
            return {**result, "상태": "비교 분기 없음"}
        if not event.get("hasTranscript"):
            return {**result, "상태": "녹취록 없음(hasTranscript=false)"}
        fy, fq = expected[:4], expected[-1]
        turns, named, offset = [], 0, 0
        while result["호출"] < 6:
            status, page = request_json(f"{base}/earnings-calls/{fy}/{fq}/speakers?limit=200&offset={offset}", h)
            result["호출"] += 1
            if status != "ok":
                return {**result, "상태": status}
            for t in page.get("data") or []:
                if isinstance(t, dict) and str(t.get("text") or "").strip():
                    turns.append(str(t["text"]).strip())
                    named += bool(str(t.get("speakerName") or "").strip())
            if not page.get("hasMore"):
                break
            offset += page.get("turnCount") or 200
        if not turns:
            return {**result, "상태": "본문 없음"}
        result["응답_분기"] = expected
        return {**result, "상태": "본문 수신", "quality_tier": "speaker_labeled" if named else "raw",
                **body_metrics("\n".join(turns), len(turns), named)}

    def alpha(self, symbol, expected):
        if not self.alpha_auth:
            return {"상태": "인증 환경 없음", "호출": 0}
        query = urllib.parse.urlencode({
            "function": "EARNINGS_CALL_TRANSCRIPT",
            "symbol": symbol,
            "quarter": expected,
            "apikey": self.alpha_auth,
        })
        status, document = request_json("https://www.alphavantage.co/query?" + query)
        result = {"상태": status, "호출": 1}
        if status != "ok":
            return result
        for field in ("Note", "Information", "Error Message"):
            if field not in document:
                continue
            message = str(document[field]).casefold()
            if field == "Note" or any(term in message for term in ("rate limit", "requests per day", "call frequency")):
                return {**result, "상태": "http_429"}
            return {**result, "상태": f"공급사 {field} 응답"}
        result["응답_분기"] = fiscal_period(document)
        result["기간_종료일"] = document.get("period_end_date") or document.get("periodEndDate")
        if result["응답_분기"] not in (None, expected):
            return {**result, "상태": "분기 불일치"}
        returned_symbol = document.get("symbol")
        if returned_symbol and str(returned_symbol).upper() != symbol:
            return {**result, "상태": "종목 불일치"}
        transcript = document.get("transcript")
        if isinstance(transcript, str) and transcript.strip():
            return {**result, "상태": "본문 수신", "quality_tier": "raw", **body_metrics(transcript)}
        if not isinstance(transcript, list):
            return {**result, "상태": "본문 없음 또는 응답 형식 확인 필요"}
        turns = []
        named_turns = 0
        for turn in transcript:
            if not isinstance(turn, dict):
                continue
            content = turn.get("content") or turn.get("text")
            if isinstance(content, str) and content.strip():
                turns.append(content.strip())
            speaker = str(turn.get("speaker") or "").strip()
            if speaker and speaker.casefold() not in {"unknown", "unidentified"}:
                named_turns += 1
        if not turns:
            return {**result, "상태": "본문 없음"}
        metrics = body_metrics("\n".join(turns), len(turns), named_turns)
        return {**result, "상태": "본문 수신", "quality_tier": "speaker_labeled" if named_turns else "raw", **metrics}

    def compare(self, target):
        symbol, identifier, expected, period_end = target
        row = {"종목": symbol, "비교_분기": expected, "기업_공시_기간_종료일": period_end}
        for provider, operation, ticker in (
            ("Equibles", self.equibles, symbol), ("ROIC.AI", self.roic, identifier), ("Alpha Vantage", self.alpha, symbol)
        ):
            if provider in self.halted:
                result = {"상태": "호출 중단: " + self.halted[provider], "호출": 0}
            else:
                result = operation(ticker, expected)
                if result["상태"] in {"http_401", "http_429"}:
                    self.halted[provider] = result["상태"]
            if result.get("기간_종료일") and period_end:
                result["종료일_일치"] = str(result["기간_종료일"])[:10] == period_end
            row[provider] = result
        periods = [row[provider].get("응답_분기") for provider in ("ROIC.AI", "Alpha Vantage")]  # Equibles 는 요청 분기 그대로
        row["공급사_응답_분기_일치"] = periods[0] == periods[1] if all(periods) else None
        return row


def summary(rows, provider):
    results = [row[provider] for row in rows]
    matched = [
        result for row, result in zip(rows, results)
        if result.get("응답_분기") == row["비교_분기"]
        and result.get("종료일_일치") is not False
        and result["상태"] == "본문 수신"
    ]
    return {
        "호출": sum(result["호출"] for result in results),
        "본문_수신": sum(result["상태"] == "본문 수신" for result in results),
        "응답_분기_일치_본문": len(matched),
        "분기_일치_및_질의응답_단서": sum(x["질의응답"] == "질의응답 단서 있음" for x in matched),
        "상태별": dict(collections.Counter(result["상태"] for result in results)),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--symbol", choices=[target[0] for target in TARGETS])
    args = parser.parse_args()
    probe = Probe()
    rows = [probe.compare(target) for target in TARGETS if args.symbol in (None, target[0])]
    report = {
        "기준일": "2026-12-05",
        "주의": "질의응답·종료 문구는 단서입니다. 본문 전체가 온전한지는 자동 확정하지 않습니다.",
        "집계": {name: summary(rows, name) for name in ("Equibles", "ROIC.AI", "Alpha Vantage")},
        "종목별": rows,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if any(value["호출"] for value in report["집계"].values()) else 2


OPENER = urllib.request.build_opener(NoRedirect())

if __name__ == "__main__":
    raise SystemExit(main())
