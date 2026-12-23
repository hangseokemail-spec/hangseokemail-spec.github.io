"""Claude API 공용 실행기 — Seok's Picker의 '바로 다시 판정'·자동 갱신·주간 판정이 함께 쓴다(선생님 지시 2026-11-27).

- 키: 환경 변수 ANTHROPIC_API_KEY(GitHub 저장소 비밀값). 공개 저장소이니 키는 어디에도 쓰지 않는다.
- 설정: chart/db/api/config.json(화면 '설정' 창이 저장 — 담당별 모델·비용 줄이기·월 한도). 비밀값이 아니라 공개돼도 된다.
- 비용 기록: chart/db/api/runs/<YYYY-MM>/<시각>-<일>-<대상>-<달러>.json (실행 하나에 파일 하나 — 동시에 돌아도 충돌하지 않게).
  화면은 이 폴더 파일 이름만 읽어 이번 달 사용액을 더한다.
- 비용 줄이기:
  ① 프롬프트 캐시 — 같은 지시문·자료 묶음을 앞에 두고 cache_control을 붙여, 담당 셋이 같은 묶음을 읽을 때 두 번째부터 1/10~1/20 값
  ② 배치 처리(예약 작업만) — 값 절반, 대신 늦으면 몇 시간(대부분 1시간 안)
  ③ 월 한도 — 이번 달 사용액이 한도를 넘으면 새 일을 시작하지 않는다
"""
import os, sys, json, time, glob, re, random, datetime as dt, urllib.request, urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
API = os.environ.get("ANTHROPIC_BASE_URL", "https://api.anthropic.com").rstrip("/")
VER = "2023-06-01"
KST = dt.timezone(dt.timedelta(hours=9))

# 백만 토큰당 달러(2026-11 공식 가격표 기준. 페이블은 5.1 공개 가격 — 실제 청구는 콘솔이 정확). 배치는 모두 절반.
PRICES = {
    "claude-fable-5-2":  {"in": 10.0, "out": 50.0, "cw": 12.5,  "cr": 1.0},
    "claude-opus-5-6":   {"in": 4.0,  "out": 20.0, "cw": 5.0,   "cr": 0.2},
    "claude-opus-5-5":   {"in": 4.0,  "out": 20.0, "cw": 5.0,   "cr": 0.2},
    "claude-sonnet-5-6": {"in": 2.0,  "out": 10.0, "cw": 2.5,   "cr": 0.1},
    "claude-sonnet-5-5": {"in": 2.0,  "out": 10.0, "cw": 2.5,   "cr": 0.1},
    "claude-haiku-5-5":  {"in": 0.1,  "out": 0.5,  "cw": 0.125, "cr": 0.01},
}
NAMES = {"claude-fable-5-2": "페이블 5.2", "claude-opus-5-6": "오퍼스 5.6", "claude-opus-5-5": "오퍼스 5.5", "claude-sonnet-5-6": "소네트 5.6", "claude-sonnet-5-5": "소네트 5.5", "claude-haiku-5-5": "하이쿠 5.5"}

# 화면 설정이 없을 때의 기본값 = 지금까지 쓰던 구성(99안·주간 지침 그대로)
DEFAULT = {
    "models": {
        "sayo_tech": "claude-opus-5-6", "sayo_biz": "claude-opus-5-6", "sayo_macro": "claude-opus-5-6",
        "sayo_final": "claude-fable-5-2", "sayo_update": "claude-opus-5-6", "sayo_review": "claude-fable-5-2",
        "week_a": "claude-opus-5-6", "week_b": "claude-opus-5-6", "week_c": "claude-opus-5-6", "week_d": "claude-fable-5-2",
        "ask": "claude-sonnet-5-6",
        "sayo_urgent": "claude-opus-5-6",   # 긴급 재판정 2차 심사(11/28 선생님 결정: Opus 1명)
    },
    "thinking": True,          # 깊이 생각하기(판정 품질 — 하위 에이전트 방식과 맞춤)
    "cache": True,             # 프롬프트 캐시
    "batch_scheduled": True,   # 예약 작업(아침 자동 갱신·주간)은 배치로 절반 값
    "auto_sayo": True,         # 매일 갱신 뒤 재평가 표시 난 종목을 API로 다시 판정
    "auto_weekly": True,       # 토요일 주간 판정자 A·B·C·D를 API로
    "monthly_budget_usd": 60,  # 이번 달 사용액이 이것을 넘으면 새 일을 시작하지 않음(0이면 한도 없음)
    "daily_limit": {"four": 2, "one": 4, "seed": 6},   # four = 시총 50위 밖 넷의 토·일 하루 상한(50위 안은 한도 없음) · one = 아침 한 명+검토 하루 상한(11/29 결정, SAYO.md 6절)
}


