#!/usr/bin/env python3
"""한경 컨센서스 20쪽 이상 산업·심층 리포트를 서버가 받아 경제 리포트함에 (주문 O-hq-한경큰리포트 1, 일회).

research(계정 B 「자료조사」)가 고른 목록(hk_big_1207.json — 날짜·증권사·제목·쪽수)을 받아,
  1) 리포트함·반영완료에 같은 제목이 이미 있으면 건너뛴다(report-keep이 네이버 쪽으로 넣은 것 등 — 제목 앞 10글자 비교),
  2) 한경 컨센서스 산업 리포트 목록(report_type=IN)에서 제목으로 report_idx를 찾고,
  3) https://consensus.hankyung.com/analysis/downpdf?report_idx=<번호> 를 4초 간격으로 받아(%PDF 확인)
  4) drive.py Box로 리포트함에 YYYYMMDD_증권사_제목.pdf (md5 중복 건너뜀, 지우기 없음, 장부 reports/drive/hk-big.jsonl).
403·429가 연달아 두 번이면 멈추고 결과에 verdict '서버 막힘'(대안: 선생님 PC Remote Control — research 카드).
결과: reports/drive/hk_big.json (개수·건마다 상태). 제목·증권사만 적고 본문은 적지 않는다.

  python3 core/reports/hk_big.py --ledger . [--list core/reports/hk_big_1207.json] [--dry]
"""
import argparse, datetime as dt, html, json, os, re, sys, tempfile, time, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import drive  # noqa: E402

KST = dt.timezone(dt.timedelta(hours=9))
BASE = 'https://consensus.hankyung.com'
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36',
      'Referer': BASE + '/analysis/list?report_type=IN', 'Accept-Language': 'ko-KR,ko;q=0.9'}
GAP = 4.0


class Blocked(Exception):
    pass


def norm(s):
    return re.sub(r'[^0-9A-Za-z가-힣]', '', html.unescape(s or '')).lower()


def get(url, binary=False):
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            b = r.read()
    except urllib.error.HTTPError as e:
        if e.code in (403, 429):
            raise Blocked(str(e.code))
        raise
    if binary:
        return b
    for enc in ('utf-8', 'cp949'):
        try:
            return b.decode(enc)
        except UnicodeDecodeError:
            pass
    return b.decode('utf-8', 'replace')


def rows_of(page):
    """목록 HTML → [(report_idx, 제목 정규화, 제목)]. 링크 글자와 그 앞뒤 400자에서 제목을 찾는다."""
    out = []
    for m in re.finditer(r'report_idx=(\d+)', page):
        idx = m.group(1)
        a = page.rfind('<a', 0, m.start())
        e = page.find('</a>', m.end())
        text = re.sub(r'<[^>]+>', ' ', page[a:e]) if a >= 0 and e > 0 else ''
        near = re.sub(r'<[^>]+>', ' ', page[max(0, m.start() - 400):m.end() + 400])
        out.append((idx, norm(text), norm(near), ' '.join(text.split())[:80]))
    return out


def list_pages(sdate, edate, text=''):
    rows, page = [], 1
    while page <= 6:
        q = {'sdate': sdate, 'edate': edate, 'now_page': page, 'search_value': '', 'report_type': 'IN',
             'pagenum': 80, 'search_text': text, 'business_code': ''}
        got = rows_of(get(BASE + '/analysis/list?' + urllib.parse.urlencode(q)))
        time.sleep(GAP)
        new = [r for r in got if r[0] not in {x[0] for x in rows}]
        if not new:
            break
        rows += new
        if text or len(got) < 40:
            break
        page += 1
    return rows


