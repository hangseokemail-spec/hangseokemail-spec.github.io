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

T, MARK = 'ZTEST', '시험용정보731'          # 세상에 없는 티커와 글. MARK는 앱마다 다르게 바꿔 넣는다
# 고장 종류와 원천이 여기 적힌 것과 꼭 맞을 때만 다시 줄 세운다. 나머지(값 충돌, 형식 변경, 일정, 앱의 답)는 사람이나 담당 AI에게 알린다
FIX = {('사실 원천', 'calendar'): 'fh-earnings', ('사실 원천', 'finnhub'): 'fh-earnings', ('사실 원천', 'macro'): 'share-facts', ('사실 원천', 'fed'): 'share-facts', ('사실 원천', 'close'): 'prices-daily', ('게시판', ''): 'share-board', ('사실 늦음', 'macro'): 'share-facts', ('사실 늦음', 'earn'): 'fh-earnings'}
NEED = ['core/share', 'core/calendar.json', 'core/data/earnings_season.json', 'core/data/earnings_cal.json', 'core/data/earnings_cal_ahead.json', 'core/series/event_odds.json', 'radar/latest.json', 'chart/data/index.json', 'ta/data/index.json',
        'fund', 'pb/board.json', 'core/etf/board.json', 'core/seokonomy/next', 'core/seokonomy/issues', 'regime/verdict.json', 'core/stance/current.json', 'core/criteria/state.json', 'core/future/map.json']


def edit(root, path, change, app=''):
    global MARK
    MARK = f'시험용정보731{app}끝'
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
    # 달마다 일정하게 오르는 지어낸 값. 지표마다 오르는 폭이 달라 하나가 빠지면 다른 것에 가려지지 않는다
    up = {s: 1.01 + .001 * i for i, s in enumerate(s for v in F.SERIES.values() for s in v)}
    ask = lambda sid, start: {F.back(ref, 15 - k): 100 * up[sid] ** k for k in range(16)}  # noqa: E731
    path = os.path.join(root, 'core/share/facts.json')
    F.collect(root, None, now, server=False)
    d = F.load(path)
    m, _ = F.macro(root, {}, now, ask, lambda x: {'lo': 7.25, 'hi': 7.5})
    days = [(dt.date.fromisoformat(day) - dt.timedelta(days=299 - i)).isoformat() for i in range(300)]
    c, _ = F.closes({}, now, {k: [(x, 7000 + 1000 * j + i) for i, x in enumerate(days)] for j, k in enumerate(F.INDEX)})
    d['facts'] = [f for f in d['facts'] if f['kind'] == 'earn'] + [f for f in m.values() if f.get('ref') == ref] + list(c.values())
    for f in d['facts']:
        f.pop('first', None)
    d['seq'] = F.number({'facts': [], 'seq': 5000}, {f['id']: f for f in d['facts']}, now)
    F.write(path, d)
    want = [f'earn:{T}:2099Q1', *(f'macro:{k}:{ref}' for k in F.MACRO), *(f'close:{k}:{day}' for k in F.INDEX)]
    at = {f['id']: f for f in d['facts']}
    return {i: F.words(at[i]) if i in at else i for i in want}


