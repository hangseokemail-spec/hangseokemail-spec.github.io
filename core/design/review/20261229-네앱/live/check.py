"""TOP100 첫 화면 자료 검사. python3 check.py data.json [--release]
그림이 이야기와 어긋나거나 그림이 둘이 되는 것을 막는다. --release는 원문과 대조하지 않은 숫자가 있어도 막는다(앱에 넣기 전)."""
import json, re, sys

KINDS = {'columns': 1, 'updown': 2, 'change': 1, 'peers': 1, 'stages': 1}        # 그림 하나가 받칠 수 있는 마디 수
TRADE = re.compile(r'매수|매도|사세요|파세요|담을|사야|팔아야|추천')


def clauses(s):
    return [c.strip() for c in s.split(',') if c.strip()]


def going(a, b):
    return 'up' if b > a else 'down' if b < a else 'flat'


def look(it):
    bad, c, st, now = [], it.get('chart'), it.get('stat'), it['now']['text']
    if not isinstance(c, dict):
        return ['그림은 하나여야 한다']
    if c.get('kind') not in KINDS:
        return [f"모르는 그림 {c.get('kind')}"]
    if isinstance(st, list):
        return ['큰 숫자는 한 줄이어야 한다']
    parts, said = clauses(now), list(c.get('proves') or []) + ([st.get('proves')] if st else [])
    if len(parts) > 2:
        bad.append('지금 생각은 두 마디까지')
    if not c.get('proves') or len(c['proves']) > KINDS[c['kind']]:
        bad.append('그림이 받치는 마디(proves)가 없거나 너무 많다')
    if sorted(map(str, said)) != sorted(parts):
        bad.append(f'받치지 않은 마디나 없는 마디가 있다: 생각 {parts}, 받친 것 {said}')
    for s in [now, (it.get('before') or {}).get('text', ''), it['next']['what'], c['caption']] + ([st['words']] if st else []):
        if TRADE.search(s):
            bad.append(f'투자 의견으로 읽힌다: {s}')
    if st and (len(re.findall(r'\d[\d.,]*', st['value'])) > 1 and '~' not in st['value'] or len(st['words']) > 32):
        bad.append('큰 숫자는 값 하나와 32자 안쪽의 말')
    if st and st.get('dir') == 'down' and not (st.get('arrow') or st['value'][0] in '−-'):
        bad.append('내린 값에는 ▼나 −')
    # 그림의 모양과 말의 방향
    rows = {'columns': [c.get('values')], 'change': [c.get('values')], 'updown': [c.get('up'), c.get('down')], 'peers': [], 'stages': [[c.get('from'), c.get('to')]]}[c['kind']]
    if any(not r or any(not isinstance(v, (int, float)) for v in r) for r in rows):
        return bad + ['빈 값이 있다. 자료가 없는 분기가 끼면 이 그림을 쓰지 않는다']
    if rows and [going(r[-2], r[-1]) for r in rows] != c.get('says'):
        bad.append(f"그림의 마지막 값이 가는 쪽이 말(says {c.get('says')})과 다르다")
    if c['kind'] in ('columns', 'updown'):
        ms = [int(m[:4]) * 12 + int(m[5:]) for m in c['months']]
        if len(ms) < 5 or any(len(r) != len(ms) for r in rows):
            bad.append('분기는 다섯 이상이고 달과 값의 수가 같아야 한다')
        if any(not 2 <= b - a <= 4 for a, b in zip(ms, ms[1:])):
            bad.append('빠진 분기가 있다')
        if min(rows[0]) < 0:
            bad.append('0보다 작은 값은 change나 updown의 아래쪽에')
        if c['months'][-1] > it['now']['date'][:7]:
            bad.append('마지막 분기가 생각을 적은 날보다 뒤다')
    if c['kind'] == 'change' and (len(c['values']) != len(c['names']) or not 2 <= len(c['values']) <= 4):
        bad.append('증가율은 둘에서 넷, 이름의 수와 같게')
    if c['kind'] == 'peers':
        r = c['rows']
        if not 2 <= len(r) <= 5 or r[0]['n'] != it['name'] or any(not (x['v'] or 0) > 0 for x in r):
            bad.append('견주는 회사는 제 회사를 맨 앞에 두고 둘에서 다섯, 값은 0보다 크게')
        if c.get('band') and not (c['band'][0] < c['band'][1] and c.get('bandName')):
            bad.append('과거 범위의 값과 이름')
    if c['kind'] == 'stages':
        if not 3 <= len(c['steps']) <= 5 or not 0 <= c['to'] < len(c['steps']) or not -1 <= c['from'] < len(c['steps']) or c['from'] == c['to']:
            bad.append('계단은 셋에서 다섯, 앞 자리와 지금 자리가 달라야 한다')
    if not c.get('alt'):
        bad.append('그림을 말로 옮긴 글(alt)')
    if it.get('before') and it['before']['date'] >= it['now']['date']:
        bad.append('그때 생각이 지금 생각보다 앞이어야 한다')
    if not it.get('numbers'):
        bad.append('원문과 대조할 숫자 목록(numbers)')
    return bad


def main(file, release=False):
    d, stop = json.load(open(file, encoding='utf-8')), 0
    for it in d['items']:
        for b in look(it):
            stop += 1
            print(f"막음 {it['name']}: {b}")
        left = [n for n in it.get('numbers', []) if not all((n.get('original') or {}).get(k) for k in ('doc', 'url', 'date')) or not n['original']['url'].startswith('https://')]
        for n in left:
            print(f"대조 전 {it['name']}: {n['what']} = {n['value']}")
        stop += len(left) if release else 0
    print(f'막음 {stop}. 검사가 못 보는 것 하나: 굵은 문장을 가리고 그림만 봐도 같은 결론이 나오는지 만들지 않은 자리에 묻는다.')
    return stop


if __name__ == '__main__':
    sys.exit(1 if main(sys.argv[1], '--release' in sys.argv) else 0)