def _roles():
    """허브 core/models/roles.json(모델 등급표, 12/1 O-hq-모델정책) — 새 모델 가격·옛 모델 자동 교체."""
    try:
        r = json.load(open(os.path.join(ROOT, "..", "core", "models", "roles.json"), encoding="utf-8"))
    except Exception:
        return {}
    for k, v in (r.get("prices") or {}).items():
        if isinstance(v, dict) and k not in PRICES:
            PRICES[k] = {x: float(v.get(x, 0)) for x in ("in", "out", "cw", "cr")}
    return r


def config():
    R = _roles()
    rep, tiers = R.get("replaced") or {}, R.get("tiers") or {}
    p = os.path.join(ROOT, "db", "api", "config.json")
    c = json.load(open(p)) if os.path.exists(p) else {}
    out = json.loads(json.dumps(DEFAULT))
    for k, v in c.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict): out[k].update(v)
        else: out[k] = v
    for k, m in list(out["models"].items()):
        if m in rep and (tiers.get(rep[m]) or {}).get("model"):   # 옛 모델 → 그 등급의 지금 모델
            m = out["models"][k] = tiers[rep[m]]["model"]
        if m not in PRICES: out["models"][k] = DEFAULT["models"].get(k, "claude-opus-5-6")
    return out


# 울트라 두 계정의 월 API 크레딧을 함께 쓴다(2026-12-08 석스님 "울트라 계정이 주는 클로드 api 활용" · "키는 2계정 모두 생성되어 있어").
# 서버 비밀값 ANTHROPIC_API_KEY(첫 키)·ANTHROPIC_API_KEY_B(둘째 키, 없어도 됨). 첫 키의 크레딧·한도가 다하면(400 credit·402·429) 둘째 키로 넘어간다.
KEY_NAMES = ("ANTHROPIC_API_KEY", "ANTHROPIC_API_KEY_B")
_KEY_I = [0]


def _keys():
    return [k for k in (os.environ.get(n, "").strip() for n in KEY_NAMES) if k]


def key():
    ks = _keys()
    if not ks:
        raise SystemExit("ANTHROPIC_API_KEY가 없어요 — 서버에서 sudo seoks-secret ANTHROPIC_API_KEY 로 넣어 주세요.")
    return ks[min(_KEY_I[0], len(ks) - 1)]


def _next_key(err):
    """크레딧·한도 오류면 다음 키로 넘기고 True. 다른 오류나 남은 키가 없으면 False."""
    code = getattr(err, "code", None)
    try:
        raw = err.read() if hasattr(err, "read") else b""
        err.read = lambda *a, _r=raw: _r      # 부른 쪽이 오류 글을 다시 읽을 수 있게
        body = raw.decode("utf-8", "replace").lower()
    except Exception:
        body = ""
    # 12/18: 콘솔 월 한도는 400 "You have reached your specified API usage limits" — credit·billing 글자가 없어 넘김을 못 해 report-lens가 5번 멈췄다
    credit = code == 402 or (code == 400 and ("credit" in body or "billing" in body or "usage limit" in body)) or (code == 429 and "spend" in body)
    if credit and _KEY_I[0] + 1 < len(_keys()):
        _KEY_I[0] += 1
        print(f"[claude_api] 키 {KEY_NAMES[_KEY_I[0] - 1]} 크레딧·한도 끝 — {KEY_NAMES[_KEY_I[0]]}로 넘어감", file=sys.stderr)
        return True
    return False


