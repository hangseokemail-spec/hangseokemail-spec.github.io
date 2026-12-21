#!/usr/bin/env python3
"""포트 한 원본 → 버전 → 모든 금융 앱 한 번에 깨우기 (B 일감 20261214-0937 '포트 변경 → 모든 금융 앱 자동 연동',
석스님 12/14 09:35 "석스 자산관리사 포트 반영 시키면 … 추천 판단 등 모든 걸 연동시켜서 바꿔줘 … 일일이 다니면서 시킬 수 없음").

원본은 하나: 비공개 장부 seoks-ledger `wealth/db/holdings.json`(자산관리사 화면 → wealth-book이 옮김).
이 코드는 그 원본에서 파생 파일 하나만 만든다:
  `wealth/db/port.json`        {v, fp, prev_fp, at, accounts:[{fp, n}], tickers:[…]}  — 다른 앱이 '보유 티커'를 읽는 유일한 파생본
  `wealth/db/port_events.jsonl` 버전이 오를 때마다 한 줄 {v, at, fp, prev_fp, changed}
종목·수량이 바뀐 때(지문 fp가 달라질 때)만 버전을 올리고 쓴다 → 서버 작업 wealth-port-sync가 커밋·푸시
→ 실행기(core/runner)가 `"after": ["wealth-port-sync:changed"]`를 단 작업을 모두 한 번에 깨운다(앱마다 따로 시킬 일 없음).
같은 변경을 두 번 돌리지 않게: 지문이 같으면 아무것도 안 씀 + owner.py 선점(wealth-port, v<N>, 파일만).

공개 저장소다 — 출력·공개 파일에는 버전 번호·건수만. 보유·수량·지문은 장부(비공개)에만.

  python3 core/wealth/port_sync.py run   --ledger <L>                # 버전 올리기(바뀐 때만)
  python3 core/wealth/port_sync.py audit --ledger <L> [--data <D>]   # 복사본·낡은 파생 점검(건수만)
  python3 core/wealth/port_sync.py test                              # 가짜 장부로 자체 시험(바꿈 → 따라감 → 되돌림)
표준 라이브러리만.
"""
import argparse, glob, hashlib, json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wbase as B  # noqa: E402

JOB = 'wealth-port'


def _port_p(L):
    return os.path.join(L, 'wealth', 'db', 'port.json')


def snapshot(L):
    """원본(holdings.json) → (전체 지문, {계좌: (지문, 종목 수)}, 티커 목록)."""
    H = B.holdings(L)
    from book import fp_of
    accs = {}
    for aid, rows in sorted(H.items()):   # 변경 감지는 실제 줄로 계산(장부를 손으로 고쳐 fp 칸이 안 바뀌어도 잡힘)
        accs[aid] = (fp_of([{'ticker': t, 'qty': r['qty']} for t, r in rows.items()]), len(rows))
    s = '|'.join(f'{a}:{f}' for a, (f, _) in sorted(accs.items()) if f)
    fp = hashlib.sha1(s.encode()).hexdigest()[:16] if s else ''
    return fp, accs, sorted(B.held_tickers(H))


def run(L, by='server port_sync', use_owner=True):
    """바뀐 때만 버전을 올린다. 반환: (새 버전 또는 None, 메시지)."""
    L = os.path.realpath(L)
    if not os.path.exists(os.path.join(L, 'wealth', 'db', 'holdings.json')):
        return None, '장부 holdings.json 없음 — 끝'
    fp, accs, tickers = snapshot(L)
    cur = B.load(_port_p(L), {}) or {}
    if cur.get('fp') == fp:
        return None, f'포트 그대로(v{cur.get("v", 0)}) — 깨울 것 없음'
    v = int(cur.get('v') or 0) + 1
    guard = None
    try:
        if not use_owner:
            raise RuntimeError('시험')
        sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
        import owner
        ok, why = owner.take(JOB, f'v{v}', by, ttl=10, own=False, local=True)
        if not ok:
            return None, f'v{v} 이미 다른 일꾼이 하는 중 — 건너뜀({why})'
        guard = owner
    except Exception as e:  # 선점 장치가 없는 곳(시험 등)에서도 지문 비교만으로 한 번만 돈다
        if use_owner:
            print(f'선점 장치 못 씀 {type(e).__name__} — 지문 비교만으로 진행')
    old = {a['id']: a['fp'] for a in cur.get('accounts') or [] if isinstance(a, dict) and a.get('id')}
    changed = sorted(a for a in set(old) | set(accs) if old.get(a) != (accs.get(a) or ('', 0))[0])
    doc = {'v': v, 'fp': fp, 'prev_fp': cur.get('fp') or '', 'at': B.stamp(),
           'src': 'wealth/db/holdings.json', 'note': '파생본 — 원본은 holdings.json 하나. 손으로 고치지 않는다(port_sync.py가 다시 씀)',
           'accounts': [{'id': a, 'fp': f, 'n': n} for a, (f, n) in sorted(accs.items())],
           'tickers': tickers}
    B.write(_port_p(L), doc)
    B.append_jsonl(os.path.join(L, 'wealth', 'db', 'port_events.jsonl'),
                   {'v': v, 'at': doc['at'], 'fp': fp, 'prev_fp': doc['prev_fp'], 'changed': changed})
    # 끝난 장부(owner.done)는 쓰지 않는다 — 커밋·푸시 전에 영구 기록하면 푸시 실패 뒤 같은 v<N>을 '끝남'으로 건너뛰어
    # 버전이 영영 안 오른다(12/14 페이블 점검 1). 선점은 10분 뒤 저절로 풀리고, 두 번 막기는 지문 비교가 맡는다.
    return v, f'포트 v{v} — 바뀐 계좌 {len(changed)}개 → 연동 작업 깨움(after wealth-port-sync:changed)'


