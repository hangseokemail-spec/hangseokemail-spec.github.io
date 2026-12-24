import numpy as np
from numpy.polynomial import legendre as Lg
from numpy.polynomial.legendre import leggauss
# 자유 가장자리 정사각 판: 르장드르 다항식을 밑으로 한 리츠 방법. 고유값 λ=ω²·ρh·a⁴/D (a=반변=1)
mu=.225;n=24;x,w=leggauss(60)
c=[np.eye(n)[i]*np.sqrt(i+.5) for i in range(n)]
P=np.array([Lg.legval(x,q) for q in c]);P1=np.array([Lg.legval(x,Lg.legder(q)) for q in c]);P2=np.array([Lg.legval(x,Lg.legder(q,2)) for q in c])
M=lambda A,B:(A*w)@B.T
I,D11,D22,D02=M(P,P),M(P1,P1),M(P2,P2),M(P,P2)
K=np.kron(D22,I)+np.kron(I,D22)+mu*(np.kron(D02.T,D02)+np.kron(D02,D02.T))+2*(1-mu)*np.kron(D11,D11)
val,vec=np.linalg.eigh((K+K.T)/2)
print('낮은 고유값(리츠 표: 12.43, 26.40 …)',[round(v,2) for v in val[3:22]])
np.savez('chl.npz',val=val,vec=vec)
import json,sys
S=np.zeros((n*n,n*n))
for i in range(n):
    for j in range(n):S[i*n+j,j*n+i]=1
modes=[];k=3
while len(modes)<60:
    if val[k+1]-val[k]<1e-4*val[k]:      # 겹친 고유값: 대각 대칭/반대칭으로 가른다
        B=vec[:,k:k+2];e,u=np.linalg.eigh(B.T@S@B);
        for q in (0,1):modes.append((val[k],B@u[:,q],True))
        k+=2
    else: modes.append((val[k],vec[:,k],False));k+=1
# 실물에 쓴 열둘. 계수표(24×24)마다 가장 큰 값을 32000으로 맞춰 int16으로 넣었다
for i in (2,7,12,17,18,21,31,35,41,48,50,57):print(i,round(modes[i][0],2),round(34.654*modes[i][0]**.5),'Hz')
