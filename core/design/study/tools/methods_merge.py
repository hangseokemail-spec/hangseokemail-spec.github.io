#!/usr/bin/env python3
"""자리마다 모은 전문가의 방법(teams/I/*.jsonl)을 걸러 methods.jsonl 하나로 합친다.
  methods_merge.py          검사만 하고 걸린 줄을 보여 준다
  methods_merge.py --write  합쳐서 쓴다(다른 팀이 넣은 줄은 그대로 둔다)
거르는 것: 틀린 칸, 정해 둔 말이 아닌 값, 같은 id, 같은 주소의 거의 같은 방법, 한 사람 네 줄 넘는 것
"""
import collections, difflib, glob, json, os, re, sys

H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(H, 'methods.jsonl')
STEP = '처음 정하기|뼈대|글자|색|도형|그림|움직임|고치기|보여 주기'.split('|')
SIT = set('glance decide explore read report teach persuade stage play'.split())
CON = set('one compare trend rank part process relation place range list text image'.split())
FIELD = set('app ppt game mag all'.split())
KEYS = 'id who role url made field sit con step does instead why try els seen by'.split()


def read(p):
    for n, line in enumerate(open(p, encoding='utf-8'), 1):
        if line.strip():
            try:
                yield n, json.loads(line)
            except ValueError as e:
                yield n, {'_bad': str(e)}


def problem(m):
    if '_bad' in m:
        return '읽을 수 없는 줄: ' + m['_bad']
    lost = [k for k in KEYS if k not in m]
    if lost:
        return '빠진 칸 ' + ' '.join(lost)
    if m['step'] not in STEP or m['field'] not in FIELD:
        return f"단계나 분야 {m['step']} {m['field']}"
    if set(m['sit']) - SIT or set(m['con']) - CON:
        return f"상황이나 내용 {m['sit']} {m['con']}"
    at = (m['made'] or {}).get('at')
    if at is not None and not re.fullmatch(r'\d{4}(-(0[1-9]|1[0-2]))?', str(at)):
        return f'날짜 {at}'
    if not str(m['url']).startswith('http') or len(m['does']) < 30:
        return '주소나 하는 일이 비었거나 짧다'
    gone = [e for e in m['els'] if not any(os.path.isdir(os.path.join(H, k, e)) for k in ('elements', 'frames'))]
    return '없는 요소 ' + ' '.join(gone) if gone else ''


def main():
    mine = [(os.path.basename(p), n, m) for p in sorted(glob.glob(os.path.join(H, 'teams', 'I', '*.jsonl'))) for n, m in read(p)]
    keep, drop, per = [], [], collections.Counter()
    for f, n, m in mine:
        why = problem(m)
        if not why:
            who = re.sub(r'\W', '', m['who'].split('(')[0]).lower()
            for k in keep:
                same = difflib.SequenceMatcher(None, k['does'], m['does'], autojunk=False).ratio()
                if k['id'] == m['id'] or same > .8 or (k['url'] == m['url'] and same > .55):
                    why = f"겹침 {k['id']} ({same:.2f})"
                    break
            if not why and per[who] >= 4:
                why = f"한 사람 네 줄 넘음 {m['who']}"
        if why:
            drop.append(f"{f}:{n} [{m.get('id')}] {why}")
        else:
            per[who] += 1
            keep.append(m)
    print(f'{len(mine)}줄 가운데 {len(keep)}줄 남음')
    print('\n'.join(drop))
    if '--write' in sys.argv:
        other = [m for _, m in read(OUT) if not str(m.get('by', '')).startswith('I팀')] if os.path.exists(OUT) else []
        with open(OUT, 'w', encoding='utf-8') as o:
            for m in other + keep:
                o.write(json.dumps(m, ensure_ascii=False) + '\n')
    c = lambda f: dict(collections.Counter(f(m) for m in keep).most_common())
    at = lambda m: str((m['made'] or {}).get('at') or '모름')
    print('단계', c(lambda m: m['step'])); print('분야', c(lambda m: m['field'])); print('자리', c(lambda m: m['by']))
    print('때', c(lambda m: at(m)[:4]), '| 여섯 달 안', sum('2026-06' <= at(m) < '2027' for m in keep), '| 안 본 것', sum(not m['seen'] for m in keep))


main()
