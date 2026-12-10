#!/usr/bin/env python3
"""자산관리사 걸어 둔 트리거 감시 (JUDGE.md 9절, 석스님 12/10 13:41 — 서버 코드, 토큰 0).

"어느 레인지에 오면 그렇게 하세요 라고 사전에 트리거와 행동 요령을 알려주고 … 발동해서 실제 행동을 해야 할 때가 오면
여기, 텔레그램, 앱 모두 알림을 줘. 도저히 모를 수가 없게"

  python3 core/wealth/trigger_watch.py run --ledger <seoks-ledger> --data /srv/seoks/state/radar-data [--hub <허브>] [--dry]
    미국 장중 15분마다·장외 하루 2번(jobs.json wealth-trigger-watch).

장부 wealth/triggers.json (판단 쪽이 씀):
  {"triggers": [{"id", "target": "티커|vix|a50|fg|top_score", "cond": {…}, "action": "어느 계좌에서 무엇을 몇 %→몇 %",
                 "until": "YYYY-MM-DD", "basis": "근거", "release": {…}?, "level": "strong|mid", "state": "대기|발동|해제|만료"}]}
  cond / release 모양(type):
    price_above {value} · price_below {value} · price_range {lo, hi} — 가격(장중이면 공동 시세 풀 장중 값, 아니면 마지막 종가)
    ma_gap {ma: 50|200, op: ">="|"<=", value: %} — 이동평균 이격
    from_high {value: %} — 52주 고점 대비 value% 이상 내려옴
    indicator {op, value} — target이 vix·a50(S&P500 50일선 위 %)·fg(공포탐욕)·top_score(Picker 꼭지 점수)일 때
    eps_cut {value: %} — EPS 추정 30일 하향(실적 숫자 — 레이더 카드 칸은 다음 판)
발동 → state '발동'·fired_at, 장부 wealth/alerts.jsonl에 강 알림(웹 푸시 본문에 행동까지), 텔레그램(push.py — 강은 한 번 더),
       공개 hq inbox `*-wealth-행동알림.md`(id만 — 수신기가 PushNotification). '봤음'(POST /api/wealth/ack)을 누를 때까지 하루 한 번 다시(최대 3일).
대기 중 release에 닿으면 '해제', until이 지나면 '만료'.
"""
import argparse, datetime as dt, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wbase as B  # noqa: E402
import turn_alert as T  # noqa: E402

IND = ('vix', 'a50', 'fg', 'top_score')
REPEAT_DAYS = 3


def load_triggers(L):
    j = B.load(os.path.join(L, 'wealth', 'triggers.json'), {}) or {}
    return j, (j.get('triggers') if isinstance(j, dict) else j) or []


def cmp(op, a, b):
    return a >= b if op in ('>=', '>', 'ge', '이상') else a <= b


def check(cond, target, q):
    """→ (닿음 True/False/None(자료 없음), 지금 값 설명)."""
    if not cond:
        return None, ''
    ty = cond.get('type')
    try:
        if target in IND:
            v = q['ind'].get(target)
            if v is None:
                return None, ''
            return cmp(cond.get('op', '>='), float(v), float(cond['value'])), f'{target} {v:g}'
        px, cl = q['px'].get(target), T.closes(q['bars'].get(target) or [])
        if ty in ('price_above', 'price_below', 'price_range'):
            if px is None:
                return None, ''
            if ty == 'price_above':
                return px >= float(cond['value']), f'{px:g}'
            if ty == 'price_below':
                return px <= float(cond['value']), f'{px:g}'
            return float(cond['lo']) <= px <= float(cond['hi']), f'{px:g}'
        if ty == 'ma_gap':
            n = int(cond.get('ma', 200))
            m = T.sma(cl, n)
            if not m:
                return None, ''
            g = ((px or cl[-1]) / m - 1) * 100
            return cmp(cond.get('op', '>='), g, float(cond['value'])), f'{n}일선 {g:+.1f}%'
        if ty == 'from_high':
            if len(cl) < 20:
                return None, ''
            dd = ((px or cl[-1]) / max(cl[-252:]) - 1) * 100
            return dd <= -abs(float(cond['value'])), f'고점 대비 {dd:.1f}%'
        if ty == 'eps_cut':
            v = q['eps'].get(target)
            if v is None:
                return None, ''
            return v <= -abs(float(cond['value'])), f'EPS 추정 30일 {v:+.1f}%'
    except (KeyError, TypeError, ValueError):
        return None, '조건 모양 틀림'
    return None, ''