# ───────────────────────── 사용량·비용 ─────────────────────────
class Meter:
    """한 실행(일 하나)의 호출별 토큰과 달러를 모은다."""
    def __init__(self, job, target=""):
        self.job, self.target, self.calls, self.notes = job, target, [], []
        self.started = dt.datetime.now(KST)

    def add(self, model, usage, label="", batch=False):
        P = PRICES.get(model, PRICES["claude-opus-5-6"])
        u = usage or {}
        i, o = u.get("input_tokens", 0) or 0, u.get("output_tokens", 0) or 0
        cw, cr = u.get("cache_creation_input_tokens", 0) or 0, u.get("cache_read_input_tokens", 0) or 0
        usd = (i * P["in"] + o * P["out"] + cw * P["cw"] + cr * P["cr"]) / 1e6 * (0.5 if batch else 1.0)
        self.calls.append({"label": label, "model": model, "batch": batch, "in": i, "out": o, "cache_write": cw, "cache_read": cr, "usd": round(usd, 4)})
        return usd

    @property
    def usd(self):
        return round(sum(c["usd"] for c in self.calls), 4)

    def save(self, note=""):
        if not self.calls: return None
        m = self.started.strftime("%Y-%m")
        d = os.path.join(ROOT, "db", "api", "runs", m); os.makedirs(d, exist_ok=True)
        tgt = re.sub(r"[^A-Za-z0-9-]", "", self.target)[:20] or "x"
        name = f"{self.started.strftime('%d%H%M%S')}-{self.job}-{tgt}-{self.usd:.3f}.json"
        tok = {k: sum(c[k] for c in self.calls) for k in ("in", "out", "cache_write", "cache_read")}
        # 칸 이름을 core/ops/README.md 측정 장부(runlog.py api)와 맞춤(11/28 O-picker-3): app·service·tokens_in·tokens_out·usd
        json.dump({"at": self.started.isoformat(timespec="seconds"), "app": "picker", "service": "claude_api", "job": self.job, "target": self.target,
                   "usd": self.usd, "tokens_in": tok["in"] + tok["cache_write"] + tok["cache_read"], "tokens_out": tok["out"], "tokens": tok,
                   "models": sorted({c["model"] for c in self.calls}), "note": note, **({"problems": self.notes} if self.notes else {}), "calls": self.calls}, open(os.path.join(d, name), "w"), ensure_ascii=False, indent=1)
        print(f"비용 기록: {name} (약 ${self.usd:.3f})")
        return name


def month_spent(month=None):
    month = month or dt.datetime.now(KST).strftime("%Y-%m")
    tot = 0.0
    for p in glob.glob(os.path.join(ROOT, "db", "api", "runs", month, "*.json")):
        mm = re.search(r"-(\d+\.\d+)\.json$", p)
        if mm: tot += float(mm.group(1))
    return round(tot, 3)


def budget_ok(expect_usd=0.0):
    lim = float(config().get("monthly_budget_usd") or 0)
    if lim <= 0: return True, ""
    spent = month_spent()
    if spent + expect_usd > lim:
        return False, f"이번 달 사용액 ${spent:.2f} + 이번 일 예상 ${expect_usd:.2f} > 월 한도 ${lim:.0f} — 설정 창에서 한도를 올리면 다시 돌아요"
    return True, ""


# ───────────────────────── 호출 ─────────────────────────
_THINK = {}   # 모델별로 받아 준 '생각하기' 방식(adaptive → enabled → 없음) 기억


