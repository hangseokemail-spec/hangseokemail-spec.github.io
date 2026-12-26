"""Picker 자동 차트 종목 — 석스님 보유·추천 종목과 ETF도 차트로 (O-picker-내종목차트, 12/11 20:13 석스님 직접 지시).

석스님: "차트도 내가 가진 종목이나 너가 추천한 애들은 차트 만들어줘 … etf도 마찬가지 … 사람들이 궁금해 할 수 있으니까"

공개 저장소라 '보유'가 드러나면 안 된다. 그래서
  - 보유 목록은 서버에서 비공개 장부(seoks-ledger wealth/db/holdings.json)로만 읽고, 어디에도 따로 적지 않는다.
  - 공개되는 것은 티커 한 목록뿐 — chart/db/watch_auto.json = {asof, tickers[]}(출처 칸 없이 알파벳 순).
  - 보유분은 반드시 '군중'과 섞는다: 추천 종목(자산관리사 판단 picks·대안·모델 포트, 추천 포트 명세 core/wealth/ports,
    ETF 속 보기 추천 ETF) + Active ETF 공통 보유 상위 30(core/etf/board.json common) + 주요 ETF 묶음(BASKET).
    군중이 MIN_CROWD보다 적으면 쓰지 않는다(보유가 드러나는 목록이 되지 않게).
  - 이미 Picker 범위(S&P 500 + 시총 상위 100 + 요청 watch.json)에 있는 종목은 넣지 않는다.
  - 쌓기만 한다(판 종목이 다음 날 목록에서 사라져 보유가 드러나지 않게) — Picker 범위에 들어간 종목만 뺀다.
  - 미국 상장만(티커 꼴 ^[A-Z][A-Z-]{0,5}$). 한국 종목 등은 건너뛰고 건너뛴 '수'만 출력(이름 없이).
장부를 못 읽으면 지난 파일을 그대로 둔다(보유분만 빠져 '이것만 남은 것이 보유'로 읽히지 않게).

사용: python3 watch_auto.py [--ledger <seoks-ledger 경로>] [--dry]
   (기본 장부 경로: $RUNNER_ROOT/repos/all/seoks-ledger@main — 서버 실행기 사본)
뒤에 universe.py --offline 이 이 목록을 universe.json에 auto:true로 합친다(TOP10·순위·시장 폭·채점에는 넣지 않음).
보유·비중을 출력·커밋 메시지·로그에 쓰지 않는다 — 이 코드는 수만 출력한다.
"""
import datetime as dt
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
HUB = os.environ.get("RUNNER_HUB") or os.path.abspath(os.path.join(ROOT, ".."))
OUT = os.path.join(ROOT, "db", "watch_auto.json")
TK = re.compile(r"^[A-Z][A-Z-]{0,5}$")
MIN_CROWD = 30          # 보유와 섞을 군중(추천·ETF 공통·ETF 묶음)의 최소 수
COMMON_N = 30           # Active ETF 공통 보유 상위 몇 개
# 주요 ETF 묶음(시장·섹터·채권·원자재·테마·배당·레버리지) — 누구나 궁금해할 만한 것
BASKET = ["SPY", "VOO", "VTI", "QQQ", "DIA", "IWM", "RSP", "SMH", "SOXX", "XLK", "XLF", "XLV", "XLE", "XLI", "XLY", "XLP",
          "XLU", "XLB", "XLC", "XLRE", "TLT", "IEF", "SHY", "HYG", "LQD", "GLD", "SLV", "USO", "IBIT", "ARKK", "SCHD",
          "VIG", "TQQQ", "SOXL", "EFA", "EEM"]
NOT_STOCK = {"USD", "KRW", "CASH", "ETF", "AI", "N-A",
             "KODEX", "TIGER", "KBSTAR", "KOSEF", "HANARO"}   # 국내 ETF 상표(12/24: 'KODEX 200' 같은 이름의 첫 낱말이 티커로 들어갔음)
KR_BRAND = NOT_STOCK | {"RISE", "ACE", "SOL", "PLUS", "KIWOOM", "TIME", "1Q", "WON"}   # 뒤에 이름이 이어질 때만 국내 ETF로 본다(혼자면 미국 티커일 수 있음)


