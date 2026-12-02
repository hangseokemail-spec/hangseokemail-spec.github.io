"""토스증권 자료로 야후 시세를 교차 확인·보충한다(두 번째 원천 — 첫 달, core/toss/README.md 3절).
토스에 직접 가지 않고 서버 수집기가 받아 둔 파일만 읽는다(core/toss/read.py). 파일이 없거나 묵었으면 아무것도 안 한다.

- daily(시세 폴더, 종목들, 야후 실패 종목): 같은 거래일 종가가 0.5% 넘게 다르면 기록, 야후가 실패한 종목은 토스 일봉으로 빈 날만 채움
- kis_watch(종목들): 한국투자증권 신고가·신저가·거래량 급증·매수 체결강도 중 Picker 종목 이름만 data/kis_watch.json(관찰 표시, 판정엔 안 씀)
- live(야후 결과 dict, 종목들): 야후가 값을 못 준 종목만 토스 장중 값으로 채움
기록: chart/db/log/toss_check.jsonl(매일 갱신 한 실행 한 줄, 최근 90줄 — 장중은 출력만) — 계산 결과(차이 %)와 채운 종목 이름만, 토스 원자료 값은 남기지 않는다.
판정 로직은 그대로다. 이 파일의 어떤 실패도 발행을 막지 않는다(모든 곳에서 예외를 삼킴).
"""
import os, sys, json, datetime as dt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
LOG = os.path.join(ROOT, "db", "log", "toss_check.jsonl")
TOL = 0.005   # 0.5%


def _reader():
    for base in (os.environ.get("RUNNER_HUB"), os.path.join(HERE, "..", "..")):
        p = os.path.join(base, "core", "toss") if base else None
        if p and os.path.exists(os.path.join(p, "read.py")):
            if p not in sys.path: sys.path.insert(0, p)
            try:
                import read as R
                return R
            except Exception:
                return None
    return None


def _log(entry):
    try:
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        lines = open(LOG).read().splitlines() if os.path.exists(LOG) else []
        lines = (lines + [json.dumps(entry, ensure_ascii=False, separators=(",", ":"))])[-90:]
        open(LOG, "w").write("\n".join(lines) + "\n")
    except Exception:
        pass


def _now():
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).strftime("%Y-%m-%d %H:%M KST")


def daily(px_dir, tickers, failed=()):
    """fetch.py 끝에서 부른다. 돌려주는 값: 기록한 dict(토스 자료가 없으면 None)."""
    try:
        R = _reader()
        doc = R.load("us_daily", max_age_h=20) if R else None
        if not doc: print("토스 교차 확인: 자료 없음 — 건너뜀"); return None
        bars_all = doc.get("data") or {}
        failed = {f[0] if isinstance(f, (list, tuple)) else f for f in failed}
        diffs, filled, n = [], [], 0
        for t in tickers:
            bars = bars_all.get(t)
            if not bars: continue
            path = os.path.join(px_dir, t.replace("^", "") + ".csv")
            if not os.path.exists(path): continue
            rows = open(path).read().splitlines()
            if len(rows) < 2: continue
            last = rows[-1].split(",")
            last_d = dt.datetime.fromtimestamp(int(last[0]), dt.timezone.utc).strftime("%Y-%m-%d")
            if t in failed:   # 야후 실패 → 토스 일봉으로 CSV에 없는 날만 붙임(오래된 날부터)
                add = []
                for b in sorted(bars, key=lambda b: b["d"]):
                    if b["d"] <= last_d: continue
                    try:
                        o, h, l, c = (float(b[k]) for k in ("o", "h", "l", "c")); v = int(float(b.get("v") or 0))
                    except (TypeError, ValueError, KeyError):
                        continue
                    ts = int(dt.datetime.strptime(b["d"], "%Y-%m-%d").replace(tzinfo=dt.timezone.utc).timestamp())
                    add.append(f"{ts},{o},{h},{l},{c},{c},{v}")
                if add:
                    open(path, "a").write("\n".join(add) + "\n"); filled.append(t)
                continue
            same = next((b for b in bars if b.get("d") == last_d), None)
            if not same: continue
            try:
                y, s = float(last[5]), float(same["c"])   # 수정 종가끼리
            except (TypeError, ValueError, KeyError, IndexError):
                continue
            if not y or not s: continue
            n += 1
            pct = s / y - 1
            if abs(pct) > TOL: diffs.append({"t": t, "d": last_d, "pct": round(pct * 100, 2)})
        e = {"at": _now(), "kind": "daily", "toss_date": doc.get("date"), "compared": n, "over_0.5%": len(diffs),
             "diffs": diffs[:40], "filled_from_toss": filled}
        _log(e)
        print(f"토스 교차 확인: {n}종목 비교 · 0.5% 넘게 다름 {len(diffs)} · 토스로 채움 {len(filled)} {filled[:10]}")
        return e
    except Exception as ex:
        print("토스 교차 확인 건너뜀:", str(ex)[:80]); return None


