"""미래 정보가 섞이지 않는지 본다. 어떤 날짜로 물은 답은 그 뒤 시세가 없거나 엉뚱해도 같아야 한다.
   python3 ta/tests/test_asof.py [번호수]"""
import glob, json, os, random, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import data as D, engine as E, rules as R

random.seed(11)
HUB, N = D.HUB, int(sys.argv[1]) if len(sys.argv) > 1 else 300
D.POOL_ONLY = True                               # 저장소 안의 일봉만 쓴다
files = [f for f in sorted(glob.glob(os.path.join(HUB, 'chart/data/t/*.json')))]
tmp = tempfile.mkdtemp()
os.makedirs(os.path.join(tmp, 'chart/data/t'))


def answer(t, asof, raw=None):
    if raw is not None:
        with open(os.path.join(tmp, 'chart/data/t', t + '.json'), 'w') as f:
            json.dump(raw, f)
    D.HUB = HUB if raw is None else tmp
    try:
        o = E.signal(t, asof, with_bars=True)
    finally:
        D.HUB = HUB
    o.pop('computed_at', None)
    return o


same = prefix = 0
judged = set()
try:
    while same < N:
        f = random.choice(files)
        t, raw = os.path.basename(f)[:-5], json.load(open(f, encoding='utf-8'))
        c = raw['chart']
        if len(c['t']) < 270:
            continue
        i = random.randrange(255, len(c['t']) - 1)
        asof, keys = c['t'][i], [k for k in c if isinstance(c[k], list) and len(c[k]) == len(c['t'])]
        a = answer(t, asof)
        cut = {**raw, 'chart': {**c, **{k: c[k][:i + 1] for k in keys}}}
        bad = {**raw, 'chart': {**c, **{k: c[k][:i + 1] + [v * random.choice((.2, 5)) if isinstance(v, (int, float)) else v for v in c[k][i + 1:]] for k in keys}}}
        assert a == answer(t, asof, cut), (t, asof, '뒤를 자르면 달라짐')
        assert a == answer(t, asof, bad), (t, asof, '뒤를 바꾸면 달라짐')
        same += 1
        if 'verdict' in a:
            judged.add(a['detail']['numbers']['state'])
        x = [float(v) for v in c['c'] if v]
        k = random.randrange(255, len(x))
        assert R.states(x)[:k] == R.states(x[:k]), (t, k, '전체로 센 판정과 잘라서 센 판정이 다름')
        prefix += 1
finally:
    shutil.rmtree(tmp)
assert judged == {R.BUY, R.WAIT, R.EDGE, R.AVOID}, judged
print('통과', same, '번: 뒤를 자르거나 바꿔도 같은 답,', prefix, '번: 잘라서 센 판정도 같음')
