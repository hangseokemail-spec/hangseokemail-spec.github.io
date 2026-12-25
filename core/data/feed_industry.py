#!/usr/bin/env python3
"""feed-industry — 반도체 축 산업 지표 (새 판 3번, 2026-12-02).

- 대만 월매출(TWSE 상장 t187ap05_L + TPEx 장외 mopsfin_t187ap05_O): 최신 한 달치만 주므로 매일 받아 날짜가 바뀔 때만 쌓는다.
  series twse:rev_<코드> (값 = 당월 매출, 천 대만달러), known_at = 出表日期. 대표 기업 합계 twse:rev_watch_sum.
- 메모리 현물가(DRAMeXchange 첫 화면 표): series dram:<품목> = Session Average. 값은 서버에만 — 공개 화면에는 4주 변화 방향만(최종안 1절).
  예외(12/15 석스님 "브렌트 빼고 메모리 스팟 가격 넣어줘"): DDR5 16Gb(2Gx8) 4800/5600 현물 평균 한 품목만 core/series/mem_spot.json으로 공개
  (브리프 Desk 칸, 출처 DRAMeXchange 명시). 나머지 품목·서버 RDIMM·계약가는 그대로 서버에만. 따로 돌리기: python3 core/data/feed_industry.py mem
- 한국 반도체 수출(관세청 품목별 수출입실적, 공공데이터포털): series customs:exp_hs<코드> (달러), 최근 13개월을 매번 다시 받아 수정치는 새 줄.
  키 DATA_GO_KR_KEY가 없거나 아직 등록 전이면 그 칸만 건너뛴다.
- 나라별(관세청 품목별 국가별 수출입실적 nitemtrade, 12/9): series customs:<HS>:<나라>(달러)·customs:<HS>:<나라>:kg(물량),
  HS 8542·854232 × CN·HK·TW·VN·US·JP·SG·ALL(나라 없이 받은 합). 24개월(1년 구간 둘), 평일 하루 한 번(발표는 매월 15일경).
- Vast.ai GPU 임대 단가(12/9 판정 0920, X8): series vast:dph_<gpu>·vast:n_<gpu> — 공개 검색에서 하루 한 줄(과거 없음, 1년 뒤 후보 시험).

    python3 core/data/feed_industry.py
"""
import datetime as dt
import html
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import feed  # noqa: E402
import ledger  # noqa: E402

TW_WATCH = {  # 코드: 이름 — AI·반도체 공급망 대표(파운드리·설계·후공정·서버 조립·전력·냉각·네트워크)
    '2330': 'TSMC', '2454': 'MediaTek', '2303': 'UMC', '3711': 'ASE', '2308': 'Delta', '2317': 'Hon Hai',
    '2382': 'Quanta', '3231': 'Wistron', '6669': 'Wiwynn', '2345': 'Accton', '3017': 'AVC', '2379': 'Realtek',
    '3034': 'Novatek', '3443': 'GUC', '3661': 'Alchip', '5274': 'ASPEED', '6488': 'GlobalWafers', '8299': 'Phison',
    '5347': 'VIS',
}
TW_MEM = {'2408': 'Nanya', '2344': 'Winbond'}  # 12/9 서버 메모리 묶음 — 메모리 월매출(감시 합계 twse:rev_watch_*에는 안 넣음)
TW_MEM['6223'] = 'MPI'  # 12/9 빠른 트랙 편입(core/thesis/scout_fast.py, 그림자 semi.mpi) — 감시 합계에는 안 넣음
HS = {'8542': '집적회로(반도체 전체)', '854232': '메모리'}
CNTY = {'CN': '중국', 'HK': '홍콩', 'TW': '대만', 'VN': '베트남', 'US': '미국', 'JP': '일본', 'SG': '싱가포르', 'ALL': '전체'}


def roc_month(s):   # '11510' → '2026-10-01'
    return f'{int(s[:-2]) + 1911}-{s[-2:]}-01'


def roc_date(s):    # '1151117' → '2026-11-17'
    return f'{int(s[:-4]) + 1911}-{s[-4:-2]}-{s[-2:]}'


