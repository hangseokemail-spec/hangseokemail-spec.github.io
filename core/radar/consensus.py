#!/usr/bin/env python3
"""실적 레이더 — 발표 직전 컨센서스 고정 저장(코드, AI 0) · B 일감 20261212-1005 1번(감사 §5-6).

까닭: 야후 0q 컨센서스는 발표 뒤 다음 분기로 넘어가고(COST 0q가 발표 다음 날 FY27 2Q로 바뀜), 하루 한 줄 장부
core/data/yf_est_q0.json은 45일만 둔다. 그래서 회사·분기마다 '발표 전날 값'을 여기 한 번 고정해 두고 레이더 성적표가 읽는다.

읽는 것(공개 풀만): core/data/yf_est_q0.json(0q EPS·매출 평균, 하루 한 줄 — surp2.snap) · core/data/yf_est.json(오늘 애널리스트 수·+1q)
  · core/data/earnings_cal.json·earnings_cal_ahead.json(Finnhub 발표일·장 전/뒤·예상치·실제치) · core/radar/universe.json(명부)
쓰는 것: core/radar/consensus.json — 공개 가능한 숫자만(매출·EPS 평균, 애널리스트 수, 기준일, 출처).
  by[티커][미국 발표일] = {fq, hour, eps:{avg,n,src,asof}, rev:{avg(백만 달러),n,src,asof}, next:{eps,rev(백만 달러),n,asof}(+1q — 다음 분기 전망과 맞대기),
                          fy0·fy1:{eps,rev}(0y·+1y — 연간 전망과 맞대기),
                          fh:{eps,rev(백만 달러)}(Finnhub 예상, 두 번째 집계), actual_fh:{eps,rev}(Finnhub 실제 — 조정 EPS인 경우가 많음), frozen}
규칙: 발표 전 = 받은 시각 < 발표 시각(장 뒤 = 미국 날짜 20:00 UTC, 그 밖 09:00 UTC — surp2와 같음). 발표 시각이 지나면 frozen=true,
  그 뒤로는 eps·rev·next를 다시 쓰지 않는다(actual_fh만 채움). 발표일보다 3일 넘게 묵은 스냅샷·Finnhub와 25% 넘게 다른 값(다른 분기)은 버림.

  python3 core/radar/consensus.py --hub .                 # 매일(서버 radar-consensus, yf-est·fh-earnings 뒤)
  python3 core/radar/consensus.py --hub . --backfill-git  # 지난 판(git log의 earnings_cal·yf_est·yf_est_q0)으로 이미 지난 콜 채우기
  python3 core/radar/consensus.py selftest
"""
import argparse, datetime as D, json, os, subprocess, sys

UTC = D.timezone.utc
KST = D.timezone(D.timedelta(hours=9))
STALE_DAYS = 3
MAXGAP = 0.25
OUT = os.path.join('core', 'radar', 'consensus.json')


def jl(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return d


def num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) and v == v else None


def cut_of(us, hour):
    return D.datetime.fromisoformat(f"{us}T{'20' if hour == 'amc' else '09'}:00+00:00")


def m(v):  # 달러 → 백만 달러
    return round(v / 1e6, 1) if num(v) is not None else None


def cal_rows(obj):
    if not obj or not obj.get('cols'):
        return []
    return [dict(zip(obj['cols'], r)) for r in obj.get('rows') or []]


def git_versions(hub, path, since):
    r = subprocess.run(['git', 'log', f'--since={since}', '--format=%H %cI', 'HEAD', '--', path], cwd=hub, capture_output=True, text=True)
    out = []
    for line in r.stdout.splitlines():
        h, at = line.split(' ', 1)
        b = subprocess.run(['git', 'show', f'{h}:{path}'], cwd=hub, capture_output=True, text=True)
        if b.returncode == 0:
            try:
                out.append((D.datetime.fromisoformat(at).astimezone(UTC), json.loads(b.stdout)))
            except ValueError:
                pass
    return sorted(out, key=lambda x: x[0])


def fq_of(r):
    q, y = r.get('quarter'), r.get('year')
    return f'FY{y}Q{q}' if q and y else None


