#!/usr/bin/env python3
"""연산 배분 계기판 — 계정 A(본진)·B·제미나이(C)·서버 API의 남은 양을 어림하고 새 일을 어디로 보낼지 알려 준다.

규칙 원본: core/skills/seoks-compute/SKILL.md · 설정: core/agents/usage.json · 기록: core/agents/usage_log.jsonl

  python3 core/tools/compute.py status                 # 계기판(남은 양·페이스·권고)
  python3 core/tools/compute.py pick <일 종류>          # 판단|대화|화면|코드|검수|코드검토|조사|초안|수집|교차|반복틀|기계|게임 (초안·검수·코드검토는 남은 양으로 나눔)
                                                       # D(Antigravity 안 Claude)는 12/10 03:03 석스님 "여차하면 바로바로 써" — 순서표 안 + 줄이 다 막히면 바로 D
  python3 core/tools/compute.py read <A|B|C> <쓴 %> [--by 석스님] [--reset "목 07:00"]   # 실측(사용량 화면)
  python3 core/tools/compute.py spend <A|B|C> <% 추정> "<일>"                            # 추정 소모
  python3 core/tools/compute.py status --notify        # 15% 이하·5%p 단계마다 텔레그램 한 장(core/notify/out/)
숫자는 실측이 있으면 실측 + 그 뒤 추정 합, 실측이 없으면 리셋 뒤 추정 합. 리셋 시각을 모르면 페이스는 계산하지 않는다.
"""
import json, os, sys, datetime as dt

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CFG = os.path.join(ROOT, 'core/agents/usage.json')
LOG = os.path.join(ROOT, 'core/agents/usage_log.jsonl')
OUT = os.path.join(ROOT, 'core/notify/out')
KST = dt.timezone(dt.timedelta(hours=9))
DOW = {'월': 0, '화': 1, '수': 2, '목': 3, '금': 4, '토': 5, '일': 6}


def now():
    return dt.datetime.now(KST)


def load():
    cfg = json.load(open(CFG, encoding='utf-8'))
    rows = []
    if os.path.exists(LOG):
        for line in open(LOG, encoding='utf-8'):
            line = line.strip()
            if line:
                try:
                    rows.append(json.loads(line))
                except ValueError:
                    pass
    return cfg, rows


def add(row):
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(json.dumps(row, ensure_ascii=False) + '\n')


def last_reset(reset, t):
    if reset.get('dow') is None or not reset.get('time'):
        return None
    h, m = map(int, reset['time'].split(':'))
    d = t.replace(hour=h, minute=m, second=0, microsecond=0) - dt.timedelta(days=(t.weekday() - reset['dow']) % 7)
    return d if d <= t else d - dt.timedelta(days=7)


def agy_read(t, lane='C'):
    """C 줄 자동 실측 — 서버 agy-usage가 3시간마다 쓰는 core/ops/agy_usage.json(제미나이 주간 남은 %)."""
    p = os.path.join(ROOT, 'core/ops/agy_usage.json')
    try:
        d = json.load(open(p, encoding='utf-8'))
        at = dt.datetime.fromisoformat(d['at'])
        if (t - at).total_seconds() > 8 * 3600:
            return None
        want = {'C': 'Gemini', 'D': 'Claude'}[lane]
        for r in d.get('rows', []):
            if r['group'].startswith(want) and r['window'].startswith('Weekly'):
                return {'at': d['at'], 'type': 'read', 'lane': lane, 'used': 100 - r['left_pct'], 'by': 'agy usage'}
    except Exception:
        return None


def tool_read(t, lane):
    """A·B·C·GPT 줄 자동 실측 — 도구가 준 주간 값(core/runner/ai_usage.py가 서버와 집 PC에서 적음). 하루 넘은 값은 쓰지 않는다."""
    who = {'A': 'claude-a', 'B': 'claude-b', 'C': 'neon', 'GPT': 'astra'}.get(lane)
    best = None
    for f in ('core/ops/ai_usage.json', 'core/ops/ai_usage_pc.json'):
        try:
            for r in json.load(open(os.path.join(ROOT, f), encoding='utf-8'))['ais']:
                w = next((w for w in r.get('windows') or [] if w['name'] == '주간'), None)
                if r['id'] == who and w and (t - dt.datetime.fromisoformat(r['at'])).total_seconds() < 86400 and (not best or r['at'] > best['at']):
                    best = {'at': r['at'], 'type': 'read', 'lane': lane, 'used': round(100 - w['left_pct'], 1), 'by': r['how'], 'reset': w['reset']}
        except Exception:
            continue
    return best


