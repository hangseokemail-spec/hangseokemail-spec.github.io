"""'이 기업 사요? 마요?' — 선생님 전용 자산관리사 판정(선생님 지시 2026-11-25).
기술적 분석(이 앱) + 기업 세부 분석(미국 초거대 기업 TOP100) + 매크로(증시 풍향계·현황판) + 석스 페이퍼(최근 호)를 한 묶음으로 만들고 판정을 기록한다.
절차는 chart/SAYO.md, 지시문은 chart/prompts/sayo.md.

99안(선생님 결정 2026-11-25 "그럼 99안으로 가자" — 근거: 프로젝트 문서 claude/ta-db/사요_구조_시험.md):
  · 처음 판정·큰 사건(실적·인수 등)·기초가 오래됨  → 네 명(기술·기업·시장 담당 오퍼스 3 + 자산관리사 페이블 1)
  · 그 밖의 갱신                                   → 갱신 담당 1명(오퍼스)이 지난 네 명 판정 근거에서 바뀐 것만
  · 단추(화면)                                     → AI 없이 코드: 판정 때 코드가 만든 가격대별 판정표 + 종가 조건으로 지금 가격의 판정
  · 매일(코드)                                     → 재평가 표시(flags.json)·결과 채점(grades.json) — 표시 난 종목은 자동 갱신 예약이 다시 판정

  python3 sayo.py prep <티커> [작업 폴더=/tmp/sayo] [--full] [--panel4]
        → <작업 폴더>/<티커>/packet.json. '판정 팀'(넷/하나/하나+검토)과 이유를 정해 묶음에 넣는다.
          --full: 지난 판정 없이 처음부터 네 명 / --panel4: 갱신 묶음 그대로 네 명(선생님 '꼼꼼히')
  python3 sayo.py write <티커> [작업 폴더] [--force]
        → 검증(형식 오류면 끝 코드 2) → 하나 판정이 뒤집힘·확신도 낮음·관점 갈림이면 끝 코드 3(네 명으로 올릴 것)
        → data/sayo/<티커>.json(이력·판정표·계획 계산·유효 기간) + data/sayo/index.json + db/sayo/<티커>/<날짜-시각>.json
  python3 sayo.py escalate <티커> [작업 폴더]   → 끝 코드 3 뒤: 같은 묶음을 네 명 판정으로 바꿈(하나 답은 light_final.json으로 남김)
  python3 sayo.py daily [시세 폴더]            → flags(재평가 표시) + grade(결과 채점). GitHub Actions chart-daily가 매일 돌림(토큰 없음)
  python3 sayo.py flags | grade [시세 폴더]
  python3 sayo.py audit pick                    → 월간 그림자 비교 대상(지난 35일 안 '하나' 갱신 하나)의 묶음을 /tmp/sayo_audit/<티커>/에 꺼냄
  python3 sayo.py prep … [--deliver=즉시|정시|긴급] [--reason=이유]  반영 방식(11/28): 재판정 기본은 정시(다음 06:35에 화면 반영), 처음·자동 갱신은 즉시
  python3 sayo.py promote                       대기 중인 재판정(data/sayo/pending/)을 화면 판정으로(daily 맨 앞에서도 함)
  python3 sayo.py urgent-check <티커> "<이유>"   긴급 재판정 1차 심사(코드) — 0 사건 있음 · 4 사건 없음(거절) · 5 오늘 이미 씀 · 6 이유 없음
  python3 sayo.py urgent-judge <티커> pass|reject "<이유>"   2차 심사(Opus 1명) 결과 기록
  python3 sayo.py audit record <티커>           → 네 명 결과·채점 둘을 db/sayo/quality.json에 남기고 갱신 팀 정책(db/sayo/policy.json)을 정함
  python3 sayo.py backfill                      → 예전 판정 기록에 판정표·계획 계산·유효 기간·팀을 채움(한 번)

데이터베이스(선생님 지시 2026-11-25 "한번 판단한 정보는 데이터베이스에 남겨서 다음에 동일 종목 물어보면
기존 판단 근거에서 새롭게 갱신된 정보만 추가해서 판단하면 되게 해줘"):
  - write가 판정마다 근거 묶음·의견·최종 결론을 db/sayo/<티커>/<날짜시각>.json에 통째로 남기고,
    화면 기록(data/sayo/<티커>.json)에는 다음 비교용 핵심 숫자(snap)를 함께 남긴다.
  - 같은 종목을 다시 prep하면 '갱신' 묶음: 지난 판정 + (지난 것이 하나 갱신이면) 기초 네 명 판정 + 그 뒤 바뀐 것(코드 비교) + 지금 자료 중 바뀐 부분.
"""
import os, sys, json, re, glob, shutil, datetime as dt, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
SITE = "https://seoks.app"   # 11/29 선생님 "aws로 다 이동, 깃허브 의존 없애" — 공개 사이트는 seoks.app(Cloudflare). 깃허브 주소는 예비로만
SITE_OLD = "https://hangseokemail-spec.github.io"
UA = {"User-Agent": "Mozilla/5.0"}
ROLES = {"tech": "기술 담당", "biz": "기업 담당", "macro": "시장 담당"}
VIEWS = {"tech": "기술 관점", "biz": "기업 관점", "macro": "시장 관점(반대편)"}
VERDICTS = ("사요", "기다려요", "마요")
KST = dt.timezone(dt.timedelta(hours=9))

# ── 99안 기준값(바꿀 때는 MONTHLY.md '사요? 마요? 품질 점검' 결과로만, 바꾼 까닭을 db/sayo/quality.json에 남긴다) ──
VALID_TD = 20            # 판정표 유효 거래일(그 전에 실적이 있으면 실적 전날까지)
BASE_MAX_DAYS = 60       # 기초(네 명) 판정이 이보다 오래되면 재평가 표시(하나+검토) — 11/28부터 이것만으로는 네 명으로 올리지 않음
UPDATE_TEAM_FLOOR = "하나+검토"   # 선생님 결정 2026-11-28: 갱신 판정은 한 명 + 검토. 넷은 등급을 올리거나 내릴 조건일 때만
URGENT_MOVE = 7.0        # 긴급 재판정 코드 심사: 지난 판정 뒤 하루 종가 등락 또는 판정 가격 대비 이만큼(%) 움직였으면 사건
ESC_CONF = 55           # 하나 판정 확신도가 이보다 낮으면 네 명으로 올림
TGT_MOVE = 10.0          # 평균 목표가가 이만큼(%) 바뀌면 재평가
REC_MOVE = 0.3           # 투자의견(1~5)이 이만큼 바뀌면 재평가
DEC_MOVE = 4             # 다각도 모델 10단계가 이만큼 바뀌면 재평가
BIG_WORDS = ("인수", "합병", "피인수", "매각", "분사", "소송", "조사", "리콜", "가이던스", "실적", "하향", "상향", "사임", "CEO", "분할",
             "증자", "유상", "규제", "제재", "파산", "해킹", "유출", "중단", "반독점")
Q_TARGET, Q_WARN, Q_FLOOR = 99, 97, 95   # 월간 그림자 비교 점수: 목표 · 두 달 평균 경보 · 한 번이라도 바닥


_cache = {}


def web(path, tries=3):
    if path in _cache:
        return _cache[path]
    out = None
    for base in (SITE, SITE_OLD):   # seoks.app 먼저, 안 되면 옛 주소
        for i in range(tries):
            try:
                out = json.loads(urllib.request.urlopen(urllib.request.Request(base + path, headers=UA), timeout=40).read())
                break
            except urllib.error.HTTPError as e:
                if e.code == 404: break
            except Exception:
                pass
        if out is not None: break
    if out is None:  # 둘 다 막혀도 GitHub API로 같은 파일을 읽는다(core/tools/ghfetch.py, O-hq-6 — 마지막 예비)
        try:
            sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "core", "tools"))
            import ghfetch
            out = ghfetch.get_json(SITE_OLD + path, 40)
        except Exception:
            pass
    _cache[path] = out
    return out


def cut(x, n=600):
    s = x if isinstance(x, str) else json.dumps(x, ensure_ascii=False)
    return s if len(s) <= n else s[:n] + "…"


def jload(p, default=None):
    try:
        return json.load(open(p))
    except Exception:
        return default


def jdump(o, p, indent=1):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(o, open(p, "w"), ensure_ascii=False, indent=indent)


def today_kst():
    return dt.datetime.now(KST).date()


def num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


# ───────────────────────── 미국 거래일 ─────────────────────────
def us_calendar():
    """미국 휴장일·반일장 — Seoks 통합 휴장일 표 core/calendar.json 하나만 쓴다(core/PLAN.md 3절, W-K-2).
    저장소에 있으면 그 파일, 없으면 공개 주소 /core/calendar.json."""
    try:
        c = json.load(open(os.path.join(ROOT, "..", "core", "calendar.json")))
    except Exception:
        c = web("/core/calendar.json") or {}
    return c.get("us") or {}


def holidays():
    return set((us_calendar().get("closed") or {}).keys())


def is_trading(d, H):
    return d.weekday() < 5 and d.isoformat() not in H


def add_trading_days(d0, n, H):
    d, k = d0, 0
    while k < n:
        d += dt.timedelta(days=1)
        if is_trading(d, H): k += 1
    return d


def prev_trading_day(d, H):
    d -= dt.timedelta(days=1)
    while not is_trading(d, H): d -= dt.timedelta(days=1)
    return d


def early_closes(year):
    """반일장 — core/calendar.json us.half_days에서 그해 것만."""
    out = []
    for s in us_calendar().get("half_days") or []:
        x = iso(s)
        if x and x.year == year: out.append(x)
    return sorted(out)


def parse_us_date(s):
    try:
        m, d, y = (int(x) for x in str(s).strip().split("/"))
        return dt.date(y, m, d)
    except Exception:
        return None


def iso(s):
    try:
        return dt.date.fromisoformat(str(s)[:10])
    except Exception:
        return None


# ───────────────────────── 자료 묶음 ─────────────────────────
def tech_part(tk):
    p = os.path.join(ROOT, "data", "t", f"{tk}.json")
    if not os.path.exists(p):
        return None
    d = json.load(open(p))
    m, t, L, v = d["model"], d["trend"], d["levels"], d["view"]
    h = {}
    hp = os.path.join(ROOT, "data", "h", f"{tk}.json")
    if os.path.exists(hp):
        H = json.load(open(hp)); h = {"stats": H.get("stats"), "since": H.get("stats_since"), "recent_calls": (H.get("calls") or [])[-6:]}
    live = {}
    try:
        q = json.load(open(os.path.join(ROOT, "data", "live.json")))["q"].get(tk)
        # 화면과 같은 기준: 종가 날짜보다 새로운(미국 동부 날짜) 가격일 때만 '지금 가격'으로 쓴다
        et = dt.datetime.fromtimestamp(q[2], dt.timezone(dt.timedelta(hours=-5))).strftime("%Y-%m-%d") if q else None
        if q and et > d["asof"]: live = {"price": q[0], "chg": q[1], "at": dt.datetime.fromtimestamp(q[2], dt.timezone.utc).strftime("%Y-%m-%d %H:%MZ")}
    except Exception:
        pass
    ai = d.get("ai") or {}
    return {
        "기준일": d["asof"], "종가": d["price"], "하루 등락%": d["chg1d"], "지금 가격(지연)": live, "섹터": d.get("sector"), "시총 순위": d.get("rank"),
        "국면": v.get("phase_label") or d.get("phase"), "국면 설명": d.get("phase_note"),
        "화면 판정": {k: v.get(k) for k in ("src", "verdict", "confidence", "headline", "watch", "plan", "date")},
        "다각도 모델": {"판정": m.get("verdict"), "20일 시장 대비 상승 확률%": m.get("p_up"), "평균%": m.get("base_up"), "10단계": m.get("dec_up"),
                    "오늘 전체 중 백분위": m.get("pct"), "같은 구간 과거 적중%": (m.get("hist") or {}).get("hit"), "같은 구간 과거 시장 대비%": (m.get("hist") or {}).get("ex20"),
                    "각도": [{"각도": a["angle"], "점수": a.get("score"), "플러스": a.get("pos"), "마이너스": a.get("neg")} for a in m.get("angles", [])]},
        "추세 수치": t,
        "가격대": {"매수": L.get("buy"), "매도": L.get("sell"), "손절(종가)": L.get("stop"), "추적 손절": L.get("trail"), "판단 다시": L.get("recheck"),
                "지지": [[s["price"], s["touches"]] for s in (L.get("supports") or [])[:4]], "저항": [[s["price"], s["touches"]] for s in (L.get("resistances") or [])[:4]]},
        "보조지표": [f"{x['name']} {x['value']} ({x['state']})" for x in d.get("indicators", [])],
        "최근 패턴(검증된 것)": [f"{p_['date']} {p_['name']} ({p_.get('effect')})" for p_ in d.get("patterns", []) if p_.get("valid")],
        "시장·섹터·종목 상태": {"시장": d.get("market"), "섹터": d.get("sector_state"), "종목": d.get("stock_state")},
        "미너비니 SEPA(코드, 하나의 스타일)": sepa_brief(d.get("sepa")),
        "판정자 A·B·C·D(주간)": {"날짜": ai.get("date"), "최종": ai.get("final"), "의견": [{"판정자": j.get("judge"), "판정": j.get("verdict"), "확신도": j.get("confidence"),
                                                                            "요약": cut(j.get("summary") or j.get("headline") or "", 300)} for j in ai.get("judges", [])],
                              "의견 종합": cut((ai.get("d") or {}).get("review") or "", 500)} if ai else None,
        "매매 콜 기록": h,
    }


