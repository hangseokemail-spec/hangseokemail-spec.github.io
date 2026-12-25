#!/usr/bin/env python3
"""feed-mem-cn — 중국 메모리 도매(채널) 시세 (12/20 석스님 "이런 자료 꾸준히 수집해서 … 해봐").

원천 둘(키 없음, 공개):
1) 电脑报价网 diannaobaojia.com — 중국 도매 채널 참고가(위안, 세전, 소매가 아님), 하루 한 번(베이징 11시 무렵) 갱신.
   사이트가 llms.txt로 안내한 구조화 접근 https://www.yunzhuanmi.com/bj/api.php 를 쓴다(전 사이트 긁기 금지 — 하루 2번 목록 + 첫날 한 번만 품목 기록).
   내용: 메모리(ram) 99줄·SSD(ssd) 166줄 — 金百达 刃 16G DDR5 6000 长鑫(CXMT) vs 海力士M 처럼 칩 표기가 있어 CXMT 할인폭을 잴 수 있다.
2) CFM 闪存市场 chinaflashmarket.com — 주간(화 11:00 베이징) 채널 모듈·SSD·칩 현물 달러가와 NAND·DRAM 지수.

만드는 것:
- 서버 장부: 날마다 받은 원본 그대로 <장부>/raw/mem_cn/<날짜>.json, 품목별 값 표 prices.json(첫날 30일 기록 메움)
- series mem_cn:<바구니>_idx(같은 품목 바구니 같은 비중 사슬 지수, 첫날=100) · mem_cn:cxmt_disc_<용량>(%) · mem_cn:<ram|ssd>_<up|down|flat>
  · cfm:<품목>(달러, 주간) · cfm:dram_index·cfm:nand_index
- 공개 core/series/mem_cn.json — 바구니 1·7·14일 변화, CXMT 할인폭, 오르내림 폭, 큰 움직임, CFM 주간표(공개 시세라 그대로 — 보유·비중 없음)

    python3 core/data/feed_mem_cn.py          # 받기 + 공개 파일
    python3 core/data/feed_mem_cn.py selftest
"""
import datetime as dt
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import feed  # noqa: E402
import ledger  # noqa: E402

API = 'https://www.yunzhuanmi.com/bj/api.php'
CFM = 'https://www.chinaflashmarket.com/price/'
CFM_PAGES = {'ddrchannel': '메모리 모듈(채널)', 'ssdchannel': 'SSD(채널)', 'ddr': 'DRAM 칩 현물', 'ddroem': '노트북 모듈(OEM)'}
OUT = os.path.join(HERE, '..', 'series', 'mem_cn.json')

KIT_RE = re.compile(r'[*×xX]\s*[2-4]\s*\)|\(\s*\d+G\s*[*×xX]|套')
CHIP_RE = re.compile(r'(国产)?长鑫|CXMT|海力士\s*[MA]?|SK\s*hynix', re.I)


def _cap(spec, name):
    m = re.search(r'/\s*(\d+)\s*G\b', spec or '') or re.search(r'(\d+)\s*G(?:B)?\b', name or '')
    return int(m.group(1)) if m else None


def _ssd_cap(spec, name):
    s = f'{name} {spec}'
    m = re.search(r'(?<![\d.])([124])\s*T(?:B)?\b', s, re.I)
    if m:
        return int(m.group(1)) * 1000
    m = re.search(r'(?<!\d)(\d{3,4})\s*G(?:B)?\b', s, re.I)
    return int(m.group(1)) if m else None


def _ram_gen(spec, name):
    s = f'{spec} {name}'.upper()
    return 'DDR5' if 'DDR5' in s else 'DDR4' if 'DDR4' in s else 'DDR3' if 'DDR3' in s else None


