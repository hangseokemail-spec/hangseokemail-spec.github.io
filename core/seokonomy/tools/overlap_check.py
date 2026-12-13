#!/usr/bin/env python3
"""석코노미 호 ↔ 그 주 일간 브리프 판 겹침·새 사실 검사 — 잠금 검사(2026-12-13 재기획 final.md 결정 1, 표준 라이브러리만).

쓰는 법:
  python3 core/seokonomy/tools/overlap_check.py <issue.json> [<edition.json ...>] [--sat 토] [--write] [--json out.json] [--show N]
    판(edition)을 안 주면 그 주 브리프 판(core/brief/editions/ 토요일 앞 화~토, --sat 없으면 호의 date)을 스스로 찾는다.
    --write  깊이 사실·검증대 주장에 fresh(true/false)·seen('브리프 12/11에서')을 써 넣는다(호 파일을 고침).
  weekly.py(잠금 seokonomy-lock·검사 --pre)는 gate()를 부른다 — v2 호(v:2)에만.

무엇을 재나
  1) 문장 겹침 — 호의 칸마다 문장을 나누고, 그 주 브리프 모든 문장과 견준다.
     · 글자 3-gram 자카드(공백·문장부호 뺀 글자열) — 가장 비슷한 브리프 문장과의 값
     · 낱말 자카드 · 포함률(호 문장 3-gram 가운데 '가장 비슷한 브리프 문장'에 들어 있는 몫)
     판정: 3-gram·낱말 자카드 ≥0.5 → '겹침', 포함률 ≥0.6 → '고쳐 쓴 겹침'
  2) 새 글자 비율 · 3) 사건 겹침(이름·단위 붙은 숫자) — 표로만.
  4) 새 사실(fresh) — 깊이 사실·검증대 주장마다 '이름+숫자 쌍'(같은 문장 안 회사·지표 이름과 단위 숫자)을 뽑아,
     그 쌍이 그 주 브리프 한 문장 안에 함께 있으면 '브리프에서 본 것'(seen=그 판 날짜), 하나도 없으면 새 사실.
     쌍이 없는 글(숫자 없음)은 새 글자 비율 ≥0.6이면 새 사실로 본다.

잠금 기준(gate) — v2.1(2026-12-13 Astra 외부 검토 '적극 반영', final.md 맨 위 ★ v2.1 절 '새로움 기준' 줄):
  새로움은 깊이 `depth.novelty` 다섯 물음(편집장 몫, weekly.py가 검사)으로 잰다. 이 파일의 재기는 모두 **보조 검사(경고)**다.
  · 문장 겹침 호 전체 > 10% · 탭 하나 > 20%       → 경고(warn) — OVERLAP_BLOCK=True면 옛 v2대로 막음/탭 빠짐
  · 깊이 새 사실 < 3개 · 검증대 새 증거 < 절반   → 경고(옛 '이름+숫자 쌍 3/4' 잠금은 폐기)
  · 다음 대장 후보 업종 이름이 브리프 본문에 3번 이상 → 경고(카드는 next_scan 카드 규칙 그대로 — 같은 입력 = 같은 결과)
  · 그 주 브리프 판 없음                          → 경고(잴 수 없음)
  막는 것(block)은 금지 칸뿐: 예측시장 odds·이야기 지도 threads·보는 눈 eye 키, next.cands에 세 축 업종.
  공부는 다음 대장 안 상세 읽기 `next.study`(탭 아님) — 겹침 표 이름도 'next.study'.
{{nK}} 숫자 꼬리표는 각 판의 nums 값(d)으로 풀어 견준다.
"""
import json
import re
import sys
from collections import OrderedDict

