#!/usr/bin/env python3
"""1주에 한 번, 시험용 정보를 흘려 끝까지 닿는지 본다(석스님 12/24 "1주에 한번씩 체크하자.. 문제 있으면 알아서 고칠 수 있게").

  drill.py run [--ledger L] [--fix]      시험과 실제 자료 점검. 결과는 drill.json(최근 것)과 drill.jsonl(한 줄씩)

① 시험: 앱 파일을 임시 자리에 베껴 앱마다 답이나 사실 하나를 다른 값으로 바꾸고, 지어낸 실적·매크로·종가를 넣는다. 그대로 모으고 읽혀서
   앱 열다섯 곳의 바뀐 말이 게시판과 읽는 앱 네 곳에 모두 나타나는지 본다. 진짜 파일과 화면, 받은 기록은 건드리지 않는다.
② 실제: 지난 이레의 사실이 앱마다 몇 시간 만에 들어갔는지, 같은 회사의 종가가 앱마다 같은지, 묵거나 못 읽은 원천이 있는지 본다.
③ 고치기(--fix, 서버에서만): 자료를 모으는 작업만 다시 줄 세운다(FIX). 앱의 답을 만드는 작업, 매수·매도 규칙, 앱 코드는 건드리지 않는다.
   다시 돌려도 이어지거나 여기서 못 고치는 것은 금융 편지함에 무엇이 막혔는지 적는다."""
import argparse
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import board as B  # noqa: E402
import facts as F  # noqa: E402
import givers as G  # noqa: E402

T, MARK = 'ZTEST', '시험용정보731'          # 세상에 없는 티커와 글
FIX = {'calendar': 'fh-earnings', 'finnhub': 'fh-earnings', 'macro': 'share-facts', 'fed': 'share-facts', 'close': 'prices-daily', 'press': 'share-facts', 'board': 'share-board', 'facts': 'share-facts'}
NEED = ['core/share', 'core/calendar.json', 'core/data/earnings_season.json', 'core/data/earnings_cal.json', 'core/data/earnings_cal_ahead.json', 'core/series/event_odds.json', 'radar/latest.json', 'chart/data/index.json', 'ta/data/index.json',
        'fund', 'pb/board.json', 'core/etf/board.json', 'core/seokonomy/next', 'core/seokonomy/issues', 'regime/verdict.json', 'core/stance/current.json', 'core/criteria/state.json', 'core/future/map.json']


def edit(root, path, change):
    p = os.path.join(root, path)
    d = json.load(open(p, encoding='utf-8'))
    got = change(d)
    json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False)
    return got


# 앱마다 자기 파일에서 말 하나를 바꾼다 → (무엇에 대한 것, 게시판에 나타나야 할 글)
def _chart(d):
    r = d['list'][0]
    r['v'], r['p'] = '매도', MARK
    return r['t'], MARK


def _ta(d):
    c = {k: i for i, k in enumerate(d['cols'])}
    r = d['rows'][0]
    was = r[c['state']]
    r[c['state']] = 'avoid' if was != 'avoid' else 'buy'
    return r[c['t']], '팔 때' if was != 'avoid' else '사도 됨'


def _label(d):
    r = next(r for r in d['rows'] if r.get('entry') in G.ENTRY)
    r['label'] = MARK
    return r['ticker'], MARK


def _pb(d):
    r = d['rows'][0]
    r['buy']['a'], r['buy']['why'] = 'avoid' if r['buy']['a'] != 'avoid' else 'wait', [MARK]
    return r['t'], MARK


def _radar(d):
    r = json.loads(json.dumps(d['items'][0]))
    r.update(t=T, call_date=d['built'][:10], fq='FY2099Q1', changed=[{'kind': 'up', 'text': MARK}], numbers={}, guide=[])
    d['items'].append(r)
    return T, MARK


def _etf(d):
    d['common'].append([T, T, 7, 0])
    return T, '7개가 담음'


