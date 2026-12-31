#!/usr/bin/env python3
"""lint_fresh.py 시험 — 12/25에 실제로 난 두 고장의 옛 모양을 잡고, 고친 지금 모양은 그냥 두는지.
옛 판은 얕은 사본의 git 기록에 없어 지금 파일을 고치기 전 모양으로 되돌려 만든다(고친 줄은 파일에 적힌 12/25 설명 기준)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lint_fresh as F  # noqa: E402

N = [0]


def ok(name, cond, got=None):
    N[0] += 1
    assert cond, (name, got)


def rules(src):
    return [(x['rule'], x['key']) for x in F.scan(src)]


def read(p):
    with open(os.path.join(F.HUB, p), encoding='utf-8') as f:
        return f.read()


def back(src, new, old):
    assert src.count(new) == 1, ('되돌릴 자리를 못 찾음', src.count(new), new[:60])
    return src.replace(new, old)


# 1. 실제 고장 둘 — 고치기 전 모양은 잡고, 지금 모양은 안 잡는다
eia = read('core/data/feed_eia.py')
ok('feed_eia 지금 것은 통과', rules(eia) == [], rules(eia))
i, j = eia.index("        if status['ok']:   #"), eia.index("        res['tried'] = t\n")
old = eia[:i] + "        res['made'] = t\n" + eia[j + len("        res['tried'] = t\n"):]
ok('feed_eia 옛 모양(늘 made)을 잡음', rules(old) == [('A', 'made')], rules(old))

lines = read('core/thesis/lines.py')
i, j = lines.index("            if sp and not str(sp['series']).startswith('fred:'):"), lines.index("        _RC[name] = with_back(name, rows)\n")
old = lines[:i] + "            if sp:\n                rows = list(numfill.load_rows(sp['series'], '9999-12-31')[0])\n" + lines[j:]
ok('lines.raw_rows 옛 모양을 잡음', any(x['rule'] == 'B1' and x['func'] == 'raw_rows' for x in F.scan(old)), F.scan(old))

num = read('core/brief/tools/numfill.py')
ok('numfill 지금 것은 통과', not [x for x in F.scan(num) if x['rule'].startswith('B')], F.scan(num))
old = back(num, "since=(end - dt.timedelta(days=420))", "since=(dt.date.fromisoformat(asof) - dt.timedelta(days=420))")
ok('load_rows의 뒤집히는 창(뿌리)을 잡음', ('B2', 'get_series') in rules(old), rules(old))

# 2. 모양마다
HEAD = """
import json
def run(p, urls):
    old, got, now = load(p), {}, now_kst().isoformat()
    for u in urls:
        try:
            got[u] = fetch(u)
        except Exception as e:
            print(e)
"""
TAIL = "    json.dump(doc, open(p, 'w'))\n"
ok('묶음 안 새 시각', rules(HEAD + "    doc = {'made': now, 'rows': got}\n" + TAIL) == [('A', 'made')])
ok('바로 부른 시각', rules(HEAD + "    doc = {'updated': dt.datetime.now(KST).isoformat()}\n" + TAIL) == [('A', 'updated')])
ok('update로 적음', rules(HEAD + "    doc = {}\n    doc.update(at=now)\n" + TAIL) == [('A', 'at')])
ok('받은 것이 있을 때만', rules(HEAD + "    doc = dict(old)\n    if got:\n        doc['made'] = now\n" + TAIL) == [])
ok('못 받으면 먼저 나감', rules(HEAD + "    if not got:\n        return 1\n    doc = {'made': now}\n" + TAIL) == [])
ok('고르는 꼴', rules(HEAD + "    doc = {'made': now if got else old['made']}\n" + TAIL) == [])
ok('상태 기록(ok 칸)', rules(HEAD + "    doc = {'at': now, 'ok': bool(got)}\n" + TAIL) == [])
ok('tried는 괜찮음', rules(HEAD + "    doc = {'tried': now}\n" + TAIL) == [])
ok('확인한 줄', rules(HEAD + "    # fresh-ok: 값마다 날짜가 따로 있음\n    doc = {'made': now}\n" + TAIL) == [])
ok('실패를 다시 던짐', rules(HEAD.replace('print(e)', 'raise') + "    doc = {'made': now}\n" + TAIL) == [])
ok('좁은 예외는 뺌', rules(HEAD.replace('Exception', 'ValueError') + "    doc = {'made': now}\n" + TAIL) == [])
ok('저장 안 하는 함수는 뺌', rules(HEAD + "    doc = {'made': now}\n    return doc\n") == [])
ok('빈 날짜', rules("get_daily(['SPY'], since='')") == [('B1', 'get_daily')])
ok('이름 붙인 앞날', rules("L.get_series(ids, asof='9999-12-31')") == [('B1', 'get_series')])
ok('정렬용 앞날은 뺌', rules("x = d.get('until', '9999-12-31')\ny = sorted(a, key=lambda r: r or '9999')") == [])
ok('FRED가 정한 값은 뺌', rules("fred('release/dates', realtime_end='9999-12-31')") == [])
ok('오늘로 자른 창', rules("def f(asof):\n    return get_series(i, since=(min(date.fromisoformat(asof), today()) - timedelta(days=9)).isoformat())") == [])

# 3. 저장소 — 이미 본 것 말고 새로 생긴 것이 없어야 한다
got, bad = F.run(F.HUB)
ok('모든 파일을 읽음', not bad, bad)
ok('새로 걸린 것 없음', F.main([]) == 0)
print(f'lint_fresh 시험 {N[0]}개 통과 · 지금 저장소에서 걸린 것 {len(got)}건(모두 이미 본 것)')
