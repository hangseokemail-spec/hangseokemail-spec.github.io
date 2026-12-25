#!/bin/bash
# 모형 여럿을 한꺼번에: ./make.sh fmush imush … (P 는 파이썬과 노드 꾸러미가 있는 폴더)
P=${P:-/home/user/w9};D=$(cd $(dirname $0);pwd);cd $D;for m in "$@";do ($P/v/bin/python kit.py $m $P/out 2>&1 | grep -E "Error|error|->|!!|채움";cd $P/tool;node pack.mjs $P/out $m $D/../../app/assets|grep 삼각형)& done;wait
