#!/usr/bin/env python3
"""자산관리사 ↔ TOP100 잇기 — '필요 목록'과 새 보고서 자동 일감 (석스님 12/11 10:54, 서버 wealth-co-need, 토큰 0).

"내가 가지고 있는 기업과 너가 추천하는 기업들.. top100과 링크 걸어서 바로 볼 수 있게 해줘. 만약 top100에 없는거면
새로 하나 만들어서 채워줘. 이건 자동으로.. 다만 추천 풀에 들어가는건 시총으로 150위 정도까지만"

  python3 core/wealth/co_need.py need --ledger L --site T100 [--snap screener.csv] [--data 자료폴더]
      비공개 장부 wealth/co/need.json = 보유 개별 기업 + 살아 있는 추천(계좌·모아보기 판단의 대안·경로·모델 포트) + 30일 안 물어본 기업.
      기업마다 tier(top100 | ext150 | out = 시총 150위 밖) · rank · rep(보고서 있음) · link(TOP100 주소 또는 'co:<티커>' 비공개 보고서).
      --data가 있으면 같은 파일을 자료 폴더 wealth/co_links.json으로(화면이 장부 API로 읽을 몫).
  python3 core/wealth/co_need.py kick --ledger L --site T100 --inbox core/b/inbox [--max 3]
      need.json 중 보고서가 없는 기업 → 하루 최대 3장:
        · 150위 안(top100·ext150) → 공개 B inbox `TOP100-<티커>-새보고서` (earn-watch 일감 틀, 본문엔 순위만 — 보유·추천 낱말 없음)
        · 150위 밖 '보유' → 비공개 장부 wealth/co/req/<id>.json + 공개 inbox `자산관리사-비공개보고서-<id>`(티커 없음)
      한 번 낸 기업은 wealth/co/kicked.json에 적어 다시 내지 않음(보고서가 생기면 끝).
  python3 core/wealth/co_need.py selftest

공개 저장소다 — 이 코드는 보유를 읽기만 한다. 출력(stdout)엔 개수만, 종목은 찍지 않는다.
ETF·국내 상장(숫자 티커)은 TOP100 대상이 아니라 뺀다(ETF는 'ETF 속 노출' 일감 몫).
"""
import csv
import datetime as dt
import hashlib
import json
import os
import re
import sys

KST = dt.timezone(dt.timedelta(hours=9))
HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
US_T = re.compile(r'^[A-Z][A-Z.\-]{0,6}$')
WORD = re.compile(r'(?<![A-Za-z])[A-Z][A-Z.\-]{1,6}(?![A-Za-z])')
T100 = 'https://seoks.app/top100/#co-'


def now():
    return dt.datetime.now(KST)


def load(p, default=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return default


def write(p, obj):
    os.makedirs(os.path.dirname(p) or '.', exist_ok=True)
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)


def arg(name, default=None):
    a = sys.argv
    return a[a.index(name) + 1] if name in a and a.index(name) + 1 < len(a) else default


# ---------- 개별 기업 판정(ETF·국내 제외) ----------
def stock_set(snap, hub):
    """미국 상장 개별 기업 티커 → (회사 이름, 시총). Finviz 스냅샷(개별 기업만) + 공동 풀 us_profile(etf 아님)."""
    out = {}
    if snap and os.path.isfile(snap):
        with open(snap, encoding='utf-8') as f:
            for r in csv.DictReader(f):
                if 'Exchange Traded' in (r.get('Industry') or ''):
                    continue
                try:
                    mc = float((r.get('Market Cap') or '0').replace(',', '') or 0)
                except ValueError:
                    mc = 0
                out[r['Ticker']] = mc
    d = load(os.path.join(hub, 'core', 'data', 'companies', 'us_profile.json'))
    if d:
        ix = {c: i for i, c in enumerate(d['cols'])}
        for r in d['rows']:
            t = r[ix['t']]
            if r[ix['etf']]:
                out.pop(t, None)
                continue
            out.setdefault(t, r[ix['mcap']] or 0)
    return out


def norm(t):
    return str(t or '').strip().upper().replace('.', '-')


