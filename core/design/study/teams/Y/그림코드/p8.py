s=open('y-open-center.html').read()
def r(a,b):
    global s
    assert a in s,a[:60]
    s=s.replace(a,b)
r("float bs=length(q/EL)-1.25;","float bs=length(q/EL)-1.62;");s=s.replace("bs*1.4+.05","bs*1.4+.5")
r("-.5)*.75);","-.5)*.42);")
r("gl=.5;gp=60.;}else {","gl=.07;gp=60.;}else {");r("if(id==2&&gl>.3)","if(id==2&&gp>50.)")
r("G=vec3(.62,","G=vec3(.50,")
r("vec3(.62,.34,.085),vec3(.86,.56,.18)","vec3(.70,.33,.055),vec3(.90,.52,.12)")
r("c*=mix(.42,1.,smoothstep(.0,.7,dep));}","""c*=mix(.42,1.,smoothstep(.0,.7,dep));
  // 잘린 결정: 벽 쪽은 맑고 안으로 갈수록 짙다
  if(dot(n,PN)>.985&&dot(q,PN)>-.045){float w=(.80-rho(q))/.42+.25*(k-.5);float zn=ns(vec3(w*13.,ci,1.));
   al=mix(vec3(.70,.60,.80),vec3(.36,.15,.66),smoothstep(-.02,.32,w));al=mix(al,vec3(.13,.012,.33),smoothstep(.25,.85,w));al*=.78+.45*zn;al*=.88+.24*fc;
   float ck=fbm(vec3(q.xy*7.,ci));al=mix(al,al*1.7+.06,smoothstep(.62,.72,ck)*.5);
   c=al*(vec3(1.35,1.2,1.2)*(.45+.55*S)*df/.8+vec3(.25,.22,.36));c+=env(rf)*.035;}
 }""")
open('y-open-center.html','w').write(s)
