#!/usr/bin/env python3
"""가짜 가족 사진 메타자료 만들기 — 실제 사진·이름·위치 없음(사람은 A~D, 아이 = A·B).

  python3 fake_meta.py [--out fake_meta.jsonl] [--rows 30000] [--seed 7]
  → JSONL 한 줄 = {path, ts(초), lat, lon, who:[…], place:{sido, sigungu}, size, w, h}
  → 같은 이름 .truth.json = 일부러 심은 무늬(되풀이 일·처음 장면) — picks.py 시험의 정답.

심은 무늬(8년, 2018~2025):
  되풀이 — 여름 바다(2019~2025, 강릉·속초·양양 돌아가며, A·B·C·D) · 겨울 스키(2020~2025, 평창·정선, A·B·C) ·
          설·추석 고향(해마다, 전주, A·B·C·D) · 봄 벚꽃 공원(2018~2023 경주, 2024 빠짐 — 끊긴 줄 시험, A·B·D) ·
          A 생일 5/5·B 생일 11/20(집, A·B·C·D).
  처음 — 바다 2019 여름 · 스키 2020 겨울 · 제주 2021 봄 · 캠핑(가평) 2022 가을 · 놀이공원(용인) 2023 여름.
  잡음 — 집 근처 무리(전체의 약 70%) · 한 번뿐인 나들이 · 연사(20분 안 여러 장) · 사람 칸이 가끔 빠짐.
"""
import argparse, datetime as dt, json, math, random

KST = dt.timezone(dt.timedelta(hours=9))
HOME = (37.5013, 127.0396)          # 가짜 집(서울 어딘가) — picks.py 기본값과 같음
PLACES = {  # 시군구 → (시도, 위도, 경도)
    '강릉시': ('강원', 37.7710, 128.9470), '속초시': ('강원', 38.1906, 128.6017), '양양군': ('강원', 38.0750, 128.6280),
    '평창군': ('강원', 37.6447, 128.6810), '정선군': ('강원', 37.4400, 128.8700),
    '전주시': ('전북', 35.8150, 127.1530), '경주시': ('경북', 35.8360, 129.2190),
    '제주시': ('제주', 33.4890, 126.4983), '가평군': ('경기', 37.8315, 127.5097), '용인시': ('경기', 37.2930, 127.2020),
    '파주시': ('경기', 37.7600, 126.7800), '수원시': ('경기', 37.2636, 127.0286), '부산 해운대구': ('부산', 35.1631, 129.1635),
    '춘천시': ('강원', 37.8813, 127.7298), '천안시': ('충남', 36.8151, 127.1139), '대전 유성구': ('대전', 36.3620, 127.3560),
}


def _ts(y, m, d, hh=11, mm=0):
    return int(dt.datetime(y, m, d, hh, mm, tzinfo=KST).timestamp())


def _jit(lat, lon, km, rnd):
    r = km / 111.0
    return round(lat + rnd.uniform(-r, r), 6), round(lon + rnd.uniform(-r, r) / max(0.2, math.cos(math.radians(lat))), 6)


class Gen:
    def __init__(self, seed):
        self.r = random.Random(seed)
        self.rows, self.n = [], 0

    def burst(self, t0, place, who, k=None, spread_km=0.3, drop=0.15):
        """연사 한 묶음(20분 안 k장). place = 시군구 또는 'home'."""
        r = self.r
        k = k or r.randint(2, 12)
        if place == 'home':
            sido, sgg, (lat, lon) = '서울', '강남구', HOME
        else:
            sido, lat, lon = PLACES[place]
            sgg = place
        t = t0
        for _ in range(k):
            t += r.randint(5, 110)
            w = list(who)
            if len(w) > 1 and r.random() < drop:      # 한 사람이 화면 밖
                w.remove(r.choice(w))
            la, lo = _jit(lat, lon, spread_km, r)
            big = r.random() < 0.5
            self.n += 1
            self.rows.append({'path': f'photos/{dt.datetime.fromtimestamp(t, KST):%Y/%m}/IMG_{self.n:06d}.jpg', 'ts': t,
                              'lat': la, 'lon': lo, 'who': sorted(w), 'place': {'sido': sido, 'sigungu': sgg},
                              'size': r.randint(1_200_000, 6_500_000), 'w': 4032 if big else 3024, 'h': 3024 if big else 4032})

    def day(self, y, m, d, place, who, bursts=(2, 5), spread_km=1.5):
        for _ in range(self.r.randint(*bursts)):
            self.burst(_ts(y, m, d, self.r.randint(9, 17), self.r.randint(0, 59)), place, who, spread_km=spread_km)


