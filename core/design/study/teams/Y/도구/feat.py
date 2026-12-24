# 섬네일을 재는 도구. 160줄 이하 작은 그림으로 색과 구도, 원래 크기로 글자와 얼굴
import cv2;cv2.cv2=cv2
import numpy as np,json,sys,os,glob,multiprocessing as mp
cv2.setNumThreads(1);os.environ['OMP_NUM_THREADS']='1'
D=sys.argv[1]
def init():
    global det,mt
    import onnxruntime as ort
    so=ort.SessionOptions();so.intra_op_num_threads=1;so.inter_op_num_threads=1
    m=glob.glob('v/lib/python3*/site-packages/rapidocr_onnxruntime/models/*det_infer.onnx')[0]
    det=ort.InferenceSession(m,so,providers=['CPUExecutionProvider'])
    _o=ort.InferenceSession
    def one(p,*a,**k):
        k.pop('sess_options',None);return _o(p,so,providers=['CPUExecutionProvider'])
    import mtcnn_ort.onnx_runner as R
    for M in (ort,R):
        if hasattr(M,'InferenceSession'):M.InferenceSession=one
    if hasattr(R,'ort'):R.ort.InferenceSession=one
    from mtcnn_ort import MTCNN
    mt=MTCNN(min_face_size=36)
def f(p):
    i=os.path.basename(p)[:-4]
    try:
        im=cv2.imread(p);H,W=im.shape[:2];sm=cv2.resize(im,(160,int(160*H/W)),interpolation=cv2.INTER_AREA)
        lab=cv2.cvtColor(sm.astype('float32')/255,cv2.COLOR_BGR2LAB);L,a,b=lab[...,0],lab[...,1],lab[...,2];C=np.hypot(a,b);h=(np.degrees(np.arctan2(b,a))+360)%360
        o=dict(id=i,L=float(L.mean()),Lsd=float(L.std()),C=float(C.mean()),dark=float((L<20).mean()),light=float((L>85).mean()),vivid=float((C>50).mean()))
        m=C>18;w=C*m;hh=np.histogram(h[m],12,(0,360),weights=C[m])[0] if m.any() else np.zeros(12);hh=hh/(hh.sum()+1e-6)
        o['hue']=[round(float(x),3) for x in hh];o['hent']=float(-(hh*np.log(hh+1e-9)).sum());o['warm']=float(hh[[0,1,2,3,11]].sum())
        g=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY);e=cv2.Canny(cv2.resize(g,(320,int(320*H/W))),80,160);o['edge']=float((e>0).mean())
        # 빈자리: 16칸 격자 중 선이 거의 없는 칸
        eh,ew=e.shape;ce=[(e[y*eh//9:(y+1)*eh//9,x*ew//16:(x+1)*ew//16]>0).mean() for y in range(9) for x in range(16)];o['empty']=float((np.array(ce)<.03).mean())
        # 가운데와 가장자리 밝기와 채도 차
        cy,cx=L.shape;cen=(slice(cy//4,3*cy//4),slice(cx//4,3*cx//4));o['cenL']=float(L[cen].mean()-L.mean());o['cenC']=float(C[cen].mean()-C.mean())
        # 뚜렷한 색 수
        q=(cv2.resize(sm,(80,45))//43).reshape(-1,3);u,n=np.unique(q,axis=0,return_counts=True);o['ncol']=int((n>.02*n.sum()).sum())
        # 글자
        sz=(640,384) if W>H else (384,640);x=cv2.resize(im,sz).astype('float32')/255;x=(x-np.array([.485,.456,.406],'float32'))/np.array([.229,.224,.225],'float32')
        pr=det.run(None,{det.get_inputs()[0].name:x.transpose(2,0,1)[None].astype('float32')})[0][0,0];bw=(pr>.3).astype('uint8');cn,_=cv2.findContours(bw,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
        bs=[]
        for c in cn:
            X,Y,w_,h_=cv2.boundingRect(c)
            if w_*h_>250 and pr[Y:Y+h_,X:X+w_].mean()>.35:bs.append((X/sz[0],Y/sz[1],w_/sz[0],h_/sz[1]))
        big=[q for q in bs if q[3]>.07];o.update(tn=len(big),tarea=float(sum(q[2]*q[3] for q in bs)),th=max([q[3] for q in bs],default=0),tbig=big[:6])
        fs=mt.detect_faces_raw(im)[0] if hasattr(mt,'detect_faces_raw') else [(*r['box'],r['confidence']) for r in mt.detect_faces(cv2.cvtColor(im,cv2.COLOR_BGR2RGB))]
        fs=[q for q in fs if q[4]>.95];o['fn']=len(fs);bf=max(fs,key=lambda q:q[2]*q[3],default=None)
        o['fh']=float(bf[3]/H) if bf is not None else 0;o['fx']=float((bf[0]+bf[2]/2)/W) if bf is not None else None
        return o
    except Exception as ex:return dict(id=i,err=str(ex)[:80])
if __name__=='__main__':
    out=f'feat_{D}.jsonl';done={json.loads(l)['id'] for l in open(out)} if os.path.exists(out) else set()
    P=[p for p in glob.glob(D+'/*.jpg') if os.path.basename(p)[:-4] not in done]
    if len(sys.argv)>2:P=P[:int(sys.argv[2])]
    with mp.Pool(4,init) as po,open(out,'a') as w:
        for o in po.imap_unordered(f,P,8):w.write(json.dumps(o)+'\n');w.flush()
    print(len(P))
