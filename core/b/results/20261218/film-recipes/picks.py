#!/usr/bin/env python3
"""성장 앨범 영상 편 고르기 — '우리가 늘 하던 것들'(pick_rituals) · '처음'(pick_firsts).

입력은 사진 메타자료 줄 목록 {path, ts(초), lat, lon, who:[…], place:{sido, sigungu}, size, w, h}.
출력은 장면 목록 [(path, 자막)] — 영상 조립기가 그대로 쓴다. 사진 자체는 열지 않는다.

  python3 picks.py rituals 메타.jsonl [--home 위도,경도] [--n 24]
  python3 picks.py firsts  메타.jsonl [--home 위도,경도] [--n 12]
  python3 picks.py --test                 # 가짜 자료(fake_meta.py)로 심은 무늬를 찾는지 맞힌 비율 표

손잡이는 아래 대문자 상수(README '바꿀 손잡이').
"""
import argparse, datetime as dt, json, math, sys
from collections import defaultdict

KST = dt.timezone(dt.timedelta(hours=9))
KIDS = ('A', 'B')                 # 아이로 칠 사람 id(실제 앱에서는 얼굴 묶음 id)
BURST_MIN, BURST_KM = 20, 1.0     # 연사: 앞 장과 20분·1km 안이면 같은 순간
HOME_KM = 5.0                     # 집에서 이 거리 안은 '집'(동네 — 되풀이 일 후보에서 뺌, 날짜 무늬는 예외)
DATE_WIN = 1                      # 날짜 무늬(생일·기념일) ±일
SPECIAL_Q = 0.97                  # '특별한 날' = 아이 둘이 다 든 사진 수가 상위 3%인 날
MIN_DATE_YEARS = 4                # 날짜 무늬는 우연히 겹치기 쉬워 더 길게 이어져야 함
MIN_YEARS = 3                     # 되풀이로 치려면 최소 해 수
MAX_RITUALS = 3
SEASON = {12: '겨울', 1: '겨울', 2: '겨울', 3: '봄', 4: '봄', 5: '봄', 6: '여름', 7: '여름', 8: '여름', 9: '가을', 10: '가을', 11: '가을'}
SEASON_JOSA = {'봄': '봄이면', '여름': '여름이면', '가을': '가을이면', '겨울': '겨울이면'}
# 시군구 → 장소 종류. 실제 앱에서는 좌표로 바닷가·스키장 POI를 찾아 채우는 게 맞음(README 한계 1).
KIND = {'강릉시': '바다', '속초시': '바다', '양양군': '바다', '부산 해운대구': '바다', '제주시': '제주',
        '평창군': '스키장', '정선군': '스키장'}
KIND_EUL = {'바다': '바다에', '스키장': '스키장에', '제주': '제주에'}


def km(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h))


def when(r):
    return dt.datetime.fromtimestamp(r['ts'], KST)


def score(r):
    who = r.get('who') or []
    return sum(w in KIDS for w in who) * 2 + len(who) + math.log(max(1, r.get('size') or 1)) * 0.8


def season_year(t):
    """겨울은 1·2월 해로 묶음(2019-12 → 2020 겨울)."""
    return t.year + 1 if t.month == 12 else t.year


def place_key(r, home):
    if home and r.get('lat') is not None and km((r['lat'], r['lon']), home) <= HOME_KM:
        return '집'
    sgg = (r.get('place') or {}).get('sigungu') or '?'
    return KIND.get(sgg, sgg)


def bursts(rs, home=None):
    """연사 묶음 → [{rep, rows, t, who(합집합), place, season, sy}] (시간순)."""
    out, cur = [], []
    for r in sorted(rs, key=lambda x: x['ts']):
        if cur and (r['ts'] - cur[-1]['ts'] > BURST_MIN * 60 or
                    (r.get('lat') is not None and cur[-1].get('lat') is not None and km((r['lat'], r['lon']), (cur[-1]['lat'], cur[-1]['lon'])) > BURST_KM)):
            out.append(cur)
            cur = []
        cur.append(r)
    if cur:
        out.append(cur)
    res = []
    for g in out:
        rep = max(g, key=score)
        t = when(rep)
        res.append({'rep': rep, 'rows': g, 't': t, 'who': frozenset(w for r in g for w in (r.get('who') or [])),
                    'place': place_key(rep, home), 'season': SEASON[t.month], 'sy': season_year(t)})
    return res


def longest_run(years):
    ys, best, run, prev = sorted(set(years)), 0, 0, None
    for y in ys:
        run = run + 1 if prev is not None and y == prev + 1 else 1
        best, prev = max(best, run), y
    return best


def _best_combo(bs):
    """무리 안 묶음들의 사람 조합 중 (이어진 해, 사람 수, 아이 수)가 가장 큰 것 — 한 사람이 가끔 빠져도 조합이 쪼개지지 않게 '포함'으로 셈."""
    cands = {b['who'] for b in bs if b['who']}
    best = None
    for s in cands:
        ys = [b['sy'] for b in bs if s <= b['who']]
        k = (longest_run(ys), len(set(ys)), sum(w in KIDS for w in s), len(s))
        if best is None or k > best[0]:
            best = (k, s, sorted(set(ys)))
    return best


