import sys,colorsys
from PIL import Image
for f in sys.argv[1:]:
    a=Image.open(f).convert('RGB').resize((160,90 if 'ths' not in f else 284));q=a.quantize(6,kmeans=3);p=q.getpalette();c=sorted(q.getcolors(),reverse=True);n=sum(x for x,_ in c)
    px=list(a.getdata());hs=[colorsys.rgb_to_hsv(*[v/255 for v in x]) for x in px]
    print(f.split('/')[-1],' '.join('#%02x%02x%02x:%d'%(*p[3*i:3*i+3],100*x/n) for x,i in c),'채도 %.2f 밝기 %.2f'%(sum(h[1] for h in hs)/len(hs),sum(h[2] for h in hs)/len(hs)))
