import base64
s=open('src.html').read().replace('/*DATA*/',open('d.json').read())
f=base64.b64encode(open('/tmp/f/x_pretendard-1.3.9.tgz/package/dist/web/variable/woff2/PretendardVariable.woff2','rb').read()).decode()
s=s.replace('/*FONT*/','@font-face{font-family:"Pretendard Variable";font-weight:45 920;src:url(data:font/woff2;base64,'+f+') format("woff2")}')
open('p.html','w').write(s)
