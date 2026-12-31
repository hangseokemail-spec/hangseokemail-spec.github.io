#!/usr/bin/env python3
"""금융 앱 노선도 — 원본(비공개 장부 finance-map/map.json)을 코드와 맞춰 보고 화면·앱이 읽는 out.json을 만든다.

  python3 core/map/build.py --ledger <장부> [--hub .] [--repo seoks=<폴더>] [--repo top100=<폴더>] [--repo guru13f=<폴더>] [--copy <폴더>]

하는 일
 1 연결마다 적힌 대조 규칙(파일 + 정규식)을 지금 코드에서 확인한다 → ok / 어긋남 / 못 봄
 2 앱마다 근거 코드의 지문을 뜨고, 앞과 다르면 그 칸을 '확인 중'으로 두고 고칠 일감(todo.json)을 쓴다
 3 가판대 금융 탭에 새 앱이 생기면 알아채고, 다른 스레드가 core/map/inbox/*.json에 적은 변경 알림을 싣는다
 4 결과 파일에서 지금의 답과 만든 때를, 코드에서 기준 숫자와 도는 시각을 읽는다. 다른 앱의 결과를 새로 읽는 코드가 생기면 새 연결로 알아챈다
 6 바뀐 것과 점검 기록을 모은다(feed.py)
 5 기대는 판단 수, 멈추면 닿는 곳을 연결에서 센다
원본의 글은 이 프로그램이 고치지 않는다. 공개 저장소이므로 글·내용을 여기에 적지 않는다.
"""
import argparse, datetime as dt, glob, hashlib, json, os, re, subprocess, sys, time, urllib.parse, urllib.request

SELF = ('노선도', '금융 앱 노선도', 'map')   # 노선도 자신의 알림은 맞출 칸이 없다
KST = dt.timezone(dt.timedelta(hours=9))
LIVE = ('답', '문', '회의')   # 판단에 닿는 연결
GOAL = 'acct'
HOW = ('make', 'read', 'when', 'move', 'drop', 'use')   # 매크로 뷰를 만들고 바꾸는 규칙의 묶음


def load(p, d=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


def save(p, x):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    t = p + '.tmp'
    with open(t, 'w', encoding='utf-8') as f:
        json.dump(x, f, ensure_ascii=False, indent=1)
    os.replace(t, p)


class Src:
    def __init__(self, roots):
        self.roots, self.c, self.deaf, self.t0 = roots, {}, 0, time.monotonic()

    def path(self, p):
        r, _, q = p.partition(':') if re.match(r'^\w+:', p) else ('hub', '', p)
        root = self.roots.get(r)
        return os.path.join(root, q) if root else None

    def text(self, p):
        if p not in self.c:
            try:
                with open(self.path(p) or '', encoding='utf-8') as f:
                    self.c[p] = f.read()
            except (OSError, UnicodeDecodeError):
                self.c[p] = None
        return self.c[p]

    def print(self, p):
        t = self.text(p)
        return None if t is None else hashlib.sha256(t.encode()).hexdigest()[:12]

    def last(self, p, keep):
        """그 파일을 마지막으로 고친 커밋(때, 제목). keep은 지난번에 알아낸 것(파일 지문별)"""
        f, h = self.path(p), self.print(p)
        if not f or not h:
            return None
        d, z = os.path.dirname(f), None
        run = lambda *a: subprocess.run(['git', '-C', d, *a], capture_output=True, text=True).stdout.strip()   # noqa: E731
        if run('rev-parse', '--is-shallow-repository') == 'false':
            a = run('log', '-1', '--format=%cI|%s', '--', os.path.basename(f)).split('|', 1)
            return dict(at=self.kst(a[0]), what=a[1]) if len(a) == 2 else None
        # 서버 사본에는 마지막 커밋 하나뿐이라 git log가 모든 파일을 '방금 바뀜'으로 답한다. 깃허브에 묻고, 못 들으면 비워 둔다
        if (keep.get(p) or {}).get('h') != h and self.deaf < 3 and time.monotonic() - self.t0 < 60:   # 잇달아 못 들으면 그만, 한 회차에 묻는 데 1분까지
            keep.pop(p, None)
            r, _, q = p.partition(':') if re.match(r'^\w+:', p) else ('hangseokemail-spec.github.io', '', p)
            try:
                u = 'https://api.github.com/repos/hangseokemail-spec/%s/commits?per_page=1&path=%s' % (r, urllib.parse.quote(q))
                with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'finance-map'}), timeout=5) as o:
                    z = json.load(o)[0]['commit']
                keep[p] = dict(h=h, at=self.kst(z['committer']['date']), what=z['message'].split('\n')[0])
            except (OSError, ValueError, LookupError, TypeError) as x:
                self.deaf += 1
                print(' 바뀐 때를 듣지 못함', p, x)
        z = keep.get(p) or {}
        return dict(at=z['at'], what=z['what']) if z.get('h') == h else None

    @staticmethod
    def kst(t):
        return dt.datetime.fromisoformat(t.replace('Z', '+00:00')).astimezone(KST).isoformat(timespec='minutes')