def make(rows=30000, seed=7):
    g, r = Gen(seed), None
    r = g.r
    truth = {'rituals': [], 'firsts': []}
    Y = range(2018, 2026)
    sea = ['강릉시', '속초시', '양양군']
    for y in range(2019, 2026):                    # 여름 바다
        p = sea[y % 3]
        for dd in range(3):
            g.day(y, 7 + (y % 2), 20 + dd, p, 'ABCD')
    truth['rituals'].append({'name': '여름 바다', 'season': '여름', 'place': '바다', 'who': 'ABCD', 'years': list(range(2019, 2026))})
    for y in range(2020, 2026):                    # 겨울 스키(1월)
        p = '평창군' if y % 2 else '정선군'
        for dd in range(2):
            g.day(y, 1, 10 + dd, p, 'ABC')
    truth['rituals'].append({'name': '겨울 스키', 'season': '겨울', 'place': '스키장', 'who': 'ABC', 'years': list(range(2020, 2026))})
    seol = {2018: (2, 16), 2019: (2, 5), 2020: (1, 25), 2021: (2, 12), 2022: (2, 1), 2023: (1, 22), 2024: (2, 10), 2025: (1, 29)}
    chu = {2018: (9, 24), 2019: (9, 13), 2020: (10, 1), 2021: (9, 21), 2022: (9, 10), 2023: (9, 29), 2024: (9, 17), 2025: (10, 6)}
    for y in Y:                                    # 명절 고향
        g.day(y, *seol[y], '전주시', 'ABCD', spread_km=0.5)
        g.day(y, *chu[y], '전주시', 'ABCD', spread_km=0.5)
    truth['rituals'].append({'name': '추석 고향', 'season': '가을', 'place': '전주시', 'who': 'ABCD', 'years': list(Y)})
    for y in list(range(2018, 2024)) + [2025]:     # 봄 벚꽃(2024 빠짐)
        g.day(y, 4, 5 + (y % 4), '경주시', 'ABD')
    truth['rituals'].append({'name': '봄 경주(2024 끊김)', 'season': '봄', 'place': '경주시', 'who': 'ABD', 'years': list(range(2018, 2024))})
    for y in Y:                                    # 생일
        g.day(y, 5, 5, 'home', 'ABCD', bursts=(4, 7), spread_km=0.05)     # 생일은 그날 사진이 많다
        g.day(y, 11, 20, 'home', 'ABCD', bursts=(4, 7), spread_km=0.05)
    truth['rituals'].append({'name': 'A 생일', 'date': '05-05', 'who': 'ABCD', 'years': list(Y)})
    truth['rituals'].append({'name': 'B 생일', 'date': '11-20', 'who': 'ABCD', 'years': list(Y)})
    for name, (y, m, d), p, w in (('처음 제주', (2021, 4, 20), '제주시', 'ABCD'), ('처음 캠핑', (2022, 10, 8), '가평군', 'ABC'),
                                  ('처음 놀이공원', (2023, 7, 3), '용인시', 'ABD')):
        g.day(y, m, d, p, w, bursts=(4, 6))
    truth['firsts'] = [{'name': '처음 바다', 'place': '바다', 'date': '2019-07'}, {'name': '처음 스키장', 'place': '스키장', 'date': '2020-01'},
                       {'name': '처음 제주', 'place': '제주시', 'date': '2021-04'}, {'name': '처음 캠핑', 'place': '가평군', 'date': '2022-10'},
                       {'name': '처음 놀이공원', 'place': '용인시', 'date': '2023-07'}]
    once = ['파주시', '수원시', '천안시', '춘천시', '대전 유성구']   # 바다·스키장 종류는 빼야 정답(처음 바다 2019)이 흔들리지 않음
    for _ in range(18):                            # 한 번뿐인 나들이(계절·장소 뒤섞임 — 되풀이로 잡히면 안 됨)
        y, m = r.choice(list(Y)), r.randint(1, 12)
        g.day(y, m, r.randint(1, 28), r.choice(once), ''.join(r.sample('ABCD', r.randint(2, 4))), bursts=(1, 3))
    t0, t1 = _ts(2018, 1, 1), _ts(2025, 12, 31, 23)
    while len(g.rows) < rows:                      # 집 근처 무리로 채움
        t = r.randint(t0, t1)
        g.burst(t, 'home', ''.join(r.sample('ABCD', r.randint(1, 4))), k=r.randint(1, 8), spread_km=r.choice((0.2, 1.0, 2.5)))
    del g.rows[rows:]                              # 넘친 것은 마지막에 넣은 집 근처 줄에서만 덜어냄
    g.rows.sort(key=lambda x: x['ts'])
    return g.rows, truth


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='fake_meta.jsonl')
    ap.add_argument('--rows', type=int, default=30000)
    ap.add_argument('--seed', type=int, default=7)
    a = ap.parse_args()
    rs, truth = make(a.rows, a.seed)
    with open(a.out, 'w', encoding='utf-8') as f:
        for x in rs:
            f.write(json.dumps(x, ensure_ascii=False) + '\n')
    with open(a.out.rsplit('.', 1)[0] + '.truth.json', 'w', encoding='utf-8') as f:
        json.dump(truth, f, ensure_ascii=False, indent=1)
    print(f'{len(rs)}줄 → {a.out}')


if __name__ == '__main__':
    main()