def rituals(rs, home=None, bs=None):
    """되풀이 후보 목록(점수순) — [{kind:'place'|'date', season, place, date, who, years, run, bursts}]."""
    bs = bs if bs is not None else bursts(rs, home)
    groups = defaultdict(list)
    for b in bs:
        if b['place'] != '집':
            groups[('place', b['season'], b['place'])].append(b)
    # 날짜 무늬: '특별한 날'(아이가 모두 든 사진이 그해 상위 SPECIAL_Q인 날)이 해마다 같은 달·날(±DATE_WIN) — 집이어도 됨(생일).
    day_n, day_b = defaultdict(int), defaultdict(list)
    for b in bs:
        if all(k in b['who'] for k in KIDS):
            day_n[b['t'].date()] += len(b['rows'])
            day_b[b['t'].date()].append(b)
    special = set()
    if day_n:
        cut = sorted(day_n.values())[int(len(day_n) * SPECIAL_Q)] if len(day_n) > 10 else 0
        special = {d for d, c in day_n.items() if c >= cut}
    md = defaultdict(list)
    for d in special:
        md[d.timetuple().tm_yday].extend(day_b[d])
    for d0 in range(1, 367):
        near = [b for dd in range(-DATE_WIN, DATE_WIN + 1) for b in md.get(d0 + dd, [])]
        if near:
            groups[('date', d0)] = near
    out = []
    for k, g in groups.items():
        bc = _best_combo(g)
        if not bc:
            continue
        (run, ny, nk, np_), who, years = bc
        if run < MIN_YEARS:
            continue
        mem = [b for b in g if who <= b['who']]
        if k[0] == 'date':
            if run < MIN_DATE_YEARS:
                continue
            out.append({'kind': 'date', 'yday': k[1], 'who': who, 'years': years, 'run': run, 'bursts': mem})
        else:
            out.append({'kind': 'place', 'season': k[1], 'place': k[2], 'who': who, 'years': years, 'run': run, 'bursts': mem})
    places = [x for x in out if x['kind'] == 'place']
    pb = {id(b) for x in places for b in x['bursts']}
    keep = []   # 이웃 날 중복은 가장 진한 하루만, 장소 되풀이(스키 1월 둘째 주 등)와 반 넘게 겹치면 뺌
    for x in sorted((x for x in out if x['kind'] == 'date'), key=lambda x: (-x['run'], -len(x['bursts']))):
        if sum(id(b) in pb for b in x['bursts']) * 2 > len(x['bursts']):
            continue
        if all(min(abs(x['yday'] - y['yday']), 366 - abs(x['yday'] - y['yday'])) > DATE_WIN * 2 for y in keep):
            keep.append(x)
    allx = places + keep
    allx.sort(key=lambda x: (-x['run'], -len(x['years']), -sum(w in KIDS for w in x['who']), -len(x['bursts'])))
    return allx


def caption(x, year):
    if x['kind'] == 'date':
        d = dt.date(2021, 1, 1) + dt.timedelta(days=x['yday'] - 1)
        return f'해마다 {d.month}월 {d.day}일 무렵이면 · {year}'
    where = KIND_EUL.get(x['place'], f"{x['place']}에")
    return f"해마다 {SEASON_JOSA[x['season']]} {where} · {year}"