def check(src, e):
    """대조 규칙 → (상태, 줄). 끊김은 '없음' 규칙이 깨지면 이어진 것으로 보임."""
    st, at = 'ok', []
    for c in e.get('ck') or []:
        t = src.text(c['p'])
        if t is None:
            if 'no' in c:   # '없어야 함' 규칙은 파일이 아직 없으면 맞은 것
                continue
            return 'none', [c['p']]
        m = re.search(c.get('has') or c['no'], t)
        if m:
            at.append('%s:%d' % (c['p'], t[:m.start()].count('\n') + 1))
        else:
            at.append(c['p'])
        if bool(m) != ('has' in c):
            st = 'off'
    return (st if e.get('ck') else 'none'), at


def pull(src, v):
    """코드에 적힌 기준 숫자. 없으면 None"""
    g = re.search(v[3], src.text(v[2]) or '', re.M)
    return re.sub(r'\.0$', '', g.group(1)) if g else None


def when(crons):
    """서버 작업의 시각을 읽는 말로"""
    day, out = {'*': '매일', '1-5': '월~금', '2-6': '화~토', '2-5': '화~금', '6': '토', '0': '일'}, []
    for c in crons or []:
        a = c.split()
        if len(a) != 5 or a[2] != '*' or a[3] != '*':
            out.append(c)
            continue
        mi, h, d = a[0], a[1], day.get(a[4], a[4])
        t = '%02d:%02d' % (int(h), int(mi)) if mi.isdigit() and h.isdigit() else ' · '.join('%02d:%02d' % (int(x), int(mi)) for x in h.split(',')) if mi.isdigit() and re.match(r'^[\d,]+$', h) else ('매시 ' if h == '*' else h.replace(',', ', ').replace('-', '~') + '시 ') + ('1분마다' if mi == '*' else mi.split('/')[-1] + '분마다' if '/' in mi else mi.replace(',', '·') + '분')
        out.append((d + ' ' if not (d == '매일' and t.startswith('매시')) else '') + t)
    return out


def reach(edges, a):
    """a가 멈추면 판단이 흔들리는 칸(거쳐서 닿는 곳 포함)"""
    seen, q = [], [a]
    while q:
        x = q.pop(0)
        for e in edges:
            if e['f'] == x and e['r'] in LIVE and e['t'] not in seen and e['t'] != a:
                seen.append(e['t']); q.append(e['t'])
    return seen


def hm(s):
    return str(s or '')[:16].replace('T', ' ')


def answers(hub, repos):
    """앱마다 지금의 답 한 줄. 못 읽으면 비운다(지어내지 않음)."""
    J = lambda p, r=hub: load(os.path.join(r, p), {}) or {}
    out = {}

    def put(k, f):
        try:
            v = f()
            if v:
                out[k] = v
        except Exception as x:
            print('답을 읽지 못함', k, repr(x)[:120], file=sys.stderr)

    def cnt(rows, key):
        c = {}
        for r in rows.values() if isinstance(rows, dict) else rows:
            c[r.get(key)] = c.get(r.get(key), 0) + 1
        return c

    def _regime():
        v = J('regime/verdict.json'); return dict(a=v['label'], s='경보 %s/4' % v.get('n_alarm', len(v.get('alarms') or [])), d=v.get('asof'), tone=v.get('stance'))

    def _stance():
        v = J('core/stance/current.json'); return dict(a=' · '.join(str(x) for x in (v.get('phase'), v.get('direction')) if x), s='확신 %s, %s까지' % (v.get('conf'), hm(v.get('valid_until'))[:10]), d=v.get('day'))

    def say(c, names):
        return ' · '.join('%s %d' % (n, c[k]) for k, n in names if c.get(k))

    BWA = (('buy', '사세요'), ('wait', '기다리세요'), ('avoid', '사지 마세요'))

    def _pb():
        v = J('pb/board.json'); return dict(a=say(cnt([r['buy'] for r in v['rows']], 'a'), BWA) + ' · 답 없음 %d' % max(0, len((J('fund/index.json').get('rows') or [])) - len(v['rows'])), d=v.get('asof'))

    def _fund():
        v = J('fund/index.json'); c = cnt(v['rows'], 'entry'); return dict(a=say(c, (BWA[0], BWA[1], ('avoid', '비쌉니다'), (None, '답 없음'))), d=v.get('price_d'))

    def _ta():
        v = J('ta/data/index.json'); return dict(a='시장 스위치 ' + ('켜짐' if v['market']['on'] else '꺼짐, %d일째' % v['market']['days']), d=v.get('asof'))

    def _chart():
        v = J('chart/data/index.json'); c = cnt(v['list'], 'v'); return dict(a=say(c, [(k, k) for k in ('매수', '분할매수', '관망', '분할매도', '매도')]), d=v.get('asof'))

    def _crit():
        v = J('core/criteria/state.json'); a = (v.get('v2') or {}); return dict(a='중심 ' + ', '.join('%s %s' % (k, x.get('단계')) for k, x in (a.get('축') or {}).items()), d=v.get('asof'))

    def _wind():
        v = load(os.path.join(repos.get('seoks', ''), 'data/wind.json'), {}) or {}; x = v['w'][-1]
        z = [q for q in v['zones'] if x >= q['from']][-1]; return dict(a='%s점, %s' % (x, z['name']), d=v['dates'][-1])

    def _brief():
        v = J('core/brief/editions/index.json'); L = v if isinstance(v, list) else v.get('editions') or v.get('list') or []; x = max(str(q.get('edition')) for q in L); return dict(a='%d월 %d일 판' % (int(x[5:7]), int(x[8:10])), d=x[:10])

    def _radar():
        v = J('radar/latest.json'); return dict(a='%d곳 정리' % v['n'], d=hm(v.get('built'))[:10])

    def _etf():
        v = J('core/etf/board.json'); return dict(d=v.get('asof'), a='%s개 가운데 %s개가 오늘 자료' % (v.get('n') or len(v.get('etfs') or []), v.get('n_same_day')))

    def _gate():
        v = J('core/wealth/acct_gate.json'); return dict(a='소식이 오면 회의 열기 ' + ('켜짐' if v.get('open') else '꺼짐'))

    def _agate():
        v = J('core/wealth/alert_gate.json'); return dict(a='휴대폰 알림 ' + ('켜짐' if v.get('open') else '꺼짐'))

    def _bregime():
        v = J('core/brief/editions/index.json'); L = v if isinstance(v, list) else v.get('editions') or v.get('list') or []; x = max(str(q.get('edition')) for q in L)
        return dict(a=J('core/brief/editions/%s.json' % x)['brief']['regime']['name'], d=x[:10])

    def _turn():
        v = J('chart/data/market_turn.json')['turn']; return dict(a='%s점, %s' % (v['top_score'], v['top_band']), d=v.get('asof'))

    for k, f in dict(brief_regime=_bregime, turn=_turn, brief=_brief, regime=_regime, stance=_stance, pb=_pb, fund=_fund, ta=_ta, chart=_chart, criteria=_crit, wind=_wind, radar=_radar, etf=_etf, acct=_gate, alert=_agate).items():
        put(k, f)
    return out


