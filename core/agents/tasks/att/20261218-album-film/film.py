#!/usr/bin/env python3
"""가족 추억 영상 — 테이크아웃 원본에서 사진을 골라 서버 안에서만 영상으로 만든다(외부 전송 없음).

쓰는 법:
  python3 film.py pick   <편> <out폴더> <zip폴더> <작업폴더>   사진 고르기 → 작업폴더/<편>/pick.json
  python3 film.py render <편> <out폴더> <zip폴더> <작업폴더> <음악.mp3> <결과.mp4>
편: december(해마다 12월의 우리) · grow-seoa · grow-seowoo(아이별 성장) · place(같은 자리 다른 해) · trip(가장 긴 여행 한 편)

- 고르기: 가족 얼굴 이름 붙은 사진만, png(대개 화면 캡처)·영상 제외, 같은 시각대(20분) 연사는 가장 큰 파일 1장,
  사람 수가 많고 파일이 큰(대개 더 선명한) 사진을 먼저.
- 그리기: 사진마다 천천히 확대·이동(켄 번즈, 소수점 단위로 움직여 떨림 없음), 세로 사진은 흐린 배경 위에,
  1초 겹쳐 사라지기, 따뜻한 색·가장자리 어둡게(필름 느낌), 한글 자막은 Noto Serif CJK.
- 원본은 zip에서 그때그때 읽고 1920px로 줄인 그림만 작업폴더에 둔다(위치·촬영 정보 없음).
"""
import sys, os, io, json, math, random, hashlib, zipfile, datetime, collections, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import takeout_index as ti  # noqa: E402
import make_site as ms  # noqa: E402

KST = datetime.timezone(datetime.timedelta(hours=9))
W, H, FPS = 1920, 1080, 30
NAME = {"seoa": "첫째", "seowoo": "둘째", "mom": "엄마", "dad": "아빠"}  # 공개본: 실제 이름은 서버에만
KIDS = ["seoa", "seowoo"]
FONT_SERIF = ["/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc", "/usr/share/fonts/opentype/noto/NotoSerifCJK-Light.ttc"]
FONT_SANS = ["/usr/share/fonts/opentype/noto/NotoSansCJK-Light.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"]


def dt(t):
    return datetime.datetime.fromtimestamp(t, KST)


# ───────────────────────── 고르기 ─────────────────────────
def candidates(out):
    metas, members = ti.load(out)
    mt = ti.match(members, metas)
    seen, res = set(), []
    for mb in members:
        m = mt.get(mb["p"])
        if not m or not m.get("t"):
            continue
        p = mb["p"].lower()
        if ti.VIDEO.search(p) or not p.endswith((".jpg", ".jpeg", ".heic")):
            continue
        if mb["size"] < int(os.environ.get("FILM_MINSIZE", 400_000)):  # 메신저로 받은 작은 사진·캡처 거름
            continue
        fam = sorted({ti.FAMILY[x] for x in m.get("people", []) if x in ti.FAMILY})
        if not fam:
            continue
        key = (mb["crc"], mb["size"])
        if key in seen:
            continue
        seen.add(key)
        res.append({"z": mb["z"], "p": mb["p"], "size": mb["size"], "t": m["t"], "lat": m["lat"], "lng": m["lng"], "who": fam})
    res.sort(key=lambda r: r["t"])
    return res


def burst_best(rs, gap=20 * 60):
    """같은 장면(20분 안) 연사는 사람 많고 큰 파일 1장만."""
    out, grp = [], []
    for r in rs:
        if grp and r["t"] - grp[-1]["t"] > gap:
            out.append(max(grp, key=score)); grp = []
        grp.append(r)
    if grp:
        out.append(max(grp, key=score))
    return out


def score(r):
    kids = sum(1 for w in r["who"] if w in KIDS)
    return kids * 2 + len(r["who"]) + math.log(r["size"]) * 0.8


