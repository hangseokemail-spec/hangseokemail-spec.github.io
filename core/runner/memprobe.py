#!/usr/bin/env python3
"""서버에서 수집 작업을 실제로 한 번씩 돌려 최대 메모리(peak RSS)·걸린 시간·막힘 낌새만 재는 시험 (주문 O-hq-15, 2026-11-29).

  python3 core/runner/memprobe.py --cwd <news-data/tools> --out core/ops/probe_mem.json \
      --step 'telegram=python collect_telegram.py' --step 'youtube=python collect_youtube.py' ...

- 단계마다 따로 돌리고 그 프로세스(와 아래 프로세스) 중 가장 큰 RSS를 wait4로 받는다(작업표 mem_mb를 고칠 때 씀).
- 출력 본문은 어디에도 남기지 않는다 — 끝 상태·초·MB와, 출력에 막힘을 뜻하는 낱말(403·429·captcha·FloodWait 등)이
  나왔는지 여부(종류 이름만)만 파일에 적는다. 키 값은 다루지 않는다.
- 모은 자료는 커밋하지 않는다(작업표의 commit은 결과 파일 하나). 작업 폴더 정리는 작업표 finally가 한다.
- 언제나 0으로 끝난다(결과는 파일에).
"""
import argparse, datetime as dt, json, os, re, signal, subprocess, sys, time

KST = dt.timezone(dt.timedelta(hours=9))
BLOCK = {
    'http403': r'\b403\b', 'http429': r'\b429\b|Too Many Requests', 'captcha': r'captcha|are you a robot|unusual traffic',
    'flood_wait': r'FloodWait|FLOOD_WAIT', 'auth': r'AuthKey|Unauthorized|SESSION_REVOKED|401\b', 'quota': r'quota|RESOURCE_EXHAUSTED',
    'timeout': r'timed out|Timeout|시간 초과', 'traceback': r'Traceback \(most recent call last\)',
}


def run_step(cmd, cwd, timeout_s):
    t0 = time.time()
    p = subprocess.Popen(['bash', '-c', cmd], cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         start_new_session=True, text=True, errors='replace')
    flags, lines = set(), 0
    end = t0 + timeout_s
    os.set_blocking(p.stdout.fileno(), False)
    buf, rc, ru = '', None, None
    while True:
        try:
            chunk = p.stdout.read()
        except (IOError, TypeError):
            chunk = None
        if chunk:
            buf += chunk
            *done, buf = buf.split('\n')
            for ln in done:
                lines += 1
                for k, pat in BLOCK.items():
                    if re.search(pat, ln, re.I):
                        flags.add(k)
        pid, status, ru = os.wait4(p.pid, os.WNOHANG)
        if pid:
            rc = os.waitstatus_to_exitcode(status)
            break
        if time.time() > end:
            os.killpg(p.pid, signal.SIGTERM)
            time.sleep(5)
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            _, status, ru = os.wait4(p.pid, 0)
            rc, flags = 124, flags | {'killed_timeout'}
            break
        time.sleep(0.3)
    return {'rc': rc, 'sec': int(time.time() - t0), 'peak_rss_mb': int(ru.ru_maxrss / 1024) if ru else None,
            'out_lines': lines, 'block_flags': sorted(flags)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--cwd', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--step', action='append', default=[], help='이름=명령')
    ap.add_argument('--timeout', type=int, default=600, help='단계마다 초')
    a = ap.parse_args()
    res = {'made_at': dt.datetime.now(KST).isoformat(timespec='seconds'), 'order': 'O-hq-15',
           'host_mem_mb': None, 'steps': {}}
    try:
        res['host_mem_mb'] = int(open('/proc/meminfo').read().split()[1]) // 1024
    except (OSError, IndexError, ValueError):
        pass
    for s in a.step:
        name, cmd = s.split('=', 1)
        try:
            res['steps'][name] = run_step(cmd, a.cwd, a.timeout)
        except Exception as e:  # 시험 도구 자체 오류도 기록만
            res['steps'][name] = {'error': type(e).__name__}
        print(name, json.dumps(res['steps'][name], ensure_ascii=False))
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    json.dump(res, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return 0


if __name__ == '__main__':
    sys.exit(main())