def api_spent(t):
    """이달 서버 API로 쓴 달러 — 키를 지나는 모든 길의 장부(claude_api.py spent). 월별 묶음 파일은 일부 앱만 담는다."""
    try:
        sys.path.insert(0, os.path.join(ROOT, 'core/tools'))
        import claude_api
        return claude_api.spent(t.strftime('%Y-%m'))['total']
    except Exception:
        return None


def gauge(lane, cfg, rows, t):
    """(쓴 % 어림, 근거, 지난 리셋, 다음 리셋)"""
    lc = cfg['lanes'][lane]
    if lane in ('C', 'D'):
        a = agy_read(t, lane)
        if a:
            rows = rows + [a]
    u = tool_read(t, lane)
    if u:
        rows = sorted(rows + [u], key=lambda r: r['at'])
    lr = last_reset(lc.get('reset', {}), t)
    nr = lr + dt.timedelta(days=7) if lr else None
    mine = [r for r in rows if r.get('lane') == lane and (lr is None or r['at'] >= lr.isoformat())]
    reads = [r for r in mine if r['type'] == 'read']
    if reads:
        base = reads[-1]
        used = base['used'] + sum(r['pct'] for r in mine if r['type'] == 'spend' and r['at'] > base['at'])
        why = f"실측 {base['used']}%({base['at'][5:16]}, {base.get('by', '?')}) + 그 뒤 추정"
    else:
        used = sum(r['pct'] for r in mine if r['type'] == 'spend')
        why = '추정만(실측 없음)' if lr else '추정만 — 리셋 시각 모름, 기록 전체 합'
    return min(used, 100.0), why, lr, nr


def advice(lane, used, lr, nr, cfg, t):
    lc = cfg['lanes'][lane]
    left = 100 - used
    if lane == 'B' and nr and (nr - t).total_seconds() <= lc.get('burn_before_reset_h', 48) * 3600 and left > 15:
        return f"리셋 {nr:%m/%d %H:%M} 전 — 남은 {left:.0f}% 당겨 쓰기(B 일감 '바로')"
    if left <= lc.get('floor_pct', 10):
        return '바닥 — 새 일 받지 않음, 돌던 예약·급한 일만'
    if lr:
        elapsed = (t - lr).total_seconds() / (7 * 86400) * 100
        line = elapsed + lc.get('pace_margin_pct', 10)
        if used > line:
            return f"페이스 초과(쓴 {used:.0f}% > 선 {line:.0f}%) — 새 큰 일은 다른 줄로"
        return f"여유(쓴 {used:.0f}% ≤ 선 {line:.0f}%)"
    return '리셋 시각 모름 — 남은 양만 보고 판단'


def status(notify=False):
    cfg, rows = load()
    t = now()
    print(f"# 연산 계기판 {t:%Y-%m-%d %H:%M} KST")
    state = {}
    for lane in ('A', 'B', 'C', 'D'):
        used, why, lr, nr = gauge(lane, cfg, rows, t)
        adv = advice(lane, used, lr, nr, cfg, t)
        state[lane] = (used, adv)
        nxt = f"{nr:%m/%d(%a) %H:%M}" if nr else cfg['lanes'][lane]['reset'].get('note', '?')
        print(f"- {lane} {cfg['lanes'][lane]['name']}: 남은 약 {100 - used:.0f}% · 다음 리셋 {nxt} · {adv} [{why}]")
    gpt = cfg['lanes']['GPT']
    g = tool_read(t, 'GPT')
    if g:
        print(f"- GPT 아스트라: 남은 {100 - g['used']:.0f}% · 다음 리셋 {g['reset'][5:16]} [실측 {g['at'][5:16]}, {g['by']}]")
    print(f"- GPT: 계속 쓰기 — 목표 {gpt.get('goal', '주간 70%↑')}" + (' — until 지남, C로' if t.date().isoformat() > gpt['until'] else ''))
    if 'GROK' in cfg['lanes']:
        try:
            gl = json.load(open(os.path.join(ROOT, 'core/ops/probe_grok.json'), encoding='utf-8')).get('logged_in')
        except Exception:
            gl = None
        print(f"- 그록 CLI: {'로그인 됨 — 일감 통로 to grok' if gl else '로그인 전(12/13 07:10 서버가 기기 코드 텔레그램)'}")
    api = cfg['lanes']['API']
    usd = api_spent(t)
    print(f"- API: 이달 {('%.1f$' % usd) if usd is not None else '장부 확인'} / {api['month_usd']}$ (경보 하루 {api['alert_day_usd']}$·달 {api['alert_month_usd']}$)")
    if notify:
        alert(cfg, rows, state, t)
    return state


