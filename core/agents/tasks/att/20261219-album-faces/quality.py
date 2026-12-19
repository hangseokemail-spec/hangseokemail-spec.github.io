#!/usr/bin/env python3
"""사진 고르기 점수(서버 안에서만). 가족 12/19: "다 집어넣지 말고 어느 정도 골라야지", "손가락만 보이는 건 무슨 의미야".

  python3 quality.py [out폴더]      미리보기(out/thumbs/<id>.webp)마다 점수를 매겨 out/quality.json 에 쌓는다(이미 한 것은 건너뜀)

점수 q(0~100)와 함께 남기는 것: f 얼굴 수, fw 가장 큰 얼굴 너비 비율(%), cut 얼굴이 가장자리에 잘림, sh 선명도(0~20),
fx·fy 얼굴 가운데(0~100, 화면 자르기 기준), why 낮은 까닭.
- 스크린샷·캡처(이름, 또는 얼굴 없는 세로로 긴 png) → 0
- 얼굴이 하나도 안 보이면 15 안팎(손가락·바닥·흔들린 컷), 얼굴 맞추기로 더한(scan) 사진은 얼굴이 가족 넷(첫째·둘째·엄마·아빠) 중 하나로 맞춰지지 않으면 20 이하(구글이 이름 붙인 사진은 얼굴만 보이면 됨)
- 얼굴이 크고, 온전히 들어오고, 선명하고, 밝기가 알맞을수록 높다
GOOD(45) 이상만 추억·오늘의 한 장·위젯·영상에 쓴다. 지우지 않는다 — '모든 사진'에는 그대로 있다.
"""
import os, sys, json, re, math
import numpy as np, cv2

ROOT = os.environ.get("ALBUM_ROOT", "/srv/album")
GOOD = 45
SHOT = re.compile(r"스크린샷|screenshot|screen ?shot|캡처|screen_|KakaoTalk_Photo_.*캡", re.I)
_det = None
_ref = False


def ref():
    """가족 얼굴 기준(faces.py, out/faces_ref.npz). 없으면 None — 그때는 얼굴 유무만 본다."""
    global _ref
    if _ref is False:
        try:
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            import faces as F
            _ref = (F.Ref(), F.models()[1])
        except Exception:
            _ref = None
    return _ref


def det():
    global _det
    if _det is None:
        md = os.path.join(ROOT, "models")
        yn = [f for f in os.listdir(md) if "yunet" in f.lower()][0]
        _det = cv2.FaceDetectorYN.create(os.path.join(md, yn), "", (320, 320), 0.75, 0.3, 50)
    return _det


def judge(img, path="", video=False, tagged=False, t=None):
    h, w = img.shape[:2]
    name = os.path.basename(path or "")
    d = det()
    d.setInputSize((w, h))
    _, fs = d.detect(img)
    fs = [f for f in (fs if fs is not None else []) if f[2] >= max(16, w * 0.03)]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    mean = float(gray.mean())
    clip = float(((gray < 8) | (gray > 247)).mean())
    r = {"f": len(fs), "fw": 0, "cut": 0, "sh": 0, "fx": 50, "fy": 40, "why": ""}
    if SHOT.search(name) or (name.lower().endswith(".png") and not fs and max(h, w) / min(h, w) > 1.9):
        r.update(q=0, why="스크린샷")
        return r
    if fs:
        big = max(fs, key=lambda f: f[2] * f[3])
        x, y, fw, fh = map(float, big[:4])
        m = 0.01 * min(w, h)
        cut = x < m or y < m or x + fw > w - m or y + fh > h - m
        crop = gray[int(max(0, y)):int(min(h, y + fh)), int(max(0, x)):int(min(w, x + fw))]
        lap = cv2.Laplacian(crop, cv2.CV_64F).var() if crop.size > 64 else 0
        sh = max(0.0, min(20.0, (math.log10(lap + 1) - 1.0) / 1.4 * 20))
        ratio = fw / w
        q = 30 + min(26, ratio * 130) + min(6, 3 * (len(fs) - 1)) + 8 * float(big[14]) + sh
        if sh < 6:
            q -= 20  # 얼굴이 흐리면 아무리 커도 뺀다
        if cut:
            q = min(q - 20, 40)  # 얼굴 잘린 컷은 고르지 않는다
        R = None if tagged else ref()
        if R:  # 가족 12/19: 첫째·둘째·아내·가족 얼굴이 나온 사진만
            fam = set()
            for f in fs:
                if f[2] < 24:
                    continue
                v = R[1].feature(R[1].alignCrop(img, f)).flatten().astype(np.float32)
                who, sc = R[0].who(v / (np.linalg.norm(v) + 1e-9), t)  # 그 무렵(나이) 기준 얼굴만
                if who and sc >= 0.40:  # 앨범 고르기는 얼굴 맞추기 기본선(0.363)보다 엄하게 — 다른 집 아이를 넣지 않게
                    fam.add(who)
            r["fam"] = sorted(fam)
            r["fv"] = 2  # 12/19 연도별 기준으로 맞춤
            if not fam:
                q = min(q, 20)
                r["why"] = "가족 얼굴 아님"
        r.update(fw=round(ratio * 100), cut=int(cut), sh=round(sh), fx=round((x + fw / 2) / w * 100), fy=round((y + fh / 2) / h * 100))
        if r["why"]:
            pass
        elif cut:
            r["why"] = "얼굴 잘림"
        elif sh < 5:
            r["why"] = "흐림"
    else:
        lap = cv2.Laplacian(gray, cv2.CV_64F).var()
        sh = max(0.0, min(20.0, (math.log10(lap + 1) - 1.3) / 1.4 * 20))
        q = 8 + sh * 0.5
        r.update(sh=round(sh), why="얼굴 안 보임")
    if mean < 40 or mean > 225 or clip > 0.35:
        q -= 15
        r["why"] = r["why"] or "너무 어둡거나 밝음"
    r["q"] = int(max(0, min(100, round(q))))
    return r


