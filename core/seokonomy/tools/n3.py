#!/usr/bin/env python3
"""석코노미 새 화면(seokonomy/new/)이 읽는 새 글을 공개 칸에 놓는다.

  python3 core/seokonomy/tools/n3.py check <토>     대기 중인 새 글이 실릴 꼴인지 검사(원고는 바꾸지 않음)

- 대기: core/seokonomy/hold/<토>/n3.json (화면 자료 한 장. 새 글 네 탭 + 전망 + 바로 앞 호)
- 공개: core/seokonomy/issues/n3/<토>.json. weekly.py release가 v3 호를 공개할 때 put()을 부른다.
- 깊이는 잠근 v3 원고의 깊이 탭을 그대로 옮긴다. 깊이가 없는 얇은 호는 한 주 칼럼과 길목을 한 탭으로 이어 싣는다. 숫자 열쇠는 바로 앞 호의 열쇠와 겹치지 않게 머리에 cur_를 붙인다.
- 새 글이 없거나 꼴이 틀리면 놓지 않는다. 그러면 화면은 옛 화면으로 나간다. 되돌리는 법도 같다(공개된 n3 파일을 지움).
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
TOK = re.compile(r'\{\{(\w+)\}\}')
WHOLE = re.compile(r'\{\{\w+\}\}곳 중 \{\{\w+\}\}곳|\{\{\w+\}\} / \{\{\w+\}\}|\+?\{\{\w+\}\}(?:%p|%|곳|주|거래일|억 달러|달러)?')


def paths(root, sat):
    b = os.path.join(root, 'core', 'seokonomy')
    return os.path.join(b, 'hold', sat, 'n3.json'), os.path.join(b, 'issues', 'n3', f'{sat}.json')


def bad(d, no, sat):
    """실으면 안 되는 이유. 없으면 빈 목록."""
    if not isinstance(d, dict) or not isinstance(d.get('n3'), dict):
        return ['새 글(n3) 칸이 없음']
    n, out = d['n3'], []
    out += [f'{k} 칸이 없음' for k in ('must', 'only', 'reports', 'power') if not n.get(k)]
    out += [f'{k} 칸이 없음' for k in ('fore', 'tabs', 'nums', 'issues') if not d.get(k)]
    if n.get('no') != no:
        out.append(f"새 글은 제{n.get('no')}호, v3 원고는 제{no}호")
    if d.get('date', '') >= sat:
        out.append(f"함께 싣는 앞 호의 날짜({d.get('date')})가 이번 호({sat})보다 앞이 아님")
    if '시안' in json.dumps(d, ensure_ascii=False):
        out.append("'시안'이라는 말이 남음")
    return out


def thin(lk):
    """깊이가 없는 얇은 호: 한 주 칼럼 뒤에 길목을 이은 탭 하나. 둘 다 없으면 None.
    길목의 출처 번호는 한 주의 번호 뒤로 민다. 길목 절에는 of(글 제목)를 달아 화면이 어느 글인지 보인다."""
    a, b = (next((t for t in lk.get('tabs') or [] if t.get('id') == k), None) for k in ('week', 'next'))
    if not a or not b:
        return a or b
    top = max([r['n'] for r in a.get('refs') or []] or [0])

    def go(x):
        if isinstance(x, str):
            return re.sub(r'\[(\d+(?:,\s*\d+)*)\]', lambda m: '[' + ', '.join(str(int(n) + top) for n in m[1].split(',')) + ']', x)
        return [go(v) for v in x] if isinstance(x, list) else {k: go(v) for k, v in x.items()} if isinstance(x, dict) else x
    bl = go(b['blocks'])
    for x in bl:
        if x['t'] == 'h':
            x['of'] = b['title']
    refs = [*(a.get('refs') or []), *({**r, 'n': r['n'] + top} for r in b.get('refs') or [])]
    # 새 화면에는 두 칸 비교(pair)가 없어 왼쪽의 '지난주와 달라진 것'만 글 상자로 옮긴다. 오른쪽 성적표는 전망 탭이 맡는다
    al = [{'t': 'box', 'h': x['left']['h'], 'text': x['left']['items']} if x['t'] == 'pair' else x for x in a['blocks']]
    return {**a, 'blocks': [*al, {'t': 'h', 'text': b['title'], 'short': go(b['lead']), 'of': b['title']}, *bl], 'refs': refs}


def with_depth(d, lk):
    """잠근 v3의 깊이 탭을 새 글에 붙인다. 깊이가 없으면 한 주와 길목을 잇는다. 그것도 없으면 그대로."""
    t = next((t for t in lk.get('tabs') or [] if t.get('id') == 'depth'), None) or thin(lk)
    if not t:
        return d
    raw, nums = json.dumps(t, ensure_ascii=False), lk.get('nums') or {}
    miss = sorted({k for k in TOK.findall(raw) if k not in nums})
    if miss:
        raise ValueError(f'깊이의 숫자 열쇠가 원고에 없음 {miss[:5]}')
    seen = {}

    def show(k):
        v = nums[k]['d']
        return v.replace('-', '−') if re.match(r'^-\d', v) else v

    def one(m):
        # 원고는 부호와 단위를 토큰 밖에 적는다(+{{k}}%p). 화면은 토큰 안만 굵게 하고 + − 로 색을 정하니, 붙은 부호와 단위까지 한 덩이로 만든다
        ks, text = TOK.findall(m[0]), TOK.sub(lambda x: show(x[1]), m[0])
        base, n = 'cur_' + ks[-1], 2
        key = base
        while seen.get(key, text) != text:     # 같은 숫자를 다른 꼴로 쓴 자리는 열쇠를 따로
            key, n = f'{base}_{n}', n + 1
        seen[key] = d['nums'][key] = text
        return '{{' + key + '}}'
    d['n3']['deep'] = json.loads(WHOLE.sub(one, raw))
    d['gloss'] = {**(lk.get('gloss') or {}), **(d.get('gloss') or {})}
    return d


def put(root, sat, lk):
    """공개 칸에 놓는다. 돌려주는 값은 기록에 남길 한 줄. 예외를 밖으로 내지 않는다(v3 발행을 막지 않게)."""
    try:
        src, out = paths(root, sat)
        if not os.path.exists(src):
            return f'새 글 없음({sat}). 옛 화면으로 나감'
        d = json.load(open(src, encoding='utf-8'))
        why = bad(d, lk.get('issue'), sat)
        if why:
            return '새 글을 싣지 않음(옛 화면으로 나감): ' + ' / '.join(why)
        d = with_depth(d, lk)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out + '.tmp', 'w', encoding='utf-8') as f:
            json.dump(d, f, ensure_ascii=False, separators=(',', ':'), allow_nan=False)
        os.replace(out + '.tmp', out)
        return f"새 화면 공개 · core/seokonomy/issues/n3/{sat}.json · 깊이 {'있음' if d['n3'].get('deep') else '없음'}"
    except Exception as e:
        return f'새 글을 싣지 못함(옛 화면으로 나감): {type(e).__name__}: {str(e)[:200]}'


def drop(root, sat):
    """호를 내릴 때 새 글도 공개 칸에서 뺀다. 되올리면 put()이 다시 놓는다."""
    out = paths(root, sat)[1]
    if os.path.exists(out):
        os.remove(out)


if __name__ == '__main__':
    if len(sys.argv) != 3 or sys.argv[1] != 'check':
        sys.exit(__doc__)
    src = paths(ROOT, sys.argv[2])[0]
    d = json.load(open(src, encoding='utf-8'))
    hold = os.path.join(os.path.dirname(src), 'seokonomy.json')
    lk = json.load(open(hold, encoding='utf-8')) if os.path.exists(hold) else {'issue': d['n3'].get('no')}
    why = bad(d, lk.get('issue'), sys.argv[2])
    print('걸림: ' + ' / '.join(why) if why else '통과')
    sys.exit(1 if why else 0)