# 호 칸 이름(경로 앞머리 → 표 이름). 긴 앞머리가 먼저 맞는다.
SECTIONS = [
    # v2.1(12/20 2호부터) — 탭 다섯 = 경로 첫 낱말, 공부는 next.study(다음 대장 안 상세 읽기)
    ("week.changed", "week"), ("week.read", "week"), ("week.rethink", "week"),
    ("depth.q", "depth"), ("depth.calc", "depth"), ("depth.facts", "depth"), ("depth.chain", "depth"),
    ("depth.hyp", "depth"), ("depth.novelty", "depth"), ("depth.novelty.knew", None),   # '이미 알던 것'은 브리프와 겹치는 게 당연 — 재지 않음
    ("depth.link", "depth"), ("depth.see", "depth"), ("depth.contra", "depth"), ("depth.decides", "depth"),
    ("calls.frame", "calls"), ("calls.items", "calls"), ("calls.carry", "calls"), ("calls.tone", "calls"),
    ("port.axes", "port"), ("port.common", "port"), ("port.premises", "port"), ("port.market_vote", "port"),
    ("port.contra", "port"), ("port.review", "port"),
    ("next.cands", "next"), ("next.latent", "next"), ("next.estab", "next"), ("next.warn", "next"),
    ("next.link", "next"), ("next.study", "next.study"),   # next.log·card_rule·price_only는 코드 칸이라 재지 않음
    # v1(1호) — 칸 이름 그대로
    ("story.one", "story.one"), ("story.delta", "story.delta"), ("story.threads", "story.threads"), ("story.eye", "story.eye"),
    ("depth.indepth.chain", "depth.indepth.chain"), ("depth.indepth.contra", "depth.indepth.contra"),
    ("depth.indepth.decides", "depth.indepth.decides"), ("depth.indepth.means", "depth.indepth.means"),
    ("depth.indepth", "depth.indepth(본문)"), ("depth.calls", "depth.calls(검증대)"), ("depth.street", "depth.street"),
    ("depth.axes_table", "depth.axes_table"), ("depth.industry", "depth.industry"),
    ("verdict.axes", "verdict.axes"), ("verdict.contra", "verdict.contra"),
    ("next.watch", "next.watch"), ("next.sectors", "next.sectors"), ("next.preds", "next.preds"),
    ("summary", "summary"), ("headline", "headline"),
]
TAB_MAX, ALL_MAX, FRESH_MIN = 0.20, 0.10, 3
OVERLAP_BLOCK = False   # v2.1: 문장 겹침은 보조 검사(경고). True로 바꾸면 옛 v2(호 전체·깊이 막음, 탭 빠짐, 후보 빠짐)
TABS = ("week", "depth", "calls", "port", "next", "next.study")
AXIS_SECTORS = ("반도체", "소프트웨어", "사이버", "보안", "인터넷", "인터랙티브 미디어", "IT 서비스")   # 세 축 업종(next.cands 금지)
FORBID_KEYS = ("odds", "threads", "eye")
SKIP_KEYS = {"nums", "checks", "revisions", "url", "src", "tok", "id", "event_id",
             "kind", "ed", "area", "seat", "axis", "thread", "horizon", "confidence",
             "check", "move", "status", "layout", "state", "date", "when", "asof",
             "locked_at", "published_at", "v", "issue", "range", "t", "page", "u",
             "fresh", "seen", "sig", "code", "ref", "rule", "est", "weeks", "rank", "score", "picked_from", "tab", "verdict", "flag",
             "card_rule", "log", "entered", "due", "from", "missing"}   # v2.1 코드 칸·날짜
# 문장 겹침 판정에서 너무 짧은 문장(제목·라벨)은 뺀다
MIN_CHARS = 12

