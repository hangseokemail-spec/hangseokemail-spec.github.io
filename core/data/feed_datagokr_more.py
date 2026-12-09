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
import hashlib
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
              'ops': ['getPrlstMmUtPrviExpAcrsList', 'getPrlstMmUtPrviExpAcrs', 'getprlstMmUtPrviExpAcrsList'], 'test': {'numOfRows': 10, 'pageNo': 1}, 'xml': True},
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
    with open(p + '.tmp', 'w', encoding='utf-8') as f:   # 두 번째 시각(12/9): 반쯤 쓴 JSON을 읽지 않게 임시 파일 → 바꿔 끼움
        f.write(json.dumps(obj, ensure_ascii=False, indent=indent) + '\n')
    os.replace(p + '.tmp', p)


def mask(t):
    """오류 문자열에서 키 가리기 — 공개 허브·feeds/status.json에 들어가는 모든 오류는 이걸 지난다."""
    t = re.sub(r'(serviceKey=)[^&\s\'"<>]+', r'\1***', str(t))
    for _, k in key_forms():
        t = t.replace(k, '***').replace(urllib.parse.unquote(k), '***')
    return t


# ---------------------------------------------------------------- 명세 읽기(공개 문서 — 키 없음)
def read_spec(num):
    """data.go.kr 명세 md에서 제목·호출 주소·오퍼레이션 이름·요청/응답 필드 이름만 뽑는다."""
    try:
        t = feed.get(f'https://www.data.go.kr/data/{num}/openapi.do?format=md', raw=True, tries=2, timeout=30).decode('utf-8', 'ignore')
    except Exception as e:  # noqa: BLE001
        return {'num': num, 'ok': False, 'why': str(e)[:120]}
    title = (re.findall(r'^#\s*(.+)$', t, re.M) or [''])[0].strip()
    urls = sorted({u.rstrip('/') for u in re.findall(r'apis\.data\.go\.kr/(\d{7}/[A-Za-z0-9_/]+)', t)})
    ops = sorted(set(re.findall(r'\b(get[A-Z][A-Za-z0-9_]+)\b', t)))
    fields = sorted(set(re.findall(r'\|\s*([a-z][A-Za-z0-9]{2,30})\s*\|', t)))
    return {'num': num, 'ok': True, 'title': title[:80], 'urls': urls[:20], 'ops': ops[:40], 'fields': fields[:150], 'bytes': len(t)}


def spec_for(specs, api):
    n = APIS[api]['spec']
    if not n and api in ('fut', 'opt'):   # 파생상품시세 명세 번호 — 저장된 명세 제목으로 다시 찾음(probe와 daily가 다른 프로세스)
        n = next((k for k, v in specs.items() if '파생상품시세' in (v.get('title') or '')), None)
    return specs.get(n or '') or {}


def spec_ops(specs, api):
    s = spec_for(specs, api)
    found = [u.split('/')[-1] for u in s.get('urls') or [] if u.split('/')[-1].startswith('get')] + list(s.get('ops') or [])
    want = {'idx_stock': 'stock', 'idx_deriv': 'deriv', 'idx_bond': 'bond', 'fut': 'futures', 'opt': 'option', 'div': 'divi', 'cus10': 'exp'}[api]
    return [o for o in dict.fromkeys(found) if want in o.lower() and 'element' not in o.lower()][:6]


def spec_svcs(specs, api):
    out = []
    for u in spec_for(specs, api).get('urls') or []:
        parts = u.strip('/').split('/')
        if parts[0] == APIS[api]['org'] and len(parts) >= 2:
            svc = '/'.join(parts[1:-1]) if parts[-1].startswith('get') else '/'.join(parts[1:])
            if svc:
                out.append(svc)
    return out