# ---------- 필요 목록 ----------
def latest(dirpath):
    fs = sorted(f for f in os.listdir(dirpath) if f.endswith('.json')) if os.path.isdir(dirpath) else []
    return load(os.path.join(dirpath, fs[-1])) if fs else None


def strs(v):
    """대안·경로 칸의 in/holdings에서 티커 글자만(문자열·{ticker|t} 꼴)."""
    out = []
    if isinstance(v, str):
        out.append(v)
    elif isinstance(v, list):
        for x in v:
            out += strs(x)
    elif isinstance(v, dict):
        for k in ('ticker', 't'):
            if isinstance(v.get(k), str):
                out.append(v[k])
        if not any(k in v for k in ('ticker', 't')):
            out += [k for k in v.keys() if US_T.match(norm(k))]
    return out


def gather(ledger, stocks):
    why = {}

    def add(t, w):
        t = norm(t)
        if US_T.match(t) and t in stocks:
            why.setdefault(t, set()).add(w)

    h = load(os.path.join(ledger, 'wealth', 'db', 'holdings.json'), {}) or {}
    for acc in (h.get('accounts') or {}).values():
        for x in acc.get('holdings') or []:
            add(x.get('ticker'), 'hold')
    jd = os.path.join(ledger, 'wealth', 'judgments')
    for acc in sorted(os.listdir(jd)) if os.path.isdir(jd) else []:
        j = latest(os.path.join(jd, acc)) or {}
        for k in ('alternatives', 'paths'):
            for x in j.get(k) or []:
                if isinstance(x, dict):
                    for t in strs(x.get('in')):
                        add(t, 'rec')
        for x in j.get('model_ports') or []:
            if isinstance(x, dict):
                for t in strs(x.get('holdings')):
                    add(t, 'rec')
    qd = os.path.join(ledger, 'wealth', 'qa')
    lim = (now() - dt.timedelta(days=30)).isoformat()
    for f in sorted(os.listdir(qd)) if os.path.isdir(qd) else []:
        q = load(os.path.join(qd, f)) or {}
        if str(q.get('at') or '') < lim[:10]:
            continue
        for w in WORD.findall(q.get('q') or ''):
            add(w, 'ask')
        a = q.get('answer') or {}
        for x in a.get('alternatives') or []:
            if isinstance(x, dict):
                add(x.get('ticker'), 'rec')
    return why


def tiers(site):
    top = load(os.path.join(site, 'data', 'top100.json'), {}) or {}
    rows = sorted(top.get('rows') or [], key=lambda r: -(r.get('mc') or 0))
    tier = {norm(r['t']): ('top100', i + 1) for i, r in enumerate(rows)}
    for r in (load(os.path.join(site, 'data', 'ext150.json'), {}) or {}).get('rows') or []:
        tier.setdefault(norm(r['t']), ('ext150', r.get('rank')))
    reps = load(os.path.join(site, 'data', 'reports.json'), {}) or {}
    have = {norm(t) for t in reps} | {norm(f[:-5]) for f in os.listdir(os.path.join(site, 'data'))
                                     if f.endswith('.json') and f[:-5].isupper()} if os.path.isdir(os.path.join(site, 'data')) else set()
    # 같은 회사 다른 주식(GOOG→GOOGL, BRK-B→BRK-A)
    alias = {'GOOG': 'GOOGL', 'BRK-B': 'BRK-A'}
    return tier, have, alias


def build(ledger, site, snap, hub=HUB):
    stocks = stock_set(snap, hub)
    why = gather(ledger, stocks)
    tier, have, alias = tiers(site)
    items = []
    for t in sorted(why):
        k = alias.get(t, t)
        tr, rk = tier.get(k, ('out', None))
        priv = os.path.isfile(os.path.join(ledger, 'wealth', 'co', k + '.json'))
        rep = k in have if tr != 'out' else priv
        link = (T100 + k.lower()) if tr != 'out' else ('co:' + k if priv else '')
        items.append({'t': t, 'why': sorted(why[t]), 'tier': tr, 'rank': rk, 'rep': rep, 'link': link})
    return {'at': now().isoformat(timespec='minutes'), 'rule': '보유 개별 기업 + 살아 있는 추천 + 30일 안 물어본 기업 · tier = TOP100 표 / 101~150 확장 / 150위 밖',
            'n': len(items), 'items': items}