# 기본 이름 사전(티커·회사·기관). 호의 nums 라벨·검증대 이름은 실행 때 더한다.
BASE_NAMES = """
엔비디아 브로드컴 오라클 마이크론 델 마벨 크레도 메타 마이크로소프트 구글 알파벳 아마존 애플 테슬라
코어위브 네비우스 엔스케일 앤트로픽 오픈AI 삼성 삼성전자 SK하이닉스 하이닉스 TSMC 인텔 AMD 퀄컴
팔로알토 크라우드스트라이크 시스코 클라우드플레어 지스케일러 포티넷 어도비 세일즈포스 코스트코
GE버노바 버티브 슈퍼마이크로 콴타 위스트론 ASE GUC 알칩 에이스피드 모덱서스 피치 PIMCO 연준 FOMC
DS투자증권 신한 키움 유진 대신 iM증권 SK증권 JP모건 모간스탠리 골드만 하이일드 HBM 낸드 D램 RDIMM
양자내성암호 점도표 CPI 하이퍼스케일러 네오클라우드
""".split()

NUM_RE = re.compile(r"[+\-−]?\d[\d,]*(?:\.\d+)?\s?(?:%p|%|bp|억\s?달러|억달러|조\s?원|조원|억원|십억달러|달러|배|GW|kg)")
TICK_RE = re.compile(r"\b[A-Z]{2,5}\b")
TOKEN_RE = re.compile(r"\{\{(n\d+)\}\}")
SENT_SPLIT = re.compile(r"(?<=[.?!])\s+|\n+|(?<=다\.)|(?<=요\.)")
STRIP_RE = re.compile(r"[\s\W_]+", re.UNICODE)


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def resolve(text, nums):
    def rep(m):
        n = nums.get(m.group(1)) or {}
        return str(n.get("d") or n.get("v") or "")
    return TOKEN_RE.sub(rep, text)


def walk(o, path, out, nums):
    if isinstance(o, dict):
        for k, v in o.items():
            if k in SKIP_KEYS:
                continue
            walk(v, f"{path}.{k}" if path else k, out, nums)
    elif isinstance(o, list):
        for x in o:
            walk(x, path, out, nums)
    elif isinstance(o, str):
        s = o.strip()
        if s and not s.startswith("http"):
            out.append((path, resolve(s, nums)))


def section_of(path):
    best = None
    for pre, name in SECTIONS:
        if path == pre or path.startswith(pre + "."):
            if best is None or len(pre) > len(best[0]):
                best = (pre, name)
    return best[1] if best else None


def sentences(text):
    parts = [p.strip() for p in SENT_SPLIT.split(text) if p and p.strip()]
    return parts


def grams(s, n=3):
    t = STRIP_RE.sub("", s)
    return {t[i:i + n] for i in range(max(0, len(t) - n + 1))}


def words(s):
    return {w for w in re.findall(r"[0-9A-Za-z가-힣.%]+", s) if len(w) >= 2}


def jac(a, b):
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def entities(text, names):
    found = set()
    for nm in names:
        if nm and nm in text:
            found.add(nm)
    for m in TICK_RE.findall(text):
        found.add(m)
    return found


def _norm_num(v, unit):
    """숫자 사건 비교용: 부호·자릿수 쉼표·표기(소수 자리)를 떼고 (값 한 자리 반올림, 단위 갈래)."""
    try:
        x = abs(float(str(v).replace(",", "").replace("−", "-")))
    except ValueError:
        return None
    u = re.sub(r"\s", "", unit or "")
    u = {"%p": "%p", "bp": "%p"}.get(u, u)
    if unit and re.sub(r"\s", "", unit) == "bp":
        x = x / 100
    return f"{round(x, 1)}{u}"


def numbers(text):
    out = set()
    for m in NUM_RE.finditer(text):
        tok = re.sub(r"\s", "", m.group(0))
        mm = re.match(r"[+\-−]?([\d,]+(?:\.\d+)?)(.*)", tok)
        k = _norm_num(mm.group(1), mm.group(2)) if mm else None
        if k:
            out.add(k)
    return out




ROOT = __import__("os").path.abspath(__import__("os").path.join(__import__("os").path.dirname(__file__), "..", "..", ".."))


