#!/bin/bash
set -eu
R=https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io
B=$R/e6b1d45dd587859735de4238596504975f765315/core/signal
M=$R/cef3902bb4ca48cda39b2804509827c646ab753d/core/signal/game/files/chilgyo-v3.0-fix
C=/opt/chilgyo/www; K=/opt/blockpang/www
S=$(mktemp -d /tmp/gamedep.XXXX); trap 'rm -r $S' EXIT; cd $S; mkdir c b
curl -fsS -o c/index.html $M/index.html
curl -fsS -o c/sw.js $B/chilgyo/files/v3.0/sw.js
curl -fsS -o c/home.webp $B/chilgyo/files/v3.0/img/home.webp
curl -fsS -o c/title.woff2 $B/chilgyo/files/v3.0/img/title.woff2
curl -fsS -o b/index.html $B/blockpang/files/v2.4.0/index.html
curl -fsS -o b/home.webp $B/blockpang/files/v2.4.0/assets/home.webp
sha256sum -c - <<X
0c889b78edbd1ce54eb9c3e7bb4dd95de7432626cb9a1201c152424de397fb64  c/index.html
1e607bae00efc7c6f7a6c594880e5b0abe43a50618c149eb10b3598d304f7fda  c/sw.js
add30d9475b4ddf693f50932e3d53c38c54967166e838a1b5e2976f0c6e2a20f  c/home.webp
5c8212ea7515f50e6c5a0f4933abdcd947f7b996935972217a83e604f27b6a4f  c/title.woff2
9f122c50901c405d82601220a070c16cdc02b3161aeaaf3213d9927f5cee4301  b/index.html
46a0d06bcd85096181de5e21a26b58f6389956e696277da606e7b448ee125394  b/home.webp
4b40d8d7d8b3f970c30633c7846d92baf962a196549dc850c67c90fccb54b57e  $C/index.html
317988eec9841e640cc66b0c218436833a7e72b5f4c7e1c166523ba046b8348a  $K/index.html
X
[ ! -e $C/img/home.webp ] && [ ! -e $C/img/title.woff2 ] && [ ! -e $K/assets/home.webp ]
cp -pn $C/index.html $C/index.html.bak-v29; cp -pn $C/sw.js $C/sw.js.bak-v29; cp -pn $K/index.html $K/index.html.bak-v230
cmp $C/index.html $C/index.html.bak-v29; cmp $C/sw.js $C/sw.js.bak-v29; cmp $K/index.html $K/index.html.bak-v230
put(){ install -m 644 -o $(stat -c %U "$3") -g $(stat -c %G "$3") "$1" "$2.new"; mv "$2.new" "$2"; }
put c/home.webp $C/img/home.webp $C/index.html
put c/title.woff2 $C/img/title.woff2 $C/index.html
put c/sw.js $C/sw.js $C/sw.js
put c/index.html $C/index.html $C/index.html
put b/home.webp $K/assets/home.webp $K/index.html
put b/index.html $K/index.html $K/index.html
echo DEPLOYED
