#!/usr/bin/env python3
"""지적 장부. 석스님의 지적 하나를 규칙 하나와 확인법 하나로 바꿔 두고, 다시 나오면 확인법을 고치게 한다. 자료는 rules.json.

  rules.py list                       갈래마다 지금까지 몇 번 들었나, 규칙을 만든 뒤 다시 나온 것은 몇 번인가
  rules.py sheet [--field 금융|답변…]  검수 자리에 붙일 물음
  rules.py add   <이름> --said "말씀" --at "2026-12-28 22:03" --where 화면 --why 왜 --rule 규칙 --check 확인법
                 [--field 모두|금융|게임|아이|수업|답변] [--size 작음|보통|큼] [--kinds 큰\\ 빈칸,…]
  rules.py again <이름> --said "말씀" --at 때 --where 화면 --why "왜 못 막았나" --check "고친 확인법"
                 확인법이 그대로면 받지 않는다. 같은 확인법으로는 또 놓치기 때문이다
  rules.py other <이름> --where 화면 --state "상태"    같은 잘못이 있는 다른 화면
"""
import argparse, datetime as dt, json, os, sys

FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rules.json')
FIELDS = ['모두', '금융', '게임', '아이', '수업', '답변']      # 답변은 화면이 아니라 석스님께 드리는 글
SIZES = ['작음', '보통', '큼']
SEE = ['아이패드-클로드앱', '아이폰-390', '윈도우-1690']      # 기계로 재는 규칙이 적어도 봐야 하는 화면 크기(core/ui/gate/sizes.json의 이름)


def load(file=FILE):
    with open(file, encoding='utf-8') as f:
        return json.load(f)


def save(d, file=FILE):
    with open(file, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
        f.write('\n')


def pick(d, field, size='큼'):
    """그 분야와 크기의 화면이 통과해야 하는 규칙."""
    if field == '답변':
        return [r for r in d['rules'] if r['field'] == '답변']
    return [r for r in d['rules'] if r['field'] in ('모두', field) and SIZES.index(r['size']) <= SIZES.index(size)]


def ask(r, field):
    """검수 때 물을 문장. 분야마다 다듬은 문장이 있으면 그것을 쓴다."""
    return r.get('ask', {}).get(field, r['check'])


def back(r):
    """규칙을 만든 뒤에 다시 나온 횟수. 0이어야 한다."""
    return len(r.get('missed', []))


def main(argv=None):
    p = argparse.ArgumentParser(formatter_class=argparse.RawDescriptionHelpFormatter, description=__doc__)
    p.add_argument('cmd', choices=['list', 'sheet', 'add', 'again', 'other'])
    p.add_argument('id', nargs='?')
    for k in ('said', 'at', 'where', 'why', 'rule', 'check', 'kinds', 'state'):
        p.add_argument('--' + k, default='')
    p.add_argument('--part', choices=['look', 'tabs'], default='look')
    p.add_argument('--field', choices=FIELDS, default='모두')
    p.add_argument('--size', choices=SIZES, default='작음')
    p.add_argument('--file', default=FILE)
    a = p.parse_args(argv)
    d = load(a.file)
    if a.cmd == 'list':
        for r in sorted(d['rules'], key=lambda r: (-back(r), -len(r['said']))):
            print(f'{r["id"]} · 들은 말씀 {len(r["said"])}번 · 규칙 뒤 다시 나옴 {back(r)}번 · {r["how"]} · {r["rule"]}')
            for o in r['others']:
                print(f'  다른 화면: {o[0]} ({o[1]})')
        return 0
    if a.cmd == 'sheet':
        for r in pick(d, a.field):
            print(f'[{r["id"]}] {ask(r, a.field)}\n  들은 말씀: "{r["said"][-1][1]}" ({r["said"][-1][0]}, {r["said"][-1][2]})')
        return 0

    def need(*ks):
        lack = [k for k in ks if not getattr(a, k).strip()]
        if lack:
            p.error('빠진 것: ' + ', '.join('--' + k for k in lack))
    if not a.id:
        p.error('규칙 이름이 필요합니다')
    r = next((r for r in d['rules'] if r['id'] == a.id), None)
    if a.cmd == 'add':
        need('said', 'at', 'where', 'why', 'rule', 'check')
        if r:
            p.error('이미 있는 규칙입니다. 같은 갈래의 지적이 다시 나온 것이면 again을 씁니다')
        r = {'id': a.id, 'field': a.field, 'size': a.size, 'since': dt.date.today().isoformat(), 'said': [[a.at, a.said, a.where]],
             'why': a.why, 'rule': a.rule, 'how': '기계' if a.kinds else '물음', 'check': a.check, 'others': []}
        if a.kinds:
            r.update(kinds=[k.strip() for k in a.kinds.split(',')], part=a.part, sizes=r.get('sizes', SEE))
        d['rules'].append(r)
    elif not r:
        p.error('없는 규칙입니다: ' + a.id)
    elif a.cmd == 'other':
        need('where', 'state')
        r['others'] = [o for o in r['others'] if o[0] != a.where] + [[a.where, a.state]]
    else:
        need('said', 'at', 'where', 'why', 'check')
        if a.check.strip() == r['check'].strip():
            p.error('확인법이 그대로입니다. 그 확인법이 놓친 것이니 무엇을 다르게 볼지 고쳐 적습니다')
        r['said'].append([a.at, a.said, a.where])
        r['missed'] = r.get('missed', []) + [{'at': a.at, 'where': a.where, 'why': a.why, 'old': r['check']}]
        r['check'] = a.check
        r.pop('ask', None)      # 옛 확인법에서 나온 분야별 문장도 함께 버린다
        if a.kinds:
            r.update(how='기계', kinds=[k.strip() for k in a.kinds.split(',')], part=a.part, sizes=r.get('sizes', SEE))
    save(d, a.file)
    print(f'{r["id"]}: 들은 말씀 {len(r["said"])}번, 규칙 뒤 다시 나옴 {back(r)}번')
    return 0


if __name__ == '__main__':
    sys.exit(main())