# ---------- 자동 일감 ----------
def kick(ledger, need, inbox, mx=3, dry=False):
    kp = os.path.join(ledger, 'wealth', 'co', 'kicked.json')
    done = load(kp, {}) or {}
    today = now().strftime('%Y-%m-%d')
    used = sum(1 for v in done.values() if str(v).startswith(today))
    out = []
    for x in need.get('items') or []:
        if used >= mx:
            break
        if x['rep'] or x['t'] in done:
            continue
        if x['tier'] == 'out' and 'hold' not in x['why']:
            continue   # 150위 밖 추천·질문은 보고서를 만들지 않음(추천 풀 밖 — JUDGE.md 13절)
        n = now()
        if x['tier'] != 'out':
            fn = os.path.join(inbox, f"{n:%Y%m%d-%H%M}-TOP100-{x['t']}-새보고서.md")
            body = (f"# TOP100 {x['t']} 새 보고서 — 서버 wealth-co-need 자동 일감\n- 보낸 곳: hq(서버 wealth-co-need, 토큰 0)\n- 받는 곳: b\n"
                    f"- 할 때: 바로\n- 급함: 다음 정기\n- 실행: API (SEC·Finviz가 필요해 B 클라우드는 못 닿음 — CHANNEL 2절)\n- 모델: judge\n"
                    f"- 상한: 웹 검색 10회 · B 사용량 약 5% 안\n- 결과 둘 곳: top100-work·top100 커밋 + hq 결과 편지\n"
                    f"- 감지: 시가총액 {x['rank']}위({'TOP100 표' if x['tier'] == 'top100' else '101~150 확장'}) · 분석 보고서 없음\n"
                    f"- 할 일: top100-work `doc/작업지침서.md` 5절(새 기업 묶음 만들기)·`doc/실적갱신_절차.md`와 같은 절차·같은 칸으로 {x['t']} 보고서를 새로 "
                    f"(out/{x['t']}.json → top100 data/{x['t']}.json·reports.json). 이미 있으면 '이미 있음' 한 줄로 끝.\n")
        else:
            rid = hashlib.sha1((x['t'] + today).encode()).hexdigest()[:8]
            req = os.path.join(ledger, 'wealth', 'co', 'req', rid + '.json')
            if not dry:
                write(req, {'id': rid, 't': x['t'], 'at': n.isoformat(timespec='minutes'), 'why': x['why'],
                            'out': f'wealth/co/{x["t"]}.json', 'how': 'top100-work 작업지침서 5절과 같은 절차·같은 칸(보고서 JSON 꼴 그대로)'})
            fn = os.path.join(inbox, f"{n:%Y%m%d-%H%M}-자산관리사-비공개보고서-{rid}.md")
            body = (f"# 자산관리사 비공개 기업 보고서 1건 — 서버 wealth-co-need 자동 일감\n- 보낸 곳: hq(서버 wealth-co-need, 토큰 0)\n- 받는 곳: b\n"
                    f"- 할 때: 바로\n- 급함: 다음 정기\n- 실행: API (SEC·Finviz가 필요해 B 클라우드는 못 닿음)\n- 모델: judge\n"
                    f"- 상한: 웹 검색 10회 · B 사용량 약 5% 안\n- 결과 둘 곳: 비공개 장부 seoks-ledger(요청 파일의 out) — 공개 저장소엔 티커·내용 0\n"
                    f"- 할 일: 비공개 장부 `wealth/co/req/{rid}.json`을 읽고, 그 기업 보고서를 TOP100 보고서와 같은 절차·같은 칸으로 만들어 그 파일의 `out`에. "
                    f"결과 편지·커밋 메시지에도 기업 이름을 쓰지 않는다(id만).\n")
        if not dry:
            os.makedirs(inbox, exist_ok=True)
            with open(fn, 'w', encoding='utf-8') as f:
                f.write(body)
            done[x['t']] = n.isoformat(timespec='minutes')
        used += 1
        out.append(fn)
    if not dry:
        write(kp, done)
    return out


