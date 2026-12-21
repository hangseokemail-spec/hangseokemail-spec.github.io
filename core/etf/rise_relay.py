#!/usr/bin/env python3
"""RISE 드라이브 중계 줍기 (12/19 전략실 — rise 편지 12/15·12/18 둘, 석스님 12/15 "저장소 없어서 못했다는 말좀 안하면 안되").

RISE 예약(석스님 컴퓨터, 월~토 08:10·19:10)은 원장에 쓸 길이 없을 때 드라이브
`AI/원장 보관/ETF-RISE-중계/RISE-<YYYYMMDD>-<HHMM>.jsonl`(한 줄 = 하루치, 원장 파일과 같은 내용)에 올린다.
이 줍기는 그 파일들을 읽어 원장 `snap/etf/home/RISE-<YYYYMMDD>.json`을 만든다(같은 날짜는 이름이 늦은 파일이 이김).
원장에 이미 같은 내용이 있으면 건드리지 않는다. 드라이브 파일은 지우거나 옮기지 않는다.

  python3 rise_relay.py --ledger <seoks-ledger 폴더> [--remote seoks-drive:] [--dry]
"""
import argparse, json, os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import home_days   # 12/21: us_changes가 읽는 days 칸(rows만 있으면 집 파일을 못 읽음)

FOLDER = 'AI/원장 보관/ETF-RISE-중계'


def rc(*a):
    r = subprocess.run(['rclone', *a], capture_output=True, text=True, timeout=120)
    if r.returncode:
        raise RuntimeError((r.stderr or r.stdout).strip()[:200])
    return r.stdout


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--remote', default='seoks-drive:')
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    base = f"{a.remote}{FOLDER}"
    names = sorted(n for n in rc('lsf', '--files-only', base).splitlines() if n.startswith('RISE-') and n.endswith('.jsonl'))
    days = {}
    for n in names:   # 이름 순 = 시각 순 → 늦은 파일이 덮음
        for line in rc('cat', f"{base}/{n}").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                d = json.loads(line)
            except Exception:
                print(f'[rise_relay] {n}: 줄 읽기 실패', file=sys.stderr)
                continue
            dt = str(d.get('date') or '').replace('-', '')
            if len(dt) == 8 and d.get('etfs'):
                days[dt] = (n, d)
    out_dir = os.path.join(a.ledger, 'snap', 'etf', 'home')
    os.makedirs(out_dir, exist_ok=True)
    wrote = 0
    for dt, (n, d) in sorted(days.items()):
        d = {**d, 'relay': f'드라이브 {FOLDER}/{n}'}
        home_days.add_days(d, f'RISE-{dt}.json')
        p = os.path.join(out_dir, f'RISE-{dt}.json')
        new = json.dumps(d, ensure_ascii=False, indent=1) + '\n'
        try:
            old = json.load(open(p, encoding='utf-8'))
            if {k: v for k, v in old.items() if k != 'relay'} == {k: v for k, v in d.items() if k != 'relay'}:
                continue
        except Exception:
            pass
        if not a.dry:
            open(p, 'w', encoding='utf-8').write(new)
        wrote += 1
    fixed = home_days.fix_dir(a.ledger, a.dry)   # 컴퓨터가 원장에 바로 쓴 파일도(20:10 us_changes 앞)
    print(f'중계 파일 {len(names)}개 · 날짜 {len(days)}일 · 원장에 새로 쓴 것 {wrote}장 · days 칸 붙임 {len(fixed)}장')


if __name__ == '__main__':
    main()