class Book:
    def __init__(self, cur, universe):
        self.by = (cur or {}).get('by') or {}
        self.uni = universe

    def ent(self, tk, us, hour=None, fq=None):
        e = self.by.setdefault(tk, {}).setdefault(us, {})
        if hour is not None and not e.get('hour'):
            e['hour'] = hour
        if fq and not e.get('fq'):
            e['fq'] = fq
        return e

    def add_cal(self, rows, seen_at):
        """Finnhub 일정 한 판 → 예상치(발표 전 판만)·실제치."""
        for r in rows:
            tk, us = r.get('symbol'), r.get('date')
            if tk not in self.uni or not us:
                continue
            e = self.ent(tk, us, r.get('hour') or '', fq_of(r))
            pre = seen_at is None or seen_at < cut_of(us, r.get('hour'))
            fe, fs = num(r.get('epsEstimate')), num(r.get('revenueEstimate'))
            if (fe is not None or fs is not None) and (pre or not (e.get('fh') or {}).get('pre')):  # 발표 전 판의 예상치를 뒤 판이 덮지 않게
                e['fh'] = {'eps': fe, 'rev': m(fs), 'pre': pre, 'asof': (seen_at or D.datetime.now(UTC)).astimezone(KST).date().isoformat()}
            ea, ra = num(r.get('epsActual')), num(r.get('revenueActual'))
            if ea is not None or ra is not None:
                e['actual_fh'] = {'eps': ea, 'rev': m(ra)}

    def add_q0(self, q0):
        """yf_est_q0 하루 한 줄 장부 → 발표 전 마지막 값(이미 frozen이면 그대로)."""
        for tk, per in self.by.items():
            rows = (q0.get('data') or {}).get(tk) or []
            for us, e in per.items():
                if e.get('frozen') and e.get('eps'):
                    continue
                cut = cut_of(us, e.get('hour'))
                pre = [x for x in rows if (len(x) > 3 and x[3] and D.datetime.fromisoformat(x[3]) < cut) or ((len(x) < 4 or not x[3]) and x[0] < us)]
                if not pre:
                    continue
                d, ye, ys = pre[-1][:3]
                if (D.date.fromisoformat(us) - D.date.fromisoformat(d)).days > STALE_DAYS:
                    continue
                fh = e.get('fh') or {}
                if fh.get('eps') and ye is not None and abs(ye / fh['eps'] - 1) > MAXGAP:
                    ye = None
                if fh.get('rev') and ys is not None and abs(m(ys) / fh['rev'] - 1) > MAXGAP:
                    ys = None
                old_e, old_r = e.get('eps') or {}, e.get('rev') or {}
                if ye is not None:
                    e['eps'] = {'avg': round(ye, 4), 'n': old_e.get('n') if old_e.get('asof') == d else None, 'src': '야후 0q 평균', 'asof': d}
                if ys is not None:
                    e['rev'] = {'avg': m(ys), 'n': old_r.get('n') if old_r.get('asof') == d else None, 'src': '야후 0q 평균', 'asof': d}

    def add_today(self, yf, seen_at):
        """오늘 받은 yf_est(애널리스트 수·+1q) — 발표 전인 칸만."""
        data = (yf or {}).get('data') or {}
        d = seen_at.astimezone(KST).date().isoformat()
        for tk, per in self.by.items():
            x = data.get(tk)
            if not x or x.get('carried'):      # 이어 둔 지난 값에 오늘 날짜를 적지 않는다
                continue
            ee, re_ = x.get('earnings_estimate') or {}, x.get('revenue_estimate') or {}
            ahead = sorted(us for us, e in per.items() if not e.get('frozen') and seen_at < cut_of(us, e.get('hour')))
            for us, e in per.items():
                if not ahead or us != ahead[0]:   # 야후 0q·+1q는 바로 다음 발표 하나에만(두 번째 시각 GPT 2)
                    continue
                if (D.date.fromisoformat(us) - D.date.fromisoformat(d)).days > 30:
                    continue
                for k, src in (('eps', ee.get('0q') or {}), ('rev', re_.get('0q') or {})):
                    if e.get(k) and e[k].get('asof') == d and num(src.get('numberOfAnalysts')) is not None:
                        e[k]['n'] = int(src['numberOfAnalysts'])
                for fk, pk in (('fy0', '0y'), ('fy1', '+1y')):  # 연간 전망과 맞대기(4분기 콜이면 새 해 = +1y)
                    ye_, yr_ = ee.get(pk) or {}, re_.get(pk) or {}
                    if num(ye_.get('avg')) is not None or num(yr_.get('avg')) is not None:
                        e[fk] = {'eps': num(ye_.get('avg')), 'rev': m(yr_.get('avg')), 'src': f'야후 {pk} 평균', 'asof': d}
                n1e, n1r = ee.get('+1q') or {}, re_.get('+1q') or {}
                if num(n1e.get('avg')) is not None or num(n1r.get('avg')) is not None:
                    e['next'] = {'eps': num(n1e.get('avg')), 'rev': m(n1r.get('avg')), 'n': int(n1r['numberOfAnalysts']) if num(n1r.get('numberOfAnalysts')) else None,
                                 'src': '야후 +1q 평균', 'asof': d}

    def freeze(self, now):
        for per in self.by.values():
            for us, e in per.items():
                if now >= cut_of(us, e.get('hour')):
                    e['frozen'] = True

    def prune(self, keep_from):
        """명부 밖·쓸모없는 칸(예상치가 하나도 없고 이미 지난 발표) 정리."""
        for tk in list(self.by):
            if tk not in self.uni:
                del self.by[tk]
                continue
            for us in list(self.by[tk]):
                e = self.by[tk][us]
                if us < keep_from and not (e.get('eps') or e.get('rev') or e.get('fh')):
                    del self.by[tk][us]
            if not self.by[tk]:
                del self.by[tk]


