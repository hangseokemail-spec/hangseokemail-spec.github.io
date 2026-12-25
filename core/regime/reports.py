#!/usr/bin/env python3
"""글로벌 리포트의 근거를 시장 국면 옆에 놓고, 국면 점수에 도움이 되는지 나란히 채점한다. 규칙과 이유는 REPORTS.md.
국면의 이름, 할 일, 화면의 국면 점수(verdict.json)는 읽기만 하고 고치지 않는다.

  reports.py run --hub . --ledger L [--record] [--now 시각]   받은 리포트를 세어 regime/reports.json(공개, 통계 이름과 수만)을 쓴다
                                                               --record면 그날의 예측 한 줄을 비공개 장부 share/regime/log.jsonl에 남긴다(하루 한 번, 고치지 않는다)
  reports.py score --hub . --ledger L                           여섯 묶음 채점표
"""
import argparse
import datetime as dt
import json
import math
import os
import re
import sys
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'share')]
import lane  # noqa: E402
from board import KST, add, load, place, rows, write  # noqa: E402

RULES = 'regime-reports/1'
K, LIFE, STEP, BLOCKS = 0.7, 30, 21, 6                    # 결과를 보기 전에 못 박은 값. 시험이 끝날 때까지 고치지 않는다
TOPICS = ('신용', '금리·물가', '고용·소비', '기업 이익', '수급·심리')
SIGN = {'up': 1, 'bottom': 1, 'top': 0, 'hold': 0, 'deadcat': -1, 'down': -1}
LEAN = 0.2                                                # 리포트를 읽지 않고 늘 낙관만 넣는 견줌 값


def day(s):
    return dt.date.fromisoformat(str(s)[:10])


def when(s):
    t = dt.datetime.fromisoformat(str(s).replace('Z', '+00:00'))
    return t if t.tzinfo else t.replace(tzinfo=KST)


def change(rs, s, period):
    """공식 통계의 (지금 값, 앞 발표 값, 공개된 때, 기준일). rs는 그때 알 수 있던 값만 든 줄. 리포트가 든 기간이 가장 새 발표가 아니면 None(새 발표가 나왔으니 힘을 잃음)"""
    v = [(r['date'], r['value'], r['known_at']) for r in rs if isinstance(r['value'], (int, float)) and math.isfinite(r['value'])]
    m = re.fullmatch(r'(\d{4})-(0[1-9]|1[0-2])', str(period))
    if len(v) < 3 or not m:
        return None
    month = int(m[2]) if s['every'] == 'month' else (int(m[2]) - 1) // 3 * 3 + 1      # 분기 통계의 기준일은 분기 첫 달
    if v[-1][0][:7] != f'{m[1]}-{month:02d}':
        return None

    def at(i):
        if s['how'] == 'level':
            return v[i][1]
        if s['how'] == 'diff':
            if len(v) + i < 1:
                return None
            y, m0 = divmod(int(v[i][0][:4]) * 12 + int(v[i][0][5:7]) - 2, 12)
            return v[i][1] - v[i - 1][1] if v[i - 1][0][:7] == f'{y}-{m0 + 1:02d}' else None      # 가운데 달이 빠졌으면 두 달 치를 한 달 치로 보지 않는다
        old = [x for x in v if x[0] == f'{int(v[i][0][:4]) - 1}{v[i][0][4:]}']
        return (v[i][1] / old[0][1] - 1) * 100 if old and old[0][1] else None
    a, b = at(-1), at(-2)
    b = at(-3) if b is None else b                          # 2025년 10월처럼 아예 발표되지 않은 달이 있으면 1년 전과 견줄 수 없어 그 앞 달
    return None if a is None or b is None else (a, b, v[-1][2], v[-1][0])


