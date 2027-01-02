import sys;sys.path[:0]=['/tmp/q/tsr/stub','/tmp/q/tsr']
import torch,time,numpy as np,cv2
from PIL import Image
from tsr.system import TSR
torch.set_num_threads(4);t=time.time()
m=TSR.from_pretrained('/tmp/q/tsr',config_name='config.yaml',weight_name='model.ckpt');m.renderer.set_chunk_size(65536)
a=np.asarray(Image.open(''+sys.argv[1]+'/src.png').convert('RGB')).astype(np.float32)/255
# 흰 바탕 빼기: 가장자리에서 이어진 흰색만
w=(a.min(2)>.955).astype(np.uint8);ff=np.zeros((1602,1602),np.uint8);ff[1:-1,1:-1]=1-w;im=w.copy();cv2.floodFill(im,ff,(0,0),2);A=(im!=2).astype(np.float32)
k=cv2.erode(A,np.ones((3,3)));A=cv2.GaussianBlur(k,(0,0),1.2);Image.fromarray((np.dstack([a,A])*255).astype(np.uint8)).save(''+sys.argv[1]+'/src-cut.png')
ys,xs=np.nonzero(A>.5);print('box',xs.min(),xs.max(),ys.min(),ys.max())
S=int(max(np.ptp(xs),np.ptp(ys))/.85);cx,cy=(xs.min()+xs.max())//2,(ys.min()+ys.max())//2
c=a*A[...,None]+.5*(1-A[...,None]);P=np.full((3200,3200,3),.5,np.float32);P[800:2400,800:2400]=c;x0,y0=cx+800-S//2,cy+800-S//2;c=P[y0:y0+S,x0:x0+S];print('crop',cx,cy,S)
im=Image.fromarray((c*255).astype(np.uint8)).resize((512,512),Image.LANCZOS)
with torch.no_grad():
    sc=m([im],device='cpu');print('code',time.time()-t)
    M=m.extract_mesh(sc,resolution=256)[0]
M.export(''+sys.argv[1]+'/tsr.ply');print(len(M.vertices),len(M.faces),M.bounds,time.time()-t)
