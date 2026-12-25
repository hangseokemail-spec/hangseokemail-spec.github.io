#!/usr/bin/env python3
"""석스 브리프 정리층 (서버 작업 brief-clean, 2026-12-07 C 서버 — 계약 core/brief/CONTRACT.md 1절 '정리층').

news-data `tools/shadow_triage.py prep <날짜>`(코드: 원자료 → 중복 제거 → chunk_NN.txt)를 돌리고,
그 결과를 비공개 seoks-ledger `digest/clean/<발행일>-am/chunk-N.jsonl` + `index.json` + `clean.done`으로 옮긴다.
아침 소화(예약 ① 04:50)가 이 폴더를 읽는다. clean.done이 없으면 소화는 queue/latest.json으로 간다(계약).

    python3 brief_clean.py --nd <news-data 폴더> --ledger <seoks-ledger 폴더> [--date 2026-12-08] [--force]
한 줄(chunk-N.jsonl) = {"id","views","dup","text"} — prep의 탭 줄(id·조회·겹침·앞부분)을 그대로 옮김.
오늘 텔레그램 원자료가 아직 없으면(시험 모드 00:10 등) 텔레그램만 가장 최근 날짜 것으로 읽고 clean.done에 src_date와 stale: true를 적는다.
X·한경은 늘 판 날짜 기준이다(12/21~23 텔레그램이 빠진 날 X·한경까지 하루 전 것으로 읽던 것을 고침).
stale 판은 오늘 텔레그램이 들어오면 다시 만든다(아침 소화가 읽는 04:49~12:00은 빼고).

--x-late(12/19 O-hq-편지묶음-1219 8 — 흐름 깃발 'x 소화누락'): 12/12 그록 전담 뒤 X는 04:35~05:40에 news-data에 들어오는데
정리층은 03:4x에 이미 만들어져(clean.done) X가 덩이에 한 줄도 안 들어갔다(12/13~12/19 am 카드 x 0장).
--x-late는 clean.done이 있어도 그 안 X 줄이 0이고 지금 X 원자료가 있으면 다시 만든다(없으면 아무것도 안 함).
clean.done에 by_src(tg·x·hk 줄 수)·x_files를 적는다.
"""
import argparse
import datetime as dt
import glob
import json
import os
import shutil
import subprocess
import sys

