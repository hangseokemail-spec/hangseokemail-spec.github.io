#!/usr/bin/env python3
"""Active ETF 판 — Seok's Bridge 'Active ETF' 탭 자료(2026-11-30 선생님 06:01·06:07, Street MP 자리).

선생님: "액티브 ETF들 매일 정보 받아서 그네들의 아이디어 가져오자. 비중은 뭘 많이 가지고 있는지, 오늘 하루 뭘 사고 뭘 팔았는지,
공통적으로 많이 들고 있는게 뭔지.. 미국 주식을 대상으로 하는 것만 … 각 하우스 별로도 구분해주고 … 각 Etf별로도 … 수익률 넣고 …
모든 회사들 공통적으로 많이 들고 있는거 top10 … 시장을 이긴(에센피, 나스닥 기준.. 둘중 하나 선택) 상품들만 모아서 어떤걸 들고 있는지"

  python3 core/etf/board.py --hold <원장>/snap/etf/us_hold/state.json --hist <원장>/snap/etf/board_hist --out core/etf/board.json
입력: etf-us-changes(평일 20:10)가 채우는 국내 상장 액티브 ETF 52개의 미국 주식 보유(수량·비중) — 원장 snap/etf/us_hold/state.json
수익률: 토스증권 일봉(core/toss — 서버 토큰 하나 공유), 비교 기준은 같은 원화 ETF(TIGER 미국S&P500 360750 · TIGER 미국나스닥100 133690)
        — 환율 효과가 같아 공정하다. 1주·1·3·6개월·최근 200거래일.
샀다·팔았다: ETF마다 바로 앞 보유일 대비 **수량** 변화(±2% 넘게) — 비중은 주가 따라 움직이므로 수량으로 가린다. 새로 담음·뺌은 따로.
공개: 보유·비중은 운용사가 매일 공개하는 자료. 화면엔 우리 계산 결과만.
"""
import argparse, datetime as dt, json, os, sys

KST = dt.timezone(dt.timedelta(hours=9))
NOW = dt.datetime.now(KST)
HERE = os.path.dirname(os.path.abspath(__file__))
BENCH = {'spx': ('360750', 'S&P500'), 'ndx': ('133690', '나스닥100')}
PERIODS = {'1w': 5, '1m': 21, '3m': 63, '6m': 126, 'max': 199}
CANDLES = 300   # YTD(12/2 20:38 선생님 "시장을 이긴 상품에 YTD 하나 더")는 지난해 마지막 종가가 있어야 해서 200 → 300
QTY_EPS = 0.02
HOUSE_SHORT = {'삼성액티브자산운용': '삼성액티브', '삼성자산운용': '삼성', '한국투자신탁운용': '한국투자', '미래에셋자산운용': '미래에셋',
               '타임폴리오자산운용': '타임폴리오', 'KB자산운용': 'KB', '신한자산운용': '신한', 'NH-Amundi자산운용': 'NH-Amundi',
               '한화자산운용': '한화', '키움투자자산운용': '키움', '에셋플러스자산운용': '에셋플러스', 'DB자산운용': 'DB'}


def brand_of(e):
    """'KoAct (삼성액티브)'처럼 상품 브랜드 + 운용사 줄임말 — 선생님 11/30 06:12 'koact쪽도 넣어줘야 함'(브랜드로 찾으심)"""
    b = (e.get('name') or '').split(' ')[0]
    h = HOUSE_SHORT.get(e.get('house') or '', (e.get('house') or '').replace('자산운용', ''))
    return b if b == h else f'{b} ({h})'


PARTIAL = set()