def live(hub, span, now):
    """자연선택과 기억이 지금 어디까지 왔나"""
    ev = (load(os.path.join(hub, 'core/evo/status.json'), {}) or {}).get('apps') or {}
    out = dict(evo=[], mem={})
    for k, v in ev.items():
        sp = span.get(k)
        need = 4 if sp and sp >= 40 else 6
        left = max(0, (sp or 0) * need - (v.get('graded') or 0))
        d, n = now.date(), left
        while n > 0:   # 거래일을 평일로 어림
            d += dt.timedelta(days=1)
            n -= d.weekday() < 5
        out['evo'].append(dict(id=k, name=v.get('name'), what=v.get('what'), logged=v.get('logged'), graded=v.get('graded'), alive=v.get('alive'), need=need, span=sp, first=d.isoformat() if sp else None, ready=v.get('ready') or []))
    mem = os.path.join(hub, 'core/thesis/memory')
    L = (load(os.path.join(mem, 'long.json'), {}) or {}).get('lines') or {}
    out['mem']['long'] = dict(n=len(L), hand=sum(x.get('origin') == 'hand' for x in L.values()))
    for k in ('short', 'trials', 'misses'):
        try:
            with open(os.path.join(mem, k + '.jsonl'), encoding='utf-8') as f:
                out['mem'][k] = dict(n=sum(1 for x in f if x.strip()))
        except OSError:
            pass
    return out


def howto(v):
    """뷰를 만들고 바꾸는 규칙(view.json의 how). 돌려주는 것은 (묶음 목록, 틀린 이유). 하나라도 틀리면 모두 비운다. 반쪽만 보이면 없는 규칙으로 읽힌다"""
    h = v.get('how')
    if not h:
        return [], None
    word = lambda x: isinstance(x, str) and bool(x.strip())   # noqa: E731
    if not isinstance(h, list):
        return [], 'how가 목록이 아님'
    ids = [g.get('id') if isinstance(g, dict) else None for g in h]
    if sorted(map(str, ids)) != sorted(HOW):
        return [], 'how의 묶음이 여섯(%s)이 아님' % ', '.join(HOW)
    for g in h:
        if not word(g.get('h')) or not isinstance(g.get('items'), list) or not g['items']:
            return [], 'how %s: 제목이나 규칙이 비었음' % g['id']
        for i, x in enumerate(g['items'], 1):
            if not isinstance(x, dict) or not word(x.get('t')) or x.get('s') not in ('지금 씀', '정하지 않음'):
                return [], 'how %s의 %d째 규칙: 글(t)이나 상태(s)가 틀림' % (g['id'], i)
            if x['s'] == '정하지 않음' and not word(x.get('propose')):
                return [], 'how %s의 %d째 규칙: 정하지 않은 조건에 제안(propose)이 없음' % (g['id'], i)
    return [dict(id=g['id'], h=g['h'], items=[{k: x[k] for k in ('t', 's', 'propose') if x.get(k)} for x in g['items']]) for g in h], None


def lastruns(V, ledger, now):
    """회차마다 마지막으로 뷰와 견준 때와 한 사람, 마지막으로 하루를 맺은 때. 한 번도 안 돌았으면 비어 있다"""
    runs, ends = {}, V.rows(os.path.join(V.base(ledger), 'day.jsonl'))
    d = now.date()
    while d >= V.START and len(runs) < len(V.ROUNDS):
        for r, j in V.looks(ledger, d.isoformat()).items():
            runs.setdefault(V.ROUNDS[r], dict(day=j.get('day'), at=j.get('at'), by=j.get('by')))
        d -= dt.timedelta(days=1)
    e = max(ends, key=lambda x: str(x.get('at') or x.get('day')), default=None)
    return dict(runs=runs, end=e and {k: e.get(k) for k in ('day', 'at', 'by')})


