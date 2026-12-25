"""침투율이 1~2%에서 10%로 넘어가는 분야와 회사를 따라가기 — 코드만, AI를 부르지 않는다(core/future/MOTTO.md 7절).

    python3 core/future/watch.py check --ledger <seoks-ledger>            # 목록의 빈칸과 어긋난 값 찾기
    python3 core/future/watch.py due   --ledger <seoks-ledger> [--days 7] # 다시 잴 때가 된 분야
    python3 core/future/watch.py list  --ledger <seoks-ledger>            # 지금 목록
    python3 core/future/watch.py log   --ledger <seoks-ledger> --id <분야> --lo 1.2 --hi 1.9 --date 2027-02-05 --src <주소>  # 새 값 덧붙이기

읽는 곳: 비공개 장부 future/watch/watch.json(분야와 회사, 살 신호) · 쓰는 곳: future/watch/log.jsonl(잰 값. 지우지 않고 더하기만)
회사 이름, 살 신호, 팔 자리는 비공개 장부에만 있고 이 저장소에는 적지 않는다.
"""
import argparse
import datetime as dt
import json
import os
import sys

KST = dt.timezone(dt.timedelta(hours=9))
STAGES = ('너무 이름', '넘어가는 중', '이미 지남', '멈춤', '지켜봄')
AXES = ('work', 'permit', 'machine', 'space', 'life', '없음')     # 큰 그림의 다섯 축(장부 wealth/bigview/view.json). 맞는 축이 없으면 '없음'
SIGNS = ('cost', 'rule', 'keep', 'own_money', 'new_buyers')
FIELD = ('id', 'name', 'of', 'why_of', 'lo', 'hi', 'methods', 'prev', 'stage', 'signs', 'next', 'drop', 'keys', 'axis', 'firms')
FIRM = ('t', 'name', 'sp500', 'mcap_b', 'mcap_at', 'share', 'against')
CORE = ('buy', 'x10', 'cap')     # 가까이 볼 회사에만 꼭 있어야 하는 칸: 살 신호, 10배가 되려면 필요한 것, 가격 상한


def today():
    return dt.datetime.now(KST).date()


def load(L):
    with open(os.path.join(L, 'future/watch/watch.json'), encoding='utf-8') as f:
        return json.load(f)


def logs(L):
    p = os.path.join(L, 'future/watch/log.jsonl')
    if not os.path.exists(p):
        return []
    with open(p, encoding='utf-8') as f:
        return [json.loads(x) for x in f if x.strip()]


def _day(s):
    try:
        return dt.date.fromisoformat(s)
    except (TypeError, ValueError):
        return None


def check(d):
    """고칠 것의 목록. 모르는 값은 null로 두면 되고, 칸 자체가 없으면 걸린다."""
    bad, ids = [], set()
    for f in d.get('fields') or []:
        n = f.get('name') or f.get('id') or '이름 없음'
        bad += [f'{n}: {k} 칸이 없음' for k in FIELD if k not in f]
        if f.get('id') in ids:
            bad.append(f"{n}: id {f.get('id')}가 겹침")
        ids.add(f.get('id'))
        lo, hi = f.get('lo'), f.get('hi')
        if (lo is None) != (hi is None) or (lo is not None and not 0 <= lo <= hi <= 100):
            bad.append(f'{n}: 범위 {lo}~{hi}가 어긋남')
        if len(f.get('methods') or []) < 2 and not f.get('one_method'):
            bad.append(f'{n}: 서로 다른 방법이 둘보다 적음(하나뿐이면 one_method에 이유)')
        if f.get('stage') not in STAGES:
            bad.append(f"{n}: 단계 {f.get('stage')}를 모름")
        if 'axis' in f and f['axis'] not in AXES:
            bad.append(f"{n}: 축 {f['axis']}를 모름")
        if f.get('stage') == '넘어가는 중' and hi is not None and (hi < 0.5 or lo > 12):
            bad.append(f'{n}: {lo}~{hi}%는 넘어가는 구간이 아님')
        bad += [f'{n}: 조짐 {k}가 없음' for k in SIGNS if k not in (f.get('signs') or {})]
        nx = f.get('next') or []
        if not nx or not all(_day(x.get('date')) and x.get('what') for x in nx):
            bad.append(f'{n}: 다음 확인일이나 볼 자료가 없음')
        for c in f.get('firms') or []:
            m = f"{n} {c.get('name') or c.get('t')}"
            bad += [f'{m}: {k} 칸이 없음' for k in FIRM if k not in c]
            if c.get('core'):
                bad += [f'{m}: {k} 칸이 비었음' for k in CORE if not c.get(k)]
                cap = c.get('cap') or {}
                px = cap.get('px') if isinstance(cap, dict) else None
                if cap and not (isinstance(px, (int, float)) and not isinstance(px, bool) and px > 0 and cap.get('why')):
                    bad.append(f'{m}: 가격 상한에 달러 값이나 셈한 근거가 없음')
                for b in c.get('buy') or []:
                    if not (_day(b.get('by')) and b.get('what') and b.get('src')):
                        bad.append(f'{m}: 살 신호에 숫자, 기한, 자료 가운데 빠진 것이 있음')
    return bad