def update(out):
    p = os.path.join(out, "quality.json")
    Q = json.load(open(p)) if os.path.exists(p) else {}
    recs = [json.loads(l) for l in open(os.path.join(out, "index.jsonl"))]
    n = 0
    for rec in recs:
        i = rec["id"]
        tagged = rec.get("by") != "scan"  # 구글이 가족 이름을 붙인 사진은 얼굴이 보이면 가족으로 믿는다(640px 미리보기 얼굴 맞추기는 작은 얼굴에 약함)
        if i in Q and not (tagged and Q[i].get("why") == "가족 얼굴 아님") \
                and not (not tagged and Q[i].get("fv") != 2 and Q[i].get("f", 0) > 0):  # 연도별 기준 전 점수는 다시(12/19)
            continue
        tp = os.path.join(out, "thumbs", i + ".webp")
        img = cv2.imread(tp) if os.path.exists(tp) else None
        if img is None:
            continue
        Q[i] = judge(img, rec.get("path") or rec.get("name") or "", rec.get("video"), tagged, rec.get("t"))
        n += 1
        if n % 500 == 0:
            json.dump(Q, open(p + ".tmp", "w"), ensure_ascii=False, separators=(",", ":"))
            os.replace(p + ".tmp", p)
    json.dump(Q, open(p + ".tmp", "w"), ensure_ascii=False, separators=(",", ":"))
    os.replace(p + ".tmp", p)
    return Q, n


KIDS_KO = {"첫째": "kid1", "둘째": "kid2"}


def family(rec, q, born=None):
    """가족 12/19: "우리 가족 사진이 아닌 건 다 빼" — 앨범·영상·위젯·여행 목록 모두 이 기준.
    돌려주는 것: 이 사진에 나온 가족 이름 목록(없으면 None = 앨범에서 뺌).
    - 구글이 가족 이름을 붙인 사진은 믿는다(얼굴 맞추기가 놓친 가족 사진을 살림).
    - 밤 훑기(scan) 사진은 얼굴 맞추기로 확인된 가족만.
    - 아이는 태어나기 전 사진에 나올 수 없다(2014년 학생 얼굴이 '첫째'로 맞춰진 일, 12/19).
    - 어른 한 명(엄마 또는 아빠)만 있고 얼굴이 3개 이상이면 학교·직장 단체 사진으로 보고 뺀다.
      평일 낮(8~18시) 어른 한 명 + 다른 얼굴 하나도 뺀다(가족은 교사 — 학생 사진 금지).
    - 밤 훑기 사진에 얼굴이 3개 이상인데 가족이 하나만 맞으면 뺀다."""
    import datetime
    if not q or q.get("why") == "스크린샷":
        return None
    scan = rec.get("by") == "scan"
    who = set(rec.get("who") or [])
    if scan:
        who &= set(q.get("fam") or [])
    t = rec.get("t") or 0
    for k, d in (born or {}).items():
        k = KIDS_KO.get(k, k)
        try:
            b0 = datetime.datetime.fromisoformat(str(d)[:10]).timestamp() - 30 * 86400
        except ValueError:
            continue
        if k in who and t < b0:
            who.discard(k)
    if not who:
        return None
    f = q.get("f", 0)
    adult1 = len(who) == 1 and who <= {"mom", "dad"}
    if adult1 and f >= 3:
        return None
    if adult1 and f == 2:
        d = datetime.datetime.fromtimestamp(t, datetime.timezone(datetime.timedelta(hours=9)))
        if d.weekday() < 5 and 8 <= d.hour < 18:
            return None
    if scan and f >= 3 and len(who) < 2:
        return None
    return sorted(who)


def load(out):
    p = os.path.join(out, "quality.json")
    return json.load(open(p)) if os.path.exists(p) else {}


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "out")
    Q, n = update(out)
    qs = [v["q"] for v in Q.values()]
    why = {}
    for v in Q.values():
        if v["q"] < GOOD:
            why[v["why"] or "점수 낮음"] = why.get(v["why"] or "점수 낮음", 0) + 1
    print(json.dumps({"new": n, "all": len(qs), "good": sum(q >= GOOD for q in qs), "low": why}, ensure_ascii=False))