# ---------------------------------------------------------------- 호출
def parse(text, xml=False):
    """(resultCode, total, items) — JSON 또는 XML(ElementTree 먼저 — CDATA·엔티티, 깨지면 정규식)."""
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
    try:
        import xml.etree.ElementTree as ET
        root = ET.fromstring(text.strip().encode('utf-8'))
        code = root.findtext('.//resultCode')
        if code is not None:
            items = [{c.tag: (c.text or '').strip() for c in it} for it in root.iter('item')]
            tot = root.findtext('.//totalCount')
            return code.strip(), int(tot) if tot and tot.strip().isdigit() else len(items), items
    except Exception:  # noqa: BLE001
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
        saved = load_ops().get(name) or {}
        self.fixed, self.kf = saved.get('path'), saved.get('key_form')
        specs = specs or {}
        svcs = list(dict.fromkeys(spec_svcs(specs, name) + self.cfg['svc']))
        ops = list(dict.fromkeys(spec_ops(specs, name) + self.cfg['ops']))
        self.paths = [f"{self.cfg['org']}/{s}/{o}" for s in svcs for o in ops]
        self.errors = []
        self.incomplete = False   # pages()가 total보다 적게 받았으면 True — 백필 완료로 치지 않는다

    def _keys(self):
        ks = key_forms()
        return sorted(ks, key=lambda x: x[0] != self.kf) if self.kf else ks

    def call(self, **params):
        xml = self.cfg.get('xml')
        q = dict(params)
        if not xml:
            q['resultType'] = 'json'
        paths = [self.fixed] + [x for x in self.paths if x != self.fixed] if self.fixed else self.paths
        for path in paths:
            gone = False
            for kf, k in self._keys():
                CALLS['n'] += 1
                code, text = http(f'https://apis.data.go.kr/{path}?serviceKey={k}&{urllib.parse.urlencode(q)}')
                rc, tot, items = parse(text, xml)
                if rc in ('00', '0', '000'):
                    if self.fixed != path or self.kf != kf:
                        self.fixed, self.kf = path, kf
                        o = load_ops()
                        o[self.name] = {'path': path, 'key_form': kf, 'at': feed.now().isoformat(timespec='minutes')}
                        save_json('ops.json', o)
                    return {'total': tot, 'items': items}
                self.errors.append(mask(f'{path}: {rc or why_bad(code, text)}')[:150])
                gone = 'NO_OPENAPI_SERVICE' in text or code == 404
                if gone:
                    break   # 이 주소는 없음 — 키 모양 바꿔도 같다
            if path == self.fixed and not gone:
                return None   # 고정 주소의 시간 초과·한도·인자 오류 — 다른 후보로 새며 호출을 쓰지 않는다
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
        if len(out) < r['total']:
            self.incomplete = True
            self.errors.append(f'{self.name}: {len(out)}/{r["total"]}줄만 받음(쪽 {page})')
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
    """계열마다 백필 완료를 따로 적는다(두 번째 시각 12/9 — 하나만 돼도 전부 끝난 걸로 치지 않게)."""
    st = state('index')
    bf = st.setdefault('bf', {})
    today = feed.now().date()
    end = (today + dt.timedelta(days=1)).strftime('%Y%m%d')

    def rng(slug):
        b = today - (dt.timedelta(days=12) if bf.get(slug) else dt.timedelta(days=365 * 3 + 7))
        return {'beginBasDt': b.strftime('%Y%m%d'), 'endBasDt': end}

    kt = feed.now().isoformat(timespec='seconds')
    got, n = {}, 0

    def one(api, slug, names, unit_axis, note):
        nonlocal n
        api.incomplete = False
        rows = api.pages(idxNm=names[0], **rng(slug))
        if rows is None:
            errs.append(f'idx {slug}: ' + (api.errors[-1] if api.errors else '실패'))
            return
        m = idx_rows(rows, names)
        if not m and len(names) > 1:
            m = idx_rows(api.pages(idxNm=names[1], **rng(slug)) or [], names)
        if not m:
            errs.append(f'idx {slug}: 자료 0줄')
            return
        got[slug] = m
        n += put(f'krx_idx:{slug}', [{'date': d, 'value': v, 'known_at': kt} for d, v in sorted(m.items())],
                 src='datagokr', unit='pt', freq='일', axis=unit_axis, history='3년 백필(12/9)', note=note)
        if not api.incomplete and (bf.get(slug) or len(m) > 500):
            bf[slug] = True

    api = Api('idx_stock', specs)
    for slug, names in IDX_WANT.items():
        one(api, slug, names, ['kr'], f'{names[0]} 종가 — {SRC_FSC}, T+1 13시 뒤. 야후·네이버 국내 지수의 둘째 원천(대조)')
    win = {'beginBasDt': (today - dt.timedelta(days=14)).strftime('%Y%m%d'), 'endBasDt': end}
    # 파생지수(VKOSPI) — 이름을 모르면 최근 14일 전체에서 '변동성' 이름을 찾는다
    dapi = Api('idx_deriv', specs)
    if not st.get('vkospi_name'):
        nm = sorted({str(i.get('idxNm') or '') for i in (dapi.pages(max_pages=5, **win) or [])})
        st['deriv_names'] = nm[:80]
        st['vkospi_name'] = next((x for want in VKOSPI_NAMES for x in nm if want in x and '레버리지' not in x and '인버스' not in x), None)
    if st.get('vkospi_name'):
        one(dapi, 'vkospi', [st['vkospi_name']], ['kr', 'sentiment'],
            f"{st['vkospi_name']}(한국판 VIX) — {SRC_FSC}. Wind 한국 심리·브리프 Front 한국 칸 재료(백분위만 공개)")
    else:
        errs.append('idx vkospi: 파생지수 이름 못 찾음 ' + (dapi.errors[-1] if dapi.errors else ''))
    # 채권지수 — 이름 목록을 적고 '종합' 총수익 하나를 계열로
    bapi = Api('idx_bond', specs)
    if not st.get('bond_name'):
        nm = sorted({str(i.get('idxNm') or '') for i in (bapi.pages(max_pages=5, **win) or [])})
        st['bond_names'] = nm[:80]
        st['bond_name'] = next((x for x in nm if '종합' in x and '총수익' in x), None) or next((x for x in nm if '종합' in x), None)
    if st.get('bond_name'):
        one(bapi, 'bond_total', [st['bond_name']], ['macro'], f"{st['bond_name']} — {SRC_FSC}. 석코노미 매크로(채권) 재료")
    state('index', st)
    return n, got, st


def pct_rank(vals, x):
    return round(sum(v <= x for v in vals) / len(vals) * 100) if vals else None


def signals():
    """허브에 둘 계산값 — VKOSPI 3년 백분위·5일 변화 방향(값 자체는 안 씀)."""
    out = {'at': feed.now().isoformat(timespec='minutes'), 'src': SRC_FSC + ' — 계산값만(원자료 재배포 금지)'}
    vk = [(r['date'], num(r['value'])) for r in sorted(ledger.get_series(['krx_idx:vkospi']).get('krx_idx:vkospi') or [], key=lambda r: r['date'])]
    vk = [x for x in vk if x[1] is not None]
    if len(vk) >= 60:
        vals = [v for _, v in vk][-756:]
        cur, pr = vals[-1], pct_rank(vals, vals[-1])
        out['vkospi'] = {'asof': vk[-1][0], 'pct_3y': pr,
                         'chg5d_dir': ('+' if cur > vals[-6] else '-' if cur < vals[-6] else '0') if len(vals) > 6 else None,
                         'band': '높음' if pr >= 80 else '낮음' if pr <= 20 else '보통',
                         'how': 'VKOSPI 종가의 최근 3년 백분위 — 80↑ 높음(공포)·20↓ 낮음(안심)'}
    return out


