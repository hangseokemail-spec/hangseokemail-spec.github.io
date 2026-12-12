#!/usr/bin/env python3
"""해외 유명 기관 리포트 사냥 — GPT가 찾고, 서버가 받아 글로벌 리서치 폴더로 (리포트함 규칙 9판, 2026-12-12).

석스님 12/12 19:31 "gpt한테 블랙록 등 해외 유명 기관이 최근 1개월 이내 발행한 리포트들 있다면 다운 받아서 리포트함에 채워넣으라고
얘기해 놔.. 맘껏 써먹어야지".

흐름(Claude 토큰 0):
  ① ask  (허브, 서버 report-gpt-ask — 오늘 한 번 + 매주 토 20:20): GPT 일감 `core/agents/tasks/req/<YYYYMMDD>-gpt-해외리포트.json` 한 장.
         GPT(Codex 웹 검색)가 블랙록·뱅가드·JP모건·골드만·모건스탠리·핌코 등 공개 PDF(로그인·가입 없이 받히는 것)의
         직접 주소를 JSON으로 돌려준다 → 실행기가 `out/<id>.gpt.json`으로 올림.
  ② fetch(원장, 서버 report-gpt-fetch — 매시 35분, 새 결과가 없으면 바로 끝): 결과의 주소를 받아
         · PDF인지(머리 %PDF)·쪽수 5쪽↑·발행일이 최근 --days일 안인지·이미 받은 주소/md5인지 확인
         · 드라이브 `AI/원장 보관/리포트/글로벌/<YYYY>/<MM>/YYYYMMDD_기관_제목.pdf`로 올림(copyto, 지우기 없음)
         → 같은 밤 report-global(global_in.py)이 늘 하던 대로 훑어 전략·매크로는 daily10 후보·종목 노트는 명부로,
           훑은 원문은 리포트함 `반영완료/글로벌/<YYYY-MM>`(반영된 것이라 지우지 않음 — 9판).
  장부(비공개 seoks-ledger) reports/gpt_hunt/index.json {url: {at, org, title, date, md5, pages, drive|why}}.
  공개 허브에는 일감·GPT 결과(공개 주소·제목)만 — 원문·요약은 올리지 않는다.

  python3 core/reports/gpt_hunt.py ask   [--days 30] [--hub .]
  python3 "$RUNNER_HUB/core/reports/gpt_hunt.py" fetch --ledger . [--days 30] [--max 40] [--dry]
  python3 core/reports/gpt_hunt.py selftest
"""
import argparse, datetime as dt, glob, hashlib, json, os, re, subprocess, sys, tempfile, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.environ.get('RUNNER_HUB') or os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)

KST = dt.timezone(dt.timedelta(hours=9))
NOW = dt.datetime.now(KST)
GLOBAL = os.environ.get('GLOBAL_DRIVE_PATH', 'AI/원장 보관/리포트/글로벌')
TAG = '해외리포트'
MAX_MB = 60
UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15'

ORGS = ('블랙록(BlackRock Investment Institute)', '뱅가드(Vanguard)', 'JP모건 자산운용(J.P. Morgan Asset Management, Guide to the Markets·Eye on the Market 포함)',
        '골드만삭스 자산운용(Goldman Sachs Asset Management)', '모건스탠리(Morgan Stanley Investment Management·Wealth)', '핌코(PIMCO)',
        '피델리티(Fidelity)', '인베스코(Invesco)', '스테이트 스트리트(State Street Global Advisors)', '슈로더(Schroders)', '아문디(Amundi)',
        'UBS(Chief Investment Office)', '알리안츠 GI(Allianz Global Investors)', '티로우프라이스(T. Rowe Price)', '캐피털 그룹(Capital Group)',
        '웰링턴(Wellington Management)', 'KKR', '아폴로(Apollo)', '누빈(Nuveen)', '프랭클린 템플턴(Franklin Templeton)', '노던 트러스트(Northern Trust)',
        'BNY(Investments)', '찰스 슈왑(Schwab)', '라자드(Lazard)', '맨 그룹(Man Group)', '브리지워터(Bridgewater, 공개 글만)')


def jload(p, d):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return d