BASKETS = {   # id: (이름, 품목 고르기)
    'ddr5_16g': ('DDR5 16GB 한 장', lambda x: x['cat'] == 'ram' and _ram_gen(x['spec'], x['name']) == 'DDR5' and _cap(x['spec'], x['name']) == 16 and not KIT_RE.search(x['name'])),
    'ddr5_32g': ('DDR5 32GB 한 장', lambda x: x['cat'] == 'ram' and _ram_gen(x['spec'], x['name']) == 'DDR5' and _cap(x['spec'], x['name']) == 32 and not KIT_RE.search(x['name'])),
    'ddr4_16g': ('DDR4 16GB 한 장', lambda x: x['cat'] == 'ram' and _ram_gen(x['spec'], x['name']) == 'DDR4' and _cap(x['spec'], x['name']) == 16 and not KIT_RE.search(x['name'])),
    'ssd_1t': ('NVMe SSD 1TB', lambda x: x['cat'] == 'ssd' and 'SATA' not in (x['name'] + x['spec']).upper() and _ssd_cap(x['spec'], x['name']) == 1000),
    'ssd_2t': ('NVMe SSD 2TB', lambda x: x['cat'] == 'ssd' and 'SATA' not in (x['name'] + x['spec']).upper() and _ssd_cap(x['spec'], x['name']) == 2000),
}


def _store():
    p = os.path.join(ledger.root(), 'raw', 'mem_cn')
    os.makedirs(p, exist_ok=True)
    return p


def fetch_lists():
    out, day, upd = [], None, None
    for cat in ('ram', 'ssd'):
        d = feed.get(f'{API}?action=list&cat={cat}&size=200&page=1')
        if not d.get('ok'):
            raise RuntimeError(f'{cat} ok=false')
        data = d['data']
        day = data.get('date') or day
        out += data['list']
    try:
        upd = (feed.get(f'{API}?action=meta').get('data') or {}).get('updated_at')
    except Exception:  # noqa: BLE001
        pass
    return day, upd, out


def chip_pairs(items):
    """같은 상표·같은 줄·같은 용량·같은 속도에서 长鑫(CXMT) vs 海力士 값 차이 — 할인폭 % = (하이닉스−CXMT)/하이닉스."""
    groups = {}
    for x in items:
        if x['cat'] != 'ram' or not x.get('price'):
            continue
        m = CHIP_RE.search(x['name'])
        if not m:
            continue
        key = x['name'][:m.start()].strip(' /')
        kind = 'cxmt' if ('长鑫' in m.group(0) or 'CXMT' in m.group(0).upper()) else 'hynix'
        if '长鑫' in x['name'] and '海力士' in x['name']:
            continue   # '海力士/长鑫' 섞어 파는 줄은 뺌
        groups.setdefault(key, {}).setdefault(kind, []).append(x)
    pairs = []
    for key, g in sorted(groups.items()):
        if 'cxmt' in g and 'hynix' in g:
            c = min(g['cxmt'], key=lambda r: r['price'])
            h = min(g['hynix'], key=lambda r: r['price'])
            pairs.append({'key': key, 'cap': _cap(c['spec'], c['name']), 'cxmt': c['price'], 'hynix': h['price'],
                          'cxmt_id': c['id'], 'hynix_id': h['id'], 'disc': round((h['price'] - c['price']) / h['price'] * 100, 2)})
    return pairs


def _chg(px, ids, d0, d1):
    rs = [px[i][d1] / px[i][d0] for i in ids if px.get(i, {}).get(d0) and px.get(i, {}).get(d1)]
    rs = [r for r in rs if 0.6 <= r <= 1.67]   # 원천 오타 막기(12/14 SNV3 1T 665→6360 같은 줄은 뺌)
    return (round((sum(rs) / len(rs) - 1) * 100, 2), len(rs)) if rs else (None, 0)


def chain_index(px, ids, dates):
    lv, out = 100.0, []
    for a, b in zip(dates, dates[1:]):
        c, n = _chg(px, ids, a, b)
        if n:
            lv *= 1 + c / 100
        out.append([b, round(lv, 3)])
    return [[dates[0], 100.0]] + out if dates else []


def _back(dates, day, n):
    t = dt.date.fromisoformat(day) - dt.timedelta(days=n)
    old = [d for d in dates if d <= t.isoformat()]
    return old[-1] if old else None


