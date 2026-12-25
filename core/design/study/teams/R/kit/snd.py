import json,sys,numpy as np
OFF=-0.085  # 보정: 화면과 삐 소리가 같은 시험 영상에서 0.078~0.091초 늦게 재짐
def load(n):
    s=json.load(open(f'/home/user/r/watch/{n}/snd.json'));d=json.load(open(f'/home/user/r/watch/{n}/data.json'))
    A=np.array(s['A']);AP=np.array(s['AP']);AP=AP[AP[:,1]>.05]
    # 소리 시계 -> 영상 시계: 앞뒤 1.5초 중간값
    df=AP[:,1]-AP[:,0];c=np.array([np.median(df[max(0,i-30):i+31]) for i in range(len(df))])
    t=A[:,0]+np.interp(A[:,0],AP[:,0],c)+OFF
    ok=(t>max(.2,s['F'][0][0]))&(t<=d['to']+.3)
    return s,d,t[ok],A[ok]
def onsets(t,A):
    f=A[:,2];n=len(f);on=[];w=45
    for i in range(3,n-3):
        a=f[max(0,i-w):i+w]
        if f[i]==max(f[i-3:i+4]) and f[i]>np.median(a)+1.8*np.std(a) and f[i]>.12 and (not on or t[i]-on[-1][0]>.1):on.append((t[i],f[i],A[i,3]))
    return np.array(on) if on else np.zeros((0,3))
if __name__=='__main__':
    s,d,t,A=load(sys.argv[1]);o=onsets(t,A);print(len(o),'소리칸',len(t),'시계 흔들림',np.ptp(np.array(s['AP'])[60:-20,1]-np.array(s['AP'])[60:-20,0]))
    if sys.argv[1]=='s-cal':
        T=np.array([i*41/24 for i in range(1,23)])
        e=[o[np.argmin(abs(o[:,0]-x)),0]-x for x in T if x>2.5];print('소리-정답',np.round(e,3))
        print('컷-정답',[round(min(d['cuts'],key=lambda c:abs(c-x))-x,3) for x in T if x>2.5])
    else:
        for c in d['cuts']:
            print(c,np.round(o[abs(o[:,0]-c)<.4][:,:2]-[c,0],3).tolist())