def framed(m, down=()):
    """새 틀(원본 map.json의 frame)이 켜져 있으면 첫 화면이 그릴 앱과 재료, 둘을 잇는 길. 지난 호에만 남았거나 숨긴 연결(aside)은 길로 그리지 않는다. 나머지 칸은 지우지 않고 fold로 접는다.
    끄려면 원본의 frame.on을 false로 바꾼다. 모양이 틀리면 옛 화면 그대로 두고 이유를 돌려준다"""
    f, ids = m.get('frame') or {}, {n['id']: n for n in m['nodes']}
    for n in m['nodes']:
        n.pop('fold', None)
    if not f.get('on'):
        return None, None
    apps, mats = f.get('apps') or [], f.get('mats') or []
    bad = [a.get('id') for a in apps if not a.get('name') or not a.get('step') or a.get('id') not in ids and not a.get('new')] + [x for x in mats if (ids.get(x) or {}).get('kind') != 'mat']
    if not apps or not mats or bad:
        return None, '새 틀의 칸이 틀림: %s' % ', '.join(map(str, bad or ['비어 있음']))
    apps = [a for a in apps if a['id'] not in down]   # 가판대에서 내린 앱은 원본에 둔 채 접는다
    on = {a['id'] for a in apps} | set(mats)
    for n in m['nodes']:
        if n['id'] not in on:
            n['fold'] = True
    return dict(f, apps=apps, next=[x for x in f.get('next') or [] if on >= set(x)], ways=[dict(f=e['f'], t=e['t'], r=e['r'], st=e['st'], w=e.get('w')) for e in m['edges'] if e['f'] in mats and e['t'] in on and e['r'] != '끊김' and not e.get('aside')], fold=[n['id'] for n in m['nodes'] if n.get('fold')]), None


BEAT = 15   # 바뀐 것이 없어도 이만큼(분) 지나면 만든 때를 새로 적는다
FLOOR = 'F-ai-capex'   # 뷰의 바닥(칩, 메모리, 데이터센터)을 날마다 재는 판


def floormove(hub, ledger):
    """바닥을 재는 판의 지금 답과 마지막으로 바뀐 것. 바뀐 까닭은 원본(core/thesis/changes)에 적힌 것만 옮긴다. fresh는 빈 자료가 처음 이어져 바뀐 것으로, 그날 시장이 변한 것이 아니다"""
    f = load(os.path.join(ledger, 'frames', FLOOR + '.json')) or {}
    lean = (((load(os.path.join(hub, 'core/thesis/lines_status.json')) or {}).get('frames') or {}).get(FLOOR) or {}).get('lean')
    if not f.get('name') or not lean:
        return None
    look = {x.get('s'): x.get('looks_like') for x in f.get('scenarios') or []}
    out = dict(name=f['name'], now=lean, look=look.get(lean), move=None)
    d = os.path.join(hub, 'core/thesis/changes')
    for n in sorted((n for n in os.listdir(d) if re.fullmatch(r'\d{4}-\d\d-\d\d\.json', n)) if os.path.isdir(d) else [], reverse=True):
        c = [x for x in (load(os.path.join(d, n)) or {}).get('changes') or [] if x.get('frame') == FLOOR]
        t = [x for x in c if x.get('kind') == '기울기' and x.get('before')]
        if t:
            t = t[-1]
            if t.get('after') == lean:   # 지금 답과 어긋나는 기록은 싣지 않는다
                out['move'] = {'day': n[:10], 'from': t['before'], 'to': t['after'], 'was': look.get(t['before']), 'fresh': bool(t.get('first_data')),
                               'by': [dict(what=re.sub(r'^\w+:', '', x.get('from') or ''), dir=x.get('dir'), on=x.get('after') == '켜짐', fresh=bool(x.get('first_data'))) for x in c if x.get('line')]}
            break
    return out