# ── ① 일감 ───────────────────────────────────────────────────────────────
def prompt(days):
    since = (NOW - dt.timedelta(days=days)).strftime('%Y-%m-%d')
    return (
        f"너는 리포트 수집원이다. 해외 유명 운용사·투자은행·연구소가 {since} 이후(오늘 {NOW:%Y-%m-%d}까지) 발행한 리서치 리포트 중 "
        "**로그인·회원 가입·이메일 입력 없이 바로 받히는 공개 PDF**의 직접 주소를 찾아라. 기관(이 밖의 비슷한 급도 좋다): " + ', '.join(ORGS) + ".\n"
        "고를 것: 시장 전망(연간·분기 Outlook, Year Ahead), 주간·월간 시장 논평, 자산 배분, 매크로(금리·연준·인플레·달러), 섹터·테마(AI·반도체·전력·데이터센터·에너지), "
        "크레딧·채권 전망. 미국 시장을 다루는 것 먼저. 뺄 것: 한국 증권사, 상품 설명서·팩트시트·규정 문서, 마케팅 한 쪽짜리, 발행일을 확인 못 한 것, "
        "{since} 전 발행.\n"
        "규칙: pdf_url은 .pdf로 바로 받히는 주소(웹페이지 주소는 page_url에). 주소를 지어내지 말고 검색으로 실제로 본 것만. 발행일은 문서·페이지에 적힌 날짜(YYYY-MM-DD), "
        "확인 못 하면 넣지 마라. 같은 리포트는 한 번만. 최대 40건, 많을수록 좋다.\n"
        'JSON 하나만: {"items":[{"org":"한국어 기관 이름(예: 블랙록)","org_en":"영문 기관 이름","title":"원제목 그대로","date":"YYYY-MM-DD",'
        '"pdf_url":"https://….pdf","page_url":"https://…","kind":"outlook|weekly|monthly|allocation|macro|sector|thematic|credit",'
        '"why":"무엇을 다루는지 한 줄(한국어)"}],"missed":["찾았지만 로그인·가입이 필요해 뺀 것 한 줄씩"]}'
    )


def cmd_ask(a):
    rid = f"{NOW:%Y%m%d}-gpt-{TAG}"
    p = os.path.join(a.hub, 'core', 'agents', 'tasks', 'req', rid + '.json')
    if os.path.exists(p) or os.path.exists(os.path.join(a.hub, 'core', 'agents', 'tasks', 'out', rid + '.gpt.json')):
        print('이미 냄', rid); return
    req = {'id': rid, 'to': 'gpt', 'title': f'해외 유명 기관 리포트 사냥 — 최근 {a.days}일 공개 PDF', 'want': 'json', 'timeout_min': 40,
           'use': '서버 report-gpt-fetch가 주소를 받아 드라이브 글로벌 리서치 폴더로 → report-global(석스님 12/12 19:31 "gpt한테 … 리포트함에 채워넣으라고")',
           'prompt': prompt(a.days)}
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(req, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    kick = os.path.join(a.hub, 'core', 'runner', 'kick', 'agent-tasks.txt')
    os.makedirs(os.path.dirname(kick), exist_ok=True)
    open(kick, 'w', encoding='utf-8').write(f'{NOW.isoformat(timespec="minutes")} {rid}\n')
    print('일감 냄', rid)


# ── ② 받기 ───────────────────────────────────────────────────────────────
def results(hub):
    for f in sorted(glob.glob(os.path.join(hub, 'core', 'agents', 'tasks', 'out', f'*-gpt-{TAG}*.gpt.json'))):
        r = jload(f, {}).get('result')
        if isinstance(r, str):
            try:
                r = json.loads(re.sub(r'^```(?:json)?|```$', '', r.strip()).strip())
            except ValueError:
                r = {}
        for it in (r or {}).get('items') or []:
            if isinstance(it, dict):
                yield os.path.basename(f), it


def ok_date(s, days):
    m = re.match(r'(\d{4})-(\d{2})-(\d{2})', str(s or ''))
    if not m:
        return None
    try:
        d = dt.date(*map(int, m.groups()))
    except ValueError:
        return None
    return d if (NOW.date() - dt.timedelta(days=days)) <= d <= NOW.date() + dt.timedelta(days=1) else None


def pdf_pages(path):
    try:
        out = subprocess.run(['pdfinfo', path], capture_output=True, text=True, timeout=60).stdout
        m = re.search(r'^Pages:\s+(\d+)', out, re.M)
        return int(m.group(1)) if m else 0
    except (OSError, subprocess.TimeoutExpired):
        return 0


def download(url, dest):
    rq = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'application/pdf,*/*'})
    with urllib.request.urlopen(rq, timeout=60) as r, open(dest, 'wb') as f:
        n = 0
        while True:
            b = r.read(1 << 16)
            if not b:
                break
            n += len(b)
            if n > MAX_MB << 20:
                raise ValueError(f'{MAX_MB}MB 넘음')
            f.write(b)
    with open(dest, 'rb') as f:
        if not f.read(5).startswith(b'%PDF'):
            raise ValueError('PDF 아님(로그인·안내 화면)')