def taiwan(errs):
    n, months = 0, {}
    for url in ('https://openapi.twse.com.tw/v1/opendata/t187ap05_L', 'https://www.tpex.org.tw/openapi/v1/mopsfin_t187ap05_O'):
        try:
            rows = feed.get(url)
        except Exception as e:  # noqa
            errs.append(f'taiwan: {e}'[:120])
            continue
        for r in rows:
            code = r.get('公司代號')
            if code not in TW_WATCH and code not in TW_MEM:
                continue
            try:
                month, known = roc_month(r['資料年月']), roc_date(r['出表日期'])
                val = float(r['營業收入-當月營收'])
                ly = float(r.get('營業收入-去年當月營收') or 0)
            except (KeyError, ValueError):
                continue
            sid = f'twse:rev_{code}'
            n += ledger.put_series(sid, [{'date': month, 'value': val, 'known_at': known}])
            if ly:
                n += ledger.put_series(f'twse:ly_{code}', [{'date': month, 'value': ly, 'known_at': known}])
            ledger.register(sid, src='twse', unit='천 대만달러', freq='월', axis=['semi'], history='2026-12~(최신 한 달씩 쌓음)',
                            note=f'{TW_WATCH.get(code) or TW_MEM[code]} 월매출')
            if code in TW_WATCH:
                months.setdefault(month, {})[code] = (val, known, ly)
    for month, got in months.items():    # 대표 기업이 다 나온 달만 합계(빠진 기업이 있으면 그 달은 아직)
        if len(got) >= len(TW_WATCH) - 2:
            cur, ly, kn = sum(v[0] for v in got.values()), sum(v[2] for v in got.values()), max(v[1] for v in got.values())
            n += ledger.put_series('twse:rev_watch_sum', [{'date': month, 'value': cur, 'known_at': kn}])
            if ly:
                n += ledger.put_series('twse:rev_watch_yoy', [{'date': month, 'value': round((cur / ly - 1) * 100, 2), 'known_at': kn}])
    ledger.register('twse:rev_watch_yoy', src='twse', unit='%', freq='월', axis=['semi'], history='2026-12~',
                    note='대표 19사 월매출 합의 전년 같은 달 대비(원천의 去年當月營收로 계산) — semi 카드 깨짐 조건')
    ledger.register('twse:rev_watch_sum', src='twse', unit='천 대만달러', freq='월', axis=['semi'], history='2026-12~',
                    note=f'대만 AI·반도체 공급망 {len(TW_WATCH)}사 월매출 합(2사까지 빠져도 셈) — semi 카드 깨짐 조건')
    return n


_MON = {m: i + 1 for i, m in enumerate(('jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'))}
LAST_UPD_RE = re.compile(r'Last\s*Update[^0-9A-Za-z]{0,40}(?:<[^>]*>\s*)*'
                         r'(?:(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})|([A-Za-z]{3})[a-z]*\.?\s*(\d{1,2}),?\s*(\d{4})|(\d{1,2})\s*([A-Za-z]{3})[a-z]*\.?,?\s*(\d{4}))', re.I)


def dram_asof(h, pos, today):
    """표(tbody) 앞 가장 가까운 'Last Update' 날짜 — 12/9 전략실 판정(B 0652): 받는 날이 아니라 화면 갱신일로 적어
    대만 휴장일에 같은 값이 오늘 날짜로 쌓이지 않게. 못 읽거나 앞날·30일 넘게 옛날이면 None(→ 받는 날 그대로)."""
    best = None
    for m in LAST_UPD_RE.finditer(h, 0, pos):
        best = m
    if not best:
        return None
    g = best.groups()
    try:
        if g[0]:
            d = dt.date(int(g[0]), int(g[1]), int(g[2]))
        elif g[3]:
            d = dt.date(int(g[5]), _MON[g[3][:3].lower()], int(g[4]))
        else:
            d = dt.date(int(g[8]), _MON[g[7][:3].lower()], int(g[6]))
    except (ValueError, KeyError):
        return None
    t = dt.date.fromisoformat(today)
    return d.isoformat() if t - dt.timedelta(days=30) <= d <= t else None


