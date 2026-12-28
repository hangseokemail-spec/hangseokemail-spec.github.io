#!/usr/bin/env python3
"""디자인팀 검수 창구 — 맡긴 자리, 시한, 판정을 한 장(JSON)에 적고, 올려도 되는지 알려 준다. 쓰는 법 README.md.

  desk.py open  <번호> --app 이름 --size 작음|보통|큼 --field 금융|게임|아이|수업|모두 --say "전할 말 한 문장" --maker 오퍼스 [--what 한 줄] [--first]
  desk.py ask   <번호> --seat 아스트라 [--by 부르는 세션]
  desk.py judge <번호> --seat 아스트라 --result 통과|반려 [--score 8.4] [--note 지적 한 줄]
  desk.py mark  <번호> --rule 빈칸 --gate <out>/result.json            지적 장부(rules.json) 대조. 기계로 재는 규칙
  desk.py mark  <번호> --rule 예쁨 --seat 네온 --answer 예|아니오|해당없음 --proof "본 것"   묻는 규칙. 만든 자리는 답할 수 없다
  desk.py fixed <번호> [--note 고친 것]      반려를 고친 뒤. 앞 판정은 남기고 새 바퀴를 연다
  desk.py status                            열린 검수와 시한을 넘긴 자리, 이어받을 자리
  desk.py check <번호>                      0 = 올려도 됨, 1 = 아직
비공개 화면은 --box <seoks-ledger>/mail/design/in 을 붙여 비공개 장부에 둔다.
"""
import argparse, datetime as dt, glob, json, os, re, sys, unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rules

HERE = os.path.dirname(os.path.abspath(__file__))
KST = dt.timezone(dt.timedelta(hours=9))
OFF = os.path.join(HERE, 'RULES_OFF')      # 이 파일이 있으면 지적 장부로 막지 않는다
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
    book = [] if os.path.exists(OFF) else d.get('rules', [])
    marks = {m['rule']: m for m in d.get('marks', []) if m['round'] == d['round']}
    no = [k for k in book if k in marks and not marks[k]['ok']]
    if no:
        return False, '지적 장부에 걸림: ' + ', '.join(f'{k}({marks[k]["proof"]})' for k in no)
    left = [k for k in book if k not in marks]
    if left:
        return False, '지적 장부 대조가 남음: ' + ', '.join(left)
    team = next((t for t in d.get('team', []) if t['round'] == d['round']), None)
    if not team:
        return False, '자리 통과 끝, 디자인팀 프로젝트의 확인이 남음'
    if team['result'] == '반려':
        return False, '반려: 디자인팀 프로젝트'
    return True, '통과 · ' + '·'.join(ok) + (f' · 지적 장부 {len(book)}개 대조' if book else '') + f' · 디자인팀 확인 · {d["size"]}'