def name(app):
    return (G.GIVERS.get(app) or G.TAKERS[app])['name']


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
                shutil.copytree(src, dst, ignore=shutil.ignore_patterns('seen', 'band', 'record', 'tests', '__pycache__', 'extra', 'engine'))
            elif os.path.exists(src):
                shutil.copy(src, dst)
        os.makedirs(os.path.join(root, 'core/brief/editions'))
        for f in sorted(os.listdir(os.path.join(hub, 'core/brief/editions')))[-10:]:
            if f.endswith('.json'):
                shutil.copy(os.path.join(hub, 'core/brief/editions', f), os.path.join(root, 'core/brief/editions', f))
        want = {}
        for app, (path, change) in changes(root).items():
            try:
                want[app] = edit(root, path, change, app)
            except (OSError, ValueError, KeyError, IndexError, TypeError, StopIteration) as e:
                lost.append({'app': app, 'why': f'시험용 정보를 넣지 못함({type(e).__name__}). 앱 파일의 모양이 바뀌었는지 봐야 함'})
        args = []
        for app, path, change in (('guru', 'data/stats.json', _guru), ('top100', 'data/top100.json', _top100)):
            if extra.get(app) and os.path.exists(os.path.join(extra[app], path)):
                to = os.path.join(tmp, app)
                os.makedirs(os.path.join(to, 'data'))
                shutil.copy(os.path.join(extra[app], path), os.path.join(to, path))
                want[app] = edit(to, path, change, app)
                args += [f'--{app}', to]
        os.makedirs(os.path.join(led, 'wealth'))
        real = extra.get('ledger')
        if real and os.path.exists(os.path.join(real, 'research/www/sheets/index.json')):
            os.makedirs(os.path.join(led, 'research/www/sheets'))
            shutil.copy(os.path.join(real, 'research/www/sheets/index.json'), os.path.join(led, 'research/www/sheets/index.json'))
            want['research'] = edit(led, 'research/www/sheets/index.json', _research, 'research')
        facts = inject(root, now)
        none = sorted(set(G.GIVERS) - set(want) - {x['app'] for x in lost})      # 자료를 주지 않아 시험하지 못한 앱. 서버에서는 하나도 없어야 한다
        for a in (['build', *args], ['build', '--ledger', led]):
            code, text = sh(root, *a, '--now', now)
            if code:
                return [{'app': 'board', 'why': f'모으기가 멈춤: {text[-200:]}'}], 1, none
        for app, (on, say) in want.items():
            n += 1
            code, text = sh(root, 'look', on, '--now', now, *(['--ledger', led] if G.GIVERS[app].get('private') else []))
            if code or not any(x.startswith(f'- {name(app)}:') for x in text.split('\n')) or say not in text:
                lost.append({'app': app, 'why': f'{name(app)}에 넣은 시험용 정보가 게시판에 나타나지 않음'})
        on = list(dict.fromkeys([T] + [x for x, _ in want.values() if x != G.MARKET]))
        for app in G.READERS:
            of = os.path.join(tmp, '2098-01-02.json')
            json.dump({'at': now}, open(of, 'w'))
            if app != 'brief':                                      # 브리프는 처음 읽는 앱으로, 나머지는 이미 5000번까지 받은 앱으로 시험한다
                B.add(os.path.join(led if app in G.TAKERS else os.path.join(root, 'core'), 'share/seen', f'{app}.jsonl'), {'at': F.iso(F.when(now) - dt.timedelta(days=1)), 'of': {}, 'facts': [], 'upto': 5000})
            code, text = sh(root, 'read', app, '--of', of, '--now', now, '--on', *on, '--ledger', led)     # 공개 앱에도 장부를 줘 보고, 비공개 쪽지가 새지 않는지 본다
            log = B.rows(os.path.join(led if app in G.TAKERS else os.path.join(root, 'core'), 'share/seen', f'{app}.jsonl'))
            got = set((log or [{}])[-1].get('facts') or [])
            gone = [i for i, say in facts.items() if say not in text or i not in got]
            due = [a for a in want if a != app and (app in G.TAKERS or not G.GIVERS[a].get('private'))]
            miss = [name(a) for a in due if want[a][1] not in text]
            n += len(facts) + len(due)
            if code or gone:
                lost.append({'app': app, 'why': f"{name(app)}이(가) 읽는 글에 {'시험용 사실이 빠짐: ' + ', '.join(gone) if not code else '문제: ' + text[-200:]}"})
            elif miss:
                lost.append({'app': app, 'why': f"{name(app)}이(가) 읽는 글에 다른 앱의 시험용 의견이 빠짐: {', '.join(miss)}"})
            if app not in G.TAKERS and '글로벌 리서치' in text:
                lost.append({'app': app, 'why': f'비공개 글로벌 리서치가 공개 글을 쓰는 {name(app)}에게 보임'})
            code, text = sh(root, 'read', app, '--of', of, '--now', now, '--ledger', led)
            n += 1
            if code or any(say in text for i, say in facts.items() if not i.startswith('close:')):
                lost.append({'app': app, 'why': f'{name(app)}이(가) 이미 받은 사실을 또 받음'})
    return lost, n, none


