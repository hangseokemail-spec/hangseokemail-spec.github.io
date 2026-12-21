#!/usr/bin/env python3
"""제미나이가 받아 온 액티브 ETF 빈칸 4개(RISE 2·HANARO 2) 보유 → 원장 집 파일 (12/20 석스님 "이빠진 것처럼 계속 비워두지 말고").

흐름: 서버 gemchat-daily-late(화~토 06:20)가 daily/ETF빈칸.md로 일감 → 제미나이 매시간 작업이 운용사 화면에서 받아 결과 문서
→ gemchat-pull이 허브 core/agents/gemchat/out/<YYYYMMDD>-ETF빈칸.md → 이 줍기(etf-gem-fill 07:35)가 ```json 덩어리를 읽어
원장 snap/etf/home/<집>-<기준일>.json(RISE 중계 파일과 같은 모양: house·source·date·etfs{코드:{names{isin:이름}, rows[[isin,수량,비중,금액]]}})을 만든다.
- 이미 같은 날 집 파일(석스님 컴퓨터·드라이브 중계)이 있으면 그 ETF는 건드리지 않는다(컴퓨터 원천이 먼저).
- ISIN이 빠진 줄이 있는 ETF는 쓰지 않는다(us_changes가 ISIN으로 종목을 잇기 때문) — 상태 줄에 까닭.
- 기준일이 바로 앞 한국 거래일보다 옛날이면 쓰지 않는다.
  python3 gem_fill.py --ledger <seoks-ledger> --hub <허브> [--day YYYYMMDD] [--dry]
"""
import argparse, datetime as dt, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import home_days   # 12/21: us_changes는 집 파일의 days 칸만 읽음

KST = dt.timezone(dt.timedelta(hours=9))
CODES = {'0176E0': 'RISE', '495940': 'RISE', '461340': 'HANARO', '0219Z0': 'HANARO'}


def prev_kr_day(today, hub):
    try:
        cal = json.load(open(os.path.join(hub, 'core', 'calendar.json'), encoding='utf-8'))
        cl = (cal.get('kr') or {}).get('closed') or []
        closed = set(x if isinstance(x, str) else x.get('date', '') for x in (cl.keys() if isinstance(cl, dict) else cl))
    except (OSError, ValueError):
        closed = set()
    d = today - dt.timedelta(days=1)
    while d.weekday() >= 5 or d.isoformat() in closed:
        d -= dt.timedelta(days=1)
    return d


def parse(md):
    m = re.search(r'```json\s*(\{.*?\})\s*```', md, re.S) or re.search(r'(\{\s*"made_for".*\})', md, re.S)
    if not m:
        raise ValueError('결과에 json 덩어리 없음')
    return json.loads(m.group(1))


def num(v):
    if isinstance(v, (int, float)):
        return v
    s = re.sub(r'[,%\s원]', '', str(v or ''))
    try:
        return float(s)
    except ValueError:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--hub', required=True)
    ap.add_argument('--day')
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    today = dt.datetime.strptime(a.day, '%Y%m%d').date() if a.day else dt.datetime.now(KST).date()
    src = os.path.join(a.hub, 'core', 'agents', 'gemchat', 'out', f'{today:%Y%m%d}-ETF빈칸.md')
    if not os.path.exists(src):
        fixed = home_days.fix_dir(a.ledger, a.dry)
        print(json.dumps({'ok': True, 'skip': '제미나이 결과 아직 없음', 'want': os.path.basename(src), 'days_added': fixed}, ensure_ascii=False))
        return 0
    want = prev_kr_day(today, a.hub)
    data = parse(open(src, encoding='utf-8').read())
    home = os.path.join(a.ledger, 'snap', 'etf', 'home')
    os.makedirs(home, exist_ok=True)
    by_house, rep = {}, {}
    for code, house in CODES.items():
        e = (data.get('etfs') or {}).get(code) or {}
        rows, bd = e.get('rows') or [], str(e.get('base_date') or '')[:10]
        if not rows:
            rep[code] = '빈칸(' + str(e.get('note') or '못 받음')[:60] + ')'
            continue
        try:
            bdd = dt.date.fromisoformat(bd)
        except ValueError:
            rep[code] = f'기준일 읽기 실패({bd})'
            continue
        if bdd < want:
            rep[code] = f'기준일 {bd} < {want}'
            continue
        if any(not str(r.get('isin') or '').strip() for r in rows):
            rep[code] = 'ISIN 빠진 줄 있음'
            continue
        f = os.path.join(home, f'{house}-{bdd:%Y%m%d}.json')
        have = {}
        if os.path.exists(f):
            try:
                have = json.load(open(f, encoding='utf-8'))
            except ValueError:
                have = {}
        if code in (have.get('etfs') or {}):
            rep[code] = '집 파일에 이미 있음(컴퓨터 원천 먼저)'
            continue
        names = {str(r['isin']).strip(): str(r.get('name') or '').strip() for r in rows}
        rr = [[str(r['isin']).strip(), num(r.get('qty')), num(r.get('weight')), num(r.get('amount'))] for r in rows]
        doc = by_house.setdefault(f, have or {'house': house, 'source': '운용사 홈페이지(제미나이 작업, etf-gem-fill)', 'date': f'{bdd:%Y%m%d}', 'etfs': {}})
        doc.setdefault('etfs', {})[code] = {'names': names, 'rows': rr, 'days': {f'{bdd:%Y%m%d}': rr}, 'via': 'gemini', 'source_url': e.get('source_url') or ''}
        rep[code] = f'씀 {len(rr)}줄 {bd}'
    if not a.dry:
        for f, doc in by_house.items():
            json.dump(doc, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    # 12/21: 컴퓨터·중계가 쓴 집 파일에도 us_changes가 읽는 days 칸을 붙인다(07:45 us_changes 앞)
    fixed = home_days.fix_dir(a.ledger, a.dry)
    print(json.dumps({'ok': True, 'want': want.isoformat(), 'etfs': rep, 'files': [os.path.basename(f) for f in by_house], 'days_added': fixed}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
