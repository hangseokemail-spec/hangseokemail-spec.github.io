#!/usr/bin/env python3
"""석코노미 호 ↔ 그 주 일간 브리프 판 겹침 검사 (표준 라이브러리만).

쓰는 법:
  python3 overlap_check.py <issue.json> <edition.json ...> [--max 0.15] [--json out.json] [--show N]

무엇을 재나
  1) 문장 겹침 — 호의 칸마다 문장을 나누고, 그 주 브리프 모든 문장과 견준다.
     · 글자 3-gram 자카드(공백·문장부호 뺀 글자열) — 가장 비슷한 브리프 문장과의 값
     · 낱말 자카드(공백으로 나눈 낱말, 끝 조사 한 글자 떼지 않음)
     · 포함률 — 호 문장 3-gram 가운데 '가장 비슷한 브리프 문장'에 들어 있는 몫
     판정: 3-gram 자카드 ≥0.5 또는 낱말 자카드 ≥0.5 → '겹침'(같은 문장을 다시 씀)
           포함률 ≥0.6 → '고쳐 쓴 겹침'(브리프 한 문장을 늘이거나 줄여 씀)
  2) 새 글자 비율 — 호 칸의 3-gram 가운데 그 주 브리프 어디에도 없는 몫(칸 단위).
  3) 사건 겹침 — 칸마다 '회사 이름·티커'와 '단위 붙은 숫자'를 뽑아 브리프에도 나오는 몫.
  {{nK}} 숫자 꼬리표는 각 판의 nums 값(d)으로 풀어 견준다(숫자 사건 비교용).

잠금 검사로 쓸 때: 전체 '겹침+고쳐 쓴 겹침' 문장 비율이 --max를 넘으면 끝 코드 1.
"""
import json
import re
import sys
from collections import OrderedDict

# 호 칸 이름(경로 앞머리 → 표 이름). 긴 앞머리가 먼저 맞는다.
SECTIONS = [
    ("summary", "summary(요약)"),
    ("headline", "headline"),
    ("story.one", "story.one"),
    ("story.delta", "story.delta"),
    ("story.threads", "story.threads"),
    ("story.eye", "story.eye"),
    ("depth.indepth.chain", "depth.indepth.chain"),
    ("depth.indepth.contra", "depth.indepth.contra"),
    ("depth.indepth.decides", "depth.indepth.decides"),
    ("depth.indepth.means", "depth.indepth.means"),
    ("depth.indepth", "depth.indepth(본문)"),
    ("depth.calls", "depth.calls(검증대)"),
    ("depth.street", "depth.street"),
    ("depth.axes_table", "depth.axes_table"),
    ("depth.industry", "depth.industry"),
    ("verdict.axes", "verdict.axes"),
    ("verdict.contra", "verdict.contra"),
    ("next.watch", "next.watch"),
    ("next.sectors", "next.sectors"),
    ("next.preds", "next.preds"),
    ("cards", "cards"),
]
SKIP_KEYS = {"nums", "checks", "revisions", "url", "src", "tok", "id", "event_id",
             "kind", "ed", "area", "seat", "axis", "thread", "horizon", "confidence",
             "check", "move", "status", "layout", "state", "date", "when", "asof",
             "locked_at", "published_at", "v", "issue", "range", "t", "page", "u"}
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


