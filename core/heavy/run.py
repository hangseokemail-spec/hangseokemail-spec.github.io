#!/usr/bin/env python3
"""깃허브 Actions 무거운 계산 실행기(core/heavy/README.md) — req/*.json 중 out/에 결과가 없는 것을 allow.json대로 돌린다.
출력은 기록에 찍지 않고(공개 저장소) 파일로만 받아 out/<id>.json에 끝 3줄·코드·걸린 시간만 남긴다."""
import datetime as dt, glob, json, os, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
KST = dt.timezone(dt.timedelta(hours=9))


def main():
    os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
    allow = json.load(open(os.path.join(HERE, 'allow.json'), encoding='utf-8'))['items']
    done_paths = []
    for p in sorted(glob.glob(os.path.join(HERE, 'req', '*.json'))):
        rid = os.path.splitext(os.path.basename(p))[0]
        op = os.path.join(HERE, 'out', rid + '.json')
        if os.path.exists(op):
            continue
        try:
            req = json.load(open(p, encoding='utf-8'))
        except Exception as e:
            json.dump({'id': rid, 'ok': False, 'why': f'req 못 읽음 {type(e).__name__}'}, open(op, 'w', encoding='utf-8'), ensure_ascii=False)
            continue
        it = allow.get(req.get('name', ''))
        res = {'id': rid, 'name': req.get('name'), 'by': req.get('by'), 'start': dt.datetime.now(KST).isoformat(timespec='seconds')}
        if not it:
            res.update(ok=False, why='allow.json에 없는 이름 — 돌리지 않음')
        else:
            cwd = ROOT
            if it.get('private'):
                tok = os.environ.get(it['private'].get('token', 'SRC_TOKEN'), '')
                if not tok:
                    res.update(ok=False, why='비공개 저장소 토큰(깃허브 비밀값) 없음')
                    json.dump(res, open(op, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
                    continue
                priv = os.path.join(ROOT, 'priv')
                subprocess.run(['git', 'clone', '-q', '--depth', '1',
                                f"https://x-access-token:{tok}@github.com/hangseokemail-spec/{it['private']['repo']}.git", priv],
                               capture_output=True, text=True, timeout=600)
            log = tempfile.NamedTemporaryFile('w+', delete=False, suffix='.log')
            cmd = it['cmd'] + ((' ' + req['args']) if req.get('args') else '')
            t0 = time.time()
            try:
                r = subprocess.run(cmd, shell=True, cwd=cwd, stdout=log, stderr=subprocess.STDOUT, timeout=60 * int(it.get('timeout_min', 60)))
                code = r.returncode
            except subprocess.TimeoutExpired:
                code = 'timeout'
            log.seek(0)
            tail = [l.rstrip() for l in log.read().splitlines() if l.strip() and not any(w in l.lower() for w in ('token', 'key', 'secret', 'password'))][-3:]
            res.update(ok=code == 0, code=code, sec=round(time.time() - t0), tail=tail, paths=it.get('paths', []))
            done_paths += it.get('paths', [])
        res['end'] = dt.datetime.now(KST).isoformat(timespec='seconds')
        json.dump(res, open(op, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print(rid, '끝' if res.get('ok') else '실패', res.get('sec', ''), '초')
    open(os.path.join(HERE, '.paths'), 'w').write(''.join(x + '\n' for x in sorted(set(done_paths))))  # 끝 줄바꿈 — heavy.yml `while read`가 마지막 줄을 놓치지 않게(12/13)


if __name__ == '__main__':
    main()
