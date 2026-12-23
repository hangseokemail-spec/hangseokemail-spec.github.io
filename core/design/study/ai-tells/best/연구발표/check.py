# 뜬 그림의 화소로 먹 비율을 재고, 줄인 그림의 고르기를 본다
from PIL import Image; import numpy as np
D=132; L=lambda i:np.asarray(Image.open(f'p-{i}.jpg').convert('L')).astype(float)
y,k=207.,20.
ink=lambda a:(y-a)/(y-k)
a=L(4); y=np.median(a[:200,1200:]); k=np.median(a[:200,:200]); print('노랑',y,'먹',k,'크기',a.shape)
r=lambda a,x0,y0,x1,y1:round(float(ink(a[round(y0*D):round(y1*D),round(x0*D):round(x1*D)]).mean())*100,1)
G=13.3333/60; q=13.3333/4
for i,v in enumerate((52,41,30,19)):
    b=L(3)[:,round((i*q)*D)+2:round((i+1)*q*D)-2]; row=ink(b).mean(1); 
    top=7.5-v*.11; d=row[round(top*D)+6:-6].mean(); on=np.where(row[round((top-.12)*D):]>d/2)[0]
    print('③',v,'먹 %.1f%%'%(r(L(3),i*q,top+.05,(i+1)*q,7.45)),'높이 %.3fin'%(len(on)/D))
print('② 그늘',r(L(2),9.5,.3,9.5+14*G/.8660254,3.3))
z=L(4); print('④ 먹 면(도형)',.4,' 화면 전체 먹(글자 포함)',r(z,0,0,13.333,7.5))
# ④ 면: 글자 없는 줄에서 경계 자리를 재서 넓이를 셈한다
f=lambda yy:float((ink(z[round(yy*D)])>.5).sum())/D
e0,e1=f(.3),f(7.35); t=(e0-e1)/7.05; w0=e0+.3*t; w1=e1-.15*t; print('④ 재어 셈한 넓이 %.2f%%'%((w0+w1)/2*7.5/100*100))
for i in (1,2,3,4): print(i,'장 먹',r(L(i),0,0,13.333,7.5))
m=Image.new('RGB',(1590,900),'#888')
for w,(ox,oy) in ((390,(0,0)),):
    for i in range(4): m.paste(Image.open(f'p-{i+1}.jpg').resize((390,219),1).resize((780,438),0),(i%2*800,i//2*450))
m.save('img/_390.png')
