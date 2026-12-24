import json,sys
H='/home/user/hangseokemail-spec.github.io/core/design/study/elements/'
def put(c):
    c={**dict(date="2026-12-23",seen=True,art="인기",demo="demo.html",by="Y팀 오퍼스",rebuild=None),**c}
    json.dump(c,open(H+c['id']+'/card.json','w'),ensure_ascii=False,indent=1)