def due(d, done=(), days=7, now=None):
    """다시 잴 때가 된 것. 확인일 뒤에 잰 값이 log에 있으면 뺀다."""
    end = (now or today()) + dt.timedelta(days=days)
    last = {}
    for r in done:
        last[r['id']] = max(last.get(r['id'], ''), r['date'])
    out = []
    for f in d.get('fields') or []:
        for x in f.get('next') or []:
            if x['date'] <= end.isoformat() and last.get(f['id'], '') < x['date']:
                out.append({'id': f['id'], 'name': f['name'], 'date': x['date'], 'what': x['what'], 'kind': '침투율'})
        for c in f.get('firms') or []:
            for b in (c.get('buy') or []) if c.get('core') else []:
                if b['by'] <= end.isoformat() and not b.get('result'):
                    out.append({'id': f['id'], 'name': f['name'], 'date': b['by'], 'what': b['what'], 'kind': '살 신호', 't': c['t']})
    return sorted(out, key=lambda r: r['date'])


def pieces(L):
    """흔적을 모으는 trace_future.py가 읽는 모양. 변화 지도(map.json)에 이미 있는 것은 뺀다. 목록이 없거나 깨졌으면 빈 목록."""
    try:
        d = load(L)
        return [{'id': f['id'], 'name': f['name'], 'kind': '추적', 'of': f['of'], 'now': f['hi'], 'verdict': f['stage'], 'keys': f['keys'], 'near': f.get('near'),
                 'check': min(x['date'] for x in f['next']), 'wrong': f['drop']} for f in d['fields'] if f['keys'] and not f.get('map')]
    except (OSError, ValueError, KeyError, TypeError):
        return []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=('check', 'due', 'list', 'log'))
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--days', type=int, default=7)
    ap.add_argument('--id')
    ap.add_argument('--lo', type=float)
    ap.add_argument('--hi', type=float)
    ap.add_argument('--date')
    ap.add_argument('--src')
    a = ap.parse_args()
    d = load(a.ledger)
    if a.cmd == 'check':
        bad = check(d)
        print('\n'.join(bad) or f"고칠 것 없음, 분야 {len(d['fields'])}개")
        sys.exit(bool(bad))
    elif a.cmd == 'due':
        for r in due(d, logs(a.ledger), a.days):
            print(f"{r['date']} {r['kind']} {r['name']}{' ' + r['t'] if r.get('t') else ''}: {r['what']}")
    elif a.cmd == 'list':
        for f in d['fields']:
            print(f"{f['stage']} · {f['name']} {f['lo']}~{f['hi']}% ({f['of']}) · {', '.join(c['t'] or c['name'] for c in f['firms'])}")
    else:
        if a.id not in {f['id'] for f in d['fields']} or a.lo is None or a.hi is None or not 0 <= a.lo <= a.hi <= 100 or not _day(a.date) or not a.src:
            sys.exit('분야, 낮은 값, 높은 값, 날짜, 자료가 모두 있어야 함')
        with open(os.path.join(a.ledger, 'future/watch/log.jsonl'), 'a', encoding='utf-8') as f:
            f.write(json.dumps({'id': a.id, 'lo': a.lo, 'hi': a.hi, 'date': a.date, 'src': a.src, 'added': today().isoformat()}, ensure_ascii=False) + '\n')


if __name__ == '__main__':
    main()
