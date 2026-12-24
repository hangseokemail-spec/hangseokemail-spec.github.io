#!/usr/bin/env python3
"""여러 장을 한 장에 나란히: sheet.py out.jpg 칸수 폭 a.jpg b.jpg …  (한 번에 많이 훑어볼 때도 이것으로 묶어 Read 횟수를 줄인다)"""
import sys
from PIL import Image,ImageDraw
o,n,w,*fs=sys.argv[1:];n=int(n);w=int(w);im=[]
for f in fs:
    try:i=Image.open(f).convert('RGB')
    except Exception as e:print('못 엶',f);i=Image.new('RGB',(w,w//2),'gray')
    h=min(int(i.height*w/i.width),int(w*1.6));i=i.resize((w,int(i.height*w/i.width))).crop((0,0,w,h));ImageDraw.Draw(i).text((6,6),str(len(im)+1),fill='red',stroke_width=2,stroke_fill='white',font_size=28);im.append(i)
rows=[im[k:k+n] for k in range(0,len(im),n)];H=[max(i.height for i in r) for r in rows]
s=Image.new('RGB',((w+8)*n,sum(H)+8*len(H)),'white');y=0
for r,h in zip(rows,H):
    for k,i in enumerate(r):s.paste(i,(k*(w+8),y))
    y+=h+8
s.save(o,quality=82);print(s.size)