def bigview(hub, ledger, now):
    """매크로 뷰의 축(비공개 장부 wealth/bigview/view.json). 손으로 옮기지 않는다. 모양이 틀리면 축을 비우고 이유를 적는다. 확정(locked) 전에는 초안이다"""
    v = load(os.path.join(ledger, 'wealth/bigview/view.json'))
    if not v:
        return dict(live=False, axes=[], bad='원본이 없거나 깨짐')
    sys.path.insert(0, os.path.join(hub, 'core/future'))
    try:
        import view as V
        wrong = V.check(v)
        if wrong:
            return dict(live=False, axes=[], bad=wrong[0])
        late, near = V.due(v, now.date())
    except Exception as e:  # noqa: BLE001 뷰가 깨져도 노선도는 나간다
        return dict(live=False, axes=[], bad=type(e).__name__)
    axes = [dict(id=a['id'], name=a['name'], where=a['where'], money=a['money'], traces=a['traces'], say=a.get('say'), why=a.get('why') or [], against=a.get('against') or [],
                 parts=[dict(k='%s#%s' % (a['id'], p['id']), t=p['claim'], p=p['p'], why=p.get('why_none'), at=p['checked'], late='%s#%s' % (a['id'], p['id']) in late) for p in a['parts']],
                 wrong=[{k: x.get(k) for k in ('if', 'by', 'hit')} for x in sorted(a['wrong'], key=lambda x: x['by'])]) for a in v['axes']]
    try:
        day = dict(V.feed(ledger, now), **lastruns(V, ledger, now))   # 날마다 무엇을 보고 뷰가 바뀌었나
    except Exception as e:  # noqa: BLE001 날마다의 기록이 깨져도 축은 보인다
        print('매크로 뷰의 날마다 기록: %s %s' % (type(e).__name__, e), file=sys.stderr)
        day = dict(days=[], log=[], bad=True)
    how, howbad = howto(v)
    if howbad:
        print('매크로 뷰를 만들고 바꾸는 규칙: %s' % howbad, file=sys.stderr)
    try:
        base = floormove(hub, ledger)
    except Exception as e:  # noqa: BLE001 바닥의 기록이 깨져도 축은 보인다
        print('매크로 뷰의 바닥: %s %s' % (type(e).__name__, e), file=sys.stderr)
        base = None
    return dict(live=bool(v.get('locked')), state=v.get('state'), base=base, line=v['line'], say=v.get('say'), floor=v.get('floor'), differ=v.get('differ') or [], day=day, axes=axes, late=len(late), near=len(near), how=how, howbad=howbad, bad=None)


def plan(hub, ledger, now, hist):
    """앱마다 새 기준을 어떻게 찾고, 시험하고, 바꾸나(core/evo/plan.py). 못 만들어도 노선도는 나간다"""
    sys.path.insert(0, os.path.join(hub, 'core/evo'))
    try:
        import plan as pl
        return {k: v for k, v in pl.table(hub, ledger, now, hist).items() if k != 'made'}   # 시각만 다르면 장부에 다시 쓰지 않게
    except Exception as e:   # noqa: BLE001
        print('진화 계획표: %s %s' % (type(e).__name__, e), file=sys.stderr)
        return None


def feed(hub, ledger, repos, st, hist, now):
    """바뀐 것과 점검 기록. 못 모아도 노선도는 나간다"""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    try:
        import feed as F
        return F.collect(hub, ledger, repos, st, hist, now)
    except Exception as e:   # noqa: BLE001
        print('바뀐 것: %s %s' % (type(e).__name__, e), file=sys.stderr)
        return None


