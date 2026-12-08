#!/usr/bin/env python3
"""gemini-sheet-sync — 손 입력 심리 지표를 코드로 (O-hq-수치자동, 2026-12-08 석스님 "제미나이가 매일 재깍재깍 올려주고 잇어. 이거 받아").

서버 작업 gemini-sheet-sync 가 매일 06:12·06:40·10:20·18:20·22:20 KST 부른다. 토큰 0 — AI 판단 없음.
  python3 core/data/sheet_sync.py --hub .            # 시트 내보내기 + Cboe 풋콜 + 풀 파일 쓰기
  python3 core/data/sheet_sync.py --hub . --xlsx F   # 내려받은 xlsx로 시험(드라이브 안 부름)
  python3 core/data/sheet_sync.py --hub . --no-cboe  # Cboe 호출 없이

1) 제미나이 시트 「수치 조사_gemini」(탭 '일별 기록')를 rclone(seoks-drive:)으로 xlsx 내보내기 → zipfile·xml로 읽기.
   머리글 이름으로 칸을 찾는다: Fear & Greed 지수·기준일 / Total·Equity Put/Call·기준일 / Margin Debt 잔액·전년동월·YoY·기준월 / AAII Bull·Bear·기준일.
   같은 기준일이 여러 줄이면 아래(나중 수집) 줄이 이긴다(CNN 장중 값 → 마감치 정정, 예 12/4 47→41).
2) Cboe 풋콜: macro_more.cboe(같은 CDN 일별 통계 — cboe.com 일별 통계 페이지가 읽는 원출처)를 한 번 더 돌려 us_cboe를 채우고,
   풋콜은 us_cboe 값이 시트보다 먼저. 봇 차단 우회·미러 안 씀 — 막히면 시트 값.
3) 풀 파일 core/series/us_sentiment.json: data{기준일: fg·fg_rating·pc{total,equity,index}·aaii{bull,bear}·src}, margin{기준월: debit_mn·prev_mn·yoy}.
   이미 있는 날짜 값이 바뀌면 warn에 한 줄(값은 시트 최신으로). 손 입력(seoks data/manual.json)은 여기서 건드리지 않는다 —
   seoks scripts/flowpool.merge_manual 이 '손 입력보다 새 날짜만' 풀에서 더하고, 같은 날 다르면 pool_last.json에 경고만.
4) 같은 시트 P~W 칸(미 국채 10년물·2년물·3개월물 수익률·EFFR·하이일드 OAS와 각 기준일 — 2026-12-09 더함)은
   core/tools/late_fill.ingest_sheet가 서버 장부(fred:DGS10 등)에 '장부에 없는 날짜만' 넣는다(src gemini-sheet, 저녁 late-fill-verify가 FRED와 대조).
seoks 저장소에는 쓰지 않으므로 화~토 04:20~08:45 창에도 안전(풀 파일만).
"""
import argparse, datetime as dt, json, os, re, shutil, subprocess, sys, tempfile, zipfile
import xml.etree.ElementTree as ET

KST = dt.timezone(dt.timedelta(hours=9))
SHEET_ID = os.environ.get('GEMINI_SHEET_ID', '1A87drnPjcDJtBT1ryaOjOO0WYATT8yKmNwr9hdQGNbA')
TAB = '일별 기록'
NS = {'m': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main',
      'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
      'pr': 'http://schemas.openxmlformats.org/package/2006/relationships'}
# 칸 이름(머리글에 들어 있는 낱말 — 모두 들어 있어야 함, 대소문자 무시)
COLS = {
    'fg': ['fear', 'greed', '지수'], 'fg_rating': ['fear', 'greed', '등급'], 'fg_d': ['fear', 'greed', '기준일'],
    'pc_total': ['total', 'put/call'], 'pc_equity': ['equity', 'put/call'], 'pc_d': ['put/call', '기준일'],
    'm_debit': ['margin', '당월'], 'm_prev': ['margin', '전년동월'], 'm_yoy': ['margin', 'yoy'], 'm_month': ['margin', '기준월'],
    'a_bull': ['aaii', 'bull'], 'a_bear': ['aaii', 'bear'], 'a_d': ['aaii', '기준일'],
    'got': ['수집일자'],
}
SRC_SHEET = '수치 조사_gemini(제미나이 시트, 서버 gemini-sheet-sync)'
SRC_CBOE = 'Cboe 일별 옵션 통계(공동 풀 us_cboe)'


def now():
    return dt.datetime.now(KST)