def sepa_brief(S):
    """data/t의 sepa(코드 계산)를 묶음용으로 줄인다. 20년 검증(db/sepa_validation.json): 대형주에서 단독 우위는 없고 모델 특징으로만 채택."""
    if not S: return "없음(다음 매일 갱신부터 생김)"
    if not S.get("ok"): return S.get("why")
    V, P = S.get("vcp") or {}, S.get("plan") or {}
    return {"결론(지침 기준)": S.get("verdict"), "스테이지": f"{S.get('stage')}단계 — {S.get('stage_note')}", "트렌드 템플릿": f"{S.get('tt_pass')}/8",
            "모자란 조건": S.get("tt_missing"), "RS 등급": S.get("rs_rating"),
            "VCP": {"수축 횟수": V.get("T"), "폭%": V.get("depths"), "차례로 줄어듦": V.get("decreasing"), "베이스 주": V.get("base_weeks"), "피벗": V.get("pivot"),
                    "피벗까지%": V.get("dist_pct"), "거래량 마름(10/50일)": V.get("vol_dry"), "오늘 거래량/50일": V.get("vol_today"), "상태": V.get("status"),
                    "최근 돌파": V.get("recent_breakout"), "경고": V.get("warnings")},
            "매도·경고 신호": S.get("sell_signals"), "지침 매매 계획": {"진입": P.get("entry"), "진입 조건": P.get("entry_note"), "손절": P.get("stop"), "손절 폭%": P.get("risk_pct"),
                                                                "본전 이동 가격": P.get("breakeven_at"), "일부 차익": P.get("take")},
            "20년 검증 요약": "대형주(시총 상위 100 + S&P 500, 2007~)에서 트렌드 템플릿·VCP·돌파 단독으로는 20일 시장 대비 우위가 거의 없음(SEPA 점수 AUC 0.50). 다각도 모델에 특징으로만 넣어 최근 1·3년 성적이 나아져 채택 — 판단의 한 관점으로 쓰고 과하게 믿지 않는다"}


def market_turn():
    """시장 꼭지·바닥 점검(코드, data/index.json market.turn)."""
    try:
        t = json.load(open(os.path.join(ROOT, "data", "index.json")))["market"].get("turn")
    except Exception:
        t = None
    if not t: return "없음"
    return {k: t.get(k) for k in ("asof", "phase", "spy_dd", "qqq_dd", "top_score", "top_band", "top_items", "bottom_score", "bottom_band", "bottom_items",
                                  "exposure", "exposure_range", "exposure_note", "facts", "ftd")} | {
        "쓰는 법": "방향 예측이 아니라 '얼마나 살지(주식 노출)'의 상한으로 쓴다. 20년 시뮬레이션: 노출을 이 값으로 줄이면 낙폭이 절반 아래로, 수익은 줄고 위험 대비 수익(샤프)은 나아짐. 꼭지 점수가 높을 때 뒤 20일 시장은 오히려 반등한 적이 많았다"}


BIZ_LAB = {"mc": "시총(백만$)", "px": "주가", "r1d": "1일%", "r1w": "1주%", "r1m": "1개월%", "r3m": "3개월%", "ytd": "연초 이후%", "r1y": "1년%", "r3y": "3년%", "r5y": "5년%",
           "sg": "매출 성장%", "sq": "최근 분기 매출 성장%", "eg": "이익 성장%", "egt": "내년 EPS 성장%", "eps": "EPS", "pe": "P/E", "fpe": "선행 P/E", "ps": "P/S", "eve": "EV/EBITDA",
           "gm": "매출총이익률%", "om": "영업이익률%", "nm": "순이익률%", "roe": "ROE%", "roic": "ROIC%", "dy": "배당수익률%", "beta": "베타", "h52": "52주 고점 대비%",
           "tgt": "평균 목표가", "rec": "투자의견(1 강력매수~5 매도)", "earn": "실적 발표일(최근 또는 다음, 월/일/년)", "sh": "주식 수(백만)"}


def top100_row(tk):
    top = web("/top100/data/top100.json") or {"rows": []}
    return top, next((r for r in top["rows"] if r["t"] == tk), None)


def biz_part(tk):
    top, row = top100_row(tk)
    out = {"TOP100 목록 기준": top.get("snap"), "기본 수치": {BIZ_LAB.get(k, k): v for k, v in (row or {}).items() if k in BIZ_LAB} if row else None}
    if not row:
        uni = web("/top100/data/universe.json")
        if uni and "rows" in uni:
            r = next((x for x in uni["rows"] if x and x[0] == tk), None)
            out["기본 수치(목록 밖)"] = r
    reps = web("/top100/data/reports.json") or {}
    if tk in reps:
        D = web(f"/top100/data/{tk}.json") or {}
        val = D.get("val") or {}
        out["상세 분석"] = {
            "보고서": reps[tk], "총평": {"제목": (D.get("verdict") or {}).get("title"), "본문": [cut(x, 700) for x in (D.get("verdict") or {}).get("body", [])]},
            "핵심 포인트": D.get("points"), "핵심 숫자": D.get("kpis"), "컨센서스": D.get("consensus"),
            "실적·가이던스": {k: (D.get("results") or {}).get(k) for k in ("headline", "lede")},
            "성장 동력": {"headline": (D.get("growth") or {}).get("headline"), "lede": (D.get("growth") or {}).get("lede"),
                       "items": [{"name": i.get("name"), "now": cut(i.get("now", ""), 200)} for i in (D.get("growth") or {}).get("items", [])]},
            "경쟁력과 위험": {"lede": (D.get("mvr") or {}).get("lede"), "pairs": [{"moat": p.get("moat"), "risk": p.get("risk"), "risk_how": cut(p.get("risk_how", ""), 200)}
                                                                        for p in (D.get("mvr") or {}).get("pairs", [])]},
            "밸류에이션": {k: cut(val.get(k), 700) for k in val if isinstance(val.get(k), str)},
            "시장의 시선": {k: (D.get("senti") or {}).get(k) for k in ("headline", "lede")}, "기사 논조": D.get("tone"),
            "향후 일정": D.get("calendar"),
        }
    else:
        out["상세 분석"] = "없음(TOP100 앱에 상세 보고서가 없는 기업 — 기본 수치만)"
    return out


def macro_part():
    w = web("/seoks/data/wind.json") or {}
    zone = None
    if w.get("w"):
        cur = w["w"][-1]
        zone = next((z for z in sorted(w.get("zones", []), key=lambda z: -z["from"]) if cur >= z["from"]), None)
    lt = web("/seoks/data/latest.json") or {}
    D = lt.get("date")
    bd = web(f"/seoks/data/board/{D}.json") if D else None
    cm = None
    for cd in ([D] if D else []) + list(reversed(lt.get("boards") or []))[:4]:   # 그날 해설이 아직 없으면 가장 가까운 날
        cm = web(f"/seoks/data/comments/{cd}.json")
        if cm: break
    board = None
    if bd:
        board = {"지수": {k: {"종가": v.get("close"), "등락": v.get("chg", v.get("chg_bp"))} for k, v in (bd.get("indices") or {}).items()},
                 "시장 폭": bd.get("breadth"), "섹터 성과": cut(bd.get("sector_perf"), 800)}
    return {
        "증시 풍향계": {"날짜": (w.get("dates") or [None])[-1], "점수": (w.get("w") or [None])[-1], "최근 5일": (w.get("w") or [])[-5:], "구간": zone, "공식": w.get("formula"),
                    "구간별 S&P500 20일 뒤 성적": ((w.get("stats") or {}).get("spx") or {}).get("20")},
        "현황판 해설(그날 편집)": {k: cm.get(k) for k in ("date", "wind", "oneliner", "market", "tc_summary", "lq_summary", "quad")} if cm else None,
        "현황판 숫자": board, "현황판 날짜": D,
        "시장 꼭지·바닥 점검(코드, 미너비니·오닐)": market_turn(),
    }


def mentions(tk, name, editions):
    """신문 호들(목록 항목)에서 이 종목 언급을 찾는다."""
    keys = [tk] + [k for k in re.split(r"[ ,.]+", name or "") if len(k) > 3][:1]
    out = []
    for e in editions:
        E = web(f"/news/data/editions/{e['date']}.json")
        if not E: continue
        for sec in ("hot", "company", "earnings", "picks", "social"):
            for it in (E.get(sec) or []) if isinstance(E.get(sec), list) else []:
                s = json.dumps(it, ensure_ascii=False)
                if tk in (it.get("tickers") or []) or any(k in s for k in keys):
                    out.append({"date": e["date"], "칸": sec, "제목": it.get("title"), "요약": cut(it.get("summary") or it, 500)})
    return out


def news_part(tk, name):
    ix = web("/news/data/index.json") or {}
    eds = (ix.get("editions") or [])[:2]
    out = {"최근 호": [{"date": e["date"], "호": e.get("issue"), "리드": e.get("lead")} for e in eds], "이 종목 언급": mentions(tk, name, eds)[:6],
           "칼럼(편집장 시각)": None, "매크로": None}
    if eds:
        E = web(f"/news/data/editions/{eds[0]['date']}.json") or {}
        out["칼럼(편집장 시각)"] = cut(E.get("column"), 1500)
        out["매크로"] = cut(E.get("macro"), 1500)
    return out


def calc_part(tech, biz):
    """코드 계산(AI가 다시 계산하지 않게): 각 가격의 거리·손절까지·첫 저항까지·손익비·선행 P/E."""
    if not isinstance(tech, dict):
        return None
    L, tr = tech["가격대"], tech["추세 수치"]
    base = (biz or {}).get("기본 수치") or {}
    p = (tech.get("지금 가격(지연)") or {}).get("price") or tech["종가"]
    atr, stop = tr.get("atr14"), L.get("손절(종가)")
    res = sorted(r[0] for r in (L.get("저항") or []))
    tgt, fpe, px = base.get("평균 목표가"), base.get("선행 P/E"), base.get("주가")
    feps = round(px / fpe, 3) if num(px) and num(fpe) and fpe > 0 else None

    def pct(a, b):
        return round((b / a - 1) * 100, 2) if num(a) and num(b) and a else None

    def lvl(x):
        if not num(x): return None
        up = [r for r in res if r > x * 1.003]
        r1 = up[0] if up else None
        loss = x - stop if num(stop) else None
        return {"가격": x, "지금 대비%": pct(p, x), "ATR 몇 배 거리": round((x - p) / atr, 2) if num(atr) and atr else None,
                "손절까지%": pct(x, stop), "위 첫 저항": r1, "첫 저항까지%": pct(x, r1),
                "평균 목표가까지%": pct(x, tgt), "선행 P/E(이 값에서)": round(x / feps, 1) if feps else None,
                "손익비(첫 저항)": round((r1 - x) / loss, 2) if r1 and loss and loss > 0 else None,
                "손익비(목표가)": round((tgt - x) / loss, 2) if num(tgt) and loss and loss > 0 else None}

    return {"설명": "코드가 계산한 값 — 다시 계산하지 말고 이 숫자를 쓴다. 기준 가격은 지금 가격(지연)이 있으면 그것, 없으면 종가.",
            "기준 가격": p, "ATR": atr, "선행 EPS(주가÷선행 P/E)": feps,
            "지금 가격": lvl(p), "매수 후보": [lvl(x) for x in (L.get("매수") or [])], "지지": [lvl(s[0]) for s in (L.get("지지") or [])],
            "판단 다시 가격": lvl(L.get("판단 다시"))}