def read(x, S, now, series):
    """리포트 항목 하나 → (셀 근거, 세지 않는 이유). 숫자 여럿이면 목록 순서로 첫 번째 셀 수 있는 것"""
    if x.get('topic') not in TOPICS:
        return None, '근거의 주제가 적혀 있지 않음'
    if x.get('due'):
        return None, '앞날의 전망이라 따로 적음'
    if not isinstance(x.get('house'), str) or x['house'] in ('', '모름'):
        return None, '증권사 이름이 없음'
    if when(x['at']) > now or day(x['day']) > now.date():
        return None, '아직 알 수 없던 자료'
    why = '세기로 정한 통계가 아님'
    for n in x.get('nums') or []:
        sid = n.get('series')
        s = S.get(sid) if isinstance(sid, str) else None
        if not s or s['topic'] != x['topic']:
            continue
        c = change(series(sid, now), s, n['period'])
        if not c:
            why = '더 새 발표가 있거나 공식 값을 찾지 못함'
            continue
        a, b, known, on = c
        if when(known) > now:
            why = '아직 공개되지 않은 통계'
            continue
        rel = min(when(known).astimezone(KST).date(), day(on) + dt.timedelta(days=s['lag']))
        end = min(day(x['day']), rel) + dt.timedelta(days=LIFE)
        if end <= now.date():
            why = f'리포트나 통계가 나온 지 {LIFE}일이 지남'
            continue
        d = s['up'] * ((a > b) - (a < b))
        return dict(id=x['id'], src=x['from'], rev=x['rev'], at=x['at'], house=x['house'], day=x['day'], topic=x['topic'], series=sid, family=s['family'], name=s['name'],
                    side=d, v=a, prev=b, on=on, rel=rel.isoformat(), end=end.isoformat(), how=s['how']), None
    return None, why


def pick(got):
    """한 증권사의 한 주제는 가장 새 것 하나. 그다음 같은 통계는 몇 곳이 인용해도 하나(가장 최근에 공개된 값). houses는 남은 값과 같은 쪽을 든 곳만 센다"""
    last, fam = {}, {}
    for g in sorted(got, key=lambda g: (g['day'], when(g['at']), g['id'])):
        last[g['house'], g['topic']] = g
    for g in last.values():
        fam.setdefault(g['family'], []).append(g)
    out = []
    for gs in fam.values():
        top = max(gs, key=lambda g: (g['on'], g['rel'], g['series'], g['day'], g['id']))
        out.append({**top, 'houses': sorted({g['house'] for g in gs if g['side'] == top['side']})})
    return sorted(out, key=lambda g: (TOPICS.index(g['topic']), g['family']))


def tilt(p, z):
    """국면 점수(합 100)에 z만큼 기울임. z가 0이면 그대로"""
    w = {k: v * math.exp(K * SIGN[k] * z) for k, v in p.items()}
    t = sum(w.values())
    return {k: 100 * v / t for k, v in w.items()} if z else dict(p)


def total(fam):
    m = 0
    for t in TOPICS:
        d = [g['side'] for g in fam if g['topic'] == t]
        m += 0 if not d else d[0] / 2 if len(d) == 1 else sum(d) / len(d)
    return m / len(TOPICS)


def watch(verdict, fam):
    """다시 볼 점: 증권사 셋 이상, 서로 다른 통계 둘 이상이 한쪽을 가리킬 때. 답은 그대로 두고 사람과 협의체가 본다"""
    def many(s):
        g = [x for x in fam if x['side'] == s]
        return len(g) >= 2 and len({h for x in g for h in x['houses']}) >= 3
    s = [i for i in ({1: (-1,), -1: (1,), 0: (1, -1)}[SIGN[verdict]]) if many(i)]
    return (('against' if SIGN[verdict] else 'lean'), s[0]) if len(s) == 1 else (None, 0)


def brier(p, k):
    return sum((p[i] / 100 - (i == k)) ** 2 for i in SIGN)


KINDS = ('base', 'with', 'flip', 'lean')


