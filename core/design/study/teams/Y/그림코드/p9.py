s=open('y-open-center.html').read()
def r(a,b):
    global s
    assert a in s,a[:60]
    s=s.replace(a,b)
r("return d*.55;}\nfloat chip","return d*.38;}\nfloat chip");r("i<420","i<620")
r("mix(vec3(.70,.60,.80),vec3(.36,.15,.66),smoothstep(-.02,.32,w))","mix(vec3(.40,.30,.52),vec3(.20,.06,.44),smoothstep(-.02,.26,w))")
r("vec3(.13,.012,.33),smoothstep(.25,.85,w)","vec3(.07,.006,.21),smoothstep(.2,.7,w)")
r("vec3(.80,.76,.72),vec3(.30,.38,.50)","vec3(.52,.47,.42),vec3(.10,.17,.27)");r("vec3(.78,.38,.12),smoothstep(.62,.78,f)","vec3(.50,.14,.03),smoothstep(.55,.68,f)")
r("vec3(.80,.74,.90),c","vec3(.52,.46,.62),c");r("vec3(.80,.52,.24)","vec3(.50,.24,.07)")
i=s.index("vec2 a=vec2(-1.75+f");j=s.index("vec3 c=vec3(a,0.);c.z=")
s=s[:i]+"vec2 a=i==0?vec2(-1.62,-2.05):i==1?vec2(-1.28,-2.42):i==2?vec2(-.72,-2.56):i==3?vec2(-1.02,-2.12):i==4?vec2(.55,-2.66):i==5?vec2(2.02,-2.32):i==6?vec2(2.35,-2.62):i==7?vec2(3.35,.55):vec2(-1.95,-2.62);"+s[j:]
r("float s=.12+.17*h.y;","float s=i==2?.30:i==5?.26:.10+.10*h.y;")
r(" if(false)c+=0.;"," for(int i=0;i<6;i++){vec2 a=i==0?vec2(-.52,.86):i==1?vec2(1.62,.98):i==2?vec2(.35,-.12):i==3?vec2(-.78,-.62):i==4?vec2(1.35,-.70):vec2(.62,1.02);float z=i==1||i==3?.34:.2;vec2 d=abs(u-a)/z;float st=smoothstep(1.,0.,d.x+d.y*14.)+smoothstep(1.,0.,d.y+d.x*14.)+.5*exp(-dot(d,d)*26.);c+=st*vec3(3.,2.7,3.2);}")
open('y-open-center.html','w').write(s)
