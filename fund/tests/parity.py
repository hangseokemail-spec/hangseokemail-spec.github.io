#!/usr/bin/env python3
"""화면의 calc.js가 파이썬 엔진과 같은 값을 내는지: 모든 회사의 기대수익률을 node로 다시 계산해 견준다. 사용: parity.py <build 폴더>"""
import json, os, subprocess, sys
W = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'web', 'calc.js')
js = """const C=require(process.argv[1]),fs=require('fs'),d=process.argv[2];C.P=JSON.parse(fs.readFileSync(d+'/index.json')).P;let n=0,m=0;
for(const f of fs.readdirSync(d+'/d')){const o=JSON.parse(fs.readFileSync(d+'/d/'+f));if(!o.p)continue;n++;const a=Math.abs(C.irr(o.p,o.mc)-o.er),b=Math.abs(C.value(o.p,.09)/o.sh/o.buy_px-1);m=Math.max(m,a,b/10);if(a>.001||b>.01)console.log('다름',f,a,b)}console.log(n+'곳, 가장 큰 차이 '+m.toFixed(5));process.exit(m>.001?1:0)"""
sys.exit(subprocess.run(['node', '-e', js, os.path.abspath(W), sys.argv[1]]).returncode)