CFM_HIST = {}   # 12/20 지수 그림 자료(nand·dram → [[날짜, 값]])


def cfm(errs):
    rows, day = {}, None
    for page, label in CFM_PAGES.items():
        try:
            h = feed.get(CFM + page, raw=True).decode('utf-8', 'ignore')
        except Exception as e:  # noqa: BLE001
            errs.append(f'cfm {page}: {e}'[:120])
            continue
        s = re.sub(r'<script.*?</script>|<style.*?</style>', '', h, flags=re.S)
        s = html.unescape(re.sub(r'<[^>]+>', '|', s))
        s = re.sub(r'\s+', ' ', s)
        s = re.sub(r'(\| ?)+', '|', s)
        m = re.search(r'(\d{4}-\d{2}-\d{2}) \d{2}:\d{2}', s)
        if m:
            day = m.group(1)
        for name, p, chg, pct, prev, hi, lo in re.findall(
                r'\|([A-Za-z0-9][^|$]{3,40}?) ?\|\$\|([\d.]+)\|(-?[\d.]+)\|(-?[\d.]+)%\|\$([\d.]+)\|\$([\d.]+)\|\$([\d.]+)', s):
            slug = re.sub(r'[^0-9a-z]+', '_', name.lower()).strip('_')
            rows[slug] = {'name': name.strip(), 'group': label, 'price': float(p), 'pct': float(pct), 'prev': float(prev),
                          'hi': float(hi), 'lo': float(lo)}
        # 화면 오른쪽 '价格指数 NAND DRAM' 아래 지수 두 줄(NAND 먼저) — 모든 쪽에 같은 값
        for kind, (v, pct, d) in zip(('nand', 'dram'), re.findall(r'当前指数: \|(\d+)\|(-?[\d.]+)%\|(\d{4}-\d{2}-\d{2})', s)):
            rows[f'{kind}_index'] = {'name': f'CFM {kind.upper()} 지수', 'group': '지수', 'price': float(v), 'pct': float(pct), 'date': d}
        # 12/20 석스님 "차트가 있어야" — 지수 그림 안 자료(var data = NAND, var data1 = DRAM, 최근 30주쯤, 날짜는 월-일만) → 해를 거꾸로 붙여 통째로
        for kind, var in (('nand', 'data'), ('dram', 'data1')):
            mm = re.search(r'var ' + var + r' = (\[.*?\]);', h, re.S)
            last = (rows.get(f'{kind}_index') or {}).get('date')
            if not mm or not last:
                continue
            try:
                pts = json.loads(mm.group(1))
            except ValueError:
                continue
            y, prev, hist = int(last[:4]), last[5:], []
            for p in reversed(pts):
                md = str(p.get('date', ''))
                if not re.fullmatch(r'\d{2}-\d{2}', md) or p.get('index') is None:
                    continue
                if md > prev:
                    y -= 1
                hist.append([f'{y}-{md}', float(p['index'])])
                prev = md
            if hist:
                CFM_HIST[kind] = sorted(hist)
    n = 0
    if day and rows:
        kn = feed.now().isoformat(timespec='seconds')
        for slug, r in rows.items():
            sid = f'cfm:{slug}'
            past = [{'date': d, 'value': v, 'known_at': kn} for d, v in CFM_HIST.get(slug[:-6], []) if slug.endswith('_index') and d < (r.get('date') or day)]
            n += ledger.put_series(sid, past + [{'date': r.get('date') or day, 'value': r['price'], 'known_at': kn}])
            ledger.register(sid, src='cfm', unit='지수' if slug.endswith('_index') else '달러', freq='주(화 11:00 베이징)', axis=['semi'],
                            history='지수는 2026-05~(사이트 그림 자료로 채움), 가격은 2026-12-15~', note=f"CFM 闪存市场 {r['group']} — {r['name']}")
    return day, rows, n


CXMT_MAIN = {16: '金百达 刃灯条16G DDR5 6000Hz', 24: '金百达 星刃无灯24G DDR5 6000Hz'}   # 브리프 Desk 칸 설명과 같은 짝