def alert(cfg, rows, state, t):
    a = cfg['alerts']
    sent = {r['lane']: r['step'] for r in rows if r.get('type') == 'alert'}
    for lane, (used, adv) in state.items():
        left = 100 - used
        if left > a['first_pct']:
            continue
        step = int((a['first_pct'] - left) // a['step_pct'])  # 15→0, 10→1, 5→2, 0→3
        if sent.get(lane, -1) >= step:
            continue
        os.makedirs(OUT, exist_ok=True)
        p = os.path.join(OUT, f"{t:%Y%m%d-%H%M}-사용량-{lane}.md")
        with open(p, 'w', encoding='utf-8') as f:
            f.write(f"# 사용량 알림 — {cfg['lanes'][lane]['name']}\n남은 약 {left:.0f}%. {adv}\n")
        add({'at': t.isoformat(), 'type': 'alert', 'lane': lane, 'step': step, 'left': round(left, 1)})
        print(f"  → 알림 {os.path.relpath(p, ROOT)}")


ROUTE = {
    '판단': ['A'], '대화': ['A'], '화면': ['A', 'B'], '종합': ['A'],
    '코드': ['B', 'A'], '검수': ['C', 'GPT', 'D', 'B', 'A'], '게임': ['B'], '시험': ['B', 'A'],
    '조사': ['C', 'B', 'A'], '초안': ['C', 'D', 'API', 'B', 'A'], '수집': ['CODE', 'C', 'B'], '교차': ['C', 'GPT', 'D', 'B'],
    '코드검토': ['C', 'GPT', 'D', 'B', 'A'],
    '반복틀': ['API', 'D', 'B'], '기계': ['CODE'],
}
# 남은 양 기준 나누기(12/9 B — hq 일감 'D줄 길 열기' 2): 이 일들은 순서표 첫 줄보다 남은 양이 SPREAD_PT%p 넘게 많은 줄
# (A·D·API·CODE 빼고)이 있으면 그 줄로 보낸다(같으면 순서표 앞 줄). 조사는 웹 검색 주특기라 제미나이(C) 고정 — 나누지 않음(12/9 검토 반영).
# 12/9 05:20 석스님 "안티그래비티는 제미나이류를 더 쓰도록 … 거기서 소넷을 쓸 거면 걍 api로 우리 소넷 쓰고" → D(Antigravity 안 Claude)는
# 순서표에서 빼고 비상용으로만: 그 일의 줄이 다 막혔고 A·B·API가 모두 막혔을 때(EMERGENCY_D). 초안·검수·코드검토는 제미나이(C)·GPT 먼저.
SPREAD = ('초안', '검수', '코드검토')
SPREAD_PT = 15
HOW = {'D': "Antigravity 안 Claude(구독, 12/10 '여차하면 바로') — core/agents/tasks/req/<id>.json에 to: \"claude\"(model opus|sonnet, files [...]) — 결과 out/<id>.claude.{json,md}, 커밋 안 함",
       'C': "core/agents/tasks/req/<id>.json에 to: \"gemini\"(model neon|carbon|hydrogen|orchestrator 또는 kind로 기본값 — core/agents/tasks/MODELS.md)"}
NO_D = ('수집', '기계', '게임')   # 비상이어도 D로 안 보내는 일(코드·게임 앱 작업)


def api_blocked(cfg, t):
    """서버 API가 막혔나 — 이달 쓴 달러가 달 경보선(alert_month_usd) 이상. 장부를 못 읽으면 막히지 않은 것으로."""
    api = cfg['lanes'].get('API') or {}
    usd = api_spent(t)
    try:
        k = json.load(open(os.path.join(ROOT, 'core/ops/keyhealth.json'), encoding='utf-8'))['keys']
        if all(k[e]['status'] in ('blocked', 'bad') for e in ('ANTHROPIC_API_KEY', 'ANTHROPIC_API_KEY_B')):
            return True   # 장부에 돈이 남아 보여도 쓸 키가 없으면 막힌 것
    except Exception:
        pass
    if usd is None:
        return False
    return usd >= float(api.get('alert_month_usd') or api.get('month_usd') or 1e9)


def blocked(state, lane):
    adv = (state.get(lane) or (0, ''))[1]
    return adv.startswith('바닥') or adv.startswith('페이스 초과')


def pick(kind):
    if kind not in ROUTE:
        sys.exit(f"일 종류: {'|'.join(ROUTE)}")
    state = status()
    cfg, _ = load()
    t = now()
    ok = []
    api_off = api_blocked(cfg, t)
    for lane in ROUTE[kind]:
        if lane == 'GPT' and t.date().isoformat() > cfg['lanes']['GPT']['until']:
            continue
        if lane == 'API' and api_off:
            continue
        if lane in state:
            used, adv = state[lane]
            if adv.startswith('바닥') or (adv.startswith('페이스 초과') and lane != ROUTE[kind][-1]):
                continue
        ok.append(lane)
    abx = blocked(state, 'A') and blocked(state, 'B') and api_off
    # 12/10 03:03 석스님 "여차하면 이거 바로바로 써.. 어차피 써야 할 토큰인데" — 순서표 줄이 다 막히면 A·B·API를 기다리지 않고 바로 D
    if not ok and kind not in NO_D and 'D' in state and not state['D'][1].startswith('바닥'):
        print(f"\n→ {kind}: D ({cfg['lanes']['D']['name']}) — 순서표 줄이 다 막힘 → 바로 D — 통로 {HOW['D']}")
        return 'D'
    if not ok:
        return print(f"\n→ {kind}: 다 막힘 — 확신 80 규칙대로 전략실이 판단(미루기·쪼개기·API로)"
                     + ' · D도 바닥이거나 D로 안 보내는 일')
    lane, why = ok[0], ''
    if kind in SPREAD:
        spare = [(100 - state[x][0], x) for x in ok if x in state and x not in ('A', 'D')]
        if spare and lane in state:
            best_left, best = max(spare, key=lambda x: (x[0], -ok.index(x[1])))
            if best != lane and best_left - (100 - state[lane][0]) > SPREAD_PT:
                why = f" — 남은 양으로 나눔({lane} {100 - state[lane][0]:.0f}% < {best} {best_left:.0f}%)"
                lane = best
    print(f"\n→ {kind}: {lane} ({cfg['lanes'][lane]['name']}){why} — 통로 {HOW.get(lane) or cfg['lanes'][lane].get('channel', '이 대화')}")
    return lane


def main(a):
    if not a or a[0] == 'status':
        return status('--notify' in a)
    t = now().isoformat()
    if a[0] == 'pick' and len(a) > 1:
        return pick(a[1])
    if a[0] == 'read' and len(a) >= 3:
        cfg, rows = load()
        est = gauge(a[1], cfg, rows, now())[0]
        row = {'at': t, 'type': 'read', 'lane': a[1], 'used': float(a[2]), 'est': round(est, 1)}
        print(f"맞춰 보기 {a[1]}: 추정 쓴 {est:.0f}% → 실측 {float(a[2]):.0f}% (차이 {float(a[2]) - est:+.0f}%p — 크면 CAPACITY.md 눈금을 고친다)")
        if '--by' in a:
            row['by'] = a[a.index('--by') + 1]
        add(row)
        if '--reset' in a:
            dw, hm = a[a.index('--reset') + 1].split()
            cfg = json.load(open(CFG, encoding='utf-8'))
            cfg['lanes'][a[1]]['reset'] = {'dow': DOW[dw[0]], 'time': hm, 'note': f'{dw} {hm} KST'}
            json.dump(cfg, open(CFG, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        return print('기록함', row)
    if a[0] == 'spend' and len(a) >= 4:
        row = {'at': t, 'type': 'spend', 'lane': a[1], 'pct': float(a[2]), 'work': a[3]}
        add(row)
        return print('기록함', row)
    print(__doc__)


if __name__ == '__main__':
    main(sys.argv[1:])
