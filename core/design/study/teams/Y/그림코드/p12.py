s=open('y-hue-wheel.html').read()
def r(a,b):
    global s
    assert a in s,a[:60]
    s=s.replace(a,b)
r("u*1.03","u*1.09");r("vec3(.06,.86,.0),f2=q-vec3(-.30,.80,.0)","vec3(.10,.965,.0),f2=q-vec3(-.26,.91,.0)")
r("vec3(.15,.075,.085)),cap(f1","vec3(.165,.085,.09)),cap(f1");r("vec3(.15,.075,.085)),cap(f2","vec3(.165,.085,.09)),cap(f2")
r("al=vec3(.93,.90,.82);if(p.z<.045)al=vec3(.16,.13,.12);","al=vec3(.98,.95,.88);if(p.z<.05)al=hu;")
r("vec3(.27,.325,.36),vec3(.42,.455,.46)","vec3(.20,.25,.285),vec3(.33,.37,.385)")
r("k<8;k++","k<14;k++");r("*PI/4.;vec3 l=","*PI/7.;vec3 l=");r("return s/8.;","return s/14.;")
open('y-hue-wheel.html','w').write(s)