def dram(errs):
    if feed.now().weekday() >= 5:
        return 0
    try:
        h = feed.get('https://www.dramexchange.com/', raw=True).decode('utf-8', 'ignore')
    except Exception as e:  # noqa
        errs.append(f'dram: {e}'[:120])
        return 0
    today, n, seen = feed.now().date().isoformat(), 0, 0
    for mt in re.finditer(r'<tbody id="(tb_[A-Za-z]+SpotPrice)">(.*?)</tbody>', h, re.S):
        tid, body = mt.group(1), mt.group(2)
        day = dram_asof(h, mt.start(), today) or today   # 화면 Last Update 날짜(못 읽으면 받는 날)
        for tr in re.findall(r'<tr>(.*?)</tr>', body, re.S):
            tds = re.findall(r'<td[^>]*>(.*?)</td>', tr, re.S)
            if len(tds) < 6:
                continue
            name = ' '.join(html.unescape(re.sub(r'<[^>]+>', '', tds[0])).split())
            avg = re.sub(r'<[^>]+>', '', tds[5]).strip()
            if name == 'Item' or not re.fullmatch(r'\d+(\.\d+)?', avg):
                continue
            seen += 1
            slug = re.sub(r'[^0-9A-Za-z]+', '_', name).strip('_').lower()
            sid = f'dram:{slug}'
            n += ledger.put_series(sid, [{'date': day, 'value': avg, 'known_at': feed.now().isoformat(timespec='seconds')}])
            ledger.register(sid, src='dramexchange', unit='달러', freq='평일', axis=['semi'], history='2026-12~(과거 없음)',
                            note=f'{name} 현물 평균({tid}) — ' + ('공개(브리프 Desk 칸, core/series/mem_spot.json — 12/15 석스님)' if sid in {v[0] for v in MEM_PUB.values()} else '값은 서버에만, 공개는 4주 방향만'))
    if not seen:
        errs.append('dram: 표를 못 읽음(화면이 바뀌었을 수 있음)')
    return n


VAST_GPU = {'H100 SXM': 'h100_sxm', 'H200': 'h200', 'A100 SXM4': 'a100_sxm4', 'RTX 4090': 'rtx4090'}


MEM_PUB = {'ddr5': ('dram:ddr5_16gb_2gx8_4800_5600', 'DDR5 16Gb(2Gx8) 4800/5600 현물 평균')}
MEM_OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'series', 'mem_spot.json')
# 12/15 과거 값(장부 첫 날 앞만 채움) — 신한투자증권 리포트 그림(TrendForce)에서 읽어 DRAMeXchange 실값으로 보정한 값, 파일 about 참고
MEM_BACK = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'series', 'backfill', 'mem_ddr5_16gb.json')


def mem_public(errs):
    """12/15 석스님 — 브리프 Desk '메모리 현물(DDR5)' 칸이 읽는 공개 파일. 서버 장부 값(날짜마다 마지막 수정치)을 그대로 옮김(코드만, 토큰 0)."""
    import json as _json
    try:
        got = ledger.get_series([v[0] for v in MEM_PUB.values()])
    except Exception as e:  # noqa: BLE001
        errs.append(f'mem_public: {e}'[:120])
        return 0
    hist, board = {}, {}
    try:
        back = (_json.load(open(MEM_BACK, encoding='utf-8')).get('hist') or {})
    except (OSError, ValueError):
        back = {}
    for k, (sid, name) in MEM_PUB.items():
        rows = [[r['date'], round(float(r['value']), 4)] for r in got.get(sid, []) if isinstance(r['value'], (int, float))]
        first = rows[0][0] if rows else '9999'
        old = [p for p in back.get(k, []) if p[0] < first]   # 장부 실값이 있는 날은 장부가 이김
        hist[k] = (old + rows)[-800:]
        if rows:
            board[k] = {'name': name, 'id': sid, 'unit': '달러', 'date': rows[-1][0], 'value': rows[-1][1], 'n': len(rows), 'from': rows[0][0],
                        'back_to': old[-1][0] if old else None, 'back_src': 'TrendForce(신한투자증권 리포트 그림에서 읽은 값, ±0.2달러)' if old else None}
    if not any(hist.values()):
        errs.append('mem_public: 장부에 DDR5 16Gb 현물 값 없음')
        return 0
    upd = feed.now().strftime('%Y-%m-%d %H:%M KST')
    if any(str(e).startswith('dram') for e in errs):   # 12/25: 이번에 현물 표를 못 받았으면 장부 옛 값에 새 시각을 붙이지 않는다
        try:
            upd = _json.load(open(MEM_OUT, encoding='utf-8')).get('updated')
        except (OSError, ValueError):
            upd = None
    out = {'about': '메모리 현물가 — DRAMeXchange 첫 화면 현물 평균(Session Average, 대만 장 기준일). 석스 브리프 Desk 칸(12/15 석스님). 원값 서버 장부, 이 한 품목만 공개 — core/data/feed_industry.py mem_public',
           'src': 'DRAMeXchange (dramexchange.com)', 'updated': upd, 'board': board, 'hist': hist}
    tmp = MEM_OUT + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as fh:
        _json.dump(out, fh, ensure_ascii=False, separators=(',', ':'))
    os.replace(tmp, MEM_OUT)
    MEM_LAST.update(board=board, hist=hist)
    return sum(len(v) for v in hist.values())


LEAD_OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'series', 'mem_lead.json')


