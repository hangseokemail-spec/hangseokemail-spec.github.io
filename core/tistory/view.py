#!/usr/bin/env python3
"""올릴 글(순위.json)을 실제 블로그와 같은 줄 높이로 볼 수 있는 한 장으로 만든다. 디자인팀 글검사.js에 넣는 파일이다.
python3 core/tistory/view.py <글.json> <만들 폴더>  →  <폴더>/글.html, <폴더>/그림/(이 글의 그림만, 1-, 2-, 3- 차례)
"""
import html, json, pathlib, re, shutil, sys

src, out = pathlib.Path(sys.argv[1]).resolve(), pathlib.Path(sys.argv[2])
pic = out / "그림"
pic.mkdir(parents=True, exist_ok=True)
if any(pic.iterdir()):
    sys.exit("그림 폴더가 비어 있지 않다. 새 폴더를 쓴다: " + str(pic))
post, n = json.loads(src.read_text()), 0


def fig(m):
    global n
    n += 1
    f, cap, alt = m[1].split("|")
    name = f"{n}-{pathlib.Path(f).name}"
    shutil.copy(src.parent / f, pic / name)
    return f'<figure><img src="그림/{name}" alt="{html.escape(alt)}"><figcaption>{html.escape(cap)}</figcaption></figure>'


body = re.sub(r"\{\{(.+?)\}\}", fig, post["html"])
# 줄 높이, 폭, 줄 바꿈(휴대폰은 break-all)은 12/29 실제 화면에서 잰 값
css = "body{margin:0 auto;max-width:860px;padding:20px;background:#fff;font-family:'Noto Sans KR',sans-serif}p{font-size:16px;line-height:28px;margin:0 0 20px;word-break:break-word}figure{margin:0 0 20px;text-align:center}img{width:100%}figcaption{font-size:13px;text-align:center}@media(max-width:500px){p{word-break:break-all}}"
(out / "글.html").write_text(f'<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>{html.escape(post["title"])}</title><style>{css}</style><body><h1>{html.escape(post["title"])}</h1><div>{body}</div></body></html>')
print(out / "글.html", "그림", n)