# ── xlsx 읽기(표준 라이브러리) ──────────────────────────────────────────
def _col_idx(ref):
    s = re.match(r'[A-Z]+', ref).group(0)
    n = 0
    for ch in s:
        n = n * 26 + ord(ch) - 64
    return n - 1


def read_xlsx(path, tab=TAB):
    with zipfile.ZipFile(path) as z:
        return _read_zip(z, tab)


def _read_zip(z, tab):
    sst = []
    if 'xl/sharedStrings.xml' in z.namelist():
        for si in ET.fromstring(z.read('xl/sharedStrings.xml')).findall('m:si', NS):
            sst.append(''.join(t.text or '' for t in si.iter('{%s}t' % NS['m'])))
    wb = ET.fromstring(z.read('xl/workbook.xml'))
    rels = {r.get('Id'): r.get('Target') for r in ET.fromstring(z.read('xl/_rels/workbook.xml.rels')).findall('pr:Relationship', NS)}
    target = None
    sheets = wb.find('m:sheets', NS).findall('m:sheet', NS)
    for s in sheets:
        if s.get('name') == tab:
            target = rels.get(s.get('{%s}id' % NS['r']))
    if target is None:
        raise RuntimeError(f"탭 '{tab}' 없음 — 있는 탭: {[s.get('name') for s in sheets]}")
    target = target.lstrip('/')
    target = target if target.startswith('xl/') else 'xl/' + target
    rows = []
    for row in ET.fromstring(z.read(target)).find('m:sheetData', NS).findall('m:row', NS):
        out = {}
        for c in row.findall('m:c', NS):
            t, v = c.get('t'), c.find('m:v', NS)
            if t == 'e':      # 수식 오류(#N/A 등)는 빈칸
                val = ''
            elif t == 'inlineStr':
                val = ''.join(x.text or '' for x in c.iter('{%s}t' % NS['m']))
            elif v is None:
                val = ''
            elif t == 's':
                val = sst[int(v.text)] if (v.text or '').strip().isdigit() else ''
            else:
                val = v.text or ''
            out[_col_idx(c.get('r'))] = val
        if out:
            rows.append([out.get(i, '') for i in range(max(out) + 1)])
    return rows


# ── 값 다듬기 ────────────────────────────────────────────────────────────
def num(x):
    s = str(x or '').replace('$', '').replace(',', '').replace('%', '').replace('+', '').strip()
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def pnum(x):
    """퍼센트 칸: '42.7%'(글자) → 42.7, 퍼센트 서식 숫자 0.427 → 42.7."""
    v = num(x)
    if v is not None and '%' not in str(x) and abs(v) <= 1.5 and len(str(x).split('.')[-1]) > 2 and '.' in str(x):
        v = round(v * 100, 4)   # 퍼센트 서식 숫자는 xlsx에 0.2236처럼 소수 셋째 자리 넘게 들어옴 — '0.8'(%p) 같은 짧은 값은 그대로
    return v


def day(x):
    """'2026-12-07'·'2026/12/7'·'2026.12.07' 또는 엑셀 일련번호 → 'YYYY-MM-DD'(아니면 None)."""
    s = str(x or '').strip()
    m = re.match(r'^(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})', s)
    if m:
        try:
            return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3))).isoformat()
        except ValueError:
            return None
    try:
        f = float(s)
        if 20000 < f < 80000:
            return (dt.date(1899, 12, 30) + dt.timedelta(days=int(f))).isoformat()
    except ValueError:
        pass
    return None


def month(x):
    s = str(x or '').strip()
    m = re.match(r'^(\d{4})[-/.](\d{1,2})$', s)
    if m and 1 <= int(m.group(2)) <= 12:
        return f'{int(m.group(1)):04d}-{int(m.group(2)):02d}'
    d = day(x)
    return d[:7] if d else None


def find_cols(head):
    low = [str(h or '').lower() for h in head]
    out, miss = {}, []
    for k, words in COLS.items():
        hit = [i for i, h in enumerate(low) if all(w in h for w in words)]
        if k == 'fg':   # '지수'만 — 등급·기준일 칸과 안 겹치게
            hit = [i for i in hit if '등급' not in low[i] and '기준일' not in low[i]]
        if k == 'm_debit':
            hit = [i for i in hit if '전년' not in low[i]]
        if hit:
            out[k] = hit[0]
        else:
            miss.append(k)
    return out, miss