def _f(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


FINMIND = 'https://api.finmindtrade.com/api/v4/data?dataset=TaiwanStockMonthRevenue&data_id={code}&start_date=2014-01-01'


def tw_mem_backfill(errs):
    """12/20 석스님 "차트가 있어야 지금 수치가 의미를 가지지" — TWSE 공개 창구는 최신 한 달뿐이라 난야(2408)·윈본드(2344) 월매출이
    두 달 치뿐이었다. FinMind 공개 API(키 없음)에서 2014년~을 한 번 채운다(장부에 36개월 넘게 있으면 건너뜀). 값 단위는 TWSE와 같게 천 대만달러."""
    n = 0
    for code in TW_MEM:
        sid = f'twse:rev_{code}'
        try:
            if len(ledger.get_series([sid]).get(sid, [])) > 36:
                continue
            rows = feed.get(FINMIND.format(code=code)).get('data') or []
        except Exception as e:  # noqa: BLE001
            errs.append(f'finmind {code}: {e}'[:120])
            continue
        kn = feed.now().isoformat(timespec='seconds')
        pts = [{'date': f"{int(r['revenue_year']):04d}-{int(r['revenue_month']):02d}-01", 'value': float(r['revenue']) / 1000, 'known_at': kn}
               for r in rows if r.get('revenue')]
        if pts:
            n += ledger.put_series(sid, pts)
            ledger.register(sid, src='twse', unit='천 대만달러', freq='월', axis=['semi'], history='2014~(12/20 FinMind로 채움, 그 뒤 TWSE 한 달씩)',
                            note=f'{TW_MEM[code]} 월매출')
    return n


ODM_BACK = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'series', 'backfill', 'tw_odm_rev.json')


def tw_odm_backfill(errs):
    """12/25 장기기억 고리 L-ai-1 — 서버 조립사(폭스콘·콴타·위스트론·위윈) 월매출 지난 값. TWSE 공개 창구는 최신 한 달뿐이라
    대만 공시(MOPS 월매출 표)에서 받아 둔 파일로 장부 첫 달 앞을 한 번 채운다. 장부에 이미 있는 달은 건드리지 않는다."""
    import json as _json
    try:
        back = _json.load(open(ODM_BACK, encoding='utf-8'))
    except (OSError, ValueError) as e:
        errs.append(f'tw_odm_backfill: {e}'[:120])
        return 0
    n = 0
    for code, hist in back['rev'].items():
        sid = f'twse:rev_{code}'
        have = {r['date'] for r in ledger.get_series([sid]).get(sid, [])}
        pts = []
        for d, v in hist:
            if d in have:
                continue
            nx = (dt.date.fromisoformat(d) + dt.timedelta(days=32)).replace(day=10)   # 공시 기한 = 다음 달 10일
            pts.append({'date': d, 'value': float(v), 'known_at': nx.isoformat()})
        if pts:
            n += ledger.put_series(sid, pts)
        ledger.register(sid, src='twse', unit='천 대만달러', freq='월', axis=['semi'], history=f'{hist[0][0][:7]}~(12/25 MOPS 월매출 표로 채움, 그 뒤 TWSE 한 달씩)',
                        note=f'{TW_WATCH[code]} 월매출')
    return n


