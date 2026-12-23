#!/bin/bash
# var.sh <주제> <바꿀 것>
R=$(cd $(dirname $0)/..; pwd); d=$R/qz/run/$1-$2; mkdir -p $d; cd $d; [ -f deck.pptx ] && exit 0
cp $R/gen/c-$1-1/deck.pptx base.pptx
timeout 1500 claude -p "$(cat $R/qz/ask/$2.full)" --model claude-opus-5-6 --setting-sources project --disable-slash-commands --strict-mcp-config --permission-mode auto --output-format json </dev/null > out.json 2>err.txt
echo "$1-$2 $(ls deck.pptx 2>/dev/null) $(python3 -c "import json;d=json.load(open('out.json'));print(round(d['duration_ms']/1000),{k:v['outputTokens'] for k,v in d['modelUsage'].items()},d.get('is_error'))")" >> $R/qz/log.txt
