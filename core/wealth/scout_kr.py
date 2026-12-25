"""국내에 상장된 미국·글로벌 주식 ETF 훑기 — 연금·ISA·IRP가 읽어 볼 명단(JUDGE.md 22절). scout.py가 부르고 결과는 scout.json의 etf 칸에 들어간다.

회사 후보와 같은 뜻이다. 명단은 추천이 아니고, 자리는 지난 가격으로만 정한다. 보수, 담긴 회사, 바꾸는 규칙은 여기 없으므로 회의에서 운용사 자료로 확인한다.
한쪽으로 쏠리지 않게 갈래(반도체, 전력, 바이오 …)마다 앞선 둘씩 올리고, 나스닥100·반도체 ETF와 얼마나 같이 움직였는지를 함께 적는다.
"""
import datetime as dt
import json
import os
import re
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.dirname(os.path.dirname(HERE))
ACCOUNTS, NDX, SEMI = ['a5', 'a6', 'a7', 'a8', 'a9'], '379810', '381180'      # 견주는 잣대: 나스닥100 ETF, 필라델피아반도체 ETF
MIN_WON, PER, HALF, YEAR = 5e10, 2, 120, 240      # 순자산 500억 원 이상, 갈래마다 올리는 수, 반년과 1년으로 치는 거래일
ABROAD = re.compile(r'미국|나스닥|S&P|글로벌|필라델피아|테슬라|엔비디아|애플|알파벳|구글|팔란티어|브로드컴|다우존스|버크셔')
NOT = re.compile(r'레버리지|인버스|2X|국채|미국채|회사채|채권|하이일드|금리|머니마켓|혼합|커버드콜|달러선물|배출권|버퍼|목표헤지|자산배분|멀티에셋|TIF|비중전환|GOLD|코스닥글로벌|K-글로벌|삼성전자|KODEX 200|한국고배당|코리아|차이나글로벌|한국형|(?:원유|WTI|가스|금|은|구리|콩|옥수수|밀|농산물|원자재|팔라듐)\s*선물|[금은]\s*현물', re.I)
MIX = re.compile(r'혼합')      # 주식과 채권을 섞은 것 — IRP에서만 함께 본다
GROUPS = (('반도체', r'반도체|메모리|DRAM|HBM|MLCC|팹리스|파운드리'), ('전력·원자력', r'전력|원자력|SMR|GRID|인프라|에너지|천연가스|원유|수소|유틸리티|연료전지'),
          ('우주·방산', r'우주|방산|항공|드론'), ('로봇·자율주행', r'로봇|로보|휴머노이드|자율주행|모빌리티|피지컬|전기차'),
          ('바이오·의료', r'바이오|헬스|의료|메디컬|비만|파마|의약|치매'), ('양자컴퓨팅', r'양자'), ('광통신', r'광통신'),
          ('AI·소프트웨어', r'소프트웨어|사이버|보안|클라우드|에이전|플랫폼|LLM|인공지능|AI'), ('배당·가치', r'배당|가치|캐시카우|리츠|퀄리티|인컴'),
          ('큰 기술 회사', r'빅테크|테크|서학개미|초대형|TOP'), ('시장 전체', r'나스닥|S&P|다우|러셀|MSCI'))
SKIP = re.compile(dict(GROUPS)['배당·가치'])      # 석스님이 원하지 않는 쪽(목적의 wont). 갈래는 이름의 앞선 낱말로 정해져 '반도체고배당'을 놓치므로 이름 전체에서 따로 봄


def group(name):
    return next((g for g, r in GROUPS if re.search(r, name)), '그 밖')


def same(name):
    """운용사와 환헤지만 다른 같은 상품을 하나로 보는 이름."""
    x = re.sub(r'\(.*?\)|\bINDXX\b|\bPlus\b|플러스|\+|선물', '', name.split(' ', 1)[-1])
    return re.sub(r'\s', '', x).upper()


def pick(rows, held=()):
    """전체 ETF [[코드, 이름, 값, 순자산]] → (훑을 것 {코드: (이름, 순자산, 섞은 것인가, 후보가 될 수 있나)}). 같은 상품은 순자산이 큰 하나만. 가진 것은 늘 재지만, 담을 수 없는 것이면 새 후보에는 올리지 않는다."""
    out, seen = {}, set()
    for r in sorted((r for r in rows if isinstance(r, list) and len(r) > 3 and isinstance(r[3], (int, float))), key=lambda r: -r[3]):
        t, name, won, mix = str(r[0]), str(r[1]), r[3], bool(MIX.search(str(r[1])))
        good = bool(ABROAD.search(name) and won >= MIN_WON and not SKIP.search(name) and not NOT.search(name.replace('혼합', '').replace('미국채', '').replace('채권', '') if mix else name))
        key = same(name)
        if t in held or t in (NDX, SEMI) or good and key not in seen:
            out[t] = (name, won, mix, good)
            if good:
                seen.add(key)
    return out