def stale_judgments(L):
    """{계좌: (판단 지문, 지금 지문)} — 마지막 판단이 지금 보유와 다른 계좌."""
    _, accs, _ = snapshot(L)
    fm = B.fp_map(L)   # 판단 fp와 견줄 때는 장부에 적힌 지문이 정본(triggers와 같은 값 — 12/14 페이블 점검 4), 없을 때만 계산값
    raw = (B.load(os.path.join(L, 'wealth', 'db', 'holdings.json'), {}) or {})
    raw = raw.get('accounts') if isinstance(raw, dict) and isinstance(raw.get('accounts'), dict) else {}
    accs = {**{str(a): ('', 0) for a in raw}, **accs}   # 전부 판 계좌는 종목 줄이 없어 빠지던 것(12/22)
    out = {}
    for aid, (f, _) in accs.items():
        f = fm.get(aid) or f
        js = sorted(glob.glob(os.path.join(L, 'wealth', 'judgments', aid, '*.json')))
        if not js:
            if f:
                out[aid] = ('', f)          # 판단이 한 번도 없는 새 계좌(12/14 아스트라 3)
            continue
        j = B.load(js[-1], None)
        if not isinstance(j, dict):   # 마지막 판단을 못 읽음 — 어느 보유를 본 판단인지 모름(빈 계좌라도)
            out[aid] = ('', f)
            continue
        jf = j.get('fp') if isinstance(j, dict) else None
        if jf is None:
            out[aid] = ('', f)              # 판단에 fp가 없음 — 어느 보유를 본 판단인지 모름
        elif jf != f:
            out[aid] = (jf, f)              # 전량 매도로 f가 ''이어도 잡음(12/14 제미나이 6)
    return out


def ask_judgments(L, data, hub):
    """판단이 옛 보유를 보는 계좌 → 판단 요청(book.py letters가 10분 뒤 B 일감으로). 같은 (계좌, 지문)은 한 번만.
    이미 요청 파일이 있거나(화면 길이 넣음) 처리 전 판단요청 일감이 있으면 건너뜀. 반환: 새로 요청한 계좌 수."""
    if not data or not os.path.isdir(data):
        return 0
    import book
    req = os.path.join(data, 'wealth', 'in', 'judge_req')
    askp = os.path.join(data, 'wealth', 'in', 'port_asked.json')
    asked = B.load(askp, {}) or {}
    inbox = os.path.join(hub or B.HUB, 'core', 'b', 'inbox')
    since = (B.now() - __import__('datetime').timedelta(hours=24)).strftime('%Y%m%d-%H%M')
    letters = []   # 처리 전(inbox)·처리 중/끝(done·hold) 판단요청 일감 — 24시간 안 것은 이미 물은 것으로 본다
    for sub in ('', 'done', 'hold'):
        dd = os.path.join(inbox, sub)
        if os.path.isdir(dd):
            letters += [x for x in os.listdir(dd) if '-판단요청-' in x and (sub == '' or x[:13] >= since)]
    n, dirty = 0, False
    for aid, (jf, f) in sorted(stale_judgments(L).items()):
        if asked.get(aid) == f:
            continue
        rq = B.load(os.path.join(req, f'{aid}.json'))
        if isinstance(rq, dict):
            if rq.get('fp_after') == f:
                asked[aid] = f; dirty = True   # 화면 길이 이 지문으로 이미 물음(12/14 페이블 3)
            continue                            # 다른 지문 요청이면 letters가 가져간 뒤 다음 회차에 다시 봄(제미나이 1·아스트라 2)
        last_j = max((os.path.basename(z)[:13] for z in glob.glob(os.path.join(L, 'wealth', 'judgments', aid, '*.json'))), default='')
        # 그 일감 뒤에 판단이 나왔으면 끝난 요청 — 그 뒤 보유가 또 바뀐 것이니 새로 물음(12/22, 전에는 하루 동안 막혀 그 계좌 알림이 모두 '모름')
        if any(x.endswith(f'-판단요청-{aid}.md') and x[:13] >= last_j for x in letters):
            continue                            # 24시간 안 일감 있음 — 지문을 모르니 asked에 안 적음, 하루 지나도 옛것이면 다시 물음
        book._judge_req(data, aid, jf, f, f'{B.stamp()[5:16]} 포트 연동 — 마지막 판단이 지금 보유보다 옛것')
        asked[aid] = f; dirty = True
        n += 1
    if dirty:
        B.write(askp, asked)
    return n


