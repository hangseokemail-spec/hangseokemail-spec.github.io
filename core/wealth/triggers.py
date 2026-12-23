#!/usr/bin/env python3
"""자산관리사 방아쇠 → 판단 일감 (2판 ②, JUDGE.md 1·4·5절 — 서버 코드, 30분마다, 토큰 0).

석스님 12/10: "판단이 바뀔 때는 내 포트가 변할 때.. 아니면 기업의 실적이 발표될 때" · "나라면 가지고 있지 않을 것 같은 판단이
50%를 넘으면 바로 알림" · "그런 장치를 내가 말하지 않아도 자동으로 돌아가게".

  python3 core/wealth/triggers.py run --ledger <seoks-ledger> [--hub <허브>] [--dry]

① 보유 종목 실적(core/data/earnings_cal.json — Finnhub 오늘~+14일)
   D-1: '미리 적기' 일감(이렇게 나오면 유지/저렇게 나오면 표결) · 발표 날 21:00 KST 웹 푸시(한국 새벽 발표 대비 — 21:30 전 닿게)
   D+1 미국 종가 뒤(장 전 발표면 그날 종가 뒤): 종목 표결 일감(JUDGE 5절 — 3명 독립·확률·채점표)
② 약정(장부 wealth/why/<티커>.json, status '확정'만)의 코드 조건에 닿음 → 석스님이 확정한 문장 그대로 인용한 알림(상한 밖) + 표결 일감
   조건 kind: price_below(종가 < value) · dd_from_high(1년 고점 대비 −value% 이하) · eps_cut(EPS 추정 30일 −value% 이하)
             · rev_growth_below(매출 전년비 < value%) · margin_below(순이익률 < value%) · thesis_touch(그 축 논리 카드 닿음)
   review_by가 지나면 조용히 판단 요청(알림 없음)
③ 논리 카드 '기대 깨짐'(core/thesis/status.json 축 touched·닿음) → 그 축 보유 종목마다 표결 일감
④ 계좌 판단이 90일 넘음(장부 wealth/judgments/<계좌>/) → 조용히 판단 요청 일감
⑤ 표결 결과(장부 wealth/votes/<티커>.json — 판단 쪽이 씀)에서 '보유 안 함' 2표 이상이 새로 생김 → 즉시 웹 푸시 + 대안 한 줄.
   풀림: 3표 모두 보유 또는 평균 '보유 안 함' 확률 40% 아래.
공개 일감 본문에는 보유를 쓰지 않는다 — '보유 종목 1개'·계좌 id·장부 참조(wealth/turn/*_req/<id>.json)만.
"""
import argparse, datetime as dt, glob, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wbase as B  # noqa: E402
import turn_alert as T  # noqa: E402

COND_KO = {'price_below': '종가가 {v} 아래', 'dd_from_high': '1년 고점보다 {v}% 넘게 내려감', 'eps_cut': 'EPS 추정치가 30일 새 {v}% 넘게 내려감',
           'rev_growth_below': '매출 성장률(전년비)이 {v}% 아래', 'margin_below': '순이익률이 {v}% 아래', 'thesis_touch': '이 축 논리 카드의 깨짐 조건에 닿음'}


def us_date_after(d):
    d += dt.timedelta(days=1)
    while d.weekday() >= 5:
        d += dt.timedelta(days=1)
    return d


def last_session(hub, t):
    try:
        sys.path.insert(0, os.path.join(hub, 'core', 'data'))
        import prices as P
        return P.last_us_session(t)
    except Exception:  # noqa: BLE001
        return (t - dt.timedelta(hours=14, minutes=30)).date() - dt.timedelta(days=1)


def req(L, kind, ticker, extra, t):
    rid = B.opaque_id()   # 공개 일감 제목·본문에 들어가므로 티커에서 유도하지 않음(중복은 once 키가 막음)
    B.write(os.path.join(L, 'wealth', 'turn', f'{kind}_req', f'{rid}.json'), {'id': rid, 'ticker': ticker, 'at': B.stamp(t), **extra}, mode=0o644)
    return rid


def task(hub, title, what, rid_path, todo, t, when='바로', urgent=True):
    body = f"""# 자산관리사 {what} (자동 — 서버 core/wealth/triggers.py)
- 보낸 곳: hq(서버 코드)
- 받는 곳: b
- 급함: {'즉시' if urgent else '다음 정기'}
- 할 때: {when}
- 실행: API
- 모델: judge
- 상한: 웹 검색 0회 · 계정 B 사용량 약 5% 안
- 참조(비공개 장부): `{rid_path}`
- 할 일: {todo}
- 지킬 것: 이 일감·결과 편지에 티커·보유·비중을 쓰지 않는다(판단 결과는 비공개 장부에만). 정본 core/wealth/JUDGE.md.
"""
    return B.task_file(hub, 'b', title, body, t)