# ---------------------------------------------------------------- 파생(선물 베이시스·미결제·옵션 풋콜)
def _nm(i):
    return ' '.join(str(i.get(k) or '') for k in ('itmsNm', 'prdctNm', 'prdNm') if i.get(k))


def _is_k200(nm):
    s = nm.replace(' ', '').upper()
    bad = ('미니', 'MINI', '위클리', 'WEEKLY', '변동성', '스프레드', 'SPREAD', '섹터', '배당', 'TR', '레버리지')
    return ('코스피200' in s or 'KOSPI200' in s) and not any(b in s for b in bad) and not re.search(r'\d{4,6}\s*-\s*\d{4,6}', nm)


def _expiry(i):
    m = re.search(r'(20\d{2})(0[1-9]|1[0-2])', _nm(i)) or re.search(r'(20\d{2})(0[1-9]|1[0-2])', str(i.get('xpirDt') or i.get('expDt') or ''))
    return m.group(1) + m.group(2) if m else None


def deriv_day(fapi, oapi, d):
    ds = d.strftime('%Y%m%d')
    fut = fapi.pages(max_pages=10, basDt=ds)
    if not fut:
        return None
    k2 = [i for i in fut if _is_k200(_nm(i))]
    if not k2:
        return {'n': len(fut), 'names': sorted({_nm(i) for i in fut})[:10]}
    # 최근월 = 오늘 이후 가장 가까운 만기(만기 교체 주간에 차근월 거래량이 커도 섞이지 않게), 만기를 못 읽으면 거래량 최대
    ym = d.strftime('%Y%m')
    exp = sorted({e for e in (_expiry(i) for i in k2) if e and e >= ym})
    pool = [i for i in k2 if _expiry(i) == exp[0]] if exp else k2
    front = max(pool, key=lambda i: num(pick(i, 'trqu', 'trdVol')) or 0)
    oi_key = next((k for k in front if re.search(r'opnint|unstl|unsetl|opIn', k, re.I)), None)
    res = {'fut_name': _nm(front), 'fut_close': num(pick(front, 'clpr', 'clsPrc')),
           'oi': num(front.get(oi_key)) if oi_key else None, 'oi_key': oi_key}
    if oapi:
        opt = oapi.pages(max_pages=15, basDt=ds)
        res['opt_ok'] = opt is not None
        res['pc_vol'] = opt_pc(opt)   # 한쪽만 읽히면 비율을 안 씀
    return res


def opt_pc(opt):
    """옵션 한 날 줄들 → 코스피200 풋÷콜 거래량(한쪽만 읽히면 None)."""
    c = p = 0.0
    for i in opt or []:
        nm = _nm(i)
        if not _is_k200(nm):
            continue
        v = num(pick(i, 'trqu', 'trdVol')) or 0
        cp = str(i.get('rghtTpNm') or i.get('optnTpNm') or i.get('cpTp') or '')
        if re.search(r'콜|CALL', cp, re.I) or (not cp and re.search(r'(^|\s)C(\s|\d|$)|콜|\bCALL\b', nm, re.I)):
            c += v
        elif re.search(r'풋|PUT', cp, re.I) or (not cp and re.search(r'(^|\s)P(\s|\d|$)|풋|\bPUT\b', nm, re.I)):
            p += v
    return round(p / c, 3) if c > 0 and p > 0 else None


OPT_BF_STEP = 20        # 회차마다 거꾸로 채우는 영업일(12/9 1920 수신기 판정 — '최근 5영업일' 제한 풂)
OPT_BF_YEARS = 3        # 백필 바닥(지수 3년과 같게 — VKOSPI 3년 백분위와 나란히)
OPT_BF_MAXERR = 2       # 시간 초과·오류가 이만큼 이어지면 그 회차는 멈추고 다음 회차에 이어 받음


def opt_backfill(oapi, st, kt, errs, start):
    """옵션 풋콜을 커서(st['opt_bf_cursor'])부터 과거로 OPT_BF_STEP 영업일씩 채운다. 실패한 날은 커서를 넘기지 않는다."""
    floor = start - dt.timedelta(days=365 * OPT_BF_YEARS)
    if st.get('opt_bf_done'):
        return [], {'opt_bf_end': st.get('opt_bf_cursor'), 'opt_bf_done': True}
    cur = dt.date.fromisoformat(st['opt_bf_cursor']) if st.get('opt_bf_cursor') else start
    rows, bdays, streak, stopped, gap = [], 0, 0, None, False
    d = cur
    while bdays < OPT_BF_STEP:
        d -= dt.timedelta(days=1)
        if d < floor:
            if not gap:
                st['opt_bf_done'] = True
            break
        if d.weekday() >= 5:
            continue
        bdays += 1
        opt = oapi.pages(max_pages=15, basDt=d.strftime('%Y%m%d'))
        if opt is None:
            fails = st.setdefault('opt_bf_fail', {})
            fails[d.isoformat()] = fails.get(d.isoformat(), 0) + 1
            if fails[d.isoformat()] >= 3:   # 같은 날이 세 회차 내리 실패 — 그날은 건너뛰고 기록(커서가 영구히 묶이지 않게, 12/9 동료 검토)
                errs.append(f'opt 백필: {d.isoformat()} 세 회차 실패 — 건너뜀')
                st.setdefault('opt_bf_skipped', []).append(d.isoformat())
                fails.pop(d.isoformat(), None)
                st['opt_bf_cursor'] = d.isoformat()
                continue
            streak += 1
            gap = True   # 빈 날이 생기면 그 회차는 거기서 멈춤 — 커서를 못 옮기니 뒤를 받아도 다음 회차에 다시 받게 됨(헛호출 막기)
            stopped = 'opt 백필: %s 실패 — 멈춤, 다음 회차에 그날부터' % d.isoformat()
            errs.append(stopped + ' · ' + (oapi.errors[-1] if oapi.errors else '')[:80])
            break
        (st.get('opt_bf_fail') or {}).pop(d.isoformat(), None)
        streak = 0
        v = opt_pc(opt)
        if v is not None:
            rows.append({'date': d.isoformat(), 'value': v, 'known_at': kt})
        if not gap:
            st['opt_bf_cursor'] = d.isoformat()   # 성공한(또는 휴장 0줄) 날까지만 커서를 옮김
    return rows, {'opt_bf_end': st.get('opt_bf_cursor'), 'opt_bf_rows': len(rows), 'opt_bf_done': bool(st.get('opt_bf_done')),
                  'opt_bf_stopped': bool(stopped)}


