import base64,re,glob
t=open('src.html').read()
b=lambda p,m:'data:%s;base64,'%m+base64.b64encode(open(p,'rb').read()).decode()
for k in ['kernel','gun','p0','p1','p2','p3']: t=t.replace('@%s@'%k,b('a/%s.webp'%k,'image/webp'))
for k in 'LK': t=t.replace('@%s@'%k,b('a/%s.woff2'%k,'font/woff2'))
open('index.html','w').write(t); print(len(t))
