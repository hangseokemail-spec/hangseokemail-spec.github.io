import json,os
H='/home/claude/hangseokemail-spec.github.io/'
b=json.load(open(H+'pb/board.json')); R=[]; IX={y['t']:y for y in json.load(open(H+'fund/index.json'))['rows']}
for r in b['rows']:
    i=IX.get(r['t'],{}); p=H+'ta/data/t/%s.json'%r['t']; c=[];ma=[];avg=None
    if os.path.exists(p):
        Q=json.load(open(p)); q=Q['chart']; nu=Q['detail']['numbers']; avg=nu['close']/nu['sma200']-1 if nu.get('sma200') else None; ma=q['m'][-252:][::-1][::3][::-1]; v=[x for x in q['c'][-252:] if x]; c=v[::-1][::3][::-1]; d0=q['t'][-252:][0]
    x=r['buy']; n=[dict(w=o['what'],p=o['p'],t=o['then']) for o in (x.get('next') or []) if o.get('p') is not None][:1]
    R.append(dict(t=r['t'],n=r['n'],a=x['a'],v=x['v'],f=x['s']['f'],h=x['s']['t'],m=x['s']['m'],fe=r['f'],te=r['c'],px=round(r['px'],2),g=r['chg'],w=x['why'][:1] if x['a']=='buy' else [x['line']],k=n,c=[float('%.4g'%y) for y in c],ma=[y and float('%.4g'%y) for y in ma],av=avg and round(avg,6),er=i.get('er') and round(i["er"],6),bp=i.get('buy_px') and round(i['buy_px'],2),d=i.get('w'),b=r['t'] in b['sets']['top50']))
json.dump(dict(asof=b['asof'],z=b['season'],me=b['macro']['entry'],r=R),open('d.json','w'),ensure_ascii=False,separators=(',',':'))
print(os.path.getsize('d.json'),sum(not x['c'] for x in R),d0)
from collections import Counter
print(Counter(x['w'][0] for x in R if x['a']=='buy').most_common(6)); print(min(x['f'] for x in R if x['a']=='buy'),max(x['f'] for x in R if x['a']=='wait'),max(x['f'] for x in R if x['a']=='avoid'))