def jload(p, default=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return default


def norm(t):
    t = str(t or "").strip().upper().replace(".", "-").replace("/", "-")
    return t


def us_only(ts):
    ok, skipped = set(), 0
    for t in ts:
        t = norm(t)
        if not t:
            continue
        if TK.match(t) and t not in NOT_STOCK:
            ok.add(t)
        else:
            skipped += 1
    return ok, skipped


def held(ledger):
    """장부 보유 티커(계좌 전부). 못 읽으면 None."""
    h = jload(os.path.join(ledger, "wealth", "db", "holdings.json"))
    if not isinstance(h, dict):
        return None
    accs = h.get("accounts") or {}
    accs = list(accs.values()) if isinstance(accs, dict) else accs
    out = []
    for a in accs:
        for x in (a or {}).get("holdings") or []:
            if isinstance(x, dict):
                out.append(x.get("ticker"))
    return out


def _from_port(p):
    out = []
    if not isinstance(p, dict):
        return out
    out.append(p.get("ticker"))
    w = p.get("weights")
    if isinstance(w, dict):
        out += list(w)
    for h in p.get("holdings") or []:
        if isinstance(h, dict):
            out.append(h.get("ticker"))
    for k in ("in", "add"):
        v = p.get(k) or []
        if isinstance(v, str):   # 12/24: 'in'이 글자 하나짜리 문자열이면 글자마다 티커로 읽혀 E·G·R 같은 가짜가 들어갔음
            v = [v]
        for z in v:
            if isinstance(z, dict):
                out.append(z.get("ticker") or z.get("key"))
            elif isinstance(z, str):
                w0 = z.split()
                if len(w0) > 1 and w0[0].upper() in KR_BRAND:
                    continue
                out.append(w0[0].split("(")[0] if w0 else z)
    return out


def recs(ledger):
    """추천 쪽: 장부 판단(계좌·모아보기마다 최신 한 장)의 picks·대안·모델 포트 + 공개 추천 포트 명세 + ETF 속 보기 추천 ETF."""
    out = []
    jd = os.path.join(ledger, "wealth", "judgments") if ledger else None
    if jd and os.path.isdir(jd):
        for acc in sorted(os.listdir(jd)):
            d = os.path.join(jd, acc)
            if not os.path.isdir(d):
                continue
            fs = sorted(f for f in os.listdir(d) if f.endswith(".json"))
            j = jload(os.path.join(d, fs[-1])) if fs else None
            if not isinstance(j, dict):
                continue
            for p in (j.get("picks") or []) + (j.get("alternatives") or []) + (j.get("model_ports") or []):
                out += _from_port(p)
    el = jload(os.path.join(ledger, "wealth", "etf_look.json"), {}) if ledger else {}
    if isinstance(el, dict):   # ETF 속 보기 표에 오른 ETF(보유·추천이 섞여 있어 군중 쪽이 아니라 '추천·보유' 쪽으로만 셈)
        for k in (el.get("etfs") or {}) if isinstance(el.get("etfs"), dict) else []:
            out.append(k)
    pd_ = os.path.join(HUB, "core", "wealth", "ports")
    if os.path.isdir(pd_):
        fs = sorted(f for f in os.listdir(pd_) if re.match(r"^\d{8}\.json$", f))
        spec = jload(os.path.join(pd_, fs[-1]), {}) if fs else {}
        for p in (spec or {}).get("ports") or []:
            out += _from_port(p)
    return out


def crowd():
    """공개 군중: Active ETF 공통 보유 상위 + 주요 ETF 묶음."""
    b = jload(os.path.join(HUB, "core", "etf", "board.json"), {}) or {}
    com = []
    for row in (b.get("common") or [])[:COMMON_N]:
        if isinstance(row, (list, tuple)) and row:
            com.append(row[0])
        elif isinstance(row, dict):
            com.append(row.get("t") or row.get("ticker"))
    return com + BASKET


def in_scope():
    """이미 Picker 범위인 종목(S&P 500·시총 상위 100·요청)."""
    u = jload(os.path.join(ROOT, "db", "universe.json"), {}) or {}
    s = {x["t"] for x in u.get("list") or [] if not x.get("auto")}
    w = jload(os.path.join(ROOT, "db", "watch.json"), {}) or {}
    return s | {norm(t) for t in w.get("tickers") or []}


def build(ledger, dry=False):
    H = held(ledger) if ledger and os.path.isdir(ledger) else None
    if H is None:
        print("watch_auto: 장부를 못 읽음 — 지난 목록 그대로 둠")
        return 0
    have = in_scope()
    h_ok, h_skip = us_only(H)
    r_ok, r_skip = us_only(recs(ledger))
    c_ok, _ = us_only(crowd())
    crowd_new = (r_ok | c_ok) - have
    if len(crowd_new) < MIN_CROWD:
        print(f"watch_auto: 섞을 군중이 {len(crowd_new)}개(< {MIN_CROWD}) — 쓰지 않음")
        return 1
    old = jload(OUT, {}) or {}
    # 한 번 오른 종목은 빼지 않는다(쌓기만) — 판 날 목록에서 사라지면 '그게 보유였다'로 읽힐 수 있어서. Picker 범위에 들어가면만 뺌
    tick = sorted((h_ok | r_ok | c_ok | set(old.get("tickers") or [])) - have)
    doc = {"asof": dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).strftime("%Y-%m-%d"), "tickers": tick}
    # 수만 출력(이름·출처 없이) — 보유 비공개
    print(f"watch_auto: {len(tick)}개(이미 Picker 범위 제외) · 미국 상장 아님 건너뜀 {h_skip + r_skip}개")
    if dry:
        return 0
    if old.get("tickers") == tick:
        print("watch_auto: 바뀐 것 없음")
        return 0
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=0)
        f.write("\n")
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    led = a[a.index("--ledger") + 1] if "--ledger" in a else os.path.join(os.environ.get("RUNNER_ROOT", "/srv/seoks"), "repos", "all", "seoks-ledger@main")
    sys.exit(build(os.path.abspath(led), dry="--dry" in a))