def distance(cond, target, q):
    """대기 목록 '지금 거리 %'(가격 조건만) — 화면용."""
    px = q['px'].get(target)
    if px is None or not cond:
        return None
    v = cond.get('value') if cond.get('type') in ('price_above', 'price_below') else None
    if cond.get('type') == 'price_range':
        v = cond.get('hi') if px > float(cond.get('hi', px)) else cond.get('lo')
    try:
        return round((float(v) / px - 1) * 100, 1) if v is not None else None
    except (TypeError, ValueError, ZeroDivisionError):
        return None


def quotes(hub, L, syms, t):
    q = {'px': {}, 'bars': {}, 'ind': {}, 'eps': {}}
    sys.path.insert(0, os.path.join(hub, 'core', 'data'))
    try:
        import prices as P
        r = P.get_daily(syms, since=(t.date() - dt.timedelta(days=400)).isoformat(), app='wealth', allow_fetch=False)
        q['bars'] = {k: list(v) for k, v in r.items()}
        for k, v in q['bars'].items():
            c = T.closes(v)
            if c:
                q['px'][k] = c[-1]
        try:
            lv = P.get_quote(syms, max_age_min=20, app='wealth', allow_fetch=False)
            for k, v in (lv.items() if hasattr(lv, 'items') else []):
                p = v.get('price') if isinstance(v, dict) and not v.get('stale') else None
                if p:
                    q['px'][k] = float(p)
        except Exception:  # noqa: BLE001
            pass
    except Exception as e:  # noqa: BLE001
        print(f'시세 풀 못 읽음: {type(e).__name__}')
    br = B.load(os.path.join(hub, 'core', 'series', 'us_breadth.json'), {}) or {}
    if br.get('data'):
        q['ind']['a50'] = ((br['data'][max(br['data'])] or {}).get('spx') or {}).get('a50')
    q['ind']['top_score'] = ((B.load(os.path.join(hub, 'chart', 'data', 'market_turn.json'), {}) or {}).get('turn') or {}).get('top_score')
    se = (B.load(os.path.join(hub, 'core', 'series', 'us_sentiment.json'), {}) or {}).get('data') or {}
    for k in sorted(se, reverse=True):
        if se[k].get('fg') is not None:
            q['ind']['fg'] = se[k]['fg']
            break
    vb = q['bars'].get('^VIX')
    if vb:
        q['ind']['vix'] = T.closes(vb)[-1]
    est = (B.load(os.path.join(hub, 'core', 'data', 'yf_est.json'), {}) or {}).get('data') or {}
    for s in syms:
        e = ((est.get(s) or {}).get('eps_trend') or {}).get('0y') or {}
        if e.get('current') is not None and e.get('30daysAgo'):
            q['eps'][s] = (e['current'] - e['30daysAgo']) / abs(e['30daysAgo']) * 100
    return q


