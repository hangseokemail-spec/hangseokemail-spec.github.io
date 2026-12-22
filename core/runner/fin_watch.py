#!/usr/bin/env python3
"""금융 아침 확인 '마감 지나면 B로'(fin-watch, 토큰 0) — 2026-12-22, 일감 20261221-2040(담당표 core/a/FINANCE.md).

계정 A 스레드가 아침 확인 한 장(core/b/results/<날짜>/금융-<이름>-A.md)을 마감 + 10분까지 안 남기면, A 한도 표시가 꺼져 있어도
넘김표 core/a/HANDOFF.json 의 같은 몫(fin-*)을 core/b/inbox/ 에 한 장 쓴다 → signal-watch가 B 실행기를 깨움.

  python3 core/runner/fin_watch.py plan [--hub .] [--now ISO]   쓸 것만 보기
  python3 core/runner/fin_watch.py run  [--hub .] [--now ISO]

안 쓰는 때: 결과 파일이 있음 · 같은 이름 일감이 inbox/done/hold에 있음(A 한도 넘김과 파일 이름이 같아 겹치지 않음) · 그 요일 몫이 아님 ·
마감에서 4시간 넘게 지남 · 서버 화면 점검(core/ops/ui_probe/<날짜>-brief|market.json)이 정상이면 fin-brief·fin-cards(화면은 서버가 봤으니) ·
미국 휴장 다음 날의 fin-brief(판 없음).
"""
import argparse
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a_handoff as H  # noqa: E402
import ui_probe as U  # noqa: E402

KST = H.KST
GRACE = dt.timedelta(minutes=10)
UNTIL = dt.timedelta(hours=4)
SCREEN = {'fin-brief': 'brief', 'fin-cards': 'market'}   # 서버가 화면을 본 몫


def screen_ok(hub, day, what):
    d = U.load(os.path.join(hub, 'core', 'ops', 'ui_probe', f'{day}-{what}.json'))
    return isinstance(d, dict) and d.get('ok') is True


def plan(hub, now):
    """[(파일 이름, job, 마감)]"""
    now = now.astimezone(KST)
    day = now.date()
    cfg = U.load(os.path.join(hub, 'projects.json'), {}) or {}
    out = []
    for job in H.expand((U.load(os.path.join(hub, 'core', 'a', 'HANDOFF.json'), {}) or {}).get('jobs', [])):
        jid = str((job or {}).get('id') or '')
        if not jid.startswith('fin-') or (job.get('days') is not None and day.weekday() not in job['days']):
            continue
        try:
            hh, mm = (int(x) for x in job['at'].split(':'))
        except (KeyError, ValueError):
            continue
        at = dt.datetime.combine(day, dt.time(hh, mm), KST)
        if not at + GRACE <= now <= at + UNTIL:
            continue
        if os.path.exists(os.path.join(hub, 'core', 'b', 'results', f'{day:%Y%m%d}', f'금융-{jid[4:]}-A.md')):
            continue
        if jid == 'fin-brief' and U.us_closed(day, cfg):
            continue
        if jid in SCREEN and screen_ok(hub, day.isoformat(), SCREEN[jid]):
            continue
        name = H.fname(day, job)
        if not H.exists(hub, name):
            out.append((name, job, at))
    return out


def body(job, at, now):
    """넘김 일감 글은 a_handoff.body 그대로, 까닭 줄만 바꾼다."""
    why = (f'- 까닭: 계정 A 스레드의 아침 확인 한 장이 마감 {at:%H:%M}(+10분)까지 없음 — A 한도 표시와 상관없이 서버 fin-watch가 넘김({now:%m/%d %H:%M}). '
           'A가 그 사이 해냈으면(결과가 있으면) 처리 줄만 달고 닫는다.')
    L = [why if x.startswith('- 까닭:') else x.replace('a_handoff.py', 'fin_watch.py') if x.startswith('- 보낸 곳:') else x
         for x in H.body(job, at, now, now).split('\n')]
    return '\n'.join(L).replace('# A한도 넘김', '# 마감 넘김', 1)


def run(hub, now, dry=False, say=print):
    wrote = []
    for name, job, at in plan(hub, now):
        say('마감 넘김' + ('(시험)' if dry else '') + ':', name)
        if not dry:
            p = os.path.join(hub, 'core', 'b', 'inbox', name)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, 'w', encoding='utf-8') as f:
                f.write(body(job, at, now.astimezone(KST)))
        wrote.append(name)
    if not wrote:
        say('넘길 것 없음')
    return wrote


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description='금융 아침 확인 마감 넘김')
    ap.add_argument('what', choices=['plan', 'run'])
    ap.add_argument('--hub', default='.')
    ap.add_argument('--now')
    a = ap.parse_args()
    run(os.path.abspath(a.hub), H.parse_t(a.now) if a.now else dt.datetime.now(KST), dry=a.what == 'plan')