def _main_pairs(pairs):
    """용량마다 대표 짝 하나 — 정해 둔 줄(CXMT_MAIN)이 있으면 그것, 없으면 이름순 첫 짝."""
    main = {}
    for p in pairs:
        if p['key'] == CXMT_MAIN.get(p['cap']):
            main[p['cap']] = p
    for p in pairs:
        main.setdefault(p['cap'], p)
    return main


SEED = os.path.join(os.path.dirname(OUT), 'mem_cn_seed.json')   # 12/23 되살린 이력(커밋 d954e5600, 12/21 20:32 수집)


def splice_hist(hist):
    """새로 계산한 이력의 첫날보다 앞선 날을 지난 공개 파일·씨앗 파일에서 이어 붙인다(바구니 구성이 바뀌어 이력이 짧아져도 그림이 끊기지 않게).
    지수·값 계열은 겹치는 첫날 값의 비율로 맞추고, 할인폭(cxmt_*)은 그대로."""
    olds = []
    for f in (OUT, SEED):
        try:
            olds.append(json.load(open(f, encoding='utf-8')).get('hist') or {})
        except (OSError, ValueError):
            pass
    for k, new in hist.items():
        for old in olds:
            o = old.get(k) or []
            if not new or not o or o[0][0] >= new[0][0]:
                continue
            od = dict((d, v) for d, v in o)
            d0 = new[0][0]
            if k.startswith('cxmt_'):
                r = 1.0
            else:   # 겹치는 날 값(없으면 그 앞 마지막 날 값 — 사이는 그대로였다고 봄)
                b = od.get(d0) or ([v for d, v in o if d < d0] or [None])[-1]
                if not b:
                    continue
                r = new[0][1] / b
            dp = 2 if k.startswith('cxmt_') else (0 if k.endswith('_px') else 3)
            pre = [[d, round(v * r, dp) if dp else round(v * r)] for d, v in o if d < d0]
            new[:0] = pre
        hist[k] = new[-60:]
    return hist