def cmd_fetch(a):
    import drive  # 같은 폴더 — rclone 연결
    ip = os.path.join(a.ledger, 'reports', 'gpt_hunt', 'index.json')
    idx = jload(ip, {'about': '해외 기관 리포트 사냥 장부(core/reports/gpt_hunt.py) — 주소별 받은 결과', 'items': {}})
    seen_md5 = {v.get('md5') for v in idx['items'].values() if v.get('md5')}
    todo = [(src, it) for src, it in results(HUB) if str(it.get('pdf_url') or '').startswith('http') and it['pdf_url'] not in idx['items']]
    if not todo:
        print('새 주소 없음'); return
    if not a.dry and not drive.remote()[0]:
        print('드라이브 연결 없음 — 다음 회차'); return
    got = bad = 0
    tmp = tempfile.mkdtemp(prefix='gpt_hunt_')
    for src, it in todo[:a.max]:
        url = it['pdf_url']
        rec = {'at': NOW.isoformat(timespec='minutes'), 'from': src, 'org': it.get('org'), 'title': it.get('title'), 'date': it.get('date')}
        d = ok_date(it.get('date'), a.days)
        try:
            if not d:
                raise ValueError(f'발행일 없음·{a.days}일 밖')
            p = os.path.join(tmp, hashlib.md5(url.encode()).hexdigest() + '.pdf')
            download(url, p)
            md5 = hashlib.md5(open(p, 'rb').read()).hexdigest()
            if md5 in seen_md5:
                raise ValueError('같은 파일 이미 받음')
            pages = pdf_pages(p)
            if pages < 5:
                raise ValueError(f'{pages}쪽 — 5쪽 미만')
            name = drive.drive_name(d.isoformat(), str(it.get('org') or it.get('org_en') or '해외기관'), str(it.get('title') or '제목없음'))
            dest = f'{GLOBAL}/{d:%Y}/{d:%m}/{name}'
            if not a.dry:
                x = drive.rclone(['copyto', p, '@R:' + dest], box=False, timeout=300)
                if x.returncode != 0:
                    raise RuntimeError('드라이브 올리기 실패 ' + drive.err(x))
            rec.update(md5=md5, pages=pages, drive=dest)
            seen_md5.add(md5); got += 1
            print('받음', pages, '쪽', name[:70])
        except Exception as e:  # noqa: BLE001
            rec['why'] = f'{type(e).__name__}: {str(e)[:120]}'; bad += 1
            print('건너뜀', str(it.get('title'))[:50], rec['why'])
        finally:
            for f in glob.glob(os.path.join(tmp, '*')):
                os.remove(f)
        if not a.dry:
            idx['items'][url] = rec
    os.rmdir(tmp)
    if not a.dry:
        idx['updated'] = NOW.isoformat(timespec='minutes')
        os.makedirs(os.path.dirname(ip), exist_ok=True)
        json.dump(idx, open(ip, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        open(ip + '.line', 'w', encoding='utf-8').write(f'받음 {got} · 건너뜀 {bad}')
    print(f"해외 기관 리포트: {'(시험) ' if a.dry else ''}받아 글로벌 폴더로 {got}편 · 건너뜀 {bad}편")


def cmd_selftest(a):
    assert ok_date(NOW.strftime('%Y-%m-%d'), 30) and not ok_date('2020-01-01', 30) and not ok_date('', 30)
    assert '블랙록' in prompt(30) and 'pdf_url' in prompt(30)
    print('selftest 통과')


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('ask'); s.add_argument('--days', type=int, default=30); s.add_argument('--hub', default=HUB)
    s = sub.add_parser('fetch'); s.add_argument('--ledger', default='.'); s.add_argument('--days', type=int, default=30)
    s.add_argument('--max', type=int, default=40); s.add_argument('--dry', action='store_true')
    sub.add_parser('selftest')
    a = ap.parse_args()
    {'ask': cmd_ask, 'fetch': cmd_fetch, 'selftest': cmd_selftest}[a.cmd](a)


if __name__ == '__main__':
    main()