def schedule_part(tk, biz):
    t = today_kst(); H = holidays()
    lim = t + dt.timedelta(days=30)
    base = (biz or {}).get("기본 수치") or {}
    det = (biz or {}).get("상세 분석") if isinstance((biz or {}).get("상세 분석"), dict) else None
    earn = parse_us_date(base.get("실적 발표일(최근 또는 다음, 월/일/년)"))
    out = {"오늘(한국)": t.isoformat(),
           "다음 미국 휴장일(30일 안)": [d for d in sorted(H) if t.isoformat() <= d <= lim.isoformat()],
           "반일장(추정, 30일 안)": [d.isoformat() for d in early_closes(t.year) + early_closes(t.year + 1) if t <= d <= lim],
           "실적 발표일(TOP100)": earn.isoformat() if earn else "자료 없음"}
    if earn and earn >= t:
        n, d = 0, t
        while d < earn:
            d += dt.timedelta(days=1)
            if is_trading(d, H): n += 1
        out["실적까지 거래일"] = n
    if det and det.get("향후 일정"):
        out["회사 일정(TOP100 상세)"] = det["향후 일정"][:6]
    return out


def snapshot(pk):
    """다음 판정 때 비교할 핵심 숫자(묶음에서 뽑음)."""
    T = pk.get("기술적 분석(Seok's Chart)") if isinstance(pk.get("기술적 분석(Seok's Chart)"), dict) else {}
    B = pk.get("기업 분석(미국 초거대 기업 TOP100)") or {}
    M = pk.get("매크로(증시 풍향계·현황판)") or {}
    N = pk.get("석스 페이퍼") or {}
    tr, mdl, vw, lv = T.get("추세 수치") or {}, T.get("다각도 모델") or {}, T.get("화면 판정") or {}, T.get("가격대") or {}
    live = T.get("지금 가격(지연)") or {}
    det = B.get("상세 분석") if isinstance(B.get("상세 분석"), dict) else None
    base = B.get("기본 수치") or {}
    mk = ((T.get("시장·섹터·종목 상태") or {}).get("시장")) or {}
    cm = M.get("현황판 해설(그날 편집)") or {}
    return {
        "차트 기준일": T.get("기준일"), "가격": live.get("price") or T.get("종가"), "국면": T.get("국면"),
        "화면 판정": vw.get("verdict"), "화면 확신도": vw.get("confidence"), "모델 판정": mdl.get("판정"), "모델 10단계": mdl.get("10단계"),
        "모델 백분위": mdl.get("오늘 전체 중 백분위"), "RSI": tr.get("rsi14"), "200일선 괴리%": tr.get("dist200"), "20일선": tr.get("ma20"),
        "50일선": tr.get("ma50"), "200일선": tr.get("ma200"), "52주 고점": tr.get("hi52"), "ATR": tr.get("atr14"),
        "매수": lv.get("매수"), "손절": lv.get("손절(종가)"), "매도": lv.get("매도"),
        "시장 국면": mk.get("state"), "시장 폭%": mk.get("breadth200"), "VIX": mk.get("vix"),
        "TOP100 보고서": (det or {}).get("보고서"), "P/E": base.get("P/E"), "선행 P/E": base.get("선행 P/E"), "평균 목표가": base.get("평균 목표가"),
        "투자의견": base.get("투자의견(1 강력매수~5 매도)"), "내년 EPS 성장%": base.get("내년 EPS 성장%"),
        "실적 발표일": base.get("실적 발표일(최근 또는 다음, 월/일/년)"),
        "풍향계 날짜": (M.get("증시 풍향계") or {}).get("날짜"), "풍향계 점수": (M.get("증시 풍향계") or {}).get("점수"),
        "풍향계 구간": ((M.get("증시 풍향계") or {}).get("구간") or {}).get("name"), "현황판 해설 날짜": cm.get("date"),
        "현황판 판정": (cm.get("wind") or {}).get("verdict"), "신문 최근 호": [e.get("date") for e in N.get("최근 호", [])],
        "이 종목 기사": [f"{m.get('date')} {m.get('제목') or ''}" for m in N.get("이 종목 언급", [])][:6],
        "SEPA 결론": (T.get("미너비니 SEPA(코드, 하나의 스타일)") or {}).get("결론(지침 기준)") if isinstance(T.get("미너비니 SEPA(코드, 하나의 스타일)"), dict) else None,
        "스테이지": ((T.get("미너비니 SEPA(코드, 하나의 스타일)") or {}).get("스테이지") or "")[:3] if isinstance(T.get("미너비니 SEPA(코드, 하나의 스타일)"), dict) else None,
        "시장 국면(꼭지·바닥)": (M.get("시장 꼭지·바닥 점검(코드, 미너비니·오닐)") or {}).get("phase") if isinstance(M.get("시장 꼭지·바닥 점검(코드, 미너비니·오닐)"), dict) else None,
        "노출 제안%": (M.get("시장 꼭지·바닥 점검(코드, 미너비니·오닐)") or {}).get("exposure") if isinstance(M.get("시장 꼭지·바닥 점검(코드, 미너비니·오닐)"), dict) else None,
    }


def diff(a, b):
    """지난 스냅숏 a와 지금 b의 차이: 숫자는 [전, 지금, 변화], 그 밖은 [전, 지금]."""
    out = {}
    for k in b:
        x, y = a.get(k), b.get(k)
        if x == y:
            continue
        if num(x) and num(y):
            ch = round((y / x - 1) * 100, 2) if k in ("가격", "20일선", "50일선", "200일선", "평균 목표가") and x else round(y - x, 2)
            out[k] = {"전": x, "지금": y, ("변화%" if k in ("가격", "20일선", "50일선", "200일선", "평균 목표가") else "변화"): ch}
        else:
            out[k] = {"전": x, "지금": y}
    return out


def full_packet(tk):
    tech = tech_part(tk)
    name = json.load(open(os.path.join(ROOT, "data", "t", f"{tk}.json")))["name"] if tech else None
    biz = biz_part(tk)
    return {"ticker": tk, "name": name, "made": dt.datetime.now(KST).strftime("%Y-%m-%d %H:%M KST"), "mode": "처음",
            "기술적 분석(Seok's Chart)": tech or "없음 — 먼저 이 종목을 분석 대상에 넣고(engine) 다시 묶을 것",
            "기업 분석(미국 초거대 기업 TOP100)": biz, "매크로(증시 풍향계·현황판)": macro_part(), "석스 페이퍼": news_part(tk, name),
            "코드 계산": calc_part(tech, biz), "일정": schedule_part(tk, biz)}


# ───────────────────────── 판정 팀 정하기(99안) ─────────────────────────
def team_of(rec):
    return (rec or {}).get("team") or "넷"     # 예전 기록(팀 표시 없음)은 네 명 판정


def base_record(hist):
    return next((h for h in hist if not team_of(h).startswith("하나")), None)


def light_streak(hist):
    n = 0
    for h in hist:
        if team_of(h).startswith("하나"): n += 1
        else: break
    return n


def policy():
    return jload(os.path.join(ROOT, "db", "sayo", "policy.json"), {}) or {}


def big_events(prev, pk_full):
    """지난 판정 뒤 '큰 사건'(네 명으로 볼 일) — prep과 flags가 같이 쓴다."""
    out = []
    snap = prev.get("snap") or {}
    pdate = iso(prev.get("date")) or today_kst()
    base = ((pk_full.get("기업 분석(미국 초거대 기업 TOP100)") or {}).get("기본 수치")) or {}
    earn = parse_us_date(base.get("실적 발표일(최근 또는 다음, 월/일/년)"))
    if earn and pdate < earn <= today_kst():
        out.append(f"실적 발표({earn.isoformat()}) 뒤 첫 판정")
    det = (pk_full.get("기업 분석(미국 초거대 기업 TOP100)") or {}).get("상세 분석")
    fq_now = (det or {}).get("보고서", {}).get("fq") if isinstance(det, dict) else None
    fq_old = (snap.get("TOP100 보고서") or {}).get("fq") if isinstance(snap.get("TOP100 보고서"), dict) else None
    if fq_now and fq_old and fq_now != fq_old:
        out.append(f"TOP100 새 분기 보고서({fq_old} → {fq_now})")
    seen = set(snap.get("이 종목 기사") or [])
    for m in (pk_full.get("석스 페이퍼") or {}).get("이 종목 언급", []):
        key = f"{m.get('date')} {m.get('제목') or ''}"
        if key in seen or (m.get("date") or "") <= (prev.get("date") or ""): continue
        txt = (m.get("제목") or "") + " " + (m.get("요약") or "")
        hit = [w for w in BIG_WORDS if w in txt]
        if hit:
            out.append(f"큰 사건 기사({m.get('date')} '{m.get('제목')}' — {', '.join(hit[:3])})")
    return out


def side_of(v):
    """Picker 화면 판정의 단계: 사는 쪽(매수·분할매수) · 가운데(관망) · 파는 쪽(매도·분할매도)."""
    v = v or ""
    return "사는 쪽" if "매수" in v else ("파는 쪽" if "매도" in v else ("가운데" if v else None))


def plan_events(H, T, soft=None):
    """등급을 올리거나 내릴 조건 중 가격 계획 이탈·판정 단계 변화(선생님 결정 11/28) — prep과 flags가 같이 쓴다.
    H: 지난 판정 기록, T: data/t/<티커>.json
    판정 단계 변화는 사는 쪽(매수·분할매수) ↔ 파는 쪽(매도·분할매도)을 오갈 때만 네 명(지휘 본부 결정 11/28).
    관망 경계를 넘는 이동(사는 쪽·파는 쪽 ↔ 가운데)은 soft 목록에 담는다 — flags는 정보로만 남기고 다시 판정하지 않는다(선생님 결정 11/29 안1)."""
    out = []
    snap = H.get("snap") or {}
    cl = closes_after(T, (H.get("basis") or {}).get("chart"))
    last = cl[-1] if cl else None
    S = stop_price(H)
    if last and num(S) and last[1] < S:
        out.append(f"가격 계획 이탈 — 손절선 {S} 아래 종가({last[0]} {last[1]})")
    hi = max([z["from"] for z in H.get("table") or [] if num(z.get("from"))] or [0])
    if last and hi and num(snap.get("ATR")) and last[1] > hi + snap["ATR"]:
        out.append(f"가격 계획 이탈 — 판정표 위쪽 범위({hi}) 밖으로 올라감({last[1]})")
    a, b = side_of(snap.get("화면 판정")), side_of((T.get("view") or {}).get("verdict"))
    if a and b and a != b:
        msg = f"판정 단계 변화 — Picker 판정 {snap.get('화면 판정')}({a}) → {(T.get('view') or {}).get('verdict')}({b})"
        if "가운데" in (a, b):
            if soft is not None: soft.append(msg + " · 관망 경계 이동이라 판정표가 처리(다시 판정 안 함, 11/29)")
        else:
            out.append(msg)
    return out


def decide_team(hist, pk_full, full=False, panel4=False, light=False, council=False):
    """선생님 결정 2026-11-28: 처음 판정은 네 명, 갱신은 한 명 + 검토. 넷은 등급을 올리거나 내릴 조건
    (실적·인수 같은 큰 사건·새 분기 보고서, 가격 계획 이탈, 사는 쪽↔파는 쪽 판정 단계 변화)일 때만. 선생님이 '꼼꼼히'·'처음부터'를 고르면 넷."""
    if not hist or full:
        return "넷", ["처음 판정" if not hist else "선생님 요청 — 처음부터 다시(--full)"]
    if panel4:
        return "넷", ["선생님 요청 — 꼼꼼히(네 명)"]
    if council:
        return "넷", ["주말 협의 확정 — 평일에 한 명 + 검토로 임시 갱신한 것을 네 명이 다시 봄(11/29 선생님 결정 '항상 최신')"] + \
            [f"평일 사건: {x}" for x in (council_due().get(pk_full.get("ticker")) or {}).get("reasons", [])][:4]
    prev, base = hist[0], base_record(hist)
    tk = pk_full.get("ticker")
    T = jload(os.path.join(ROOT, "data", "t", f"{tk}.json"), {}) or {}
    soft = []
    r = big_events(prev, pk_full) + plan_events(prev, T, soft)
    if not base:
        r.append("기초(네 명) 판정이 없음 — 갱신 묶음의 출발점이 없어 네 명")
    if r and light and base:
        # 11/29 '항상 최신': 시총 50위 밖은 오늘 한 명 + 검토로 바로 갱신해 두고, 네 명 협의는 주말(토·일 13:17)에 확정
        return UPDATE_TEAM_FLOOR, ["임시 갱신 — 네 명 조건이지만 시총 50위 밖이라 오늘은 한 명 + 검토로 바로 반영, 네 명 협의는 주말에 확정"] + \
            [f"네 명 조건: {x}" for x in r] + ["@협의대기"]
    if r:
        return "넷", r
    note = list(soft)
    if (today_kst() - (iso(base.get("date")) or today_kst())).days > BASE_MAX_DAYS:
        note.append(f"기초(네 명) 판정이 {BASE_MAX_DAYS}일 넘음({base.get('date')}) — 등급 조건이 아니라 한 명 + 검토로 다시 봄")
    pol = policy().get("update_team")
    t = UPDATE_TEAM_FLOOR if pol in (None, "", "하나") else pol
    return t, ["바뀐 것만 갱신(지난 네 명 판정 근거에서 출발) — 한 명 + 검토(11/28 선생님 결정)"] + note