def build(hub, ledger, repos, now=None):
    now = now or dt.datetime.now(KST)
    at = now.isoformat(timespec='minutes')
    base = os.path.join(ledger, 'finance-map')
    m = load(os.path.join(base, 'map.json'))
    if not m:
        raise SystemExit('finance-map/map.json을 읽지 못함')
    src = Src(dict(repos, hub=hub, ledger=ledger))
    st = load(os.path.join(base, 'state.json'), {}) or {}
    pr, hist = st.setdefault('prints', {}), st.setdefault('history', [])
    names = {n['id']: n['name'] for n in m['nodes']}
    keep = st.setdefault('last', {})
    todo = []

    # 1 연결 대조
    for e in m['edges']:
        e['st'], e['at'] = check(src, e)
        k = 'e:%s>%s' % (e['f'], e['t'])
        old = pr.get(k)
        if old not in (None, e['st']) and 'none' not in (old, e['st']):
            hist.append(dict(at=at, kind='연결', id=e['f'], to=e['t'], what='%s → %s: %s' % (names[e['f']], names[e['t']], ('이어진 것으로 보임' if e['r'] == '끊김' else '코드에서 사라짐') if e['st'] == 'off' else '다시 맞음')))
        if e['st'] != 'none' or old is None:
            pr[k] = e['st']
        if e['st'] == 'off':
            todo.append(dict(id=e['f'], to=e['t'], why='연결이 원본과 다름', at=e['at']))

    # 회의를 여는 신호도 코드와 대조한다
    for k in ('now', 'week', 'none'):
        for x in (m.get('sig') or {}).get(k) or []:
            x['st'], x['at'] = check(src, x)
            if x['st'] == 'off':
                todo.append(dict(id=GOAL, why='회의 신호가 원본과 다름: ' + x['t'], files=x['at']))
                if pr.get('s:' + x['t']) not in (None, 'off'):
                    hist.append(dict(at=at, kind='신호', id=GOAL, what=x['t'] + (': 이제 회의 신호가 됨' if k == 'none' else ': 회의 신호에서 빠짐')))
            pr['s:' + x['t']] = x['st']

    # 2 근거 코드 지문 — 원본에 checked가 새로 찍히면 확인한 것으로 봄
    seen = st.setdefault('checked', {})
    jobs = (load(os.path.join(hub, 'core/runner/jobs.json'), {}) or {}).get('jobs') or []
    cron = {x['name']: x.get('cron') or [] for x in jobs}
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import auto as A
    import proof as P
    proof = load(os.path.join(base, 'proof.json'), {}) or {}
    projects = (load(os.path.join(hub, 'projects.json'), {}) or {}).get('projects') or []
    more = A.grown(m, jobs, src)   # 손으로 적은 목록 밖에서 찾은 코드. 여기 있는 것이 바뀌어도 설명을 다시 본다
    folded = A.hidden(m, projects)
    for n in m['nodes']:
        codes = list(n.get('code') or []) + more[n['id']]
        cur = {p: src.print(p) for p in codes}
        k = 'n:' + n['id']
        ok, rd = pr.get(k), n.pop('read', None) or {}
        if ok is None or n.get('checked') and n['checked'] != seen.get(n['id']):
            pr[k] = ok = {p: ((rd.get('p') or {}) if rd.get('at') == n.get('checked') else {}).get(p, h) for p, h in cur.items() if h}   # read는 설명을 맞출 때 실제로 읽은 판(daily.py)
            if n.get('checked'):
                seen[n['id']] = n['checked']
            st.setdefault('pending', {}).pop(n['id'], None)
        first = {p for p in more[n['id']] if p not in ok}   # 설명을 쓸 때 보지 않은 코드. 한 번은 견줘 본다
        for p, h in cur.items():
            if h and p not in ok and p not in first:
                ok[p] = h
        # 시각과 기준 숫자는 코드에서 다시 뽑는다
        n['cron'] = [dict(job=j, t=c) for j in n.get('jobs') or [] for c in when(cron.get(j))]
        n['vals'] = [dict(n=v[1], v=pull(src, v), u=v[4]) for v in m.get('vals') or [] if v[0] == n['id']]
        for key, name, val in [('c:' + n['id'], '도는 시각', ' · '.join(x['t'] for x in n['cron']))] + [('v:%s:%s' % (n['id'], v['n']), v['n'], v['v']) for v in n['vals']]:
            old = pr.get(key)
            if val is None:
                todo.append(dict(id=n['id'], why='기준 숫자를 코드에서 찾지 못함: ' + name))
            elif old not in (None, val):
                hist.append(dict(at=at, kind='기준', id=n['id'], what='%s: %s → %s' % (name, old, val)))
            pr[key] = val if val is not None else old
        # 다른 앱의 결과를 새로 읽기 시작하면 새 연결로 본다
        for o, _ in A.fresh(m, n, src, codes):
            key = 'n>%s>%s' % (o, n['id'])
            if key not in pr:
                pr[key] = 1
                hist.append(dict(at=at, kind='연결', id=o, to=n['id'], what='%s의 결과를 %s의 코드가 읽음. 노선도에 없던 연결' % (names[o], names[n['id']])))
            todo.append(dict(id=o, to=n['id'], why='노선도에 없는 연결로 보임', files=[next(x['out'] for x in m['nodes'] if x['id'] == o)]))
        n['runs'] = P.runs(n, jobs)   # 켜짐과 쉼은 글로 적지 않고 작업표에서 읽는다
        lost = P.gone(n, proof, src)   # 설명이 기대던 코드 글이 사라진 줄. 지문 목록에 없는 파일이어도 잡힌다
        ch = [p for p, h in cur.items() if h and ok.get(p) != h]
        for x in lost:
            if x['p'] not in cur:
                cur[x['p']] = src.print(x['p']) or 'none'
            if x['p'] not in ch:
                ch.append(x['p'])
        pend = st.setdefault('pending', {})
        if ch:
            q = pend.setdefault(n['id'], dict(at=at, files={}))
            for p in ch:
                if q['files'].get(p) != cur[p]:
                    q['files'][p] = cur[p]
                    if p in first:   # 바뀐 것이 아니라 처음 보는 코드라 '바뀐 것'에는 싣지 않는다
                        continue
                    c = src.last(p, keep) or {}
                    hist.append(dict(at=at, kind='코드', id=n['id'], what=c.get('what') or '근거 코드가 바뀜', file=p, commit=c.get('at')))
            todo.append(dict(id=n['id'], why='근거 코드가 바뀜' + (', 근거가 사라진 줄 %d개' % len(lost) if lost else ''), files=ch))
        else:
            pend.pop(n['id'], None)
        n['pending'] = pend.get(n['id'], {}).get('at')
        last = [src.last(p, keep) for p in n.get('code') or [] if src.text(p) is not None]   # 하나라도 못 들었으면 더 늦은 때를 놓칠 수 있어 비워 둔다
        n['changed'] = max(last, key=lambda x: x['at']) if last and all(last) else None

    # 3 변경 알림
    got, notes = st.setdefault('notes', []), st.setdefault('asks', [])
    alias = {k: n['id'] for n in m['nodes'] for k in (n['name'], n.get('short'), n.get('card')) if k}
    alias['자산관리사'] = alias['금융 앱 정보 게시판'] = GOAL   # 게시판에서 가린 신호는 계좌 회의로 간다
    # 공개 폴더에 못 적는 것(추천, 결정, 석스님 생각에 닿는 점검)은 비공개 장부의 같은 모양 폴더에서 읽는다
    for f in sorted(glob.glob(os.path.join(hub, 'core/map/inbox/*.json'))) + sorted(glob.glob(os.path.join(base, 'inbox/*.json'))):
        b = ('장부/' if f.startswith(base) else '') + os.path.basename(f)
        x = load(f)
        if b in got or not x:
            continue
        got.append(b)
        for y in x if isinstance(x, list) else [x]:
            i = alias.get(y.get('app'), y.get('app'))
            hist.append(dict(at=at, kind='알림', id=i, what=y.get('what'), why=y.get('why'), file=y.get('file'), by=y.get('by'), live=y.get('live'), sort=y.get('kind'), res=y.get('res'), when=y['at'] if re.match(r'\d{4}-\d\d-\d\dT\d\d:\d\d\+09:00$', str(y.get('at'))) and y['at'] <= at else None))
            if i is None or i in SELF or i in (m.get('outside') or []):   # 노선도 자신, 화면 검사, 서버처럼 금융 앱이 아닌 것. 맞출 설명이 없다
                continue
            if y.get('kind') in ('점검', '고장', '감시', '추천', '결정', '뷰'):   # 기록만 하면 되는 일. 원본을 고칠 것이 없다
                continue
            notes.append(dict(id=i, at=at, why=('바꿨다는 알림' if i in names else '노선도에 없는 앱') + ('' if y.get('live') else '. 아직 켜지 않음'), what=y.get('what'), files=[b]))
    # 원본의 그 칸에 새 checked가 찍히면 반영한 것으로 본다
    done = {n['id']: str(n.get('checked') or '') for n in m['nodes']}
    st['asks'] = notes = [x for x in notes if x['id'] and x['id'] not in SELF and x['id'] not in (m.get('outside') or []) and done.get(x['id'], '') < x['at']]
    todo += notes

    # 가판대 금융 탭에 새로 생긴 앱
    met = st.setdefault('cards', [])
    for p in A.cards(m, projects):
        todo.append(dict(id=p['id'], why='가판대에 있는데 노선도에 없는 앱', files=['projects.json']))
        if p['id'] not in met:
            met.append(p['id'])
            hist.append(dict(at=at, kind='새 앱', id=p['id'], what='%s: 노선도에 아직 없음' % p.get('name')))
    for h in [h for h in hist if str(h.get('what') or '').endswith(': 노선도에 아직 없음')]:   # 자리가 정해지면 옛말이 남지 않게
        if h.get('id') in names or h.get('id') in (m.get('outside') or []):
            hist.remove(h)
            if h['id'] in names:
                hist.append(dict(at=at, kind='새 앱', id=h['id'], what='%s: 노선도에 칸이 생김' % h['what'].rsplit(':', 1)[0]))
    st['feed'] = [h for h in st.get('feed') or [] if not (str(h.get('what') or '').endswith(': 노선도에 아직 없음') and (h.get('id') in names or h.get('id') in (m.get('outside') or [])))]
    lone = [j['name'] for j in A.homeless(m, jobs)] if 'nojob' in m else []   # 처음 자리를 정하기 전에는 옛 작업까지 모두 걸리므로 세지 않는다
    if lone:
        todo.append(dict(id='map', why='노선도에 자리가 없는 새 작업', files=lone))
    m['due'] = dict(cells={k: v['fp'] for k, v in A.want(m, st, proof, src, jobs, check, at, folded).items()}, cards=[p['id'] for p in A.cards(m, projects)], jobs=[j['name'] for j in A.homeless(m, jobs)])

    # 4 지금의 답, 5 무게
    ans = answers(hub, repos)
    E = m['edges']
    for n in m['nodes']:
        i = n['id']
        n['now'] = ans.get(i) or (dict(a=n['still']) if n.get('still') else None)
        r = reach(E, i)
        n['weight'] = dict(direct=sorted({e['t'] for e in E if e['f'] == i and e['r'] in LIVE}), all=r, goal=GOAL in r or i == GOAL, given='기록 전')
    kind = {n['id']: n.get('kind') for n in m['nodes']}
    for n in m['nodes']:
        n['weight'] = {k: [x for x in v if kind.get(x) == 'app'] if isinstance(v, list) else v for k, v in n['weight'].items()}
    # 앱마다 '내 앱에 걸린 바뀐 것': 내 앱과, 내가 받거나 넘기는 앱
    for n in m['nodes']:
        n['near'] = near = sorted({e['f'] for e in E if e['t'] == n['id'] and e['r'] in LIVE} | {e['t'] for e in E if e['f'] == n['id'] and e['r'] in LIVE})
        n['news'] = [h for h in hist[::-1] if n['id'] in (h.get('id'), h.get('to')) or h.get('id') in near][:12]
    m['say'] = {k: v for k, v in ans.items() if k not in {n['id'] for n in m['nodes']}}
    m['live'] = live(hub, m.get('span') or {}, now)
    if m.get('macro'):
        m['macro'].update(bigview(hub, ledger, now))
        if m['macro'].get('bad'):
            todo.append(dict(id='future', why='매크로 뷰를 읽지 못함: ' + m['macro']['bad'], files=['core/future/view.py']))
        if m['macro'].get('howbad'):
            todo.append(dict(id='future', why='매크로 뷰를 만들고 바꾸는 규칙을 읽지 못함: ' + m['macro']['howbad'], files=['core/map/build.py']))
    m['plan'] = plan(hub, ledger, now, hist)
    if not m['plan']:
        todo.append(dict(id='evo', why='진화 계획표를 만들지 못함', files=['core/evo/plan.py']))
    else:
        for e in m['live']['evo']:   # 첫날은 계획표가 휴장일까지 넣고 센 값으로
            e['first'] = (m['plan']['apps'].get(e['id']) or {}).get('first') or e['first']
    m['feed'] = feed(hub, ledger, repos, st, hist, now)
    import feed as F9
    for t in F9.toolong(os.path.join(hub, 'core/map/inbox'), os.path.join(base, 'inbox')):
        todo.append(dict(id='map', why='첫 화면에 나올 한 줄이 없거나 깁니다', files=[t]))
    m['frame'], bad = framed(m, folded)
    if bad:
        todo.append(dict(id='map', why=bad, files=['finance-map/map.json']))
    fold = set((m['frame'] or {}).get('fold') or [])   # 접어 둔 칸의 설명은 그 앱을 다시 켤 때 맞춘다. 버리지 않고 later에 남긴다
    later = [t for t in todo if t.get('id') in fold]
    todo = [t for t in todo if t.get('id') not in fold]
    st['history'] = hist[-400:]
    m.update(built=at, history=hist[-60:][::-1], todo=todo, later=later,
             sum=dict(nodes=len(m['nodes']), edges=len(E), ok=sum(e['st'] == 'ok' and e['r'] != '끊김' for e in E), cut=sum(e['r'] == '끊김' for e in E), off=sum(e['st'] == 'off' for e in E), unseen=sum(e['st'] == 'none' for e in E), pending=sum(bool(n['pending']) for n in m['nodes'])))
    return m, st, todo