def main(argv):
    args = [a for a in argv[1:]]
    mx, jout, show = 0.15, None, 0
    if "--max" in args:
        i = args.index("--max"); mx = float(args[i + 1]); del args[i:i + 2]
    if "--json" in args:
        i = args.index("--json"); jout = args[i + 1]; del args[i:i + 2]
    if "--show" in args:
        i = args.index("--show"); show = int(args[i + 1]); del args[i:i + 2]
    if len(args) < 2:
        print(__doc__); return 2
    issue = load(args[0])
    eds = [load(p) for p in args[1:]]

    # 호 문장
    raw = []
    walk({k: v for k, v in issue.items() if k not in ("nums", "checks", "revisions")}, "", raw, issue.get("nums", {}))
    # 브리프 문장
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
    bcorpus_grams = set()
    for _, _, g, _ in bsents:
        bcorpus_grams |= g
    btext = "\n".join(t for _, t in braw)

    names = set(BASE_NAMES)
    for n in (issue.get("nums") or {}).values():
        lab = str(n.get("label") or "")
        if lab and len(lab) <= 12:
            names.add(lab)
    for it in (((issue.get("depth") or {}).get("calls") or {}).get("items") or []):
        names.add(it.get("t", "")); names.add(it.get("ko", ""))
    names.discard("")
    b_ents = entities(btext, names)
    b_nums = numbers(btext)
    for e in eds:  # 브리프 숫자 칸의 원값도 더한다(표기만 다른 같은 숫자를 잡으려고)
        for n in (e.get("nums") or {}).values():
            k = _norm_num(n.get("v"), n.get("unit"))
            if k:
                b_nums.add(k)

    rows = OrderedDict()
    examples = []
    for path, text in raw:
        sec = section_of(path)
        if not sec:
            continue
        r = rows.setdefault(sec, {"sent": 0, "dup": 0, "para": 0, "g_all": set(), "ents": set(), "nums": set()})
        r["g_all"] |= grams(text)
        r["ents"] |= entities(text, names)
        r["nums"] |= numbers(text)
        for s in sentences(text):
            if len(STRIP_RE.sub("", s)) < MIN_CHARS:
                continue
            g, w = grams(s), words(s)
            best = (0.0, 0.0, 0.0, None)
            for ed, bs, bg, bw in bsents:
                jg = jac(g, bg)
                if jg < 0.05 and not (g & bg):
                    continue
                jw = jac(w, bw)
                cont = len(g & bg) / len(g) if g else 0.0
                key = max(jg, jw, cont * 0.99)
                if key > max(best[0], best[1], best[2] * 0.99):
                    best = (jg, jw, cont, (ed, bs))
            r["sent"] += 1
            jg, jw, cont, hit = best
            if jg >= 0.5 or jw >= 0.5:
                r["dup"] += 1
                examples.append((sec, "겹침", round(max(jg, jw), 2), s, hit))
            elif cont >= 0.6:
                r["para"] += 1
                examples.append((sec, "고쳐씀", round(cont, 2), s, hit))

    tot = {"sent": 0, "dup": 0, "para": 0}
    out = []
    print("| 칸 | 문장 | 겹침(J≥0.5) | 고쳐 쓴 겹침(포함≥0.6) | 겹침 비율 | 새 글자 비율 | 사건(이름) 브리프에도 | 숫자 브리프에도 |")
    print("|---|---:|---:|---:|---:|---:|---|---|")
    for sec, r in rows.items():
        if r["sent"] == 0 and not r["g_all"]:
            continue
        novel = 1 - (len(r["g_all"] & bcorpus_grams) / len(r["g_all"])) if r["g_all"] else 0
        ent_in = r["ents"] & b_ents
        num_in = r["nums"] & b_nums
        rate = (r["dup"] + r["para"]) / r["sent"] if r["sent"] else 0
        for k in tot:
            tot[k] += r[k]
        print(f"| {sec} | {r['sent']} | {r['dup']} | {r['para']} | {rate:.0%} | {novel:.0%} | "
              f"{len(ent_in)}/{len(r['ents'])} | {len(num_in)}/{len(r['nums'])} |")
        out.append({"section": sec, "sent": r["sent"], "dup": r["dup"], "para": r["para"], "rate": round(rate, 3),
                    "novel_chars": round(novel, 3), "ents": sorted(r["ents"]), "ents_in_brief": sorted(ent_in),
                    "nums": sorted(r["nums"]), "nums_in_brief": sorted(num_in)})
    rate = (tot["dup"] + tot["para"]) / tot["sent"] if tot["sent"] else 0
    print(f"| **전체** | {tot['sent']} | {tot['dup']} | {tot['para']} | **{rate:.0%}** | | | |")
    print(f"\n브리프 문장 {len(bsents)}개({len(eds)}판) 대조. 기준: 글자3-gram·낱말 자카드 ≥0.5 = 겹침, 포함률 ≥0.6 = 고쳐 쓴 겹침, 문장 {MIN_CHARS}글자 미만 제외.")
    if show:
        examples.sort(key=lambda x: -x[2])
        print("\n겹친 문장 보기:")
        for sec, kind, sc, s, hit in examples[:show]:
            print(f"- [{sec}·{kind} {sc}] {s[:110]}\n    ↔ ({hit[0]}) {hit[1][:110]}")
    if jout:
        with open(jout, "w", encoding="utf-8") as f:
            json.dump({"total": {**tot, "rate": round(rate, 3)}, "sections": out,
                       "examples": [{"sec": a, "kind": b, "score": c, "issue": d, "brief_ed": e[0], "brief": e[1]}
                                    for a, b, c, d, e in examples]}, f, ensure_ascii=False, indent=1)
    # 4) 뼈대 겹침 — 호의 큰 생각(요약·한 줄·심층 질문·주장)이 브리프 판의 큰 생각(요약·한 줄·국면) 3-gram에 들어 있는 몫
    spine_i = " ".join(str(x) for x in [issue.get("summary"), issue.get("headline"),
                                        ((issue.get("depth") or {}).get("indepth") or {}).get("q"),
                                        ((issue.get("depth") or {}).get("indepth") or {}).get("claim")] if x)
    gi = grams(spine_i)
    print("\n뼈대 겹침(호 요약·한 줄·심층 질문·주장 ↔ 판 요약·한 줄·국면, 글자 3-gram 포함률):")
    allb = set()
    spine = []
    for e in eds:
        fr, br = e.get("front") or {}, e.get("brief") or {}
        t = " ".join(str(x) for x in [fr.get("summary"), (fr.get("meaning") or {}).get("line"),
                                      (fr.get("meaning") or {}).get("why"), (br.get("regime") or {}).get("name"),
                                      (br.get("regime") or {}).get("why")] if x)
        t = resolve(t, e.get("nums", {}))
        g = grams(t); allb |= g
        c = len(gi & g) / len(gi) if gi else 0
        spine.append({"ed": e.get("edition"), "contain": round(c, 3)})
        print(f"- {e.get('edition')}: {c:.0%}")
    c_all = len(gi & allb) / len(gi) if gi else 0
    print(f"- 다섯 판 합: {c_all:.0%}")
    if jout:
        d = json.load(open(jout, encoding="utf-8")); d["spine"] = {"per_edition": spine, "all": round(c_all, 3)}
        json.dump(d, open(jout, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if rate > mx:
        print(f"\n잠금 막음: 겹침 비율 {rate:.0%} > 허용 {mx:.0%}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
