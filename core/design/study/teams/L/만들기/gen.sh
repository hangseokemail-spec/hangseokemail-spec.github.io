#!/bin/bash
# gen.sh <id> <주제> <모델> [skill]  — 빈 폴더, 지침·스킬·저장소 문서 없이
R=$(cd $(dirname $0)/..; pwd); d=$R/gen/$1; mkdir -p $d; cd $d; [ -f deck.pptx ] && exit 0
P=$(cat $R/plain/prompts/$2.txt)
if [ "$4" = skill ]; then mkdir -p .pptx-skill; cp -r /mnt/skills/public/pptx/. .pptx-skill/; P="먼저 .pptx-skill/SKILL.md를 읽고 그대로 따라 줘.
$P"; fi
timeout 1500 claude -p "$P" --model $3 --setting-sources project --disable-slash-commands --strict-mcp-config --permission-mode auto --output-format json </dev/null > out.json 2> err.txt
echo "$1 $(ls deck.pptx 2>/dev/null) $(python3 -c "import json;d=json.load(open('out.json'));print(round(d['duration_ms']/1000),{k:v['outputTokens'] for k,v in d['modelUsage'].items()},d.get('is_error'))")" >> $R/plain/log.txt
