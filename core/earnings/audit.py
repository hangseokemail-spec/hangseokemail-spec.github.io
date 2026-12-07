#!/usr/bin/env python3
"""정리본 전수 점검 — 발표일 ↔ 회계 분기 ↔ 녹취 내용이 맞는지(2026-12-08, CRM·DELL 앞 분기 콜 오인 발견 뒤).

각 digest/calls/<발표일>-<티커>.json 마다 collect.q_check_of(새 판: 분기·회계연도·분기 말 달)로 다시 보고:
  - match/unknown: q_check·call_kind 칸만 새로 씀
  - mismatch: 내용이 말하는 (분기, 회계연도)를 SEC 8-K 2.02 목록에서 찾아
      · 그 발표일 파일이 없으면 → 그 이름으로 옮기고 fiscal_q·call_date·q_check 고침(moved)
      · 이미 있으면 → 잘못 붙은 이 파일은 지움(dup_removed)
      · 못 찾으면 → digest/calls/_suspect/로 옮김(suspect)
    셋 다 _coverage.json의 원래 칸을 지워 수집기가 그 칸을 다시 받게 한다.
결과 digest/calls/_audit.json(원문 없음).   audit.py --ledger <seoks-ledger> [--state DIR] [--dry]
"""
import argparse, datetime as dt, glob, json, os, re, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import collect as C  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--state', default='')
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    out = os.path.join(a.ledger, 'digest', 'calls')
    cache = os.path.join(a.state or os.path.join(out, '.state'), 'sec')
    os.makedirs(cache, exist_ok=True)
    cov_p = os.path.join(out, '_coverage.json')
    cov = C.jload(cov_p, {})
    secs, rep = {}, {'at': dt.datetime.now(C.UTC).isoformat(timespec='seconds'), 'checked': 0, 'match': 0, 'unknown': 0,
                      'moved': [], 'dup_removed': [], 'suspect': [], 'post_earnings': []}
    for p in sorted(glob.glob(os.path.join(out, '20*-*.json'))):
        name = os.path.basename(p)[:-5]
        cd, sym = name[:10], name[11:]
        d = C.jload(p, None)
        if not d or 'sections' not in d:
            continue
        if sym not in secs:
            calls, _ = C.sec_calls(sym, 6, cache)
            secs[sym] = calls or []
        calls = secs[sym]
        fye = calls[0]['fye_month'] if calls else None
        fq = d.get('fiscal_q') or ''
        if not re.match(r'FY\d{4}Q[1-4]$', fq):
            continue
        rows = d['sections'].get('prepared', []) + d['sections'].get('qa', [])
        qc = C.q_check_of(d['sections'].get('prepared', []), int(fq[-1]), int(fq[2:6]), fye)
        kind = C.call_kind_of(rows)
        rep['checked'] += 1
        if kind != 'earnings':
            rep['post_earnings'].append(f'{sym}|{cd}|{kind}')
        if qc != 'mismatch':
            rep[qc] += 1
            if (d.get('q_check'), d.get('call_kind')) != (qc, kind):
                d['q_check'], d['call_kind'] = qc, kind
                if not a.dry:
                    C.jsave(p, d)
            continue
        det = C.detect_q(d['sections'].get('prepared', []))
        hit = None
        if det['q']:
            want = [c for c in calls if c['q_num'] == det['q'] and (not det['fy'] or int(c['fiscal'][:4]) == det['fy'])]
            if not det['fy']:  # 연도를 말하지 않으면 발표일보다 앞선 가장 가까운 같은 분기
                want = [c for c in want if c['call_date'] < cd]
            hit = want[0] if want else None
        key = f'{sym}|{cd}'
        item = {'file': name, 'had': fq, 'said': det}
        if hit:
            tgt = os.path.join(out, f"{hit['call_date']}-{sym}.json")
            if os.path.exists(tgt):
                item['to'] = hit['call_date']
                rep['dup_removed'].append(item)
                if not a.dry:
                    os.remove(p)
            else:
                d.update(fiscal_q=hit['fiscal_q'], call_date=hit['call_date'], q_check='match', call_kind=kind,
                         backfill=True, date_src='SEC 8-K 2.02(12/8 점검으로 고침)', sec_url=hit.get('sec_url', ''),
                         fixed={'at': rep['at'], 'from': f'{cd}/{fq}'})
                item['to'] = hit['call_date']
                rep['moved'].append(item)
                if not a.dry:
                    C.jsave(tgt, d)
                    os.remove(p)
                    cov[f"{sym}|{hit['call_date']}"] = {'result': 'ok', 'route': d.get('route'), 'fiscal_q': hit['fiscal_q'], 'q_check': 'match'}
        else:
            rep['suspect'].append(item)
            if not a.dry:
                os.makedirs(os.path.join(out, '_suspect'), exist_ok=True)
                shutil.move(p, os.path.join(out, '_suspect', os.path.basename(p)))
        if not a.dry:
            cov.pop(key, None)  # 원래 칸은 다시 받게
    for k in ('moved', 'dup_removed', 'suspect'):
        rep[f'n_{k}'] = len(rep[k])
    if not a.dry:
        C.jsave(cov_p, cov)
        C.jsave(os.path.join(out, '_audit.json'), rep)
    print(json.dumps({k: rep[k] for k in ('checked', 'match', 'unknown', 'n_moved', 'n_dup_removed', 'n_suspect')} | {'post_earnings': len(rep['post_earnings'])}, ensure_ascii=False))


if __name__ == '__main__':
    main()