def do_deriv(errs, specs, idx):
    st = state('deriv')
    fapi, oapi = Api('fut', specs), Api('opt', specs)
    today = feed.now().date()
    back = 28 if not st.get('backfilled') else 7
    k200 = {r['date']: num(r['value']) for r in (ledger.get_series(['krx_idx:k200']).get('krx_idx:k200') or [])}
    k200.update((idx or {}).get('k200') or {})   # 장부 + 이번에 받은 값(덮어 합침)
    kt = feed.now().isoformat(timespec='seconds')
    basis, oi, pc, n, days, opt_days, fails = [], [], [], 0, 0, 0, 0
    done = set(st.get('done', []))
    use_opt = True
    d = today
    for _ in range(back):
        d -= dt.timedelta(days=1)
        if d.weekday() >= 5 or d.isoformat() in done:
            continue
        r = deriv_day(fapi, oapi if use_opt else None, d)
        if r is None:
            if not fapi.fixed:
                errs.append('deriv: ' + (fapi.errors[-1] if fapi.errors else '실패'))
                break
            continue   # 휴장일(0줄) 또는 그날 실패 — done에 안 넣어 다음에 다시
        if 'fut_close' not in r:
            st['names_sample'] = r.get('names')
            errs.append('deriv: 코스피200 선물 줄 없음(state names_sample)')
            break
        if r.get('opt_ok') is False:
            use_opt = False
            errs.append('deriv opt: ' + (oapi.errors[-1] if oapi.errors else '실패'))
        elif r.get('opt_ok'):
            opt_days += 1
        days += 1
        k = k200.get(d.isoformat())
        if r.get('fut_close') is not None and k:
            b = round(r['fut_close'] - k, 2)
            if abs(b) <= k * 0.2:   # 괴리 20% 넘으면 잘못 고른 계약(스프레드 등) — 버림
                basis.append({'date': d.isoformat(), 'value': b, 'known_at': kt})
            else:
                errs.append(f'deriv basis {d}: 괴리 과다 {r.get("fut_name")}'[:120])
        if r.get('oi') is not None:
            oi.append({'date': d.isoformat(), 'value': r['oi'], 'known_at': kt})
        if r.get('pc_vol') is not None:
            pc.append({'date': d.isoformat(), 'value': r['pc_vol'], 'known_at': kt})
        if k and r.get('fut_close') is not None and r.get('oi') is not None:
            done.add(d.isoformat())   # 베이시스·미결제가 다 채워진 날만 끝남 — 현물이 늦으면 다음에 다시
        else:
            fails += 1
        st['oi_key'], st['fut_name'] = r.get('oi_key'), r.get('fut_name')
    bf = {}
    if use_opt:   # 옵션 백필(최근 창에 새 영업일이 없어 oapi를 안 불렀어도 — 12/9 동료 검토): 최근 창 밖(그 앞)부터 회차마다 20영업일씩 거꾸로
        st.setdefault('opt_bf_cursor', (today - dt.timedelta(days=back)).isoformat())
        try:
            more, bf = opt_backfill(oapi, st, kt, errs, today)
            have = {x['date'] for x in pc}
            pc += [x for x in more if x['date'] not in have]
        except Exception as e:  # noqa: BLE001
            errs.append(f'opt 백필: {type(e).__name__}'[:80])
    reg = dict(src='datagokr', freq='일', axis=['kr', 'sentiment'], history='20영업일 백필(12/9)')
    if basis:
        n += put('krx_deriv:k200f_basis', basis, unit='pt', note=f'코스피200 최근월 선물 − 현물(콘탱고 +·백워데이션 −) — {SRC_FSC}', **reg)
    if oi:
        n += put('krx_deriv:k200f_oi', oi, unit='계약', note=f'코스피200 최근월 선물 미결제약정 — {SRC_FSC}', **reg)
    if pc:
        n += put('krx_deriv:k200_pc_vol', pc, unit='배', note=f'코스피200 옵션 풋÷콜 거래량 — 한국 쏠림 지표 후보(빠른 트랙) — {SRC_FSC}', **reg)
    st['done'] = sorted(done)[-60:]
    if days >= 10 and not fails:
        st['backfilled'] = True
    state('deriv', st)
    return n, {'days': days, 'opt_days': opt_days, 'fut_ok': fapi.fixed is not None, 'opt_ok': oapi.fixed is not None,
               'oi_key': st.get('oi_key'), 'incomplete_days': fails, **bf}