VOTE_TODO = ("JUDGE.md 5절대로 위원 셋(실적·밸류 / 추세·수급·심리 / 반론·과거 사례)을 서로 의견을 안 보게 띄워 '보유 안 함' 확률·채점표를 받고 "
             "장부 `wealth/votes/<티커>.json`에 {\"ticker\",\"at\",\"req\",\"votes\":[{\"who\",\"hold\":true|false,\"prob\":0~100,\"score\":{…}}],"
             "\"alt\":\"빼고 넣기 한 줄\"}로 쓴다(이 코드가 읽어 2표면 바로 알림).")


def run(L, hub, dry=False, t=None):
    t = t or B.now()
    today = t.date()
    H = B.holdings(L)
    held = B.held_tickers(H)
    stp = os.path.join(L, 'wealth', 'turn', 'trig_state.json')
    st = B.load(stp, {}) or {}
    done = st.setdefault('done', {})
    out = {'tasks': [], 'alerts': []}
    if not dry:
        for x in B.forward_alarms(L, hub, done, t):
            print('장부 경보 → 전략실 편지:', x)

    def once(key):
        if key in done:
            return False
        done[key] = B.stamp(t)
        return True

    def alert(rec):
        if not dry and B.queue_alert(L, rec):
            out['alerts'].append(('L:' if rec.get('loud') else '') + rec['id'])
        elif dry:
            out['alerts'].append(rec['id'])

    def mk(title, what, kind, ticker, extra, todo, when='바로', urgent=True):
        rid = req(L, kind, ticker, extra, t) if not dry else B.opaque_id()
        p = None if dry else task(hub, title + '-' + rid, what, f'wealth/turn/{kind}_req/{rid}.json', todo, t, when, urgent)
        out['tasks'].append(p or title)

    # ① 실적
    cal = B.load(os.path.join(hub, 'core', 'data', 'earnings_cal.json'), {}) or {}
    cols = cal.get('cols') or []
    sess = last_session(hub, t)
    for row in cal.get('rows') or []:
        r = dict(zip(cols, row))
        sym = r.get('symbol')
        if sym not in held or not r.get('date'):
            continue
        D = dt.date.fromisoformat(r['date'])
        hour = r.get('hour') or ''
        k = f'{sym}:{D}'
        if 0 <= (D - today).days <= 1 and once(f'earn_pre:{k}'):
            mk('자산관리사-실적미리적기', '실적 미리 적기', 'earn', sym, {'key': f'pre:{k}', 'date': str(D), 'hour': hour, 'step': 'pre'},
               "보유 종목 1개가 곧 실적을 낸다(날짜·시각은 참조 파일). 약정 카드(wealth/why/)와 논리 카드 숫자를 보고 "
               "'이렇게 나오면 유지 / 저렇게 나오면 표결' 기준을 숫자로 장부 `wealth/turn/earn_pre/<티커>-<날짜>.json`에 미리 적는다.")
        if D == today and once(f'earn_eve:{k}'):
            when = {'amc': '한국 시각 내일 새벽', 'bmo': '오늘 밤 22시 무렵', 'dmh': '오늘 밤'}.get(hour, '오늘 밤~내일 새벽')
            alert({'id': B.alert_id('earn_eve', sym, str(D)), 'send_at': f'{D}T21:00+09:00', 'src': 'trigger', 'kind': 'earn', 'target': f'earn:{sym}',
                   'level': 'info', 'title': f'{sym} 실적 발표 — {when}',
                   'push': f'{sym} 실적이 {when} 나온다 · 미리 적어 둔 기준대로 본다 · 할 일: 발표 전에는 사고팔지 않는다 · '
                           f'결과는 미국 종가 뒤 표결로 다시 알린다', 'url': '/wealth/#alerts'})
        R = D if hour == 'bmo' else us_date_after(D)
        if sess >= R and (today - R).days <= 5 and once(f'earn_vote:{k}'):
            mk('자산관리사-실적표결', '실적 뒤 종목 표결', 'vote', sym, {'key': f'earn:{k}', 'why': '실적 발표 뒤 첫 미국 종가'}, VOTE_TODO)

    # ② 약정
    est = (B.load(os.path.join(hub, 'core', 'data', 'yf_est.json'), {}) or {}).get('data') or {}
    prof = B.load(os.path.join(hub, 'core', 'data', 'companies', 'us_profile.json'), {}) or {}
    pc = prof.get('cols') or []
    profile = {r[0]: dict(zip(pc, r)) for r in prof.get('rows') or [] if r}
    axes_st = (B.load(os.path.join(hub, 'core', 'thesis', 'status.json'), {}) or {}).get('axes') or {}
    pledges = {}
    for p in sorted(glob.glob(os.path.join(L, 'wealth', 'why', '*.json'))):
        j = B.load(p, {}) or {}
        if j.get('ticker'):
            pledges[j['ticker']] = j
    bars = {}
    need = [tk for tk, j in pledges.items() if tk in held and any(c.get('kind') in ('price_below', 'dd_from_high') for c in j.get('conditions') or [])]
    if need:
        try:
            sys.path.insert(0, os.path.join(hub, 'core', 'data'))
            import prices as P
            r = P.get_daily(need, since=(today - dt.timedelta(days=380)).isoformat(), app='wealth', allow_fetch=False)
            bars = {k: list(v) for k, v in r.items()}
        except Exception:  # noqa: BLE001
            pass
    for tk, j in pledges.items():
        if tk not in held:
            continue
        if str(j.get('status') or '') != '확정':
            continue
        hit = pledge_hits(j, T.closes(bars.get(tk) or []), est.get(tk), profile.get(tk), axes_st)
        for c in hit:
            if not once(f'pledge:{tk}:{c.get("id")}:{j.get("confirmed")}'):
                continue
            cd = str(j.get('confirmed') or '')
            md = f'{int(cd[5:7])}월 {int(cd[8:10])}일' if len(cd) >= 10 else '전에'
            alert({'id': B.alert_id('pledge', tk, f'{c.get("id")}:{today}'), 'send_at': B.stamp(t), 'src': 'trigger', 'kind': 'pledge',
                   'target': f'pledge:{tk}', 'level': 'strong', 'title': f'{tk} — {md}에 적으신 조건에 닿았습니다',
                   'push': f'{md}에 적으신 조건이 왔습니다 — “{j.get("sentence") or ""}” · 닿은 조건: {cond_text(c)} · '
                           f'할 일: 종목 표결(3명)을 바로 엽니다 — \'보유 안 함\' 2표면 대안과 함께 다시 알림',
                   'url': '/wealth/#alerts'})
            mk('자산관리사-약정표결', '약정 조건에 닿음 — 종목 표결', 'vote', tk, {'key': f'pledge:{c.get("id")}:{today}', 'why': '약정 조건 닿음'}, VOTE_TODO)
        rb = str(j.get('review_by') or '')
        if rb and rb <= today.isoformat() and once(f'pledge_review:{tk}:{rb}'):
            mk('자산관리사-약정기한', '약정 재검토 기한', 'judge', tk, {'key': f'review:{rb}', 'why': '약정 재검토 기한 지남'},
               '약정 카드 재검토 기한이 지났다. 산 이유·깨지는 조건이 아직 맞는지 보고 고칠 초안을 장부 wealth/why/에 둔다(알림 없음 — 석스님 확정은 대화로).',
               urgent=False)

    # ③ 논리 카드 깨짐
    sys.path.insert(0, HERE)
    import score as W
    C = W.Classifier(hub)
    for ax, a in axes_st.items():
        if not (a.get('touched') or a.get('expect') in ('닿음', '깨짐')):
            continue
        for tk in held:
            if C.axis(tk) == ax and once(f'thesis:{ax}:{a.get("made", "")[:10]}:{tk}'):
                mk('자산관리사-논리깨짐표결', '논리 카드 기대 깨짐 — 종목 표결', 'vote', tk, {'key': f'thesis:{ax}:{today}', 'why': f'{ax} 축 논리 카드 닿음'}, VOTE_TODO)

    # ④ 판단 90일
    fps = B.fp_map(L)
    for aid in H:
        fs = sorted(glob.glob(os.path.join(L, 'wealth', 'judgments', aid, '*.json')))
        last = os.path.basename(fs[-1])[:8] if fs else ''
        old = (not last) or (today - dt.date(int(last[:4]), int(last[4:6]), int(last[6:8]))).days > 90
        if old and once(f'judge90:{aid}:{today.isocalendar()[1]}'):
            body = f"""# 자산관리사 판단 다시 (자동 — 90일 지남)
- 보낸 곳: hq(서버 코드)
- 받는 곳: b
- 급함: 다음 정기
- 할 때: 바로
- 실행: API
- 모델: judge
- 할 일: 계좌 `{aid}`(지문 {fps.get(aid) or B.fp(H[aid])})의 마지막 판단이 90일을 넘었다(또는 없다). core/wealth/JUDGE.md 3절대로 다시 판단해 장부 wealth/judgments/{aid}/<YYYYMMDD-HHMM>.json에 쓴다. 알림은 결론이 바뀔 때만.
- 지킬 것: 이 일감·결과 편지에 보유·비중을 쓰지 않는다.
"""
            p = None if dry else B.task_file(hub, 'b', f'자산관리사-판단90일-{aid}-{today:%Y%m%d}', body, t)
            out['tasks'].append(p or 'judge90')

    # ⑤ 표결 결과
    vst = st.setdefault('votes', {})
    for p in sorted(glob.glob(os.path.join(L, 'wealth', 'votes', '*.json'))):
        j = B.load(p, {}) or {}
        tk, vs = j.get('ticker'), j.get('votes') or []
        if not tk or not vs:
            continue
        n_not = sum(1 for v in vs if v.get('hold') is False)
        probs = [float(v.get('prob')) for v in vs if isinstance(v.get('prob'), (int, float))]
        mean = sum(probs) / len(probs) if probs else None
        s = vst.setdefault(tk, {'on': False})
        if not s['on'] and n_not >= 2:
            s.update(on=True, since=B.stamp(t), at=j.get('at'))
            alert({'id': B.alert_id('vote', tk, str(j.get('at') or today)), 'send_at': B.stamp(t), 'src': 'trigger', 'kind': 'vote',
                   'target': f'vote:{tk}', 'level': 'strong', 'loud': True, 'title': f'{tk} — 나라면 갖고 있지 않겠다({n_not}/{len(vs)}표)',
                   'push': f'{tk} 종목 표결에서 \'보유 안 함\' {n_not}/{len(vs)}표' + (f'(평균 {mean:.0f}%)' if mean is not None else '') +
                           f' · 대안: {j.get("alt") or "판단 카드의 대안 탭"} · 할 일: 앱에서 위원별 의견을 보고 정한다',
                   'url': '/wealth/#alerts'})
        elif s['on'] and (n_not == 0 and len(vs) >= 3 or (mean is not None and mean < 40)):
            s.update(on=False, off=B.stamp(t))
    loud = [a for a in out['alerts'] if a.startswith('L:')]
    out['alerts'] = [a[2:] if a.startswith('L:') else a for a in out['alerts']]
    if loud and not dry:   # 표결 2표 → 세 곳 알림 ③(수신기 깨움)
        B.hq_action_letter(hub, [a[2:] for a in loud], 'wealth-triggers', t)
    if len(done) > 2000:
        for k in sorted(done, key=done.get)[:len(done) - 2000]:
            done.pop(k)
    if not dry:
        B.write(stp, st, mode=0o644)
    print(f'자산관리사 방아쇠: 일감 {len(out["tasks"])} · 알림 {len(out["alerts"])} · 보유 종목 {len(held)}개(이름 안 찍음)')
    return out