def grade(rs, chart, engine=None):
    """미리 정한 여섯 묶음. 시작은 리포트를 정상으로 받았고 셀 근거가 하나라도 있던 첫 기록. 그날부터 21거래일마다 하나.
    예정일(day)의 기록이 빠졌으면 앞선 5거래일 안의 마지막 예측을 그날까지 그대로 들고 있었던 것으로 친다(used, stale). 셈은 모두 반올림하지 않은 값으로 한다"""
    log = {}
    for r in rs:
        log.setdefault(r['asof'], r)                       # 먼저 적은 것이 이긴다
    names, dates = {c[0]: c[3] for c in chart}, [c[0] for c in chart]
    first = next((d for d in sorted(log) if log[d]['feed'] and log[d]['items']), None)
    out = dict(rules=RULES, start=first, of=BLOCKS, done=0, blocks=[], wrong=[], ready=False)
    if not first:
        return out
    if first not in names:
        return {**out, 'wrong': ['시작한 날이 가격 기록에 없음']}
    i0 = dates.index(first)
    stop = min(i0 + STEP * BLOCKS, len(dates) - 1)
    span = [log[d] for d in sorted(log) if first <= d <= dates[stop]]
    now_engine = {(engine, RULES)} if engine and len(dates) - 1 <= i0 + STEP * BLOCKS else set()      # 마지막 날의 기록이 남기 전에도 지금 규칙의 판을 본다
    if len({(r['engine'], r['rules']) for r in span} | now_engine) > 1:
        out['wrong'].append('시험 도중 규칙의 판이 바뀜')
    if any(names.get(r['asof']) != r['verdict'] for r in span):
        out['wrong'].append('그날 적은 이름과 지금 다시 셈한 이름이 다름')
    if sum(first <= r['asof'] <= dates[stop] for r in rs) != len(span):
        out['wrong'].append('같은 날의 기록이 둘 이상')
    for r in range(BLOCKS):
        i = i0 + STEP * r
        if i + STEP >= len(dates):
            break
        j = next((j for j in range(i, max(i0, i - 5) - 1, -1) if dates[j] in log), None)
        b = dict(day=dates[i], due=dates[i + STEP], real=names[dates[i + STEP]], used=None if j is None else dates[j], stale=None if j is None else i - j)
        if j is not None:
            row = log[dates[j]]
            b.update(z=row['z'], **{k: brier(row[k], b['real']) for k in KINDS})
            b['gain'] = b['base'] - b['with']
        out['blocks'].append(b)
    B = [b for b in out['blocks'] if b['used']]
    out['done'] = len(out['blocks'])
    if out['done'] != len(B):
        out['wrong'].append('예측이 빠진 묶음이 있음')
    if B:
        g = [b['gain'] for b in B]
        out['mean'] = {k: sum(b[k] for b in B) / len(B) for k in KINDS}
        out['gain'] = sum(g) / len(g)
        out['gain_without_best'] = (sum(g) - max(g)) / (len(g) - 1) if len(g) > 1 else None
        out['note'] = '늘 낙관만 넣은 벌이 더 잘 맞아 리포트의 정보 값은 확인되지 않았다' if out['mean']['lean'] < out['mean']['with'] else None
        # 여섯 묶음이 다 차도 저절로 바꾸지 않는다. 이 값은 사람이 검토를 시작해도 된다는 표시다
        out['ready'] = out['done'] == BLOCKS and not out['wrong'] and out['gain'] > 0
    return out


def short(x):
    """내보낼 때만 반올림한다"""
    return {k: short(v) for k, v in x.items()} if isinstance(x, dict) else [short(v) for v in x] if isinstance(x, list) else round(x, 5) if isinstance(x, float) else x


def board(L, now):
    """리포트를 보내는 쪽의 오늘 상태. 못 읽은 날과 새것이 없는 날을 가른다"""
    d = load(lane.home(L, 'out', 'reports.json')) or {}
    t = d.get('today') or {}
    try:
        age = (now - when(d['made'])).total_seconds()
    except (KeyError, ValueError):
        age = -1
    return dict(ok=t.get('ok') is True and 0 <= age < 30 * 3600, none_against=t.get('none_against') is True)


def in_time(asof, now):
    """그 종가의 예측을 남겨도 되는 때: 뉴욕에서 그날 장이 끝난 뒤부터 다음 날 09:30(개장)까지, 그 가운데 리포트를 다 받은 한국 저녁 6시 뒤"""
    ny, d = ZoneInfo('America/New_York'), day(asof)
    return (dt.datetime.combine(d, dt.time(16), ny) <= now < dt.datetime.combine(d + dt.timedelta(days=1), dt.time(9, 30), ny)) and now.astimezone(KST).hour >= 18


