s=open('y-open-center.html').read()
def r(a,b):
    global s
    assert a in s,a[:60]
    s=s.replace(a,b)
r("s<9;s++){vec2 uv=vec2(float(s%3)-1.+0.,float(s/3)-1.)+c","s<25;s++){vec2 uv=vec2(float(s%5)-2.,float(s/5)-2.)+c")
r("float py=(hx","if(dot(l,l)>1.6)continue;float py=(hx")
r("return d*.38;}","return min(d,.35)*.72;}")
r("float t=.05,s=1.;for(int i=0;i<70;i++){","float t=.04+.10*h1(gl_FragCoord.xy+.5),s=1.;for(int i=0;i<80;i++){")
r("i<620","i<400")
open('y-open-center.html','w').write(s)
