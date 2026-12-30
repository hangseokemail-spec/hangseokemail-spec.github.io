#!/bin/sh
# 견본 한 장으로 묶기: sh pack.sh <three와 esbuild가 깔린 node_modules> <나올 파일>
cd "$(dirname "$0")" && NODE_PATH="$1" "$1/.bin/esbuild" main.js --bundle --minify --format=esm --charset=utf8 --loader:.glb=dataurl --outfile=/tmp/motion-app.js --log-level=warning && OUT="$2" python3 - <<'P'
import base64,os
r=lambda p:open(p,encoding='utf8').read()
h=r('page.html');b=base64.b64encode(open('../../img/house1/whole.webp','rb').read()).decode()
safe=lambda s:s.replace('</script','<\\/script')
sky=r('../../house1/sky.js')+'\n'+r('../../house1/house.js')
open(os.environ['OUT'],'w',encoding='utf8').write('<!DOCTYPE html><html lang="ko"><meta charset="utf-8">'+h.replace('__HOUSE__','data:image/webp;base64,'+b).replace('__HE__',safe(sky)).replace('__APP__',safe(r('/tmp/motion-app.js')))+'</html>')
P