def week_editions(sat):
    """그 주 브리프 판(토요일 앞 화~토, 있는 것만) → [판 dict]."""
    import datetime as dt
    import os
    d = dt.date.fromisoformat(sat)
    out = []
    for k in range(4, -1, -1):   # 화(토-4) ~ 토
        p = os.path.join(ROOT, "core", "brief", "editions", f"{(d - dt.timedelta(days=k)).isoformat()}.json")
        if os.path.exists(p):
            try:
                out.append(load(p))
            except Exception:  # noqa: BLE001
                pass
    return out


def _brief(eds):
    braw = []
    for e in eds:
        tmp = []
        walk({k: e.get(k) for k in ("front", "brief", "gloss") if k in e}, "", tmp, e.get("nums", {}))
        braw += [(e.get("edition", "?"), t) for _, t in tmp]
    bsents = []
    for ed, t in braw:
        for s in sentences(t):
            if len(STRIP_RE.sub("", s)) >= MIN_CHARS:
                bsents.append((ed, s, grams(s), words(s)))
    return braw, bsents


def _names(issue):
    names = set(BASE_NAMES)
    for n in (issue.get("nums") or {}).values():
        lab = str(n.get("label") or "")
        if lab and len(lab) <= 12:
            names.add(lab)
    for it in ((((issue.get("depth") or {}).get("calls") or {}).get("items") or [])
               + (((issue.get("calls") or {}).get("items")) or [])):
        if isinstance(it, dict):
            names.add(it.get("t", "")); names.add(it.get("ko", ""))
    names.discard("")
    return names


def measure(issue, eds):
    """→ {'total':{sent,dup,para,rate}, 'sections':{sec:{...}}, 'examples':[...], 'b':(braw,bsents,grams,names)}"""
    raw = []
    walk({k: v for k, v in issue.items() if k not in ("nums", "checks", "revisions")}, "", raw, issue.get("nums", {}))
    braw, bsents = _brief(eds)
    bcorpus = set()
    for _, _, g, _ in bsents:
        bcorpus |= g
    btext = "\n".join(t for _, t in braw)
    names = _names(issue)
    b_ents, b_nums = entities(btext, names), numbers(btext)
    for e in eds:
        for n in (e.get("nums") or {}).values():
            k = _norm_num(n.get("v"), n.get("unit"))
            if k:
                b_nums.add(k)
    rows, examples = OrderedDict(), []
    for path, text in raw:
        sec = section_of(path)
        if not sec:
            continue
        r = rows.setdefault(sec, {"sent": 0, "dup": 0, "para": 0, "g_all": set(), "ents": set(), "nums": set()})
        r["g_all"] |= grams(text); r["ents"] |= entities(text, names); r["nums"] |= numbers(text)
        for s in sentences(text):
            if len(STRIP_RE.sub("", s)) < MIN_CHARS:
                continue
            g, w = grams(s), words(s)
            best = (0.0, 0.0, 0.0, None)
            for ed, bs, bg, bw in bsents:
                if not (g & bg):
                    continue
                jg, jw = jac(g, bg), jac(w, bw)
                cont = len(g & bg) / len(g) if g else 0.0
                if max(jg, jw, cont * 0.99) > max(best[0], best[1], best[2] * 0.99):
                    best = (jg, jw, cont, (ed, bs))
            r["sent"] += 1
            jg, jw, cont, hit = best
            if jg >= 0.5 or jw >= 0.5:
                r["dup"] += 1; examples.append((sec, "겹침", round(max(jg, jw), 2), s, hit))
            elif cont >= 0.6:
                r["para"] += 1; examples.append((sec, "고쳐씀", round(cont, 2), s, hit))
    tot = {"sent": 0, "dup": 0, "para": 0}
    out = OrderedDict()
    for sec, r in rows.items():
        if r["sent"] == 0 and not r["g_all"]:
            continue
        novel = 1 - (len(r["g_all"] & bcorpus) / len(r["g_all"])) if r["g_all"] else 0
        rate = (r["dup"] + r["para"]) / r["sent"] if r["sent"] else 0
        for k in tot:
            tot[k] += r[k]
        out[sec] = {"sent": r["sent"], "dup": r["dup"], "para": r["para"], "rate": round(rate, 3), "novel_chars": round(novel, 3),
                    "ents": sorted(r["ents"]), "ents_in_brief": sorted(r["ents"] & b_ents),
                    "nums": sorted(r["nums"]), "nums_in_brief": sorted(r["nums"] & b_nums)}
    tot["rate"] = round((tot["dup"] + tot["para"]) / tot["sent"], 3) if tot["sent"] else 0.0
    return {"total": tot, "sections": out, "examples": examples, "b": (braw, bsents, bcorpus, names)}