def spread(rs, n):
    """시간 순서를 지키며 고르게 n장(각 구간에서 점수 높은 것)."""
    if len(rs) <= n:
        return rs
    step = len(rs) / n
    return [max(rs[int(i * step):int((i + 1) * step)] or [rs[int(i * step)]], key=score) for i in range(n)]


def load_born(out):
    p = os.path.join(out, "born.json")
    if not os.path.exists(p):
        return {}
    return {k: datetime.date.fromisoformat(v) for k, v in json.load(open(p)).items()}


def age_text(born, d):
    m = (d.year - born.year) * 12 + d.month - born.month - (d.day < born.day)
    if m < 0:
        return None
    if m < 1:
        return f"태어난 지 {(d - born).days}일"
    if m < 24:
        return f"{m}개월"
    y = m // 12
    return f"{y}살" if y >= 2 else f"{m}개월"


def place_of(r, shapes, home):
    if r["lat"] is None:
        return None
    if not (33 <= r["lat"] <= 38.7 and 124.5 <= r["lng"] <= 131):
        try:
            import reverse_geocoder
            g = reverse_geocoder.search([(r["lat"], r["lng"])], mode=1)[0]
            return (ms.CC.get(g["cc"], g["cc"]) + " " + (g.get("name") or "")).strip()
        except Exception:
            return "먼 곳"
    p = ms.korea_place(shapes, r["lat"], r["lng"])
    return None if (p is None or p == home) else short(p)


def short(p):
    a = p.split(" ")
    if a[0] in {"서울", "부산", "대구", "인천", "광주", "대전", "울산", "세종", "제주"}:
        return a[0]
    return a[-1]


def find_home(rs, shapes):
    cnt = collections.Counter()
    for r in rs[::7]:
        if r["lat"] is not None:
            cnt[(round(r["lat"], 2), round(r["lng"], 2))] += 1
    (la, lo), _ = cnt.most_common(1)[0]
    return ms.korea_place(shapes, la, lo), (la, lo)


