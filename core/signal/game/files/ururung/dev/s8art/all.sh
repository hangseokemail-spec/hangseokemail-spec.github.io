#!/bin/bash
# 모두 굽고 줄여서 게임에 넣는다. SAMP 로 고운 정도를 정한다
export SAMP=${SAMP:-40};A=../../app/assets;W=${OUT:-/home/user/w/out}
{ for n in cmouse ctop cbell cmoth;do echo "mobs.py $n";done;for n in k_pillar k_gear k_gearb k_wall k_tower k_lamp k_key k_bob k_cog k_drop k_fire k_bridge k_gate;do echo "props.py $n";done;for n in t_k8a t_k8b t_k8c k8disc;do echo "floors.py $n";done;echo "boss.py jjk";} | xargs -P 2 -L 1 ./run.sh
for n in cmouse ctop cbell cmoth;do node pack.mjs $A 512 82 $W/$n.glb;done|grep KB;node pack.mjs $A 512 66 $W/k_*.glb|grep KB;node pack.mjs $A 1024 84 $W/jjk.glb|grep KB;cp $W/t_k8?.webp $A/;cp $W/k8disc.webp $A/