def _pairs(text, names):
    """같은 문장 안 (이름, 숫자) 쌍."""
    out = set()
    for s in sentences(text):
        ns = numbers(s)
        if not ns:
            continue
        for e in entities(s, names):
            for n in ns:
                out.add((e, n))
    return out


def _bpairs(braw, names):
    """브리프 쌍 → {쌍: 처음 나온 판}"""
    out = {}
    for ed, t in braw:
        for pr in _pairs(t, names):
            out.setdefault(pr, ed)
    return out


def freshness(text, nums, bp, bcorpus, names):
    """→ (fresh, seen) — seen은 '브리프 12/11에서' 꼴(새 사실이면 None)."""
    t = resolve(text or "", nums)
    prs = _pairs(t, names)
    if prs:
        hit = sorted({bp[p] for p in prs if p in bp})
        if hit:
            d = hit[0]
            return False, f"브리프 {int(d[5:7])}/{int(d[8:10])}에서" if re.match(r"\d{4}-\d{2}-\d{2}", str(d)) else "브리프에서"
        return True, None
    g = grams(t)
    nov = 1 - (len(g & bcorpus) / len(g)) if g else 0
    return (nov >= 0.6), (None if nov >= 0.6 else "브리프에서")


def _item_text(it):
    if isinstance(it, str):
        return it
    return " ".join(str(it.get(k) or "") for k in ("text", "said", "evidence", "check") if it.get(k))


