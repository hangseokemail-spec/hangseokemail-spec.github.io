#!/bin/bash
# 봇 여럿을 나란히: ./dev/bots8.sh 나갈폴더 "난이도:연속기 …"  (ST, LV 로 바꿈). 한 줄씩 줄여 적는다
O=$1;mkdir -p $O;D=$(dirname $0);export ST=${ST:-8} LV=${LV:-14}
for c in $2;do for h in gaon woong cho;do echo "$h ${c%:*} ${c#*:}";done;done | xargs -P 4 -L 1 bash -c 'DF=$1 timeout 170 node '$D'/bot.js $0 420 $2 > '$O'/$0_$1_$2.txt 2>&1'
for f in $O/*.txt;do python3 - $f <<'P'
import sys,re,json
t=open(sys.argv[1]).read();n=sys.argv[1].split('/')[-1][:-4];m=re.search(r'(끝|시간 끝) (\{.*?\})',t);b=re.findall(r'^([\d.]+) fight\|boss\|4\| ',t,re.M)
e=[l for l in t.split('\n')[-6:] if re.search('Error|error|탈',l) and '404' not in l]
if m:
    j=json.loads(m[2]);print(n,m[1],'%.0f초'%j['t'],'보스 %.0f초'%(j['t']-float(b[0])) if b else '','다침',j['hurt'],'쓰러짐',j['falls'],e)
else:print(n,'못 끝냄',t[-300:])
P
done
