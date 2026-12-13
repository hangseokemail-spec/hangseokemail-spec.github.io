#!/usr/bin/env python3
"""석스 출처 장부 — 일간지(석스 브리프)·주간지(석코노미)가 어느 원문으로 만들어졌는지 한 장에(12/13 16:26 석스님
"어디서 어떤 정보로 만들었는지 구글 시트 같은 걸로 정리 … 어떤 정보가 유용하게 계속 쓰이는지 보기도 편하고", 16:27 "석코노미도 마찬가지").

읽는 것(모두 이미 발행된 것 — 토큰 0):
  · 석스 브리프 잠긴 판 core/brief/locked/<날짜>.json — 핫이슈마다 근거 src[](이름·주소·등급)
  · 석코노미 호 core/seokonomy/issues/<날짜>.json(v3) — 탭마다 refs(증권사·제목·날짜, 주소는 화면에서 잠김)와 본문 [n] 쓴 횟수.
    잠긴 주소는 여기서 풀지 않는다(비밀번호 없음). 대신 같은 원문을 자료 풀(lens)·드라이브 '글로벌' 폴더 목록(--global, 서버 rclone)에서 다시 찾아 붙인다.
쓰는 것:
  · 비공개(--out, 서버에선 seoks-ledger src/): rows.jsonl(한 줄 = 한 번 쓰임) · 출처 장부.csv · 출처 순위.csv
  · 드라이브(--drive): 위 두 CSV를 「AI/Seoks App/출처 장부/」에 구글 시트로 바꿔 올림(전날 것은 지우고 새로 — 폴더 주소는 그대로)
  · 공개(--public): core/data/src_usage.json — 원천 이름별 쓴 횟수만(제목·주소 없음)
쓰기: python3 core/tools/src_ledger.py [--out DIR] [--global 목록.json | --global-rclone] [--drive] [--public]
"""
import argparse
import csv
import datetime as dt
import glob
import json
import os
import re
import subprocess
import sys
from collections import Counter, defaultdict
from urllib.parse import urlparse

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'core', 'seokonomy', 'tools'))
REMOTE = 'seoks-drive:'
DRIVE_DIR = 'AI/Seoks App/출처 장부'
GLOBAL_DIR = 'AI/원장 보관/리포트/글로벌'
NUM = re.compile(r'\[(\d+(?:\s*,\s*\d+)*)\]')
TABNAME = {'week': '한 주', 'depth': '깊이', 'cross': '겹쳐 읽기', 'core': '세 산업', 'next': '길목', 'calls': '말과 숫자'}


def jl(p):
    try:
        return json.load(open(p))
    except Exception:
        return None


def channel(url):
    u = urlparse(url or '')
    if u.netloc in ('t.me', 'telegram.me'):
        return 't.me/' + (u.path.strip('/').split('/') or [''])[0]
    if u.netloc.endswith('drive.google.com'):
        return '드라이브'
    return u.netloc.replace('www.', '')


def who_of(name):
    """'하나 중국/신흥국 전략 김경환(월스트리트견문 — …)' → '하나 중국/신흥국 전략 김경환'"""
    return re.split(r'[(（]', str(name or ''), maxsplit=1)[0].strip() or str(name or '')


def brief_rows():
    out = []
    for f in sorted(glob.glob(os.path.join(ROOT, 'core', 'brief', 'locked', '20*.json'))):
        d = jl(f)
        if not d:
            continue
        day = os.path.basename(f)[:10]
        for i, h in enumerate((d.get('front') or {}).get('hot') or []):
            where = str(h.get('title') or h.get('head') or h.get('h') or '')[:60]
            for s in h.get('src') or []:
                if not isinstance(s, dict):
                    continue
                out.append({'used': day, 'media': '석스 브리프', 'issue': day, 'part': f'핫이슈 {i + 1}', 'where': where,
                            'who': who_of(s.get('name')), 'grade': s.get('grade', ''), 'title': s.get('name', ''), 'date': '',
                            'url': s.get('url', ''), 'channel': channel(s.get('url')), 'times': 1})
    return out


