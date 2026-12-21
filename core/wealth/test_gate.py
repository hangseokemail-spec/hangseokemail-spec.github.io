#!/usr/bin/env python3
"""매수·매도 알림 문 시험 (2026-12-22) — 닫힌 문에서는 어떤 길로도 '사자·줄이자·할 일'이 휴대폰으로 나가지 않아야 한다. 가짜 종목만.

  python3 core/wealth/test_gate.py
"""
import datetime as dt, json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ['WEALTH_GATE_FILE'] = '/없는/파일.json'   # 못 읽음 = 닫힘
import wbase as B  # noqa: E402
import alert_gate as AG  # noqa: E402
import push as PU  # noqa: E402
import trigger_watch as TW  # noqa: E402

N = 0


def ok(c, what):
    global N
    if not c:
        raise SystemExit(f'실패: {what}')
    N += 1


BAD = ('사자', '줄이자', '할 일', '→', '덜', '판다', '산다')
T0 = dt.datetime(2026, 12, 22, 6, 4, tzinfo=B.KST)


def clean(s):
    return not any(b in str(s) for b in BAD)


def main():
    tmp = tempfile.mkdtemp()
    L, hub = os.path.join(tmp, 'L'), os.path.join(tmp, 'H')
    os.makedirs(os.path.join(L, 'wealth')); os.makedirs(os.path.join(hub, 'core', 'b', 'inbox'))
    base = {'side': 'sell', 'account': 'acc1', 'action': 'acc1 AAA 8→4% 절반 줄이자', 'level': 'strong', 'basis': '근거: 절반 덜기'}
    trs = [dict(base, id='t-new', target='AAA', cond={'type': 'price_below', 'value': 285}),
           dict(base, id='t-old', target='AAA', cond={'type': 'price_below', 'value': 290}, state='발동', fired_at='2026-12-20T03:00+09:00'),
           dict(base, id='t-far', target='AAA', cond={'type': 'price_below', 'value': 100})]
    json.dump({'triggers': trs}, open(os.path.join(L, 'wealth', 'triggers.json'), 'w'))
    q = {'px': {'AAA': 282.0}, 'bars': {}, 'ind': {}, 'eps': {}}
    r = TW.run(L, hub, tmp, t=T0, q=q)
    st = {x['id']: x for x in TW.load_triggers(L)[1]}
    ok(r['fired'] == [] and r['repeat'] == [] and r['need'] == ['t-new'], '닫힌 문: 발동·다시 알림 없음, 확인 필요 1')
    ok(st['t-new']['state'] == AG.NEED and st['t-old']['state'] == AG.NEED and st['t-far'].get('state', '대기') == '대기', '상태가 확인 필요로')
    ok(clean(st['t-new']['say_now']), '화면 말에 할 일 없음')
    A = B.read_jsonl(os.path.join(L, 'wealth', 'alerts.jsonl'))
    ok(len(A) == 1 and clean(A[0]['title'] + A[0]['push'] + A[0]['tg']) and '할 일' in A[0]['held']['push'], '중립 문구 한 줄, 원래 문구는 held에')
    ok(not os.listdir(os.path.join(hub, 'core', 'b', 'inbox')), 'B 실행기 깨우는 편지 없음')
    ok(TW.run(L, hub, tmp, t=T0, q=q)['need'] == [], '같은 것은 다시 알리지 않음')
    # 손으로 적었거나 문이 생기기 전에 쌓인 줄도 보내기 직전에 걸림
    for rec in ({'id': 'raw', 'kind': 'trigger', 'title': '걸어 둔 트리거 발동 — AAA', 'push': '할 일: 절반 줄이자', 'tg': '줄이자 — AAA', 'loud': True, 'level': 'strong'},
                {'id': 'again', 'kind': 'trigger', 'title': '다시 알림(1/3) — 걸어 둔 트리거 AAA', 'push': '할 일: 8→4%'},
                {'id': 'qa1', 'kind': 'qa', 'title': '답이 왔어요', 'push': '답이 왔어요'}):
        B.append_jsonl(os.path.join(L, 'wealth', 'alerts.jsonl'), {'at': B.stamp(T0), 'send_at': B.stamp(T0), **rec})
    D, _ = PU.due(L, T0)
    ids = {a.get('id'): a for a in D}
    ok('again' not in ids and 'raw-need' in ids and 'qa1' in ids, '다시 알림은 빠지고 다른 알림은 그대로')
    ok(clean(PU.tg_text([ids['raw-need']])) and clean(json.dumps(PU.payload_of(ids['raw-need']), ensure_ascii=False)) and not ids['raw-need']['loud'], '텔레그램·앱 푸시 본문에 매수·매도 문구 없음')
    ok('앱에서 확인' in ids['qa1']['push'], '답은 왔다는 것만')
    W = ('AAA', '사자', '팔', '줄이', '매수', '매도', '절반', '정리', '담')
    for k in ('judgment', 'pick', 'stance', 'qa', 'port', 'system', 'cal', 'earn', 'turn', 'stock', 'top', 'bottom', 'near', 'vote', 'pledge', '모르는것', None):
        g = AG.guard({'id': 'z', 'kind': k, 'name': 'AAA', 'title': 'AAA 절반 매도', 'push': 'AAA 정리하고 BBB 담자', 'tg': 'AAA 줄이자', 'loud': True, 'left': ['AAA 매도']}, T0)
        s = (PU.tg_text([g], True) + json.dumps(PU.payload_of(g), ensure_ascii=False) + PU.said_of(g)).replace('사고팔지 마세요', '')
        ok(not any(w in s for w in W) and not g['loud'], f'닫힌 문: {k} 글에 종목·매수·매도 말 없음 ({s})')
    sent = []
    json.dump({'tg_again': [{'at': B.stamp(T0), 'text': '줄이자 AAA'}]}, open(os.path.join(L, 'wealth', 'turn', 'push_state.json') if os.path.isdir(os.path.join(L, 'wealth', 'turn')) else (os.makedirs(os.path.join(L, 'wealth', 'turn')) or os.path.join(L, 'wealth', 'turn', 'push_state.json')), 'w'))
    PU.send(L, tmp, tg=lambda s: sent.append(s) or 'ok', t=T0)
    ok(sent and all(clean(s) for s in sent), '예약된 한 번 더도 나가지 않음')
    print(f'알림 문 시험 {N}개 통과')


if __name__ == '__main__':
    main()
