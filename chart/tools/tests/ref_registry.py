# 참고 표시 등록부 검사 — chart/data/xsig_registry.json 'ref' 칸이
#   1) 결과 파일(chart/db/turnpts/result_*.json)에서 다시 만든 값과 글자 하나까지 같은지(손으로 고친 숫자 없음),
#   2) 참고 기준(ref_final.md 1절, xref.CRIT)을 통과한 신호 = 표시 다섯(buy_ref 1 + hold_ref 4) + 표시 안 함 shock_vol_up 뿐인지,
#   3) 판정 신호 상태가 judge_ok 안인지(밖이면 자동 내림 — 그때는 이 검사가 알려 줌),
#   4) 표시 종류의 원식이 모두 xref.FUNCS에 있고 원식 파일(turnpts_buy·turnpts_buy2)에서 불러오는지.
# 실행: python3 chart/tools/tests/ref_registry.py (1초 안)
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import xref as XR

fail = []


def ok(c, msg):
    print(('  통과 ' if c else '  실패 ') + msg)
    if not c:
        fail.append(msg)


reg = XR.registry()
cur = reg.get('ref') or {}
new = XR.registry_ref(reg)
ok(json.dumps(cur, ensure_ascii=False, sort_keys=True) == json.dumps(new, ensure_ascii=False, sort_keys=True),
   '등록부 ref 칸 = 결과 파일에서 다시 만든 값(python3 chart/tools/xref.py --registry)')

R = XR._results()
passed = sorted(s for s, (fn, o) in R.items() if XR.passes(o)[0])
shown = sorted(XR.KINDS['buy_ref'] + XR.KINDS['hold_ref'])
ok(passed == sorted(shown + ['shock_vol_up']), f'참고 기준 통과 {len(passed)}개 = 표시 {len(shown)} + shock_vol_up — {passed}')
ok(XR.passes(R['panic_rebound_loser'][1])[1] > 0 and all(XR.passes(R[s][1])[1] < 0 for s in XR.KINDS['hold_ref']),
   '부호: buy_ref(panic) 위 장벽 먼저 +, hold_ref 넷 모두 −')
ok([x['id'] for x in cur.get('not_shown', [])] == ['shock_vol_up'], '표시 안 함 = shock_vol_up 하나(사유 칸 있음)')

st = {s.get('id'): s.get('status') for s in reg.get('signals', [])}
for it in cur.get('items', []):
    ok(st.get(it['judge']) in it['judge_ok'], f"{it['id']} 판정 신호 {it['judge']} 상태 {st.get(it['judge'])} ∈ {it['judge_ok']}(밖이면 자동 내림)")
    ok(it['src'] == XR.KINDS[it['id']], f"{it['id']} 원식 명단 = xref.KINDS")
for k, ids in XR.KINDS.items():
    for s in ids:
        f = XR.FUNCS.get(s)
        ok(f is not None and f.__module__ in ('turnpts_buy', 'turnpts_buy2'), f'{s} 원식을 {getattr(f, "__module__", "?")}에서 불러 씀(복사 없음)')
ok(reg.get('ref_display') in ('on', 'off'), f"ref_display = {reg.get('ref_display')}")

print('결과:', '모두 통과' if not fail else f'실패 {len(fail)}건')
sys.exit(1 if fail else 0)