def seokonomy_rows(pool):
    out = []
    for f in sorted(glob.glob(os.path.join(ROOT, 'core', 'seokonomy', 'issues', '20*.json'))):
        if re.search(r'-v\d\.json$', f):
            continue
        d = jl(f)
        if not d or d.get('v') != 3:
            continue
        no = d.get('issue') or ''
        for t in d.get('tabs') or []:
            text = json.dumps(t.get('blocks') or [], ensure_ascii=False)
            cnt = Counter(n for g in NUM.findall(text) for n in re.split(r'\s*,\s*', g))
            for r in t.get('refs') or []:
                url = r.get('url') or find_url(r, pool)
                out.append({'used': d.get('date', ''), 'media': '석코노미', 'issue': f'제{no}호' if no else d.get('date', ''),
                            'part': TABNAME.get(t['id'], t['id']), 'where': str(t.get('title') or '')[:60],
                            'who': r.get('broker', ''), 'grade': r.get('grade', ''), 'title': r.get('title', ''), 'date': r.get('date', ''),
                            'url': url, 'channel': channel(url) if url else '', 'times': cnt.get(str(r.get('n')), 0) or 1})
    return out


def norm(s):
    return re.sub(r'[\s·・()\[\]「」『』"\'.,_\-]', '', str(s or '')).lower()


def find_url(r, pool):
    """잠긴 주소 대신 같은 원문을 목록에서 찾는다: 증권사 + 날짜 + 제목 낱말 둘 이상."""
    b, d = norm(r.get('broker')), str(r.get('date') or '')
    words = [w for w in re.split(r'[\s,:·()「」]+', str(r.get('title') or '')) if len(w) >= 2]
    best, sc = '', 1
    for p in pool:
        hay = norm(p.get('broker', '') + p.get('title', '') + p.get('name', ''))
        if b and b not in hay:
            continue
        s = 1
        if d and (d == p.get('date') or d.replace('-', '') in hay):
            s += 2
        s += sum(1 for w in words if norm(w) in hay)
        if s > sc and s >= 3:
            best, sc = p.get('url', ''), s
    return best


def global_rclone():
    """드라이브 '글로벌' 폴더(연/월)의 PDF 목록 → [{title,url,date}] (서버 rclone)"""
    out = []
    try:
        js = subprocess.run(['rclone', 'lsjson', '-R', '--files-only', REMOTE + GLOBAL_DIR], capture_output=True, text=True, timeout=180)
        for x in json.loads(js.stdout or '[]'):
            if not x.get('ID'):
                continue
            name = os.path.splitext(x.get('Name', ''))[0]
            m = re.search(r'(20\d\d)[-.]?(\d\d)[-.]?(\d\d)', name)
            out.append({'title': name, 'name': x.get('Path', ''), 'date': f'{m.group(1)}-{m.group(2)}-{m.group(3)}' if m else '',
                        'url': f"https://drive.google.com/file/d/{x['ID']}/view"})
    except Exception as e:
        print('드라이브 글로벌 목록 못 읽음:', e, file=sys.stderr)
    return out


def rank(rows, today):
    g = defaultdict(lambda: {'times': 0, 'recent': 0, 'first': '9999', 'last': '', 'media': set(), 'grade': Counter(), 'channel': Counter()})
    cut = (today - dt.timedelta(days=30)).isoformat()
    for r in rows:
        k = r['who'] or r['channel']
        x = g[k]
        x['times'] += r['times']
        x['recent'] += r['times'] if r['used'] >= cut else 0
        x['first'] = min(x['first'], r['used'])
        x['last'] = max(x['last'], r['used'])
        x['media'].add(r['media'])
        if r['grade']:
            x['grade'][r['grade']] += 1
        if r['channel']:
            x['channel'][r['channel']] += 1
    out = []
    for k, x in g.items():
        out.append({'who': k, 'times': x['times'], 'recent30': x['recent'], 'first': x['first'], 'last': x['last'],
                    'media': '·'.join(sorted(x['media'])), 'grade': x['grade'].most_common(1)[0][0] if x['grade'] else '',
                    'channel': x['channel'].most_common(1)[0][0] if x['channel'] else ''})
    return sorted(out, key=lambda r: (-r['recent30'], -r['times'], r['who']))


