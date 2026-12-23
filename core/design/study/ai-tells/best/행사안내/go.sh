cd $(dirname $0); python3 make.py && bash /home/user/hangseokemail-spec.github.io/core/design/study/tools/ppt2jpg.sh deck.pptx p 132 && montage p-?.jpg -tile 2x2 -geometry 1000x+6+6 raw/all.jpg