def run(errs):
    try:
        day, upd, items = fetch_lists()
    except Exception as e:  # noqa: BLE001
        errs.append(f'mem_cn list: {e}'[:120])
        return {}
    st = _store()
    json.dump({'date': day, 'updated_at': upd, 'got_at': feed.now().isoformat(timespec='seconds'), 'list': items},
              open(os.path.join(st, f'{day}.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    pp = os.path.join(st, 'prices.json')
    try:
        px = json.load(open(pp, encoding='utf-8'))
    except (OSError, ValueError):
        px = {}
    members = {b: [x['id'] for x in items if f(x)] for b, (_, f) in BASKETS.items()}
    pairs = chip_pairs(items)
    want = set(i for v in members.values() for i in v) | {p[k] for p in pairs for k in ('cxmt_id', 'hynix_id')}
    filled = 0
    # 12/23 고침: 예전엔 px에 아예 없는 품목만 30일 기록을 받았다. 그런데 px는 목록의 모든 품목 오늘 값을 쌓으므로,
    # 바구니 밖에 있다 늦게 바구니에 들어온 품목은 기록이 며칠뿐 → '절반 넘는 날' 조건에 걸려 DDR4 16GB 이력이 하루로 줄었다(12/22).
    # 이제 바구니·짝 품목 가운데 기록이 20일 미만이고 아직 채운 적 없는 것도 한 번 받는다(filled.json에 적어 되풀이 안 함).
    fp = os.path.join(st, 'filled.json')
    try:
        done = set(json.load(open(fp, encoding='utf-8')))
    except (OSError, ValueError):
        done = set()
    need = sorted(i for i in want if i not in px or (len(px[i]) < 20 and i not in done))
    for i in need:       # 최근 30 보고일 기록
        try:
            h = (feed.get(f'{API}?action=item&id={i}').get('data') or {}).get('history') or []
            px[i] = {**{r['d']: r['p'] for r in h if r.get('p')}, **px.get(i, {})}
            done.add(i)
            filled += 1
        except Exception as e:  # noqa: BLE001
            errs.append(f'mem_cn item {i}: {e}'[:120])
    for x in items:
        if x.get('price'):
            px.setdefault(x['id'], {})[day] = x['price']
    json.dump(px, open(pp, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    json.dump(sorted(done), open(fp, 'w', encoding='utf-8'))

    dates = sorted({d for v in px.values() for d in v})
    kn = feed.now().isoformat(timespec='seconds')
    board, hist, n = {}, {}, 0
    for b, (name, _) in BASKETS.items():
        ids = members[b]
        # 바구니 품목 절반 넘게 값이 있는 날만(30일 기록보다 앞선 드문 날은 한두 품목뿐이라 그림이 튐)
        ok_d = [d for d in dates if d <= day and sum(1 for i in ids if px.get(i, {}).get(d)) * 2 > len(ids)]
        idx = chain_index(px, ids, ok_d)
        hist[b] = idx[-60:]
        # 값 계열(위안) — 사슬 지수를 오늘 바구니 중앙값에 맞춰 바꾼 것(브리프 Desk 칸 숫자·그림)
        med = sorted(px[i][day] for i in ids if px.get(i, {}).get(day))
        if med and idx and idx[-1][1]:
            m0 = med[len(med) // 2]
            hist[b + '_px'] = [[d, round(v / idx[-1][1] * m0)] for d, v in idx[-60:]]
        row = {'name': name, 'n': len(ids)}
        for k in (1, 7, 14):
            d0 = _back(dates, day, k)
            c, m = _chg(px, ids, d0, day) if d0 else (None, 0)
            row[f'chg{k}'], row[f'n{k}'], row[f'from{k}'] = c, m, d0
        prices = sorted(px[i][day] for i in ids if px.get(i, {}).get(day))
        row['median'] = prices[len(prices) // 2] if prices else None
        board[b] = row
        sid = f'mem_cn:{b}_idx'
        n += ledger.put_series(sid, [{'date': d, 'value': v, 'known_at': kn} for d, v in idx])
        ledger.register(sid, src='diannaobaojia', unit='지수(첫날=100)', freq='일', axis=['semi'], history='2026-11-21~(첫날 30일 메움)',
                        note=f'중국 도매 채널 참고가(위안·세전) {name} 바구니 같은 비중 사슬 지수 — 공개 core/series/mem_cn.json')
    main = _main_pairs(pairs)
    for p in pairs:
        p['main'] = main.get(p['cap']) is p
    for p in [q for q in pairs if q['main']]:
        sid = f"mem_cn:cxmt_disc_{p['cap']}g"
        n += ledger.put_series(sid, [{'date': day, 'value': p['disc'], 'known_at': kn}])
        ledger.register(sid, src='diannaobaojia', unit='%', freq='일', axis=['semi'], history='2026-12-20~',
                        note=f"CXMT(长鑫) 할인폭 — {p['key']} 长鑫 vs 海力士 (하이닉스−CXMT)/하이닉스")
        for k in (7,):
            d0 = _back(dates, day, k)
            c0, h0 = px.get(p['cxmt_id'], {}).get(d0), px.get(p['hynix_id'], {}).get(d0)
            p[f'disc{k}'] = round((h0 - c0) / h0 * 100, 2) if (c0 and h0) else None
    for p in [q for q in pairs if q['main']]:   # CXMT 할인폭 날짜별(두 품목 값이 모두 있는 날) — 용량마다 대표 한 짝만(12/23: 16GB 짝이 셋으로 늘며 마지막 짝이 이력을 덮었다)
        c, h = px.get(p['cxmt_id'], {}), px.get(p['hynix_id'], {})
        hist[f"cxmt_{p['cap']}g"] = [[d, round((h[d] - c[d]) / h[d] * 100, 2)] for d in dates if d <= day and c.get(d) and h.get(d)][-60:]
    breadth = {}
    for cat in ('ram', 'ssd'):
        L = [x for x in items if x['cat'] == cat]
        cmp_ = [x for x in L if x.get('pct') is not None and x.get('price')]
        b = {'n': len(L), 'cmp': len(cmp_), 'up': sum(x['pct'] > 0 for x in cmp_), 'down': sum(x['pct'] < 0 for x in cmp_),
             'flat': sum(x['pct'] == 0 for x in cmp_), 'out': sum(bool(x.get('ask')) for x in L)}
        breadth[cat] = b
        for k in ('up', 'down', 'flat'):
            n += ledger.put_series(f'mem_cn:{cat}_{k}', [{'date': day, 'value': b[k], 'known_at': kn}])
            ledger.register(f'mem_cn:{cat}_{k}', src='diannaobaojia', unit='줄', freq='일', axis=['semi'], history='2026-12-20~',
                            note=f'중국 도매 채널 {cat} 전날보다 {k} 줄 수')
    movers = sorted([x for x in items if x.get('pct') and abs(x['pct']) < 60], key=lambda x: x['pct'])
    pick = lambda L: [{'cat': x['cat'], 'name': x['name'], 'price': x['price'], 'prev': x['prev'], 'pct': x['pct']} for x in L]  # noqa: E731
    hist = splice_hist(hist)
    cday, crows, cn = cfm(errs)
    out = {'about': '중국 메모리 도매(채널) 시세 — 电脑报价网(diannaobaojia.com) 채널 참고가(위안·세전·소매가 아님, 하루 한 번) + CFM 闪存市场 주간 채널가(달러). '
                    '바구니는 같은 품목 같은 비중. core/data/feed_mem_cn.py (12/20 석스님)',
           'src': {'daily': 'diannaobaojia.com (渠道参考价, 未税, 非最终售价)', 'weekly': 'chinaflashmarket.com (CFM)'},
           'date': day, 'src_updated': upd, 'updated': feed.now().strftime('%Y-%m-%d %H:%M KST'),
           'board': board, 'cxmt': pairs, 'breadth': breadth,
           'movers': {'down': pick(movers[:5]), 'up': pick(movers[::-1][:5])},
           'cfm': {'date': cday, 'rows': crows}, 'hist': hist}
    tmp = OUT + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as fh:
        json.dump(out, fh, ensure_ascii=False, separators=(',', ':'))
    os.replace(tmp, OUT)
    return {'date': day, 'items': len(items), 'filled': filled, 'rows_added': n + cn, 'cfm_date': cday,
            'ddr5_16g_7d': board['ddr5_16g']['chg7'], 'cxmt': [(p['cap'], p['disc']) for p in pairs]}


def selftest():
    a = {'cat': 'ram', 'name': '金百达 刃灯条16G DDR5 6000Hz 国产长鑫/C36(黑)', 'spec': 'DDR5 6000 / CL36 / 16G', 'price': 1540, 'id': 'a'}
    b = {'cat': 'ram', 'name': '金百达 刃灯条16G DDR5 6000Hz 海力士M/C36(黑/白)', 'spec': 'DDR5 6000 / CL36 / 16G', 'price': 1640, 'id': 'b'}
    k = {'cat': 'ram', 'name': '冰刃 32G(16G*2)6000 C28灯条 黑', 'spec': 'DDR5 6000 / 32G', 'price': 3705, 'id': 'k'}
    p = chip_pairs([a, b, k])
    assert len(p) == 1 and p[0]['disc'] == 6.1 and p[0]['cap'] == 16, p
    assert BASKETS['ddr5_16g'][1](a) and not BASKETS['ddr5_32g'][1](k)
    assert _ssd_cap('', '金士顿SNV3 1T 联保') == 1000 and _ssd_cap('512GB / NVMe', 'x') == 512
    px = {'a': {'d1': 100, 'd2': 110}, 'b': {'d1': 100, 'd2': 90}}
    assert _chg(px, ['a', 'b'], 'd1', 'd2') == (0.0, 2)
    print('feed_mem_cn selftest 통과')
    return 0


def main():
    if sys.argv[1:2] == ['selftest']:
        return selftest()
    errs = []
    r = run(errs)
    print(json.dumps(r, ensure_ascii=False), errs or '')
    return 0 if r else 1


if __name__ == '__main__':
    sys.exit(main())
