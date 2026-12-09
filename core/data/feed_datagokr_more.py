#!/usr/bin/env python3
"""공공데이터 승인 8개 중 새 넷을 풀에 — 지수시세·파생상품시세·주식배당·관세청 10일 잠정치 (B 일감 20261209-1550, O-hq-공공데이터3).

석스님 12/9 15:41 "내가 신청한건 이렇게 8개야..잘 활용해봐". 키는 서버 DATA_GO_KR_KEY 하나(값은 어디에도 안 씀).
나머지 넷(Itemtrade·nitemtrade = feed_industry.py, 주식시세 = kr_stocks.py, 증권상품시세 = feed_krx_etf.py)은 그대로.

짐작 주소 금지: 호출 주소는 ① data.go.kr 명세(md)에서 뽑은 오퍼레이션 이름 ② 같은 금융위 판에서 열린 규칙
(`1160100/<서비스>_V2/<오퍼레이션>_V2` — 12/8·12/9 서버 시험에서 증권상품·주식시세가 이 꼴만 200) 순서로 시험하고,
처음 '정상(00)'이 나온 조합을 core/data/datagokr_more/ops.json 에 적어 다음부터 그것만 쓴다.

    python3 core/data/feed_datagokr_more.py probe       # 명세 읽기 + 넷 한 번씩 → core/ops/probe_datagokr_more.json(이름·필드·건수만)
    python3 core/data/feed_datagokr_more.py daily       # 평일 14:20·예비 17:20 — 지수(첫날 3년)·파생(첫날 20영업일)·배당(첫날 5년)
    python3 core/data/feed_datagokr_more.py customs10   # 매월 1·2·11·12·21·22일 — 10일 잠정치(첫날 2016년부터), 새 구간이면 알림 카드

풀 자리(서버 장부 series/, 값은 서버에만 — 공공누리 4유형·배당 2유형: 원자료 재배포 금지, 허브엔 계산·해석만):
  krx_idx:<지수>        코스피·코스닥·코스피200·KRX300 종가, 파생지수 VKOSPI(코스피200 변동성지수), 채권 종합지수
  krx_deriv:<이름>      k200f_basis(최근월 선물 − 코스피200)·k200f_oi(미결제)·k200_pc_vol(옵션 풋÷콜 거래량)
  krx_div:<6자리>       보통주 주당 현금배당(날짜 = 배당 기준일) — 서버 data/krx_div/rows.jsonl 원본
  customs10:<품목>:<구간>  관세청 수출 주요품목 10일 누적(달러, 구간 10·20·M)
허브: core/data/datagokr_more/{ops,status,signals,customs10}.json — 상태·계산값(백분위·전년비 %)만.
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import feed  # noqa: E402
import ledger  # noqa: E402
from feed_krx_etf import http, key_forms, why_bad  # noqa: E402  (같은 키 모양·오류 이름)

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(HERE, 'datagokr_more')
CALLS = {'n': 0}
SRC_FSC = '공공데이터포털 금융위원회(공공누리 4유형 — 출처표시·상업적 이용 금지·변경 금지)'
SRC_DIV = '공공데이터포털 금융위원회_주식배당정보(공공누리 2유형)'
SRC_CUS = '공공데이터포털 관세청_수출 주요품목별 10일 단위 잠정치'

# 서비스마다: 명세 번호, 기관, 서비스 이름 후보, 오퍼레이션 후보(명세에서 찾은 것이 앞에 붙음), 시험 인자
APIS = {
    'idx_stock': {'spec': '15094807', 'org': '1160100', 'svc': ['GetMarketIndexInfoService_V2', 'service/GetMarketIndexInfoService'],
                  'ops': ['getStockMarketIndex_V2', 'getStockMarketIndex'], 'test': {'numOfRows': 3, 'idxNm': '코스피'}},
    'idx_deriv': {'spec': '15094807', 'org': '1160100', 'svc': ['GetMarketIndexInfoService_V2', 'service/GetMarketIndexInfoService'],
                  'ops': ['getDerivationProductMarketIndex_V2', 'getDerivationProductMarketIndex', 'getDerivativeProductMarketIndex_V2'],
                  'test': {'numOfRows': 50}},
    'idx_bond': {'spec': '15094807', 'org': '1160100', 'svc': ['GetMarketIndexInfoService_V2', 'service/GetMarketIndexInfoService'],
                 'ops': ['getBondMarketIndex_V2', 'getBondMarketIndex'], 'test': {'numOfRows': 50}},
    'fut': {'spec': None, 'org': '1160100', 'svc': ['GetDerivativeProductInfoService_V2', 'service/GetDerivativeProductInfoService'],
            'ops': ['getIndexFuturesPriceInfo_V2', 'getStockIndexFuturesPriceInfo_V2', 'getStockFuturesPriceInfo_V2', 'getStockFuturesPriceInfo'],
            'test': {'numOfRows': 5}},
    'opt': {'spec': None, 'org': '1160100', 'svc': ['GetDerivativeProductInfoService_V2', 'service/GetDerivativeProductInfoService'],
            'ops': ['getIndexOptionsPriceInfo_V2', 'getStockIndexOptionsPriceInfo_V2', 'getOptionsPriceInfo_V2', 'getOptionsPriceInfo'],
            'test': {'numOfRows': 5}},
    'div': {'spec': '15043284', 'org': '1160100', 'svc': ['GetStocDiviInfoService_V2', 'service/GetStocDiviInfoService'],
            'ops': ['getDiviInfo_V2', 'getDiviInfo'], 'test': {'numOfRows': 3}},
    'cus10': {'spec': '15157908', 'org': '1220000', 'svc': ['prlstMmUtPrviExpAcrs', 'PrlstMmUtPrviExpAcrs', 'prlstMmUtPrviExpAcrsService'],
              'ops': ['getPrlstMmUtPrviExpAcrsList', 'getPrlstMmUtPrviExpAcrs', 'getprlstMmUtPrviExpAcrsList'], 'test': {}, 'xml': True},
}
# 12/9 15:52 서버 시험(core/ops/probe_datagokr_1209.json): 지수 주가·파생지수, 배당 getDiviInfo_V2, 선물 getStockFuturesPriceInfo_V2 = 열림(200)
#   옵션 getOptionsPriceInfo_V2 = 시간 초과(주소 판정 못 함), 10일 잠정치 prlstMmUtPrviExpAcrs/getPrlstMmUtPrviExpAcrsList = 서비스 없음 → 명세에서 이름을 읽음
#   '주식선물'이 개별주 선물일 수 있어 지수 선물·옵션 이름을 앞에 둠(없으면 400 한 번으로 넘어감, 코스피200 줄이 없으면 state names_sample에 남김)
SPEC_EXTRA = ['15094808', '15094809']   # 파생상품시세 명세 번호 후보(제목에 '파생상품시세'가 있는 것만 씀)

IDX_WANT = {'kospi': ['코스피'], 'kosdaq': ['코스닥'], 'k200': ['코스피 200', '코스피200'], 'krx300': ['KRX 300', 'KRX300']}
VKOSPI_NAMES = ['코스피 200 변동성지수', '코스피200 변동성지수', 'VKOSPI', '변동성지수']
CUS_ITEMS = {'semi': '반도체', 'total': ['총계', '합계', '전체', '수출총액'], 'car': '승용차', 'ship': '선박', 'petro': '석유제품',
             'phone': '무선통신기기', 'comp': '컴퓨터주변기기', 'display': '디스플레이'}


def ops_path():
    return os.path.join(OUT, 'ops.json')


def load_ops():
    try:
        return json.load(open(ops_path(), encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def save_json(name, obj, indent=1):
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, name)
    open(p, 'w', encoding='utf-8').write(json.dumps(obj, ensure_ascii=False, indent=indent) + '\n')


# ---------------------------------------------------------------- 명세 읽기(공개 문서 — 키 없음)
def read_spec(num):
    """data.go.kr 명세 md에서 제목·호출 주소·오퍼레이션 이름·요청/응답 필드 이름만 뽑는다."""
    try:
        t = feed.get(f'https://www.data.go.kr/data/{num}/openapi.do?format=md', raw=True, tries=2, timeout=30).decode('utf-8', 'ignore')
    except Exception as e:  # noqa: BLE001
        return {'num': num, 'ok': False, 'why': str(e)[:120]}
    title = (re.findall(r'^#\s*(.+)$', t, re.M) or [''])[0].strip()
    urls = sorted(set(re.findall(r'apis\.data\.go\.kr/(\d{7}/[A-Za-z0-9_/]+)', t)))
    ops = sorted(set(re.findall(r'\b(get[A-Za-z0-9_]+)\b', t)))
    fields = sorted(set(re.findall(r'\|\s*([a-z][A-Za-z0-9]{2,30})\s*\|', t)))
    return {'num': num, 'ok': True, 'title': title[:80], 'urls': urls[:20], 'ops': ops[:40], 'fields': fields[:150], 'bytes': len(t)}


def spec_ops(specs, api):
    s = specs.get(APIS[api]['spec'] or '') or {}
    found = list(s.get('ops') or [])
    for u in s.get('urls') or []:
        found += [u.split('/')[-1]] if u.split('/')[-1].startswith('get') else []
    want = {'idx_stock': 'Stock', 'idx_deriv': 'Deriv', 'idx_bond': 'Bond', 'fut': 'Futures', 'opt': 'Option', 'div': 'Divi', 'cus10': ''}[api]
    return [o for o in dict.fromkeys(found) if want.lower() in o.lower()]


def spec_svcs(specs, api):
    s = specs.get(APIS[api]['spec'] or '') or {}
    out = []
    for u in s.get('urls') or []:
        parts = u.split('/')
        if parts[0] == APIS[api]['org'] and len(parts) >= 2:
            svc = '/'.join(parts[1:-1]) if parts[-1].startswith('get') else '/'.join(parts[1:])
            if svc:
                out.append(svc)
    return out


# ---------------------------------------------------------------- 호출
def parse(text, xml=False):
    """(resultCode, total, items) — JSON 또는 XML."""
    if not xml:
        try:
            j = json.loads(text)
            hd = j['response']['header']
            body = j['response'].get('body') or {}
            it = body.get('items')
            it = (it.get('item') if isinstance(it, dict) else it) or []
            if isinstance(it, dict):
                it = [it]
            return str(hd.get('resultCode')), int(body.get('totalCount') or 0), it
        except (ValueError, KeyError, TypeError):
            pass
    code = (re.findall(r'<resultCode>(.*?)</resultCode>', text) or [None])[0]
    if code is None:
        return None, 0, []
    items = []
    for blk in re.findall(r'<item>(.*?)</item>', text, re.S):
        items.append({k: v.strip() for k, v in re.findall(r'<([A-Za-z0-9_]+)>([^<]*)</\1>', blk)})
    tot = (re.findall(r'<totalCount>(\d+)</totalCount>', text) or [len(items)])[0]
    return code.strip(), int(tot), items


class Api:
    def __init__(self, name, specs=None):
        self.name, self.cfg = name, APIS[name]
        self.fixed = (load_ops().get(name) or {}).get('path')
        specs = specs or {}
        svcs = list(dict.fromkeys(spec_svcs(specs, name) + self.cfg['svc']))
        ops = list(dict.fromkeys(spec_ops(specs, name) + self.cfg['ops']))
        self.paths = [f"{self.cfg['org']}/{s}/{o}" for s in svcs for o in ops]
        self.errors = []

    def call(self, **params):
        xml = self.cfg.get('xml')
        q = dict(params)
        if not xml:
            q['resultType'] = 'json'
        paths = [self.fixed] + [x for x in self.paths if x != self.fixed] if self.fixed else self.paths
        for path in paths:
            for kf, k in key_forms():
                CALLS['n'] += 1
                code, text = http(f'https://apis.data.go.kr/{path}?serviceKey={k}&{urllib.parse.urlencode(q)}')
                rc, tot, items = parse(text, xml)
                if rc in ('00', '0', '000'):
                    if not self.fixed:
                        self.fixed = path
                        o = load_ops()
                        o[self.name] = {'path': path, 'key_form': kf, 'at': feed.now().isoformat(timespec='minutes')}
                        save_json('ops.json', o)
                    return {'total': tot, 'items': items}
                self.errors.append(f'{path}: {rc or why_bad(code, text)}'[:150])
                if 'NO_OPENAPI_SERVICE' in text or code == 404:
                    break   # 이 주소는 없음 — 키 모양 바꿔도 같다
            if self.fixed and path == self.fixed and rc not in (None,):
                return None   # 고정 주소가 정상 응답 꼴로 오류(자료 없음·인자) — 다른 주소로 새지 않음
        return None

    def pages(self, max_pages=40, rows=1000, **params):
        r = self.call(numOfRows=rows, pageNo=1, **params)
        if not r:
            return None
        out, page = list(r['items']), 1
        while len(out) < r['total'] and page < max_pages:
            page += 1
            nx = self.call(numOfRows=rows, pageNo=page, **params)
            if not nx or not nx['items']:
                break
            out += nx['items']
            time.sleep(0.2)
        return out


def num(v):
    try:
        return float(str(v).replace(',', '').strip())
    except (TypeError, ValueError):
        return None


def iso(d8):
    s = re.sub(r'\D', '', str(d8 or ''))
    return f'{s[:4]}-{s[4:6]}-{s[6:8]}' if len(s) >= 8 else None


def pick(row, *names):
    for n in names:
        if row.get(n) not in (None, ''):
            return row[n]
    return None


def state(name, val=None):
    p = os.path.join(ledger.root(), 'state', f'datagokr_{name}.json')
    if val is None:
        try:
            return json.load(open(p, encoding='utf-8'))
        except (OSError, ValueError):
            return {}
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(val, open(p, 'w', encoding='utf-8'), ensure_ascii=False)


def data_dir(name):
    p = os.path.join(os.environ.get('RUNNER_ROOT', '/srv/seoks'), 'data', name)
    os.makedirs(p, exist_ok=True)
    return p


# ---------------------------------------------------------------- 시험
def probe(a):
    now = feed.now()
    specs = {}
    for n in sorted({c['spec'] for c in APIS.values() if c['spec']} | set(SPEC_EXTRA)):
        specs[n] = read_spec(n)
    for n in SPEC_EXTRA:   # 파생상품시세 명세면 fut·opt의 명세로 씀
        if '파생상품시세' in (specs[n].get('title') or ''):
            APIS['fut']['spec'] = APIS['opt']['spec'] = n
    out = {'at': now.isoformat(timespec='minutes'), 'job': 'B 일감 20261209-1550', 'key': '있음' if key_forms() else '없음',
           'specs': specs, 'apis': {}}
    ym2 = (now.date().replace(day=1) - dt.timedelta(days=1)).strftime('%Y%m')
    for name, cfg in APIS.items():
        api = Api(name, specs)
        api.fixed = None
        params = dict(cfg['test'])
        if name == 'cus10':
            params.update(strtYymm=ym2, endYymm=now.strftime('%Y%m'))
        r = api.call(**params) if key_forms() else None
        items = (r or {}).get('items') or []
        names = sorted({str(pick(i, 'idxNm', 'itmsNm', 'stckIssuCmpyNm') or '') for i in items})[:15]
        out['apis'][name] = {'ok': r is not None, 'path': api.fixed, 'total': (r or {}).get('total'),
                             'fields': sorted({k for i in items for k in i}), 'names_sample': [x for x in names if x],
                             'tried': len(api.paths), 'errors': api.errors[-4:]}
    out['calls'] = CALLS['n']
    p = os.path.join(HUB, 'core', 'ops', 'probe_datagokr_more.json')
    open(p, 'w', encoding='utf-8').write(json.dumps(out, ensure_ascii=False, indent=1) + '\n')
    save_json('specs.json', {'at': out['at'], 'specs': specs})
    print('시험', {k: v['ok'] for k, v in out['apis'].items()}, 'calls', CALLS['n'])
    return 0 if any(v['ok'] for v in out['apis'].values()) else 1


def specs_saved():
    try:
        return json.load(open(os.path.join(OUT, 'specs.json'), encoding='utf-8')).get('specs') or {}
    except (OSError, ValueError):
        return {}


# ---------------------------------------------------------------- 지수
def put(sid, rows, **reg):
    n = ledger.put_series(sid, rows)
    ledger.register(sid, **reg)
    return n


def idx_rows(items, names):
    out = {}
    for i in items:
        nm = str(i.get('idxNm') or '').strip()
        if nm in names:
            d, v = iso(i.get('basDt')), num(i.get('clpr'))
            if d and v is not None:
                out[d] = v
    return out


def do_index(errs, specs):
    st = state('index')
    today = feed.now().date()
    first = not st.get('backfilled')
    begin = (today - dt.timedelta(days=365 * 3 + 7)) if first else (today - dt.timedelta(days=12))
    rng = {'beginBasDt': begin.strftime('%Y%m%d'), 'endBasDt': (today + dt.timedelta(days=1)).strftime('%Y%m%d')}
    kt = feed.now().isoformat(timespec='seconds')
    got, n = {}, 0
    api = Api('idx_stock', specs)
    for slug, names in IDX_WANT.items():
        rows = api.pages(idxNm=names[0], **rng)
        if rows is None:
            errs.append(f'idx {slug}: ' + (api.errors[-1] if api.errors else '실패'))
            break
        m = idx_rows(rows, names)
        if not m and len(names) > 1:
            m = idx_rows(api.pages(idxNm=names[1], **rng) or [], names)
        if m:
            got[slug] = m
            n += put(f'krx_idx:{slug}', [{'date': d, 'value': v, 'known_at': kt} for d, v in sorted(m.items())],
                     src='datagokr', unit='pt', freq='일', axis=['kr'], history='3년 백필(12/9)',
                     note=f'{names[0]} 종가 — {SRC_FSC}, T+1 13시 뒤. 야후·네이버 국내 지수의 둘째 원천(대조)')
    # 파생지수(VKOSPI) — 이름을 모르면 그날 전체에서 '변동성' 이름을 찾는다
    dapi = Api('idx_deriv', specs)
    vk_name = st.get('vkospi_name')
    if not vk_name:
        day = dapi.pages(max_pages=3, beginBasDt=(today - dt.timedelta(days=7)).strftime('%Y%m%d'), endBasDt=rng['endBasDt'])
        nm = sorted({str(i.get('idxNm') or '') for i in (day or [])})
        st['deriv_names'] = nm[:80]
        vk_name = next((x for want in VKOSPI_NAMES for x in nm if want in x and '레버리지' not in x and '인버스' not in x), None)
        st['vkospi_name'] = vk_name
    if vk_name:
        m = idx_rows(dapi.pages(idxNm=vk_name, **rng) or [], [vk_name])
        if m:
            got['vkospi'] = m
            n += put('krx_idx:vkospi', [{'date': d, 'value': v, 'known_at': kt} for d, v in sorted(m.items())],
                     src='datagokr', unit='pt', freq='일', axis=['kr', 'sentiment'], history='3년 백필(12/9)',
                     note=f'{vk_name}(한국판 VIX) — {SRC_FSC}. Wind 한국 심리·브리프 Front 한국 칸 재료(백분위만 공개)')
    else:
        errs.append('idx vkospi: 파생지수 이름 못 찾음 ' + (dapi.errors[-1] if dapi.errors else ''))
    # 채권지수 — 이름 목록만 적고 '종합' 총수익 하나를 계열로
    bapi = Api('idx_bond', specs)
    bname = st.get('bond_name')
    if not bname:
        day = bapi.pages(max_pages=3, beginBasDt=(today - dt.timedelta(days=7)).strftime('%Y%m%d'), endBasDt=rng['endBasDt'])
        nm = sorted({str(i.get('idxNm') or '') for i in (day or [])})
        st['bond_names'] = nm[:80]
        bname = next((x for x in nm if '종합' in x and '총수익' in x), None) or next((x for x in nm if '종합' in x), None)
        st['bond_name'] = bname
    if bname:
        m = idx_rows(bapi.pages(idxNm=bname, **rng) or [], [bname])
        if m:
            n += put('krx_idx:bond_total', [{'date': d, 'value': v, 'known_at': kt} for d, v in sorted(m.items())],
                     src='datagokr', unit='pt', freq='일', axis=['macro'], history='3년 백필(12/9)',
                     note=f'{bname} — {SRC_FSC}. 석코노미 매크로(채권) 재료')
    if got.get('kospi') and (not first or len(got['kospi']) > 500):
        st['backfilled'] = True
    state('index', st)
    return n, got, st


def pct_rank(vals, x):
    return round(sum(v <= x for v in vals) / len(vals) * 100) if vals else None


def signals(got):
    """허브에 둘 계산값 — VKOSPI 3년 백분위·5일 변화 방향(값 자체는 안 씀)."""
    out = {'at': feed.now().isoformat(timespec='minutes'), 'src': SRC_FSC + ' — 계산값만(원자료 재배포 금지)'}
    vk = sorted((ledger.get_series(['krx_idx:vkospi']).get('krx_idx:vkospi') or []), key=lambda r: r['date'])
    vals = [num(r['value']) for r in vk if num(r['value']) is not None]
    if len(vals) >= 60:
        cur = vals[-1]
        out['vkospi'] = {'asof': vk[-1]['date'], 'pct_3y': pct_rank(vals[-756:], cur),
                         'chg5d_dir': ('+' if cur > vals[-6] else '-' if cur < vals[-6] else '0') if len(vals) > 6 else None,
                         'band': '높음' if pct_rank(vals[-756:], cur) >= 80 else '낮음' if pct_rank(vals[-756:], cur) <= 20 else '보통',
                         'how': 'VKOSPI 종가의 최근 3년 백분위 — 80↑ 높음(공포)·20↓ 낮음(안심)'}
    return out


# ---------------------------------------------------------------- 파생(선물 베이시스·미결제·옵션 풋콜)
def _is_k200(nm):
    s = nm.replace(' ', '').upper()
    return ('코스피200' in s or 'KOSPI200' in s) and '미니' not in s and 'MINI' not in s and '위클리' not in s and '변동성' not in s


def deriv_day(fapi, oapi, d):
    ds = d.strftime('%Y%m%d')
    fut = fapi.pages(max_pages=10, basDt=ds)
    if not fut:
        return None
    k2 = [i for i in fut if _is_k200(str(pick(i, 'itmsNm', 'prdctNm') or ''))]
    if not k2:
        return {'n': len(fut), 'names': sorted({str(pick(i, 'itmsNm') or '') for i in fut})[:10]}
    front = max(k2, key=lambda i: num(pick(i, 'trqu', 'trdVol')) or 0)
    oi_key = next((k for k in front if re.search(r'opnint|unstl|unsetl|opIn|oi$', k, re.I)), None)
    res = {'fut_name': pick(front, 'itmsNm'), 'fut_close': num(pick(front, 'clpr', 'clsPrc')),
           'oi': num(front.get(oi_key)) if oi_key else None, 'oi_key': oi_key}
    opt = oapi.pages(max_pages=15, basDt=ds) if oapi else None
    if opt:
        c = p = 0.0
        for i in opt:
            nm = str(pick(i, 'itmsNm', 'prdctNm') or '')
            if not _is_k200(nm):
                continue
            v = num(pick(i, 'trqu', 'trdVol')) or 0
            if re.search(r'(^|\s)C(\s|$)|콜|CALL', nm, re.I):
                c += v
            elif re.search(r'(^|\s)P(\s|$)|풋|PUT', nm, re.I):
                p += v
        res['pc_vol'] = round(p / c, 3) if c else None
    return res


def do_deriv(errs, specs, idx):
    st = state('deriv')
    fapi, oapi = Api('fut', specs), Api('opt', specs)
    today = feed.now().date()
    back = 28 if not st.get('backfilled') else 5
    k200 = (idx or {}).get('k200') or {r['date']: num(r['value']) for r in (ledger.get_series(['krx_idx:k200']).get('krx_idx:k200') or [])}
    kt = feed.now().isoformat(timespec='seconds')
    basis, oi, pc, n, days = [], [], [], 0, 0
    d = today
    for _ in range(back):
        d -= dt.timedelta(days=1)
        if d.weekday() >= 5 or d.isoformat() in st.get('done', []):
            continue
        r = deriv_day(fapi, oapi if days < 5 else None, d)
        if r is None:
            if fapi.errors and not fapi.fixed:
                errs.append('deriv: ' + fapi.errors[-1])
                break
            continue
        if 'fut_close' not in r:
            st['names_sample'] = r.get('names')
            continue
        days += 1
        k = k200.get(d.isoformat())
        if r.get('fut_close') is not None and k:
            basis.append({'date': d.isoformat(), 'value': round(r['fut_close'] - k, 2), 'known_at': kt})
        if r.get('oi') is not None:
            oi.append({'date': d.isoformat(), 'value': r['oi'], 'known_at': kt})
        if r.get('pc_vol') is not None:
            pc.append({'date': d.isoformat(), 'value': r['pc_vol'], 'known_at': kt})
        st.setdefault('done', []).append(d.isoformat())
        st['oi_key'], st['fut_name'] = r.get('oi_key'), r.get('fut_name')
    reg = dict(src='datagokr', freq='일', axis=['kr', 'sentiment'], history='20영업일 백필(12/9)')
    if basis:
        n += put('krx_deriv:k200f_basis', basis, unit='pt', note=f'코스피200 최근월 선물 − 현물(콘탱고 +·백워데이션 −) — {SRC_FSC}', **reg)
    if oi:
        n += put('krx_deriv:k200f_oi', oi, unit='계약', note=f'코스피200 최근월 선물 미결제약정 — {SRC_FSC}', **reg)
    if pc:
        n += put('krx_deriv:k200_pc_vol', pc, unit='배', note=f'코스피200 옵션 풋÷콜 거래량 — 한국 쏠림 지표 후보(빠른 트랙) — {SRC_FSC}', **reg)
    st['done'] = sorted(set(st.get('done', [])))[-60:]
    if days:
        st['backfilled'] = True
    state('deriv', st)
    return n, {'days': days, 'fut_ok': fapi.fixed is not None, 'opt_ok': oapi.fixed is not None, 'oi_key': st.get('oi_key')}


# ---------------------------------------------------------------- 배당
def do_div(errs, specs):
    st = state('div')
    api = Api('div', specs)
    today = feed.now().date()
    spans = []
    if not st.get('backfilled'):
        for y in range(today.year - 5, today.year + 1):
            spans.append((f'{y}0101', f'{y}1231'))
    else:
        spans.append(((today - dt.timedelta(days=21)).strftime('%Y%m%d'), (today + dt.timedelta(days=1)).strftime('%Y%m%d')))
    dirp = data_dir('krx_div')
    rawp = os.path.join(dirp, 'rows.jsonl')
    seen = set()
    if os.path.exists(rawp):
        for ln in open(rawp, encoding='utf-8'):
            seen.add(ln.strip())
    new, fields, ok_spans = [], set(), 0
    for b, e in spans:
        rows = api.pages(max_pages=60, beginBasDt=b, endBasDt=e)
        if rows is None:
            errs.append('div: ' + (api.errors[-1] if api.errors else '실패'))
            break
        ok_spans += 1
        for r in rows:
            fields |= set(r)
            ln = json.dumps(r, ensure_ascii=False, sort_keys=True)
            if ln not in seen:
                seen.add(ln)
                new.append(ln)
    if new:
        with open(rawp, 'a', encoding='utf-8') as f:
            f.write('\n'.join(new) + '\n')
    # 종목별 계열: 보통주 주당 현금배당(필드 이름은 명세·첫 응답에서 — 아래 후보 중 있는 것)
    kt = feed.now().isoformat(timespec='seconds')
    per, n = {}, 0
    amt_k = next((k for k in ('stckGenrDvdnAmt', 'stckGenrCashDvdnAmt', 'cashDvdnAmt', 'dvdnAmt') if k in fields), None)
    day_k = next((k for k in ('dvdnBasDt', 'stckDvdnBasDt', 'dvdnBsDt', 'basDt') if k in fields), None)
    for ln in new:
        r = json.loads(ln)
        isin = str(r.get('isinCd') or '')
        code = isin[3:9] if isin.startswith('KR') and len(isin) == 12 else None
        v, d = num(r.get(amt_k)) if amt_k else None, iso(r.get(day_k)) if day_k else None
        if code and v and d:
            per.setdefault(code, {})[d] = v
    for code, m in per.items():
        n += ledger.put_series(f'krx_div:{code}', [{'date': d, 'value': v, 'known_at': kt} for d, v in sorted(m.items())])
    if per:
        ledger.register('krx_div:<6자리>', src='datagokr', unit='원/주', freq='배당마다', axis=['kr'], history='5년 백필(12/9)',
                        note=f'보통주 주당 현금배당(날짜 = 배당 기준일) — {SRC_DIV}. 원본 서버 data/krx_div/rows.jsonl. 쓰는 곳: Stock 국내 개별주 총수익 보정·자산관리사 연간 배당 대조·노후 설계 배당 칸')
    if ok_spans == len(spans) and not st.get('backfilled'):
        st['backfilled'] = True
    st.update(fields=sorted(fields)[:60], amt_key=amt_k, day_key=day_k)
    state('div', st)
    return n, {'new_rows': len(new), 'codes': len(per), 'amt_key': amt_k, 'day_key': day_k, 'raw_total': len(seen)}


def daily(a):
    now = feed.now()
    if not key_forms():
        feed.report('datagokr-more', False, why='DATA_GO_KR_KEY 없음')
        return 1
    specs = specs_saved()
    errs, parts = [], {}
    n_idx, got, ist = do_index(errs, specs)
    parts['index'] = {'rows_added': n_idx, 'series': sorted(got), 'vkospi_name': ist.get('vkospi_name'), 'bond_name': ist.get('bond_name')}
    try:
        n_d, dinfo = do_deriv(errs, specs, got)
        parts['deriv'] = dict(dinfo, rows_added=n_d)
    except Exception as e:  # noqa: BLE001
        errs.append(f'deriv: {type(e).__name__}: {e}'[:150])
    try:
        n_v, vinfo = do_div(errs, specs)
        parts['div'] = dict(vinfo, rows_added=n_v)
    except Exception as e:  # noqa: BLE001
        errs.append(f'div: {type(e).__name__}: {e}'[:150])
    save_json('signals.json', signals(got))
    ok = bool(got)
    st = {'at': now.isoformat(timespec='minutes'), 'ok': ok, 'calls': CALLS['n'], 'parts': parts, 'errors': errs[:8],
          'ops': {k: v.get('path') for k, v in load_ops().items()},
          'about': '값은 서버 장부에만(공공누리 4유형·2유형 — 원자료 재배포 금지). 여기는 상태·이름·건수. 규칙 core/data/PRICES.md'}
    save_json('status.json', st)
    feed.report('datagokr-more', ok, calls=CALLS['n'], index=parts.get('index'), deriv=parts.get('deriv'), div=parts.get('div'),
                errors=len(errs), error_sample=errs[:4])
    return 0 if ok else 1


# ---------------------------------------------------------------- 관세청 10일 잠정치
def cus_fields(items):
    """이름 칸(값에 '반도체'), 구간 칸, 금액 칸을 응답에서 찾는다."""
    keys = sorted({k for i in items for k in i})
    name_k = next((k for k in keys if any('반도체' in str(i.get(k, '')) for i in items)), None)
    amt_k = next((k for k in keys if re.search(r'expdlr|expamt|dlr|amt', k, re.I) and not k.lower().endswith('rt')), None)
    rest = [k for k in keys if k not in (name_k, amt_k)]

    def few(k):   # 구간·연월 칸은 값 종류가 적고 숫자만은 아니다(구간) / 6자리 연월
        return len({str(i.get(k, '')) for i in items}) <= 6
    per_k = next((k for k in rest if re.search(r'prd|term|pd|unit|dd|seq|div|gb|cd', k, re.I) and few(k)
                  and any(re.search(r'10|20|월|말|M', str(i.get(k, ''))) for i in items)), None)
    ym_k = next((k for k in rest if k != per_k and re.search(r'yymm|ym$|year|priod|period|title', k, re.I)
                 and any(re.fullmatch(r'\D*\d{4}\D?\d{2}\D*', str(i.get(k, ''))) for i in items)), None)
    return {'keys': keys, 'name': name_k, 'period': per_k, 'ym': ym_k, 'amt': amt_k}


def per_norm(v):
    s = str(v)
    if re.search(r'월|말|M|31|30|28|29', s) and not re.search(r'1\s*[~\-]\s*(10|20)\b', s):
        return 'M'
    m = re.search(r'(10|20)', s)
    return m.group(1) if m else None


def customs10(a):
    now = feed.now()
    if not key_forms():
        feed.report('customs10', False, why='DATA_GO_KR_KEY 없음')
        return 1
    api = Api('cus10', specs_saved())
    st = state('cus10')
    today = now.date()
    if not st.get('backfilled'):
        spans = [(f'{y}01', f'{y}12') for y in range(2016, today.year)] + [(f'{today.year}01', today.strftime('%Y%m'))]
    else:
        prev = (today.replace(day=1) - dt.timedelta(days=1))
        spans = [(prev.replace(year=prev.year - 1).strftime('%Y%m'), today.strftime('%Y%m'))]
    items, errs = [], []
    for b, e in spans:
        r = api.pages(max_pages=20, strtYymm=b, endYymm=e)
        if r is None:
            errs.append(f'{b}: ' + (api.errors[-1] if api.errors else '실패'))
            if not api.fixed:
                break
            continue
        items += r
    if not items:
        feed.report('customs10', False, why=(errs[-1] if errs else '자료 없음')[:160], calls=CALLS['n'])
        save_json('customs10.json', {'at': now.isoformat(timespec='minutes'), 'ok': False, 'errors': errs[-4:], 'calls': CALLS['n']})
        return 1
    f = cus_fields(items)
    raw = data_dir('customs10')
    open(os.path.join(raw, 'last.json'), 'w', encoding='utf-8').write(json.dumps(items, ensure_ascii=False))
    kt = now.isoformat(timespec='seconds')
    table = {}   # (slug, period) -> {yyyy-mm: 달러}
    for i in items:
        nm = str(i.get(f['name']) or '')
        ym = re.sub(r'\D', '', str(i.get(f['ym']) or ''))[:6] if f['ym'] else ''
        per = per_norm(i.get(f['period'])) if f['period'] else 'M'
        v = num(i.get(f['amt'])) if f['amt'] else None
        if len(ym) != 6 or not per or v is None:
            continue
        for slug, want in CUS_ITEMS.items():
            ws = want if isinstance(want, list) else [want]
            if any(nm.strip() == w or (slug != 'total' and w in nm) for w in ws):
                table.setdefault((slug, per), {})[f'{ym[:4]}-{ym[4:]}'] = v
    n = 0
    for (slug, per), m in table.items():
        n += ledger.put_series(f'customs10:{slug}:{per}', [{'date': d + '-01', 'value': v, 'known_at': kt} for d, v in sorted(m.items())])
    if table:
        ledger.register('customs10:<품목>:<구간>', src='customs', unit='달러', freq='10일', axis=['semi', 'macro'], history='2016년부터(12/9)',
                        note=f'수출 주요품목 10일 누적(구간 10=1~10일·20=1~20일·M=월) — {SRC_CUS}. 매월 11·21·다음 달 1일 발표. 가장 빠른 반도체 실물 숫자')
        st['backfilled'] = True
    # 계산값 — 반도체: 최신 구간 전년비·전월 같은 구간 대비·10→20→월 가속도·전체 대비 비중
    calc = {}
    semi = {per: m for (s, per), m in table.items() if s == 'semi'}
    tot = {per: m for (s, per), m in table.items() if s == 'total'}
    latest = None
    for per in ('M', '20', '10'):
        for ym in sorted(semi.get(per, {}), reverse=True)[:1]:
            if latest is None or (ym, {'10': 0, '20': 1, 'M': 2}[per]) > (latest[0], {'10': 0, '20': 1, 'M': 2}[latest[1]]):
                latest = (ym, per)
    if latest:
        ym, per = latest
        m = semi[per]
        ly = f'{int(ym[:4]) - 1}{ym[4:]}'
        pm = (dt.date(int(ym[:4]), int(ym[5:]), 1) - dt.timedelta(days=1)).strftime('%Y-%m')
        yoy = (m[ym] / m[ly] - 1) * 100 if m.get(ly) else None
        mom = (m[ym] / m[pm] - 1) * 100 if m.get(pm) else None
        acc = {}
        for p2 in ('10', '20', 'M'):
            s2 = semi.get(p2, {})
            if s2.get(ym) and s2.get(ly):
                acc[p2] = round((s2[ym] / s2[ly] - 1) * 100, 1)
        share = round(m[ym] / tot[per][ym] * 100, 1) if tot.get(per, {}).get(ym) else None
        calc = {'asof': ym, 'period': {'10': '1~10일', '20': '1~20일', 'M': '월 전체'}[per], 'semi_yoy': round(yoy, 1) if yoy is not None else None,
                'semi_vs_prev_month_same_span': round(mom, 1) if mom is not None else None, 'semi_yoy_by_span': acc, 'semi_share': share}
        key = f'{ym}:{per}'
        if st.get('last_key') != key:
            st['last_key'] = key
            calc['new'] = True
            card(calc, key)
    state('cus10', st)
    out = {'at': now.isoformat(timespec='minutes'), 'ok': True, 'path': api.fixed, 'fields': f, 'series': sorted(f'{s}:{p}' for s, p in table),
           'semi': calc, 'calls': CALLS['n'], 'errors': errs[-4:], 'src': SRC_CUS + ' — 계산값(%)만'}
    save_json('customs10.json', out)
    feed.report('customs10', True, calls=CALLS['n'], series=len(table), asof=calc.get('asof'), period=calc.get('period'), errors=len(errs))
    return 0


def card(calc, key):
    """발표 알림 카드(소화 카드 풀, thr memory-cycle) — 브리프 핫이슈 후보. 같은 구간은 한 번."""
    if calc.get('semi_yoy') is None:
        return
    d = '+' if calc['semi_yoy'] >= 0 else '-'
    nums = [{'what': f"반도체 수출 {calc['period']} 전년비", 'v': calc['semi_yoy'], 'u': '%', 'date': calc['asof']}]
    if calc.get('semi_vs_prev_month_same_span') is not None:
        nums.append({'what': '전월 같은 구간 대비', 'v': calc['semi_vs_prev_month_same_span'], 'u': '%', 'date': calc['asof']})
    if calc.get('semi_share') is not None:
        nums.append({'what': '전체 수출 중 반도체 비중', 'v': calc['semi_share'], 'u': '%', 'date': calc['asof']})
    c = {'event_id': f'calc:customs10:{key}', 'type': 'event', 'cls': '산업',
         'claim': f"한국 반도체 수출 {calc['asof']} {calc['period']} 잠정치 전년비 {calc['semi_yoy']:+.1f}% — 월 확정치보다 먼저 나온 실물 숫자",
         'title': '관세청 10일 단위 수출 잠정치(반도체)', 'grade': 'A', 'src_key': 'series:customs10',
         'src': [{'name': '관세청 수출 주요품목별 10일 단위 잠정치(공공데이터포털)', 'grade': 'A', 'src_key': 'series:customs10'}],
         'known_at': feed.now().isoformat(timespec='seconds'), 'axis': ['semi'], 'thr': ['memory-cycle'],
         'syms': ['MU', 'SMH'], 'inds': ['memory'], 'nums': nums, 'hits': [{'to': 'semi.kr_exp', 'dir': d}],
         'valid_until': (feed.now().date() + dt.timedelta(days=12)).isoformat(), 'by': 'code:feed_datagokr_more'}
    try:
        import digest
        digest.put_cards([c])
    except Exception as e:  # noqa: BLE001
        print('카드 실패', type(e).__name__, e)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=['probe', 'daily', 'customs10'])
    a = ap.parse_args()
    sys.exit({'probe': probe, 'daily': daily, 'customs10': customs10}[a.mode](a))


if __name__ == '__main__':
    main()
