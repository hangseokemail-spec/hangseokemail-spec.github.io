"""'이 기업 사요? 마요?' — 선생님 전용 자산관리사 판정(선생님 지시 2026-11-25).
기술적 분석(이 앱) + 기업 세부 분석(미국 초거대 기업 TOP100) + 매크로(증시 풍향계·현황판) + 석스 페이퍼(최근 호)를 한 묶음으로 만들고,
담당 셋(기술·기업·시장, 오퍼스)이 따로 판단한 뒤 자산관리사(페이블)가 최종 결론을 낸다. 절차는 chart/SAYO.md, 지시문은 chart/prompts/sayo.md.
판정은 채팅에서 요청할 때만 만든다("NVDA 사요?").

  python3 sayo.py prep <티커> [작업 폴더=/tmp/sayo]     → <작업 폴더>/<티커>/packet.json
  python3 sayo.py write <티커> [작업 폴더=/tmp/sayo]    → data/sayo/<티커>.json(이력, 최신이 앞) + data/sayo/index.json
     (작업 폴더에 opinion_tech.json · opinion_biz.json · opinion_macro.json · final.json 이 있어야 함)
"""
import os, sys, json, re, datetime as dt, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
SITE = "https://hangseokemail-spec.github.io"
UA = {"User-Agent": "Mozilla/5.0"}
ROLES = {"tech": "기술 담당", "biz": "기업 담당", "macro": "시장 담당"}
VERDICTS = ("사요", "기다려요", "마요")


def web(path, tries=3):
    for i in range(tries):
        try:
            return json.loads(urllib.request.urlopen(urllib.request.Request(SITE + path, headers=UA), timeout=40).read())
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
        except Exception:
            pass
    return None


def cut(x, n=600):
    s = x if isinstance(x, str) else json.dumps(x, ensure_ascii=False)
    return s if len(s) <= n else s[:n] + "…"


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
        "판정자 A·B·C·D(주간)": {"날짜": ai.get("date"), "최종": ai.get("final"), "의견": [{"판정자": j.get("judge"), "판정": j.get("verdict"), "확신도": j.get("confidence"),
                                                                            "요약": cut(j.get("summary") or j.get("headline") or "", 300)} for j in ai.get("judges", [])],
                              "의견 종합": cut((ai.get("d") or {}).get("review") or "", 500)} if ai else None,
        "매매 콜 기록": h,
    }


def biz_part(tk):
    top = web("/top100/data/top100.json") or {"rows": []}
    row = next((r for r in top["rows"] if r["t"] == tk), None)
    lab = {"mc": "시총(백만$)", "px": "주가", "r1d": "1일%", "r1w": "1주%", "r1m": "1개월%", "r3m": "3개월%", "ytd": "연초 이후%", "r1y": "1년%", "r3y": "3년%", "r5y": "5년%",
           "sg": "매출 성장%", "sq": "최근 분기 매출 성장%", "eg": "이익 성장%", "egt": "내년 EPS 성장%", "eps": "EPS", "pe": "P/E", "fpe": "선행 P/E", "ps": "P/S", "eve": "EV/EBITDA",
           "gm": "매출총이익률%", "om": "영업이익률%", "nm": "순이익률%", "roe": "ROE%", "roic": "ROIC%", "dy": "배당수익률%", "beta": "베타", "h52": "52주 고점 대비%",
           "tgt": "평균 목표가", "rec": "투자의견(1 강력매수~5 매도)"}
    out = {"TOP100 목록 기준": top.get("snap"), "기본 수치": {lab.get(k, k): v for k, v in (row or {}).items() if k in lab} if row else None}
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
    }


def news_part(tk, name):
    ix = web("/news/data/index.json") or {}
    eds = (ix.get("editions") or [])[:2]
    out = {"최근 호": [{"date": e["date"], "호": e.get("issue"), "리드": e.get("lead")} for e in eds], "이 종목 언급": [], "칼럼(편집장 시각)": None, "매크로": None}
    keys = [tk] + [k for k in re.split(r"[ ,.]+", name or "") if len(k) > 3][:1]
    for i, e in enumerate(eds):
        E = web(f"/news/data/editions/{e['date']}.json")
        if not E: continue
        if i == 0:
            out["칼럼(편집장 시각)"] = cut(E.get("column"), 1500)
            out["매크로"] = cut(E.get("macro"), 1500)
        for sec in ("hot", "company", "earnings", "picks", "social"):
            for it in (E.get(sec) or []) if isinstance(E.get(sec), list) else []:
                s = json.dumps(it, ensure_ascii=False)
                if tk in (it.get("tickers") or []) or any(k in s for k in keys):
                    out["이 종목 언급"].append({"date": e["date"], "칸": sec, "제목": it.get("title"), "요약": cut(it.get("summary") or it, 500)})
    out["이 종목 언급"] = out["이 종목 언급"][:6]
    return out


