import sys,re,subprocess,concurrent.futures as C,json,html
L=[l.split() for l in open(sys.argv[1]) if l.strip()]
UA='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
def f(x):
    i,u=x
    p=subprocess.run(['curl','-sL','-m','22','--compressed','-A',UA,'-w','\n@@%{http_code} %{url_effective}',u],capture_output=True)
    t=p.stdout.decode('utf-8','replace');b,_,m=t.rpartition('\n@@')
    s,_,e=m.partition(' ')
    g=re.search(r'<title[^>]*>(.*?)</title>',b,re.S|re.I)
    return dict(id=i,url=u,status=int(s or 0),final=e,n=len(b),title=html.unescape(re.sub(r'\s+',' ',g[1]).strip())[:90] if g else '',err=p.returncode)
with C.ThreadPoolExecutor(24) as X: R=list(X.map(f,L))
json.dump(R,open(sys.argv[2],'w'),ensure_ascii=False,indent=0)
for r in R: print(r['id'],r['status'],r['n']//1000,'k',r['title'],'' if r['final'].rstrip('/')==r['url'].rstrip('/') else '-> '+r['final'][:80])
