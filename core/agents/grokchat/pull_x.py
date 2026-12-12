#!/usr/bin/env python3
"""그록 밤사이 X 수집 받기·확인 — 서버 작업 grok-x-pull(매일 05:40·06:10·06:40, 할 일 없으면 skip_if). 주문 O-hq-그록활용 ①⑤(12/12 B 실행기).

  python3 core/agents/grokchat/pull_x.py run [--date 20261215]
  python3 core/agents/grokchat/pull_x.py --check   # 오늘 것을 이미 받았으면 0(건너뜀), 아니면 1

- 그록 예약 작업(ROLES.md ①, 매일 05:20)이 드라이브 `AI/Seoks App/에이전트 일감`에 `[그록X] <YYYYMMDD>` 문서를 둔다 → rclone(seoks-drive:)으로
  텍스트를 받아 허브 core/agents/grokchat/x/<YYYYMMDD>.md(원문)·.json(확인 결과).
- 확인(쓰기 전 규칙): 본문의 x.com 게시물 주소 중 무작위 2개를 X 공개 oEmbed(publish.twitter.com)로 열어 ① 게시물이 있는지 ② 계정이
  본문에 적힌 @이름과 같은지. 둘 다 맞아야 `use: true` — 하나라도 틀리면 그날 그록 재료는 쓰지 않는다(`use: false`·까닭).
- 숫자는 쓰지 않는다(브리프는 풀·원출처만). 이 파일은 핫이슈 '시장 반응' 근거 후보·출근 대화 '어젯밤 X 반응'·석코노미 주간 재료.
- 성적: core/agents/agent_eval.jsonl 한 줄(who grok — 제때(05:50 전 수정)·확인 2/2·항목 수). 06:40에도 없으면 '안 옴' 한 줄.
표준 라이브러리 + rclone. 토큰은 출력하지 않는다. 공개 저장소 — 보유·비중은 그록 글에도 없다(수집 주제만)."""
import datetime as dt, json, os, random, re, subprocess, sys, urllib.error, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
KST = dt.timezone(dt.timedelta(hours=9))
XDIR = os.path.join(HERE, 'x')
EVAL = os.path.join(ROOT, 'core', 'agents', 'agent_eval.jsonl')
REMOTE = os.environ.get('DRIVE_REMOTE', 'seoks-drive:')
FOLDER_ID = '1Bc5WYJvtJviCJR1OHexROVjJMArrElZf'  # AI/Seoks App/에이전트 일감 (ROLES.md)
RC = ['--drive-export-formats', 'txt', '--drive-root-folder-id', FOLDER_ID, '--low-level-retries', '5', '--retries', '2',
      '--timeout', '60s', '--contimeout', '20s', '--tpslimit', '4']
A = sys.argv[1:]
LAST_TRY = '06:40'


def now():
    return dt.datetime.now(KST)


def day():
    return A[A.index('--date') + 1] if '--date' in A else now().strftime('%Y%m%d')


def rclone(args, t=120):
    return subprocess.run(['rclone'] + args + RC, capture_output=True, text=True, timeout=t)


def find_doc(d):
    r = rclone(['lsjson', REMOTE, '--files-only', '--no-mimetype'])
    if r.returncode != 0:
        return None, 'rclone 목록 실패'
    rows = [x for x in json.loads(r.stdout or '[]') if re.match(r'^\[그록X\]\s*' + d + r'(\D|$)', x.get('Name', ''))]
    if not rows:
        return None, '없음'
    rows.sort(key=lambda x: x.get('ModTime', ''))
    return rows[-1], None


def oembed(url):
    q = 'https://publish.twitter.com/oembed?' + urllib.parse.urlencode({'url': url, 'omit_script': '1'})
    try:
        with urllib.request.urlopen(urllib.request.Request(q, headers={'User-Agent': 'seoks-grok-check/1'}), timeout=20) as r:
            j = json.loads(r.read().decode('utf-8', 'replace'))
        m = re.search(r'(?:twitter|x)\.com/([A-Za-z0-9_]+)', j.get('author_url') or '')
        return {'ok': True, 'handle': (m.group(1) if m else '').lower()}
    except urllib.error.HTTPError as e:
        return {'ok': False, 'why': f'HTTP {e.code}'}
    except Exception as e:
        return {'ok': False, 'why': type(e).__name__}


