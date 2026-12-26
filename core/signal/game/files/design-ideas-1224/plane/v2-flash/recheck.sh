#!/bin/bash
# 종이비행단 번쩍임을 한 번에 다시 잰다. 쓰는 법: bash recheck.sh <play.html이 있는 폴더> [결과 폴더]
# 휴대폰 24번(약 2분 반), 아이패드 24번(약 3분). 짧게 볼 때는 앞에 LEVELS=0,6 처럼 판(0부터)을 적는다
set -u; SRC=$(cd "$1" && pwd); OUT=${2:-./flash-out}; HERE=$(cd "$(dirname "$0")" && pwd); PORT=${PORT:-3199}; mkdir -p "$OUT"
python3 -m http.server "$PORT" -d "$SRC" >/dev/null 2>&1 & S=$!; trap 'kill $S 2>/dev/null' EXIT; sleep 1
for v in phone:390:844 ipad:820:1180; do IFS=: read -r n w h <<<"$v"; P=()
  for d in 0 1 2; do L=$(python3 -c "import sys;print([[int(l),$d,${SEED:-11}] for l in '${LEVELS:-0,1,2,3,4,5,6,7}'.split(',')])"); node "$HERE/flash-wcag.js" "http://127.0.0.1:$PORT/" "$w" "$h" 1 "$L" > "$OUT/$n-$d.jsonl" 2>&1 & P+=($!); done; wait "${P[@]}"; done
python3 - "$OUT" <<'P'
import sys,json,glob,os
bad=0
for n in ('phone','ipad'):
    W=N=R=0;c=0;over=[]
    for f in sorted(glob.glob(os.path.join(sys.argv[1],n+'-*.jsonl'))):
        for x in open(f):
            try:r=json.loads(x)
            except ValueError:print('오류',f,x[:160]);bad=1;continue
            c+=1;W=max(W,r['worst']);N=max(N,r['net']);R=max(R,r['red'])
            if r['worst']>3:over.append((r['l'],'쉬움 보통 어려움'.split()[r['d']],r['at'],r['worst'],r['net']))
            if r['net']>3 or r['red']>3 or (n=='phone' and r['worst']>3):bad=1
    print(f'{n}: {c}번, 넓게 최대 {W}, 한쪽 최대 {N}, 붉은 번쩍임 최대 {R}')
    for o in over:print('  장면을 볼 곳: %s판 %s %s초, 넓게 %s, 한쪽 %s'%o)
print('다시 볼 것' if bad else '기준 안')
P