def toss_closes(codes):
    """종목코드 → [(날짜, 종가)] 오래된 것부터. 토스 비밀값이 없으면 빈 dict."""
    if not (os.environ.get('TOSS_CLIENT_ID') and os.environ.get('TOSS_CLIENT_SECRET')):
        print('토스 비밀값 없음 — 수익률 없이 만든다')
        return {}
    sys.path.insert(0, os.path.join(HERE, '..', 'toss'))
    from toss import Toss, TossError
    t = Toss(os.path.join(os.environ.get('RUNNER_ROOT', '/srv/seoks'), 'state', 'toss'))
    out = {}
    for c in codes:
        for sym in (c, 'A' + c):
            try:
                # 토스 candles는 한 번에 최대 200개(openapi count maximum 200) — 300을 주면 아무것도 안 와서 12/2 20:50 판 수익률이
                # 다 비었다. 200개를 받고 가장 오래된 봉이 아직 올해면 nextBefore로 앞 구간(100개)을 한 번 더 받는다(YTD용 지난해 마지막 종가).
                r = t.get('/api/v1/candles', {'symbol': sym, 'interval': '1d', 'count': 200, 'adjusted': 'true'})
                bars = [(b['timestamp'][:10], float(b['closePrice'])) for b in (r or {}).get('candles', []) if b.get('closePrice')]
                if not bars:
                    continue
                bars = sorted(bars)
                nb = (r or {}).get('nextBefore')
                if nb and len(bars) >= 200 and bars[0][0] >= bars[-1][0][:4] + '-01-01':
                    try:
                        r2 = t.get('/api/v1/candles', {'symbol': sym, 'interval': '1d', 'count': CANDLES - 200, 'adjusted': 'true', 'before': nb})
                        more = [(b['timestamp'][:10], float(b['closePrice'])) for b in (r2 or {}).get('candles', []) if b.get('closePrice')]
                        seen = {d for d, _ in bars}
                        bars = sorted([x for x in more if x[0] not in seen] + bars)
                    except (TossError, TypeError, ValueError, KeyError):
                        PARTIAL.add(c)   # 앞 구간을 못 받음 — 올해 상장으로 잘못 보지 않게 YTD를 비운다
                out[c] = bars
                break
            except TossError:
                continue
            except (TypeError, ValueError, KeyError):
                continue
    print(f'토스 일봉 {len(out)}/{len(codes)}')
    return out


def rets(bars, partial=False):
    if not bars or len(bars) < 2:
        return {}
    last = bars[-1][1]
    out = {}
    for k, n in PERIODS.items():
        if len(bars) > n or k == 'max':
            base = bars[-(n + 1)][1] if len(bars) > n else bars[0][1]
            if base:
                out[k] = round((last / base - 1) * 100, 2)
    out['from'] = bars[-(PERIODS['max'] + 1)][0] if len(bars) > PERIODS['max'] else bars[0][0]
    out['asof'] = bars[-1][0]
    # YTD: 지난해 마지막 종가 기준. 올해 상장(받은 일봉이 다 올해이고 개수가 요청보다 적음)이면 첫날부터, 일봉이 모자라 지난해까지 못 닿으면 비움
    y0 = bars[-1][0][:4] + '-01-01'
    prev = [v for d, v in bars if d < y0]
    if prev and prev[-1]:
        out['ytd'] = round((last / prev[-1] - 1) * 100, 2)
    elif not partial and len(bars) < CANDLES and bars[0][1]:
        out['ytd'] = round((last / bars[0][1] - 1) * 100, 2)
        out['ytd_from'] = bars[0][0]
    return out