def measure(px, base, semi):
    """[(날짜, 값)] → 반년·1년 수익률, 1년 최대 낙폭(1년이 안 됐으면 fall은 비우고 그동안의 낙폭을 fall_short에), 잣대 둘과의 상관. 날이 모자란 칸은 비운다."""
    px, ret = px[-YEAR - 1:], lambda p: {(a[0], b[0]): b[1] / a[1] - 1 for a, b in zip(p, p[1:])}      # 하루가 빠진 쪽의 이틀 치를 다른 쪽의 하루 치와 견주지 않게 시작일과 끝나는 날이 모두 같은 것만
    v = [x[1] for x in px]
    out = {'days': len(v), 'half': None, 'year': None, 'fall': None, 'with_ndx': None, 'with_semi': None}
    if len(v) > HALF:
        out['half'] = round((v[-1] / v[-HALF - 1] - 1) * 100, 1)
        top, low = v[0], 0
        for x in v:
            top = max(top, x)
            low = min(low, x / top - 1)
        out['fall' if len(v) > YEAR else 'fall_short'] = round(low * 100, 1)
        mine = ret(px)
        for k, other in (('with_ndx', ret(base)), ('with_semi', ret(semi))):
            both = sorted(set(mine) & set(other))
            a, b = [mine[d] for d in both], [other[d] for d in both]
            if len(both) >= HALF - 10 and st.pstdev(a) and st.pstdev(b):
                out[k] = round(st.correlation(a, b), 2)
    if len(v) > YEAR:
        out['year'] = round((v[-1] / v[0] - 1) * 100, 1)
    return out


def order(m):
    """{코드: 잰 것} → 앞선 순. 반년과 1년 수익률의 순위를 평균 낸다(1년이 안 된 것은 반년만)."""
    def rank(k):
        v = sorted(x[k] for x in m.values() if x[k] is not None)
        return {t: sum(y <= x[k] for y in v) / len(v) * 100 for t, x in m.items() if x[k] is not None}
    h, y = rank('half'), rank('year')
    s = {t: st.mean([q[t] for q in (h, y) if t in q]) for t in h}
    return sorted(s, key=lambda t: (-s[t], t)), s


def prices(codes, now):
    sys.path.insert(0, os.path.join(HUB, 'core', 'data'))
    import prices as PR
    got = PR.get_daily([c + '.KS' for c in codes], since=(now.date() - dt.timedelta(days=400)).isoformat(), app='wealth', now=now)
    out = {}
    for c in codes:
        b = got.get(c + '.KS')
        if b and not getattr(b, 'stale', True):
            out[c] = [(r['date'], r.get('adjclose') or r['close']) for r in b if r.get('close')]
    return out


def build(hub, held=(), now=None, read=prices):
    """→ (etf 칸, 원천 상태)"""
    try:
        with open(os.path.join(hub, 'stock', 'data', 'kr_all.json'), encoding='utf-8') as f:
            d = json.load(f)
        made = dt.datetime.fromisoformat(d['updated'].replace('Z', '+00:00'))
        rows = d['etfs']
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None, {'ok': False, 'why': '국내 ETF 명단을 읽지 못함'}
    if not dt.timedelta() <= now - made < dt.timedelta(days=5) or len(rows) < 800:
        return None, {'ok': False, 'why': '국내 ETF 명단이 낡았거나 모자람', 'at': d['updated']}
    names = pick(rows, held)
    px = read(sorted(names), now)
    if NDX not in px or SEMI not in px or len(px) < len(names) * .7:
        return None, {'ok': False, 'why': f'국내 ETF의 값을 {len(names)}개 가운데 {len(px)}개만 받음', 'at': d['updated']}
    m = {t: measure(p, px[NDX], px[SEMI]) for t, p in px.items()}
    look = lambda t, s=None: {'t': t, 'name': names[t][0], 'group': group(names[t][0]), 'won': round(names[t][1] / 1e8), **m[t], **({'s': round(s)} if s is not None else {})}      # noqa: E731

    def top(mix, per):
        line, s = order({t: x for t, x in m.items() if names[t][2] is mix and names[t][3]})
        n, out = {}, []
        for t in line:
            g = group(names[t][0])
            n[g] = n.get(g, 0) + 1
            if n[g] <= per:
                out.append(look(t, s[t]))
        return out
    young = sorted(t for t in m if m[t]['half'] is None and t not in held)
    out = {'accounts': ACCOUNTS, 'name': '은퇴할 때까지 15년 동안 불릴 돈', 'note': '자리는 지난 가격으로만 정함. 추천이 아니고, 보수와 담긴 회사는 운용사 자료로 확인할 것. won은 순자산(억 원), fall은 1년 최대 낙폭, fall_short는 1년이 안 된 상품의 days 동안의 낙폭(1년과 견주지 말 것), with_는 함께 움직인 정도(1이면 똑같이)',
           'names': top(False, PER), 'mix': top(True, PER), 'held': {t: look(t) if t in m else None for t in held}, 'young': [[t, names[t][0]] for t in young]}
    if not out['names']:
        return None, {'ok': False, 'why': '조건에 맞는 국내 ETF 후보가 하나도 없음', 'at': d['updated']}
    return out, {'ok': all(t in m for t in held), 'at': max(p[-1][0] for p in px.values()), 'n': len(px), 'lost': sorted(set(names) - set(px)), **({} if all(t in m for t in held) else {'why': '가진 ETF 가운데 값을 못 받은 것이 있음'})}
