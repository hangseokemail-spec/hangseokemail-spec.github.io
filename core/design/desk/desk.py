#!/usr/bin/env python3
"""디자인팀 검수 창구 — 맡긴 자리, 시한, 판정을 한 장(JSON)에 적고, 올려도 되는지 알려 준다. 쓰는 법 README.md.

  desk.py open  <번호> --app 이름 --size 작음|보통|큼 --maker 오퍼스 [--what 한 줄] [--first]
  desk.py ask   <번호> --seat 아스트라 [--by 부르는 세션]
  desk.py judge <번호> --seat 아스트라 --result 통과|반려 [--score 8.4] [--note 지적 한 줄]
  desk.py fixed <번호> [--note 고친 것]      반려를 고친 뒤. 앞 판정은 남기고 새 바퀴를 연다
  desk.py status                            열린 검수와 시한을 넘긴 자리, 이어받을 자리
  desk.py check <번호>                      0 = 올려도 됨, 1 = 아직
비공개 화면은 --box <seoks-ledger>/mail/design/in 을 붙여 비공개 장부에 둔다.
"""
import argparse, datetime as dt, glob, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
KST = dt.timezone(dt.timedelta(hours=9))
LIMIT = {'아스트라': 20, '네온': 20, '오퍼스': 20, '뮤즈': 40, '피클': 40}
NEXT = {'아스트라': ['네온', '오퍼스', '뮤즈'], '네온': ['아스트라', '오퍼스', '뮤즈'], '오퍼스': ['네온', '아스트라'],
        '뮤즈': ['네온', '오퍼스'], '피클': ['뮤즈', '오퍼스']}
NEED = {'작음': 1, '보통': 2, '큼': 3}      # 만든 자리를 뺀 통과 수


def now():
    return dt.datetime.now(KST).replace(microsecond=0)


def path(box, rid):
    if not rid or os.path.basename(rid) != rid:
        sys.exit('번호에는 폴더 표시를 쓸 수 없습니다')
    return os.path.join(box, rid + '.json')


def load(box, rid):
    with open(path(box, rid), encoding='utf-8') as f:
        return json.load(f)