def run(L, hub, data, dry=False, t=None, q=None):
    t = t or B.now()
    today = t.date().isoformat()
    j, trs = load_triggers(L)
    if not trs:
        print('걸어 둔 트리거: 없음')
        return {'fired': [], 'repeat': []}
    syms = sorted({x.get('target') for x in trs if x.get('target') and x.get('target') not in IND} | {'^VIX'})
    q = q if q is not None else quotes(hub, L, syms, t)
    ack = B.acks(data)
    fired, repeat, loud = [], [], []
    for x in trs:
        st = x.get('state') or '대기'
        tid = str(x.get('id') or '')
        if not tid:
            continue
        if st == '대기':
            if x.get('until') and str(x['until']) < today:
                x.update(state='만료', closed_at=B.stamp(t))
                continue
            rel, _ = check(x.get('release'), x.get('target'), q)
            if rel:
                x.update(state='해제', closed_at=B.stamp(t))
                continue
            hit, now_s = check(x.get('cond'), x.get('target'), q)
            x['distance'] = distance(x.get('cond'), x.get('target'), q)
            x['checked'] = B.stamp(t)
            if not hit:
                continue
            x.update(state='발동', fired_at=B.stamp(t), fired_value=now_s)
            rid = B.alert_id('trigger', tid, 'fire')
            lv = x.get('level') or 'strong'
            rec = {'id': rid, 'at': B.stamp(t), 'send_at': B.stamp(t), 'src': 'trigger_watch', 'kind': 'trigger', 'target': f'trig:{tid}',
                   'trigger': tid, 'level': lv, 'loud': lv == 'strong', 'title': f'걸어 둔 트리거 발동 — {x.get("target")}',
                   'push': T.text(f'{x.get("target")} {now_s} — 미리 걸어 둔 조건에 닿음', x.get('basis') or '',
                                  '', x.get('action') or '', x.get('if_not') or '정해 둔 행동을 미루면 그 구간의 기회·방어를 놓친다'),
                   'url': f'/wealth/#trigger={tid}'}
            if not dry and B.queue_alert(L, rec):
                fired.append(rid)
                if rec['loud']:
                    loud.append(rid)
        elif st == '발동':
            if tid in ack or str(B.alert_id('trigger', tid, 'fire')) in ack:
                if not x.get('acked'):
                    x['acked'] = B.stamp(t)
                continue
            f0 = dt.date.fromisoformat(str(x.get('fired_at'))[:10])
            n = (t.date() - f0).days
            if 1 <= n <= REPEAT_DAYS and x.get('repeated', {}).get(today) is None and t.hour >= 9:
                rid = B.alert_id('trigger', tid, f'again:{today}')
                rec = {'id': rid, 'at': B.stamp(t), 'send_at': B.stamp(t), 'src': 'trigger_watch', 'kind': 'trigger', 'target': f'trig:{tid}',
                       'trigger': tid, 'level': x.get('level') or 'strong', 'loud': False,
                       'title': f'다시 알림({n}/{REPEAT_DAYS}) — 걸어 둔 트리거 {x.get("target")}',
                       'push': f'{x.get("fired_at", "")[:10]}에 발동한 트리거를 아직 확인 안 하셨어요 · 할 일: {x.get("action") or ""} · 앱에서 \'봤음\'을 누르면 멈춤',
                       'url': f'/wealth/#trigger={tid}'}
                if not dry and B.queue_alert(L, rec):
                    repeat.append(rid)
                x.setdefault('repeated', {})[today] = rid
    if loud and not dry:
        B.hq_action_letter(hub, loud, 'trigger_watch', t)
    if not dry:
        if isinstance(j, dict):
            j['triggers'] = trs
            j['watched'] = B.stamp(t)
        else:
            j = {'triggers': trs, 'watched': B.stamp(t)}
        B.write(os.path.join(L, 'wealth', 'triggers.json'), j, mode=0o644)
    print(f'걸어 둔 트리거: {len(trs)}개 · 발동 {len(fired)} · 다시 알림 {len(repeat)}(이름 안 찍음)')
    return {'fired': fired, 'repeat': repeat}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['run'])
    ap.add_argument('--ledger', default='.')
    ap.add_argument('--hub', default=B.HUB)
    ap.add_argument('--data', default='/srv/seoks/state/radar-data')
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    run(os.path.abspath(a.ledger), os.path.abspath(a.hub), a.data, a.dry)


if __name__ == '__main__':
    main()
