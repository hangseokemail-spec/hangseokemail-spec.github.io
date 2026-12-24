s=open('y-cutaway-depth.html').read()
def r(a,b):
    global s
    assert a in s,a[:60]
    s=s.replace(a,b)
i=s.index(" d=max(d,-(length(p.xz-vec2(HX");j=s.index(" vec3 q=p-vec3(MX+.26")
s=s[:i]+""" float gz=.03-p.z;
 float a=max(max(abs(p.x-HX)-.05,gz),max(-2.70-p.y,p.y-1.6));d=max(d,-a);
 float b=max(max(abs(p.x-MX)-.034,gz),max(.2-p.y,p.y-1.6));d=max(d,-b);
"""+s[j:]
r("vec3(MX+.26,.25,.12)","vec3(MX+.26,.25,.20)");r("vec3(.33,.10,.16),0.))-.04","vec3(.33,.10,.12),0.))-.04")
r("vec3(MX+.40,.13,.02)","vec3(MX+.40,.13,.12)");r("vec3(MX+.2,.12,.04)","vec3(MX+.2,.12,.13)")
r("vec3(MX,1.75,.1),vec3(MX,.17,.08)","vec3(MX,1.75,.08),vec3(MX,.17,.08)")
r("vec3(MX+.21,.355,.16)","vec3(MX+.30,.36,.22)");r("*.055/(l2+.012)","*.085/(l2+.012)")
r("abs(p.x-HX)<.05&&p.z<.13","abs(p.x-HX)<.06&&p.z<.09")
r("else if(n.y>.35&&p.x>-.3)","else if(n.y>.35&&p.x>-.3&&p.y>H(p.xz)-.035)")
r("(id==20?.72:.35)","(id==20?.72:id==8?.05:.3)")
# 층 색 대비
r("vec3(.42,.17,.07),smoothstep(1.7","vec3(.36,.13,.05),smoothstep(1.7");r("vec3(.66,.33,.14)","vec3(.78,.44,.20)");r("vec3(.33,.13,.07)","vec3(.28,.095,.05)");r("vec3(.50,.22,.10)","vec3(.55,.23,.09)");r("vec3(.24,.085,.055)","vec3(.20,.06,.04)");r("vec3(.17,.055,.045)","vec3(.24,.07,.05)");r("vec3(.12,.035,.035)","vec3(.12,.028,.03)")
open('y-cutaway-depth.html','w').write(s)