# ---------------------------------------------------------------- 배당
def _code(r):
    s = str(r.get('srtnCd') or '').strip().lstrip('A')
    if re.fullmatch(r'\d{6}|\d{5}[A-Z0-9]', s):
        return s
    isin = str(r.get('isinCd') or '')
    if isin.startswith('KR7') and len(isin) == 12 and isin[8] == '0':   # 보통주만(우선주 ISIN 9번째 자리는 0이 아님)
        return isin[3:9]
    return None


def do_div(errs, specs):
    """배당 API는 기간 인자를 무시하고 늘 전체(7만여 줄)를 준다(12/9 실측 — 여섯 구간 모두 total 71,650).
    그래서 구간을 나누지 않고 전체를 한 번 훑고, 총 줄 수가 그대로인 날은 건너뛴다(이레가 지나면 정정분 때문에 다시)."""
    st = state('div')
    api = Api('div', specs)
    today = feed.now().date()
    dirp = data_dir('krx_div')
    rawp = os.path.join(dirp, 'rows.jsonl')
    seen, bad, n_new, fetched = set(), 0, 0, False

    def h(ln):
        return hashlib.blake2b(ln.encode('utf-8'), digest_size=12).digest()   # 줄 전체 대신 지문만(메모리)
    if os.path.exists(rawp):
        for ln in open(rawp, encoding='utf-8'):
            if ln.strip():
                seen.add(h(ln.strip()))
    r = api.call(numOfRows=1000, pageNo=1)
    total = (r or {}).get('total') or 0
    if not r:
        bad = 1
        errs.append('div: ' + (api.errors[-1] if api.errors else '실패'))
    elif total <= 0 or not r['items']:
        bad = 1
        errs.append('div: 빈 응답(총 줄 수 0)')
    elif not (st.get('full_total') == total and st.get('full_at') and (today - dt.date.fromisoformat(st['full_at'])).days < 7):
        fetched, got, page = True, 0, 1
        tmp = rawp + '.tmp'   # 다 받은 뒤에만 바꿔 끼움 — 중간에 끊겨도 앞 판이 남는다
        old, seen = seen, set()
        with open(tmp, 'w', encoding='utf-8') as f:
            while r and r['items']:
                got += len(r['items'])
                for x in r['items']:
                    ln = json.dumps(x, ensure_ascii=False, sort_keys=True)
                    k = h(ln)
                    if k not in seen:
                        seen.add(k)
                        f.write(ln + '\n')
                        n_new += k not in old
                if got >= total or page >= total // 1000 + 3:
                    break
                page += 1
                time.sleep(0.2)
                for _ in range(3):   # 쪽 하나가 시간 초과면 그 쪽만 다시
                    r = api.call(numOfRows=1000, pageNo=page)
                    if r:
                        break
                    time.sleep(3)
        if got < total:
            bad = 1
            seen, n_new = old, 0
            os.remove(tmp)
            errs.append(f'div: {got}/{total}줄만 받음(쪽 {page})' + (' · ' + api.errors[-1] if api.errors else ''))
        else:
            os.replace(tmp, rawp)
            n_new += bool(old - seen)   # 사라진 줄만 있어도 계열을 다시 만든다
            st['full_total'], st['full_at'] = total, today.isoformat()
    # 종목별 계열은 원본 파일에서 매번 다시 만든다(put_series가 같은 값은 건너뜀) — 중간에 멈춰도 다음에 복구
    kt = feed.now().isoformat(timespec='seconds')
    per, n, fields, amt_k, day_k = {}, 0, st.get('fields') or [], st.get('amt_key'), st.get('day_key')
    if (n_new or not st.get('backfilled')) and os.path.exists(rawp):
        fs = set()
        for ln in open(rawp, encoding='utf-8'):
            if ln.strip():
                fs |= set(json.loads(ln))
        fields = sorted(fs)
        amt_k = next((k for k in ('stckGenrDvdnAmt', 'stckGenrCashDvdnAmt', 'cashDvdnAmt', 'dvdnAmt') if k in fields), None)
        day_k = next((k for k in ('dvdnBasDt', 'stckDvdnBasDt', 'dvdnBsDt', 'basDt') if k in fields), None)
        if fields and not (amt_k and day_k):
            errs.append(f'div: 배당금·기준일 칸을 못 찾음(필드 {",".join(fields[:30])})'[:200])
        elif fields:
            for ln in open(rawp, encoding='utf-8'):
                if not ln.strip():
                    continue
                x = json.loads(ln)
                code, v, d = _code(x), num(x.get(amt_k)), iso(x.get(day_k))
                if code and v and d:
                    per.setdefault(code, {})[d] = v
    for code, m in per.items():
        n += ledger.put_series(f'krx_div:{code}', [{'date': d, 'value': v, 'known_at': kt} for d, v in sorted(m.items())])
    if per:
        st['codes'] = len(per)
        ledger.register('krx_div:<6자리>', src='datagokr', unit='원/주', freq='배당마다', axis=['kr'], history='API가 주는 전체(12/10)',
                        note=f'보통주 주당 현금배당(날짜 = 배당 기준일) — {SRC_DIV}. 원본 서버 data/krx_div/rows.jsonl. 쓰는 곳: Stock 국내 개별주 총수익 보정·자산관리사 연간 배당 대조·노후 설계 배당 칸')
    if not bad and per and not st.get('backfilled'):
        st['backfilled'] = True
    if fields:
        st.update(fields=fields[:60], amt_key=amt_k, day_key=day_k)
    state('div', st)
    return n, {'new_rows': n_new, 'codes': st.get('codes') or len(per), 'amt_key': amt_k, 'day_key': day_k, 'raw_total': len(seen),
               'api_total': total, 'fetched': fetched, 'incomplete': bad}