def prep(tk, work="/tmp/sayo"):
    tk = tk.upper().replace(".", "-")
    d = os.path.join(work, tk); os.makedirs(d, exist_ok=True)
    tech = tech_part(tk)
    name = None
    if tech:
        name = json.load(open(os.path.join(ROOT, "data", "t", f"{tk}.json")))["name"]
    pk = {"ticker": tk, "name": name, "made": dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).strftime("%Y-%m-%d %H:%M KST"),
          "기술적 분석(Seok's Chart)": tech or "없음 — 먼저 이 종목을 분석 대상에 넣고(engine) 다시 묶을 것",
          "기업 분석(미국 초거대 기업 TOP100)": biz_part(tk), "매크로(증시 풍향계·현황판)": macro_part(), "석스 페이퍼": news_part(tk, name)}
    json.dump(pk, open(os.path.join(d, "packet.json"), "w"), ensure_ascii=False, indent=1)
    print(os.path.join(d, "packet.json"), f"{os.path.getsize(os.path.join(d, 'packet.json')) // 1024}KB",
          "| 기술", bool(tech), "| 기업 상세", isinstance(pk["기업 분석(미국 초거대 기업 TOP100)"]["상세 분석"], dict),
          "| 풍향계", pk["매크로(증시 풍향계·현황판)"]["증시 풍향계"]["점수"], "| 신문 언급", len(pk["석스 페이퍼"]["이 종목 언급"]))
    return pk


def write(tk, work="/tmp/sayo"):
    tk = tk.upper().replace(".", "-")
    d = os.path.join(work, tk)
    pk = json.load(open(os.path.join(d, "packet.json")))
    F = json.load(open(os.path.join(d, "final.json")))
    assert F.get("verdict") in VERDICTS, F.get("verdict")
    panel = []
    for k, role in ROLES.items():
        p = os.path.join(d, f"opinion_{k}.json")
        if os.path.exists(p):
            o = json.load(open(p)); o["role"] = role; panel.append(o)
    tech = pk["기술적 분석(Seok's Chart)"] if isinstance(pk["기술적 분석(Seok's Chart)"], dict) else {}
    live = tech.get("지금 가격(지연)") or {}
    rec = {"date": dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).strftime("%Y-%m-%d"), "made": pk["made"],
           "price": live.get("price") or tech.get("종가"), "price_note": "지금 가격(15~30분 지연)" if live.get("price") else f"{tech.get('기준일')} 종가",
           "basis": {"chart": tech.get("기준일"), "wind": pk["매크로(증시 풍향계·현황판)"]["증시 풍향계"]["날짜"],
                     "paper": [e["date"] for e in pk["석스 페이퍼"]["최근 호"]][:1],
                     "top100": (pk["기업 분석(미국 초거대 기업 TOP100)"].get("상세 분석") or {}).get("보고서") if isinstance(pk["기업 분석(미국 초거대 기업 TOP100)"].get("상세 분석"), dict) else None},
           **F, "panel": panel}
    os.makedirs(os.path.join(ROOT, "data", "sayo"), exist_ok=True)
    p = os.path.join(ROOT, "data", "sayo", f"{tk}.json")
    old = json.load(open(p)) if os.path.exists(p) else {"ticker": tk, "name": pk.get("name"), "history": []}
    old["name"] = pk.get("name") or old.get("name")
    old["history"] = [rec] + [h for h in old["history"] if h.get("made") != rec["made"]]
    json.dump(old, open(p, "w"), ensure_ascii=False, indent=1)
    ip = os.path.join(ROOT, "data", "sayo", "index.json")
    ix = json.load(open(ip)) if os.path.exists(ip) else {"list": []}
    ix["list"] = [{"t": tk, "n": old["name"], "date": rec["date"], "verdict": rec["verdict"], "confidence": rec.get("confidence"),
                   "headline": rec.get("headline"), "price": rec["price"]}] + [x for x in ix["list"] if x["t"] != tk]
    ix["updated"] = rec["made"]
    json.dump(ix, open(ip, "w"), ensure_ascii=False, indent=1)
    print("기록:", p, rec["verdict"], rec.get("headline"))


if __name__ == "__main__":
    cmd, tk = sys.argv[1], sys.argv[2]
    work = sys.argv[3] if len(sys.argv) > 3 else "/tmp/sayo"
    (prep if cmd == "prep" else write)(tk, work)