def prep(tk, work="/tmp/sayo", full=False, panel4=False, deliver=None, reason=None, light=False, council=False):
    """deliver(반영 방식, 선생님 결정 11/28 — REMODEL 7절):
       즉시 = 처음 판정·정시 자동 갱신(예약·API auto)·통과한 긴급 / 정시 = 화면·채팅 재판정 기본(기록·채점 후 다음 정시 관문 06:35에 반영)."""
    tk = tk.upper().replace(".", "-")
    d = os.path.join(work, tk); os.makedirs(d, exist_ok=True)
    keep = jload(os.path.join(d, "urgent.json")) if deliver in ("긴급", "정시") else None   # 오늘 긴급 심사 결과는 남긴다(통과·거절 모두 채점)
    if keep and keep.get("date") != today_kst().isoformat(): keep = None
    for f in glob.glob(os.path.join(d, "*.json")):   # 지난 작업의 답이 섞이지 않게
        os.remove(f)
    if keep: jdump(keep, os.path.join(d, "urgent.json"))
    pk = full_packet(tk)
    hp = os.path.join(ROOT, "data", "sayo", f"{tk}.json")
    hist = (jload(hp, {}) or {}).get("history") or []
    team, why = decide_team(hist, pk, full, panel4, light, council)
    if "@협의대기" in why:
        why = [x for x in why if x != "@협의대기"]
        pk["협의 대기"] = [x.replace("네 명 조건: ", "") for x in why if x.startswith("네 명 조건: ")]
    if not hist: deliver = "즉시"                       # 처음 판정은 지킬 원판정이 없다
    deliver = deliver or "즉시"
    prev = hist[0] if hist else None
    if prev and prev.get("snap") and not full:
        # 갱신 묶음: 지난 판정 + 그 뒤 바뀐 것 + 지금 자료 중 바뀐 부분만
        now = snapshot(pk)
        B = pk["기업 분석(미국 초거대 기업 TOP100)"]
        same_rep = isinstance(B.get("상세 분석"), dict) and B["상세 분석"].get("보고서") == prev["snap"].get("TOP100 보고서")
        if same_rep:
            B = {k: v for k, v in B.items() if k != "상세 분석"} | {"상세 분석": f"지난 판정 때와 같은 보고서 판({(prev['snap'].get('TOP100 보고서') or {}).get('rv')}) — 지난 판정의 기업 근거를 그대로 출발점으로"}
        N = pk["석스 페이퍼"]
        last_paper = max(prev["snap"].get("신문 최근 호") or ["0000-00-00"])
        new_eds = [e for e in N["최근 호"] if e["date"] > last_paper]
        N = {"지난 판정 뒤 새 호": new_eds, "이 종목 언급(새 호)": [m for m in N["이 종목 언급"] if m["date"] > last_paper],
             **({"칼럼(편집장 시각)": N["칼럼(편집장 시각)"], "매크로": N["매크로"]} if new_eds and new_eds[0]["date"] == N["최근 호"][0]["date"] else {})}
        keep = ("verdict", "confidence", "headline", "summary", "why", "plan", "watch", "risks", "flip", "for_holders", "panel_note", "consulted", "changes", "rules")
        pk2 = {"ticker": tk, "name": pk["name"], "made": pk["made"], "mode": "갱신",
               "지난 판정": {"날짜": prev.get("date"), "팀": team_of(prev), "그때 가격": prev.get("price"), "자료 기준": prev.get("basis"),
                         **{k: prev.get(k) for k in keep if prev.get(k) is not None},
                         "담당 의견 한 줄": [{"담당": o.get("role"), "판정": o.get("verdict"), "확신도": o.get("confidence"), "한 줄": o.get("oneline")} for o in prev.get("panel", [])]},
               "그 뒤 바뀐 것(코드 비교)": diff(prev["snap"], now)}
        base = base_record(hist)
        if base and base is not prev:
            pk2["기초 판정(네 명)"] = {"날짜": base.get("date"), "판정": base.get("verdict"), "확신도": base.get("confidence"), "한 줄": base.get("headline"),
                                   "근거": base.get("why"), "위험": base.get("risks"), "바뀌는 조건": base.get("flip"),
                                   "담당 셋 한 줄": [{"담당": o.get("role"), "판정": o.get("verdict"), "한 줄": o.get("oneline")} for o in base.get("panel", [])]}
        pk2 |= {"기술적 분석(Seok's Chart)": pk["기술적 분석(Seok's Chart)"], "기업 분석(미국 초거대 기업 TOP100)": B,
                "매크로(증시 풍향계·현황판)": pk["매크로(증시 풍향계·현황판)"], "석스 페이퍼": N, "코드 계산": pk["코드 계산"], "일정": pk["일정"]}
        pk = pk2
    pk["판정 팀"] = {"team": team, "reasons": why}
    pk["반영"] = {"how": deliver, **({"reason": reason} if reason else {})}
    jdump(pk, os.path.join(d, "packet.json"))
    print(os.path.join(d, "packet.json"), f"{os.path.getsize(os.path.join(d, 'packet.json')) // 1024}KB", "| 방식", pk["mode"], "| 반영", deliver, "| 판정 팀", team, "—", "; ".join(why),
          *(["| 지난 판정", pk["지난 판정"]["날짜"], pk["지난 판정"].get("verdict"), "| 바뀐 항목", len(pk["그 뒤 바뀐 것(코드 비교)"])] if pk["mode"] == "갱신" else
            ["| 기술", isinstance(pk["기술적 분석(Seok's Chart)"], dict), "| 기업 상세", isinstance(pk["기업 분석(미국 초거대 기업 TOP100)"]["상세 분석"], dict),
             "| 풍향계", pk["매크로(증시 풍향계·현황판)"]["증시 풍향계"]["점수"], "| 신문 언급", len(pk["석스 페이퍼"]["이 종목 언급"])]))
    return pk


# ───────────────────────── 판정 검증·판정표·계획 계산 ─────────────────────────
def steps_of(F):
    return [s for s in ((F.get("plan") or {}).get("steps") or []) if isinstance(s, dict)]


def is_buy(s): return "매수" in (s.get("do") or "")
def is_stop(s): return "손절" in (s.get("do") or "")
def is_take(s): return any(w in (s.get("do") or "") for w in ("줄이", "매도"))
def is_recheck(s): return "판단" in (s.get("do") or "")


def pct_of(s):
    """크기 숫자: pct가 있으면 그것, 없으면 size 글의 첫 'NN%'."""
    if num(s.get("pct")): return float(s["pct"])
    m = re.search(r"(\d+(?:\.\d+)?)\s*%", s.get("size") or "")
    return float(m.group(1)) if m else None


def stop_price(F):
    ps = [s["price"] for s in steps_of(F) if is_stop(s) and num(s.get("price"))]
    return max(ps) if ps else None


def check_final(F, pk, team):
    """형식 오류(errors: 다시 쓰게 함)와 주의(warnings: 기록만)."""
    E, W = [], []
    if F.get("verdict") not in VERDICTS: E.append(f"verdict가 사요·기다려요·마요가 아님: {F.get('verdict')}")
    if not num(F.get("confidence")): E.append("confidence 숫자 없음")
    for k in ("headline", "summary"):
        if not F.get(k): E.append(f"{k} 없음")
    st = steps_of(F)
    if not st: E.append("plan.steps 없음")
    buys = [s for s in st if is_buy(s)]
    S = stop_price(F)
    for s in st:
        if not any(f(s) for f in (is_buy, is_stop, is_take, is_recheck)):
            E.append(f"plan.steps의 do는 'N차 매수·손절·줄이기·판단 다시' 중 하나여야 함: {s.get('do')}")
        if s.get("price") is not None and not num(s.get("price")):
            E.append(f"plan.steps price는 숫자 또는 null: {s.get('price')}")
    for s in buys:
        if pct_of(s) is None: E.append(f"매수 단계에 pct(준비한 돈의 %) 숫자 없음: {s.get('do')}")
    tot = sum(pct_of(s) or 0 for s in buys)
    if tot > 100.5: E.append(f"매수 비중 합이 100% 넘음({tot})")
    if buys and S is None: E.append("매수 계획이 있는데 손절 가격(숫자)이 없음")
    pb = [s["price"] for s in buys if num(s.get("price"))]
    if S is not None and pb and S >= min(pb): E.append(f"손절가 {S}가 가장 낮은 매수가 {min(pb)}보다 낮지 않음")
    for r in F.get("rules") or []:
        if r.get("type") not in ("close_above", "close_below") or not num(r.get("price")) or not isinstance(r.get("days"), int) or r.get("days") < 1:
            E.append(f"rules 형식 오류(type close_above|close_below, price 숫자, days 1 이상 정수): {r}")
        elif r.get("verdict") not in VERDICTS or not r.get("do"):
            E.append(f"rules에 verdict(사요·기다려요·마요)와 do 필요: {r}")
    if team.startswith("하나"):
        V = F.get("views") or {}
        if not all(isinstance(V.get(k), dict) and V[k].get("verdict") in VERDICTS for k in VIEWS):
            E.append("하나 판정은 views.tech·biz·macro 세 관점 판정(verdict·confidence·oneline)이 있어야 함")
    # 주의
    calc = pk.get("코드 계산") or {}
    atr = calc.get("ATR")
    if S is not None and pb and num(atr) and min(pb) - S < atr:
        W.append(f"손절가가 마지막 매수가({min(pb)})와 ATR 1배({atr}) 안 — 흔들림에 털릴 수 있음")
    txt = json.dumps({k: F.get(k) for k in F if k not in ("views",)}, ensure_ascii=False)
    if buys and tot < 99.5 and not re.search(r"남(긴|겨|은)", txt):
        W.append(f"매수 비중 합 {tot:.0f}% — 남긴 {100 - tot:.0f}%를 언제 쓸지 적지 않음")
    sch = pk.get("일정") or {}
    soon = (sch.get("다음 미국 휴장일(30일 안)") or [])[:1] + (sch.get("반일장(추정, 30일 안)") or [])[:1]
    if soon and (iso(soon[0]) or today_kst()) <= today_kst() + dt.timedelta(days=7) and not re.search(r"휴장|반일|단축", txt):
        W.append(f"일주일 안 휴장·반일장({', '.join(soon)})을 실행 조건에 적지 않음")
    pc = calc_plan(F, ((pk.get("코드 계산") or {}).get("기준 가격")) or 0) if buys else None
    if pc and num(pc.get("손절까지%")) and pc["손절까지%"] < -10:
        W.append(f"평균 단가에서 손절까지 {pc['손절까지%']}% — 미너비니 기준(최대 7~8%, 10% 넘기지 않음)보다 넓음: 크기를 줄였는지·이유를 적었는지")
    mt = ((pk.get("매크로(증시 풍향계·현황판)") or {}).get("시장 꼭지·바닥 점검(코드, 미너비니·오닐)")) or {}
    if isinstance(mt, dict) and num(mt.get("exposure")) and buys and tot > mt["exposure"] + 20 and "노출" not in txt:
        W.append(f"매수 비중 합 {tot:.0f}%가 시장 노출 제안 {mt['exposure']}%보다 20%p 넘게 많음 — 이유를 적지 않음")
    if num(sch.get("실적까지 거래일")) and sch["실적까지 거래일"] <= VALID_TD and "실적" not in txt:
        W.append(f"실적 발표까지 {sch['실적까지 거래일']}거래일 — 실적을 계획에 넣지 않음")
    pkt = json.dumps(pk, ensure_ascii=False)
    odd = sorted({x for x in re.findall(r"\d+\.\d+", txt) if x not in pkt})
    if odd:
        W.append("묶음에 없는 숫자(계산이면 식을 함께 적었는지 확인): " + ", ".join(odd[:12]))
    return E, W