def _seok(d):
    d['cards'][0]['state'] = MARK
    return f"업종:{d['cards'][0]['sub_ko']}", MARK


def _top(k):
    def f(d):
        d[k] = MARK
        return G.MARKET, MARK
    return f


def _criteria(d):
    d['v2']['축'][next(iter(d['v2']['축']))]['단계'] = MARK
    return G.MARKET, MARK


def _future(d):
    d['pieces'][0]['verdict'] = MARK
    return f"변화:{d['pieces'][0]['name']}", MARK


def _brief(d):
    d['front']['hot'][0]['title'] = MARK
    return next(h['lead'] for h in d['front']['hot'] if h['title'] == MARK), MARK


def _wind(d):
    d['snap']['wind']['w'] = 3
    return G.MARKET, '100점 만점에 3점'


def _last(root, folder):
    return os.path.join(folder, sorted(f for f in os.listdir(os.path.join(root, folder)) if f.startswith('20') and f.endswith('.json'))[-1])


def _guru(d):
    b = next(s for s in d if s.get('sec') == 'brief')
    b['cards'].setdefault('inflow', []).insert(0, {'k': T, 'nb': 731, 'ns': 0})
    return T, '산 곳 731'


def _top100(d):
    r = d['rows'][0]
    r['ins30'] = {'buy_n': 1, 'buyers': 731}
    return r['t'], '내부자 731명'


def _research(d):
    d[0]['t'] = MARK
    return G.MARKET, MARK


def changes(root):
    ed = os.path.relpath(next(f for f in sorted((os.path.join(root, 'core/brief/editions', x) for x in os.listdir(os.path.join(root, 'core/brief/editions'))), reverse=True) if G.load(f) == G.edition(root)), root)
    return {'chart': ('chart/data/index.json', _chart), 'ta': ('ta/data/index.json', _ta), 'fund': ('fund/list.json', _label), 'pb': ('pb/board.json', _pb), 'radar': ('radar/latest.json', _radar), 'etf': ('core/etf/board.json', _etf),
            'seokonomy': (_last(root, 'core/seokonomy/next'), _seok), 'regime': ('regime/verdict.json', _top('label')), 'stance': ('core/stance/current.json', _top('phase')), 'criteria': ('core/criteria/state.json', _criteria),
            'future': ('core/future/map.json', _future), 'brief': (ed, _brief), 'wind': (ed, _wind)}


def inject(root, now):
    """지어낸 사실 셋. 실적은 진짜 길(실적표)로, 매크로와 종가는 원천 답만 바꿔 넣는다"""
    day = F.when(now).astimezone(F.NY).date().isoformat()

    def earn(d):
        row = dict.fromkeys(d['cols'])
        row.update(symbol=T, date=day, hour='amc', epsActual=7.31, epsEstimate=7.0, revenueActual=731e6, revenueEstimate=7e8, quarter=1, year=2099)
        d['rows'].append([row[c] for c in d['cols']])
    edit(root, 'core/data/earnings_cal.json', earn)
    ref = '2098-01'
    edit(root, 'core/share/macro_days.json', lambda d: [d[k]['days'].update({ref: day}) for k in F.MACRO] and [d[k].update(time='00:01') for k in F.MACRO])
    # 달마다 1%씩 오르는 지어낸 값: 전월보다 1%, 일자리 증가 폭은 0이 아님
    ask = lambda sid, start: {F.back(ref, 15 - k): 100 * 1.01 ** k for k in range(16)}  # noqa: E731
    path = os.path.join(root, 'core/share/facts.json')
    F.collect(root, None, now, server=False)
    d = F.load(path)
    m, _ = F.macro(root, {}, now, ask, lambda x: {'lo': 7.25, 'hi': 7.5})
    days = [(dt.date.fromisoformat(day) - dt.timedelta(days=299 - i)).isoformat() for i in range(300)]
    c, _ = F.closes({}, now, {k: [(x, 7000 + i) for i, x in enumerate(days)] for k in F.INDEX})
    d['facts'] = [f for f in d['facts'] if f['kind'] == 'earn'] + [f for f in m.values() if f.get('ref') == ref] + list(c.values())
    for f in d['facts']:
        f['in_at'] = f.get('in_at') or now
    F.write(path, d)
    return {f'earn:{T}:2099Q1': '7.3억 달러', f'macro:cpi:{ref}': '전월보다 1%', f'macro:pce:{ref}': '전월보다 1%', f'macro:jobs:{ref}': '고용: 일자리', f'macro:fomc:{ref}': '7.25~7.5%', f'close:SPX:{day}': '종가 7,299'}