def universe(hub):
    u = jl(os.path.join(hub, 'core', 'radar', 'universe.json'), {}) or {}
    return {x['ticker'] for x in u.get('entries') or [] if x.get('ticker')}


def run(hub, backfill=False, since='2026-11-01', now=None):
    now = now or D.datetime.now(UTC)
    p = os.path.join(hub, OUT)
    uni = universe(hub)
    if len(uni) < 20:   # 명부를 못 읽으면 장부를 비우지 않고 멈춤(두 번째 시각 GPT 4)
        raise SystemExit(f'명부(core/radar/universe.json)를 못 읽음({len(uni)}곳) — 장부를 건드리지 않음')
    bk = Book(jl(p, {}), uni)
    if backfill:
        for at, obj in git_versions(hub, 'core/data/earnings_cal.json', since):
            bk.add_cal(cal_rows(obj), at)
        for at, obj in git_versions(hub, 'core/data/yf_est_q0.json', since):
            bk.add_q0(obj)
        for at, obj in git_versions(hub, 'core/data/yf_est.json', since):
            sa = obj.get('at')
            try:
                sa = D.datetime.strptime(sa[:16], '%Y-%m-%d %H:%M').replace(tzinfo=KST).astimezone(UTC) if sa else at
            except ValueError:
                sa = at
            bk.add_today(obj, sa)
    cal = jl(os.path.join(hub, 'core', 'data', 'earnings_cal.json'), {})
    ahead = jl(os.path.join(hub, 'core', 'data', 'earnings_cal_ahead.json'), {})
    def seen(obj):
        try:
            return D.datetime.strptime(obj['at'][:16], '%Y-%m-%d %H:%M').replace(tzinfo=KST).astimezone(UTC)
        except (KeyError, TypeError, ValueError):
            return now
    bk.add_cal(cal_rows(cal), seen(cal))
    bk.add_cal(cal_rows(ahead), seen(ahead))
    bk.add_q0(jl(os.path.join(hub, 'core', 'data', 'yf_est_q0.json'), {}) or {})
    yf = jl(os.path.join(hub, 'core', 'data', 'yf_est.json'), {}) or {}
    bk.add_today(yf, seen(yf))
    bk.freeze(now)
    bk.prune((now - D.timedelta(days=3)).date().isoformat())
    by = {tk: dict(sorted(v.items())) for tk, v in sorted(bk.by.items())}
    n_cons = sum(1 for v in by.values() for e in v.values() if e.get('frozen') and (e.get('eps') or e.get('rev') or e.get('fh')))
    out = {'at': now.astimezone(KST).isoformat(timespec='minutes'), 'source': 'yf_est_q0(야후 0q)·yf_est(+1q·애널리스트 수)·Finnhub 실적 일정',
           'note': '발표 직전 컨센서스 고정 — 발표 시각이 지나면 frozen, 다시 쓰지 않음. 매출은 백만 달러. 공개 숫자만(보유·비중 무관). core/radar/consensus.py',
           'count': {'tickers': len(by), 'frozen_with_cons': n_cons}, 'by': by}
    tmp = p + '.tmp'
    json.dump(out, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=0, separators=(',', ':'))
    os.replace(tmp, p)
    return out


