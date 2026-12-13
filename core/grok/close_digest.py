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
import datetime as dt, json, os, re, shutil, subprocess, sys, tempfile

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


class DriveError(Exception):
    pass


def drive_has(d):
    """있으면 True·없으면 False — rclone 자체가 실패(인증·경로·시간 초과)하면 DriveError(조용히 '없는 날'로 넘기지 않음)."""
    try:
        r = subprocess.run(['rclone', 'lsf', DRIVE, '--files-only', '--include', name(d)],
                           capture_output=True, text=True, timeout=60)
    except Exception as e:
        raise DriveError(f'rclone lsf 실패: {e}')
    if r.returncode != 0:
        raise DriveError(f'rclone lsf rc={r.returncode}: {r.stderr.strip()[-300:]}')
    return name(d) in r.stdout.splitlines()


def drive_get(d, to):
    try:
        r = subprocess.run(['rclone', 'copyto', f'{DRIVE}/{name(d)}', to], capture_output=True, text=True, timeout=120)
    except Exception as e:
        raise DriveError(f'rclone copyto 실패: {e}')
    if r.returncode != 0 or not os.path.exists(to):
        raise DriveError(f'rclone copyto rc={r.returncode}: {r.stderr.strip()[-300:]}')


def check():
    d = day()
    if os.path.exists(os.path.join(DONE, name(d))):
        return 0                      # 이미 소화함
    if os.path.exists(os.path.join(INBOX, name(d))):
        return 1
    try:
        return 1 if drive_has(d) else 0   # 마감판 없음 = 기준 미달인 날(아무것도 안 함)
    except DriveError as e:
        print(e)
        return 1                      # 드라이브가 깨졌으면 run이 돌아 실패로 드러나게


def load(p):
    with open(p, encoding='utf-8-sig') as f:   # 드라이브 사본의 BOM
        s = f.read().strip()
    try:
        return json.loads(s)
    except ValueError:               # 코드 블록·앞뒤 설명이 붙은 사본 — 첫 '{'~마지막 '}'
        i, j = s.find('{'), s.rfind('}')
        if i < 0 or j <= i:
            raise
        return json.loads(s[i:j + 1])


def strs(v):
    """문자열 하나로 온 칸(trigger·tickers)도 목록으로, None·숫자 섞여도 문자열만."""
    if isinstance(v, str):
        v = re.split(r'[,\s]+', v)
    return [str(x).strip() for x in (v or []) if x is not None and str(x).strip()]


def cls_of(it, trig):
    if it.get('tickers'):
        return '기업'
    if '다' in trig or '가' in trig:
        return '매크로'
    return '기타'


def cards(doc, d):
    trig = strs(doc.get('trigger'))
    out = []
    for i, it in enumerate(doc.get('items') or [], 1):
        url = (it.get('url') or '').strip()
        ko = (it.get('ko') or '').strip()
        if not url or not ko:
            continue
        au = (it.get('author') or '').strip()
        out.append({
            'event_id': f'grok-close:{d}:{i}', 'type': 'event', 'cls': cls_of(it, trig),
            'claim': ko, 'nums': [], 'syms': strs(it.get('tickers')), 'inds': [],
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
    tmp = None
    try:
        if os.path.exists(src):
            doc = load(src)
        else:
            if not drive_has(d):
                print(f'{name(d)} 없음 — 마감판 없는 날, 아무것도 안 함'); return 0
            tmp = os.path.join(tempfile.mkdtemp(), name(d))   # 임시로 받아 읽은 뒤에만 허브에 둠(깨진 파일이 inbox를 막지 않게)
            drive_get(d, tmp)
            doc = load(tmp)
            print('드라이브에서 받음')
    except DriveError as e:
        print(f'드라이브 실패 — {e}'); return 3
    except ValueError as e:
        print(f'{name(d)} JSON 못 읽음 — {e}'); return 4
    items = doc.get('items') or []
    if not items:
        print('글 0개 — close.json 만들지 않음')
    else:
        cs = cards(doc, d)
        if not cs:
            print(f'글 {len(items)}개인데 카드 0장(url·ko 칸 없음) — 형식 확인 필요'); return 5
        trig = strs(doc.get('trigger'))
        outd = os.path.join(led, 'digest', 'day', d)
        os.makedirs(outd, exist_ok=True)
        rec = {'date': d, 'edition': 'close', 'trigger': trig, 'run': doc.get('run'),
               'made_at': dt.datetime.now(KST).strftime('%Y-%m-%d %H:%M KST'), 'n': len(cs), 'cards': cs,
               'use': '편집장(06:57)·기자 — 그날 핫이슈보다 큰 일일 때만 (RUN-front 그록 X 마감판 줄)'}
        with open(os.path.join(outd, 'close.json'), 'w', encoding='utf-8') as f:
            json.dump(rec, f, ensure_ascii=False, indent=1)
        print(f'마감판 카드 {len(cs)}장 → digest/day/{d}/close.json · 기준 {",".join(trig) or "-"}')
    shutil.move(tmp or src, os.path.join(DONE, name(d)))   # 맨 마지막 — 앞에서 죽으면 다음 회차가 다시 함
    return 0

if __name__ == '__main__':
    sys.exit(check() if '--check' in A else run() if A and A[0] == 'run' else (print(__doc__) or 2))