def verify(txt):
    urls = list(dict.fromkeys(re.findall(r'https?://(?:www\.)?(?:x|twitter)\.com/([A-Za-z0-9_]+)/status/(\d+)', txt)))
    if len(urls) < 2:
        return {'use': False, 'why': f'게시물 주소 {len(urls)}개(2개 미만)', 'checked': []}
    pick = random.sample(urls, 2)
    checked = []
    for handle, sid in pick:
        u = f'https://x.com/{handle}/status/{sid}'
        o = oembed(u)
        # 본문에 '@이름'으로 적힌 계정이 주소의 계정과 같은가 — 주소 앞뒤 200자 안의 @이름
        i = txt.find(sid)
        near = txt[max(0, i - 200): i + 50].lower()
        cited = set(re.findall(r'@([a-z0-9_]{2,15})', near))
        ok = o.get('ok') and o.get('handle') == handle.lower() and (not cited or handle.lower() in cited)
        checked.append({'url': u, 'exists': o.get('ok'), 'author': o.get('handle'), 'cited': sorted(cited)[:3], 'ok': bool(ok), 'why': o.get('why')})
    bad = [c for c in checked if not c['ok']]
    return {'use': not bad, 'why': None if not bad else '확인 실패: ' + '; '.join(f"{c['url']} ({'계정 다름' if c['exists'] else (c.get('why') or '없음')})" for c in bad),
            'checked': checked}


def evalrow(d, row):
    with open(EVAL, 'a', encoding='utf-8') as f:
        f.write(json.dumps(dict({'at': now().isoformat(timespec='minutes'), 'id': f'grok-x-{d}', 'who': 'grok'}, **row), ensure_ascii=False) + '\n')


def check():
    d = day()
    if os.path.exists(os.path.join(XDIR, d + '.json')):
        return 0
    return 1


def run():
    d = day()
    os.makedirs(XDIR, exist_ok=True)
    jp = os.path.join(XDIR, d + '.json')
    if os.path.exists(jp):
        print('이미 받음', d)
        return 0
    doc, why = find_doc(d)
    if not doc:
        if now().strftime('%H:%M') >= LAST_TRY:
            json.dump({'day': d, 'got': False, 'use': False, 'why': f'[그록X] {d} {why} ({LAST_TRY}까지)'}, open(jp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            evalrow(d, {'minutes': None, 'verdict': '안 옴', 'note': f'[그록X] {d} {why} — {LAST_TRY}까지 없음'})
        print('그록X 없음:', d, why)
        return 0
    r = rclone(['cat', REMOTE + doc['Name']])
    if r.returncode != 0:
        print('받기 실패 — 다음 회차에')
        return 0
    txt = r.stdout.replace('\r\n', '\n').lstrip('﻿').strip()
    open(os.path.join(XDIR, d + '.md'), 'w', encoding='utf-8').write(f"<!-- [그록X] {d} · 드라이브 수정 {doc.get('ModTime', '')} · 받음 {now().isoformat(timespec='minutes')} -->\n{txt}\n")
    v = verify(txt)
    mod = doc.get('ModTime', '')
    try:
        mt = dt.datetime.fromisoformat(mod.replace('Z', '+00:00')).astimezone(KST)
        on_time = mt.strftime('%Y%m%d') == d and mt.strftime('%H:%M') <= '05:50'
    except Exception:
        mt, on_time = None, None
    temp = next((l.strip() for l in txt.splitlines() if '시장 온도' in l), None)
    items = len(re.findall(r'https?://(?:www\.)?(?:x|twitter)\.com/[A-Za-z0-9_]+/status/\d+', txt))
    out = {'day': d, 'got': True, 'doc': doc['Name'], 'modified': mt.isoformat(timespec='minutes') if mt else mod, 'on_time': on_time,
           'items_with_url': items, 'temperature': temp, **v}
    json.dump(out, open(jp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    evalrow(d, {'minutes': None, 'verdict': '확인 통과' if v['use'] else '쓰지 않음', 'on_time': on_time,
                'note': f"게시물 주소 {items}개 · 무작위 2개 확인 {sum(c['ok'] for c in v['checked'])}/2" + (f" · {v['why']}" if v.get('why') else '')})
    print(json.dumps({k: out[k] for k in ('day', 'use', 'on_time', 'items_with_url', 'why')}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    if '--check' in A:
        sys.exit(check())
    sys.exit(run())