def need_escalate(F, prev):
    r = []
    pv, v = (prev or {}).get("verdict"), F.get("verdict")
    if pv in ("사요", "마요") and v in ("사요", "마요") and pv != v:
        r.append(f"판정 뒤집힘({pv} → {v})")
    if num(F.get("confidence")) and F["confidence"] < ESC_CONF:
        r.append(f"확신도 {F['confidence']} < {ESC_CONF}")
    vs = {k: (F.get("views") or {}).get(k, {}).get("verdict") for k in VIEWS}
    if len(set(vs.values())) > 1:
        r.append("세 관점 판정이 갈림(" + ", ".join(f"{VIEWS[k]} {x}" for k, x in vs.items()) + ")")
    return r


def derive_table(F, P0, atr):
    """가격대별 판정표(코드가 계획에서 만든다 — AI가 쓰지 않으니 계획과 어긋나지 않는다).
    구간마다 '지금 가격이 여기면 새로 사려는 사람은 무엇을 하나'. 지금 가격이 있는 구간 = 최종 판정과 '지금 할 일'."""
    V = F.get("verdict"); P = F.get("plan") or {}; st = steps_of(F)
    atr = atr if num(atr) else 0
    S = stop_price(F)
    buys = sorted([s for s in st if is_buy(s) and num(s.get("price")) and s["price"] < P0 - 0.5 * atr], key=lambda s: -s["price"])
    now_buys = [s for s in st if is_buy(s) and (not num(s.get("price")) or s["price"] >= P0 - 0.5 * atr)]
    takes = sorted([s for s in st if is_take(s) and num(s.get("price")) and s["price"] > P0], key=lambda s: s["price"])
    rech = sorted([s for s in st if is_recheck(s) and num(s.get("price")) and s["price"] > P0], key=lambda s: s["price"])
    U = rech[0] if rech else None
    pts = ([(S, "stop", None)] if num(S) and S < P0 else []) + [(s["price"], "buy", s) for s in buys] + \
          [(s["price"], "take", s) for s in takes if not U or s["price"] < U["price"]] + ([(U["price"], "recheck", U)] if U else [])
    pts = sorted({p[0]: p for p in pts}.values(), key=lambda p: p[0])
    cuts = [None] + [p[0] for p in pts] + [None]
    kinds = {p[0]: p for p in pts}
    zones = []
    for lo, hi in zip(cuts[:-1], cuts[1:]):
        inside = (lo is None or P0 >= lo) and (hi is None or P0 < hi)
        if inside:
            z = {"verdict": V, "do": P.get("now") or "", "now": True,
                 "size": ", ".join(f"{s.get('do')} {s.get('size') or ''}".strip() for s in now_buys) if now_buys else ""}
        elif hi is not None and lo is None and num(S) and hi == S:
            z = {"verdict": "마요", "do": f"손절선 {S} 아래 — 종가로 깨지면 가진 것 정리, 새로 사지 않아요", "size": ""}
        elif lo is not None and lo >= P0:
            k = kinds[lo]
            if k[1] == "recheck":
                z = {"verdict": "기다려요", "do": f"{lo} 위 — {k[2].get('when') or ''} 판단 다시(따라 사지 말고 새 판정을 받아요)".replace("  ", " "),
                     "size": k[2].get("size") or "", "recheck": True}
            else:
                z = {"verdict": "기다려요", "do": f"{lo} 위 — 줄이기 자리, 새로 사지 않아요", "size": k[2].get("size") or ""}
        else:
            done = [s for s in buys if hi is not None and s["price"] >= hi]
            if done and len(done) == len(buys) and lo is not None and kinds.get(lo, (0, ""))[1] == "stop":
                z = {"verdict": "기다려요", "do": f"계획한 매수는 다 한 자리 — 더 사지 말고 손절선 {S} 종가를 지켜요", "size": ""}
            elif done:
                cum = sum(pct_of(s) or 0 for s in now_buys + done)
                z = {"verdict": "사요", "do": " · ".join(f"{s.get('do')}({s['price']})" for s in done) + " 자리",
                     "size": f"준비한 돈의 {cum:.0f}%까지" if cum else ", ".join(s.get("size") or "" for s in done)}
            else:
                z = {"verdict": V, "do": P.get("now") or "", "size": ""}
        zones.append({"from": lo, "to": hi, **z})
    return zones


def calc_plan(F, P0):
    st = steps_of(F)
    items = [((s["price"] if num(s.get("price")) else P0), pct_of(s)) for s in st if is_buy(s) and pct_of(s)]
    if not items:
        return None
    w = sum(q for _, q in items); avg = sum(p * q for p, q in items) / w
    S = stop_price(F)
    takes = sorted(s["price"] for s in st if is_take(s) and num(s.get("price")) and s["price"] > avg)
    loss = (S / avg - 1) * 100 if num(S) else None
    return {"매수 비중 합%": round(w, 1), "남긴 돈%": round(100 - w, 1), "평균 단가": round(avg, 2), "손절가": S,
            "손절까지%": round(loss, 2) if loss is not None else None,
            "준비한 돈 기준 최대 손실%": round(w / 100 * loss, 2) if loss is not None else None,
            "줄이기": [{"가격": t, "평균 단가 대비%": round((t / avg - 1) * 100, 2)} for t in takes],
            "손익비(첫 줄이기)": round((takes[0] - avg) / (avg - S), 2) if takes and num(S) and avg > S else None}


def valid_until_for(chart_asof, earn):
    H = holidays()
    d0 = iso(chart_asof) or today_kst()
    end = add_trading_days(d0, VALID_TD, H)
    if earn and d0 < earn <= end:
        end = prev_trading_day(earn, H)
    return end.isoformat()


def ensure_watch(tk):
    """매일 갱신 대상(상위 100 + watch)이 아니면 watch에 더한다 — 판정한 종목은 매일 가격·재평가 표시가 필요해서."""
    u = jload(os.path.join(ROOT, "db", "universe.json"), {}) or {}
    top = {r.get("t") for r in (u.get("list") or []) if isinstance(r, dict) and r.get("top100")}
    wp = os.path.join(ROOT, "db", "watch.json")
    w = jload(wp, {"tickers": []})
    if tk not in top and tk not in w.get("tickers", []):
        w["tickers"].append(tk); jdump(w, wp); print("요청 종목(watch.json)에 더함:", tk)


def write(tk, work="/tmp/sayo", force=False):
    tk = tk.upper().replace(".", "-")
    d = os.path.join(work, tk)
    pk = json.load(open(os.path.join(d, "packet.json")))
    F = json.load(open(os.path.join(d, "final.json")))
    teaminfo = pk.get("판정 팀") or {"team": "넷", "reasons": []}
    team = teaminfo["team"]
    hp = os.path.join(ROOT, "data", "sayo", f"{tk}.json")
    old = jload(hp) or {"ticker": tk, "name": pk.get("name"), "history": []}
    prev = (old.get("history") or [None])[0]
    E, W = check_final(F, pk, team)
    if E and not force:
        print("형식 오류 — 그 답을 쓴 담당에게 고쳐 쓰게 한 뒤 다시 write:"); [print(" -", e) for e in E]; sys.exit(2)
    if team.startswith("하나") and not force:
        esc = need_escalate(F, prev)
        if esc:
            jdump({"reasons": esc}, os.path.join(d, "escalate.json"))
            print("네 명으로 올림 — `sayo.py escalate` 뒤 담당 셋 + 자산관리사:", "; ".join(esc)); sys.exit(3)
    panel = []
    if team == "넷":
        for k, role in ROLES.items():
            p = os.path.join(d, f"opinion_{k}.json")
            if os.path.exists(p):
                o = json.load(open(p)); o["role"] = role; panel.append(o)
    else:
        for k, role in VIEWS.items():
            v = (F.get("views") or {}).get(k) or {}
            if v: panel.append({"role": role, "verdict": v.get("verdict"), "confidence": v.get("confidence"), "oneline": v.get("oneline"),
                                "points": v.get("points") or [], "against": v.get("against") or [], "flip": v.get("flip") or []})
    tech = pk["기술적 분석(Seok's Chart)"] if isinstance(pk["기술적 분석(Seok's Chart)"], dict) else {}
    live = tech.get("지금 가격(지연)") or {}
    snap_pk = pk if pk.get("mode") != "갱신" else full_packet(tk)   # 비교용 숫자는 늘 전체 자료에서
    snap = snapshot(snap_pk)
    rep = (snap_pk["기업 분석(미국 초거대 기업 TOP100)"].get("상세 분석") or {}) if isinstance(snap_pk["기업 분석(미국 초거대 기업 TOP100)"].get("상세 분석"), dict) else {}
    P0 = live.get("price") or tech.get("종가")
    atr = (tech.get("추세 수치") or {}).get("atr14")
    base = base_record(old.get("history") or [])
    now = dt.datetime.now(KST)
    rec = {"date": now.strftime("%Y-%m-%d"), "made": pk["made"], "mode": pk.get("mode", "처음"),
           "price": P0, "price_note": "지금 가격(15~30분 지연)" if live.get("price") else f"{tech.get('기준일')} 종가",
           "basis": {"chart": tech.get("기준일"), "wind": snap.get("풍향계 날짜"), "paper": (snap.get("신문 최근 호") or [])[:1], "top100": rep.get("보고서")},
           **{k: v for k, v in F.items() if k != "views"}, "panel": panel, "snap": snap,
           "team": team, "team_reasons": teaminfo.get("reasons") or [], **({"escalated_from": teaminfo["escalated_from"]} if teaminfo.get("escalated_from") else {}),
           "base": pk["made"] if team == "넷" else (base or {}).get("made"),
           "table": derive_table(F, P0, atr), "rules": F.get("rules") or [], "plan_calc": calc_plan(F, P0),
           "valid_until": valid_until_for(tech.get("기준일"), parse_us_date(snap.get("실적 발표일"))), "checks": {"warnings": W, "forced": bool(E) and force}}
    # 근거 데이터베이스: 묶음·의견·최종 결론을 통째로
    dbd = os.path.join(ROOT, "db", "sayo", tk)
    stamp = pk["made"].replace(" KST", "").replace(" ", "-").replace(":", "")
    extra = {k: jload(os.path.join(d, f)) for k, f in (("light_final", "light_final.json"), ("review", "review.json"), ("escalate", "escalate.json")) if os.path.exists(os.path.join(d, f))}
    how = (pk.get("반영") or {}).get("how") or "즉시"
    rec["deliver"] = how
    gate = next_gate()
    if how == "정시" and (gate - dt.datetime.now(KST)) > dt.timedelta(hours=24):
        # 선생님 결정 11/29: 다음 정시 관문이 24시간 넘게 남으면(주말) 지킬 관문이 없으니 바로 반영
        how = rec["deliver"] = "즉시(주말)"
        print(f"반영: 다음 정시 관문({gate:%m/%d %H:%M})까지 24시간 넘게 남아 바로 반영")
    U = jload(os.path.join(d, "urgent.json")) or {}
    if how == "긴급" or U:   # 긴급 요청이었으면(통과 → 즉시, 거절 → 정시) 심사 기록을 함께
        rec["urgent"] = {"reason": U.get("reason") or (pk.get("반영") or {}).get("reason"), "result": U.get("result"), "why": U.get("why"),
                         "events": (U.get("code") or {}).get("events"), "id": U.get("id")}
    jdump({"ticker": tk, "made": pk["made"], "mode": rec["mode"], "team": team, "team_reasons": rec["team_reasons"], "deliver": how, "packet": pk, "opinions": panel,
           "final": F, "snap": snap, "checks": rec["checks"], **extra, **({"urgent": rec["urgent"]} if rec.get("urgent") else {})}, os.path.join(dbd, f"{stamp}.json"))
    if U: urgent_done(tk, work)
    if team == "넷": council_mark(tk, done=True)                          # 네 명이 봤으면 주말 협의 대기에서 뺀다
    elif pk.get("협의 대기"): council_mark(tk, pk["협의 대기"]); rec["provisional"] = "주말 네 명 협의 대기"   # 임시 갱신
    if how == "정시" and (old.get("history") or []):
        # 재판정 기본: 기록·채점은 지금, 화면 판정은 다음 정시 관문(06:35 매일 갱신의 promote)에 반영
        rec["deliver_at"] = "다음 정시 관문(화~토 06:35 매일 갱신)"
        pdir = os.path.join(ROOT, "data", "sayo", "pending"); os.makedirs(pdir, exist_ok=True)
        jdump({"ticker": tk, "name": pk.get("name") or old.get("name"), "rec": rec}, os.path.join(pdir, f"{tk}.json"))
        write_pending_index()
        ensure_watch(tk)
        print("기록(정시 반영 대기):", os.path.join(pdir, f"{tk}.json"), rec["verdict"], f"({team})", rec.get("headline"))
        if W: print("주의(기록만):", *W, sep="\n - ")
        return
    old["name"] = pk.get("name") or old.get("name")
    old["history"] = [rec] + [h for h in old["history"] if h.get("made") != rec["made"]]
    jdump(old, hp)
    write_index(old, rec)
    ensure_watch(tk)
    print("기록:", hp, rec["verdict"], f"({team})", rec.get("headline"))
    if W: print("주의(기록만):", *W, sep="\n - ")


