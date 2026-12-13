#!/usr/bin/env python3
"""그록 X 마감판 소화 — 서버 작업 grok-close-digest(화~토 06:25·06:30·06:35, 파일이 없으면 skip_if로 조용히 건너뜀).
일감 core/b/inbox/done/20261213-1045-그록마감판·레딧·지메일-원천정리.md 4번(석스님 12/13 07:26~07:29, duet 지휘) — 12/15 판부터.

  python3 core/grok/close_digest.py --check [--date 2026-12-15]   # 할 일이 없으면 0(건너뜀), 있으면 1
  python3 core/grok/close_digest.py run --ledger <seoks-ledger 폴더> [--date 2026-12-15]

- 원천: 허브 core/grok/inbox/<날짜>-close.json(그록이 06:20까지 커밋 — ORDERS.md 12/13 줄), 없으면 드라이브
  `AI/Seoks App/그록수집/<날짜>-close.json`(rclone seoks-drive:). 06:35 회차에도 없으면 아무것도 하지 않는다(파일 없음 = 기준 미달인 날).
- 글마다 소화 카드 하나(평소 카드 칸 — CONTRACT.md S2 공통 칸) → seoks-ledger digest/day/<날짜>/close.json. 출처 `grok-close`,
  맞은 기준(가·나·다·라)은 카드 `trigger`. 모델을 부르지 않는다(그록 글에 이미 `ko` 한국어 요약이 있음 — 토큰 0).
  axis·thr·stance는 비워 둔다(편집장이 읽을 때 판단 — 코드가 지어내지 않음). 숫자는 쓰지 않는다(nums 빈칸 — 브리프 숫자는 풀·원출처만).
- 처리한 원본은 허브 core/grok/inbox/done/<날짜>-close.json으로 옮긴다(드라이브에서 받은 것도 같은 자리에 남김).
표준 라이브러리 + rclone. 공개 저장소 — 보유·비중 없음."""
import datetime as dt, json, os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
INBOX = os.path.join(HERE, 'inbox')
DONE = os.path.join(INBOX, 'done')
KST = dt.timezone(dt.timedelta(hours=9))
DRIVE = os.environ.get('GROK_DRIVE', 'seoks-drive:AI/Seoks App/그록수집')
A = sys.argv[1:]
TRIG = {'가': '지수 마감 전 1시간 1.5%↑', '나': '시총 상위 100 마감 후 실적·시간외 7%↑',
        '다': '연준·정부·의회 중대 발표·수출통제·관세', '라': '빅테크 경영진 발언'}


def arg(k, d=None):
    return A[A.index(k) + 1] if k in A else d


def day():
    return arg('--date') or dt.datetime.now(KST).strftime('%Y-%m-%d')


def name(d):
    return f'{d}-close.json'


def drive_has(d):
    try:
        r = subprocess.run(['rclone', 'lsf', DRIVE, '--files-only', '--include', name(d)],
                           capture_output=True, text=True, timeout=60)
        return r.returncode == 0 and name(d) in r.stdout.split()
    except Exception:
        return False


def drive_get(d, to):
    r = subprocess.run(['rclone', 'copyto', f'{DRIVE}/{name(d)}', to], capture_output=True, text=True, timeout=120)
    return r.returncode == 0 and os.path.exists(to)


def check():
    d = day()
    if os.path.exists(os.path.join(DONE, name(d))):
        return 0                      # 이미 소화함
    if os.path.exists(os.path.join(INBOX, name(d))):
        return 1
    return 1 if drive_has(d) else 0   # 마감판 없음 = 기준 미달인 날(아무것도 안 함)


def load(p):
    with open(p, encoding='utf-8') as f:
        s = f.read().strip()
    if s.startswith('```'):          # 드라이브 사본이 코드 블록째 저장된 경우
        s = s.split('\n', 1)[1].rsplit('```', 1)[0]
    return json.loads(s)


def cls_of(it, trig):
    if it.get('tickers'):
        return '기업'
    if '다' in trig or '가' in trig:
        return '매크로'
    return '기타'


def cards(doc, d):
    trig = [t for t in (doc.get('trigger') or []) if t]
    out = []
    for i, it in enumerate(doc.get('items') or [], 1):
        url = (it.get('url') or '').strip()
        ko = (it.get('ko') or '').strip()
        if not url or not ko:
            continue
        au = (it.get('author') or '').strip()
        out.append({
            'event_id': f'grok-close:{d}:{i}', 'type': 'event', 'cls': cls_of(it, trig),
            'claim': ko, 'nums': [], 'syms': list(it.get('tickers') or []), 'inds': [],
            'axis': None, 'thr': None, 'window': 'close', 'conf': None, 'score': None, 'stance': None,
            'view': it.get('view'), 'rumor': bool(it.get('rumor')), 'posted': it.get('posted'), 'lang': it.get('lang'),
            'trigger': trig, 'trigger_ko': [TRIG.get(t, t) for t in trig],
            'src': [{'name': au or 'X', 'url': url, 'grade': 'C', 'src_key': f'grok-close:{au.lstrip("@") or "x"}'}],
            'source': 'grok-close', 'by': 'grok-close-digest(서버, 코드)',
        })
    return out


def run():
    d = day()
    led = arg('--ledger') or os.environ.get('LEDGER_DIR')
    if not led or not os.path.isdir(led):
        print('장부 폴더 없음(--ledger)'); return 2
    src = os.path.join(INBOX, name(d))
    os.makedirs(DONE, exist_ok=True)
    if not os.path.exists(src):
        if not drive_has(d) or not drive_get(d, src):
            print(f'{name(d)} 없음 — 마감판 없는 날, 아무것도 안 함'); return 0
        print('드라이브에서 받음')
    doc = load(src)
    cs = cards(doc, d)
    outd = os.path.join(led, 'digest', 'day', d)
    os.makedirs(outd, exist_ok=True)
    rec = {'date': d, 'edition': 'close', 'trigger': doc.get('trigger') or [], 'run': doc.get('run'),
           'made_at': dt.datetime.now(KST).strftime('%Y-%m-%d %H:%M KST'), 'n': len(cs), 'cards': cs,
           'use': '편집장(06:57 RUN-front)·기자 — 그날 핫이슈보다 큰 일일 때만 핫이슈 하나를 바꾸거나 오늘의 의미에 반영'}
    with open(os.path.join(outd, 'close.json'), 'w', encoding='utf-8') as f:
        json.dump(rec, f, ensure_ascii=False, indent=1)
    shutil.move(src, os.path.join(DONE, name(d)))
    print(f'마감판 카드 {len(cs)}장 → digest/day/{d}/close.json · 기준 {",".join(rec["trigger"]) or "-"}')
    return 0


if __name__ == '__main__':
    sys.exit(check() if '--check' in A else run() if A and A[0] == 'run' else (print(__doc__) or 2))
