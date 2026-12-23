import zipfile,re,colorsys,sys
f=sys.argv[1];z=zipfile.ZipFile(f);o={n:z.read(n) for n in z.namelist()};z.close()
def m(x):
  h=x.group(1).decode();r,g,b=(int(h[i:i+2],16)/255 for i in(0,2,4));H,L,S=colorsys.rgb_to_hls(r,g,b)
  if not(.2<H<.6 and S>.03 and L<.97): return x.group(0)
  n='1F1A17' if L<.15 else 'A83C24' if L<.32 else '7A6A5C' if L<.6 else 'E6CDA9' if L<.88 else 'F3EDE4'
  return b'srgbClr val="'+n.encode()+b'"'
with zipfile.ZipFile(f,'w',8) as w:
  for n,b in o.items(): w.writestr(n,re.sub(rb'srgbClr val="([0-9A-Fa-f]{6})"',m,b) if n.endswith('.xml') else b)