def cond_text(c):
    return c.get('text') or COND_KO.get(c.get('kind'), c.get('kind', '')).format(v=c.get('value'))


def pledge_hits(j, cl, est, prof, axes_st):
    """확정 약정 하나 → 닿은 조건 목록(코드로 잴 수 있는 것만)."""
    hits = []
    for c in j.get('conditions') or []:
        k, v = c.get('kind'), c.get('value')
        try:
            v = float(v) if v is not None else None
        except (TypeError, ValueError):
            continue
        ok = False
        if k == 'price_below' and cl and v is not None:
            ok = cl[-1] < v
        elif k == 'dd_from_high' and len(cl) >= 20 and v is not None:
            ok = (cl[-1] / max(cl[-252:]) - 1) * 100 <= -abs(v)
        elif k == 'eps_cut' and est and v is not None:
            e = (est.get('eps_trend') or {}).get('0y') or {}
            if e.get('current') and e.get('30daysAgo'):
                ok = (e['current'] / e['30daysAgo'] - 1) * 100 <= -abs(v)
        elif k == 'rev_growth_below' and prof and v is not None and isinstance(prof.get('sales_yoy'), (int, float)):
            ok = prof['sales_yoy'] < v
        elif k == 'margin_below' and prof and v is not None and isinstance(prof.get('pm'), (int, float)):
            ok = prof['pm'] < v
        elif k == 'thesis_touch':
            a = axes_st.get(c.get('axis') or '') or {}
            ok = bool(a.get('touched')) or a.get('expect') in ('닿음', '깨짐')
        if ok:
            hits.append(c)
    return hits


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['run'])
    ap.add_argument('--ledger', default='.')
    ap.add_argument('--hub', default=B.HUB)
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    run(os.path.abspath(a.ledger), os.path.abspath(a.hub), a.dry)


if __name__ == '__main__':
    main()
