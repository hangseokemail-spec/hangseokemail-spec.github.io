"""공동 시세 풀 장기 보관 (O-hq-공동시세풀, 2026-12-01) — 서버 작업 prices-archive(매달 1일 03:30).

    python3 core/data/archive.py [--days 90] [--ledger <seoks-ledger 작업본>] [--dry]

- 서버 풀의 journal/<날짜>.csv·intraday/<날짜>.jsonl 중 '통째로 90일 지난 달'을 묶어
  드라이브 AI/원장 보관/금융/<YYYY>/<MM>/prices.csv.gz · intraday.jsonl.gz 로 올리고,
  드라이브에 올라간 것(크기·MD5)을 확인한 뒤에만 서버에서 지운다(core/storage/README.md 세 층).
- --ledger면 seoks-ledger snap/{toss,kis,finviz,top100_quotes}/<YYYY-MM-DD>/ 중 90일 지난 날짜 폴더도
  달마다 snap-<원천>.tar.gz 로 같은 자리에 올리고 확인 뒤 git rm(커밋은 작업이 함).
- 같은 길로 서버 krx_etf/<날짜>.json(공공데이터 증권상품시세 하루치, O-hq-증권상품시세)도 krx_etf.jsonl.gz 로.
- bars/(종목별 긴 일봉)는 옮기지 않는다 — 앱 판정에 쓰는 작업 시계열이고 야후에서 언제든 다시 지을 수 있다.
- 드라이브 연결: rclone 원격 'seoks-drive:'가 있으면 그것, 없으면 환경 변수 GDRIVE_RCLONE_TOKEN(backup.sh와 같은 방식, 설정 파일에 토큰을 쓰지 않음).
  둘 다 없으면 아무것도 지우지 않고 manifest.json archive에 '드라이브 연결 없음'과 기다리는 달만 적는다(실패로 치지 않음).
"""
import argparse, csv, datetime as dt, glob, gzip, hashlib, io, json, os, re, shutil, subprocess, sys, tarfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import prices as P  # noqa: E402
from pool import pool_root, jload, jsave  # noqa: E402

BASE = os.environ.get('PRICE_ARCHIVE_PATH', 'AI/원장 보관/금융')
LEDGER_SRCS = ('toss', 'kis', 'finviz', 'top100_quotes')


def remote():
    if not shutil.which('rclone'):
        return None, 'rclone 없음'
    try:
        rs = subprocess.run(['rclone', 'listremotes'], capture_output=True, text=True, timeout=30).stdout.split()
    except Exception:
        rs = []
    if 'seoks-drive:' in rs:
        return 'seoks-drive:', None
    if os.environ.get('GDRIVE_RCLONE_TOKEN'):
        os.environ.update({'RCLONE_CONFIG_GDRIVE_TYPE': 'drive', 'RCLONE_CONFIG_GDRIVE_SCOPE': 'drive',
                           'RCLONE_CONFIG_GDRIVE_TOKEN': os.environ['GDRIVE_RCLONE_TOKEN']})
        if os.environ.get('GDRIVE_CLIENT_ID'):
            os.environ['RCLONE_CONFIG_GDRIVE_CLIENT_ID'] = os.environ['GDRIVE_CLIENT_ID']
            os.environ['RCLONE_CONFIG_GDRIVE_CLIENT_SECRET'] = os.environ.get('GDRIVE_CLIENT_SECRET', '')
        return 'gdrive:', None
    return None, '드라이브 연결 없음(seoks-drive 원격·GDRIVE_RCLONE_TOKEN 둘 다 없음)'


def md5(path):
    h = hashlib.md5()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def upload_verified(rem, local, dest):
    """올리고 드라이브의 크기·MD5가 같을 때만 True."""
    r = subprocess.run(['rclone', 'copyto', local, rem + dest, '--low-level-retries', '5', '-q'], capture_output=True, text=True, timeout=1800)
    if r.returncode:
        print('올리기 실패:', dest, r.stderr[-300:]); return False
    r = subprocess.run(['rclone', 'lsjson', rem + dest, '--hash'], capture_output=True, text=True, timeout=120)
    try:
        info = json.loads(r.stdout)[0]
    except Exception:
        print('확인 실패:', dest); return False
    ok = info.get('Size') == os.path.getsize(local) and (info.get('Hashes', {}).get('md5', md5(local)) == md5(local))
    print(('확인됨: ' if ok else '크기·MD5 다름: ') + dest)
    return ok