def kis_watch(tickers):
    """한국투자증권 신고가·거래량 급증·매수 체결강도 → data/kis_watch.json(관찰 표시만 — 판정에 안 씀, PLAN.md 8-4 1단계).
    Picker 종목(tickers) 안에 든 것만 이름 목록으로 남기고 가격 등 원자료 값은 쓰지 않는다. 자료가 없으면 파일을 지워 화면이 옛 표시를 안 보이게."""
    out_p = os.path.join(ROOT, "data", "kis_watch.json")
    try:
        R = _reader()
        br = R.load("us_breadth", max_age_h=20, src="kis") if R else None
        fl = R.load("us_flow", max_age_h=20, src="kis") if R else None
        if not br and not fl:
            if os.path.exists(out_p): os.remove(out_p)
            print("한투 관찰 표시: 자료 없음 — 건너뜀"); return None
        uni = set(tickers)
        norm = lambda r: str(r.get("symb") or (r.get("rsym") or "")[4:]).upper().replace(".", "-").replace("/", "-")
        def pick(rows):
            seen = []
            for r in rows or []:
                t = norm(r)
                if t in uni and t not in seen: seen.append(t)
            return seen
        nh, nl, surge, power = [], [], [], []
        for ex, b in ((br or {}).get("data") or {}).get("by_exchange", {}).items():
            nh += pick((b.get("new_high") or {}).get("rows")); nl += pick((b.get("new_low") or {}).get("rows"))
        for ex, x in ((fl or {}).get("data") or {}).items():
            surge += pick(x.get("volume_surge")); power += pick(x.get("buy_power"))
        summ = ((br or {}).get("data") or {}).get("summary") or {}
        doc = {"at": _now(), "date": (br or fl or {}).get("date"), "source": "한국투자증권",
               "note": "한국투자증권 순위(거래소당 100개까지) 중 Picker 종목만. 관찰 표시일 뿐 판정에는 쓰지 않음.",
               "counts": {ex: {"new_high": v.get("new_high"), "new_low": v.get("new_low"), "capped": v.get("capped") or []} for ex, v in summ.items()},
               "new_high": sorted(set(nh)), "new_low": sorted(set(nl)), "volume_surge": sorted(set(surge)), "buy_power": sorted(set(power))}
        json.dump(doc, open(out_p, "w"), ensure_ascii=False, separators=(",", ":"))
        print(f"한투 관찰 표시: 신고가 {len(doc['new_high'])} · 신저가 {len(doc['new_low'])} · 거래량 급증 {len(doc['volume_surge'])} · 매수세 {len(doc['buy_power'])}")
        return doc
    except Exception as ex:
        print("한투 관찰 표시 건너뜀:", str(ex)[:80]); return None


def live(res, tickers):
    """live.py에서 부른다. 야후가 None인 종목만 토스 장중 값으로 채운 dict를 돌려준다(못 하면 res 그대로)."""
    try:
        miss = [t for t in tickers if not res.get(t)]
        if not miss: return res, []
        R = _reader()
        px = R.price_map("us_live", max_age_h=1) if R else {}
        try:   # 토스 웹소켓 실시간(3분 안)이 있으면 그 값이 먼저 — O-hq-토스실시간(서버 데몬 없으면 {} 그대로)
            px = dict(px or {}, **R.live_map(3)) if R else px
        except Exception:
            pass
        if not px: return res, []
        prev = R.close_map("us_daily", max_age_h=36) if R else {}
        now = int(dt.datetime.now(dt.timezone.utc).timestamp())
        got = []
        for t in miss:
            p = px.get(t)
            if not p: continue
            pc = (prev.get(t) or {}).get("c")
            res[t] = [round(p, 2), round((p / pc - 1) * 100, 2) if pc else None, now, 0]
            got.append(t)
        if got: print("토스 장중 값으로 채움:", " ".join(got))   # 장중 작업은 db/log를 올리지 않아 출력만
        return res, got
    except Exception:
        return res, []