def write_index(old, rec):
    ip = os.path.join(ROOT, "data", "sayo", "index.json")
    ix = jload(ip, {"list": []})
    tk = old["ticker"]
    ix["list"] = [{"t": tk, "n": old["name"], "date": rec["date"], "verdict": rec["verdict"], "confidence": rec.get("confidence"),
                   "headline": rec.get("headline"), "price": rec["price"], "team": rec.get("team"), "valid_until": rec.get("valid_until")}] + \
                 [x for x in ix["list"] if x["t"] != tk]
    ix["updated"] = rec["made"]
    jdump(ix, ip)


def escalate(tk, work="/tmp/sayo"):
    tk = tk.upper().replace(".", "-"); d = os.path.join(work, tk)
    pk = json.load(open(os.path.join(d, "packet.json")))
    esc = (jload(os.path.join(d, "escalate.json")) or {}).get("reasons") or ["갱신 담당 결과가 올림 조건에 걸림"]
    if os.path.exists(os.path.join(d, "final.json")):
        shutil.move(os.path.join(d, "final.json"), os.path.join(d, "light_final.json"))
    pk["판정 팀"] = {"team": "넷", "reasons": esc, "escalated_from": (pk.get("판정 팀") or {}).get("team", "하나")}
    jdump(pk, os.path.join(d, "packet.json"))
    print("네 명 판정으로 바꿈:", "; ".join(esc), "— 같은 묶음으로 담당 셋 + 자산관리사(갱신 판정 규칙) → write")


# ───────────────────────── 재판정 반영(선생님 결정 11/28, REMODEL 7절) ─────────────────────────
PEND = os.path.join(ROOT, "data", "sayo", "pending")
URG_LOG = os.path.join(ROOT, "db", "sayo", "urgent.json")


GATE_HM = (6, 35)   # 정시 관문 = 화~토 06:35 KST 매일 갱신(chart-daily, cron 35 21 * * 1-5)


def next_gate(now=None):
    """다음 정시 관문 시각(KST). 화~토 06:35 — 일·월에는 관문이 없다."""
    now = now or dt.datetime.now(KST)
    d = now.replace(hour=GATE_HM[0], minute=GATE_HM[1], second=0, microsecond=0)
    if d <= now: d += dt.timedelta(days=1)
    while d.weekday() not in (1, 2, 3, 4, 5):
        d += dt.timedelta(days=1)
    return d


NOW_TOP = 50   # 선생님 결정 11/29: 시총 50위 안 네 명 사건은 나오는 대로 그날 바로, 밖은 토·일 13:17에 하루 2종목


def when_of(tk, level):
    """재평가 표시가 언제 다시 판정되나(화면 안내용 — sayo_api.pick_auto와 같은 규칙)."""
    try:
        rk = {x["t"]: x.get("rk") for x in (jload(os.path.join(ROOT, "data", "index.json"), {}) or {}).get("list", [])}.get(tk)
    except Exception:
        rk = None
    if level == "넷" and not (rk and rk <= NOW_TOP):
        return "다음 아침 자동 갱신에서 한 명 + 검토로 바로 갱신, 네 명 확정은 주말(토·일 13:17)"
    return "다음 아침 자동 갱신(화~토 06:35 직후)" + (" — 시총 50위 안이라 한도 없이" if level == "넷" else "")


COUNCIL = os.path.join(ROOT, "db", "sayo", "council_due.json")


def council_due():
    """평일에 한 명 + 검토로 임시 갱신하고 주말 네 명 협의를 기다리는 종목(11/29 '항상 최신' — 시총 50위 밖)."""
    return (jload(COUNCIL, {}) or {}).get("list", {})


def council_mark(tk, reasons=None, done=False):
    L = jload(COUNCIL, {"rule": "시총 50위 밖 네 명 조건은 평일 한 명 + 검토로 임시 갱신 → 토·일 13:17 네 명이 확정(하루 2종목)", "list": {}}) or {}
    L.setdefault("list", {})
    if done:
        if tk not in L["list"]: return
        L["list"].pop(tk, None)
    else:
        L["list"][tk] = {"since": (L["list"].get(tk) or {}).get("since") or today_kst().isoformat(), "reasons": reasons or []}
    jdump(L, COUNCIL)


def write_pending_index():
    os.makedirs(PEND, exist_ok=True)
    L = []
    for p in sorted(glob.glob(os.path.join(PEND, "*.json"))):
        if p.endswith("index.json"): continue
        o = jload(p) or {}; r = o.get("rec") or {}
        L.append({"t": o.get("ticker"), "made": r.get("made"), "verdict": r.get("verdict"), "confidence": r.get("confidence"),
                  "headline": r.get("headline"), "team": r.get("team"), "price": r.get("price")})
    jdump({"updated": dt.datetime.now(KST).strftime("%Y-%m-%d %H:%M KST"), "rule": "재판정 기본: 기록·채점 후 다음 정시 관문(화~토 06:35)에 반영", "list": L},
          os.path.join(PEND, "index.json"))


def promote():
    """대기 중인 재판정을 화면 판정으로 올린다(매일 갱신 06:35·아침 자동 갱신 처음). 그 사이 더 새 판정이 올라왔으면
    밀린 판정으로 이력에만 넣는다(채점은 둘 다)."""
    n = 0
    for p in sorted(glob.glob(os.path.join(PEND, "*.json"))):
        if p.endswith("index.json"): continue
        o = jload(p) or {}; rec = o.get("rec"); tk = o.get("ticker")
        if not (rec and tk): os.remove(p); continue
        hp = os.path.join(ROOT, "data", "sayo", f"{tk}.json")
        old = jload(hp) or {"ticker": tk, "name": o.get("name"), "history": []}
        H = old.get("history") or []
        now = dt.datetime.now(KST).strftime("%Y-%m-%d %H:%M KST")
        if not H or (H[0].get("made") or "") < rec["made"]:
            rec["applied"] = now
            old["history"] = [rec] + [h for h in H if h.get("made") != rec["made"]]
            jdump(old, hp); write_index(old, rec)
            print(f"재판정 반영: {tk} {rec.get('verdict')}({rec.get('team')}) — {rec['made']} 판정을 {now}에 화면으로")
        else:
            rec["superseded"] = f"반영 전에 {H[0].get('made')} 판정이 먼저 올라옴"
            old["history"] = sorted(H + [rec], key=lambda h: h.get("made") or "", reverse=True)
            jdump(old, hp)
            print(f"재판정 밀림: {tk} {rec['made']} — 더 새 판정({H[0].get('made')})이 있어 이력에만")
        os.remove(p); n += 1
    write_pending_index()
    if not n: print("재판정 반영: 대기 없음")
    return n


def _urg_log(entry):
    L = jload(URG_LOG, {"rule": "긴급 재판정: 코드 1차(실적·인수·±7%·주요 공시) + Opus 1명 2차(원판정을 뒤집을 새 근거인가), 같은 종목 하루 1회", "list": []})
    L["list"] = [x for x in L["list"] if x.get("id") != entry["id"]] + [entry]
    jdump(L, URG_LOG)


def rep_is_new(rv, old_rep, judged_date):
    """TOP100 보고서가 그 판정 뒤에 새로 나왔나. 판정 때 보고서를 못 읽어 기록이 비어 있으면(None) 그 판정은 기업 자료 없이 한 것이라 새 판으로 본다
    (다시 판정해야 맞다). 같은 종목이 계속 빈 기록으로 남는 반복은 sayo_api.py가 자료를 못 읽으면 판정 자체를 미뤄서 막는다(2026-11-29)."""
    if not rv or not rv.get("rv"): return False
    return rv["rv"] != (old_rep or {}).get("rv")


def urgent_check(tk, reason, work="/tmp/sayo"):
    """긴급 재판정 1차 심사(코드). 끝 코드 0 = 사건 있음(2차로) · 4 = 사건 없음(거절 → 정시 반영) · 5 = 오늘 이미 긴급을 씀 · 6 = 이유 없음."""
    tk = tk.upper().replace(".", "-")
    d = os.path.join(work, tk); os.makedirs(d, exist_ok=True)
    today = today_kst().isoformat()
    if not (reason or "").strip():
        print("긴급 재판정에는 이유 한 줄이 필요해요"); return 6
    used = [x for x in (jload(URG_LOG, {}) or {}).get("list", []) if x.get("t") == tk and x.get("date") == today and x.get("result")]
    if used:
        print(f"{tk}: 오늘 이미 긴급 재판정을 썼어요({used[-1].get('result')}) — 같은 종목 긴급은 하루 1회. 정시 반영으로 갑니다"); return 5
    H = ((jload(os.path.join(ROOT, "data", "sayo", f"{tk}.json"), {}) or {}).get("history") or [None])[0]
    ev = []
    if H:
        pk = full_packet(tk)
        ev += big_events(H, pk)
        T = jload(os.path.join(ROOT, "data", "t", f"{tk}.json"), {}) or {}
        c = T.get("chart") or {}
        rows = list(zip(c.get("t") or [], c.get("c") or []))
        day = (H.get("basis") or {}).get("chart") or ""
        for i in range(1, len(rows)):
            if rows[i][0] > day and rows[i - 1][1]:
                ch = (rows[i][1] / rows[i - 1][1] - 1) * 100
                if abs(ch) >= URGENT_MOVE: ev.append(f"급등락 — {rows[i][0]} 종가 {ch:+.1f}%")
        live = (pk.get("기술적 분석(Seok's Chart)") or {}).get("지금 가격(지연)") if isinstance(pk.get("기술적 분석(Seok's Chart)"), dict) else {}
        p_now = (live or {}).get("price") or T.get("price")
        if num(p_now) and num(H.get("price")) and abs(p_now / H["price"] - 1) * 100 >= URGENT_MOVE:
            ev.append(f"급등락 — 판정 가격 {H['price']} → 지금 {p_now} ({(p_now / H['price'] - 1) * 100:+.1f}%)")
        rv = ((web("/top100/data/reports.json") or {}).get(tk) or {})
        old_rep = (H.get("snap") or {}).get("TOP100 보고서") if isinstance((H.get("snap") or {}).get("TOP100 보고서"), dict) else {}
        if rep_is_new(rv, old_rep, H.get("date")):
            ev.append(f"주요 공시·보고서 새 판({(old_rep or {}).get('rv')} → {rv.get('rv')})")
    ev = list(dict.fromkeys(ev))
    U = {"id": f"{tk}-{dt.datetime.now(KST).strftime('%Y%m%d%H%M%S')}", "t": tk, "date": today, "reason": reason.strip(),
         "original": {"made": (H or {}).get("made"), "verdict": (H or {}).get("verdict"), "headline": (H or {}).get("headline")},
         "code": {"ok": bool(ev) or not H, "events": ev or (["처음 판정 — 지킬 원판정 없음"] if not H else [])}}
    if not ev and H:
        U["result"] = "거절"; U["why"] = "코드 1차: 지난 판정 뒤 실적·인수 같은 큰 사건, ±7% 급등락, 주요 공시가 없음 — 정시 반영으로"
    jdump(U, os.path.join(d, "urgent.json")); _urg_log(U)
    print(f"{tk} 긴급 1차(코드): {'통과' if U['code']['ok'] else '거절'} — " + ("; ".join(U["code"]["events"]) or U.get("why", "")))
    return 0 if U["code"]["ok"] else 4