def newer(old_got, got):
    """같은 기준일 충돌: 수집일자가 둘 다 있으면 같거나 나중 줄만 이김(시트가 최신순이어도 안전). 없으면 아래 줄."""
    return not (old_got and got and got < old_got)


def parse_sheet(rows):
    """→ (data{기준일:{...}}, margin{월:{...}}, 머리글 빠진 칸)"""
    head = rows[0] if rows else []
    C, miss = find_cols(head)
    g = lambda r, k: (r[C[k]] if k in C and C[k] < len(r) else '')
    data, margin = {}, {}
    for r in rows[1:]:
        got = day(g(r, 'got'))
        d = day(g(r, 'fg_d'))
        if d and num(g(r, 'fg')) is not None:
            e = data.setdefault(d, {})
            if newer(e.get('fg_got'), got):
                e['fg'] = num(g(r, 'fg'))
                if str(g(r, 'fg_rating')).strip():
                    e['fg_rating'] = str(g(r, 'fg_rating')).strip()
                e['fg_got'] = got
        d = day(g(r, 'pc_d'))
        if d and num(g(r, 'pc_total')) is not None:
            e = data.setdefault(d, {})
            if newer(e.get('pc_got'), got):
                pc = {'total': num(g(r, 'pc_total'))}
                eq = num(g(r, 'pc_equity')) if num(g(r, 'pc_equity')) is not None else (e.get('pc') or {}).get('equity')
                if eq is not None:
                    pc['equity'] = eq
                e['pc'], e['pc_src'], e['pc_got'] = pc, SRC_SHEET, got
        d = day(g(r, 'a_d'))
        if d and num(g(r, 'a_bull')) is not None and num(g(r, 'a_bear')) is not None:
            e = data.setdefault(d, {})
            if newer(e.get('aaii_got'), got):
                e['aaii'] = {'bull': pnum(g(r, 'a_bull')), 'bear': pnum(g(r, 'a_bear'))}
                e['aaii_got'] = got
        m = month(g(r, 'm_month'))
        if m and num(g(r, 'm_debit')) is not None:
            o = margin.get(m) or {}
            if newer(o.get('got'), got):
                nv = {'debit_mn': num(g(r, 'm_debit')), 'prev_mn': num(g(r, 'm_prev')), 'yoy': pnum(g(r, 'm_yoy')), 'got': got}
                margin[m] = {k: (v if v is not None else o.get(k)) for k, v in nv.items()}
    return data, margin, miss


# ── 드라이브 내보내기 ────────────────────────────────────────────────────
def export_xlsx(dest_dir):
    if not shutil.which('rclone'):
        raise RuntimeError('rclone 없음(서버에서만 돈다)')
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'reports'))
    try:
        import drive   # core/reports/drive.py — seoks-drive: 먼저, 없으면 GDRIVE_RCLONE_TOKEN
        rem, env = drive.remote()
    except Exception:  # noqa: BLE001
        rem, env = 'seoks-drive:', dict(os.environ)
    if not rem:
        raise RuntimeError('드라이브 원격 없음(seoks-drive:)')
    r = subprocess.run(['rclone', 'backend', 'copyid', rem, SHEET_ID, dest_dir + '/', '--drive-export-formats', 'xlsx',
                        '--low-level-retries', '5', '--retries', '2', '--timeout', '60s'],
                       capture_output=True, text=True, timeout=180, env=env)
    files = [f for f in os.listdir(dest_dir) if f.lower().endswith('.xlsx')]
    if r.returncode != 0 or not files:
        tail = ' | '.join([l.strip() for l in (r.stderr or '').splitlines() if l.strip()][-2:])[:300]
        raise RuntimeError(f'시트 내보내기 실패(rc {r.returncode}): {tail}')
    return os.path.join(dest_dir, files[0])


# ── 풀 파일 ─────────────────────────────────────────────────────────────
def jload(p, d=None):
    """없으면 d, 깨졌으면 예외(빈 판으로 덮어써 기록을 잃지 않게)."""
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return d


def cboe_pc(hub, run):
    """us_cboe의 풋콜 {날짜: {total,equity,index}} — run이면 macro_more.cboe를 먼저 한 번(빈 날만 받음)."""
    res = None
    if run:
        sys.path.insert(0, os.path.join(hub, 'core', 'data'))
        try:
            import macro_more
            res = macro_more.cboe(hub)
        except Exception as e:  # noqa: BLE001
            res = {'ok': False, 'error': str(e)[:200]}
    try:
        d = (jload(os.path.join(hub, 'core', 'series', 'us_cboe.json'), {}) or {}).get('data') or {}
    except Exception as e:  # noqa: BLE001
        res = {**(res or {}), 'ok': False, 'read_error': type(e).__name__}
        d = {}
    out = {}
    for k, v in d.items():
        p = v.get('pc') or {}
        if p.get('total') is not None:
            out[k] = {x: p.get(x) for x in ('total', 'equity', 'index') if p.get(x) is not None}
    return out, res