def pick_rituals(rs, home=None, n=24, max_rituals=MAX_RITUALS):
    """→ [(path, 자막)] 최대 n — 가장 오래 이어진 되풀이 1~3개를 해마다 고르게, 시간순."""
    cand = rituals(rs, home)
    chosen, used = [], set()
    for x in cand:
        k = x.get('place') or ('date', x.get('yday'))
        if k in used:
            continue
        chosen.append(x)
        used.add(k)
        if len(chosen) >= max_rituals:
            break
    if not chosen:
        return []
    per = max(1, n // len(chosen))
    scenes = []
    for x in chosen:
        by_y = defaultdict(list)
        for b in x['bursts']:
            by_y[b['sy']].append(b)
        ys = sorted(by_y)
        for y in ys:
            by_y[y].sort(key=lambda b: -score(b['rep']))
        if per < len(ys):   # 장 수가 해보다 적으면 처음·끝·가운데로 고르게(앞 해만 몰리지 않게)
            ys = sorted({ys[round(j * (len(ys) - 1) / max(1, per - 1))] for j in range(per)})
        picks, i = [], 0
        while len(picks) < per and any(by_y[y] for y in ys):   # 해마다 한 장씩 돌아가며(고르게)
            y = ys[i % len(ys)]
            if by_y[y]:
                b = by_y[y].pop(0)
                picks.append((b['t'], b['rep']['path'], caption(x, y)))
            i += 1
        scenes.append(sorted(picks))
    out = [(p, c) for sc in scenes for _, p, c in sc]   # 되풀이별로 묶고 그 안은 시간순
    return out[:n]


def pick_firsts(rs, home=None, n=12, skip_days=90):
    """→ [(path, 자막)] — 장소 종류(없으면 시군구)·계절마다 처음 나온 날의 대표 장면, 시간순.
    기록 처음 skip_days일 안에 처음 나온 것은 '처음'이 아니라 '기록 시작'이라 뺌. 종류가 있는 곳(바다·스키장…)을 먼저."""
    bs = bursts(rs, home)
    if not bs:
        return []
    start = bs[0]['t']
    first = {}
    for b in bs:
        if b['place'] == '집' or not any(w in KIDS for w in b['who']):
            continue
        k = b['place']
        if k not in first:
            first[k] = b['t'].date()
    out = []
    for k, d in first.items():
        if (d - start.date()).days < skip_days:
            continue
        day = [b for b in bs if b['place'] == k and b['t'].date() == d]
        rep = max(day, key=lambda b: score(b['rep']))
        name = k if k in KIND.values() else k.split()[-1]
        out.append((k in KIND.values(), rep['t'], rep['rep']['path'], f"처음 간 {name} · {rep['t'].year} {SEASON[rep['t'].month]}"))
    out.sort(key=lambda x: (not x[0], x[1]))
    out = sorted(out[:n], key=lambda x: x[1])
    return [(p, c) for _, _, p, c in out]


# ───────────── 시험 ─────────────
def _test():
    import fake_meta as F
    rs, truth = F.make()
    home = F.HOME
    cand = rituals(rs, home)
    top = cand[:8]
    print(f'자료 {len(rs)}줄 · 연사 묶음 {len(bursts(rs, home))} · 되풀이 후보 {len(cand)}')
    print('\n되풀이(심은 것 → 찾은 순위·해)')
    hit = 0
    for t in truth['rituals']:
        found = None
        for i, x in enumerate(cand):
            if 'date' in t:
                m, d = map(int, t['date'].split('-'))
                yd = dt.date(2021, m, d).timetuple().tm_yday
                ok = x['kind'] == 'date' and abs(x['yday'] - yd) <= DATE_WIN * 2
            else:
                ok = x['kind'] == 'place' and x['season'] == t['season'] and x['place'] == t['place']
            if ok:
                found = (i + 1, x)
                break
        good = bool(found) and set(t['who']) <= set(found[1]['who']) if found else False
        if 'date' not in t:
            good = good and longest_run(found[1]['years']) >= longest_run(t['years'])
        hit += good
        print(f"  {'○' if good else '×'} {t['name']:<12} → " + (f"{found[0]}위 · {''.join(sorted(found[1]['who']))} · {found[1]['years'][0]}~{found[1]['years'][-1]} 이어짐 {found[1]['run']}해" if found else '못 찾음'))
    fake = [x for x in top if x['kind'] == 'place' and x['place'] in ('파주시', '수원시', '천안시', '춘천시', '대전 유성구')]
    print(f"  맞힌 비율 {hit}/{len(truth['rituals'])} · 상위 8개에 한 번뿐 나들이 섞임 {len(fake)}")
    sc = pick_rituals(rs, home, 24)
    ys = sorted({c.rsplit(' · ', 1)[1] for _, c in sc})
    print(f"\npick_rituals 24장 → {len(sc)}장 · 해 {len(ys)}개({ys[0]}~{ys[-1]}) · 자막 예: {sc[0][1]} / {sc[-1][1]}")
    fs = pick_firsts(rs, home, 12)
    print('\n처음(심은 것 → 찾은 장면)')
    fh = 0
    for t in truth['firsts']:
        name = KIND.get(t['place'], t['place'])
        m = [c for _, c in fs if f'처음 간 {name.split()[-1]} · {t["date"][:4]}' in c]
        fh += bool(m)
        print(f"  {'○' if m else '×'} {t['name']:<10} → {m[0] if m else '없음'}")
    extra = [c for _, c in fs if not any(f"처음 간 {KIND.get(t['place'], t['place']).split()[-1]} " in c for t in truth['firsts'])]
    print(f"  맞힌 비율 {fh}/{len(truth['firsts'])} · 심지 않은 '처음' {len(extra)}장(한 번뿐 나들이 — 영상에선 n으로 자름): {', '.join(extra[:4])}")
    ok = hit == len(truth['rituals']) and fh == len(truth['firsts'])
    print('\n' + ('시험 통과' if ok else '시험 실패'))
    return 0 if ok else 1


def main():
    if '--test' in sys.argv:
        sys.exit(_test())
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['rituals', 'firsts'])
    ap.add_argument('file')
    ap.add_argument('--home', default=None, help='위도,경도 — 없으면 집 구분 없이')
    ap.add_argument('--n', type=int, default=None)
    a = ap.parse_args()
    with open(a.file, encoding='utf-8') as f:
        rs = [json.loads(l) for l in f if l.strip()]
    home = tuple(map(float, a.home.split(','))) if a.home else None
    out = pick_rituals(rs, home, a.n or 24) if a.cmd == 'rituals' else pick_firsts(rs, home, a.n or 12)
    for p, c in out:
        print(f'{p}\t{c}')


if __name__ == '__main__':
    main()