def urgent_judge(tk, ok, why, work="/tmp/sayo"):
    """긴급 재판정 2차 심사(Opus 1명) 결과를 남긴다. ok면 '즉시 가동', 아니면 '거절'(정시 반영)."""
    tk = tk.upper().replace(".", "-")
    p = os.path.join(work, tk, "urgent.json")
    U = jload(p) or {}
    if not U: print("urgent.json 없음 — urgent-check 먼저"); return 2
    U["opus"] = {"ok": bool(ok), "why": why}
    U["result"] = "즉시 가동" if ok else "거절"
    U["why"] = why
    jdump(U, p); _urg_log(U)
    print(f"{tk} 긴급 2차: {U['result']} — {why}")
    return 0


def urgent_done(tk, work="/tmp/sayo"):
    """판정이 기록된 뒤 긴급 기록에 새 판정을 잇는다(분기마다 '긴급이 값을 했나'를 채점하려고)."""
    tk = tk.upper().replace(".", "-")
    U = jload(os.path.join(work, tk, "urgent.json")) or {}
    if not U: return
    pk = jload(os.path.join(work, tk, "packet.json")) or {}
    U["rejudged"] = {"made": pk.get("made"), "deliver": (pk.get("반영") or {}).get("how")}
    _urg_log(U)


def backfill():
    for p in sorted(glob.glob(os.path.join(ROOT, "data", "sayo", "*.json"))):
        if p.endswith("index.json") or p.endswith("flags.json"): continue
        o = json.load(open(p)); ch = False
        for h in o.get("history") or []:
            if "table" in h: continue
            atr = (h.get("snap") or {}).get("ATR")
            h.setdefault("team", "넷"); h.setdefault("team_reasons", ["처음 판정"]); h.setdefault("base", h.get("made")); h.setdefault("rules", [])
            h["table"] = derive_table(h, h["price"], atr)
            h["plan_calc"] = calc_plan(h, h["price"])
            h["valid_until"] = valid_until_for((h.get("basis") or {}).get("chart"), parse_us_date((h.get("snap") or {}).get("실적 발표일")))
            ch = True
        if ch:
            jdump(o, p); write_index(o, o["history"][0]); print("채움:", o["ticker"], o["history"][0]["valid_until"])


# ───────────────────────── 매일(코드): 재평가 표시 · 결과 채점 ─────────────────────────
def closes_after(T, day):
    c = T.get("chart") or {}
    return [(t, x) for t, x in zip(c.get("t") or [], c.get("c") or []) if t > (day or "")]


def rule_fired(r, cl):
    n = r.get("days") or 1
    if len(cl) < n: return False
    last = [x for _, x in cl[-n:]]
    return all(x > r["price"] for x in last) if r.get("type") == "close_above" else all(x < r["price"] for x in last)


EVENT_WORDS = ("기사", "보고서", "목표가", "투자의견", "실적")
MARKET_WIDE = ("시장 국면", "시장 노출 제안", "풍향계 구간")   # 모든 종목에 똑같이 붙는 이유(flags — 12/1 O-hq-시세판정점검)
PRICE_WORDS = ("손절", "조건 맞음", "가격 계획 이탈")
PHASE_RANK = {"상승": 1, "압력": 2, "조정": 3}   # 시장 국면(꼭지·바닥 점검) — 숫자가 작을수록 좋은 쪽


def prev_market_phase(asof):
    """db/log에서 asof 바로 앞 거래일의 시장 국면(꼭지·바닥 점검 turn.phase). 기록이 없으면 None(그러면 예전처럼 바로 표시)."""
    days = [os.path.basename(p)[:-5] for p in glob.glob(os.path.join(ROOT, "db", "log", "*.json"))]
    days = sorted(d for d in days if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d) and d < (asof or ""))
    if not days: return None
    L = jload(os.path.join(ROOT, "db", "log", f"{days[-1]}.json"), {}) or {}
    return ((L.get("market") or {}).get("turn") or {}).get("phase")


def market_phase_reason(old, new, prev):
    """시장 국면이 판정 때(old)와 달라졌을 때 (재평가 이유인가, 글). 지휘 본부 결정 12/1 09:42(O-hq-12월1일판단 ⑥) — 하루짜리 흔들림 거르기:
    좋아지는 쪽(조정→압력→상승)은 새 국면이 2거래일 이어질 때만(앞 거래일 국면도 판정 때보다 좋았을 때만) 재평가 이유로 — 첫날은 정보로.
    나빠지는 쪽은 예전처럼 바로(사요의 노출 상한을 지키려고). 앞 거래일 기록이 없으면 예전처럼 바로.
    근거: SPY 2006~2026 국면 바뀜 429번 중 113번(26%)이 다음 날 되돌아감. 점수·국면 값(turn.phase·top_band) 자체는 그대로 — 바뀌는 건 재판정 문턱뿐."""
    msg = f"시장 국면 {old} → {new}(꼭지·바닥 점검)"
    ro, rn = PHASE_RANK.get(old), PHASE_RANK.get(new)
    if ro and rn and rn < ro and prev is not None and (PHASE_RANK.get(prev) or 9) >= ro:
        return False, msg + " — 좋아지는 쪽 변화가 아직 하루째라 2거래일 이어지면 다시 봄(하루짜리 흔들림 거르기)"
    return True, msg


def flag_priority(R4, R1):
    """자동 갱신 순서(O-picker-4, 지휘 본부 결정 11/28 11:35): 넷 3 + 사건(기사·보고서·목표가·투자의견·실적) 2 + 가격 이탈(손절·종가 조건) 1.
    '하나' 이유가 판정 단계 이동(관망 경계)뿐이면 −1 — 가장 뒤로. 같은 점수 안에서는 오래된 판정이 먼저(pick_auto)."""
    if not R4 and R1 and all(x.startswith("판정 단계 변화") for x in R1):
        return -1
    return ((3 if R4 else 0) + (2 if any(w in x for x in R1 for w in EVENT_WORDS) else 0)
            + (1 if any(w in x for x in R1 for w in PRICE_WORDS) else 0))


def flags():
    ix = jload(os.path.join(ROOT, "data", "sayo", "index.json"), {"list": []})
    fp = os.path.join(ROOT, "data", "sayo", "flags.json")
    before = (jload(fp, {}) or {}).get("list") or {}
    wz = web("/seoks/data/wind.json") or {}
    wzone = None
    if wz.get("w"):
        wzone = (next((z for z in sorted(wz.get("zones", []), key=lambda z: -z["from"]) if wz["w"][-1] >= z["from"]), None) or {}).get("name")
    news_ix = (web("/news/data/index.json") or {}).get("editions") or []
    reps = web("/top100/data/reports.json") or {}
    out = {}
    prev_ph = "?"   # 앞 거래일 시장 국면(처음 필요할 때 한 번 읽음)
    for it in ix["list"]:
        tk = it["t"]
        o = jload(os.path.join(ROOT, "data", "sayo", f"{tk}.json"), {}) or {}
        hist = o.get("history") or []
        if not hist: continue
        H = hist[0]; snap = H.get("snap") or {}
        T = jload(os.path.join(ROOT, "data", "t", f"{tk}.json"), {}) or {}
        cl = closes_after(T, (H.get("basis") or {}).get("chart"))
        last = cl[-1] if cl else None
        R4, R1, info = [], [], []
        R4 += plan_events(H, T, info)    # 가격 계획 이탈·사는 쪽↔파는 쪽 = 네 명. 관망 경계 이동만은 다시 판정하지 않고 판정표가 처리(정보만 — 선생님 결정 11/29 안1)
        for r in H.get("rules") or []:
            if num(r.get("price")) and rule_fired(r, cl):
                (R1 if r.get("recheck") else info).append(f"조건 맞음: 종가 {r['price']} {'위' if r['type'] == 'close_above' else '아래'} {r.get('days')}일 → {r.get('verdict')} · {r.get('do')}")
        vu = iso(H.get("valid_until"))
        if vu and T.get("asof") and iso(T["asof"]) > vu:
            R1.append(f"판정표 기간 끝({H['valid_until']})")
        ph = (T.get("view") or {}).get("phase_label") or T.get("phase")   # 묶음(tech_part)과 같은 기준
        if ph and snap.get("국면") and ph != snap["국면"]:
            R1.append(f"국면 바뀜({snap['국면']} → {ph})")
        dec = (T.get("model") or {}).get("dec_up")
        if num(dec) and num(snap.get("모델 10단계")) and abs(dec - snap["모델 10단계"]) >= DEC_MOVE:
            R1.append(f"다각도 모델 10단계 {snap['모델 10단계']} → {dec}")
        _, row = top100_row(tk)
        if row:
            if num(row.get("tgt")) and num(snap.get("평균 목표가")) and snap["평균 목표가"] and abs(row["tgt"] / snap["평균 목표가"] - 1) * 100 >= TGT_MOVE:
                R1.append(f"평균 목표가 {snap['평균 목표가']} → {row['tgt']}")
            if num(row.get("rec")) and num(snap.get("투자의견")) and abs(row["rec"] - snap["투자의견"]) >= REC_MOVE:
                R1.append(f"투자의견 {snap['투자의견']} → {row['rec']}")
            earn = parse_us_date(row.get("earn"))
            if earn and (iso(H.get("date")) or today_kst()) < earn <= today_kst():
                R4.append(f"실적 발표({earn.isoformat()}) 지남")
        rv = (reps.get(tk) or {})
        old_rep = snap.get("TOP100 보고서") if isinstance(snap.get("TOP100 보고서"), dict) else {}
        if rep_is_new(rv, old_rep, H.get("date")):
            (R4 if old_rep.get("fq") and rv.get("fq") != old_rep.get("fq") else R1).append(f"TOP100 보고서 새 판({old_rep.get('rv')} → {rv.get('rv')})")
        last_paper = max((H.get("basis") or {}).get("paper") or ["0000-00-00"])
        seen = set(snap.get("이 종목 기사") or [])
        for m in mentions(tk, o.get("name"), [e for e in news_ix[:6] if e["date"] > last_paper]):
            if f"{m['date']} {m.get('제목') or ''}" in seen: continue
            txt = (m.get("제목") or "") + " " + (m.get("요약") or "")
            (R4 if any(w in txt for w in BIG_WORDS) else R1).append(f"석스 페이퍼 {m['date']} 기사: {m.get('제목')}")
        S = T.get("sepa") or {}
        if S.get("ok") and snap.get("SEPA 결론") and S.get("verdict") != snap["SEPA 결론"]:
            R1.append(f"미너비니 SEPA {snap['SEPA 결론']} → {S.get('verdict')}")
        if S.get("ok") and snap.get("스테이지") and not str(snap["스테이지"]).startswith(str(S.get("stage"))):
            R1.append(f"스테이지 {snap['스테이지']} → {S.get('stage')}단계")
        if S.get("ok") and (S.get("vcp") or {}).get("recent_breakout") and (S["vcp"]["recent_breakout"] > (H.get("basis") or {}).get("chart", "")):
            R1.append(f"피벗 {S['vcp']['pivot']} 거래량 실은 돌파({S['vcp']['recent_breakout']})")
        try:
            turn = json.load(open(os.path.join(ROOT, "data", "index.json")))["market"].get("turn") or {}
        except Exception:
            turn = {}
        if turn.get("phase") and snap.get("시장 국면(꼭지·바닥)") and turn["phase"] != snap["시장 국면(꼭지·바닥)"]:
            if prev_ph == "?": prev_ph = prev_market_phase(turn.get("asof"))
            go, msg = market_phase_reason(snap["시장 국면(꼭지·바닥)"], turn["phase"], prev_ph)
            (R1 if go else info).append(msg)
        if num(turn.get("exposure")) and num(snap.get("노출 제안%")) and abs(turn["exposure"] - snap["노출 제안%"]) >= 30:
            R1.append(f"시장 노출 제안 {snap['노출 제안%']}% → {turn['exposure']}%")
        if wzone and snap.get("풍향계 구간") and wzone != snap["풍향계 구간"]:
            R1.append(f"풍향계 구간 바뀜({snap['풍향계 구간']} → {wzone})")
        base = base_record(hist)
        if base and (today_kst() - (iso(base.get("date")) or today_kst())).days > BASE_MAX_DAYS:
            R1.append(f"기초(네 명) 판정이 {BASE_MAX_DAYS}일 넘음")
        # 시장 공통 이유(국면·노출·풍향계)만 있으면 종목마다 다시 판정하지 않고 정보로 둔다(12/1 O-hq-시세판정점검 — 그날 99종목 중 80종목이
        # 이것만으로 표시돼 하루 4칸 대기열이 막힘). 시장 변화는 다음 종목별 재판정 묶음에 그대로 들어간다. 직전 판정이 '사요'면 노출 상한 때문에 다시 본다.
        if R1 and not R4 and all(r.startswith(MARKET_WIDE) for r in R1) and H.get("verdict") != "사요":
            info += [f"{r} — 시장 공통 변화라 종목별 재판정 안 함(다음 재판정 묶음에 반영)" for r in R1]; R1 = []
        level = "넷" if R4 else ("하나" if R1 else None)   # '하나' = 한 명 + 검토(prep이 팀을 다시 정함)
        prevf = before.get(tk) or {}
        out[tk] = {"level": level, "reasons": R4 + R1, "info": info, "verdict": H.get("verdict"), "judged": H.get("date"), "made": H.get("made"),
                   "close": last[1] if last else T.get("price"), "close_date": last[0] if last else T.get("asof"),
                   "since": (prevf.get("since") if prevf.get("level") and prevf.get("made") == H.get("made") else today_kst().isoformat()) if level else None,
                   "priority": flag_priority(R4, R1),
                   **({"when": when_of(tk, level)} if level else {})}
    res = {"updated": dt.datetime.now(KST).strftime("%Y-%m-%d %H:%M KST"), "rule": "넷 = 등급을 올리거나 내릴 조건(실적·큰 사건·새 분기 보고서·가격 계획 이탈·사는 쪽↔파는 쪽 판정 단계 변화) / 하나 = 그 밖의 바뀐 것(한 명 + 검토) / 없음 = 판정표로 충분",
           "list": out}
    jdump(res, fp)
    n4 = sum(1 for v in out.values() if v["level"] == "넷"); n1 = sum(1 for v in out.values() if v["level"] == "하나")
    print(f"재평가 표시: 네 명 {n4} · 하나 {n1} · 그대로 {len(out) - n4 - n1}")
    return res