def pick(kind, out):
    rs = candidates(out)
    born = load_born(out)
    shapes = ms.load_muni(os.path.join(HERE, "muni.json"))
    home, hc = find_home(rs, shapes)
    shots, cards = [], []

    def add_card(at, big, small=""):
        cards.append({"at": at, "big": big, "small": small})

    if kind == "december":
        by_year = collections.defaultdict(list)
        for r in rs:
            d = dt(r["t"])
            if d.month == 12:
                by_year[d.year].append(r)
        years = sorted(y for y in by_year if len(by_year[y]) >= 2)
        title = ("12월의 우리", f"{years[0]} — {years[-1]}")
        for y in years:
            sel = spread(burst_best(by_year[y]), 4)
            for i, r in enumerate(sel):
                d = dt(r["t"]).date()
                lines = []
                if i == 0:
                    ages = []
                    for k in KIDS:
                        if k in born:
                            a = age_text(born[k], d)
                            if a:
                                mon = (d.year - born[k].year) * 12 + d.month - born[k].month
                                ages.append(f"{NAME[k]} {a}" + (" · 첫 겨울" if mon < 12 else ""))
                    lines = [f"{y}년 12월", " · ".join(ages)]
                pl = place_of(r, shapes, home)
                shots.append({**r, "cap": lines, "place": pl})
        ending = ("그리고 올해도,", "12월의 우리")
    elif kind.startswith("grow-"):
        who = kind[5:]
        mine = [r for r in rs if who in r["who"] and len(r["who"]) <= 2]
        b = born.get(who)
        bins = collections.defaultdict(list)
        for r in burst_best(mine):
            d = dt(r["t"]).date()
            if not b or d < b:
                continue
            m = (d.year - b.year) * 12 + d.month - b.month
            bins[m // 3 if m < 24 else 8 + (m - 24) // 6].append(r)
        for k in sorted(bins):
            r = max(bins[k], key=lambda x: score(x) + (2 if x["who"] == [who] else 0))
            d = dt(r["t"]).date()
            shots.append({**r, "cap": [age_text(b, d) or "", f"{d.year}년 {d.month}월"], "place": place_of(r, shapes, home)})
        title = (f"{NAME[who]}가 자라는 동안", f"{b.year} — {datetime.date.today().year}" if b else "")
        ending = (f"{NAME[who]}야,", "고마워. 이렇게 자라 줘서")
    elif kind == "place":
        clus = collections.defaultdict(list)
        for r in burst_best(rs, 180):  # 장소 편은 3분 안 연사만 묶음(사진이 적어서)
            if r["lat"] is None or ms.km((r["lat"], r["lng"]), hc) < 15:
                continue
            clus[(round(r["lat"] * 50) / 50, round(r["lng"] * 50) / 50)].append(r)  # 약 2km 칸
        best = max(clus.values(), key=lambda v: (min(4, len({dt(r["t"]).year for r in v})), len(v)))
        pname = place_of(best[0], shapes, home) or "그곳"
        by_year = collections.defaultdict(list)
        for r in best:
            by_year[dt(r["t"]).year].append(r)
        per = max(3, min(8, math.ceil(26 / max(1, len(by_year)))))
        for y in sorted(by_year):
            for i, r in enumerate(spread(by_year[y], per)):
                shots.append({**r, "cap": [f"{y}년", ""] if i == 0 else [], "place": None})
        title = ("같은 자리, 다른 해", pname)
        ending = (f"다음에 {pname}에 가면,", "또 여기서 찍자")
    elif kind == "trip":
        days = collections.defaultdict(list)
        for r in burst_best(rs, 3 * 60):
            if r["lat"] is not None and ms.km((r["lat"], r["lng"]), hc) > 25:
                days[dt(r["t"]).date()].append(r)
        ds = sorted(days)
        trips, cur = [], []
        for d in ds:
            if cur and (d - cur[-1]).days > 1:
                trips.append(cur); cur = []
            cur.append(d)
        if cur:
            trips.append(cur)
        tr = max(trips, key=lambda t: sum(len(days[d]) for d in t) + 6 * len(t))  # 사진 많고 긴 여행
        allr = [r for d in tr for r in days[d]]
        sel = spread(allr, min(36, len(allr)))
        last_day = None
        for r in sel:
            d = dt(r["t"]).date()
            cap = [f"{(d - tr[0]).days + 1}일째", f"{d.month}월 {d.day}일"] if d != last_day else []
            last_day = d
            shots.append({**r, "cap": cap, "place": place_of(r, shapes, home)})
        pn = collections.Counter(s["place"] for s in shots if s["place"]).most_common(1)
        title = (pn[0][0] if pn else "그 여행", f"{tr[0].year}년 {tr[0].month}월")
        ending = ("또 가자,", "우리 넷이서")
    else:
        raise SystemExit("모르는 편: " + kind)
    return {"kind": kind, "title": title, "ending": ending, "shots": shots}


# ───────────────────────── 그리기 ─────────────────────────
def font(paths, size):
    from PIL import ImageFont
    for p in paths:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def load_photo(zdir, s, cache):
    from PIL import Image, ImageOps
    try:
        import pillow_heif
        pillow_heif.register_heif_opener()
    except Exception:
        pass
    os.makedirs(cache, exist_ok=True)
    cp = os.path.join(cache, hashlib.sha1((s["z"] + s["p"]).encode()).hexdigest()[:16] + ".jpg")
    if os.path.exists(cp):
        return Image.open(cp).convert("RGB")
    data = zipfile.ZipFile(os.path.join(zdir, s["z"])).read(s["p"])
    im = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
    im.thumbnail((2400, 2400), Image.LANCZOS)
    im.save(cp, "JPEG", quality=92)  # 촬영 정보 없이 저장
    return im


def doc_like(im):
    """문서·영수증·화면 캡처: 흰 바탕이 넓고 글자 같은 가는 선(경계)이 촘촘한 사진. 흰 벽 사진관 사진은 경계가 적어 남는다."""
    from PIL import ImageStat, ImageFilter, ImageOps
    t = ImageOps.autocontrast(im.convert("L").resize((200, 260)))
    edges = ImageStat.Stat(t.filter(ImageFilter.FIND_EDGES)).mean[0]
    white = sum(1 for v in t.tobytes() if v > 200) / (200 * 260)
    return white > 0.35 and edges > 28


def grade(im):
    """따뜻하고 조금 바랜 색 + 가장자리 어둡게."""
    from PIL import Image, ImageEnhance, ImageFilter
    im = ImageEnhance.Color(im).enhance(0.88)
    r, g, b = im.split()
    r = r.point(lambda v: min(255, int(v * 1.03 + 4)))
    b = b.point(lambda v: int(v * 0.94 + 6))
    im = Image.merge("RGB", (r, g, b))
    im = im.point(lambda v: int(14 + v * (236 / 255)))  # 검정을 살짝 띄움(바랜 필름)
    return im


_VIG = None


def vignette(size):
    global _VIG
    if _VIG is None or _VIG.size != size:
        from PIL import Image, ImageFilter, ImageDraw
        m = Image.new("L", size, 0)
        d = ImageDraw.Draw(m)
        w, h = size
        d.ellipse([-w * 0.15, -h * 0.25, w * 1.15, h * 1.25], fill=255)
        _VIG = m.filter(ImageFilter.GaussianBlur(h * 0.18))
    return _VIG


def compose(im):
    """1.12배 크기 화면(움직일 여유)으로 맞춘다. 세로·정사각은 흐린 배경 위에 가운데."""
    from PIL import Image, ImageFilter
    CW, CH = int(W * 1.12), int(H * 1.12)
    ar = im.width / im.height
    if ar >= 1.45:
        s = max(CW / im.width, CH / im.height)
        r = im.resize((math.ceil(im.width * s), math.ceil(im.height * s)), Image.LANCZOS)
        x, y = (r.width - CW) // 2, int((r.height - CH) * 0.35)
        c = r.crop((x, y, x + CW, y + CH))
    else:
        s = max(CW / im.width, CH / im.height)
        bg = im.resize((max(1, int(im.width * s / 8)), max(1, int(im.height * s / 8)))).filter(ImageFilter.GaussianBlur(6))
        bg = bg.resize((math.ceil(im.width * s), math.ceil(im.height * s)), Image.BILINEAR)
        x, y = (bg.width - CW) // 2, (bg.height - CH) // 2
        c = bg.crop((x, y, x + CW, y + CH)).point(lambda v: int(v * 0.55))
        fh = int(CH * 0.90)
        fg = im.resize((int(im.width * fh / im.height), fh), Image.LANCZOS)
        c.paste(fg, ((CW - fg.width) // 2, (CH - fh) // 2))
    c = grade(c)
    black = Image.new("RGB", c.size, (8, 6, 4))
    return Image.composite(c, black, vignette(c.size))


def kb_frame(c, u, mv):
    """u: 0→1. mv=(z0,z1,dx,dy) 확대 배율과 이동 방향. 소수점 아핀 변환으로 부드럽게."""
    from PIL import Image
    z0, z1, dx, dy = mv
    e = u * u * (3 - 2 * u) * 0.35 + u * 0.65  # 살짝 느긋하게 시작·끝
    z = z0 + (z1 - z0) * e
    sw, sh = W / z * (c.width / (W * 1.12)), H / z * (c.height / (H * 1.12))
    cx = c.width / 2 + dx * (c.width - sw) / 2 * (e * 2 - 1)
    cy = c.height / 2 + dy * (c.height - sh) / 2 * (e * 2 - 1)
    a = sw / W
    return c.transform((W, H), Image.AFFINE, (a, 0, cx - sw / 2, 0, a, cy - sh / 2), resample=Image.BILINEAR)


def text_layer(lines, place, kind="cap"):
    from PIL import Image, ImageDraw, ImageFilter
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    if kind == "title" or kind == "end":
        big, small = lines
        fb, fs = font(FONT_SERIF, 96), font(FONT_SANS, 40)
        bw = d.textlength(big, font=fb)
        d.text(((W - bw) / 2, H * 0.40), big, font=fb, fill=(250, 244, 232, 255))
        if small:
            sw = d.textlength(small, font=fs)
            d.text(((W - sw) / 2, H * 0.40 + 140), small, font=fs, fill=(235, 226, 210, 230))
    else:
        y = H - 150
        fb, fs = font(FONT_SERIF, 64), font(FONT_SANS, 42)
        big = lines[0] if lines else ""
        small = lines[1] if len(lines) > 1 else ""
        if place:
            small = (small + "  ·  " if small else "") + place
        if big:
            d.text((110, y - 70), big, font=fb, fill=(250, 244, 232, 255))
        if small:
            d.text((114, y + 14), small, font=fs, fill=(240, 232, 216, 235))
    sh = L.split()[3].filter(ImageFilter.GaussianBlur(7)).point(lambda v: min(255, int(v * 0.85)))
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    shadow.putalpha(sh)
    if kind == "cap":
        # 밝은 사진 위에서도 읽히게 아래쪽을 부드럽게 어둡게(왼쪽이 더 진하게)
        import numpy as np
        yy = np.clip((np.arange(H) - H * 0.55) / (H * 0.45), 0, 1) ** 1.5
        xx = 1 - 0.55 * np.arange(W) / W
        g = Image.fromarray((185 * yy[:, None] * xx[None, :]).astype("uint8"))
        shadow = Image.alpha_composite(Image.merge("RGBA", (Image.new("L", (W, H), 0),) * 3 + (g,)), shadow)
    return Image.alpha_composite(shadow, L)


def render(plan, zdir, work, music, dst, sec=3.6, xf=1.0):
    from PIL import Image
    rnd = random.Random(7)
    cache = os.path.join(work, "img")
    shots = []
    sk = os.path.join(work, plan["kind"], "skip.json")  # 사람이 보고 뺀 사진(얼굴 이름이 잘못 붙은 것 등)
    skip = set(json.load(open(sk))) if os.path.exists(sk) else set()
    for s in plan["shots"]:
        if s["p"] in skip:
            continue
        try:
            if doc_like(load_photo(zdir, s, cache)):
                print("문서·화면 사진 뺌", s["p"][-40:], flush=True)
                continue
        except Exception as e:
            print("못 읽음", str(e)[:60], flush=True)
            continue
        shots.append(s)
    cache = os.path.join(work, "img")
    cold = dict(shots[-1], cap=[], place=None)
    seq = [("shot", cold), ("title", None)] + [("shot", s) for s in shots] + [("end", None)]
    durs = [3.2, 4.5] + [sec + (0.8 if s.get("cap") else 0) for s in shots]
    durs[-1] += 1.6  # 마지막 사진은 더 오래
    durs += [6.5]
    tail = 1.5  # 끝 검은 화면
    total = sum(durs) - xf * (len(durs) - 1) + 1.5
    nfr = int(total * FPS)
    starts, t = [], 0.0
    for dd in durs:
        starts.append(t); t += dd - xf
    moves = []
    for i in range(len(seq)):
        z0, z1 = (1.0, 1.08) if rnd.random() < 0.6 else (1.08, 1.0)
        moves.append((z0, z1, rnd.choice([-1, -0.5, 0.5, 1]), rnd.choice([-0.4, 0, 0.4])))
    first_img = compose(load_photo(zdir, shots[0], cache))
    last_img = compose(load_photo(zdir, shots[-1], cache))
    from PIL import ImageFilter, ImageEnhance
    soft = lambda c: ImageEnhance.Brightness(c.filter(ImageFilter.GaussianBlur(14))).enhance(0.55)
    comp_cache = {}
    tl_cache = {}

    def get(i):
        if i not in comp_cache:
            kind, s = seq[i]
            if kind == "title":
                c, tl = soft(last_img), text_layer(plan["title"], None, "title")
            elif kind == "end":
                c, tl = soft(first_img), text_layer(plan["ending"], None, "end")  # 가장 오래된 사진으로 돌아감
            else:
                c = compose(load_photo(zdir, s, cache))
                tl = text_layer(s.get("cap") or [], s.get("place")) if (s.get("cap") or s.get("place")) else None
            if tl is not None:
                tl = (tl.convert("RGB"), tl.split()[3])
            comp_cache[i] = (c, tl)
            for k in list(comp_cache):
                if k < i - 1:
                    del comp_cache[k]
        return comp_cache[i]

    enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-stream_loop", "-1", "-i", music,
                            "-filter_complex", f"[1:a]afade=t=in:d=1.5,afade=t=out:st={max(0, total - 6.5):.2f}:d=5,loudnorm=I=-16:TP=-1.5[a]",
                            "-map", "0:v", "-map", "[a]", "-t", f"{total:.2f}",
                            "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
                            "-movflags", "+faststart", "-c:a", "aac", "-b:a", "192k", "-map_metadata", "-1", dst],
                           stdin=subprocess.PIPE)

    def frame_of(i, tt):
        c, tl = get(i)
        u = min(1, max(0, (tt - starts[i]) / durs[i]))
        f = kb_frame(c, u, moves[i])
        if tl is not None:
            # 자막: 0.6초 뒤 떠오르고 끝나기 1초 전 사라짐(투명도는 16단계로 미리 만들어 둠)
            a = min(1, max(0, (tt - starts[i] - 0.6) / 0.8)) * min(1, max(0, (starts[i] + durs[i] - 1.0 - tt) / 0.6))
            q = int(round(a * 16))
            if q > 0:
                key = (i, q)
                if key not in tl_cache:
                    rgb, al = tl[0], tl[1].point(lambda v: v * q // 16)
                    tl_cache[key] = (rgb, al)
                    for k in [k for k in tl_cache if k[0] < i - 1]:
                        del tl_cache[k]
                rgb, al = tl_cache[key]
                f = Image.composite(rgb, f, al)
        return f

    for n in range(nfr):
        tt = n / FPS
        idx = [i for i in range(len(seq)) if starts[i] <= tt < starts[i] + durs[i]]
        if not idx:
            f = Image.new("RGB", (W, H))
        elif len(idx) == 1:
            f = frame_of(idx[0], tt)
        else:
            a, b = idx[0], idx[-1]
            w = (tt - starts[b]) / xf
            w = w * w * (3 - 2 * w)
            f = Image.blend(frame_of(a, tt), frame_of(b, tt), w)
            if seq[b][0] == "shot" and seq[b][1].get("cap") and seq[b][1]["cap"][0]:
                f = Image.eval(f, (lambda k: (lambda v: int(v * k)))(1 - 0.55 * math.sin(math.pi * w)))
        if tt < 1.2:
            f = Image.blend(Image.new("RGB", (W, H)), f, tt / 1.2)
        if tt > total - 1.5 - 2.4:
            f = Image.blend(Image.new("RGB", (W, H)), f, max(0, (total - 1.5 - tt) / 2.4))
        enc.stdin.write(f.tobytes())
        if n % (FPS * 10) == 0:
            print(f"{tt:.0f}s / {total:.0f}s", flush=True)
    enc.stdin.close()
    enc.wait()
    print(json.dumps({"out": dst, "sec": round(total, 1), "shots": len(shots)}, ensure_ascii=False))


if __name__ == "__main__":
    cmd, kind, out, zdir, work = sys.argv[1:6]
    wd = os.path.join(work, kind)
    os.makedirs(wd, exist_ok=True)
    pp = os.path.join(wd, "pick.json")
    if cmd == "pick" or not os.path.exists(pp):
        plan = pick(kind, out)
        json.dump(plan, open(pp, "w"), ensure_ascii=False, indent=0)
        print(json.dumps({"kind": kind, "shots": len(plan["shots"]), "title": plan["title"]}, ensure_ascii=False))
    if cmd == "render":
        render(json.load(open(pp)), zdir, work, sys.argv[6], sys.argv[7])