def load_uni(path):
    """원장 신규 ETF 장부에서 최근 30일 안 신규만 {코드: 줄}. 없으면 빈 dict."""
    if not path:
        return {}
    try:
        bk = json.load(open(path, encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    days = bk.get('recent_days') or 30
    today = NOW.date()
    out = {}
    for code, e in (bk.get('etfs') or {}).items():
        f = e.get('first')
        if not f or f == 'seed':
            continue
        try:
            age = (today - dt.date.fromisoformat(f)).days
        except ValueError:
            continue
        if age <= days:
            out[code] = dict(e, code=code, days=age)
    return out


def newcomer_rows(uni, etfs, common):
    """새로 들어온 ETF 칸 — 편입된 것은 기존 판과 견준다: 상위 종목, 공통 TOP30과 겹침, 다른 ETF가 안 든 '독자 픽', 가장 닮은 ETF."""
    by = {e['code']: e for e in etfs}
    held = {}
    for e in etfs:
        for t, _, _ in e['top']:
            held.setdefault(t, set()).add(e['code'])
    ctop = {r[0] for r in common}
    rows = []
    for code, u in sorted(uni.items(), key=lambda x: (x[1].get('first') or '', x[0]), reverse=True):
        r = {'code': code, 'name': u.get('name'), 'house': u.get('house'), 'first': u.get('first'), 'days': u.get('days'),
             'status': u.get('status') or '보유 대기', 'why': u.get('why') or '', 'src': u.get('src') or ''}
        e = by.get(code)
        if e:
            r['status'] = '편입'
            top10 = e['top'][:10]
            r['top'] = top10[:5]
            r['in_common'] = sum(1 for t, _, _ in top10 if t in ctop)
            r['own'] = [[t, nm, w] for t, nm, w in top10 if held.get(t, set()) <= {code}][:5]
            w0 = {t: w for t, _, w in e['top']}
            best = None
            for o in etfs:
                if o['code'] == code:
                    continue
                sim = sum(min(w, w0[t]) for t, _, w in o['top'] if t in w0)   # 겹친 비중(%) — 100이면 똑같은 바구니
                if not best or sim > best[1]:
                    best = (o, sim)
            if best and best[1] > 0:
                r['peer'] = {'code': best[0]['code'], 'name': best[0]['name'], 'overlap': round(best[1], 1)}
        rows.append(r)
    return rows


def ask_sources(uni, etf_dir):
    """편입·보유 대기인데 자동으로 홈페이지 원천을 못 찾은 신규 ETF → hq 편지(코드마다 한 번). 전략실·실행기가 registry.py에 대응표 한 줄."""
    need = [u for u in uni.values() if u.get('need_src') and u.get('status') in ('편입', '보유 대기')]
    if not need:
        return
    inbox = os.path.join(etf_dir, '..', 'signal', 'hq', 'inbox')
    if not os.path.isdir(inbox):
        return
    done = set()
    for root, _, fs in os.walk(inbox):
        for f in fs:
            if '-etf-새ETF원천-' in f:
                done.add(f.rsplit('-', 1)[-1][:-3])
    for u in need:
        if u['code'] in done:
            continue
        fn = os.path.join(inbox, NOW.strftime('%Y%m%d-%H%M') + '-etf-새ETF원천-' + u['code'] + '.md')
        open(fn, 'w', encoding='utf-8').write(
            f"# 새 액티브 ETF 홈페이지 원천 찾기 — {u.get('name')} ({u['code']})\n\n"
            f"- 보낸 곳: 서버 etf-board(O-etf-신규편입) · 받는 곳: hq · 급함: 다음 정기 · 종류: 요청\n"
            f"- 처음 본 날 {u.get('first')} · 상태 {u.get('status')} · 지금 원천 {u.get('src') or '없음'}(WiseReport면 하루 늦음) · 서버 결과 {u.get('probe') or '-'}\n"
            f"- 할 일: etf-tracker `pipeline/registry.py`에 이 ETF의 운용사 홈페이지 매개값 한 줄(같은 집 기존 줄 본보기, 찾기는 서버 `etf-probe`).\n"
            f"  찾으면 다음 20:10부터 그날 보유로 들어간다. 막힌 사이트를 돌아가지 않는다(etf-tracker CLAUDE.md 2절).\n")
        print('hq 편지:', os.path.basename(fn))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--hold', required=True)
    ap.add_argument('--hist', required=True)
    ap.add_argument('--out', default=os.path.join(HERE, 'board.json'))
    ap.add_argument('--uni', default='', help='원장 snap/etf/universe/seen.json — 새로 상장한 액티브 ETF 장부(O-etf-신규편입 12/8)')
    a = ap.parse_args()
    hold = json.load(open(a.hold, encoding='utf-8'))
    os.makedirs(a.hist, exist_ok=True)

    # 지난 스냅숏(ETF마다 지금 보유일보다 앞선 가장 최근 것)
    hist_files = sorted(f for f in os.listdir(a.hist) if f.endswith('.json'))
    past = {}
    for f in hist_files:
        try:
            past[f[:-5]] = json.load(open(os.path.join(a.hist, f), encoding='utf-8'))
        except (OSError, ValueError):
            pass

    def prev_of(code, asof):
        for d in sorted(past, reverse=True):
            p = past[d].get(code)
            if p and p.get('date') and p['date'] < asof:
                return p
        return None

    etfs, snap = [], {}
    for code, v in hold.items():
        c = v.get('cur') or {}
        h = c.get('h') or {}
        if not h:
            continue
        snap[code] = {'date': c.get('date'), 'h': {t: list(x[:3]) for t, x in h.items()}}
        names = {t: x[2] for t, x in h.items() if len(x) > 2}
        top = sorted(([t, names.get(t, t), round(float(x[1] or 0), 2)] for t, x in h.items()), key=lambda r: -r[2])
        chg = {'new': [], 'out': [], 'buy': [], 'sell': []}
        # 비교 기준(O-etf-3, 12/2): etf-us-changes가 state에 남긴 '바로 앞 거래일' 보유(prev, cmp=ok)가 먼저.
        # 판 스냅숏(board_hist)은 파일 이름이 가장 늦은 보유일이라 같은 날짜끼리 겹쳐 비교가 0줄이 됐다(12/1 20:46·12/2 03:50).
        pv = v.get('prev') or {}
        if v.get('cmp') == 'ok' and pv.get('h') and pv.get('date') and pv['date'] < (c.get('date') or ''):
            p = {'date': pv['date'], 'h': {t: list(x[:3]) for t, x in pv['h'].items()}}
        elif v.get('cmp') == 'nocmp':
            p = None   # 앞 거래일 보유가 빠짐 — 이틀치를 섞지 않는다
        else:
            p = prev_of(code, c.get('date') or '')
        if p:
            ph = p['h']
            # 설정·환매 몫 빼기(12/17 백테스트 — 12/2~12/16 '샀다·팔았다' 2,252건 중 약 39%가 ETF에 돈이 들고 나서
            # 모든 종목 수량이 같이 움직인 것이었다. 예: 12/10 0127M0 231종목 중 223개 '팔았다' = 환매).
            # 그 ETF 공통 보유 수량 변화의 중앙값을 '같이 움직인 몫'으로 보고, 종목 변화가 그보다 ±2% 넘게 다를 때만 매니저 매매로 센다.
            rat = sorted(float(x[0] or 0) / float(ph[t][0]) - 1 for t, x in h.items() if t in ph and float(ph[t][0] or 0) > 0)
            scale = (rat[len(rat) // 2] if len(rat) % 2 else (rat[len(rat) // 2 - 1] + rat[len(rat) // 2]) / 2) if rat else 0.0
            if abs(scale) > QTY_EPS:
                chg['scale'] = round(scale * 100, 1)   # 화면: '이 ETF는 돈이 들어와(나가) 모든 종목을 x% 같이 늘림(줄임)'
            for t, x in h.items():
                if t not in ph:
                    chg['new'].append([t, names.get(t, t), round(float(x[1] or 0), 2)])
                else:
                    q0, q1 = float(ph[t][0] or 0), float(x[0] or 0)
                    if q0 > 0:
                        act = (q1 / q0) / (1 + scale) - 1   # 같이 움직인 몫을 뺀 매니저 매매
                        if abs(act) > QTY_EPS:
                            row = [t, names.get(t, t), round((q1 / q0 - 1) * 100, 1), round(float(x[1] or 0) - float(ph[t][1] or 0), 2), round(act * 100, 1)]
                            chg['buy' if act > 0 else 'sell'].append(row)
            for t, x in ph.items():
                if t not in h:
                    chg['out'].append([t, x[2] if len(x) > 2 else t, round(float(x[1] or 0), 2)])
            chg['since'] = p['date']
        etfs.append({'code': code, 'name': c.get('name'), 'house': c.get('house'), 'asof': c.get('date'), 'src': c.get('src'),
                     'cmp': v.get('cmp') or ('ok' if p else 'nocmp'),
                     'n': len(h), 'top': top, 'chg': chg,
                     'country': c.get('country') or None})   # 미국 상장이 아닌 보유의 나라별 비중(O-etf-나라비중 12/8 — 원천 PDF 전체 보유, 운용사 공개 자료)

    # 수익률
    closes = toss_closes([e['code'] for e in etfs] + [b[0] for b in BENCH.values()])
    for e in etfs:
        e['ret'] = rets(closes.get(e['code']), e['code'] in PARTIAL)
    bench = {k: {'code': c, 'name': n, 'ret': rets(closes.get(c), c in PARTIAL)} for k, (c, n) in BENCH.items()}
    # '200일'은 ETF마다 출발일이 다를 수 있어(늦게 상장) 기준도 그 ETF 출발일부터 잰다
    for e in etfs:
        f = (e.get('ret') or {}).get('from')
        if not f:
            continue
        bm = {}
        for k, (c, n) in BENCH.items():
            bars = closes.get(c) or []
            base = next((v for d, v in bars if d >= f), None)
            if base and bars:
                bm[k] = round((bars[-1][1] / base - 1) * 100, 2)
        e['ret']['bmax'] = bm
        yf = e['ret'].get('ytd_from')   # 올해 상장 ETF는 기준도 그 첫날부터
        if yf:
            by = {}
            for k, (c, n) in BENCH.items():
                bars = closes.get(c) or []
                base = next((v for d, v in bars if d >= yf), None)
                if base and bars:
                    by[k] = round((bars[-1][1] / base - 1) * 100, 2)
            e['ret']['bytd'] = by

    # 설정·환매 어림(O-hq-증권상품시세 12/3) — 공공데이터 증권상품시세(T+1)로 etf-krx-daily가 만든 core/data/krx_etf/flows.json.
    # ETF별 최근 5거래일 (상장좌수 변화 × NAV) 합, 억원. 파일·값이 없으면 칸을 넣지 않는다(그림자부터 — 화면 한 줄은 사실만)
    fund_asof = None
    try:
        fl = json.load(open(os.path.join(HERE, '..', 'data', 'krx_etf', 'flows.json'), encoding='utf-8'))
        fund_asof = fl.get('asof')
        for e in etfs:
            f = (fl.get('etfs') or {}).get(e['code'])
            if f and f.get('f5') is not None:
                e['fund'] = {'f5': f['f5'], 'd1': f.get('d1'), 'n': f.get('n'), 'aum': f.get('aum'), 'asof': fund_asof}
    except (OSError, ValueError):
        pass

    # 집계
    N = len(etfs)

    def agg(group):
        m = {}
        for e in group:
            for t, nm, w in e['top']:
                r = m.setdefault(t, {'t': t, 'name': nm, 'cnt': 0, 'sum': 0.0})
                r['cnt'] += 1
                r['sum'] += w
        out = [[r['t'], r['name'], r['cnt'], round(r['sum'] / max(1, len(group)), 2)] for r in m.values()]
        return sorted(out, key=lambda r: (-r[2], -r[3]))

    common = agg(etfs)[:30]
    houses = {}
    for e in etfs:
        e['brand'] = brand_of(e)
        houses.setdefault(e['brand'], []).append(e)
    house_rows = []
    for hname, g in sorted(houses.items(), key=lambda x: -len(x[1])):
        by_w = sorted(agg(g), key=lambda r: (-r[3], -r[2]))[:15]
        house_rows.append({'house': hname, 'company': g[0].get('house'), 'etfs': [e['code'] for e in g], 'top': by_w})
    flow = {}
    for e in etfs:
        for kind in ('new', 'buy', 'sell', 'out'):
            for r in e['chg'].get(kind, []):
                f = flow.setdefault(r[0], {'t': r[0], 'name': r[1], 'new': 0, 'buy': 0, 'sell': 0, 'out': 0})
                f[kind] += 1
                if r[1] != r[0]:
                    f['name'] = r[1]
    flow_rows = sorted(flow.values(), key=lambda f: -(f['new'] + f['buy'] + f['sell'] + f['out']))
    asofs = sorted({e['asof'] for e in etfs if e['asof']})
    top_d = asofs[-1] if asofs else None
    n_same = sum(1 for e in etfs if e['asof'] == top_d)
    n_late = sum(1 for e in etfs if e['asof'] and e['asof'] != top_d)
    n_nocmp = sum(1 for e in etfs if e['cmp'] != 'ok')
    # 12/2 20:35 선생님 "15개 늦음, 잘못 계산함 이런 말 자체를 빼 — 38개 중 30개 반영이면 30/38 형태로만, 100%면 표현하지 말 것"
    uni = load_uni(a.uni)
    for e in etfs:
        u = uni.get(e['code'])
        if u:
            e['new'] = {'first': u['first'], 'days': u['days']}
    # 새로 상장한 ETF의 첫 보유는 비교할 앞날이 원래 없다 — 빠진 것으로 세지 않는다(O-etf-신규편입)
    n_ok = sum(1 for e in etfs if e['asof'] == top_d and (e['cmp'] == 'ok' or (e.get('new') and not (hold.get(e['code']) or {}).get('prev'))))
    head = f"{n_ok}/{N}" if top_d and n_ok < N else ''
    for e in etfs:
        e['late'] = bool(e['asof'] and top_d and e['asof'] != top_d)
    out = {'updated': NOW.isoformat(timespec='minutes'), 'asof': top_d, 'asof_range': [asofs[0], asofs[-1]] if asofs else None,
           'n_same_day': n_same, 'n_late': n_late, 'n_nocmp': n_nocmp, 'asof_note': head,
           'n_etfs': N, 'n_houses': len({e.get('house') for e in etfs}), 'n_brands': len(houses),
           'price_asof': (bench.get('spx') or {}).get('ret', {}).get('asof'), 'bench': bench, 'periods': list(PERIODS) + ['ytd'],
           'common': common, 'houses': house_rows, 'flow': flow_rows[:40], 'etfs': sorted(etfs, key=lambda e: (e['house'] or '', e['name'] or '')),
           'n_ok': n_ok, 'fund_asof': fund_asof, 'newcomers': newcomer_rows(uni, etfs, common),
           'note': '국내 상장 액티브 ETF 중 미국 주식만 · 운용사 공개 보유 · 샀다/팔았다는 바로 앞 거래일 대비 수량 ±2% · 수익률은 토스증권 일봉, 기준은 TIGER 미국S&P500·TIGER 미국나스닥100(같은 원화) · 매수·매도 권유 아님'}
    json.dump(out, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    # 지난 호에서도 Active ETF를 볼 수 있게(12/2 20:36 선생님) — 그날(KST) 마지막 판을 core/etf/hist/<날짜>.json 에 남긴다
    hd = os.path.join(os.path.dirname(os.path.abspath(a.out)), 'hist')
    os.makedirs(hd, exist_ok=True)
    json.dump(out, open(os.path.join(hd, NOW.strftime('%Y-%m-%d') + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    days = sorted(f[:-5] for f in os.listdir(hd) if f[:4].isdigit() and f.endswith('.json'))
    json.dump({'list': days}, open(os.path.join(hd, 'index.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    day = out['asof'] or NOW.strftime('%Y-%m-%d')
    json.dump(snap, open(os.path.join(a.hist, f'{day}.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    ask_sources(uni, os.path.dirname(os.path.abspath(a.out)))
    nchg = sum(len(e['chg'].get(k, [])) for e in etfs for k in ('new', 'out', 'buy', 'sell'))
    print(f"{head} · ETF {N}개 · 하우스 {len(houses)} · 보유일 {out['asof_range']} · 변화 {nchg}건 · 공통 1위 {common[0][0] if common else '-'}"
          f" · 수익률 있는 ETF {sum(1 for e in etfs if e['ret'])}")


if __name__ == '__main__':
    main()
