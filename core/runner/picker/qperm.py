#!/usr/bin/env python3
"""Picker 받는 곳 큐 폴더 권한 진단·고침(O-picker-사요폐지 남은 것, 2026-12-04 21시 실행기).

/calc POST가 503 {"error":"queue","why":"PermissionError"} — 받는 곳(seoks-picker, 그룹 seoks-pq)이
<dir>/req 에 요청 파일을 못 쓴다. 실행기(seoks, seoks-pq 그룹원)가 만든 폴더·파일이 그룹 쓰기 없이
남은 것으로 보인다. 이 도구는 실행기 권한으로 할 수 있는 것만 한다:
  - 실행기 주인인 폴더: 그룹 seoks-pq·2770 / 파일: 그룹 seoks-pq·g+rw
  - 다른 주인(seoks-picker·root)의 것은 고치지 않고 보고만(그때는 root 설치 다시 — README 'Picker 받는 곳')
결과(경로 이름·권한·주인만, 내용 없음)는 --out JSON.
  python3 qperm.py --dir /srv/seoks/state/picker --out core/ops/picker_qperm.json [--dry]
"""
import argparse, grp, json, os, pwd, stat, sys, datetime


def info(p):
    st = os.lstat(p)
    try:
        u = pwd.getpwuid(st.st_uid).pw_name
    except KeyError:
        u = str(st.st_uid)
    try:
        g = grp.getgrgid(st.st_gid).gr_name
    except KeyError:
        g = str(st.st_gid)
    return st, u, g, oct(stat.S_IMODE(st.st_mode))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dir', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--group', default='seoks-pq')
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    me = os.getuid()
    try:
        gid = grp.getgrnam(a.group).gr_gid
    except KeyError:
        gid = None
    res = {'at': datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).strftime('%Y-%m-%dT%H:%M+09:00'),
           'me': pwd.getpwuid(me).pw_name, 'group': a.group, 'group_ok': gid is not None,
           'in_group': gid in os.getgroups() if gid is not None else False,
           'before': [], 'fixed': [], 'not_mine': [], 'errors': [], 'files_bad': 0, 'files_total': 0}
    targets = [a.dir] + [os.path.join(a.dir, s) for s in ('req', 'wake', 'usage')]
    for d in targets:
        if not os.path.isdir(d):
            res['before'].append({'path': os.path.relpath(d, a.dir), 'missing': True})
            continue
        st, u, g, m = info(d)
        res['before'].append({'path': os.path.relpath(d, a.dir), 'owner': u, 'group': g, 'mode': m})
        bad = (gid is not None and st.st_gid != gid) or (stat.S_IMODE(st.st_mode) & 0o2070) != 0o2070
        if bad:
            if st.st_uid != me:
                res['not_mine'].append(os.path.relpath(d, a.dir))
            elif not a.dry:
                try:
                    if gid is not None and st.st_gid != gid:
                        os.chown(d, -1, gid)
                    os.chmod(d, 0o2770)
                    res['fixed'].append(os.path.relpath(d, a.dir))
                except OSError as e:
                    res['errors'].append(f'{os.path.relpath(d, a.dir)}: {e.__class__.__name__}')
    for sub in ('req', 'wake'):
        d = os.path.join(a.dir, sub)
        if not os.path.isdir(d):
            continue
        for n in os.listdir(d):
            p = os.path.join(d, n)
            if not os.path.isfile(p):
                continue
            res['files_total'] += 1
            st = os.lstat(p)
            if (gid is not None and st.st_gid != gid) or (stat.S_IMODE(st.st_mode) & 0o060) != 0o060:
                res['files_bad'] += 1
                if st.st_uid == me and not a.dry:
                    try:
                        if gid is not None and st.st_gid != gid:
                            os.chown(p, -1, gid)
                        os.chmod(p, stat.S_IMODE(st.st_mode) | 0o060)
                        res['fixed'].append(f'{sub}/(파일)')
                    except OSError as e:
                        res['errors'].append(f'{sub}/(파일): {e.__class__.__name__}')
                elif st.st_uid != me:
                    res['not_mine'].append(f'{sub}/(파일)')
    res['fixed'] = sorted(set(res['fixed']))
    res['not_mine'] = sorted(set(res['not_mine']))
    res['verdict'] = ('고칠 것 없음' if not res['fixed'] and not res['not_mine'] and not res['errors']
                      else '고침' if res['fixed'] and not res['not_mine'] and not res['errors']
                      else 'root 필요(주인이 다름)' if res['not_mine'] else '오류')
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, 'w', encoding='utf-8') as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    print(json.dumps({k: res[k] for k in ('verdict', 'fixed', 'not_mine', 'errors', 'files_bad')}, ensure_ascii=False))


if __name__ == '__main__':
    sys.exit(main())