def daily(a):
    now = feed.now()
    if not key_forms():
        feed.report('datagokr-more', False, why='DATA_GO_KR_KEY 없음')
        return 1
    specs = specs_saved()
    errs, parts, got = [], {}, {}
    for name, fn in (('index', lambda: do_index(errs, specs)), ('deriv', lambda: do_deriv(errs, specs, got)), ('div', lambda: do_div(errs, specs))):
        try:   # 하나가 죽어도 나머지는 돈다
            r = fn()
            if name == 'index':
                n_idx, g, ist = r
                got.update(g)
                parts['index'] = {'rows_added': n_idx, 'series': sorted(g), 'vkospi_name': ist.get('vkospi_name'),
                                  'bond_name': ist.get('bond_name'), 'backfilled': ist.get('bf')}
            else:
                parts[name] = dict(r[1], rows_added=r[0])
        except Exception as e:  # noqa: BLE001
            errs.append(mask(f'{name}: {type(e).__name__}: {e}')[:150])
            parts[name] = {'fail': True}
    try:
        save_json('signals.json', signals())
    except Exception as e:  # noqa: BLE001
        errs.append(f'signals: {type(e).__name__}'[:80])
    errs = [mask(e) for e in errs]
    ok = bool(got) and not any(p.get('fail') for p in parts.values())
    st = {'at': now.isoformat(timespec='minutes'), 'ok': ok, 'calls': CALLS['n'], 'parts': parts, 'errors': errs[:10],
          'ops': {k: v.get('path') for k, v in load_ops().items()},
          'about': '값은 서버 장부에만(공공누리 4유형·2유형 — 원자료 재배포 금지). 여기는 상태·이름·건수. 규칙 core/data/PRICES.md'}
    save_json('status.json', st)
    feed.report('datagokr-more', ok, calls=CALLS['n'], index=parts.get('index'), deriv=parts.get('deriv'), div=parts.get('div'),
                errors=len(errs), error_sample=errs[:4])
    return 0 if ok else 1


# ---------------------------------------------------------------- 관세청 10일 잠정치
def cus_fields(items):
    """이름 칸(값에 '반도체'), 구간 칸, 연월 칸, 당기 금액 칸을 응답에서 찾는다(찾은 이름은 customs10.json fields)."""
    keys = sorted({k for i in items for k in i})
    name_k = next((k for k in keys if any(str(i.get(k, '')).strip() == '반도체' for i in items)), None) \
        or next((k for k in keys if any('반도체' in str(i.get(k, '')) for i in items)), None)
    amts = [k for k in keys if re.search(r'expdlr|expamt|dlr|amt', k, re.I) and not k.lower().endswith('rt')]
    amt_k = next((k for k in amts if not re.match(r'(bf|pre|prv|ly|lst|bef)', k, re.I)), amts[0] if amts else None)   # 전년 금액 칸 피함
    rest = [k for k in keys if k not in (name_k, amt_k) and k not in amts]

    def few(k):
        return len({str(i.get(k, '')) for i in items}) <= 6
    per_k = next((k for k in rest if few(k) and any(re.search(r'1\s*[~\-]\s*(10|20)|10일|20일|상순|중순|월\s*(전체|누계)?$', str(i.get(k, ''))) for i in items)), None)
    ym_k = next((k for k in rest if k != per_k and any(re.fullmatch(r'\D*20\d{2}\D?(0[1-9]|1[0-2])\D*', str(i.get(k, ''))) for i in items)), None)
    return {'keys': keys, 'name': name_k, 'period': per_k, 'ym': ym_k, 'amt': amt_k}


def per_norm(v):
    s = re.sub(r'20\d{2}\s*[년.\-/]?', ' ', str(v))   # 연도의 '20'을 구간으로 잘못 읽지 않게
    if re.search(r'1\s*[~\-]\s*10|10일|상순', s):
        return '10'
    if re.search(r'1\s*[~\-]\s*20|20일|중순', s):
        return '20'
    if re.search(r'월|말|전체|누계|M', s):
        return 'M'
    return None


# 12/10: 실제 응답은 가로형이었다 — 한 줄 = 한 구간(priodYear·priodMon·priodDt), 품목은 itemUsdAmt00~10 칸(명세 md에 이름 없음).
# 칸 순서를 짐작하지 않고, 관세청이 이미 발표한 숫자(아래)와 맞는 칸만 그 품목으로 쓴다. 안 맞으면 그 품목은 비운다.
CUS_ANCHOR = {
    ('2026-11', '10'): {'total_musd': 33460, 'yoy': {'total': 111.9, 'semi': 331.2, 'petro': 100.7, 'comp': 237.7, 'car': -4.3}},
    ('2026-11', '20'): {'total_musd': 77400, 'yoy': {'petro': 91.9, 'comp': 330.6, 'car': -5.6}},
}


def wide_period(v):
    """priodDt 값('01~10'·'01~20'·'01~31', 12/10 실측) → '10'|'20'|'M'. 다른 모양이면 None — 짐작하지 않는다."""
    m = re.fullmatch(r'\s*0?1\s*[~\-]\s*(\d{1,2})\s*', str(v))
    if not m:
        return None
    x = int(m.group(1))
    return '10' if x == 10 else '20' if x == 20 else 'M' if 28 <= x <= 31 else None


