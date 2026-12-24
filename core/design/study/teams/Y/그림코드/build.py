import sys,re
n=sys.argv[1];d='/tmp/mk/';o=f'/home/user/hangseokemail-spec.github.io/core/design/study/elements/{n}/demo.html'
import os;os.makedirs(os.path.dirname(o),exist_ok=True)
t=open(d+n+'.html').read()
t=t.replace('/*GL*/',open(d+'gl.js').read()).replace('/*LIB*/',open(d+'lib.glsl').read().strip())
open(o,'w').write(t)
