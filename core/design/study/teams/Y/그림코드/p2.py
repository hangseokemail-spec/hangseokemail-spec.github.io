s=open('y-just-before.html').read()
def r(a,b):
    global s
    assert a in s,a[:60]
    s=s.replace(a,b)
r("float otterBody(vec3 p){","float limbs(vec3 p){float d=1e3;\n@@ return d;}\nfloat otterBody(vec3 p){")
# 다리 떼어 내기
i=s.index(" // 앞다리");j=s.index(" return d;}\nfloat otterHead")
L=s[i:j];s=s[:i]+" d=smin(d,limbs(p),.22);\n"+s[j:]
s=s.replace("@@",L.strip()+"\n")
r("vec3(1.25,-.1,.75),vec3(.62,-.72,1.2)","vec3(1.25,-.15,.75),vec3(.72,-.92,1.2)")
r("vec3(.62,-.72,1.2),vec3(-.18,-.66,1.32)","vec3(.72,-.92,1.2),vec3(-.14,-.88,1.32)")
r("vec3(-.38,-.62,1.33)","vec3(-.36,-.84,1.33)")
r("vec3(.3,-1.15,.45),vec3(-.22,-1.42,.72)","vec3(.4,-1.35,.45),vec3(-.12,-1.68,.72)");r("vec3(1.0,-.2,.2),vec3(.3,-1.15,.45)","vec3(1.0,-.2,.2),vec3(.4,-1.35,.45)")
r("vec3(-.42,-1.47,.75)","vec3(-.32,-1.74,.75)")
r("d-=.016*ns","d-=.016*smoothstep(-.1,.5,p.x)*ns")
r("al=mix(al,vec3(.085,.03,.014),.8*smoothstep(.3,-.4,p.x)*step(1.3,length(p-HC)));","{float lb=limbs(p),lw=smoothstep(.10,-.02,lb-min(otterHead(q),length(p-HC)<1.6?1e3:.05));under*=1.-lw;al=mix(al,vec3(.10,.034,.015)*(.7+.6*fur),lw*smoothstep(.9,-.2,p.x));if(p.x>2.5)al=mix(al,vec3(.10,.034,.015),lw*.7);}")
r("if(length(p-HC)<1.5&&!(p.x<.45&&p.y<-.36&&length(p-HC)>1.05)){under=0.;","{float hw=smoothstep(.12,-.05,otterHead(q)-.02);")
r("under=m;","under=m*hw;")
r("  } else {under=smoothstep(.05","  }\n   {float bw=smoothstep(.05")
r("*smoothstep(1.2,.6,p.z);}","*smoothstep(1.2,.6,p.z);under=max(under,bw);}")
r("if(q.z>-.12)al=mix(vec3(.42","if(q.z>-.12&&q.z<.06)al=mix(vec3(.42")
r("L,vec3(.62,.30,.05),.98,.66)","L,vec3(.50,.20,.03),1.12,.80)")
r("vec3(-.60,-.30,.72)","vec3(-.60,-.30,.86)")
r("*.22;c+=l*vec3(.4,.7,.6)*(hit&&t<10.5?.0:1.)","*.13;c+=l*vec3(.4,.7,.6)*(hit?.0:1.)")
open('y-just-before.html','w').write(s)