def months_due(files, cutoff):
    by = {}
    for f in files:
        m = re.search(r'(\d{4}-\d{2})-(\d{2})', os.path.basename(f))
        if m:
            by.setdefault(m.group(1), []).append(f)
    # 그 달의 마지막 날이 cutoff 전인 달만(통째로 90일 지난 달)
    out = {}
    for ym, fs in by.items():
        y, mo = map(int, ym.split('-'))
        last = (dt.date(y + (mo == 12), mo % 12 + 1, 1) - dt.timedelta(days=1))
        if last < cutoff:
            out[ym] = sorted(fs)
    return out


def pack_journal(fs, out):
    with gzip.open(out, 'wt', encoding='utf-8', newline='') as g:
        w = None
        for f in fs:
            with open(f, encoding='utf-8', newline='') as h:
                rd = csv.reader(h)
                head = next(rd, None)
                if w is None:
                    w = csv.writer(g); w.writerow(head)
                for row in rd:
                    w.writerow(row)


def pack_lines(fs, out):
    with gzip.open(out, 'wt', encoding='utf-8') as g:
        for f in fs:
            g.write(open(f, encoding='utf-8').read())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--days', type=int, default=90)
    ap.add_argument('--ledger')
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    pool = pool_root()
    cutoff = P.now_kst().date() - dt.timedelta(days=a.days)
    rem, why = remote()
    tmp = os.path.join(pool, 'archive_tmp'); os.makedirs(tmp, exist_ok=True)
    report = {'at': P.now_kst().isoformat(timespec='minutes'), 'cutoff': cutoff.isoformat(), 'moved': [], 'pending': [], 'deleted_files': 0}
    jobs = []
    for kind, pat, name, packer in (('journal', '*.csv', 'prices.csv.gz', pack_journal), ('intraday', '*.jsonl', 'intraday.jsonl.gz', pack_lines),
                                    ('../krx_etf', '20??-??-??.json', 'krx_etf.jsonl.gz', pack_lines)):   # O-hq-증권상품시세 12/3 — 한 줄 JSON 하루치
        for ym, fs in months_due(glob.glob(os.path.join(pool, kind, pat)), cutoff).items():
            jobs.append((ym, name, fs, packer, None))
    if a.ledger:
        for src in LEDGER_SRCS:
            ds = [d for d in glob.glob(os.path.join(a.ledger, 'snap', src, '20??-??-??')) if os.path.isdir(d)]
            for ym, dirs in months_due(ds, cutoff).items():
                jobs.append((ym, f'snap-{src}.tar.gz', dirs, 'tar', a.ledger))
    kroot = os.path.join(os.path.dirname(pool), 'kiwoom')  # O-hq-키움풀(12/3): 서버 키움 날짜 폴더도 같은 길(90일 지난 달 → 드라이브)
    kds = [d for d in glob.glob(os.path.join(kroot, '20??-??-??')) if os.path.isdir(d)]
    for ym, dirs in months_due(kds, cutoff).items():
        jobs.append((ym, 'kiwoom.tar.gz', dirs, 'tar', kroot))
    for ym, name, fs, packer, ledger in sorted(jobs):
        y, mo = ym.split('-')
        dest = f'{BASE}/{y}/{mo}/{name}'
        if not rem or a.dry:
            report['pending'].append(dest); continue
        out = os.path.join(tmp, f'{ym}-{name}')
        if packer == 'tar':
            with tarfile.open(out, 'w:gz') as t:
                for d in fs:
                    t.add(d, arcname=os.path.relpath(d, ledger))
        else:
            packer(fs, out)
        if upload_verified(rem, out, dest):
            report['moved'].append(dest)
            for f in fs:
                if ledger == kroot:
                    shutil.rmtree(f, ignore_errors=True)
                elif ledger:
                    subprocess.run(['git', '-C', ledger, 'rm', '-r', '-q', os.path.relpath(f, ledger)], check=False)
                else:
                    os.remove(f)
                report['deleted_files'] += 1
        else:
            report['pending'].append(dest)
        os.remove(out)
    if not rem:
        report['note'] = why
    man_p = os.path.join(pool, 'manifest.json')
    man = jload(man_p, {}) or {}
    man['archive'] = report
    jsave(man_p, man, indent=1)
    print(f'보관: 옮김 {len(report["moved"])} · 기다림 {len(report["pending"])} · 지운 파일 {report["deleted_files"]}' + (f' · {why}' if why else ''))


if __name__ == '__main__':
    main()