# ── 실제 자료 ──
def real(hub, now, ledger=None):
    bad, d = [], F.load(hub, 'core/share/facts.json') or {'facts': [], 'feeds': {}}
    bad += F.problems(d, now) if d['facts'] else F.problems(None, now)
    lag, short = {}, {}
    for f in d['facts']:
        if f['state'] != F.ACTUAL or f.get('first') or F.gap(f['day'], now) > 8 or F.when(f['in_at']) < F.when(F.BORN):
            continue
        for a, at in (f.get('got') or {}).items():
            lag.setdefault(f['kind'], {}).setdefault(a, []).append(max(0, (F.when(at) - F.when(f['in_at'])).total_seconds() / 3600))
        if F.slow(f) is not None:
            lag.setdefault('발표→사실 파일', {}).setdefault(f['kind'], []).append(F.slow(f))
        for a in (['fund'] if f['kind'] == 'earn' else ['regime'] if f['kind'] == 'close' and f['on'] == 'SPX' else []):
            if a not in (f.get('got') or {}):
                short.setdefault(a, []).append(f['id'])
                if a == 'regime' and F.when(now) - F.when(f['in_at']) > dt.timedelta(hours=6) and f['day'] == max(x['day'] for x in d['facts'] if x['kind'] == 'close'):
                    bad.append({'kind': '앱에 안 들어감', 'app': a, 'product': f['id'], 'why': f"{name(a)}: {F.words(f)}이(가) 여섯 시간 넘게 안 들어감"})
    lag = {k: {a: {'mid': round(sorted(v)[len(v) // 2], 1), 'max': round(max(v), 1), 'n': len(v)} for a, v in x.items()} for k, x in lag.items()}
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
    if not n:
        bad.append({'kind': '견줄 종가 없음', 'app': 'close', 'why': '차트, 타점, 저울의 날짜가 서로 달라 종가를 하나도 견주지 못함: ' + ', '.join(f'{G.GIVERS[a]["name"]} {px[a][0]}' for a in px)})
    # 날마다 하는 점검이 살아 있는지 보고, 지금 자료로 한 번 더 한다
    for what, folder in (('공개', os.path.join(hub, 'core/share')), ('비공개', os.path.join(ledger, 'share') if ledger else '')):
        st = F.load(folder, 'status.json') if folder else None
        if folder and (not st or F.when(now) - F.when(st['made']) > dt.timedelta(hours=30)):
            bad.append({'kind': '점검 기록', 'app': 'board', 'product': what, 'why': f"날마다 하는 {what} 점검이 멈춤(마지막 {(st or {}).get('made', '없음')[:16]})"})
    have = {key(b) for b in bad}
    bad += [x for x in B.check(hub, now, out=os.path.join(hub, 'core/share'))[0] if x['app'] != 'drill' and key(x) not in have]
    if ledger:
        k = len(B.check(hub, now, ledger)[0])                        # 비공개 앱의 일은 개수만 옮긴다
        if k:
            bad.append({'kind': '비공개 점검', 'app': 'board', 'product': '비공개', 'why': f'비공개 앱의 점검에서 문제 {k}개. 장부 share/status.json을 볼 것'})
    # 발표 일정이 바뀌었거나 빠졌는가(서버 지표 장부의 FRED 일정과 두 쪽으로 견준다)
    days, end = F.load(hub, 'core/share/macro_days.json') or {}, F.iso(F.when(now) + dt.timedelta(days=28))[:10]
    root = os.environ.get('RUNNER_ROOT')
    names = {'CPI': 'cpi', '고용보고서': 'jobs', '개인소득·PCE': 'pce'}
    cal = ((F.load(root or '/없음', 'data/calendar/upcoming.json') or {}).get('items')) or []
    theirs = {(names[x['title']], x['date']) for x in cal if x.get('src') == 'fred' and x.get('title') in names and now[:10] < x['date'] <= end}
    ours = {(k, day) for k in names.values() for day in (days.get(k) or {}).get('days', {}).values() if now[:10] < day <= end}
    kinds, soon = {k for k, _ in theirs}, F.iso(F.when(now) + dt.timedelta(days=10))[:10]
    unlisted = sorted(f'{k}:{day}' for k, day in ours if root and k not in kinds and day > soon)      # FRED가 그 지표의 다음 날짜를 아직 올리지 않은 것. 어긋난 것이 아니므로 적어만 두고, 열흘 안으로 다가와도 없으면 알린다
    if root and not any(x.get('src') == 'fred' for x in cal):
        bad.append({'kind': '일정 대조', 'app': 'macro_days', 'why': 'FRED 발표 일정을 읽지 못해 매크로 일정을 대조하지 못함'})
    elif root:
        bad += [{'kind': '일정 어긋남', 'app': 'macro_days', 'product': f'{k}:{day}', 'why': f"{F.MACRO[k]} {day} 발표가 {'FRED 일정에 없음' if (k, day) in ours else 'macro_days.json에 없음'}. 원천에서 확인해 macro_days.json을 고쳐야 함"} for k, day in sorted(ours ^ theirs) if f'{k}:{day}' not in unlisted]
    for k in F.MACRO:
        left = [day for day in (days.get(k) or {}).get('days', {}).values() if day > now[:10]]
        if len(left) < 2:
            bad.append({'kind': '일정 끝남', 'app': 'macro_days', 'product': k, 'why': f'{F.MACRO[k]} 발표 일정이 {len(left)}번밖에 안 남음. macro_days.json에 다음 해 일정을 더해야 함'})
    return bad, {'unlisted': unlisted, 'lag': lag, 'waiting': short, 'closes': n, 'off': len(off), 'differs': [f['id'] for f in d['facts'] if f.get('differs') and F.gap(f['day'], now) <= 30]}


def key(x):
    return f"{x['kind']}:{x['app']}:{x.get('product', '')}"


def repair(bad):
    """자료를 모으는 작업만 다시 줄 세운다 {고장: 작업}. 서버가 아니면 아무것도 하지 않는다. 고쳐졌는지는 날마다 세 번 하는 점검(board.py check)이 다시 본다"""
    q, done = os.path.join(os.environ.get('RUNNER_ROOT') or '/없음', 'state/queue'), {}
    if not os.path.isdir(os.path.dirname(q)):
        return done
    for x in bad:
        job = FIX.get((x['kind'], (x.get('product') or '').split(':')[0]))
        if job:
            os.makedirs(q, exist_ok=True)
            if job not in done.values() and not os.path.exists(os.path.join(q, job)):
                open(os.path.join(q, job), 'w').write(dt.datetime.now(F.KST).isoformat())
            done[key(x)] = job
    return done


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('do', choices=['run'])
    for k in ('hub', 'ledger', 'guru', 'top100', 'now'):
        a.add_argument(f'--{k}')
    a.add_argument('--fix', action='store_true')
    x = a.parse_args()
    hub, now = x.hub or HUB, x.now or dt.datetime.now(F.KST).isoformat(timespec='seconds')
    def keep(what, do, empty):
        try:
            return do()
        except Exception as e:  # noqa: BLE001 시험이 멈춰도 실제 점검과 고치기는 한다
            return empty([{'kind': '점검 멈춤', 'app': 'drill', 'product': what, 'why': f'{what}이 멈춤: {type(e).__name__} {str(e)[:120]}'}])
    lost, n, none = keep('시험', lambda: practice(hub, vars(x), now), lambda why: (why, 0, []))
    if os.environ.get('RUNNER_ROOT') and none:
        lost.append({'app': 'drill', 'why': f"자료가 없어 시험하지 못한 앱: {', '.join(name(a) for a in none)}"})
    bad, seen = keep('실제 자료 점검', lambda: real(hub, now, x.ledger), lambda why: (why + F.problems(F.load(hub, 'core/share/facts.json'), now), {'lag': {}}))
    before = (F.load(hub, 'core/share/drill.json') or {}).get('bad') or []
    fixed = repair(bad) if x.fix and not x.hub else {}               # 다른 자리를 보라고 한 때(시험)는 진짜 작업 줄을 건드리지 않는다
    d = {'made': now, 'ok': not lost and not bad, 'tried': n, 'untested': none, 'lost': lost, 'bad': bad, 'queued': fixed, 'cleared': [b['why'] for b in before if key(b) not in {key(y) for y in bad}], **seen}
    B.write(os.path.join(hub, 'core/share/drill.json'), d)
    B.add(os.path.join(hub, 'core/share/drill.jsonl'), {'at': now, 'tried': n, 'lost': len(lost), 'bad': len(bad), 'queued': fixed, 'lag': seen['lag']})
    stuck = lost + [b for b in bad if key(b) not in fixed or key(b) in {key(y) for y in before}]
    if x.fix and stuck:
        box = os.path.join(hub, 'core/signal/finance/inbox')
        os.makedirs(box, exist_ok=True)
        with open(os.path.join(box, f"{now[:16].replace('-', '').replace('T', '-').replace(':', '')}-share-주간점검.md"), 'w', encoding='utf-8') as f:
            f.write(f'# 정보 연동 주간 점검: 스스로 못 고친 것 {len(stuck)}개\n- 보낸 곳: 서버 core/share/drill.py\n- 받는 곳: finance\n- 급함: 다음 정기\n- 종류: 점검\n\n' + ''.join(f"- {b['why']}\n" for b in stuck) + (f"\n다시 줄 세운 작업: {', '.join(sorted(set(fixed.values())))}\n" if fixed else '') + '\n고치는 법은 core/share/README.md 「끊겼을 때」.\n')
    print(f"시험 {n}자리 가운데 {len(lost)}자리 안 닿음 · 실제 문제 {len(bad)}개" + ''.join(f"\n- {b['why']}" for b in lost + bad) + (f"\n다시 줄 세움: {', '.join(sorted(set(fixed.values())))}" if fixed else ''))


if __name__ == '__main__':
    main()