def sh(root, *a):
    r = subprocess.run([sys.executable, os.path.join(root, 'core/share/board.py'), *a], capture_output=True, text=True, timeout=300)
    return r.returncode, r.stdout + r.stderr[-600:]


def practice(hub, extra, now):
    """시험용 정보가 닿지 않은 곳 [{app, why}], 시험한 자리 수"""
    lost, n = [], 0
    with tempfile.TemporaryDirectory() as tmp:
        root, led = os.path.join(tmp, 'hub'), os.path.join(tmp, 'ledger')
        for p in NEED:
            src, dst = os.path.join(hub, p), os.path.join(root, p)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            if os.path.isdir(src):
                shutil.copytree(src, dst, ignore=shutil.ignore_patterns('band', 'record', 'tests', '__pycache__', 'extra', 'engine'))
            elif os.path.exists(src):
                shutil.copy(src, dst)
        os.makedirs(os.path.join(root, 'core/brief/editions'))
        for f in sorted(os.listdir(os.path.join(hub, 'core/brief/editions')))[-10:]:
            if f.endswith('.json'):
                shutil.copy(os.path.join(hub, 'core/brief/editions', f), os.path.join(root, 'core/brief/editions', f))
        want = {}
        for app, (path, change) in changes(root).items():
            try:
                want[app] = edit(root, path, change)
            except (OSError, ValueError, KeyError, IndexError, TypeError, StopIteration) as e:
                lost.append({'app': app, 'why': f'시험용 정보를 넣지 못함({type(e).__name__}). 앱 파일의 모양이 바뀌었는지 봐야 함'})
        args = []
        for app, path, change in (('guru', 'data/stats.json', _guru), ('top100', 'data/top100.json', _top100)):
            if extra.get(app) and os.path.exists(os.path.join(extra[app], path)):
                to = os.path.join(tmp, app)
                os.makedirs(os.path.join(to, 'data'))
                shutil.copy(os.path.join(extra[app], path), os.path.join(to, path))
                want[app] = edit(to, path, change)
                args += [f'--{app}', to]
        os.makedirs(os.path.join(led, 'wealth'))
        real = extra.get('ledger')
        if real and os.path.exists(os.path.join(real, 'research/www/sheets/index.json')):
            os.makedirs(os.path.join(led, 'research/www/sheets'))
            shutil.copy(os.path.join(real, 'research/www/sheets/index.json'), os.path.join(led, 'research/www/sheets/index.json'))
            want['research'] = edit(led, 'research/www/sheets/index.json', _research)
        facts = inject(root, now)
        for a in (['build', *args], ['build', '--ledger', led]):
            code, text = sh(root, *a, '--now', now)
            if code:
                return [{'app': 'board', 'why': f'모으기가 멈춤: {text[-200:]}'}], 1
        priv = {'research'}
        for app, (on, say) in want.items():
            n += 1
            code, text = sh(root, 'look', on, '--now', now, *(['--ledger', led] if app in priv else []))
            name = G.GIVERS[app]['name']
            if code or not any(x.startswith(f'- {name}:') for x in text.split('\n')) or say not in text:
                lost.append({'app': app, 'why': f'{name}에 넣은 시험용 정보가 게시판에 나타나지 않음'})
        for app in G.READERS:
            of = os.path.join(tmp, '2098-01-02.json')
            json.dump({'at': now}, open(of, 'w'))
            code, text = sh(root, 'read', app, '--of', of, '--now', now, '--on', T, '--ledger', led)     # 공개 앱에도 장부를 줘 보고, 비공개 쪽지가 새지 않는지 본다
            name = (G.GIVERS.get(app) or G.TAKERS[app])['name']
            gone = [i for i, say in facts.items() if say not in text]
            n += len(facts) + 1
            if code or gone:
                lost.append({'app': app, 'why': f"{name}이(가) 읽는 글에 {'시험용 사실이 빠짐: ' + ', '.join(gone) if not code else '문제: ' + text[-200:]}"})
            if MARK not in text:
                lost.append({'app': app, 'why': f'{name}이(가) 읽는 글에 다른 앱의 시험용 의견이 하나도 없음'})
            if app not in G.TAKERS and '글로벌 리서치' in text:
                lost.append({'app': app, 'why': f'비공개 글로벌 리서치가 공개 글을 쓰는 {name}에게 보임'})
    return lost, n