def find_idx(item, rows):
    """링크 글자에서 먼저(앞뒤 글자는 이웃 줄이 섞이니 링크 글자가 빈 줄만), 온 제목 → 앞 14 → 앞 10글자 순."""
    t = norm(item['title'])
    for k in (t, t[:14], t[:10]):
        if len(k) < 4:
            continue
        for col in (1, 2):
            hit = {r[0] for r in rows if k in r[col] and (col == 1 or not r[1])}
            if len(hit) == 1:
                return hit.pop()
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', default='.')
    ap.add_argument('--list', default=os.path.join(HERE, 'hk_big_1207.json'))
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    spec = json.load(open(a.list, encoding='utf-8'))
    items = spec['items']
    res = {'at': dt.datetime.now(KST).isoformat(timespec='minutes'), 'order': 'O-hq-한경큰리포트', 'list': os.path.basename(a.list),
           'n': {'skip_have': 0, 'up': 0, 'dup': 0, 'no_idx': 0, 'fail': 0}, 'verdict': '', 'items': []}
    box = drive.Box(a.ledger, 'hk-big')
    if not box.ok and not a.dry:
        res['verdict'] = '드라이브 연결 없음'
    else:
        box._list()
        have = [norm(re.sub(r'^\d{8}_[^_]+_', '', os.path.splitext(n)[0])) for n in box.names]
        todo = []
        for it in items:
            t = norm(it['title'])[:10]
            if it.get('research_up'):
                res['n']['skip_have'] += 1
                res['items'].append({**it, 'st': '이미 있음(research 올림)'})
            elif any(t and t in h for h in have):
                res['n']['skip_have'] += 1
                res['items'].append({**it, 'st': '이미 있음'})
            else:
                todo.append(it)
        blocked = 0
        try:
            need = [it for it in todo if not it.get('idx')]
            rows = list_pages(spec['sdate'], spec['edate']) if need else []
            res['list_rows'] = len(rows)
            for it in todo:
                idx = it.get('idx') or find_idx(it, rows)
                if not idx:
                    rows2 = list_pages(spec['sdate'], spec['edate'], it['title'][:20])
                    idx = find_idx(it, rows2)
                if not idx:
                    res['n']['no_idx'] += 1
                    res['items'].append({**it, 'st': '번호 못 찾음'})
                    continue
                if a.dry:
                    res['items'].append({**it, 'idx': idx, 'st': '찾음(시험)'})
                    continue
                try:
                    b = get(f'{BASE}/analysis/downpdf?report_idx={idx}', binary=True)
                    blocked = 0
                except Blocked as e:
                    blocked += 1
                    res['items'].append({**it, 'idx': idx, 'st': f'막힘 {e}'})
                    if blocked >= 2:
                        raise
                    time.sleep(GAP * 4)
                    continue
                time.sleep(GAP)
                if not b.startswith(b'%PDF'):
                    res['n']['fail'] += 1
                    res['items'].append({**it, 'idx': idx, 'st': 'PDF 아님'})
                    continue
                with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as f:
                    f.write(b)
                name = drive.drive_name(it['date'].replace('-', ''), it['broker'], it['title'])
                got = box.put(f.name, name, '한경 컨센서스', key=f'hk:{idx}', meta={'pages': it.get('pages'), 'by': 'research 목록 12/7'})
                os.unlink(f.name)
                if got is None:
                    res['n']['fail'] += 1
                    st = '올리기 실패'
                elif got.startswith('dup:'):
                    res['n']['dup'] += 1
                    st = '같은 파일 있음'
                else:
                    res['n']['up'] += 1
                    st = '올림'
                res['items'].append({**it, 'idx': idx, 'st': st, 'name': name})
        except Blocked:
            res['verdict'] = '서버 막힘 — 한경이 서울 서버 IP를 403·429로 막음. 대안: 선생님 PC Remote Control(research 카드)'
        except Exception as e:  # noqa: BLE001
            res['verdict'] = f'오류 {type(e).__name__}: {str(e)[:120]}'
        if not res['verdict']:
            res['verdict'] = '끝'
    os.makedirs(drive.ddir(a.ledger), exist_ok=True)
    json.dump(res, open(os.path.join(drive.ddir(a.ledger), 'hk_big.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps({'verdict': res['verdict'], 'n': res['n']}, ensure_ascii=False))
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'], 'a') as f:
            f.write(f"up={res['n']['up']}\n")


if __name__ == '__main__':
    main()
