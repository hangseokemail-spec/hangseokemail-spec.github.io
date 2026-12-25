#!/bin/bash
# 모두 굽고 줄여서 게임에 넣는다. SAMP 로 고운 정도를 정한다
export SAMP=${SAMP:-40};A=../../app/assets;W=${OUT:-/home/user/w/out}
{ for n in cmouse ctop cbell cmoth;do echo "mobs.py $n";done;for n in k_pillar k_gear k_gearb k_wall k_tower k_lamp k_key k_bob k_cog k_drop k_fire k_bridge k_gate;do echo "props.py $n";done;for n in t_k8a t_k8b t_k8c k8disc;do echo "floors.py $n";done;echo "boss.py jjk";} | xargs -P 2 -L 1 ./run.sh
for n in cmouse ctop cbell cmoth;do node pack.mjs $A 512 82 $W/$n.glb;done|grep KB;node pack.mjs $A 512 66 $W/k_*.glb|grep KB;node pack.mjs $A 1024 84 $W/jjk.glb|grep KB;cp $W/t_k8?.webp $A/;cp $W/k8disc.webp $A/
python3 - <<'P' # 싸우는 바닥은 채도와 명암을 낮춰 주황 예고가 먼저 보이게 한다
from PIL import Image,ImageEnhance as E
f='../../app/assets/k8disc.webp';im=Image.open(f).convert('RGBA');A=im.getchannel('A');c=E.Color(im.convert('RGB')).enhance(.66);c=E.Contrast(c).enhance(.8);c=E.Brightness(c).enhance(.84).convert('RGBA');c.putalpha(A);c.save(f,quality=80)
P
