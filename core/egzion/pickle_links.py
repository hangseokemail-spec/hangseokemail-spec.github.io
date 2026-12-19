#!/usr/bin/env python3
"""이그전 링크 — 서버가 못 연 링크를 피클에게 넘기고, 피클이 연 본문을 이그전 서재에 합친다.

석스님 2026-12-17 15:36 "이그전 자료 잘 받아와야 함~ 이거 자료 정리 잘 해줘~ 링크 잘 안열리면 피클 시켜".
길: news-data `tools/egzion.py build`(텔레그램 이그전 방 + 블로그 RSS + 글 속 링크) → 못 연 링크 `data/archive/egzion/link_fail.json`
  → 이 스크립트(서버 egzion-pickle 07:55·18:55 올림, 08:45·19:45 받기)가
    드라이브 `AI/원장 보관/뉴스/이그전 링크/req_<YYYYMMDD>_<HHMM>.json`에 아직 안 맡긴 링크만 올림
  → 피클(예약 08:10·19:10)이 로그인된 브라우저로 열어 `res_<YYYYMMDD>_<HHMM>.json`을 같은 폴더에 올림
  → 받기 회차가 `egzion.py pickle-merge`로 합침(by: pickle). 피클이 못 연 것은 pickle_gave_up — 다시 맡기지 않음.
규칙 원본 `core/egzion/README.md`. 드라이브는 rclone 원격 seoks-drive:를 폴더 ID로 연다. 지우기 없음.

  python3 core/egzion/pickle_links.py run --nd <news-data 폴더> [--no-build]
"""
import datetime as dt, json, os, subprocess, sys, tempfile

KST = dt.timezone(dt.timedelta(hours=9))
FOLDER_ID = os.environ.get('EGZION_PICKLE_FOLDER_ID', '1V2gYWltswjMU_qeMZN7fsp3OBsuWogp9')  # AI/원장 보관/뉴스/이그전 링크
REMOTE = 'seoks-drive:'
RC = ['--drive-root-folder-id', FOLDER_ID, '--low-level-retries', '10', '--retries', '2', '--timeout', '60s', '--tpslimit', '4']
REQ_AGAIN_H = 36   # 맡긴 지 이만큼 지나도 답이 없으면 한 번 더 맡김


def rclone(args, timeout=120):
    r = subprocess.run(['rclone'] + args + RC, capture_output=True, text=True, timeout=timeout)
    if r.returncode:
        raise RuntimeError(f'rclone rc={r.returncode}: {r.stderr.strip()[-300:]}')
    return r.stdout


def jload(p, d):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


def jdump(o, p):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(o, f, ensure_ascii=False, indent=1)
        f.write('\n')


def run(nd, build=True, res_only=False):
    """res_only(서버 egzion-res, 12/19): 피클이 올린 res_*.json만 합치고 표만 다시 — 블로그 훑기·새로 맡기기는 안 함."""
    build = build and not res_only
    now = dt.datetime.now(KST)
    arc = os.path.join(nd, 'data', 'archive', 'egzion')
    st_p = os.path.join(arc, 'pickle_state.json')
    st = jload(st_p, {'asked': {}, 'seen_res': []})
    if build:
        subprocess.run([sys.executable, 'tools/egzion.py', 'build', '--max-fetch', '30'], cwd=nd, timeout=600)
    # 1) 받기 — 아직 안 본 res_*.json
    names = sorted(n.strip() for n in rclone(['lsf', REMOTE, '--files-only', '--include', 'res_*.json']).splitlines() if n.strip())
    merged = 0
    for n in names:
        if n in st['seen_res']:
            continue
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, n)
            rclone(['copyto', REMOTE + n, p])
            r = subprocess.run([sys.executable, 'tools/egzion.py', 'pickle-merge', p], cwd=nd, capture_output=True, text=True, timeout=120)
            print(n, r.stdout.strip(), r.stderr.strip()[-200:])
            for it in (jload(p, {}).get('items') or []):
                st['asked'].pop(it.get('url'), None)
            merged += 1
        st['seen_res'].append(n)
    if merged and (build or res_only):
        subprocess.run([sys.executable, 'tools/egzion.py', 'build', '--max-fetch', '0'], cwd=nd, timeout=300)   # 표 다시 씀
    # 2) 올리기 — 못 연 링크 중 아직 안 맡긴 것(또는 맡긴 지 REQ_AGAIN_H 지난 것)
    fails = [] if res_only else jload(os.path.join(arc, 'link_fail.json'), {}).get('links') or []
    todo = []
    for f in fails:
        t = st['asked'].get(f['url'])
        if t and (now - dt.datetime.fromisoformat(t)).total_seconds() < REQ_AGAIN_H * 3600:
            continue
        todo.append(f)
    if todo:
        name = f'req_{now:%Y%m%d_%H%M}.json'
        req = {'to': 'pickle', 'made': now.isoformat(timespec='minutes'),
               'how': '각 url을 로그인된 브라우저로 열어 본문 전체(PDF면 글자 전체, 그림 PDF면 쪽마다 읽은 글자)를 담아 '
                      f'같은 폴더에 res_{now:%Y%m%d}_<HHMM>.json 으로 올린다. 꼴: {{"by":"pickle","items":[{{"url":"요청 주소 그대로","ok":true,'
                      '"kind":"html|pdf","title":"","pages":0,"text":"본문"}}]}}. 못 열면 ok:false, why에 까닭. 요약하지 말고 원문 그대로.',
               'items': [{'url': f['url'], 'post': f.get('title'), 'why_server': f.get('why')} for f in todo]}
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, name)
            jdump(req, p)
            rclone(['copyto', p, REMOTE + name])
        for f in todo:
            st['asked'][f['url']] = now.isoformat(timespec='minutes')
    st['seen_res'] = st['seen_res'][-200:]
    st['updated'] = now.isoformat(timespec='minutes')
    jdump(st, st_p)
    print(json.dumps({'res_merged': merged, 'asked_now': len(todo), 'waiting': len(st['asked'])}, ensure_ascii=False))


if __name__ == '__main__':
    a = sys.argv[1:]
    if a and a[0] == 'run':
        run(a[a.index('--nd') + 1], build='--no-build' not in a, res_only='--res-only' in a)
    else:
        print(__doc__)