def pick(cons, tk, call_date, days=4, fq=None):
    """레이더 콜 날짜(±days) → 고정된(frozen) 컨센서스 칸 하나(없으면 None). fq가 같은 칸을 먼저, 날짜가 가까운 순."""
    per = ((cons or {}).get('by') or {}).get(tk) or {}
    best = None
    for us, e in per.items():
        if not e.get('frozen'):
            continue
        try:
            gap = abs((D.date.fromisoformat(us) - D.date.fromisoformat(call_date[:10])).days)
        except (TypeError, ValueError):
            continue
        rank = (0 if (fq and e.get('fq') == fq) else 1, gap)
        if gap <= days and (best is None or rank < best[0]):
            best = (rank, us, e)
    return dict(best[2], date=best[1]) if best else None


def selftest():
    import tempfile
    h = tempfile.mkdtemp()
    os.makedirs(os.path.join(h, 'core', 'data'))
    os.makedirs(os.path.join(h, 'core', 'radar'))
    json.dump({'entries': [{'ticker': 'AAA'}] + [{'ticker': f'T{i}'} for i in range(25)]}, open(os.path.join(h, 'core', 'radar', 'universe.json'), 'w'))
    cols = ['date', 'symbol', 'hour', 'epsEstimate', 'revenueEstimate', 'epsActual', 'revenueActual', 'quarter', 'year']
    json.dump({'at': '2026-12-11 21:53 KST', 'cols': cols, 'rows': [['2026-12-10', 'AAA', 'amc', 1.0, 1e9, 1.1, 1.05e9, 4, 2026], ['2026-12-10', 'ZZZ', 'amc', 1, 1, 1, 1, 1, 2026]]},
              open(os.path.join(h, 'core', 'data', 'earnings_cal.json'), 'w'))
    json.dump({'data': {'AAA': [['2026-12-09', 0.98, 1.01e9, '2026-12-08T23:45+00:00'], ['2026-12-10', 0.99, 1.02e9, '2026-12-09T23:45+00:00'],
                                ['2026-12-11', 1.30, 1.3e9, '2026-12-11T00:00+00:00']]}}, open(os.path.join(h, 'core', 'data', 'yf_est_q0.json'), 'w'))
    now = D.datetime(2026, 12, 11, 3, 0, tzinfo=UTC)
    o = run(h, now=now)
    e = o['by']['AAA']['2026-12-10']
    assert 'ZZZ' not in o['by'], '명부 밖'
    assert e['eps']['avg'] == 0.99 and e['rev']['avg'] == 1020.0 and e['frozen'], e   # 발표 뒤 값(1.30)은 안 씀
    assert e['actual_fh'] == {'eps': 1.1, 'rev': 1050.0} and e['fq'] == 'FY2026Q4', e
    # 다시 돌아도 고정 값 유지(발표 뒤 줄이 들어와도)
    o = run(h, now=now + D.timedelta(days=1))
    assert o['by']['AAA']['2026-12-10']['eps']['avg'] == 0.99
    assert pick(o, 'AAA', '2026-12-11')['date'] == '2026-12-10' and pick(o, 'AAA', '2026-12-20') is None
    print('selftest ok')


def main():
    if sys.argv[1:2] == ['selftest']:
        return selftest()
    ap = argparse.ArgumentParser()
    ap.add_argument('--hub', default='.')
    ap.add_argument('--backfill-git', action='store_true')
    ap.add_argument('--since', default='2026-11-01')
    a = ap.parse_args()
    o = run(os.path.abspath(a.hub), a.backfill_git, a.since)
    print(f"컨센서스 장부: 회사 {o['count']['tickers']} · 발표 지나 고정된 칸(값 있음) {o['count']['frozen_with_cons']}")


if __name__ == '__main__':
    main()
