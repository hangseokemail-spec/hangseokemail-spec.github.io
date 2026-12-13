#!/usr/bin/env python3
"""numlink_check 시험 — Astra 8절 ①의 실제 사례 모양 셋(배/억 달러 · %값 바뀜 · 명/18)이 실패로 잡히는지,
같은 카드를 바르게 이은 판은 실패 0인지, 창간호·견본이 실패 0인지 본다. 외부 패키지 없음.
    python3 core/seokonomy/tools/numlink_check_test.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numlink_check as NC  # noqa: E402

ROOT = NC.ROOT
CARD_CW = 'card:report:cw01#'
CARD_FED = 'card:report:fed01#'


def nums_cw():  # 사례 1 — 코어위브 카드: 설비투자 390억 달러, 매출의 2.9배
    return {
        'n1': {'v': '390', 'unit': '억달러', 'd': '390억달러', 'asof': '2026-12-04', 'src': 'DS · AI의 약한 고리',
               'label': '코어위브 26년 CapEx 가이던스 370~390억달러 — 매출 중간값의 약 2.9배', 'tok': CARD_CW + '1'},
        'n2': {'v': '2.9', 'unit': '배', 'd': '2.9배', 'asof': '2026-12-04', 'src': 'DS · AI의 약한 고리',
               'label': '코어위브 26년 CapEx ÷ 매출 중간값', 'tok': CARD_CW + '2'},
    }


def nums_fed():  # 사례 2·3 — FOMC 카드: 목표 상단 4.375% · 하단 4.125% · 투표 위원 18명 · 반대 8명
    src, asof = '연준 성명', '2026-12-10'
    return {
        'n3': {'v': 4.375, 'unit': '%', 'd': '4.375%', 'fmt': 'num2', 'asof': asof, 'src': src,
               'label': '연방기금금리 목표 상단', 'tok': CARD_FED + '1'},
        'n4': {'v': 4.125, 'unit': '%', 'd': '4.125%', 'fmt': 'num2', 'asof': asof, 'src': src,
               'label': '연방기금금리 목표 하단', 'tok': CARD_FED + '2'},
        'n5': {'v': 18, 'unit': '명', 'd': '18명', 'fmt': 'num0', 'asof': asof, 'src': src,
               'label': 'FOMC 점도표 제출 위원 수', 'tok': CARD_FED + '3'},
        'n6': {'v': 8, 'unit': '명', 'd': '8명', 'fmt': 'num0', 'asof': asof, 'src': src,
               'label': '금리 동결에 반대한 위원', 'tok': CARD_FED + '4'},
    }


def issue(texts, nums):
    return {'date': '2026-12-12', 'asof': '2026-12-11', 'depth': {'facts': [{'text': t} for t in texts]}, 'nums': nums}


def rules(items):
    return sorted({f['rule'] for f in items})


CASES = [
    # (이름, 글, nums, 실패가 나와야 하나)
    ('사례1 배→억 달러(배를 뜻했는데 390억 달러가 이어짐)',
     ['코어위브는 올해 설비투자 가이던스가 매출의 약 {{n1}}배다.'], nums_cw(), True),
    ('사례1 변형(단위 없이 2.9배 자리)',
     ['코어위브 설비투자 가이던스는 매출 중간값의 약 {{n1}}이다.'], nums_cw(), None),
    ('사례2 %값 바뀜(상단 자리에 하단 4.125%)',
     ['연준이 정한 금리 상단은 {{n4}}이다.'], nums_fed(), True),
    ('사례2 두 값 맞바꿈(상단↔하단)',
     ['금리 범위의 상단은 {{n4}}, 하단은 {{n3}}이다.'], nums_fed(), True),
    ('사례3 명/18(반대 8명 자리에 18명)',
     ['이번 회의에서 금리 동결에 반대한 위원은 {{n5}}이었다.'], nums_fed(), True),
    ('사례3 변형(% 값에 명)',
     ['이번 회의에서 반대한 위원은 {{n3}}명이었다.'], nums_fed(), True),
    ('대상 바뀜(오라클 자리에 브로드컴 값)',
     ['한 주 동안 오라클 {{n7}}로 밀렸다.'],
     {'n7': {'v': 10.6, 'unit': '%', 'd': '+10.60%', 'fmt': 'pct2', 'label': 'AVGO', 'tok': 'px:AVGO|d5|pct2',
             'asof': '2026-12-11', 'src': '야후(시세 풀)'}}, True),
    ('부호 바뀜(+값인데 내렸다)',
     ['브로드컴은 한 주 {{n7}} 내렸다.'],
     {'n7': {'v': 10.6, 'unit': '%', 'd': '+10.60%', 'fmt': 'pct2', 'label': 'AVGO', 'tok': 'px:AVGO|d5|pct2',
             'asof': '2026-12-11', 'src': '야후(시세 풀)'}}, True),
    ('구간 바뀜(하루 자리에 한 주 값)',
     ['금요일 브로드컴이 하루 {{n1}} 올랐다.'],
     {'n1': {'v': 10.6, 'unit': '%', 'd': '+10.60%', 'fmt': 'pct2', 'label': 'AVGO', 'tok': 'px:AVGO|d5|pct2',
             'asof': '2026-12-11', 'src': '야후(시세 풀)'},
      'n12': {'v': 8.72, 'unit': '%', 'd': '+8.72%', 'fmt': 'pct2', 'label': 'AVGO', 'tok': 'px:AVGO|d1|pct2',
              'asof': '2026-12-11', 'src': '야후(시세 풀)'}}, True),
    ('여러 문맥(같은 값을 배·명으로)',
     ['코어위브는 매출의 {{n2}}배를 쓴다.', '위원은 {{n2}}명이다.'], nums_cw(), True),
    ('없는 키', ['금리 상단은 {{n99}}이다.'], nums_fed(), True),
    # 바르게 이은 판 — 실패 0이어야 한다
    ('바른 판 1(코어위브)',
     ['코어위브 올해 설비투자 가이던스는 {{n1}}로 매출의 {{n2}}이다.'], nums_cw(), False),
    ('바른 판 2(FOMC)',
     ['금리 범위의 상단은 {{n3}}, 하단은 {{n4}}이다.', '위원 {{n5}} 가운데 금리 동결에 반대한 위원은 {{n6}}이었다.'],
     nums_fed(), False),
    ('바른 판 3(시세)',
     ['금요일 브로드컴이 하루 {{n12}} 올랐고 한 주로는 {{n1}} 올랐다.'],
     {'n1': {'v': 10.6, 'unit': '%', 'd': '+10.60%', 'fmt': 'pct2', 'label': 'AVGO', 'tok': 'px:AVGO|d5|pct2',
             'asof': '2026-12-11', 'src': '야후(시세 풀)'},
      'n12': {'v': 8.72, 'unit': '%', 'd': '+8.72%', 'fmt': 'pct2', 'label': 'AVGO', 'tok': 'px:AVGO|d1|pct2',
              'asof': '2026-12-11', 'src': '야후(시세 풀)'}}, False),
]


def main():
    bad = 0
    for name, texts, nums, want_fail in CASES:
        fails, warns = NC.check(issue(texts, nums))
        if want_fail is None:
            ok = bool(fails or warns)
            verdict = '잡음(경고 이상)' if ok else '놓침'
        else:
            ok = bool(fails) == want_fail
            verdict = ('실패로 잡음' if fails else '놓침') if want_fail else ('실패 0' if not fails else '오탐')
        bad += 0 if ok else 1
        print(f"{'통과' if ok else '틀림'} · {name} → {verdict} · 실패 {len(fails)} {rules(fails)} · 경고 {len(warns)} {rules(warns)}")
        for f in fails[:3]:
            print(f"      실패 {f['rule']} {f['tok']}: {f['why']}")
    for p in ('core/seokonomy/issues/2026-12-12.json', 'seokonomy-v2/sample-2026-12-12.json'):
        full = os.path.join(ROOT, p)
        if not os.path.exists(full):
            continue
        with open(full, encoding='utf-8') as f:
            fails, warns = NC.check(json.load(f))
        ok = not fails
        bad += 0 if ok else 1
        print(f"{'통과' if ok else '틀림'} · 실제 판 {p} → 실패 {len(fails)} · 경고 {len(warns)}")
    # 창간호를 일부러 뒤섞기 — 넷 다 실패로 잡혀야 한다
    full = os.path.join(ROOT, 'core/seokonomy/issues/2026-12-12.json')
    if os.path.exists(full):
        with open(full, encoding='utf-8') as f:
            d = json.load(f)
        s = d['story']['delta']
        s[0] = s[0].replace('{{n1}}', '{{X}}').replace('{{n2}}', '{{n1}}').replace('{{X}}', '{{n2}}')  # 브로드컴↔오라클
        s[1] = s[1].replace('한 주 {{n4}} 움직여 {{n5}}로', '한 주 {{n5}} 내렸고 {{n4}}로')  # 10년물 변화↔수준
        b = d['depth']['indepth']['body']
        b[0] = b[0].replace('하루 {{n12}}', '하루 {{n1}}')  # 하루 자리에 한 주 값
        v = d['verdict']['axes'][0]
        v['dist'] = v['dist'].replace('지금 {{n14}}, 한 주 {{n13}}', '지금 {{n13}}, 한 주 {{n14}}')  # 스프레드 수준↔변화
        fails, warns = NC.check(d)
        got = {(f['tok'], f['path']) for f in fails}
        want = {('{{n2}}', 'story.delta[0]'), ('{{n5}}', 'story.delta[1]'), ('{{n1}}', 'depth.indepth.body[0]'),
                ('{{n14}}', 'verdict.axes[0].dist')}
        ok = want <= got
        bad += 0 if ok else 1
        print(f"{'통과' if ok else '틀림'} · 창간호 뒤섞기 4곳 → 실패 {len(fails)}곳 중 잡힌 것 {len(want & got)}/4"
              + ('' if ok else f' · 놓친 것 {sorted(want - got)}'))
    print('모두 통과' if not bad else f'틀림 {bad}건')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