def _budget(max_tokens, think_budget=None):
    """'enabled' 방식일 때의 생각 예산. think_budget이 있으면 그 값(답 칸이 넉넉하도록 max_tokens만 올린 호출이 예전 예산을 지키게 — 12/1)."""
    if not think_budget: return min(16000, max_tokens // 2)   # 예전 그대로
    return max(1024, min(think_budget, max_tokens // 2))


def _thinking_variants(model, max_tokens, think_budget=None):
    if not config().get("thinking", True): return [None]
    order = [{"type": "adaptive"}, {"type": "enabled", "budget_tokens": _budget(max_tokens, think_budget)}, None]
    if model in _THINK:
        kind = (_THINK[model] or {}).get("type")   # 방식만 기억(예산은 호출마다 다시 계산)
        i = next((n for n, o in enumerate(order) if (o or {}).get("type") == kind), 0)
        order = order[i:]
    return order


def _post(path, body, stream=False, timeout=900):
    while True:
        req = urllib.request.Request(API + path, data=json.dumps(body).encode(), method="POST", headers={
            "x-api-key": key(), "anthropic-version": VER, "content-type": "application/json"})
        try:
            return urllib.request.urlopen(req, timeout=timeout)
        except urllib.error.HTTPError as e:
            if not _next_key(e):
                raise


def _get(path, timeout=60):
    req = urllib.request.Request(API + path, headers={"x-api-key": key(), "anthropic-version": VER})
    return urllib.request.urlopen(req, timeout=timeout)


def _read_stream(resp):
    """SSE를 읽어 글과 사용량을 모은다(긴 답도 연결이 끊기지 않게 스트리밍)."""
    text, usage, stop = [], {}, None
    for raw in resp:
        line = raw.decode("utf-8", "replace").strip()
        if not line.startswith("data:"): continue
        try: ev = json.loads(line[5:].strip())
        except Exception: continue
        t = ev.get("type")
        if t == "message_start":
            usage.update((ev.get("message") or {}).get("usage") or {})
        elif t == "content_block_delta" and (ev.get("delta") or {}).get("type") == "text_delta":
            text.append(ev["delta"]["text"])
        elif t == "message_delta":
            usage.update({k: v for k, v in (ev.get("usage") or {}).items() if v is not None})
            stop = (ev.get("delta") or {}).get("stop_reason") or stop
        elif t == "error":
            raise RuntimeError("스트림 오류: " + json.dumps(ev.get("error"), ensure_ascii=False))
    return "".join(text), usage, stop


def build(model, system, blocks, max_tokens=16000, cache=None):
    """system: 문자열 목록(앞쪽이 공통 — 캐시), blocks: 사용자 글 목록. 캐시는 system 끝과 blocks 중 cache=True 표시까지."""
    cache = config().get("cache", True) if cache is None else cache
    try:      # 말투 기준(12/23 석스님, core/polish/plain.py) — 못 읽어도 판정은 그대로
        sys.path.insert(0, os.path.join(ROOT, "..", "core", "polish"))
        import plain
        if system and plain.wants(system):
            system = list(system)
            system[-1] = (system[-1] or "") + "\n\n" + plain.guide()
    except Exception:
        pass
    sys_b = [{"type": "text", "text": s} for s in system if s]
    if cache and sys_b: sys_b[-1]["cache_control"] = {"type": "ephemeral"}
    user = []
    for b in blocks:
        if isinstance(b, tuple):   # (글, 캐시 표시)
            x = {"type": "text", "text": b[0]}
            if cache and b[1]: x["cache_control"] = {"type": "ephemeral"}
            user.append(x)
        elif b:
            user.append({"type": "text", "text": b})
    return {"model": model, "max_tokens": max_tokens, "system": sys_b, "messages": [{"role": "user", "content": user}]}


def call(meter, label, model, system, blocks, max_tokens=16000, tries=6, think_budget=None):
    """바로 부르기(스트리밍). 답 글을 돌려준다. 과부하·한도는 기다렸다 다시, 생각하기 방식이 안 맞으면 다음 방식으로."""
    body = build(model, system, blocks, max_tokens)
    for th in _thinking_variants(model, max_tokens, think_budget):
        b = dict(body)
        if th: b["thinking"] = th
        b["stream"] = True
        for i in range(tries):
            try:
                with _post("/v1/messages", b, stream=True) as r:
                    text, usage, stop = _read_stream(r)
                _THINK[model] = th
                meter.add(model, usage, label)
                if stop == "max_tokens": print(f"  주의: {label} 답이 길이 한도에서 끊김")
                return text
            except urllib.error.HTTPError as e:
                msg = e.read().decode("utf-8", "replace")[:600]
                if e.code == 400 and "thinking" in msg.lower():
                    print(f"  {label}: 생각하기 방식 {th and th['type']} 안 됨 → 다음 방식"); break
                if e.code in (401, 403):
                    raise SystemExit(f"API 키가 거절됐어요({e.code}) — 설정 창에서 키를 다시 넣어 주세요. {msg[:200]}")
                if e.code in (429, 500, 502, 503, 529) and i < tries - 1:
                    w = min(120, 8 * 2 ** i) + random.random() * 3
                    print(f"  {label}: {e.code} — {w:.0f}초 뒤 다시"); time.sleep(w); continue
                raise RuntimeError(f"{label}: API 오류 {e.code} {msg}")
            except (urllib.error.URLError, TimeoutError, ConnectionError, RuntimeError) as e:
                if i < tries - 1:
                    print(f"  {label}: 연결 문제 {e} — 다시"); time.sleep(10 * (i + 1)); continue
                raise
    raise RuntimeError(f"{label}: 호출 실패")


# ───────────────────────── 배치(절반 값) ─────────────────────────
def batch(meter, items, poll=60, max_wait=5 * 3600):
    """items: [(custom_id, label, model, system, blocks, max_tokens[, think_budget])] → {custom_id: 글 또는 None}.
    실패한 것은 None(부르는 쪽이 바로 부르기로 다시)."""
    if not items: return {}
    reqs, labels, models, safe = [], {}, {}, {}
    th_ok = config().get("thinking", True)
    for n, it in enumerate(items):
        cid, label, model, system, blocks, mt = it[:6]
        b = build(model, system, blocks, mt)
        t = _THINK.get(model, {"type": "adaptive"}) if th_ok else None
        if t and t.get("type") == "enabled":
            t = {"type": "enabled", "budget_tokens": _budget(mt, it[6] if len(it) > 6 else None)}
        if t: b["thinking"] = t
        # 배치 custom_id는 영문·숫자·_·- 64자까지만 받는다 — 'AAPL:tech'의 쌍점 때문에 11/28~29 배치가 모두 400으로 거절돼
        # 바로 부르기(값 두 배)로 넘어갔다(O-hq-시세판정점검). 안전한 이름으로 보내고 돌아올 때 원래 이름으로 바꾼다.
        sid = f"r{n}-" + re.sub(r"[^A-Za-z0-9_-]", "_", cid)[:56]
        safe[sid] = cid
        reqs.append({"custom_id": sid, "params": b}); labels[cid] = label; models[cid] = model
    for i in range(5):
        try:
            with _post("/v1/messages/batches", {"requests": reqs}, timeout=300) as r:
                B = json.loads(r.read()); break
        except urllib.error.HTTPError as e:
            msg = e.read().decode("utf-8", "replace")[:400]
            if e.code in (429, 500, 502, 503, 529) and i < 4: time.sleep(30 * (i + 1)); continue
            print("배치를 못 만듦:", e.code, msg); meter.notes.append(f"배치 거절 {e.code}: {msg[:160]}"); return {cid: None for cid in labels}
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            if i < 4: time.sleep(30 * (i + 1)); continue
            print("배치를 못 만듦(연결):", e); meter.notes.append(f"배치 연결 실패: {str(e)[:160]}"); return {cid: None for cid in labels}
    else:
        meter.notes.append("배치 5번 다 막힘(429·5xx)"); return {cid: None for cid in labels}
    bid = B["id"]; t0 = time.time()
    print(f"배치 {bid} — {len(reqs)}건 보냄(값 절반, 끝날 때까지 {poll}초마다 확인)")
    while True:
        time.sleep(poll)
        try:
            with _get(f"/v1/messages/batches/{bid}") as r: B = json.loads(r.read())
        except Exception as e:
            print("  배치 확인 실패(다시):", e); continue
        if B.get("processing_status") == "ended": break
        if time.time() - t0 > max_wait:
            print("배치가 너무 오래 걸려 취소하고 바로 부르기로 바꿈")
            try: _post(f"/v1/messages/batches/{bid}/cancel", {}).read()
            except Exception: pass
            return {cid: None for cid in labels}
    out = {cid: None for cid in labels}
    with urllib.request.urlopen(urllib.request.Request(B["results_url"], headers={"x-api-key": key(), "anthropic-version": VER}), timeout=300) as r:
        for line in r:
            if not line.strip(): continue
            x = json.loads(line); cid = safe.get(x["custom_id"], x["custom_id"]); res = x.get("result") or {}
            if res.get("type") == "succeeded":
                msg = res["message"]
                meter.add(models[cid], msg.get("usage"), labels[cid], batch=True)
                out[cid] = "".join(c.get("text", "") for c in msg.get("content", []) if c.get("type") == "text")
            else:
                print(f"  배치 {labels[cid]}: {res.get('type')} {json.dumps(res.get('error'), ensure_ascii=False)[:200]}")
    print(f"배치 끝 — {sum(1 for v in out.values() if v)}/{len(out)}건 성공, {int(time.time() - t0)}초")
    return out


# ───────────────────────── 답에서 JSON 꺼내기 ─────────────────────────
def parse_json(text):
    """답 글에서 JSON 하나(객체 또는 배열)를 꺼낸다. 코드 울타리·앞뒤 설명이 있어도 된다."""
    if text is None: raise ValueError("답 없음")
    t = text.strip()
    m = re.search(r"```(?:json)?\s*(.*?)```", t, re.S)
    if m and m.group(1).strip()[:1] in "{[": t = m.group(1).strip()
    try:
        return json.loads(t)
    except Exception:
        pass
    starts = [i for i in (t.find("{"), t.find("[")) if i >= 0]
    if not starts: raise ValueError("JSON을 찾지 못함")
    s = min(starts); op = t[s]; cl = "}" if op == "{" else "]"
    depth, ins, escp = 0, False, False
    for j in range(s, len(t)):
        ch = t[j]
        if ins:
            if escp: escp = False
            elif ch == "\\": escp = True
            elif ch == '"': ins = False
            continue
        if ch == '"': ins = True
        elif ch == op: depth += 1
        elif ch == cl:
            depth -= 1
            if depth == 0: return json.loads(t[s:j + 1])
    raise ValueError("JSON이 끝나지 않음(답이 끊겼을 수 있음)")


def ok_key():
    """키가 있고 받아 주는지(작업을 시작하기 전에 한 번)."""
    try:
        with _get("/v1/models?limit=1") as r: r.read()
        return True, ""
    except urllib.error.HTTPError as e:
        return False, f"키 확인 실패 {e.code}"
    except SystemExit as e:
        return False, str(e)
    except Exception as e:
        return False, f"연결 실패 {e}"