def wide_rows(items):
    """{(YYYY-MM, 구간): {칸: 값}}"""
    out, clash = {}, 0
    for i in items:
        y, m = re.sub(r'\D', '', str(i.get('priodYear') or '')), re.sub(r'\D', '', str(i.get('priodMon') or ''))
        if len(y) == 4 and len(m) == 6 and m[:4] == y:
            m = m[4:]
        per = wide_period(i.get('priodDt'))
        if len(y) != 4 or not m or not 1 <= int(m) <= 12 or not per:
            continue
        cells = {k: num(v) for k, v in i.items() if re.fullmatch(r'itemUsdAmt\d\d', k) and num(v) is not None}
        key = (f'{y}-{int(m):02d}', per)
        if key in out and out[key] != cells:
            clash += 1
        out[key] = cells
    return out, clash


def wide_map(rows):
    """발표 숫자와 맞는 칸 찾기 → ({품목: 칸}, 달러 배수, 까닭 목록). 두 번째 발표로 한 번 더 확인한다."""
    why, mp, scale = [], {}, None

    def yoys(ym, per):
        a, b = rows.get((ym, per)) or {}, rows.get((f'{int(ym[:4]) - 1}{ym[4:]}', per)) or {}
        return {k: (a[k] / b[k] - 1) * 100 for k in a if b.get(k)}
    for (ym, per), an in CUS_ANCHOR.items():
        y = yoys(ym, per)
        if not y:
            why.append(f'{ym}:{per} 줄 없음')
            continue
        for slug, want in an['yoy'].items():
            near = sorted((abs(v - want), k) for k, v in y.items())
            tol = max(1.5, abs(want) * 0.015)   # 뒤에 고친 값(정정) 여유
            hit = [k for d, k in near if d <= tol]
            if slug in mp:
                if mp[slug] not in hit:
                    why.append(f'{slug}: {ym}:{per}에서 안 맞음({y.get(mp[slug], 0):.1f} ↔ {want})')
                    mp.pop(slug)
            elif len(hit) == 1 and (ym, per) == next(iter(CUS_ANCHOR)):
                mp[slug] = hit[0]
            elif (ym, per) == next(iter(CUS_ANCHOR)):
                why.append(f'{slug}: 맞는 칸 {len(hit)}개(가까운 칸 {near[0][1]} 차이 {near[0][0]:.1f})')
        tk = mp.get('total')
        if tk:
            v = (rows.get((ym, per)) or {}).get(tk) or 0
            ok = [m for m in (1, 1e3, 1e6) if abs(v * m / 1e6 / an['total_musd'] - 1) <= 0.02]
            if not ok or (scale and ok[0] != scale):
                why.append(f'{ym}:{per} 전체 금액이 발표와 안 맞음')
                return {}, None, why
            scale = ok[0]
    if any(not yoys(*k) for k in CUS_ANCHOR):
        return {}, None, why + ['맞춰 볼 발표 구간이 다 있지 않음 — 칸을 정하지 않음']
    if not {'total', 'semi'} <= set(mp):
        return {}, None, why + ['전체·반도체 칸을 못 정함']
    if len(set(mp.values())) != len(mp):
        return {}, None, why + ['한 칸이 두 품목에 맞음']
    return (mp, scale, why) if scale else ({}, None, why)