def selftest():
    import tempfile
    d = tempfile.mkdtemp()
    L, S = os.path.join(d, 'L'), os.path.join(d, 'S')
    write(os.path.join(L, 'wealth', 'db', 'holdings.json'), {'accounts': {'a1': {'holdings': [
        {'ticker': 'AAA'}, {'ticker': 'BBB'}, {'ticker': 'ZZZ'}, {'ticker': 'QQQ'}, {'ticker': '005930'}]}}})
    write(os.path.join(L, 'wealth', 'judgments', 'all', '20261211-0900.json'), {'alternatives': [{'in': ['CCC', 'YYY']}]})
    write(os.path.join(S, 'data', 'top100.json'), {'rows': [{'t': 'AAA', 'mc': 3}, {'t': 'CCC', 'mc': 2}]})
    write(os.path.join(S, 'data', 'ext150.json'), {'rows': [{'t': 'BBB', 'rank': 101}]})
    write(os.path.join(S, 'data', 'reports.json'), {'AAA': {}})
    snap = os.path.join(d, 's.csv')
    with open(snap, 'w') as f:
        f.write('Ticker,Industry,Market Cap\nAAA,X,3\nBBB,X,1\nCCC,X,2\nZZZ,X,0.1\nYYY,X,0.2\n')
    need = build(L, S, snap, hub=d)
    m = {x['t']: x for x in need['items']}
    assert set(m) == {'AAA', 'BBB', 'CCC', 'ZZZ', 'YYY'}, m          # QQQ(스냅샷에 없음=ETF)·005930 빠짐
    assert m['AAA']['rep'] and m['AAA']['link'].endswith('#co-aaa')
    assert m['BBB']['tier'] == 'ext150' and not m['BBB']['rep']
    assert m['ZZZ']['tier'] == 'out' and m['ZZZ']['link'] == ''
    ib = os.path.join(d, 'inbox')
    fs = kick(L, need, ib, mx=3)
    names = sorted(os.path.basename(f) for f in fs)
    assert len(fs) == 3, names                                          # BBB·CCC·ZZZ(보유) — YYY(150위 밖 추천)는 안 만듦
    assert sum('비공개보고서' in n for n in names) == 1 and not any('ZZZ' in n or 'YYY' in n for n in names), names
    priv = [f for f in fs if '비공개' in f][0]
    assert 'ZZZ' not in open(priv, encoding='utf-8').read()
    assert kick(L, need, ib, mx=3) == []                                # 한 번만
    print('selftest ok')


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd == 'selftest':
        return selftest()
    ledger = arg('--ledger', '.')
    site = arg('--site', '')
    snap = arg('--snap') or os.path.join(ledger, 'snap', 'finviz', 'screener.csv')
    np_ = os.path.join(ledger, 'wealth', 'co', 'need.json')
    if cmd in ('need', 'run'):
        need = build(ledger, site, snap)
        old = load(np_, {}) or {}
        if old.get('items') != need['items']:
            write(np_, need)
        data = arg('--data')
        if data and os.path.isdir(data):
            write(os.path.join(data, 'wealth', 'co_links.json'), {'at': need['at'], 'items': [
                {k: x[k] for k in ('t', 'tier', 'rank', 'rep', 'link')} for x in need['items']]})
        c = {}
        for x in need['items']:
            c[x['tier']] = c.get(x['tier'], 0) + 1
        print('필요 목록', need['n'], '곳 ·', c, '· 보고서 없음', sum(1 for x in need['items'] if not x['rep']))
    if cmd in ('kick', 'run'):
        need = load(np_, {}) or {}
        fs = kick(ledger, need, arg('--inbox', os.path.join(HUB, 'core', 'b', 'inbox')), int(arg('--max', '3')), dry='--dry' in sys.argv)
        print('새 보고서 일감', len(fs), '장')
    if cmd not in ('need', 'kick', 'run'):
        print(__doc__)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
