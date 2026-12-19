#!/usr/bin/env python3
"""가족 얼굴 맞추기(서버 안에서만, 밖으로 아무것도 보내지 않음).

  (실행)  구글 포토에서 한 사람 이름만 붙고 얼굴이 하나만 보이는 사진으로 기준 얼굴을 만든다 → out/faces_ref.npz
          만든 뒤 기준에 안 쓴 사진으로 맞힘 비율을 센다(숫자만 출력)
- 얼굴 찾기 YuNet, 얼굴 특징 SFace(OpenCV). 모델은 /srv/album/models.
- 아이 얼굴은 해마다 바뀌므로 해마다 기준 얼굴을 따로 고르고(연도별 최대 PER_YEAR), 기준마다 찍은 때(t)를 같이 둔다.
- 맞출 때 사진 찍은 때(t)를 주면 그 무렵 기준만 쓴다: 아이 ±1.5년, 어른 ±4년(가족 12/19 — 학생과 우리 아이를 나이로 가른다).
  그 무렵 기준이 없으면(아이가 태어나기 전 등) 그 사람은 아예 후보가 아니다.
"""
import os, sys, json, random
import numpy as np, cv2

ROOT = os.environ.get("ALBUM_ROOT", "/srv/album")
OUT = os.path.join(ROOT, "out")
MD = os.path.join(ROOT, "models")
WHO = ["kid1", "kid2", "mom", "dad"]
THR = 0.363  # SFace 코사인 기준(OpenCV 권장값)
_det = _rec = None


def models():
    global _det, _rec
    if _det is None:
        yn = [f for f in os.listdir(MD) if "yunet" in f.lower()][0]
        sf = [f for f in os.listdir(MD) if "sface" in f.lower()][0]
        _det = cv2.FaceDetectorYN.create(os.path.join(MD, yn), "", (320, 320), 0.8, 0.3, 50)
        _rec = cv2.FaceRecognizerSF.create(os.path.join(MD, sf), "")
    return _det, _rec


def faces(img, minw=40):
    """BGR 그림 → [(특징 128, 얼굴 너비)]"""
    det, rec = models()
    h, w = img.shape[:2]
    s = min(1.0, 1280 / max(h, w))
    if s < 1:
        img = cv2.resize(img, (int(w * s), int(h * s)))
        h, w = img.shape[:2]
    det.setInputSize((w, h))
    _, fs = det.detect(img)
    res = []
    for f in (fs if fs is not None else []):
        if f[2] < minw:
            continue
        al = rec.alignCrop(img, f)
        v = rec.feature(al).flatten().astype(np.float32)
        res.append((v / (np.linalg.norm(v) + 1e-9), float(f[2])))
    return res


class Ref:
    def __init__(self, p=os.path.join(OUT, "faces_ref.npz")):
        z = np.load(p)
        self.V, self.P = z["V"], z["P"]
        self.T = z["T"] if "T" in z.files else None

    def who(self, v, t=None):
        """한 얼굴 → (사람, 점수) 또는 (None, 점수). 사람마다 가장 닮은 기준 5개 평균.
        t(유닉스 초)를 주면 그 무렵 기준만 비교한다(아이 ±1.5년, 어른 ±4년)."""
        sims = self.V @ v
        best, bs, second = None, -1, -1
        for i, w in enumerate(WHO):
            m = self.P == i
            if t and self.T is not None:
                win = (1.5 if i < 2 else 4) * 365 * 86400
                m = m & (np.abs(self.T - t) <= win)
            s = sims[m]
            if len(s) < 3:
                continue
            sc = float(np.sort(s)[-5:].mean())
            if sc > bs:
                best, bs, second = w, sc, bs
            elif sc > second:
                second = sc
        if bs >= THR and bs - second >= 0.04:
            return best, bs
        return None, bs

    def people(self, img, t=None):
        out = {}
        for v, _ in faces(img):
            w, s = self.who(v, t)
            if w:
                out[w] = max(out.get(w, 0), s)
        return out


def cand():
    recs = [json.loads(l) for l in open(os.path.join(OUT, "index.jsonl"))]
    by = {w: [] for w in WHO}
    for r in recs:
        if len(r["who"]) == 1 and not r["video"] and not r.get("thumb_err") and r.get("by") != "scan":  # 기준은 구글 이름표 사진만
            by[r["who"][0]].append(r)
    for w in by:
        by[w].sort(key=lambda r: -r["t"])
    return by


PER_YEAR = 40


def build_ref(C, per=PER_YEAR):
    """연도마다 per장까지(한 해에 몰리지 않게) — 아이는 해마다 얼굴이 달라서."""
    import datetime, collections
    V, P, T, n, used = [], [], [], {}, set()
    for i, w in enumerate(WHO):
        k = 0
        yk = collections.Counter()
        for r in C[w]:
            y = datetime.datetime.fromtimestamp(r["t"]).year
            if yk[y] >= per:
                continue
            img = cv2.imread(os.path.join(OUT, "thumbs", r["id"] + ".webp"))
            if img is None:
                continue
            fs = faces(img, minw=48)
            if len(fs) != 1:
                continue
            V.append(fs[0][0]); P.append(i); T.append(r["t"]); k += 1; yk[y] += 1; used.add(r["id"])
        n[w] = k
    np.savez(os.path.join(OUT, "faces_ref.npz"), V=np.array(V), P=np.array(P), T=np.array(T))
    return n, used


def test(C, used, k=60):
    """기준에 안 쓴(더 오래된) 사진으로 맞혀 본다."""
    ref = Ref()
    ok = wrong = miss = 0
    for w in WHO:
        pool = [r for r in C[w] if r["id"] not in used]
        random.Random(1).shuffle(pool)
        for r in pool[:k]:
            img = cv2.imread(os.path.join(OUT, "thumbs", r["id"] + ".webp"))
            if img is None:
                continue
            fs = faces(img, minw=48)
            if len(fs) != 1:
                continue
            g, _ = ref.who(fs[0][0], r["t"])
            if g == w:
                ok += 1
            elif g is None:
                miss += 1
            else:
                wrong += 1
    return {"ok": ok, "wrong": wrong, "miss": miss}


if __name__ == "__main__":
    C = cand()
    n, used = build_ref(C)
    print(json.dumps({"ref": n, "test": test(C, used)}))