def mem_lead(errs):
    """12/20 석스님(카드 B '한 줄 더 늘리기') — 브리프 Desk '메모리 선행' 줄이 읽는 공개 파일. 서버 장부 값을 옮기고 전년비만 계산(코드만, 토큰 0).
    kr_semi = 한국 반도체 수출 전년비(관세청 10일 잠정 — 그달 가장 늦은 구간 M>20>10, 작년 같은 구간과 비교) · kr_mem = 한국 메모리 수출(HS 854232, 월, 억달러)
    nanya = 난야 월매출 전년비 · cfm_dram·cfm_nand = CFM 闪存市场 지수(주간)."""
    import json as _json
    ids = [f'customs10:semi:{p}' for p in ('10', '20', 'M')] + ['customs:exp_hs854232', 'twse:rev_2408', 'twse:ly_2408', 'cfm:dram_index', 'cfm:nand_index']
    try:
        g = ledger.get_series(ids)
    except Exception as e:  # noqa: BLE001
        errs.append(f'mem_lead: {e}'[:120])
        return 0
    m = {sid: {r['date'][:10]: _f(r['value']) for r in g.get(sid, []) if _f(r['value'])} for sid in ids}
    hist, spans = {}, {}
    sp = {p: {d[:7]: v for d, v in m[f'customs10:semi:{p}'].items()} for p in ('10', '20', 'M')}
    semi = []
    for ym in sorted(set(sp['10']) | set(sp['20']) | set(sp['M'])):
        ly = f'{int(ym[:4]) - 1}{ym[4:]}'
        for p in ('M', '20', '10'):
            if ym in sp[p] and ly in sp[p]:
                semi.append([ym + '-01', round((sp[p][ym] / sp[p][ly] - 1) * 100, 1)])
                spans[ym] = p
                break
    hist['kr_semi'] = semi[-120:]
    hist['kr_mem'] = [[d, round(v / 1e8, 2)] for d, v in sorted(m['customs:exp_hs854232'].items())][-120:]
    rv, ly = m['twse:rev_2408'], m['twse:ly_2408']
    # 12/20: 작년 같은 달 값은 원천 去年當月 > 매출 기록 자체(FinMind로 2014~ 채움) 순서
    ly0 = lambda d: ly.get(d) or rv.get(f'{int(d[:4]) - 1}{d[4:]}')
    hist['nanya'] = [[d, round((rv[d] / ly0(d) - 1) * 100, 1)] for d in sorted(rv) if ly0(d)][-120:]
    hist['cfm_dram'] = sorted([d, v] for d, v in m['cfm:dram_index'].items())[-200:]
    hist['cfm_nand'] = sorted([d, v] for d, v in m['cfm:nand_index'].items())[-200:]
    last = semi[-1][0][:7] if semi else None
    out = {'about': '메모리 선행 지표 — 브리프 Desk 넷째 줄(12/20 석스님). 서버 장부 값 그대로, 전년비만 계산 — core/data/feed_industry.py mem_lead',
           'src': {'kr_semi': '관세청 수출 주요품목 10일 단위 잠정치(공공데이터포털)', 'kr_mem': '관세청 품목별 수출(HS 854232)', 'nanya': 'TWSE 월매출(2408)',
                   'cfm_dram': 'CFM 闪存市场 DRAM 지수', 'cfm_nand': 'CFM 闪存市场 NAND 지수'},
           'kr_semi_span': {'month': last, 'span': spans.get(last)} if last else None,
           'updated': feed.now().strftime('%Y-%m-%d %H:%M KST'), 'hist': hist}
    if not any(hist.values()):
        errs.append('mem_lead: 장부에 선행 지표 값 없음')
        return 0
    tmp = LEAD_OUT + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as fh:
        _json.dump(out, fh, ensure_ascii=False, separators=(',', ':'))
    os.replace(tmp, LEAD_OUT)
    return sum(len(v) for v in hist.values())


MEMCN = {}   # 12/20 feed_mem_cn.run() 결과(날짜·줄 수·DDR5 16GB 7일·CXMT 할인폭) — 상태 줄에 실음
MEM_LAST = {}   # 12/15 — 서버 커밋이 mem_spot.json을 못 싣는 동안 상태 줄(status.json, 늘 올라감)에도 같은 값을 실어 Desk가 읽게 함