def audit(L, data=None):
    """복사본·낡은 파생 — 건수만. 반환: 문제 목록(문장)."""
    L = os.path.realpath(L)
    out = []
    if not os.path.exists(os.path.join(L, 'wealth', 'db', 'holdings.json')):
        return ['포트 원본 holdings.json 없음']
    port = B.load(_port_p(L), {}) or {}
    fp, accs, tickers = snapshot(L)
    if port.get('fp') != fp:
        out.append('port.json이 원본과 다름 — run이 아직 안 돎')
    fps = {a: f for a, (f, _) in accs.items()}
    ds = sorted(glob.glob(os.path.join(L, 'wealth', 'db', 'daily', '*.json')))
    if ds:
        d = B.load(ds[-1], {}) or {}
        da = {a: (x.get('fp') if isinstance(x, dict) else '') or '' for a, x in (d.get('accounts') or {}).items()}
        n = sum(1 for a in set(da) | set(fps) if (da.get(a) or '') != (fps.get(a) or ''))
        if n:
            out.append(f'하루 장부 {os.path.basename(ds[-1])}의 계좌 {n}개가 원본과 다름 — wealth-daily가 after로 다시 씀')
    w = B.load(os.path.join(L, 'wealth', 'weights', 'latest.json'))
    if w is not None:
        wt = set()
        try:
            sys.path.insert(0, os.path.join(HERE, '..', 'radar'))
            from watch_numbers import _walk_tickers
            _walk_tickers(w, wt)
            miss = len(set(tickers) - wt)
        except Exception as e:
            out.append(f'비중 파일 점검 못 함 {type(e).__name__}')
            miss = 0
        if miss:
            out.append(f'비중 파일 weights/latest.json에 원본 보유 {miss}종목이 없음 — 레이더는 이제 port.json을 먼저 읽음')
    fm = B.fp_map(L)
    nfm = sum(1 for a, f in fm.items() if f != fps.get(a))
    if nfm:
        out.append(f'계좌 {nfm}곳 장부 fp 칸이 실제 보유와 다름(장부를 손으로 고침?) — book.py 길로 다시 넣어야 판단 지문이 맞음')
    nst = len(stale_judgments(L))
    if nst:
        out.append(f'계좌 {nst}곳 판단이 지금 보유보다 옛것 — run --data가 판단 요청(같은 지문은 한 번만)')
    if data:
        m = B.load(os.path.join(data, 'wealth', 'book.json'), {}) or {}
        ma = ((m.get('holdings') or {}).get('accounts') or {}) if isinstance(m, dict) else {}
        mf = {a: (x.get('fp') if isinstance(x, dict) else '') or '' for a, x in ma.items()}
        n = sum(1 for a in set(mf) | set(fps) if (mf.get(a) or '') != (fps.get(a) or ''))
        if n:
            out.append(f'화면 거울 book.json 계좌 {n}개가 원본과 다름 — wealth-book 다음 회차가 다시 만듦')
    return out