def gate(rule, file, since):
    """화면 검사 결과(result.json)를 읽어 (통과, 본 것). 앞 바퀴의 결과나 재지 않은 결과는 받지 않는다."""
    if dt.datetime.fromtimestamp(os.path.getmtime(file), KST) < since:
        sys.exit('이번 바퀴를 열기 전에 잰 결과입니다. 고친 화면을 다시 잽니다')
    with open(file, encoding='utf-8') as f:
        g = json.load(f)
    if g['infra'] or g['broken']:
        sys.exit('검사가 끝까지 돌지 못한 결과입니다. 다시 잽니다')
    # 어느 크기를 쟀는지는 같은 폴더에 남은 화면 그림의 이름으로 안다: <앱>-<엔진>-<크기>-탭0.jpg, <앱>-<엔진>-<크기>-0000.jpg
    pics = os.listdir(os.path.dirname(os.path.abspath(file)))
    for app in g['apps']:
        seen = {m[1] for m in (re.match(re.escape(app) + r'-(?:chromium|webkit)-(.+)-' + (r'탭\d+' if rule['part'] == 'tabs' else r'\d+') + r'\.jpg$', unicodedata.normalize('NFC', f)) for f in pics) if m}
        lack = [s for s in rule['sizes'] if s not in seen]
        if lack:
            sys.exit(f'{app}에서 재지 않은 크기: ' + ', '.join(lack))
    bad = [x for x in g['list'] if not x.get('once') and (x['k'] in rule['kinds'] or x['lv'] in rule['kinds'])]
    return not bad, f'{"·".join(g["apps"])} {g["screens"]}장, ' + (f'걸린 곳 {len(bad)}: ' + ' / '.join(f'{x["k"]} {x["a"]}' for x in bad[:3]) if bad else '걸린 곳 0')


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
    p.add_argument('cmd', choices=['open', 'ask', 'judge', 'mark', 'team', 'fixed', 'status', 'check'])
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
    p.add_argument('--field', choices=[f for f in rules.FIELDS if f != '답변'])
    p.add_argument('--say', default='', help='이 화면이 전할 말 한 문장. 만들기 전에 적는다')
    p.add_argument('--rule')
    p.add_argument('--gate', help='gate.js --out 폴더의 result.json')
    p.add_argument('--answer', choices=['예', '아니오', '해당없음'])
    p.add_argument('--proof', default='')
    p.add_argument('--rules', default=rules.FILE)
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
        if not a.app or not a.size or not a.field or not a.say.strip():
            p.error('--app, --size, --field, --say가 필요합니다')
        if os.path.exists(path(a.box, a.id)):
            p.error('이미 있는 번호입니다')
        d = {'id': a.id, 'app': a.app, 'size': a.size, 'maker': a.maker, 'what': a.what, 'first': a.first,
             'opened': at.isoformat(), 'round': 1, 'seats': [],
             'field': a.field, 'say': a.say, 'rules': [r['id'] for r in rules.pick(rules.load(a.rules), a.field, a.size)]}
        save(a.box, d)
        print(f'열었습니다. 통과 {NEED[a.size]}곳과 지적 장부 대조가 필요합니다: ' + ', '.join(d['rules']))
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
    elif a.cmd == 'mark':
        r = next((r for r in rules.load(a.rules)['rules'] if r['id'] == a.rule), None)
        if not r or a.rule not in d.get('rules', []):
            p.error('이 화면에 걸린 규칙이 아닙니다: ' + ', '.join(d.get('rules', [])))
        if a.gate:
            if r['how'] != '기계':
                p.error('기계로 잴 수 없는 규칙입니다. --seat, --answer, --proof로 답합니다')
            ok, proof = gate(r, a.gate, dt.datetime.fromisoformat((d.get('fixed') or [{'at': d['opened']}])[-1]['at']))
        else:
            if not a.seat or not a.answer or not a.proof.strip():
                p.error('--seat, --answer, --proof가 필요합니다. 물음: ' + rules.ask(r, d['field']))
            if a.seat == d['maker']:
                p.error('만든 자리는 제 화면의 물음에 답할 수 없습니다')
            if r['how'] == '기계' and a.answer != '해당없음':
                p.error('기계로 재는 규칙입니다. --gate로 결과를 넣습니다')
            ok, proof = a.answer != '아니오', f'{a.answer}: {a.proof}'
        d['marks'] = [m for m in d.get('marks', []) if (m['rule'], m['round']) != (a.rule, d['round'])] + [
            {'rule': a.rule, 'round': d['round'], 'ok': ok, 'by': a.seat or '화면 검사', 'proof': proof, 'at': at.isoformat()}]
        print(f'{a.rule}: ' + ('통과' if ok else '걸림') + f'. {proof}')
    elif a.cmd == 'fixed':
        d['round'] += 1
        if d.get('field'):      # 그사이 새로 들은 지적까지 본다
            d['rules'] = [r['id'] for r in rules.pick(rules.load(a.rules), d['field'], d['size'])]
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