def run(hub, L, now, record=False, series=None):
    if series is None:
        sys.path.insert(0, os.path.join(hub, 'core', 'data'))
        import ledger
        series = lambda i, t: ledger.get_series([i], since=(t.date() - dt.timedelta(days=800)).isoformat(), asof=t.isoformat())[i]  # noqa: E731
    v = load(hub, 'regime/verdict.json')
    S = load(HERE, 'series.json')['count']
    now = now.astimezone(KST)
    stamp = now.isoformat(timespec='seconds')
    try:
        fresh = lane.take(L, 'regime', stamp)
    except (TypeError, KeyError) as e:                    # 받았다는 답은 다음 회차에 남기고 셈은 이어 간다
        fresh = []; print(f'받기 건너뜀: {type(e).__name__} {e}', file=sys.stderr)
    live = [x for x in lane.items(L) if lane.fits('regime', x) and not x.get('off') and not (x.get('until') and str(x['until']) < stamp[:10])]
    got, why = [], {}
    for x in live:
        try:
            g, w = read(x, S, now, series)
        except (ValueError, TypeError, KeyError, AttributeError) as e:      # 모양이 틀린 항목 하나가 나머지를 막지 않게
            g, w = None, f'칸의 모양이 틀림({type(e).__name__})'
        got += [g] if g else []
        why[x['from'], x['id']] = w
    fam = pick(got)
    kept = {(g['src'], g['id']) for g in fam}
    for x in fresh:
        k = x['from'], x['id']
        did, where, w = (('안씀', '', '보낸 쪽이 거둠') if x.get('off') else ('반영', '이유 칸의 리포트 근거와 시험 점수', '정해 둔 통계이고 공식 값에서 방향이 나옴') if k in kept
                         else ('참고', '', why.get(k) or '같은 증권사나 같은 통계의 더 새 근거가 있음'))
        try:
            lane.use(L, 'regime', '/'.join(k), x['rev'], did, where, w, stamp)
        except ValueError as e:                            # 그사이 새 판이 왔으면 다음 회차에 답한다
            print(f'{k[1]}: {e}', file=sys.stderr)
    z = total(fam)
    base = {s['id']: s.get('raw', s['score']) for s in v['scores']}
    kind, s = watch(v['verdict'], fam)
    feed = board(L, now)
    f = os.path.join(place(L), 'regime', 'log.jsonl')
    log = rows(f)
    if record and v['usable'] and in_time(v['asof'], now) and v['asof'] not in {r['asof'] for r in log}:
        add(f, dict(asof=v['asof'], at=stamp, rules=RULES, engine=v['version'], verdict=v['verdict'], feed=feed['ok'], z=z, base=base,
                    **{'with': tilt(base, z)}, flip=tilt(base, -z), lean=tilt(base, LEAN), items=fam, seen=len(live)))
        log = rows(f)
    fc = os.path.join(place(L), 'regime', 'forecasts.jsonl')
    known = {(r['id'], r['rev']) for r in rows(fc)}
    for x in live:                                         # 앞날의 전망은 적어 두기만 한다. 점수의 무게로 쓰지 않는다
        if x.get('due') and (x['id'], x['rev']) not in known:
            add(fc, dict(at=stamp, id=x['id'], rev=x['rev'], house=x.get('house'), topic=x.get('topic'), due=x['due'], measure=x.get('measure'), nums=x.get('nums')))
    t = grade(log, v['chart'], v['version'])
    out = short(dict(rules=RULES, made=stamp, asof=v['asof'], ok=feed['ok'], none_against=feed['none_against'], seen=len(live), up=sum(g['side'] > 0 for g in fam), down=sum(g['side'] < 0 for g in fam), flat=sum(g['side'] == 0 for g in fam),
                     facts=[{k: g[k] for k in ('topic', 'name', 'side', 'v', 'prev', 'on', 'how')} for g in fam],
                     z=z, test=tilt(base, z), watch=kind and dict(kind=kind, side=s),
                     trial={k: t.get(k) for k in ('start', 'done', 'of', 'mean', 'gain', 'gain_without_best', 'note', 'wrong', 'ready')}))
    write(os.path.join(hub, 'regime', 'reports.json'), out)
    return out


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('do', choices=['run', 'score'])
    a.add_argument('--hub', default='.')
    a.add_argument('--ledger', required=True)
    a.add_argument('--record', action='store_true')
    a.add_argument('--now')
    x = a.parse_args()
    if x.now and x.record:
        raise SystemExit('시각을 지어내 기록할 수 없습니다(--now와 --record를 함께 쓰지 않음)')
    now = when(x.now) if x.now else dt.datetime.now(KST)
    if x.do == 'score':
        r = grade(rows(os.path.join(place(x.ledger), 'regime', 'log.jsonl')), *(load(x.hub, 'regime/verdict.json')[k] for k in ('chart', 'version')))
    else:
        r = run(x.hub, x.ledger, now, x.record)
    print(json.dumps(short(r), ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
