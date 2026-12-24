s=open('y-hue-wheel.html').read()
def r(a,b):
    global s
    assert a in s,a[:60]
    s=s.replace(a,b)
r("vec3(.50,.55,.58),vec3(.66,.69,.69)","vec3(.27,.325,.36),vec3(.42,.455,.46)");r("vec3(.20,.24,.28)","vec3(.09,.12,.15)")
r("vec2 s=vec2(.92,.46)","vec2 s=vec2(1.5,.98)")
r("vec3 L=normalize(vec3(-.42,.52,.95))","vec3 L=normalize(vec3(-.52,.66,.95))")
r("v*=.16+.62*HU[int(m.y)-1];t+=.09;","v*=.07+.98*HU[int(m.y)-1];t+=.09;")
r("vec3(1.02,1.,.95)*max(dot(n,L),0.)*S","vec3(1.45,1.38,1.22)*max(dot(n,L),0.)*S")
r("vec3(.02+st,.64,.0),f2=q-vec3(.02-st,.40,.0)","vec3(.06,.86,.0),f2=q-vec3(-.30,.80,.0)")
r("  e=smin(ell(f1","  e=1e3;e=smin(ell(f1") if "  e=smin(ell(f1" in s else None
r("cap(f1,vec3(-.03,0,.05),vec3(-.05,-.05,.4),.07,.075),.05);return e;","cap(f1,vec3(-.03,0,.05),vec3(-.07,-.10,.4),.07,.075),.05);e=min(e,smin(ell(f2-vec3(.05,0,.05),vec3(.15,.075,.085)),cap(f2,vec3(-.03,0,.05),vec3(-.02,-.12,.4),.07,.075),.05));return e;")
r("vec2 g=q.xy*15.;","vec2 g=q.xy*9.;");r(".07+.17*pow(h1(ig+9.+float(i)),2.)",".07+.20*pow(h1(ig+9.+float(i)),1.6)")
r("(1.1-k)*.010","(1.1-k)*.006");r("(1.1-k)*.007","(1.1-k)*.004")
r("(.035+.10*wet)","(.03+.16*wet)")
r("vec3(1.12,1.08,1.)*mix","vec3(.95,.92,.85)*mix")
open('y-hue-wheel.html','w').write(s)
