# 무기 그림 묶기: 바탕에 가림을 곱하고, 결(붉은·초록)과 윤기(푸른)를 한 장으로
import numpy as np,base64
from PIL import Image
A='/tmp/v7/core/signal/game/files/ururung/app/assets/'
for s,d,n in[('hammer','woong',1024),('sword','gaon',512)]:
    r=lambda k:np.asarray(Image.open(f'/tmp/w/{s}_{k}.png').convert('RGB')).astype('f4')/255
    b,nm,o=r('base'),r('normal'),r('orm')
    b=b*(.55+.45*o[...,:1]);b=np.clip(b*1.12,0,1)
    k=np.dstack([nm[...,0],nm[...,1],np.clip((1-o[...,1])*(.55+.45*o[...,2]),0,1)])
    Image.fromarray((b*255).astype('uint8')).save(A+f'sk_w{d}.webp',quality=88,method=5)
    Image.fromarray((k*255).astype('uint8')).resize((n//2,n//2),Image.LANCZOS).save(A+f'sk_w{d}_n.webp',quality=88,method=5)
    open(A+f'w{d}.js','w').write('export default "'+base64.b64encode(open(f'/tmp/w/{s}-geo.glb','rb').read()).decode()+'";\n')