COLS = [('used', '쓴 날'), ('media', '매체'), ('issue', '호'), ('part', '칸'), ('where', '어디에'), ('who', '원천'), ('grade', '등급'),
        ('title', '원문 제목'), ('date', '원문 날짜'), ('times', '본문에 쓴 횟수'), ('channel', '채널'), ('url', '주소')]
RCOLS = [('who', '원천'), ('recent30', '최근 30일'), ('times', '전체'), ('media', '매체'), ('grade', '등급'), ('channel', '채널'),
         ('first', '처음 쓴 날'), ('last', '마지막 쓴 날')]


def wcsv(path, rows, cols):
    with open(path, 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f)
        w.writerow([c[1] for c in cols])
        for r in rows:
            w.writerow([r.get(c[0], '') for c in cols])


def to_drive(files):
    for f in files:
        name = os.path.splitext(os.path.basename(f))[0]
        # 전날 시트 지우기 — 구글 시트는 rclone 목록에 '이름.xlsx'처럼 내보내기 확장자를 달고 보인다
        subprocess.run(['rclone', 'delete', '--drive-export-formats', 'csv', f'{REMOTE}{DRIVE_DIR}', '--include', f'/{name}.*', '--include', f'/{name}', '--max-depth', '1'],
                       capture_output=True, timeout=120)
        r = subprocess.run(['rclone', 'copyto', '--drive-import-formats', 'csv', '--drive-export-formats', 'csv', f, f'{REMOTE}{DRIVE_DIR}/{os.path.basename(f)}'],
                           capture_output=True, text=True, timeout=300)
        print('드라이브', name, '올림' if r.returncode == 0 else f'실패: {r.stderr[-200:]}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=os.path.join(ROOT, 'core', 'data', 'store', 'src_ledger'))
    ap.add_argument('--global', dest='glob_file')
    ap.add_argument('--global-rclone', action='store_true')
    ap.add_argument('--drive', action='store_true')
    ap.add_argument('--public', action='store_true')
    ap.add_argument('--today')
    a = ap.parse_args()
    today = dt.date.fromisoformat(a.today) if a.today else (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=9)).date()
    try:
        import refs_auto
        pool, _ = refs_auto.load_pool(None)
    except Exception:
        pool = []
    if a.glob_file:
        pool += jl(a.glob_file) or []
    if a.global_rclone:
        pool += global_rclone()
    rows = sorted(brief_rows() + seokonomy_rows(pool), key=lambda r: (r['used'], r['media'], r['part']), reverse=True)
    rk = rank(rows, today)
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, 'rows.jsonl'), 'w') as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    fa, fb = os.path.join(a.out, '출처 장부.csv'), os.path.join(a.out, '출처 순위.csv')
    wcsv(fa, rows, COLS)
    wcsv(fb, rk, RCOLS)
    nourl = sum(1 for r in rows if not r['url'])
    print(f'## 석스 출처 장부 {today} — 쓰임 {len(rows)}줄(브리프 {sum(r["media"] == "석스 브리프" for r in rows)} · 석코노미 {sum(r["media"] == "석코노미" for r in rows)}) · 원천 {len(rk)}곳 · 주소 없음 {nourl}')
    for r in rk[:10]:
        print(f"- {r['who']} — 최근 30일 {r['recent30']} · 전체 {r['times']} · {r['media']}")
    if a.public:
        pub = {'_설명': '석스 출처 장부 공개 몫 — 원천 이름별 쓴 횟수만(제목·주소는 비공개 장부와 드라이브 「AI/Seoks App/출처 장부」). core/tools/src_ledger.py',
               'updated': today.isoformat(), 'sources': [{k: r[k] for k in ('who', 'recent30', 'times', 'media', 'grade', 'last')} for r in rk]}
        json.dump(pub, open(os.path.join(ROOT, 'core', 'data', 'src_usage.json'), 'w'), ensure_ascii=False, indent=1)
    if a.drive:
        to_drive([fa, fb])
    return 0


if __name__ == '__main__':
    sys.exit(main())
