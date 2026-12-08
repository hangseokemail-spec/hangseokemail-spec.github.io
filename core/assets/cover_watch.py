#!/usr/bin/env python3
"""표지 요청 감시 — 요청 파일이 올라오면 표지 그림실을 바로 깨운다 (2026-12-08 선생님 "1분마다 기다리기는 수정 필요.. 요청을 인지해서 처리하는 형태로").

  python3 core/assets/cover_watch.py run    새 요청마다 core/signal/cover-studio/inbox/ 에 '급함: 즉시' 편지 한 장
  python3 core/assets/cover_watch.py idle   할 일이 없으면 0, 있으면 1 (서버 skip_if용)

흐름: 앱이 core/assets/cover_requests/<앱>-<시각>.json 푸시 → 서버 cover-watch(1분 감시)가 편지 → 서버 signal-watch가
신호 수신기를 부름 → 수신기가 「표지 그림실」(trig_01HPMRH33iSCMNvE2cXBuH7r)을 fire_trigger로 실행(core/signal/README.md 6-2)
→ 그림실이 그 요청을 그리고 done/에 결과. 그림실은 기다리지 않는다(COVER_STUDIO.md 3절). 표준 라이브러리만, Claude 토큰 0.
같은 요청에는 편지를 한 번만 쓴다(inbox·inbox/done 안에 '-요청도착-<요청 이름>.md'가 있으면 건너뜀).
"""
import datetime as dt
import glob
import json
import os
import sys

KST = dt.timezone(dt.timedelta(hours=9))
HUB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REQ = os.path.join(HUB, 'core', 'assets', 'cover_requests')
BOX = os.path.join(HUB, 'core', 'signal', 'cover-studio', 'inbox')
TAG = '-요청도착-'


def pending():
    asked = set()
    for root, _, fs in os.walk(BOX):
        for f in fs:
            if TAG in f and f.endswith('.md'):
                asked.add(f.split(TAG, 1)[1][:-3])
    out = []
    for p in sorted(glob.glob(os.path.join(REQ, '*.json'))):
        stem = os.path.basename(p)[:-5]
        if stem in asked or os.path.exists(os.path.join(REQ, 'done', os.path.basename(p))):
            continue
        out.append(p)
    return out


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'run'
    todo = pending()
    if cmd == 'idle':
        sys.exit(1 if todo else 0)
    os.makedirs(BOX, exist_ok=True)
    now = dt.datetime.now(KST)
    for p in todo:
        name = os.path.basename(p)
        try:
            j = json.load(open(p, encoding='utf-8'))
        except (OSError, ValueError):
            j = {}
        rel = 'core/assets/cover_requests/' + name
        fn = os.path.join(BOX, f'{now:%Y%m%d-%H%M}{TAG}{name[:-5]}.md')
        with open(fn, 'w', encoding='utf-8') as o:
            o.write(f"# 표지 요청 도착 — {name}\n\n"
                    f"- 보낸 곳: 서버 cover-watch\n- 받는 곳: cover-studio\n- 급함: 즉시\n- 종류: 요청\n"
                    f"- 할 일: 「표지 그림실」(trig_01HPMRH33iSCMNvE2cXBuH7r)을 바로 실행 — 덧붙인 말 `[표지 요청] {rel}` (core/signal/README.md 6-2). 수신기는 그리지 않는다.\n"
                    f"- 읽을 파일: {rel}\n"
                    f"- 마감: {j.get('need_by') or '-'}\n"
                    f"- 앱: {j.get('app') or '-'} · 목적: {str(j.get('purpose') or '-')[:80]} · 그림 {len(j.get('items') or [])}장\n"
                    f"- 회신 받을 곳: 없음(그림실이 core/assets/cover_requests/done/에 결과)\n")
        print('편지:', os.path.basename(fn))
    if not todo:
        print('새 표지 요청 없음')


if __name__ == '__main__':
    main()
