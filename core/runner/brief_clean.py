#!/usr/bin/env python3
"""석스 브리프 정리층 (서버 작업 brief-clean, 2026-12-07 C 서버 — 계약 core/brief/CONTRACT.md 1절 '정리층').

news-data `tools/shadow_triage.py prep <날짜>`(코드: 원자료 → 중복 제거 → chunk_NN.txt)를 돌리고,
그 결과를 비공개 seoks-ledger `digest/clean/<발행일>-am/chunk-N.jsonl` + `index.json` + `clean.done`으로 옮긴다.
아침 소화(예약 ① 04:50)가 이 폴더를 읽는다. clean.done이 없으면 소화는 queue/latest.json으로 간다(계약).

    python3 brief_clean.py --nd <news-data 폴더> --ledger <seoks-ledger 폴더> [--date 2026-12-08] [--force]
한 줄(chunk-N.jsonl) = {"id","views","dup","text"} — prep의 탭 줄(id·조회·겹침·앞부분)을 그대로 옮김.
오늘 텔레그램 원자료가 아직 없으면(시험 모드 00:10 등) 가장 최근 원자료 날짜로 만들고 clean.done에 src_date를 적는다.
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
    a = ap.parse_args()
    ed = a.date or dt.datetime.now(KST).date().isoformat()
    out = os.path.join(a.ledger, 'digest', 'clean', f'{ed}-am')
    if os.path.exists(os.path.join(out, 'clean.done')) and not a.force:
        print(f'이미 정리됨({ed}) — 할 일 없음')
        return 0
    src = ed
    if not os.path.exists(os.path.join(a.nd, 'data', 'raw', ed, 'telegram.json')):
        have = sorted(os.path.basename(os.path.dirname(p)) for p in glob.glob(os.path.join(a.nd, 'data', 'raw', '*', 'telegram.json')))
        have = [d for d in have if d <= ed]
        if not have:
            print('텔레그램 원자료가 하나도 없음 — 정리 못 함(소화는 queue/latest.json으로)')
            return 1
        src = have[-1]
        print(f'오늘({ed}) 원자료 없음 — 가장 최근 {src}로 정리')
    r = subprocess.run([sys.executable, os.path.join(a.nd, 'tools', 'shadow_triage.py'), 'prep', src], cwd=a.nd, capture_output=True, text=True, timeout=600)
    print((r.stdout or '').strip()[-500:])
    if r.returncode != 0:
        print('prep 실패:', (r.stderr or '').strip()[-500:])
        return 1
    sd = os.path.join(a.nd, 'work', src, 'shadow')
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
    done = {'ed': ed, 'src_date': src, 'chunks': len(chunks), 'rows': n_rows, 'at': dt.datetime.now(KST).isoformat(timespec='minutes'),
            'by': 'brief-clean(shadow_triage prep)'}
    json.dump(done, open(os.path.join(out, 'clean.done'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'정리 · digest/clean/{ed}-am · chunk {len(chunks)} · 줄 {n_rows}' + (f' (원자료 {src})' if src != ed else ''))
    return 0


if __name__ == '__main__':
    sys.exit(main())