# ── 실제 자료 ──
def real(hub, now):
    bad, d = [], F.load(hub, 'core/share/facts.json') or {'facts': [], 'feeds': {}}
    bad += F.problems(d, now) if d['facts'] else F.problems(None, now)
    lag = {}
    for f in d['facts']:
        if f['state'] == F.ACTUAL and not f.get('first') and F.when(now) - F.when(f['known_at']) <= dt.timedelta(days=7):
            for a, at in (f.get('got') or {}).items():
                lag.setdefault(f['kind'], {}).setdefault(a, []).append(max(0, (F.when(at) - F.when(f['known_at'])).total_seconds() / 3600))
            if f['kind'] == 'macro':
                lag.setdefault('발표→사실 파일', {}).setdefault(f['on'], []).append((F.when(f['known_at']) - F.when(f['at'])).total_seconds() / 3600)
    lag = {k: {a: round(sorted(v)[len(v) // 2], 1) for a, v in x.items()} for k, x in lag.items()}
    px = {}
    c, t, w = F.load(hub, 'chart/data/index.json') or {}, F.load(hub, 'ta/data/index.json') or {}, F.load(hub, 'fund/list.json') or {}
    if c:
        px['chart'] = (c['asof'], {r['t']: r.get('pr') for r in c['list']})
    if t:
        i = {k: n for n, k in enumerate(t['cols'])}
        px['ta'] = (t['asof'], {r[i['t']]: r[i['close']] for r in t['rows']})
    if w:
        px['fund'] = (F.when(w['data_as_of']).astimezone(F.NY).date().isoformat(), {r['ticker']: r.get('price') for r in w['rows']})
    n, off = 0, []
    for a in px:
        for b in px:
            if a < b and px[a][0] == px[b][0]:
                for s, x in px[a][1].items():
                    y = px[b][1].get(s)
                    if x and y:
                        n += 1
                        if abs(x / y - 1) > .002:
                            off.append(f'{s} {G.GIVERS[a]["name"]} {x} · {G.GIVERS[b]["name"]} {y}')
    if off:
        bad.append({'kind': '종가 어긋남', 'app': 'close', 'why': f'같은 날 종가가 앱마다 다른 곳 {len(off)}개: ' + ', '.join(off[:5])})
    st = F.load(hub, 'core/share/status.json') or {}
    bad += [x for x in st.get('bad') or [] if x['app'] != 'facts']
    # 발표 일정이 바뀌었는가(서버 지표 장부의 FRED 일정과 견준다)
    cal = ((F.load(os.environ.get('RUNNER_ROOT') or '/없음', 'data/calendar/upcoming.json') or {}).get('items')) or []
    names = {'CPI': 'CPI', '고용보고서': '고용', '개인소득·PCE': 'PCE'}
    have = {(names[x['title']], x['date']) for x in cal if x.get('src') == 'fred' and x.get('title') in names}
    if have:
        end = F.iso(F.when(now) + dt.timedelta(days=28))
        for f in d['facts']:
            if f['kind'] == 'macro' and f['on'] in names.values() and f['state'] == F.WAIT and now[:10] < f['day'] <= end[:10] and (f['on'], f['day']) not in have:
                bad.append({'kind': '일정 어긋남', 'app': 'macro_days', 'why': f"{f['ref']} {f['on']} 발표일이 {f['day']}로 적혀 있으나 FRED 일정에 없음. 원천에서 확인해 macro_days.json을 고쳐야 함"})
    left = sum(f['kind'] == 'macro' and f['state'] == F.WAIT for f in d['facts'])
    if d['facts'] and not left:
        bad.append({'kind': '일정 끝남', 'app': 'macro_days', 'why': '앞으로의 매크로 발표 일정이 없음. macro_days.json에 다음 해 일정을 더해야 함'})
    return bad, {'lag': lag, 'closes': n, 'off': len(off), 'differs': [f['id'] for f in d['facts'] if f.get('differs') and F.gap(f['day'], now) <= 30]}


def repair(bad):
    """자료를 모으는 작업만 다시 줄 세운다. 서버가 아니면 아무것도 하지 않는다"""
    q, done = os.path.join(os.environ.get('RUNNER_ROOT') or '/없음', 'state/queue'), []
    if not os.path.isdir(os.path.dirname(q)):
        return done
    for x in bad:
        job = FIX.get(x.get('product') if x['app'] == 'facts' and x.get('product') in FIX else x['app'])
        if job and job not in done:
            os.makedirs(q, exist_ok=True)
            open(os.path.join(q, job), 'w').write(dt.datetime.now(F.KST).isoformat())
            done.append(job)
    return done


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('do', choices=['run'])
    for k in ('hub', 'ledger', 'guru', 'top100', 'now'):
        a.add_argument(f'--{k}')
    a.add_argument('--fix', action='store_true')
    x = a.parse_args()
    hub, now = x.hub or HUB, x.now or dt.datetime.now(F.KST).isoformat(timespec='seconds')
    lost, n = practice(hub, vars(x), now)
    bad, seen = real(hub, now)
    before = (F.load(hub, 'core/share/drill.json') or {}).get('bad') or []
    fixed = repair(bad) if x.fix else []
    d = {'made': now, 'ok': not lost and not bad, 'tried': n, 'lost': lost, 'bad': bad, 'queued': fixed, 'cleared': [b['why'] for b in before if b['why'] not in {y['why'] for y in bad}], **seen}
    B.write(os.path.join(hub, 'core/share/drill.json'), d)
    B.add(os.path.join(hub, 'core/share/drill.jsonl'), {'at': now, 'tried': n, 'lost': len(lost), 'bad': len(bad), 'queued': fixed, 'lag': seen['lag']})
    stuck = lost + [b for b in bad if not fixed or b['why'] in {y['why'] for y in before}]
    if x.fix and stuck:
        box = os.path.join(hub, 'core/signal/finance/inbox')
        os.makedirs(box, exist_ok=True)
        with open(os.path.join(box, f"{now[:16].replace('-', '').replace('T', '-').replace(':', '')}-share-주간점검.md"), 'w', encoding='utf-8') as f:
            f.write(f'# 정보 연동 주간 점검: 스스로 못 고친 것 {len(stuck)}개\n- 보낸 곳: 서버 core/share/drill.py\n- 받는 곳: finance\n- 급함: 다음 정기\n- 종류: 점검\n\n' + ''.join(f"- {b['why']}\n" for b in stuck) + (f"\n다시 줄 세운 작업: {', '.join(fixed)}\n" if fixed else '') + '\n고치는 법은 core/share/README.md 「끊겼을 때」.\n')
    print(f"시험 {n}자리 가운데 {len(lost)}자리 안 닿음 · 실제 문제 {len(bad)}개" + ''.join(f"\n- {b['why']}" for b in lost + bad) + (f"\n다시 줄 세움: {', '.join(fixed)}" if fixed else ''))


if __name__ == '__main__':
    main()
