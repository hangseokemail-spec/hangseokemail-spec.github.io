# 아파트 그림 바깥(크림 바탕)을 투명하게 — 건물 다각형 안은 그대로, 바깥은 그림자 진하기만 반투명 검정으로
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
im = Image.open('workroom/img/apt/whole.webp').convert('RGB'); W, H = im.size; s = W / 1152
P = [(176,115),(978,115),(1090,690),(1090,750),(776,750),(776,782),(376,782),(376,750),(60,750),(60,688)]
m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).polygon([(x*s, y*s) for x, y in P], fill=255)
m = m.filter(ImageFilter.GaussianBlur(1.5))
a = np.array(im).astype(np.float32); L = a.mean(2)
shade = np.clip((238 - L) / 120.0, 0, 1) ** 1.1 * 0.7
inside = np.array(m).astype(np.float32) / 255
alpha = inside + (1 - inside) * shade
rgb = a * inside[..., None] + np.array([40, 32, 26], np.float32) * (1 - inside[..., None])
out = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)); out.putalpha(Image.fromarray((alpha * 255).astype(np.uint8)))
out.save('workroom/img/apt/whole-cut.webp', quality=86, method=6)
chk = Image.new('RGB', im.size, (60, 140, 70)); chk.paste(out, (0, 0), out); chk.resize((1152, 864)).save('/tmp/claude-0/wr/cutchk.png')