def spy_closes(px_dir):
    p = os.path.join(px_dir or "", "SPY.csv")
    if not px_dir or not os.path.exists(p): return {}
    out = {}
    for line in open(p).read().splitlines()[1:]:
        f = line.split(",")
        out[dt.datetime.fromtimestamp(int(f[0]), dt.timezone.utc).strftime("%Y-%m-%d")] = float(f[4])
    return out


def grade(px_dir=None):
    spy = spy_closes(px_dir)
    old = jload(os.path.join(ROOT, "db", "sayo", "grades.json"), {}) or {}
    keep_spy = {(r["t"], r["made"]): r for r in old.get("records", [])}
    recs = []
    for p in sorted(glob.glob(os.path.join(ROOT, "data", "sayo", "*.json"))):
        if os.path.basename(p) in ("index.json", "flags.json"): continue
        o = json.load(open(p)); tk = o["ticker"]
        T = jload(os.path.join(ROOT, "data", "t", f"{tk}.json"), {}) or {}
        c = T.get("chart") or {}
        rows = list(zip(c.get("t") or [], c.get("h") or [], c.get("l") or [], c.get("c") or []))
        for H in o.get("history") or []:
            day = (H.get("basis") or {}).get("chart")
            after = [r for r in rows if r[0] > (day or "")]
            p0 = H.get("price")
            if not after or not num(p0): continue
            g = {"t": tk, "made": H["made"], "date": H["date"], "team": team_of(H), "verdict": H["verdict"], "price": p0, "bars": len(after),
                 "deliver": H.get("deliver") or "즉시", **({"urgent": (H.get("urgent") or {}).get("result") or "요청"} if H.get("urgent") else {}),
                 **({"superseded": True} if H.get("superseded") else {})}
            for n in (5, 20, 60):
                if len(after) >= n:
                    r = after[n - 1][3] / p0 - 1
                    g[f"r{n}"] = round(r * 100, 2)
                    s0, s1 = spy.get(day), spy.get(after[n - 1][0])
                    if s0 and s1:
                        g[f"ex{n}"] = round((r - (s1 / s0 - 1)) * 100, 2)
                    elif (tk, H["made"]) in keep_spy and f"ex{n}" in keep_spy[(tk, H["made"])]:
                        g[f"ex{n}"] = keep_spy[(tk, H["made"])][f"ex{n}"]
            st = steps_of(H)
            g["buys_filled"] = [s["price"] for s in st if is_buy(s) and num(s.get("price")) and any(r[2] <= s["price"] for r in after[:60])]
            S = stop_price(H)
            g["stop_hit"] = bool(num(S) and any(r[3] < S for r in after[:60]))
            g["takes_hit"] = [s["price"] for s in st if is_take(s) and num(s.get("price")) and any(r[1] >= s["price"] for r in after[:60])]
            ex = g.get("ex20", g.get("r20"))
            if ex is not None:
                v = H["verdict"]
                if v == "사요": g["call"] = "맞음" if ex > 0 else "틀림"
                elif v == "마요": g["call"] = "맞음" if ex < 0 else "틀림"
                else:
                    filled20 = any(any(r[2] <= b for r in after[:20]) for b in g["buys_filled"])
                    g["call"] = "맞음" if (filled20 or ex <= 0) else ("놓침" if ex > 5 else "보통")
            recs.append(g)
    summ = {}
    for g in recs:
        keys = [g["team"], f"{g['team']}·{g['verdict']}", "전체", f"반영 {g['deliver']}"]
        if g.get("urgent"): keys.append(f"긴급 {g['urgent']}")   # 분기마다 '긴급이 값을 했나'(REMODEL 7절)
        for key in keys:
            s = summ.setdefault(key, {"n": 0, "채점됨": 0, "맞음": 0, "ex20 합": 0.0})
            s["n"] += 1
            if "call" in g:
                s["채점됨"] += 1; s["맞음"] += g["call"] == "맞음"; s["ex20 합"] += g.get("ex20", g.get("r20")) or 0
    for s in summ.values():
        s["적중%"] = round(s["맞음"] / s["채점됨"] * 100, 1) if s["채점됨"] else None
        s["평균 ex20"] = round(s.pop("ex20 합") / s["채점됨"], 2) if s["채점됨"] else None
    jdump({"updated": dt.datetime.now(KST).strftime("%Y-%m-%d %H:%M KST"),
           "rule": "사요 맞음 = 20거래일 뒤 SPY 대비 +, 마요 맞음 = −, 기다려요 맞음 = 20일 안 매수가 체결 또는 SPY 대비 −(놓침 = 매수가 못 닿고 +5% 넘게 감)",
           "summary": summ, "records": recs}, os.path.join(ROOT, "db", "sayo", "grades.json"))
    print("결과 채점:", {k: (v["채점됨"], v["적중%"]) for k, v in summ.items() if "·" not in k})


# ───────────────────────── 매달: 그림자 비교(품질 점검) ─────────────────────────
def audit_pick(work="/tmp/sayo_audit"):
    cands = []
    for p in glob.glob(os.path.join(ROOT, "data", "sayo", "*.json")):
        if os.path.basename(p) in ("index.json", "flags.json"): continue
        o = json.load(open(p))
        for H in o.get("history") or []:
            if team_of(H).startswith("하나") and (today_kst() - (iso(H["date"]) or today_kst())).days <= 35:
                cands.append((H["made"], o["ticker"]))
    if not cands:
        print("그림자 비교 대상 없음(지난 35일 안 하나 갱신 없음) — 이번 달은 건너뜀"); return None
    made, tk = sorted(cands)[-1]
    stamp = made.replace(" KST", "").replace(" ", "-").replace(":", "")
    rec = jload(os.path.join(ROOT, "db", "sayo", tk, f"{stamp}.json"))
    if not rec:
        print("근거 데이터베이스 파일 없음:", tk, stamp); return None
    d = os.path.join(work, tk)
    shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    pk = rec["packet"]; pk["판정 팀"] = {"team": "넷", "reasons": ["월간 그림자 비교 — 같은 묶음을 네 명으로"]}
    jdump(pk, os.path.join(d, "packet.json")); jdump(rec["final"], os.path.join(d, "light_final.json"))
    jdump({"ticker": tk, "made": made, "stamp": stamp}, os.path.join(d, "audit.json"))
    print("그림자 비교 대상:", tk, made, "→", d)
    return tk


def audit_record(tk, work="/tmp/sayo_audit"):
    d = os.path.join(work, tk)
    meta = jload(os.path.join(d, "audit.json"))
    F4 = jload(os.path.join(d, "final.json")); L1 = jload(os.path.join(d, "light_final.json"))
    sc = [jload(os.path.join(d, f"score_{i}.json")) for i in (1, 2)]
    sc = [s for s in sc if s and num(s.get("score"))]
    if not (meta and F4 and L1 and sc):
        print("audit record: final.json·light_final.json·score_1/2.json이 필요"); sys.exit(2)
    avg = round(sum(s["score"] for s in sc) / len(sc), 1)
    qp = os.path.join(ROOT, "db", "sayo", "quality.json")
    Q = jload(qp, {"runs": []})
    run = {"date": today_kst().isoformat(), "t": tk, "made": meta["made"], "scores": [s["score"] for s in sc], "avg": avg,
           "verdict_same": F4.get("verdict") == L1.get("verdict"), "light": L1.get("verdict"), "full": F4.get("verdict"),
           "notes": [s.get("notes") for s in sc]}
    Q["runs"].append(run)
    last2 = [r["avg"] for r in Q["runs"][-2:]]
    # 11/28 선생님 결정: 갱신은 늘 한 명 + 검토(검토자를 떼지 않는다). 기준 미달은 정책을 바꾸지 않고 경보로 올린다.
    pol = policy(); cur = UPDATE_TEAM_FLOOR
    new = cur
    if avg < Q_FLOOR or (len(last2) == 2 and sum(last2) / 2 < Q_WARN) or not run["verdict_same"]:
        why = f"경보 — 그림자 비교 {avg}점(목표 {Q_TARGET}, 두 달 평균 {Q_WARN}·바닥 {Q_FLOOR})" + ("" if run["verdict_same"] else f", 판정 다름({run['light']}↔{run['full']})") + \
              " → 월간 보고에 올려 선생님께 갱신도 네 명으로 돌릴지 묻는다(SAYO.md 8절)"
    else:
        why = "유지(한 명 + 검토)"
    Q["policy"] = {"update_team": new, "why": why, "date": run["date"]}
    jdump(Q, qp)
    if pol.get("update_team") != new:
        jdump({"update_team": new, "why": "선생님 결정 2026-11-28 — 갱신은 한 명 + 검토", "since": run["date"]}, os.path.join(ROOT, "db", "sayo", "policy.json"))
    jdump({"ticker": tk, "made": meta["made"], "full_final": F4, "light_final": L1, "scores": sc,
           "opinions": [jload(os.path.join(d, f"opinion_{k}.json")) for k in ROLES]},
          os.path.join(ROOT, "db", "sayo", tk, f"audit-{run['date']}.json"))
    print(f"그림자 비교 {tk}: {avg}점, 판정 {'같음' if run['verdict_same'] else '다름'} → 갱신 팀 정책 {cur} → {new} ({why})")
    if not run["verdict_same"]:
        print("판정이 달라 이 종목은 네 명 판정으로 바꿔 올릴 것(SAYO.md 품질 관리 3).")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    cmd = args[0]
    if cmd == "prep":
        opt = lambda k: next((a.split("=", 1)[1] for a in sys.argv if a.startswith(f"--{k}=")), None)
        prep(args[1], args[2] if len(args) > 2 else "/tmp/sayo", full="--full" in sys.argv, panel4="--panel4" in sys.argv,
             deliver=opt("deliver"), reason=opt("reason"), light="--light" in sys.argv, council="--council" in sys.argv)
    elif cmd == "write":
        write(args[1], args[2] if len(args) > 2 else "/tmp/sayo", force="--force" in sys.argv)
    elif cmd == "escalate":
        escalate(args[1], args[2] if len(args) > 2 else "/tmp/sayo")
    elif cmd == "flags":
        flags()
    elif cmd == "grade":
        grade(args[1] if len(args) > 1 else None)
    elif cmd == "daily":
        promote(); flags(); grade(args[1] if len(args) > 1 else None)
    elif cmd == "promote":
        promote()
    elif cmd == "urgent-check":
        sys.exit(urgent_check(args[1], args[2] if len(args) > 2 else "", args[3] if len(args) > 3 else "/tmp/sayo"))
    elif cmd == "urgent-judge":
        sys.exit(urgent_judge(args[1], args[2] == "pass", args[3] if len(args) > 3 else "", args[4] if len(args) > 4 else "/tmp/sayo"))
    elif cmd == "audit":
        audit_pick() if args[1] == "pick" else audit_record(args[2])
    elif cmd == "backfill":
        backfill()
    else:
        print(__doc__); sys.exit(1)
