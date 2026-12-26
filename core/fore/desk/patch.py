"""석스님 컴퓨터에서 새 시세가 오지 않을 때: 앞서 받은 압축 파일 뒤에 허브의 종가를 이어 붙인다.

  python3 core/fore/desk/patch.py <앞의 fore_data.zip> <기준일> <나올 zip> [손.json]

허브 main의 stock/data/px는 미국 장이 끝난 날 아침 7시쯤(한국시간) 서버가 새로 쓴다. 거기 없는 넷(BZ=F, KRW=X, ^IRX, ^TNX)은 손.json에
{"^TNX": [["2026-12-24", 5.01]], ...}처럼 적고 출처를 함께 남긴다. 예보에 쓰는 종목이 기준일까지 오지 않으면 멈춘다."""
import csv
import datetime as dt
import io
import json
import os
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__)); HUB = os.path.join(HERE, '..', '..', '..')
sys.path.insert(0, os.path.join(HERE, '..')); import engine  # noqa: E402


def hub(t):
    """허브의 [(날짜, 종가)]와 배당 {날짜: 금액}."""
    p = os.path.join(HUB, 'stock', 'data', 'px', ('IDX_' + t[1:] if t[0] == '^' else t) + '.json')
    if not os.path.exists(p):
        return [], {}
    j = json.load(open(p, encoding='utf-8')); f = lambda n: dt.date(n // 10000, n // 100 % 100, n % 100); day = f(int(j['d0'])); out = [(str(day), j['c'][0])]  # noqa: E731
    for g, c in zip(j['dd'], j['c'][1:]):
        day += dt.timedelta(g); out.append((str(day), c))
    return out, {str(f(int(a))): b for a, b in j.get('dv') or []}


def main(old, asof, new, hand=None):
    H = json.load(open(hand, encoding='utf-8')) if hand else {}; late = []; z = zipfile.ZipFile(old); need = set(engine.tickers())
    with zipfile.ZipFile(new, 'w', zipfile.ZIP_DEFLATED) as w:
        for n in z.namelist():
            s = z.read(n).decode()
            if n.startswith('y/'):
                k = n[2:-4]; t = '^' + k[1:] if k[0] == '_' else k.replace('-F', '=F').replace('-X', '=X'); R = list(csv.DictReader(io.StringIO(s))); end = R[-1]['date']
                got, dv = hub(t); more = [v for v in (H.get(t) or got) if end < v[0] <= asof]; same = dict(got).get(end)
                if same and abs(same / float(R[-1]['close']) - 1) > .005:
                    raise SystemExit(f'{t}: {end} 종가가 다르다({R[-1]["close"]} 대 {same}). 분할이 있었는지 볼 것')
                for d, c in more:
                    if d in dv:                       # 배당락이면 그 앞의 조정 종가를 모두 낮춘다
                        q = 1 - dv[d] / float(R[-1]['close'])
                        for r in R:
                            r['adjclose'] = round(float(r['adjclose'] or r['close']) * q, 5)
                    R.append({'date': d, 'high': '', 'low': '', 'close': c, 'adjclose': c})
                if t in need and R[-1]['date'] != asof:
                    late.append(f'{t}({R[-1]["date"]})')
                b = io.StringIO(); x = csv.DictWriter(b, ['date', 'high', 'low', 'close', 'adjclose'], lineterminator='\n'); x.writeheader(); x.writerows(R); s = b.getvalue()
            w.writestr(n, s)
    if late:
        os.remove(new); raise SystemExit(f'{asof}까지 오지 않은 것: {", ".join(late)}. 손.json에 적을 것')
    print(new, '마지막 날', asof)


if __name__ == '__main__':
    main(*sys.argv[1:])