def cus_calc(semi, tot):
    """semi·tot: {구간: {YYYY-MM: 달러}} — 최신 구간 전년비·전월 같은 구간 대비·구간별 전년비·비중."""
    rank = {'10': 0, '20': 1, 'M': 2}
    cands = [(ym, per) for per, m in semi.items() for ym in m]
    if not cands:
        return {}
    ym, per = max(cands, key=lambda x: (x[0], rank[x[1]]))
    m = semi[per]
    ly = f'{int(ym[:4]) - 1}{ym[4:]}'
    pm = (dt.date(int(ym[:4]), int(ym[5:7]), 1) - dt.timedelta(days=1)).strftime('%Y-%m')
    yoy = (m[ym] / m[ly] - 1) * 100 if m.get(ly) else None
    mom = (m[ym] / m[pm] - 1) * 100 if m.get(pm) else None
    acc = {p2: round((semi[p2][ym] / semi[p2][ly] - 1) * 100, 1) for p2 in ('10', '20', 'M')
           if semi.get(p2, {}).get(ym) and semi[p2].get(ly)}
    share = round(m[ym] / tot[per][ym] * 100, 1) if tot.get(per, {}).get(ym) else None
    return {'asof': ym, 'span': per, 'period': {'10': '1~10일', '20': '1~20일', 'M': '월 전체'}[per],
            'semi_yoy': round(yoy, 1) if yoy is not None else None,
            'semi_vs_prev_month_same_span': round(mom, 1) if mom is not None else None, 'semi_yoy_by_span': acc, 'semi_share': share}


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
    else:   # 지난달~이번 달만(전년·전월 값은 장부에서) — 윤년·1년 조회 한도 걱정 없음
        prev = today.replace(day=1) - dt.timedelta(days=1)
        spans = [(f'{prev.year:04d}{prev.month:02d}', today.strftime('%Y%m'))]
    items, errs = [], []
    for b, e in spans:
        api.incomplete = False
        r = api.pages(max_pages=20, strtYymm=b, endYymm=e)
        if r is None or api.incomplete:
            errs.append(f'{b}: ' + (api.errors[-1] if api.errors else '실패'))
            if not api.fixed:
                break
        items += r or []
    if not items:
        errs = [mask(x) for x in errs]
        feed.report('customs10', False, why=(errs[-1] if errs else '자료 없음')[:160], calls=CALLS['n'])
        save_json('customs10.json', {'at': now.isoformat(timespec='minutes'), 'ok': False, 'errors': errs[-4:], 'calls': CALLS['n']})
        return 1
    f = cus_fields(items)
    raw = data_dir('customs10')
    with open(os.path.join(raw, f'{spans[-1][1]}.json'), 'w', encoding='utf-8') as fo:
        fo.write(json.dumps(items[-3000:], ensure_ascii=False))
    kt = now.isoformat(timespec='seconds')
    span_errs = len(errs)   # 받기 실패(칸 맞추기 실패와 구분)
    table, clash, names = {}, 0, set()
    wide = any('itemUsdAmt00' in i for i in items)
    if wide:
        rows, clash = wide_rows(items)
        f = {'form': 'wide', 'priodDt': sorted({str(i.get('priodDt')) for i in items})[:12], 'rows': len(rows)}
        if not st.get('wide_map'):
            mp, scale, why = wide_map(rows)
            if mp:
                st['wide_map'], st['wide_scale'] = mp, scale
            errs += why
        f.update(map=st.get('wide_map'), scale=st.get('wide_scale'))
        for (ym, per), cells in rows.items():
            for slug, k in (st.get('wide_map') or {}).items():
                if cells.get(k):   # 0·빈칸은 아직 발표 전
                    table.setdefault((slug, per), {})[ym] = cells[k] * st['wide_scale']
    for i in [] if wide else items:
        nm = str(i.get(f['name']) or '').strip()
        names.add(nm)
        ym = re.sub(r'\D', '', str(i.get(f['ym']) or ''))[:6] if f['ym'] else ''
        per = per_norm(i.get(f['period'])) if f['period'] else None
        v = num(i.get(f['amt'])) if f['amt'] else None
        if len(ym) != 6 or not (1 <= int(ym[4:]) <= 12) or not per or v is None:
            continue
        for slug, want in CUS_ITEMS.items():
            if nm in (want if isinstance(want, list) else [want]):   # 완전 일치만('메모리반도체'·'반도체 제조용 장비'가 섞이지 않게)
                cell = table.setdefault((slug, per), {})
                k = f'{ym[:4]}-{ym[4:]}'
                if k in cell and cell[k] != v:
                    clash += 1
                cell[k] = v
    if clash:
        errs.append(f'같은 품목·연월·구간에 다른 금액 {clash}건 — 칸 고르기 확인(fields)')
    n = 0
    for (slug, per), m in table.items():
        n += ledger.put_series(f'customs10:{slug}:{per}', [{'date': d + '-01', 'value': v, 'known_at': kt} for d, v in sorted(m.items())])
    if table:
        ledger.register('customs10:<품목>:<구간>', src='customs', unit='달러', freq='10일', axis=['semi', 'macro'], history='2016년부터(12/9)',
                        note=f'수출 주요품목 10일 누적(구간 10=1~10일·20=1~20일·M=월) — {SRC_CUS}. 매월 11·21·다음 달 1일 발표. 가장 빠른 반도체 실물 숫자')
        if not st.get('backfilled') and (not errs or (wide and st.get('wide_map') and not span_errs)):
            st['backfilled'] = True
    # 계산은 장부 전체에서(증분 실행도 전년 값이 있게)
    semi, tot = {}, {}
    for per in ('10', '20', 'M'):
        for slug, dst in (('semi', semi), ('total', tot)):
            sid = f'customs10:{slug}:{per}'
            rows = ledger.get_series([sid]).get(sid) or []
            if rows:
                dst[per] = {r['date'][:7]: num(r['value']) for r in rows if num(r['value'])}
    calc = cus_calc(semi, tot)
    card_err = None
    if calc:
        key = f"{calc['asof']}:{calc['span']}"
        if not st.get('last_key'):   # 첫 채우기 회차 — 이미 지난 발표라 알림 카드를 만들지 않는다
            st['last_key'] = key
        elif st.get('last_key') != key:
            card_err = card(calc, key)
            if card_err is None:
                st['last_key'] = key   # 카드가 실제로 들어간 뒤에만 — 실패하면 다음 실행이 다시
                calc['new'] = True
            else:
                errs.append('카드: ' + card_err)
    state('cus10', st)
    errs = [mask(x) for x in errs]
    ok = bool(table)
    if not ok:
        errs.append('품목·구간 칸을 못 맞춤 — fields·item_names 확인')
    out = {'at': now.isoformat(timespec='minutes'), 'ok': ok, 'path': api.fixed, 'fields': f, 'item_names': sorted(names)[:60],
           'series': sorted(f'{s}:{p}' for s, p in table), 'semi': calc, 'calls': CALLS['n'], 'errors': errs[-6:], 'src': SRC_CUS + ' — 계산값(%)만'}
    save_json('customs10.json', out)
    feed.report('customs10', ok, calls=CALLS['n'], series=len(table), asof=calc.get('asof'), period=calc.get('period'), errors=len(errs),
                error_sample=errs[:3])
    return 0 if ok else 1


def card(calc, key):
    """발표 알림 카드(소화 카드 풀, thr memory-cycle) — 브리프 핫이슈 후보. 같은 구간은 한 번. 오류면 문자열."""
    if calc.get('semi_yoy') is None:
        return '전년 같은 구간 값 없음'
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
        return None
    except Exception as e:  # noqa: BLE001
        return f'{type(e).__name__}: {e}'[:120]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=['probe', 'daily', 'customs10'])
    a = ap.parse_args()
    sys.exit({'probe': probe, 'daily': daily, 'customs10': customs10}[a.mode](a))


if __name__ == '__main__':
    main()
