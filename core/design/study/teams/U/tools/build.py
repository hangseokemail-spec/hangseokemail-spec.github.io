#!/usr/bin/env python3
"""공간 카드를 한 화면으로 모은다. build.py — teams/U/index.html, sources/U.jsonl, teams/U/methods.jsonl을 다시 만든다."""
import glob, hashlib, html, json, os, re

U = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = os.path.dirname(os.path.dirname(U))
FIELD = {'app': '앱', 'ppt': '발표', 'game': '게임', 'mag': '지면'}
ZONE = {'kr': '한국', 'ea': '일본과 중국', 'eu': '유럽', 'na': '북미', 'sa': '중남미와 아프리카', 'me': '중동과 인도',
        'ex': '전시장', 'st': '무대', 'rt': '가게와 실내', 'land': '조경', 'kid': '놀이터와 학교', 'way': '길과 계단'}


def rows(pattern):
    for p in sorted(glob.glob(os.path.join(U, pattern))):
        z = re.sub(r'^methods-', '', os.path.basename(p)[:-6])
        for line in open(p, encoding='utf-8'):
            if line.strip():
                yield z, json.loads(line)


def page():
    e = html.escape
    cards = [json.load(open(p, encoding='utf-8')) for p in sorted(glob.glob(os.path.join(S, 'elements', 'u-*', 'card.json')))]
    out = []
    for z, name in ZONE.items():
        mine = [c for c in cards if c['id'].split('-')[1] == z]
        out.append(f'<section><h2>{name}</h2><div class="g">')
        for c in mine:
            d = '../../elements/' + c['id'] + '/'
            award = f'<p class="a">{e(c["award"])}</p>' if c.get('award') else ''
            out.append(
                f'<article data-f="{c["field"]}"><div class="p"><a href="../../view.html?{c["id"]}"><img src="{d}demo.jpg" alt="{e(c["name"])} 견본" width="1366" height="1024" loading="lazy"></a>'
                f'<img src="{d}principle.svg" alt="{e(c["site"])} 짜임 그림" width="1000" height="750" loading="lazy"></div>'
                f'<h3>{e(c["name"])}</h3><p class="s"><a href="{e(c["url"])}">{e(c["site"])}</a></p>{award}'
                f'<p>{e(c["why"])}</p><p><b>{FIELD[c["field"]]}</b> {e(c["use"])}</p></article>')
        out.append('</div></section>')
    tpl = open(os.path.join(U, 'tools', 'page.html'), encoding='utf-8').read()
    btn = ''.join(f'<button data-k="{k}" aria-pressed="false">{v} {sum(c["field"] == k for c in cards)}</button>' for k, v in FIELD.items())
    open(os.path.join(U, 'index.html'), 'w', encoding='utf-8').write(
        tpl.replace('{{N}}', str(len(cards))).replace('{{BTN}}', btn).replace('{{LIST}}', '\n'.join(out)))
    return len(cards)


def lines(path, items):
    with open(path, 'w', encoding='utf-8') as f:
        f.writelines(json.dumps(i, ensure_ascii=False) + '\n' for i in items)


def sources():
    """훑은 곳 가운데 직접 본 것만. 좋은 점이 적혀 있어 나중에 다시 찾아갈 수 있다."""
    got, out = set(), []
    for z, r in rows('survey/*.jsonl'):
        u = r.get('url', '')
        if not r.get('seen') or not u or u in got:
            continue
        got.add(u)
        out.append({'id': f'u-{z}-see-' + hashlib.md5(u.encode()).hexdigest()[:8], 'kind': 'see', 'url': u, 'name': r['name'],
                    'who': r.get('who', ''), 'country': r.get('where') or '모름', 'era': str(r.get('year') or '모름'), 'zone': '공간 ' + ZONE[z],
                    'why': r.get('best', ''), 'award': r.get('award', ''), 'picked': bool(r.get('keep')), 'seen': True,
                    'license': '보기만', 'by': 'U팀 ' + z})
    lines(os.path.join(S, 'sources', 'U.jsonl'), out)
    return len(out)


def methods():
    out = [r for _, r in rows('methods-*.jsonl')]
    lines(os.path.join(U, 'methods.jsonl'), out)
    return len(out)


if __name__ == '__main__':
    print('카드', page(), '볼 곳', sources(), '방법', methods())