def _median(xs):
    xs = sorted(xs)
    k = len(xs)
    return None if not k else (xs[k // 2] if k % 2 else (xs[k // 2 - 1] + xs[k // 2]) / 2)


def vast(errs):
    """12/9 전략실 판정(0920 X8): Vast.ai GPU 임대 단가 — 과거 무료 원천이 없어 오늘부터 하루 한 줄 쌓기.
    공개 검색 bundles(키 없음)에서 검증·임대 가능 오퍼의 GPU 1장당 시간 단가(dph_total/num_gpus) 중앙값.
    series vast:dph_<gpu>(달러/시간), 오퍼 수 vast:n_<gpu>. 하루 한 번(같은 날 같은 값은 장부가 건너뜀). 시험 후보는 1년 뒤."""
    import json as _json
    day, n = feed.now().date().isoformat(), 0
    for gpu, slug in VAST_GPU.items():
        q = {'verified': {'eq': True}, 'rentable': {'eq': True}, 'rented': {'eq': False}, 'gpu_name': {'eq': gpu},
             'type': 'on-demand', 'limit': 500}
        url = 'https://console.vast.ai/api/v0/bundles/?q=' + urllib.parse.quote(_json.dumps(q))
        try:
            d = feed.get(url, tries=2, timeout=30)
        except Exception as e:  # noqa
            errs.append(f'vast {gpu}: {e}'[:120])
            continue
        per = []
        for o in (d.get('offers') or []) if isinstance(d, dict) else []:
            try:
                g, p = int(o.get('num_gpus') or 0), float(o.get('dph_total') or 0)
            except (TypeError, ValueError):
                continue
            if g > 0 and p > 0 and (o.get('gpu_name') or gpu) == gpu:
                per.append(p / g)
        if len(per) < 3:
            errs.append(f'vast {gpu}: 오퍼 {len(per)}개(3개 미만 — 안 적음)')
            continue
        kn = feed.now().isoformat(timespec='seconds')
        n += ledger.put_series(f'vast:dph_{slug}', [{'date': day, 'value': round(_median(per), 4), 'known_at': kn}])
        n += ledger.put_series(f'vast:n_{slug}', [{'date': day, 'value': len(per), 'known_at': kn}])
        ledger.register(f'vast:dph_{slug}', src='vast.ai', unit='달러/시간(GPU 1장)', freq='일', axis=['ai'], history='2026-12-10~(과거 없음)',
                        note=f'{gpu} 검증·임대 가능 온디맨드 오퍼 1장당 시간 단가 중앙값 — 후보 X8(1년 뒤 시험)')
        ledger.register(f'vast:n_{slug}', src='vast.ai', unit='개', freq='일', axis=['ai'], history='2026-12-10~(과거 없음)',
                        note=f'{gpu} 빈 오퍼 수(공급 쪽 참고)')
    return n


def customs(errs):
    key = os.environ.get('DATA_GO_KR_KEY', '').strip()
    if not key:
        return 0, '키 없음'
    # 12/8 B: 전년비(kr_exp)에 13개월↑이 필요해 24개월을 1년 구간 둘로 나눠 받는다(한 번 조회는 1년 이내)
    t = feed.now().date().replace(day=1)
    e1 = t - dt.timedelta(days=1)                       # 지난달
    s1 = dt.date(e1.year - 1, e1.month, 1) + dt.timedelta(days=32)
    s1 = s1.replace(day=1)                              # 지난달 포함 12개월의 첫 달
    e0 = s1 - dt.timedelta(days=1)
    s0 = s1.replace(year=s1.year - 1)
    spans = [(s0.strftime('%Y%m'), e0.strftime('%Y%m')), (s1.strftime('%Y%m'), e1.strftime('%Y%m'))]
    n = 0
    for hs, desc in HS.items():
        x = ''
        sp = spans
        try:   # 12/20 석스님 "차트가 있어야" — 장부에 30개월 이하면 2016년부터 1년 구간씩 한 번 채움(그 뒤엔 24개월만)
            if len(ledger.get_series([f'customs:exp_hs{hs}']).get(f'customs:exp_hs{hs}', [])) <= 30:
                sp = [(f'{y}{s1.strftime("%m")}', f'{y + 1}{e0.strftime("%m")}') for y in range(2016, s0.year)] + spans
        except Exception:  # noqa: BLE001
            pass
        for start, end in sp:
            url = ('https://apis.data.go.kr/1220000/Itemtrade/getItemtradeList?serviceKey=' + urllib.parse.quote(key, safe='')
                   + f'&strtYymm={start}&endYymm={end}&hsSgn={hs}')
            try:
                y = feed.get(url, raw=True).decode('utf-8', 'ignore')
            except Exception as e:  # noqa
                errs.append(f'customs {hs} {start}: {e}'[:120])
                continue
            if '<resultCode>00' not in y:
                msg = (re.findall(r'<returnAuthMsg>(.*?)</returnAuthMsg>|<resultMsg>(.*?)</resultMsg>', y) or [('', '응답 이상')])[0]
                errs.append(f'customs {hs} {start}: {"".join(msg)[:80]}')
                continue
            x += y
        if not x:
            continue
        tot = {}
        for it in re.findall(r'<item>(.*?)</item>', x, re.S):
            y = (re.findall(r'<year>(.*?)</year>', it) or [''])[0].strip()
            v = (re.findall(r'<expDlr>(.*?)</expDlr>', it) or [''])[0].strip()
            if not re.fullmatch(r'\d{4}\.\d{2}', y) or not v:
                continue
            tot[y] = tot.get(y, 0) + float(v)
        rows = [{'date': f'{y[:4]}-{y[5:]}-01', 'value': v, 'known_at': feed.now().isoformat(timespec='seconds')} for y, v in sorted(tot.items())]
        sid = f'customs:exp_hs{hs}'
        n += ledger.put_series(sid, rows)
        ledger.register(sid, src='customs', unit='달러', freq='월', axis=['semi'], history='2016~(12/20 한 번 채움), 그 뒤 최근 24개월씩',
                        note=f'한국 {desc} 수출(HS {hs}) — known_at은 받은 시각(발표는 다음 달 중순)')
    return n, 'ok'


def _spans():
    t = feed.now().date().replace(day=1)
    e1 = t - dt.timedelta(days=1)
    s1 = (dt.date(e1.year - 1, e1.month, 1) + dt.timedelta(days=32)).replace(day=1)
    e0 = s1 - dt.timedelta(days=1)
    s0 = s1.replace(year=s1.year - 1)
    return [(s0.strftime('%Y%m'), e0.strftime('%Y%m')), (s1.strftime('%Y%m'), e1.strftime('%Y%m'))]


def _tag(it, name):
    return (re.findall(f'<{name}>(.*?)</{name}>', it, re.S) or [''])[0].strip()


def _num(v):
    try:
        return float(v.replace(',', ''))
    except ValueError:
        return None


def customs_nation(errs):
    """12/9 일감 관세청-국가별: nitemtrade(국가별) 반도체 수출 — 평일 하루 한 번(같은 날 다시 불리면 건너뜀)."""
    key = os.environ.get('DATA_GO_KR_KEY', '').strip()
    if not key:
        return 0, '키 없음'
    today = feed.now().date()
    if today.weekday() >= 5:
        return 0, '주말 건너뜀'
    stamp = os.path.join(ledger.root(), 'state', 'customs_nation.last')
    try:
        if open(stamp, encoding='utf-8').read().strip() == today.isoformat():
            return 0, '오늘 받음'
    except OSError:
        pass
    n, bad = 0, 0
    now = feed.now().isoformat(timespec='seconds')
    for hs, desc in HS.items():
        for cc, cname in CNTY.items():
            dlr, wgt, got = {}, {}, False
            for start, end in _spans():
                url = ('https://apis.data.go.kr/1220000/nitemtrade/getNitemtradeList?serviceKey=' + urllib.parse.quote(key, safe='')
                       + f'&strtYymm={start}&endYymm={end}&hsSgn={hs}' + ('' if cc == 'ALL' else f'&cntyCd={cc}'))
                try:
                    x = feed.get(url, raw=True).decode('utf-8', 'ignore')
                except Exception as e:  # noqa
                    errs.append(f'customs_n {hs} {cc} {start}: {e}'[:120]); bad += 1
                    continue
                if '<resultCode>00' not in x:
                    msg = (re.findall(r'<returnAuthMsg>(.*?)</returnAuthMsg>|<resultMsg>(.*?)</resultMsg>', x) or [('', '응답 이상')])[0]
                    errs.append(f'customs_n {hs} {cc} {start}: {"".join(msg)[:80]}'); bad += 1
                    continue
                items = re.findall(r'<item>(.*?)</item>', x, re.S)
                # 나라를 줬으면 그 나라 줄만, ALL이면 나라 코드가 있는 줄만 더한다(합계 줄 겹침 막기 — 나라 코드가 하나도 없으면 다 더함)
                coded = [it for it in items if re.fullmatch(r'[A-Z]{2}', _tag(it, 'statCd'))]
                use = [it for it in coded if cc == 'ALL' or _tag(it, 'statCd') == cc] if coded else items
                for it in use:
                    y = _tag(it, 'year')
                    if not re.fullmatch(r'\d{4}\.\d{2}', y):
                        continue
                    d, w = _num(_tag(it, 'expDlr')), _num(_tag(it, 'expWgt'))
                    if d is not None:
                        dlr[y] = dlr.get(y, 0) + d; got = True
                    if w is not None:
                        wgt[y] = wgt.get(y, 0) + w
            if not got:
                continue
            for sid, tbl, unit, what in ((f'customs:{hs}:{cc}', dlr, '달러', '수출액'), (f'customs:{hs}:{cc}:kg', wgt, 'kg', '수출 물량')):
                if not tbl:
                    continue
                rows = [{'date': f'{y[:4]}-{y[5:]}-01', 'value': v, 'known_at': now} for y, v in sorted(tbl.items())]
                n += ledger.put_series(sid, rows)
                ledger.register(sid, src='customs', unit=unit, freq='월', axis=['semi'], history='최근 24개월부터 쌓음(12/9)',
                                note=f'한국 {desc}(HS {hs}) {cname} {what} — 관세청 품목별 국가별(nitemtrade), 발표는 다음 달 중순')
    if not bad:
        os.makedirs(os.path.dirname(stamp), exist_ok=True)
        open(stamp, 'w', encoding='utf-8').write(today.isoformat())
    return n, 'ok' if not bad else f'일부 실패 {bad}'


def selftest():
    h = ('<div>DRAM Spot Price <span>Last Update: Dec.8 2026 18:10 (GMT+8)</span></div><tbody id="tb_DRAMSpotPrice"></tbody>'
         '<div>Flash <em>Last Update</em> 2026/12/05</div><tbody id="tb_FlashSpotPrice"></tbody><tbody id="tb_XSpotPrice"></tbody>')
    ps = [m.start() for m in re.finditer(r'<tbody id=', h)]
    assert dram_asof(h, ps[0], '2026-12-09') == '2026-12-08'
    assert dram_asof(h, ps[1], '2026-12-09') == '2026-12-05' and dram_asof(h, ps[2], '2026-12-09') == '2026-12-05'
    assert dram_asof('<tbody id=', 0, '2026-12-09') is None                                  # 없으면 받는 날
    assert dram_asof('Last Update: 2027-01-03<tbody', 30, '2026-12-09') is None              # 앞날은 안 믿음
    assert dram_asof('Last Update 9 Dec 2026<tbody', 27, '2026-12-09') == '2026-12-09'
    assert _median([3, 1, 2]) == 2 and _median([1, 2, 3, 4]) == 2.5 and _median([]) is None
    print('feed_industry selftest 통과(dram Last Update 날짜)')
    return 0


def main():
    if sys.argv[1:2] == ['selftest']:
        return selftest()
    if sys.argv[1:2] == ['mem']:
        e = []
        n = mem_public(e)
        print(f'mem_lead.json {mem_lead(e)}점')
        print(f'mem_spot.json {n}점', e or '')
        return 0 if n else 1
    errs = []
    tw = taiwan(errs)
    dr = dram(errs)
    mp = mem_public(errs)
    try:  # 12/9 O-hq-서버디램선행: 서버 RDIMM 현물 — 제미나이 백필·알림 카드·수집 공백 편지(코드만, 토큰 0)
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'thesis'))
        import memory_srv
        errs += memory_srv.run()
    except Exception as e:  # noqa: BLE001
        errs.append(f'dram_srv: {e}'[:120])
    try:  # 12/9 빠른 트랙 편입(B 일감 20261209-지표탐사-시험): GEX 받기·MPI 백필·알림 카드(코드만, 토큰 0)
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'thesis'))
        import scout_fast
        errs += scout_fast.run()
    except Exception as e:  # noqa: BLE001
        errs.append(f'scout_fast: {e}'[:120])
    try:  # 12/18 빠른 트랙 편입(B 일감 20261218-지표탐사-시험, 서버 회차): 대만 수출수주·SEAJ·VIX1D·C SUN·CHPT·Robinhood 신용 받기·알림 카드(코드만, 토큰 0)
        import scout_fast2
        errs += scout_fast2.run()
    except Exception as e:  # noqa: BLE001
        errs.append(f'scout_fast2: {e}'[:120])
    try:  # 12/20 석스님 — 중국 메모리 도매(채널) 시세 + CFM 주간 채널가(코드만, 토큰 0). 공개 core/series/mem_cn.json
        import feed_mem_cn
        MEMCN.update(feed_mem_cn.run(errs) or {})
    except Exception as e:  # noqa: BLE001
        errs.append(f'mem_cn: {e}'[:120])
    try:
        va = vast(errs)
    except Exception as e:  # noqa: BLE001 — Vast.ai가 막혀도 다른 칸은 그대로
        va = 0
        errs.append(f'vast: {e}'[:120])
    cu, cu_state = customs(errs)
    cn, cn_state = customs_nation(errs)
    try:
        tw_mem_backfill(errs)
    except Exception as e:  # noqa: BLE001
        errs.append(f'tw_mem_backfill: {e}'[:120])
    try:
        odm = tw_odm_backfill(errs)
    except Exception as e:  # noqa: BLE001
        odm = 0
        errs.append(f'tw_odm_backfill: {e}'[:120])
    try:
        ml = mem_lead(errs)
    except Exception as e:  # noqa: BLE001
        ml = 0
        errs.append(f'mem_lead: {e}'[:120])
    ok = not any(e.startswith('taiwan') for e in errs)
    feed.report('feed-industry', ok, taiwan_rows_added=tw, tw_odm_filled=odm, dram_rows_added=dr, mem_public_points=mp, mem_spot=MEM_LAST or None, mem_cn=MEMCN or None, mem_lead_points=ml, customs_rows_added=cu, customs=cu_state, customs_nation_rows_added=cn, customs_nation=cn_state, vast_rows_added=va,
                errors=len(errs), error_sample=errs[:5])
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