def merge(old, sheet, margin, cpc):
    data = {k: dict(v) for k, v in (old.get('data') or {}).items()}
    mg = dict(old.get('margin') or {})
    warn = []
    for d, e in sheet.items():
        cur = data.setdefault(d, {})
        for k in ('fg', 'aaii'):
            if k in e:
                if cur.get(k) is not None and cur[k] != e[k]:
                    warn.append(f'{d} {k}: {cur[k]} → {e[k]} (시트 정정)')
                cur[k] = e[k]
                cur[k + '_src'] = SRC_SHEET
        if e.get('fg_rating'):
            cur['fg_rating'] = e['fg_rating']
        if 'pc' in e and d not in cpc and cur.get('pc_src') != SRC_CBOE:
            if cur.get('pc') and cur.get('pc_src') == SRC_SHEET and cur['pc'].get('total') != e['pc']['total']:
                warn.append(f"{d} pc: {cur['pc'].get('total')} → {e['pc']['total']} (시트 정정)")
            cur['pc'], cur['pc_src'] = e['pc'], SRC_SHEET
    for d, p in cpc.items():   # 원출처가 시트보다 먼저
        cur = data.setdefault(d, {})
        s = sheet.get(d, {}).get('pc')
        if s and s.get('total') is not None and abs(s['total'] - p['total']) > 0.011 and (cur.get('pc_src') != SRC_CBOE or cur.get('pc') != p):
            warn.append(f"{d} pc: Cboe {p['total']} ≠ 시트 {s['total']} (Cboe 씀)")
        cur['pc'], cur['pc_src'] = p, SRC_CBOE
    for m, v in margin.items():
        if mg.get(m) and mg[m].get('debit_mn') != v['debit_mn']:
            warn.append(f"{m} margin: {mg[m].get('debit_mn')} → {v['debit_mn']} (시트 정정)")
        mg[m] = {**v, 'src': SRC_SHEET}
    data = {k: data[k] for k in sorted(data) if k >= '2025-01-01' and data[k]}
    return data, {k: mg[k] for k in sorted(mg)}, warn


def today_row(rows):
    """오늘(KST) 수집일자 줄이 있나."""
    if not rows:
        return False
    C, _ = find_cols(rows[0])
    if 'got' not in C:
        return False
    t = now().date().isoformat()
    return any(C['got'] < len(r) and day(r[C['got']]) == t for r in rows[1:])


