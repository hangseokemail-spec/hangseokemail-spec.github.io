#!/usr/bin/env python3
"""레이더 문답 API 자료 맞추기(서버 작업 radar-sync, 실행기 사용자 seoks — 서비스 사용자와 seoks-rq 그룹 공유).

  장부 → 서비스 자료 폴더: radar/calls_in/*.json(문답 덩어리 원문 — 비공개), radar/calls_ko/*.json(미리 만든 요지)
  서비스 자료 폴더 → 장부: radar/qa_cache/<콜>/<n>.json(누를 때 만든 풀이 — 다시 안 부르게 보관)
  python3 core/radar/server/sync.py --ledger <seoks-ledger> --data /srv/seoks/state/radar-data
바뀐 파일만 복사. 원문·풀이 글은 출력하지 않는다(개수만).
"""
import argparse, datetime, filecmp, glob, json, os, shutil


def copy_new(src_glob, src_root, dst_root, mode=0o660):
    n = 0
    for p in glob.glob(src_glob, recursive=True):
        if os.path.isdir(p) or os.path.basename(p).startswith('_') or p.endswith('.tmp'):
            continue
        rel = os.path.relpath(p, src_root)
        q = os.path.join(dst_root, rel)
        if os.path.exists(q) and filecmp.cmp(p, q, shallow=False):
            continue
        os.makedirs(os.path.dirname(q), exist_ok=True)
        tmp = q + '.tmp'
        shutil.copyfile(p, tmp)
        os.chmod(tmp, mode)
        os.replace(tmp, q)
        n += 1
    return n


def gate_time(p):
    try:
        t = datetime.datetime.fromisoformat(json.load(open(p, encoding='utf-8')).get('set') or '')
        return t.timestamp() if t.tzinfo else 0
    except Exception:  # noqa: BLE001
        return 0


def sync_gate(L, Dd):
    """비밀번호 해시(평문 없음): 정한 때(set)가 늦은 쪽으로 맞춘다 — 비밀번호 창(/password/)은 자료 폴더에 먼저 쓴다(12/24)."""
    a, b = os.path.join(L, 'radar', 'gate.json'), os.path.join(Dd, 'radar', 'gate.json')
    if gate_time(b) > gate_time(a):
        copy_new(b, Dd, L, 0o644)
    else:
        copy_new(a, L, Dd, 0o640)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--data', default='/srv/seoks/state/radar-data')
    a = ap.parse_args()
    L, Dd = os.path.realpath(a.ledger), a.data
    if not os.path.isdir(Dd):
        print('자료 폴더 없음 — 설치 전(core/radar/server/install.sh)')
        return
    n1 = copy_new(os.path.join(L, 'radar', 'calls_in', '*.json'), L, Dd)
    n2 = copy_new(os.path.join(L, 'radar', 'calls_ko', '*.json'), L, Dd)
    sync_gate(L, Dd)  # qa_api가 매번 읽음
    n3 = copy_new(os.path.join(Dd, 'radar', 'qa_cache', '**', '*.json'), Dd, L, 0o644)
    print(f'장부→서비스: 문답 덩어리 {n1} · 미리 만든 요지 {n2} / 서비스→장부: 누른 풀이 {n3}')


if __name__ == '__main__':
    main()