def _selftest():
    """가짜 장부(실제 보유 아님)로: 처음 → 그대로 → 바꿈(버전↑) → 되돌림(버전↑, 지문은 처음과 같음)."""
    d = tempfile.mkdtemp(prefix='port_sync_')
    hp = os.path.join(d, 'wealth', 'db', 'holdings.json')
    base = {'accounts': {'t1': {'holdings': [{'ticker': 'AAA', 'qty': 1}, {'ticker': 'BBB', 'qty': 2}]},
                         't2': {'holdings': [{'ticker': 'CCC', 'qty': 3}]}}}
    B.write(hp, base)
    v1, _ = run(d, by='server port_sync test', use_owner=False)
    p1 = B.load(_port_p(d))
    assert v1 == 1 and p1['tickers'] == ['AAA', 'BBB', 'CCC'], p1
    assert run(d, by='server port_sync test', use_owner=False)[0] is None            # 같은 원본 → 두 번 돌리지 않음
    ch = json.loads(json.dumps(base))
    ch['accounts']['t1']['holdings'].append({'ticker': 'DDD', 'qty': 5})
    B.write(hp, ch)
    v2, _ = run(d, by='server port_sync test', use_owner=False)
    p2 = B.load(_port_p(d))
    assert v2 == 2 and 'DDD' in p2['tickers'] and p2['prev_fp'] == p1['fp'], p2
    ev = B.read_jsonl(os.path.join(d, 'wealth', 'db', 'port_events.jsonl'))
    assert ev[-1]['changed'] == ['t1'], ev
    B.write(hp, base)                                                # 되돌림
    v3, _ = run(d, by='server port_sync test', use_owner=False)
    p3 = B.load(_port_p(d))
    assert v3 == 3 and p3['fp'] == p1['fp'] and 'DDD' not in p3['tickers'], p3
    assert len(stale_judgments(d)) == 2            # 판단 없는 새 계좌 둘
    for a, (f, _) in snapshot(d)[1].items():
        B.write(os.path.join(d, 'wealth', 'judgments', a, '20990101-0000.json'), {'fp': f})
    assert audit(d) == [], audit(d)
    B.write(os.path.join(d, 'wealth', 'judgments', 't1', '20990101-0001.json'), {'fp': 'old'})
    data = os.path.join(d, 'data'); os.makedirs(data)
    hub = os.path.join(d, 'hub'); os.makedirs(os.path.join(hub, 'core', 'b', 'inbox'))
    assert ask_judgments(d, data, hub) == 1 and os.path.exists(os.path.join(data, 'wealth', 'in', 'judge_req', 't1.json'))
    os.remove(os.path.join(data, 'wealth', 'in', 'judge_req', 't1.json'))   # letters가 가져감
    assert ask_judgments(d, data, hub) == 0                          # 같은 지문은 다시 안 물음
    t0 = B.now()
    hh = lambda m: (t0 - __import__('datetime').timedelta(minutes=m)).strftime('%Y%m%d-%H%M')
    jd = os.path.join(d, 'wealth', 'judgments', 't1')
    for z in os.listdir(jd):
        os.remove(os.path.join(jd, z))
    B.write(os.path.join(jd, hh(60) + '.json'), {'fp': 'old'})
    done = os.path.join(hub, 'core', 'b', 'inbox', 'done'); os.makedirs(done)
    for i, (m, want) in enumerate(((30, 0), (120, 1))):              # 판단보다 뒤에 낸 일감이면 기다리고, 판단이 이미 나온 옛 일감이면 새로 물음
        data = os.path.join(d, f'data{i}'); os.makedirs(data)
        lp = os.path.join(done, f'{hh(m)}-판단요청-t1.md'); open(lp, 'w').close()
        assert ask_judgments(d, data, hub) == want, (m, want)
        os.remove(lp)
    print('port_sync 자체 시험 통과 — 처음 v1 · 그대로 건너뜀 · 바꿈 v2(계좌 1곳) · 되돌림 v3(지문 처음과 같음) · 옛 판단 요청 1번만')
    return d


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run'); r.add_argument('--ledger', required=True); r.add_argument('--data'); r.add_argument('--hub')
    a = sub.add_parser('audit'); a.add_argument('--ledger', required=True); a.add_argument('--data')
    sub.add_parser('test')
    x = ap.parse_args()
    if x.cmd == 'run':
        print(run(x.ledger)[1])
        n = ask_judgments(os.path.realpath(x.ledger), x.data, x.hub)
        print(f'판단 요청 새로 {n}계좌' if n else '새 판단 요청 없음')
    elif x.cmd == 'audit':
        probs = audit(x.ledger, x.data)
        print('\n'.join(probs) if probs else '복사본·낡은 파생 없음')
    else:
        _selftest()


if __name__ == '__main__':
    main()