KST = dt.timezone(dt.timedelta(hours=9))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--nd', required=True)
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--date')
    ap.add_argument('--force', action='store_true')
    ap.add_argument('--x-late', action='store_true', help='정리층에 X가 0줄인데 X 원자료가 이제 있으면 다시 만듦')
    ap.add_argument('--any-time', action='store_true', help='--x-late를 소화 시간에도(소화 세션이 읽기 전에 직접 부를 때만)')
    a = ap.parse_args()
    ed = a.date or dt.datetime.now(KST).date().isoformat()
    out = os.path.join(a.ledger, 'digest', 'clean', f'{ed}-am')
    now = dt.datetime.now(KST)
    reading = now.date().isoformat() == ed and dt.time(4, 49) <= now.time() < dt.time(12, 0)
    has_tg = os.path.exists(os.path.join(a.nd, 'data', 'raw', ed, 'telegram.json'))
    if a.x_late:
        if not a.any_time and reading:
            print('아침 소화(04:50~) 중이라 덩이를 갈지 않음 — 소화 세션이 --any-time으로 직접 함(RUN-digest 1번)')
            return 0
        try:
            done = json.load(open(os.path.join(out, 'clean.done'), encoding='utf-8'))
        except (OSError, ValueError):
            print(f'정리층 아직 없음({ed}) — brief-clean 몫, 할 일 없음')
            return 0
        if x_rows(out) > 0:
            print(f'정리층에 X 이미 있음({ed}) — 할 일 없음')
            return 0
        xf = x_files(a.nd, ed)
        if not xf:
            print(f'X 원자료 아직 없음({ed}) — 할 일 없음')
            return 0
        print(f'정리층에 X 0줄인데 X 원자료가 들어옴({", ".join(xf)}) — 다시 만듦')
    elif os.path.exists(os.path.join(out, 'clean.done')) and not a.force:
        if not (is_stale(out) and has_tg and not reading):
            print(f'이미 정리됨({ed}) — 할 일 없음')
            return 0
        print(f'지난 텔레그램으로 만든 판인데 오늘({ed}) 것이 들어옴 — 다시 만듦')
    src = ed
    if not has_tg:
        have = sorted(os.path.basename(os.path.dirname(p)) for p in glob.glob(os.path.join(a.nd, 'data', 'raw', '*', 'telegram.json')))
        have = [d for d in have if d <= ed]
        if not have:
            print('텔레그램 원자료가 하나도 없음 — 정리 못 함(소화는 queue/latest.json으로)')
            return 1
        src = have[-1]
        print(f'오늘({ed}) 텔레그램 없음 — 텔레그램만 가장 최근 {src} 것으로, X·한경은 오늘 판 기준으로 정리')
    r = subprocess.run([sys.executable, os.path.join(a.nd, 'tools', 'shadow_triage.py'), 'prep', ed] + ([src] if src != ed else []), cwd=a.nd, capture_output=True, text=True, timeout=600)
    print((r.stdout or '').strip()[-500:])
    if r.returncode != 0:
        print('prep 실패:', (r.stderr or '').strip()[-500:])
        return 1
    sd = os.path.join(a.nd, 'work', ed, 'shadow')
    chunks = sorted(glob.glob(os.path.join(sd, 'chunk_*.txt')))
    if not chunks:
        print('chunk가 0개 — 정리 못 함')
        return 1
    if os.path.isdir(out):
        shutil.rmtree(out)
    os.makedirs(out)
    n_rows = 0
    for i, cp in enumerate(chunks, 1):
        rows = []
        for line in open(cp, encoding='utf-8'):
            p = line.rstrip('\n').split('\t', 3)
            if len(p) < 4:
                continue
            rows.append({'id': p[0], 'views': int(p[1]) if p[1].isdigit() else 0, 'dup': int(p[2]) if p[2].isdigit() else 1, 'text': p[3]})
        with open(os.path.join(out, f'chunk-{i}.jsonl'), 'w', encoding='utf-8') as f:
            for x in rows:
                f.write(json.dumps(x, ensure_ascii=False) + '\n')
        n_rows += len(rows)
    for fn in ('index.json', 'prep_stats.json'):
        if os.path.exists(os.path.join(sd, fn)):
            shutil.copy(os.path.join(sd, fn), os.path.join(out, fn))
    done = {'ed': ed, 'src_date': src, **({'stale': True} if src != ed else {}), 'chunks': len(chunks), 'rows': n_rows, 'at': dt.datetime.now(KST).isoformat(timespec='minutes'),
            'by': 'brief-clean(shadow_triage prep)' + (' --x-late' if a.x_late else ''),
            'by_src': src_counts(out), 'x_files': x_files(a.nd, ed)}
    json.dump(done, open(os.path.join(out, 'clean.done'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'정리 · digest/clean/{ed}-am · chunk {len(chunks)} · 줄 {n_rows}' + (f' (텔레그램 {src})' if src != ed else ''))
    return 0


def is_stale(out):
    try:
        return bool(json.load(open(os.path.join(out, 'clean.done'), encoding='utf-8')).get('stale'))
    except (OSError, ValueError):
        return False


def src_counts(out):
    """덩이 줄 id 머리(tg·x·hk)별 줄 수."""
    c = {}
    for f in glob.glob(os.path.join(out, 'chunk-*.jsonl')):
        for line in open(f, encoding='utf-8'):
            try:
                i = json.loads(line).get('id') or ''
            except ValueError:
                continue
            k = i.rstrip('0123456789') or '?'
            c[k] = c.get(k, 0) + 1
    return c


def x_rows(out):
    return src_counts(out).get('x', 0)


def x_files(nd, ed):
    """이 판이 읽을 X 원자료(news-data data/raw/<날짜>/x_evening.json, 글 1개 이상) 날짜들 — 고르는 규칙은 shadow_triage.x_dates."""
    try:
        sys.path.insert(0, os.path.join(nd, 'tools'))
        from shadow_triage import x_dates
        ds = x_dates(ed)
    except Exception:
        ds = [(dt.date.fromisoformat(ed) - dt.timedelta(days=1)).isoformat()]
    have = []
    for d in ds:
        try:
            if (json.load(open(os.path.join(nd, 'data', 'raw', d, 'x_evening.json'), encoding='utf-8')) or {}).get('posts'):
                have.append(d)
        except (OSError, ValueError):
            pass
    return have


if __name__ == '__main__':
    sys.exit(main())