def save(box, d):
    os.makedirs(box, exist_ok=True)
    with open(path(box, d['id']), 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
        f.write('\n')


def verdict(d):
    """(올려도 되나, 이유). 이번 바퀴의 판정만 센다."""
    seats = {s['seat']: s for s in d['seats'] if s['round'] == d['round']}
    bad = [k for k, s in seats.items() if s.get('result') == '반려']
    if bad:
        return False, '반려: ' + ', '.join(bad)
    ok = [k for k, s in seats.items() if s.get('result') == '통과']
    need = NEED[d['size']]
    if len(ok) < need:
        return False, f'통과 {len(ok)}곳, {need}곳이 필요'
    team = next((t for t in d.get('team', []) if t['round'] == d['round']), None)
    if not team:
        return False, '자리 통과 끝, 디자인팀 프로젝트의 확인이 남음'
    if team['result'] == '반려':
        return False, '반려: 디자인팀 프로젝트'
    return True, '통과 · ' + '·'.join(ok) + f' · 디자인팀 확인 · {d["size"]}'


def late(d, at):
    """시한을 넘긴 자리 [(자리, 넘긴 분, 이어받을 자리)]."""
    cur = [s for s in d['seats'] if s['round'] == d['round']]
    used = {s['seat'] for s in cur}
    out = []
    for s in cur:
        over = (at - dt.datetime.fromisoformat(s['asked'])).total_seconds() / 60 - LIMIT[s['seat']]
        if not s.get('result') and over > 0:
            nxt = next((n for n in NEXT[s['seat']] if n not in used), None)
            if nxt:
                used.add(nxt)
            out.append((s['seat'], int(over), nxt))
    return out


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument('cmd', choices=['open', 'ask', 'judge', 'team', 'fixed', 'status', 'check'])
    p.add_argument('id', nargs='?')
    p.add_argument('--box', default=os.path.join(HERE, 'box'))
    p.add_argument('--app')
    p.add_argument('--size', choices=list(NEED))
    p.add_argument('--maker', choices=list(LIMIT), default='오퍼스')
    p.add_argument('--what', default='')
    p.add_argument('--first', action='store_true', help='다른 검수보다 먼저 볼 것')
    p.add_argument('--seat', choices=list(LIMIT))
    p.add_argument('--by', default='')
    p.add_argument('--result', choices=['통과', '반려'])
    p.add_argument('--score', type=float)
    p.add_argument('--note', default='')
    a = p.parse_args(argv)
    at = now()
    if a.cmd == 'status':
        rows = []
        for f in glob.glob(os.path.join(a.box, '*.json')):
            with open(f, encoding='utf-8') as h:
                d = json.load(h)
            if not verdict(d)[0]:
                rows.append(d)
        rows.sort(key=lambda d: (not d.get('first'), d['opened']))
        for d in rows:
            print(f'{d["id"]} · {d["app"]} · {d["size"]} · {d["round"]}바퀴 · {verdict(d)[1]}')
            for seat, over, nxt in late(d, at):
                print(f'  {seat} 시한 {over}분 넘김. ' + (f'{nxt}에게 넘기세요' if nxt else '남은 자리가 없음. 올리지 말고 앞 화면을 둡니다'))
        if not rows:
            print('열린 검수 없음')
        return 0
    if not a.id:
        p.error('번호가 필요합니다')
    if a.cmd == 'open':
        if not a.app or not a.size:
            p.error('--app과 --size가 필요합니다')
        if os.path.exists(path(a.box, a.id)):
            p.error('이미 있는 번호입니다')
        d = {'id': a.id, 'app': a.app, 'size': a.size, 'maker': a.maker, 'what': a.what, 'first': a.first,
             'opened': at.isoformat(), 'round': 1, 'seats': []}
        save(a.box, d)
        print(f'열었습니다. 통과 {NEED[a.size]}곳이 필요합니다')
        return 0
    d = load(a.box, a.id)
    if a.cmd == 'check':
        ok, why = verdict(d)
        print(('디자인 검수: ' if ok else '아직 올리지 않습니다. ') + why)
        return 0 if ok else 1
    if a.cmd == 'team':
        if not a.result or not a.by:
            p.error('--result와 --by(디자인팀 프로젝트의 답이 있는 곳)가 필요합니다')
        if a.result == '반려' and not a.note:
            p.error('반려에는 무엇을 고칠지 --note로 적습니다')
        d['team'] = [t for t in d.get('team', []) if t['round'] != d['round']] + [
            {'round': d['round'], 'result': a.result, 'by': a.by, 'at': at.isoformat(), 'note': a.note}]
    elif a.cmd == 'fixed':
        d['round'] += 1
        d['fixed'] = d.get('fixed', []) + [{'at': at.isoformat(), 'note': a.note}]
    else:
        if not a.seat:
            p.error('--seat이 필요합니다')
        s = next((s for s in d['seats'] if s['seat'] == a.seat and s['round'] == d['round']), None)
        if s is None:
            s = {'seat': a.seat, 'round': d['round'], 'asked': at.isoformat(), 'by': a.by}
            d['seats'].append(s)
        elif a.cmd == 'ask':
            p.error('이번 바퀴에 이미 맡긴 자리입니다')
        if a.cmd == 'judge':
            if not a.result:
                p.error('--result가 필요합니다')
            if a.result == '반려' and not a.note:
                p.error('반려에는 무엇을 고칠지 --note로 적습니다')
            s.update(result=a.result, at=at.isoformat(), note=a.note)
            if a.score is not None:
                s['score'] = a.score
            if a.by:
                s['by'] = a.by
    save(a.box, d)
    print(verdict(d)[1])
    return 0


if __name__ == '__main__':
    sys.exit(main())