def gate(issue, eds, write=False):
    """잠금 기준(결정 1). → {'ok','block':[...],'drop':{tab:why},'drop_cands':[...],'overlap':{...},'fresh':{...}}
    write=True면 issue(dict)의 depth.facts·calls.items에 fresh·seen을 써 넣는다(제자리)."""
    m = measure(issue, eds)
    braw, bsents, bcorpus, names = m["b"]
    bp = _bpairs(braw, names)
    nums = issue.get("nums") or {}
    block, drop, drop_c = [], OrderedDict(), []
    warn = []   # v2.1(12/13 Astra 🔴, 석스님 '적극 반영') — 겹침·새 사실·새 숫자 몫은 보조 검사(경고). 막는 것은 금지 칸뿐
    tot = m["total"]
    if not eds:
        (block if OVERLAP_BLOCK else warn).append("그 주 브리프 판 없음 — 겹침·새 사실을 잴 수 없음")
    if tot["rate"] > ALL_MAX:
        (block if OVERLAP_BLOCK else warn).append(f"문장 겹침 호 전체 {tot['rate']:.0%} > {ALL_MAX:.0%}(보조 — 겹친 문장은 우리 판단으로 다시 쓴다)")
    for sec, r in m["sections"].items():
        if r["sent"] >= 3 and r["rate"] > TAB_MAX and sec in TABS:
            if not OVERLAP_BLOCK:
                warn.append(f"문장 겹침 {sec} {r['rate']:.0%} > {TAB_MAX:.0%}(보조)")
            elif sec == "depth":
                block.append(f"깊이 문장 겹침 {r['rate']:.0%} > {TAB_MAX:.0%}(깊이가 막히면 호 전체 보류)")
            else:
                drop[sec] = f"문장 겹침 {r['rate']:.0%} > {TAB_MAX:.0%}"
    # 새 사실 — 깊이
    D = issue.get("depth") if isinstance(issue.get("depth"), dict) else {}
    facts = [f for f in (D.get("facts") or []) if isinstance(f, dict)]
    fd = 0
    for f in facts:
        fr, seen = freshness(_item_text(f), nums, bp, bcorpus, names)
        fd += fr
        if write:
            f["fresh"], f["seen"] = fr, seen
    if eds and len(facts) and fd < FRESH_MIN:
        warn.append(f"깊이 새 사실 {fd}/{len(facts)} < {FRESH_MIN}(보조 — 이름+숫자 쌍이 그 주 브리프에 이미 있음)")
    # 새 증거 — 검증대
    C = issue.get("calls") if isinstance(issue.get("calls"), dict) else {}
    items = [x for x in (C.get("items") or []) if isinstance(x, dict)]
    fc = 0
    for it in items:
        fr, seen = freshness(" ".join(str(it.get(k) or "") for k in ("evidence", "said")), nums, bp, bcorpus, names)
        fc += fr
        if write:
            it["fresh"], it["seen"] = fr, seen
    if eds and items and fc * 2 < len(items):
        warn.append(f"검증대 새 증거 {fc}/{len(items)} < 절반(보조)")
    # 다음 대장 — 브리프 본문에 업종 이름 3번 이상이면 그 후보 빠짐, 세 축 업종은 금지
    btext = "\n".join(t for _, t in braw)
    N = issue.get("next") if isinstance(issue.get("next"), dict) else {}
    for c in N.get("cands") or []:
        if not isinstance(c, dict):
            continue
        sec_name = str(c.get("sector") or "")
        if any(a in sec_name for a in AXIS_SECTORS):
            block.append(f"금지 칸: next.cands에 세 축 업종 '{sec_name}'")
            continue
        heads = [w.strip() for w in re.split(r"[·,/]+", sec_name) if len(w.strip()) >= 2]   # 띄어 쓴 이름(산업 복합기업)은 통째로 센다
        cnt = max([btext.count(w) for w in heads] or [0])
        if cnt > 2:
            if OVERLAP_BLOCK:
                drop_c.append({"sector": sec_name, "why": f"브리프 본문에 {cnt}번(2번 넘음)"})
            else:   # v2.1: 카드는 next_scan 카드 규칙이 정한다(재현) — 빼지 않고 알리기만
                warn.append(f"다음 대장 후보 '{sec_name}'이 그 주 브리프 본문에 {cnt}번(보조 — 브리프와 다른 각도로 쓴다)")
    # 금지 키
    def keys(o, path=""):
        if isinstance(o, dict):
            for k, v in o.items():
                yield (f"{path}.{k}" if path else k), k
                yield from keys(v, f"{path}.{k}" if path else k)
        elif isinstance(o, list):
            for v in o:
                yield from keys(v, path)
    if int(issue.get("v") or 1) >= 2:
        for pth, k in keys({kk: vv for kk, vv in issue.items() if kk not in ("nums", "checks")}):
            if k in FORBID_KEYS:
                block.append(f"금지 칸: {pth}(예측시장 줄·이야기 지도·보는 눈은 지면에서 뺌 — 내부 inner/)")
    worst = max(m["sections"].items(), key=lambda kv: kv[1]["rate"], default=(None, {"rate": 0}))
    res = {"ok": not block, "block": block, "drop": dict(drop), "drop_cands": drop_c, "warn": warn,
           "overlap": {"all": tot["rate"], "sentences": tot["sent"], "hit": tot["dup"] + tot["para"],
                       "worst": {"tab": worst[0], "share": worst[1]["rate"]},
                       "tabs": {k: v["rate"] for k, v in m["sections"].items()}},
           "fresh": {"depth": f"{fd}/{len(facts)}", "calls": f"{fc}/{len(items)}"},
           "editions": [e.get("edition") for e in eds]}
    return res


