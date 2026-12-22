#!/bin/bash
# ppt2jpg.sh <자료.pptx> <그림 앞이름> [dpi 60]  pptx를 장마다 그림으로. 한글과 숫자 사이가 벌어지는 LibreOffice 버릇을 끄고 뜬다.
set -e; f=$(realpath "$1"); o=$2; r=${3:-60}; T=$(mktemp -d); L="soffice --headless -env:UserInstallation=file://$T/lo"
$L --convert-to fodp --outdir $T "$f" >/dev/null 2>&1; b=$(basename "${f%.pptx}")
python3 -c "
import re,sys;f=sys.argv[1];s=open(f,encoding='utf8').read();s=re.sub(r' style:text-autospace=\"[^\"]*\"','',s);s=re.sub(r'<style:paragraph-properties','<style:paragraph-properties style:text-autospace=\"none\"',s);open(f,'w',encoding='utf8').write(s)" $T/$b.fodp
$L --convert-to pdf --outdir $T $T/$b.fodp >/dev/null 2>&1; pdftoppm -r $r -jpeg $T/$b.pdf "$o"; rm -rf $T; ls "$o"-*.jpg | wc -l