def sheet(m, n):
    """앱 담당이 일을 시작할 때 읽는 한 장(장부 finance-map/apps/<앱>.md)"""
    name = {x['id']: ('앱 %s ' % x['no'] if x.get('kind') == 'app' else '') + x['name'] for x in m['nodes']}
    E, i, w = m['edges'], n['id'], n['weight']
    who = lambda h: name.get(h.get('id'), h.get('id'))   # noqa: E731
    row = lambda e, k: '- %s (%s) %s' % (name[e[k]], e['r'], e.get('w') or '')   # noqa: E731
    L = ['# %s' % name[i], '', n.get('q') or '', '', '계좌 추천에 %s. 멈추면 함께 흔들리는 앱: %s' % ('닿음' if w['goal'] else '닿지 않음', ', '.join(name[x] for x in w['all']) or '없음'), '',
         '## 내 앱에 걸린 바뀐 것'] + (['- %s %s: %s%s' % (hm(h['at']), who(h), h.get('what'), '' if h.get('live', True) else ' (아직 켜지 않음)') for h in n['news']] or ['- 없음'])
    L += ['', '## 고칠 것'] + (['- %s: %s' % (t['why'], ', '.join(t.get('files') or t.get('at') or [])) for t in m['todo'] + m['later'] if i in (t.get('id'), t.get('to'))]
                            + ['- 끊%s %s. %s' % (h['no'], h['t'], h['fix']) for h in m.get('holes') or [] if i in (h.get('to'), h.get('f'))]
                            + ['- 약%s %s. %s' % (x[2], x[0], x[1]) for x in n.get('weak') or [] if len(x) > 2] or ['- 없음'])
    L += ['', '## 받는 것'] + [row(e, 'f') for e in E if e['t'] == i] + ['', '## 넘기는 곳'] + [row(e, 't') for e in E if e['f'] == i]
    return '\n'.join(L) + '\n'


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--hub', default='.'); a.add_argument('--ledger', required=True)
    a.add_argument('--repo', action='append', default=[]); a.add_argument('--copy'); a.add_argument('--dry', action='store_true')
    a = a.parse_args()
    repos = dict(x.split('=', 1) for x in a.repo)
    m, st, todo = build(a.hub, a.ledger, repos)
    due = m.pop('due')
    print(json.dumps(m['sum'], ensure_ascii=False))
    for t in todo:
        print(' 고칠 곳', json.dumps(t, ensure_ascii=False))
    if a.dry:
        return
    b = os.path.join(a.ledger, 'finance-map')
    old = load(os.path.join(b, 'out.json')) or {}
    same = lambda x: json.dumps({k: v for k, v in x.items() if k != 'built'}, ensure_ascii=False, sort_keys=True)
    if a.copy:
        save(os.path.join(a.copy, 'finance-map', 'out.json'), m)
    late = str(old.get('built') or '') < (dt.datetime.fromisoformat(m['built']) - dt.timedelta(minutes=BEAT)).isoformat(timespec='minutes')
    if same(old) != same(m) or late:   # 바뀐 것이 있거나 앞서 쓴 지 오래됐을 때. 만든 때가 멈추면 작업이 멈춘 것이다(watch.py)
        save(os.path.join(b, 'out.json'), m); save(os.path.join(b, 'state.json'), st); save(os.path.join(b, 'todo.json'), dict(at=m['built'], todo=todo, later=m['later']))
    if load(os.path.join(b, 'due.json')) != due:   # 볼 것이 달라졌을 때만 쓴다. 이 파일이 바뀌면 설명 맞추기(daily.py)가 바로 돈다
        save(os.path.join(b, 'due.json'), due)
    os.makedirs(os.path.join(b, 'apps'), exist_ok=True)
    for n in m['nodes']:
        f, t = os.path.join(b, 'apps', n['id'] + '.md'), sheet(m, n)
        if not os.path.exists(f) or open(f, encoding='utf-8').read() != t:
            with open(f, 'w', encoding='utf-8') as o:
                o.write(t)


if __name__ == '__main__':
    main()