def apply(issue, res):
    """gate 결과대로 탭·후보를 뺀다(제자리 — v2.1 기본(OVERLAP_BLOCK=False)에선 뺄 것이 없음). 빠진 탭은 {'rest': '이번 호 쉼'} 한 줄.
    'next.study'처럼 점이 든 이름은 그 안 칸만(공부 상세 읽기만 쉼, 다음 대장 탭은 그대로)."""
    for tab, why in (res.get("drop") or {}).items():
        head, _, sub = tab.partition(".")
        if sub and isinstance(issue.get(head), dict):
            issue[head][sub] = {"rest": "이번 호 쉼"}
        else:
            issue[tab] = {"rest": "이번 호 쉼"}
    bad = {d["sector"] for d in res.get("drop_cands") or []}
    N = issue.get("next")
    if bad and isinstance(N, dict):
        N["cands"] = [c for c in N.get("cands") or [] if not (isinstance(c, dict) and c.get("sector") in bad)]
        if not N["cands"] and not N.get("none"):
            N["none"] = "이번 호 통과 후보 없음"
    return issue


def main(argv):
    args = list(argv[1:])
    jout, show, sat, write = None, 0, None, False
    for flag in ("--json", "--show", "--sat", "--max"):
        if flag in args:
            i = args.index(flag); v = args[i + 1]; del args[i:i + 2]
            if flag == "--json": jout = v
            elif flag == "--show": show = int(v)
            elif flag == "--sat": sat = v
    if "--write" in args:
        args.remove("--write"); write = True
    if not args:
        print(__doc__); return 2
    issue = load(args[0])
    eds = [load(p) for p in args[1:]] or week_editions(sat or issue.get("date") or "")
    m = measure(issue, eds)
    print("| 칸 | 문장 | 겹침 | 고쳐 쓴 겹침 | 겹침 비율 | 새 글자 비율 | 이름 브리프에도 | 숫자 브리프에도 |")
    print("|---|---:|---:|---:|---:|---:|---|---|")
    for sec, r in m["sections"].items():
        print(f"| {sec} | {r['sent']} | {r['dup']} | {r['para']} | {r['rate']:.0%} | {r['novel_chars']:.0%} | "
              f"{len(r['ents_in_brief'])}/{len(r['ents'])} | {len(r['nums_in_brief'])}/{len(r['nums'])} |")
    t = m["total"]
    print(f"| **전체** | {t['sent']} | {t['dup']} | {t['para']} | **{t['rate']:.0%}** | | | |")
    print(f"\n브리프 문장 {len(m['b'][1])}개({len(eds)}판: {', '.join(str(e.get('edition')) for e in eds)}) 대조.")
    if show:
        ex = sorted(m["examples"], key=lambda x: -x[2])
        print("\n겹친 문장 보기:")
        for sec, kind, sc, s, hit in ex[:show]:
            print(f"- [{sec}·{kind} {sc}] {s[:110]}\n    ↔ ({hit[0]}) {hit[1][:110]}")
    res = gate(issue, eds, write=write)
    print(f"\n잠금 기준: {'통과' if res['ok'] else '막힘'} · 새 사실 깊이 {res['fresh']['depth']} · 검증대 {res['fresh']['calls']}")
    for b in res["block"]:
        print("  ✗", b)
    for k, v in res["drop"].items():
        print(f"  − 탭 {k} 빠짐: {v}")
    for w in res.get("warn") or []:
        print("  ·", w)
    for d in res["drop_cands"]:
        print(f"  − 후보 {d['sector']} 빠짐: {d['why']}")
    if write:
        with open(args[0], "w", encoding="utf-8") as f:
            json.dump(issue, f, ensure_ascii=False, indent=1)
        print(f"fresh·seen 써 넣음 → {args[0]}")
    if jout:
        with open(jout, "w", encoding="utf-8") as f:
            json.dump({**{k: v for k, v in res.items()}, "sections": m["sections"],
                       "examples": [{"sec": a, "kind": b, "score": c, "issue": d, "brief_ed": e[0], "brief": e[1]}
                                    for a, b, c, d, e in m["examples"]]}, f, ensure_ascii=False, indent=1)
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
