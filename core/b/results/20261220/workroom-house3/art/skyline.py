# 반곡관설동에서 본 실제 능선 — SRTM 1초(약 30m) 고도에서 방위마다 거리별 최고 앙각을 잼(지구 곡률·대기 굴절 포함)
# 쓰기: python3 skyline.py <hgt 폴더> → skyline.json(방위 0.1도, 거리 띠별 앙각), guide.png(띠별 밑그림)
import sys, json, numpy as np
D = sys.argv[1]; LAT, LON, EYE = 37.3235, 127.9835, 12.0      # 원주 반곡관설동(혁신도시 쪽), 눈높이 12m(2~3층)
N = 3601; T = {}
def tile(a, o):
    if (a, o) not in T:
        try: T[a, o] = np.fromfile(f'{D}/N{a:02d}E{o:03d}.hgt', '>i2').reshape(N, N).astype(float)
        except OSError: T[a, o] = None
    return T[a, o]
def elev(lat, lon):
    out = np.zeros_like(lat); a, o = np.floor(lat).astype(int), np.floor(lon).astype(int)
    for A in np.unique(a):
        for O in np.unique(o):
            m = (a == A) & (o == O)
            if not m.any(): continue
            t = tile(A, O)
            if t is None: continue
            r, c = (A + 1 - lat[m]) * (N - 1), (lon[m] - O) * (N - 1); i, j = np.clip(r.astype(int), 0, N - 2), np.clip(c.astype(int), 0, N - 2); f, g = r - i, c - j
            out[m] = t[i, j] * (1 - f) * (1 - g) + t[i + 1, j] * f * (1 - g) + t[i, j + 1] * (1 - f) * g + t[i + 1, j + 1] * f * g
    return out
def prj(az, d): r = np.radians(az); return LAT + d * np.cos(r) / 110980, LON + d * np.sin(r) / (111320 * np.cos(np.radians(LAT)))
H0 = elev(np.array([LAT]), np.array([LON]))[0]; print('땅 높이', round(H0), 'm')
AZ = np.arange(40, 320.01, .1); DS = np.concatenate([np.arange(300, 12000, 30), np.arange(12000, 60000, 90)]); BAND = [(300, 2500), (2500, 5000), (5000, 9000), (9000, 18000), (18000, 60000)]
ang = np.zeros((len(AZ), len(DS)))
for k, a in enumerate(AZ):
    la, lo = prj(a, DS); z = elev(la, lo); ang[k] = np.degrees(np.arctan2(z - H0 - EYE - DS ** 2 * (1 - .13) / (2 * 6371000), DS))
L = [ang[:, (DS >= a) & (DS < b)].max(1) for a, b in BAND]; sky = ang.max(1)
PK = {'비로봉': (37.3647, 128.0556, 1288), '향로봉': (37.3330, 128.0440, 1043), '남대봉': (37.3010, 128.0440, 1182), '백운산': (37.2475, 127.9600, 1087), '시명봉': (37.2880, 128.0400, 1196)}
P = []
for n, (la, lo, h) in PK.items():   # 이름난 봉우리: 어림 좌표 둘레 1.6km에서 가장 높은 곳을 봉우리로
    g = np.linspace(-.0145, .0145, 120); A, O = np.meshgrid(la + g, lo + g * 1.25, indexing='ij'); z = elev(A.ravel(), O.ravel()); i = z.argmax(); a1, o1, z1 = A.ravel()[i], O.ravel()[i], z[i]
    dy, dx = (a1 - LAT) * 110980, (o1 - LON) * 111320 * np.cos(np.radians(LAT)); d = np.hypot(dx, dy); az = np.degrees(np.arctan2(dx, dy)) % 360; e = np.degrees(np.arctan2(z1 - H0 - EYE - d * d * .87 / 12742000, d)); s = sky[int(round((az - 40) * 10))] if 40 <= az <= 320 else None
    P.append({'n': n, 'az': round(az, 1), 'el': round(e, 2), 'km': round(d / 1000, 1), 'm': round(z1), 'say': h, 'see': bool(s is not None and e > s - .25)}); print(P[-1], '능선', s and round(s, 2))
for a in range(50, 311, 20): print(a, [round(float(l[int((a - 40) * 10)]), 1) for l in L])
json.dump({'lat': LAT, 'lon': LON, 'az0': 40, 'step': .5, 'sky': [round(float(v), 2) for v in sky[::5]], 'peaks': P}, open('skyline.json', 'w'), ensure_ascii=False)
np.save('/tmp/claude-0/w/L.npy', np.array(L))
