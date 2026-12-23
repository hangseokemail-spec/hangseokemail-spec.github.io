import json,subprocess,collections,concurrent.futures as cf,os,re,time,urllib.request
C=json.load(open('cands.json'));by=collections.defaultdict(list)
for x in C:
    z=max(x['zones'],key=x['zones'].get); x['zone']=z; by[z].append(x)
S=[]
for z,l in by.items():
    l.sort(key=lambda x:(-min(x['n'],4),-x['top'])); S+=l[:200 if z in('kr_kids','en_kids') else 150]
json.dump(S,open('sel.json','w'),ensure_ascii=False)
UA={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36','Accept-Language':'en-US'}
def num(s):
    m=re.match(r'([\d.,]+)\s*(thousand|million|billion|K|M|B)?',s)
    return float(m[1].replace(',',''))*{'thousand':1e3,'K':1e3,'million':1e6,'M':1e6,'billion':1e9,'B':1e9,None:1}[m[2]] if m else None
def go(x):
    i=x['id'];f=f'ch/{i}.json'
    if not os.path.exists(f):
        r=subprocess.run(['./v/bin/yt-dlp','--flat-playlist','-J','--playlist-end','90','--extractor-args','youtubetab:approximate_date',f'https://www.youtube.com/channel/{i}/videos'],capture_output=True,text=True)
        try:
            d=json.loads(r.stdout);json.dump([dict(id=e['id'],t=e['title'],v=e.get('view_count'),ts=e.get('timestamp'),d=e.get('duration')) for e in d['entries'] if e],open(f,'w'),ensure_ascii=False)
        except Exception: 
            json.dump([],open(f,'w'))
            if 'does not have' not in r.stderr: return r.stderr[-120:]
    f=f'sh/{i}.json'
    if not os.path.exists(f):
        try:
            h=urllib.request.urlopen(urllib.request.Request(f'https://www.youtube.com/channel/{i}/shorts',headers=UA),timeout=25).read().decode('utf8','ignore')
            o=[]
            for m in re.finditer(r'shorts-shelf-item-([\w-]{11})","accessibilityText":"((?:[^"\\]|\\.)*?), ([\d.,]+(?: (?:thousand|million|billion))?|[Nn]o) views? - play Short',h):
                o.append(dict(id=m[1],t=json.loads('"'+m[2]+'"'),v=num(m[3])))
            json.dump(o,open(f,'w'),ensure_ascii=False)
        except Exception as e: return str(e)
    return ''
if __name__=='__main__':
    er=collections.Counter()
    with cf.ThreadPoolExecutor(8) as ex:
        for k,r in enumerate(ex.map(go,S)):
            if r: er[r]+=1
            if k%100==0: print(k,len(S),dict(er.most_common(3)),flush=True)
    print('done',er.most_common(5))