def load_rows(wait_until=None, rep=None):
    """시트 내보내기. wait_until(HH:MM KST)이면 오늘 줄이 생길 때까지 1분마다 다시(그 시각이 지나면 있는 그대로)."""
    import time
    tries = 0
    while True:
        tries += 1
        with tempfile.TemporaryDirectory() as td:
            rows = read_xlsx(export_xlsx(td))
        if not wait_until or today_row(rows):
            break
        hh, mm = map(int, wait_until.split(':'))
        if now() >= now().replace(hour=hh, minute=mm, second=0, microsecond=0):
            break
        time.sleep(60)
    if rep is not None and wait_until:
        rep['wait'] = {'until': wait_until, 'tries': tries, 'today_row': today_row(rows), 'at': now().strftime('%H:%M:%S')}
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--hub', default='.')
    ap.add_argument('--xlsx', help='내려받은 파일로 시험(드라이브 안 부름)')
    ap.add_argument('--no-cboe', action='store_true')
    ap.add_argument('--dry', action='store_true')
    ap.add_argument('--wait-today', metavar='HH:MM',
                    help='오늘(KST) 수집일자 줄이 생길 때까지 1분마다 다시 내보내기, 이 시각까지(수치 레이어 ① — 제미나이 06:13 보고)')
    A = ap.parse_args()
    hub = os.path.abspath(A.hub)
    p = os.path.join(hub, 'core', 'series', 'us_sentiment.json')
    old = jload(p, {}) or {}
    rep = {'at': now().isoformat(timespec='minutes')}
    sheet, margin = {}, {}
    try:
        if A.xlsx:
            x = A.xlsx
            rows = read_xlsx(x)
        else:
            rows = load_rows(A.wait_today, rep)
        sheet, margin, miss = parse_sheet(rows)
        if not A.dry:   # 늦게 오는 지표(국채 수익률·EFFR·하이일드 OAS) — 석스님 12/9 "못 찾는 건 제미나이한테 … 아침 수치 올릴 때 같이"
            try:
                sys.path.insert(0, os.path.join(hub, 'core', 'tools'))
                import late_fill
                rep['late_fill'] = late_fill.ingest_sheet(rows)
            except Exception as e:  # noqa: BLE001 — 심리 지표 반영은 막지 않음
                rep['late_fill'] = {'error': type(e).__name__}
        core_miss = [k for k in ('fg', 'fg_d', 'pc_total', 'pc_d') if k in miss]
        ok = len(rows) >= 2 and bool(sheet) and not core_miss
        rep['sheet'] = {'ok': ok, 'rows': max(0, len(rows) - 1), 'last': max(sheet) if sheet else None, 'missing_cols': miss}
        if not ok:
            rep['sheet']['error'] = '머리글·내용 이상(핵심 칸 빠짐 또는 읽은 값 0건)'
    except Exception as e:  # noqa: BLE001 — 시트가 막혀도 Cboe는 계속
        print('시트 실패:', str(e)[:500], file=sys.stderr)      # 자세한 건 서버 로그만
        rep['sheet'] = {'ok': False, 'error': type(e).__name__ + (' — 내보내기 실패' if '내보내기' in str(e) else '')}
    cpc, cres = cboe_pc(hub, run=not A.no_cboe and not A.dry)
    if cres and cres.get('errors'):
        cres = {**cres, 'errors': [str(x)[:60] for x in cres['errors']]}
    rep['cboe'] = cres or {'ok': None, 'note': '호출 안 함 — us_cboe 파일만 읽음'}
    data, mg, warn = merge(old, sheet, margin, cpc)
    prev = list(old.get('warn') or [])
    warn = [w for w in warn if w not in prev]
    last = lambda k: max([d for d, v in data.items() if v.get(k) is not None] or [None], key=lambda z: z or '')
    out = {
        'what': '미국 심리 지표(손 입력 대체) — CNN 공포탐욕·Cboe 풋콜·AAII·FINRA 신용잔고. 풍향계 Flow 손 입력 fg·pc·aaii·margin 자동화',
        'cols': {'fg': 'CNN Fear & Greed(0~100)', 'fg_rating': '등급', 'pc.total': '전체 풋콜', 'pc.equity': '주식 풋콜', 'pc.index': '지수 풋콜(Cboe만)',
                 'aaii.bull': 'AAII 강세 %', 'aaii.bear': 'AAII 약세 %(기준일 = 설문 마감 수요일, 공개는 다음 날)',
                 'margin.debit_mn': 'FINRA 증거금 차변 잔고(백만 달러, 기준월)', 'margin.yoy': '전년동월 대비 %'},
        'src': {'sheet': f'구글 시트 「수치 조사_gemini」 탭 {TAB}(rclone seoks-drive: xlsx 내보내기)',
                'cboe': 'core/series/us_cboe.json(macro_more.cboe — Cboe 일별 통계 원출처, 시트보다 먼저)'},
        'rule': '날짜 = 각 지표의 기준일(미국 날짜). 같은 기준일은 시트의 나중 줄이 이김. 손 입력은 덮지 않음(seoks flowpool이 새 날짜만 씀)',
        'by': 'core/data/sheet_sync.py (서버 gemini-sheet-sync, O-hq-수치자동)',
        'updated': now().isoformat(timespec='minutes'),
        'last': {'fg': last('fg'), 'pc': last('pc'), 'aaii': last('aaii'), 'margin': max(mg) if mg else None},
        'n': len(data), 'warn': (warn + list(old.get('warn') or []))[:30], 'run': rep,
        'data': data, 'margin': mg,
    }
    print(json.dumps({'last': out['last'], 'warn_new': warn, 'run': rep}, ensure_ascii=False))
    if A.dry:
        return 0
    cboe_ok = bool(cres and cres.get('ok'))
    if not rep['sheet'].get('ok') and not cboe_ok and not A.xlsx:
        print('시트·Cboe 둘 다 실패 — 풀 파일 그대로 둠', file=sys.stderr)
        return 1
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)
    return 0 if rep['sheet'].get('ok') else 2   # 2 = 시트만 실패(Cboe는 반영) — status에 남게


if __name__ == '__main__':
    sys.exit(main())
