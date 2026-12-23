#!/bin/bash
# recolor.sh <주제> <색감|전부>  : 색감은 원본에서, 전부는 이미 만든 '전부'에서 색만 다시
R=$(cd $(dirname $0)/..; pwd); d=$R/qz/run/$1-$2; while [ $2 = 전부 ] && ! grep -q "^$1-전부 " $R/qz/log.txt; do sleep 5; done
n=$R/qz/run2/$1-$2; mkdir -p $n; cd $n; [ -f deck.pptx ] && exit 0
[ $2 = 전부 ] && cp $d/deck.pptx base.pptx || cp $R/gen/c-$1-1/deck.pptx base.pptx
case $1 in
 사업보고) p="표지를 포함해 바탕은 모두 흰색 FFFFFF. 글자는 검정 111111, 덜 중요한 글은 555555. 색은 밀색 D9A441과 벽돌색 B8432B 둘만. 막대는 모두 밀색 한 색, 모자란 것과 손실을 말하는 숫자와 막대에만 벽돌색.";;
 회사소개) p="표지와 본문 두 장의 바탕은 골판지색 C99F6B, 나머지는 흰색 FFFFFF. 글자는 어디서나 검정에 가까운 1E1A16. 채움에는 골판지색과 인쇄 잉크 파랑 2F4FA2를 비슷한 무게로. 막대는 모두 파랑 한 색.";;
 신제품) p="표지를 포함해 바탕은 모두 옅은 회색 E8EAEC. 글자는 검정 151515, 덜 중요한 글은 5A5A5A. 뜨거운 것을 말하는 자리에는 주황 E0592A, 이전 제품과 차가운 것에는 물빛 5B9BC2. 주전자 그림은 흰색과 검정. 막대는 항목마다 이 두 색으로 다르게.";;
 행사안내) p="표지와 본문 두 장의 바탕은 노랑 F6CE45, 나머지는 흰색 FFFFFF. 글자는 어디서나 검정 141414. 채움에는 강물 파랑 2B78B5와 살구색 F0A58A를 비슷한 무게로 함께. 막대는 모두 파랑 한 색.";;
esac
timeout 900 claude -p "이 폴더의 base.pptx는 여덟 장짜리 발표 자료다. 색만 바꿔 deck.pptx로 저장해 줘. base.pptx는 그대로 둔다. 자리, 크기, 글, 도형, 차례는 하나도 바꾸지 않는다.
쓸 색: $p
이 색과 흰색, 그 색들을 조금 옅게 한 것만 쓴다. 색 바탕 위의 글이 또렷이 읽히게 한다. 다 만든 뒤 그림으로 떠서 여덟 장을 직접 보고 안 읽히는 글을 고친다(soffice로 pdf, pdftoppm)." --model claude-opus-5-6 --setting-sources project --disable-slash-commands --strict-mcp-config --permission-mode auto --output-format json </dev/null > out.json 2>err.txt
echo "$1-$2 $(ls deck.pptx) $(python3 -c "import json;d=json.load(open('out.json'));print({k:v['outputTokens'] for k,v in d['modelUsage'].items()})")" >> $R/qz/log2.txt
